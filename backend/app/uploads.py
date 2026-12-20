import json
import uuid
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException

from .bedrock import ask_json
from .config import settings
from .db import get_db
from .parser import extract_text, ALLOWED
from .profile_schema import SYSTEM_PROMPT, add_ids, fix_links

router = APIRouter(prefix="/api/uploads", tags=["uploads"])

MAGIC = {".pdf": b"%PDF", ".docx": b"PK"}


@router.post("")
async def upload_resume(file: UploadFile = File(...)):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED:
        raise HTTPException(400, "Only PDF and DOCX files are allowed")

    content = await file.read()
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"File exceeds {settings.max_upload_mb} MB")
    if not content.startswith(MAGIC[ext]):
        raise HTTPException(400, "File content does not match its extension")

    stored = settings.uploads_dir / f"{uuid.uuid4().hex}{ext}"
    stored.write_bytes(content)

    try:
        text = extract_text(stored)
    except Exception:
        stored.unlink(missing_ok=True)
        raise HTTPException(400, "Could not read this file")

    if len(text) < 50:
        stored.unlink(missing_ok=True)
        raise HTTPException(
            400, "No readable text found (scanned PDFs are not supported yet)"
        )

    with get_db() as db:
        cur = db.execute(
            "INSERT INTO uploads (filename, stored_path, raw_text) VALUES (?, ?, ?)",
            (file.filename, str(stored), text),
        )
        upload_id = cur.lastrowid

    return {"id": upload_id, "filename": file.filename, "chars": len(text),
            "preview": text[:1500]}


@router.get("")
def list_uploads():
    with get_db() as db:
        rows = db.execute(
            "SELECT id, filename, length(raw_text) AS chars, created_at "
            "FROM uploads ORDER BY id DESC"
        ).fetchall()
    return [dict(r) for r in rows]


@router.get("/{upload_id}")
def get_upload(upload_id: int):
    with get_db() as db:
        row = db.execute(
            "SELECT id, filename, raw_text, parsed_json, created_at "
            "FROM uploads WHERE id = ?", (upload_id,)
        ).fetchone()
    if not row:
        raise HTTPException(404, "Upload not found")
    return dict(row)


@router.post("/{upload_id}/parse")
def parse_upload(upload_id: int):
    with get_db() as db:
        row = db.execute(
            "SELECT raw_text FROM uploads WHERE id = ?", (upload_id,)
        ).fetchone()
    if not row:
        raise HTTPException(404, "Upload not found")

    raw = row["raw_text"]
    try:
        parsed = ask_json(SYSTEM_PROMPT, f"RESUME TEXT:\n{raw[:15000]}")
    except Exception as e:
        raise HTTPException(502, f"AI call failed: {e}")

    parsed = fix_links(parsed, raw)   # keep only real URLs found in the PDF
    parsed = add_ids(parsed, upload_id)

    with get_db() as db:
        db.execute(
            "UPDATE uploads SET parsed_json = ? WHERE id = ?",
            (json.dumps(parsed), upload_id),
        )
    return parsed


@router.delete("/{upload_id}")
def delete_upload(upload_id: int):
    with get_db() as db:
        row = db.execute(
            "SELECT stored_path FROM uploads WHERE id = ?", (upload_id,)
        ).fetchone()
        if not row:
            raise HTTPException(404, "Upload not found")
        db.execute("DELETE FROM uploads WHERE id = ?", (upload_id,))
    Path(row["stored_path"]).unlink(missing_ok=True)
    return {"deleted": upload_id}