from pathlib import Path
import pymupdf
from docx import Document

ALLOWED = {".pdf", ".docx"}


def _pdf_text(path: Path) -> str:
    parts = []
    with pymupdf.open(path) as doc:
        for page in doc:
            text = page.get_text()
            # Append hidden hyperlinks as "visible text -> URL"
            links = []
            for lk in page.get_links():
                uri = lk.get("uri")
                if not uri:
                    continue
                label = page.get_textbox(lk["from"]).strip().replace("\n", " ")
                links.append(f"{label or 'link'} -> {uri}")
            if links:
                text += "\n[LINKS ON THIS PAGE]\n" + "\n".join(links) + "\n"
            parts.append(text)
    return "\n".join(parts).strip()


def _docx_text(path: Path) -> str:
    doc = Document(path)
    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(c.text.strip() for c in row.cells))
    # Hidden hyperlinks in Word
    links = [
        f"{rel.target_ref}"
        for rel in doc.part.rels.values()
        if rel.reltype.endswith("/hyperlink")
    ]
    if links:
        parts.append("[LINKS IN DOCUMENT]")
        parts.extend(links)
    return "\n".join(parts).strip()


def extract_text(path: Path) -> str:
    ext = path.suffix.lower()
    if ext == ".pdf":
        return _pdf_text(path)
    if ext == ".docx":
        return _docx_text(path)
    raise ValueError("Unsupported file type")