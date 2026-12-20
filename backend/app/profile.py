import json
import uuid
from fastapi import APIRouter, HTTPException
from .db import get_db
from .profile_schema import LIST_SECTIONS

router = APIRouter(prefix="/api/profile", tags=["profile"])

EMPTY = {
    "personal": {"name": "", "email": "", "phone": "", "location": "",
                 "links": [], "summary": ""},
    **{s: [] for s in LIST_SECTIONS},
}


def load():
    with get_db() as db:
        row = db.execute(
            "SELECT data_json, approved FROM profile "
            "WHERE user_id = 1 ORDER BY id DESC LIMIT 1"
        ).fetchone()
    if not row:
        return None, False
    data = json.loads(row["data_json"])
    for k, v in EMPTY.items():
        data.setdefault(k, json.loads(json.dumps(v)))
    return data, bool(row["approved"])


def save(data, approved=False):
    with get_db() as db:
        row = db.execute(
            "SELECT id FROM profile WHERE user_id = 1 ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if row:
            db.execute(
                "UPDATE profile SET data_json = ?, approved = ?, "
                "updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (json.dumps(data), int(approved), row["id"]),
            )
        else:
            db.execute(
                "INSERT INTO profile (data_json, approved) VALUES (?, ?)",
                (json.dumps(data), int(approved)),
            )


def _key(section, item):
    g = lambda k: str(item.get(k, "")).strip().lower()
    return {
        "education": (g("institution"), g("degree")),
        "experience": (g("company"), g("role")),
        "projects": (g("name"),),
        "skills": (g("category"),),
        "certifications": (g("name"),),
        "achievements": (g("text"),),
    }[section]


def _merge(profile, new):
    added = dup = 0
    for k, v in new.get("personal", {}).items():
        if v and not profile["personal"].get(k):
            profile["personal"][k] = v
    for s in LIST_SECTIONS:
        existing = {_key(s, i): i for i in profile[s]}
        for it in new.get(s, []):
            k = _key(s, it)
            if k in existing:
                dup += 1
                if s == "skills":
                    have = {x.lower() for x in existing[k].get("items", [])}
                    for x in it.get("items", []):
                        if x.lower() not in have:
                            existing[k]["items"].append(x)
                continue
            profile[s].append(it)
            existing[k] = it
            added += 1
    return added, dup


def _section(name):
    if name not in LIST_SECTIONS:
        raise HTTPException(404, "Unknown section")


@router.get("")
def get_profile():
    data, approved = load()
    return {"data": data, "approved": approved}


@router.post("/from-upload/{upload_id}")
@router.post("/from-upload/{upload_id}")
def from_upload(upload_id: int, reparse: bool = False):
    from .uploads import parse_upload

    with get_db() as db:
        row = db.execute(
            "SELECT parsed_json FROM uploads WHERE id = ?", (upload_id,)
        ).fetchone()
    if not row:
        raise HTTPException(404, "Upload not found")

    if row["parsed_json"] and not reparse:
        parsed = json.loads(row["parsed_json"])
    else:
        parsed = parse_upload(upload_id)

    data, _ = load()
    if data is None:
        data = json.loads(json.dumps(EMPTY))
    added, dup = _merge(data, parsed)
    save(data, approved=False)
    return {"added": added, "duplicates_skipped": dup}

@router.put("/personal")
def update_personal(body: dict):
    data, _ = load()
    if data is None:
        raise HTTPException(404, "No profile yet")
    for k in ("name", "email", "phone", "location", "summary", "links"):
        if k in body:
            data["personal"][k] = body[k]
    save(data, approved=False)
    return {"ok": True}


@router.post("/items/{section}")
def add_item(section: str, body: dict):
    _section(section)
    data, _ = load()
    if data is None:
        data = json.loads(json.dumps(EMPTY))
    body["id"] = f"{section[:3]}_{uuid.uuid4().hex[:8]}"
    body["source_upload_id"] = None
    data[section].append(body)
    save(data, approved=False)
    return body


@router.put("/items/{section}/{item_id}")
def update_item(section: str, item_id: str, body: dict):
    _section(section)
    data, _ = load()
    for item in data[section]:
        if item["id"] == item_id:
            for k, v in body.items():
                if k not in ("id", "source_upload_id"):
                    item[k] = v
            save(data, approved=False)
            return item
    raise HTTPException(404, "Item not found")


@router.delete("/items/{section}/{item_id}")
def delete_item(section: str, item_id: str):
    _section(section)
    data, _ = load()
    before = len(data[section])
    data[section] = [i for i in data[section] if i["id"] != item_id]
    if len(data[section]) == before:
        raise HTTPException(404, "Item not found")
    save(data, approved=False)
    return {"deleted": item_id}


@router.post("/approve")
def approve():
    data, _ = load()
    if data is None:
        raise HTTPException(404, "No profile yet")
    save(data, approved=True)
    return {"approved": True}

@router.delete("")
def reset_profile():
    with get_db() as db:
        db.execute("DELETE FROM profile WHERE user_id = 1")
    return {"reset": True}