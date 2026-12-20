from pathlib import Path
import fitz  # PyMuPDF
from docx import Document

ALLOWED = {".pdf", ".docx"}


def extract_text(path: Path) -> str:
    ext = path.suffix.lower()
    if ext == ".pdf":
        with fitz.open(path) as doc:
            return "\n".join(page.get_text() for page in doc).strip()
    if ext == ".docx":
        doc = Document(path)
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(c.text.strip() for c in row.cells))
        return "\n".join(parts).strip()
    raise ValueError("Unsupported file type")