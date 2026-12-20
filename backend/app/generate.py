import json
import shutil
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path
from pydantic import BaseModel

from .bedrock import ask_json
from .config import settings
from .db import get_db
from .latex import BAD, build_tex, compile_tex
from .profile import load
from .validator import check

router = APIRouter(prefix="/api", tags=["generate"])

TAILOR_PROMPT = """You tailor a resume for a job using ONLY the facts provided.
Rules:
- Rewrite each item's bullets to emphasise what matters for the job, using the job's wording only where it is TRUE for that item.
- Never add technologies, tools, numbers, employers, dates or achievements that are not in the item.
- Keep every number exactly as written.
- 2 to 4 bullets per item, each one line, starting with a strong verb.
- Write a 2 sentence summary using only facts from the profile.
- Return ONLY valid JSON in exactly this shape:

{"summary": "", "items": [{"id": "", "bullets": [""]}]}
"""


def _flat(o) -> str:
    if isinstance(o, str):
        return o
    if isinstance(o, dict):
        return " ".join(_flat(v) for k, v in o.items() if k not in ("id", "source_upload_id"))
    if isinstance(o, list):
        return " ".join(_flat(v) for v in o)
    return ""


class GenIn(BaseModel):
    company: str = ""
    role: str = ""
    jd_text: str
    project_ids: list[str] = []
    experience_ids: list[str] = []
    forbidden_terms: list[str] = []


@router.post("/generate")
def generate(body: GenIn):
    data, _ = load()
    if data is None:
        raise HTTPException(404, "Build your profile first")
    exps = [e for e in data["experience"] if e["id"] in body.experience_ids]
    projs = [p for p in data["projects"] if p["id"] in body.project_ids]
    if not (exps or projs):
        raise HTTPException(400, "Select at least one project or experience")

    payload = {
        "summary": data["personal"].get("summary", ""),
        "experience": [{k: e.get(k) for k in ("id", "company", "role", "bullets")} for e in exps],
        "projects": [{k: p.get(k) for k in ("id", "name", "tech", "bullets")} for p in projs],
        "skills": data["skills"],
    }
    try:
        ai = ask_json(
            TAILOR_PROMPT,
            f"TARGET: {body.role} at {body.company}\nJOB DESCRIPTION:\n{body.jd_text[:6000]}\n"
            f"PROFILE ITEMS (JSON):\n{json.dumps(payload)}",
            max_tokens=4000,
        )
    except Exception as e:
        raise HTTPException(502, f"AI call failed: {e}")

    by_id = {i.get("id"): i for i in ai.get("items", []) if isinstance(i, dict)}
    issues = []

    def pick(item):
        label = item.get("company") or item.get("name") or item["id"]
        new = by_id.get(item["id"], {}).get("bullets")
        if not isinstance(new, list):
            return item.get("bullets", [])
        new = [str(b).strip() for b in new if str(b).strip()][:5]
        if not new:
            return item.get("bullets", [])
        src = _flat(item)
        probs = [f"“{b[:50]}…” — {p}" for b in new for p in check(b, src, body.forbidden_terms)]
        if probs:
            issues.append({"item": label, "problems": probs})
            return item.get("bullets", [])   # rejected: keep your own wording
        return new

    tailored_exp = [{**e, "bullets": pick(e)} for e in exps]
    tailored_proj = [{**p, "bullets": pick(p)} for p in projs]

    summary = str(ai.get("summary", "")).strip()
    src_all = _flat(payload) + f" {body.role} {body.company}"
    sp = check(summary, src_all, body.forbidden_terms) if summary else ["empty summary"]
    if sp:
        issues.append({"item": "Summary", "problems": sp})
        summary = data["personal"].get("summary", "")

    resume = {
        "personal": {**data["personal"], "summary": summary},
        "skills": data["skills"],
        "experience": tailored_exp,
        "projects": tailored_proj,
        "education": data["education"],
        "certifications": data["certifications"],
        "achievements": data["achievements"],
    }

    with get_db() as db:
        cur = db.execute(
            "INSERT INTO versions (company, role, jd_text, selected_item_ids) VALUES (?, ?, ?, ?)",
            (body.company, body.role, body.jd_text,
             json.dumps(body.project_ids + body.experience_ids)),
        )
        vid = cur.lastrowid

    vdir = settings.versions_dir / str(vid)
    vdir.mkdir(parents=True, exist_ok=True)
    tex_path = vdir / "resume.tex"
    tex_path.write_text(build_tex(resume), encoding="utf-8")
    ok, log = compile_tex(tex_path)

    with get_db() as db:
        db.execute(
            "UPDATE versions SET tex_path = ?, pdf_path = ? WHERE id = ?",
            (str(tex_path), str(tex_path.with_suffix(".pdf")) if ok else None, vid),
        )
    return {"id": vid, "compiled": ok, "log": log, "issues": issues}


@router.get("/versions")
def list_versions():
    with get_db() as db:
        rows = db.execute(
            "SELECT id, company, role, created_at, pdf_path IS NOT NULL AS has_pdf "
            "FROM versions ORDER BY id DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def _version(vid: int):
    with get_db() as db:
        row = db.execute("SELECT * FROM versions WHERE id = ?", (vid,)).fetchone()
    if not row:
        raise HTTPException(404, "Version not found")
    return row


@router.get("/versions/{vid}")
def get_version(vid: int):
    row = _version(vid)
    tex = Path(row["tex_path"]).read_text(encoding="utf-8") if row["tex_path"] else ""
    return {"id": vid, "company": row["company"], "role": row["role"],
            "created_at": row["created_at"], "tex": tex, "has_pdf": bool(row["pdf_path"])}


@router.get("/versions/{vid}/pdf")
def get_pdf(vid: int, download: int = 0):
    row = _version(vid)
    if not row["pdf_path"] or not Path(row["pdf_path"]).exists():
        raise HTTPException(404, "No PDF for this version")
    name = f"resume_{(row['company'] or 'version').replace(' ', '_')}_{vid}.pdf"
    return FileResponse(row["pdf_path"], media_type="application/pdf",
                        filename=name if download else None)


class TexIn(BaseModel):
    tex: str


@router.put("/versions/{vid}/tex")
def save_tex(vid: int, body: TexIn):
    row = _version(vid)
    if BAD.search(body.tex):
        raise HTTPException(400, "That LaTeX uses a blocked command (file access or shell).")
    if len(body.tex) > 200_000:
        raise HTTPException(413, "LaTeX is too large")
    tex_path = Path(row["tex_path"])
    tex_path.write_text(body.tex, encoding="utf-8")
    ok, log = compile_tex(tex_path)
    with get_db() as db:
        db.execute("UPDATE versions SET pdf_path = ? WHERE id = ?",
                   (str(tex_path.with_suffix(".pdf")) if ok else None, vid))
    return {"compiled": ok, "log": log}


@router.delete("/versions/{vid}")
def delete_version(vid: int):
    _version(vid)
    with get_db() as db:
        db.execute("DELETE FROM versions WHERE id = ?", (vid,))
    shutil.rmtree(settings.versions_dir / str(vid), ignore_errors=True)
    return {"deleted": vid}