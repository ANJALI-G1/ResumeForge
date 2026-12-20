import uuid
import re

SYSTEM_PROMPT = """You extract structured data from resume text.
Rules:
- Use ONLY information present in the text. Never invent or infer facts.
- If a field is missing, use an empty string or empty list.
- Keep bullet points as written; do not embellish or add numbers.
- The text may contain a "[LINKS ON THIS PAGE]" section listing "visible text -> URL" pairs. Attach each URL to the project or item whose label matches it (for example a project's "GitHub" or "Live" link). Copy URLs exactly; never invent one.
- Return ONLY valid JSON, no commentary, matching exactly this shape:

{
  "personal": {"name": "", "email": "", "phone": "", "location": "",
               "links": [{"label": "", "url": ""}], "summary": ""},
  "education": [{"institution": "", "degree": "", "field": "",
                 "start": "", "end": "", "grade": ""}],
  "experience": [{"company": "", "role": "", "location": "",
                  "start": "", "end": "", "bullets": [""]}],
    "projects": [{"name": "", "tech": [""], "links": [{"label": "", "url": ""}], "bullets": [""]}],
  "skills": [{"category": "", "items": [""]}],
  "certifications": [{"name": "", "issuer": "", "year": ""}],
  "achievements": [""]
}
"""

LIST_SECTIONS = ["education", "experience", "projects", "skills",
                 "certifications", "achievements"]

def fix_links(profile: dict, raw_text: str) -> dict:
    pairs = re.findall(r"^(.*?) -> (https?://\S+)$", raw_text, re.M)
    real = {u for _, u in pairs}
    by_label = {}
    for label, url in pairs:
        by_label.setdefault(label.strip().lower(), []).append(url)

    def fix(links):
        out = []
        for l in links or []:
            if not isinstance(l, dict):
                continue
            label = str(l.get("label", "")).strip()
            url = str(l.get("url", "")).strip()
            if url not in real:
                cands = by_label.get(label.lower(), [])
                url = cands[0] if cands else ""
            if url:
                out.append({"label": label, "url": url})
        return out

    profile.setdefault("personal", {})["links"] = fix(
        profile.get("personal", {}).get("links")
    )
    for proj in profile.get("projects", []):
        proj["links"] = fix(proj.get("links"))
    return profile

def add_ids(profile: dict, source_upload_id: int) -> dict:
    """Give every list item a stable ID and record which upload supplied it."""
    for section in LIST_SECTIONS:
        items = profile.get(section, [])
        fixed = []
        for item in items:
            if isinstance(item, str):
                item = {"text": item}
            if not isinstance(item, dict):
                continue
            item["id"] = f"{section[:3]}_{uuid.uuid4().hex[:8]}"
            item["source_upload_id"] = source_upload_id
            fixed.append(item)
        profile[section] = fixed
    profile.setdefault("personal", {})
    return profile