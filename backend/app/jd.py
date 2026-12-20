import re
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .bedrock import ask_json
from .profile import load

router = APIRouter(prefix="/api/jd", tags=["jd"])

JD_PROMPT = """You extract requirements from a job description.
Rules:
- Use ONLY what the job description says. Do not add skills it does not mention.
- Skills are short names (e.g. "React", "REST APIs", "AWS", "SQL"), not sentences.
- Return ONLY valid JSON in exactly this shape:

{
  "required_skills": [""],
  "preferred_skills": [""],
  "keywords": [""],
  "seniority": ""
}
"""


class JDIn(BaseModel):
    company: str = ""
    role: str = ""
    jd_text: str


def _has(term: str, text: str) -> bool:
    t = re.escape(term.strip().lower())
    if not t:
        return False
    return re.search(rf"(?<![a-z0-9+#]){t}(?![a-z0-9+#])", text.lower()) is not None


def _text(item: dict, keys) -> str:
    parts = []
    for k in keys:
        v = item.get(k)
        if isinstance(v, list):
            parts += [str(x) for x in v]
        elif v:
            parts.append(str(v))
    return " ".join(parts)


@router.post("/analyze")
def analyze(body: JDIn):
    if len(body.jd_text.strip()) < 30:
        raise HTTPException(400, "Job description is too short")
    data, approved = load()
    if data is None:
        raise HTTPException(404, "Build your profile first")

    try:
        req = ask_json(JD_PROMPT, f"JOB DESCRIPTION:\n{body.jd_text[:8000]}")
    except Exception as e:
        raise HTTPException(502, f"AI call failed: {e}")

    # Skill pool: listed skills + project tech
    pool = " ".join(
        [" ".join(s.get("items", [])) for s in data["skills"]]
        + [" ".join(p.get("tech", [])) for p in data["projects"]]
    )
    # Everything else the profile says
    prose = " ".join(
        [data["personal"].get("summary", "")]
        + [_text(e, ["role", "bullets"]) for e in data["experience"]]
        + [_text(p, ["name", "bullets"]) for p in data["projects"]]
        + [a.get("text", "") for a in data["achievements"]]
    )

    def classify(terms):
        out = {"matched": [], "partial": [], "missing": []}
        seen = set()
        for t in terms:
            t = str(t).strip()
            if not t or t.lower() in seen:
                continue
            seen.add(t.lower())
            if _has(t, pool):
                out["matched"].append(t)
            elif _has(t, prose):
                out["partial"].append(t)
            else:
                out["missing"].append(t)
        return out

    required = classify(req.get("required_skills", []))
    preferred = classify(req.get("preferred_skills", []))

    terms = list({*map(str, req.get("required_skills", [])),
                  *map(str, req.get("preferred_skills", [])),
                  *map(str, req.get("keywords", []))})

    def rank(items, keys):
        scored = []
        for it in items:
            blob = _text(it, keys)
            hits = [t for t in terms if _has(t, blob)]
            scored.append({"id": it["id"],
                           "title": it.get("name") or it.get("company") or "",
                           "subtitle": it.get("role", ""),
                           "score": len(hits), "hits": hits})
        return sorted(scored, key=lambda x: -x["score"])

    return {
        "company": body.company,
        "role": body.role,
        "seniority": req.get("seniority", ""),
        "profile_approved": approved,
        "required": required,
        "preferred": preferred,
        "projects": rank(data["projects"], ["name", "tech", "bullets"]),
        "experience": rank(data["experience"], ["company", "role", "bullets"]),
    }