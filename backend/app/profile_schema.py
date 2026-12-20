import uuid

SYSTEM_PROMPT = """You extract structured data from resume text.
Rules:
- Use ONLY information present in the text. Never invent or infer facts.
- If a field is missing, use an empty string or empty list.
- Keep bullet points as written; do not embellish or add numbers.
- Return ONLY valid JSON, no commentary, matching exactly this shape:

{
  "personal": {"name": "", "email": "", "phone": "", "location": "",
               "links": [{"label": "", "url": ""}], "summary": ""},
  "education": [{"institution": "", "degree": "", "field": "",
                 "start": "", "end": "", "grade": ""}],
  "experience": [{"company": "", "role": "", "location": "",
                  "start": "", "end": "", "bullets": [""]}],
  "projects": [{"name": "", "tech": [""], "link": "", "bullets": [""]}],
  "skills": [{"category": "", "items": [""]}],
  "certifications": [{"name": "", "issuer": "", "year": ""}],
  "achievements": [""]
}
"""

LIST_SECTIONS = ["education", "experience", "projects", "skills",
                 "certifications", "achievements"]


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