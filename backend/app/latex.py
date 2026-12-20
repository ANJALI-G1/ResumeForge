import re
import shutil
import subprocess
import threading
from pathlib import Path

_lock = threading.Lock()

_SPECIAL = {
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
    "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}

# Blocked in hand-edited .tex files (file access / shell tricks)
BAD = re.compile(r"\\(write|openin|openout|input|include|read|immediate|csname|catcode)", re.I)


def esc(s) -> str:
    return "".join(_SPECIAL.get(c, c) for c in str(s or ""))


def _url(u) -> str:
    u = str(u or "").strip()
    for ch in "{}\\ \n":
        u = u.replace(ch, "")
    return u.replace("%", r"\%").replace("#", r"\#")


def _dates(a, b) -> str:
    return " -- ".join(x for x in (esc(a), esc(b)) if x)


def _bullets(items) -> str:
    items = [b for b in (items or []) if str(b).strip()]
    if not items:
        return ""
    body = "\n".join(f"\\item {esc(b)}" for b in items)
    return f"\\begin{{itemize}}\n{body}\n\\end{{itemize}}\n"


def _links(links) -> str:
    out = []
    for l in links or []:
        u = _url(l.get("url", ""))
        if u.startswith("http"):
            out.append(f"\\href{{{u}}}{{{esc(l.get('label') or l.get('url'))}}}")
    return ", ".join(out)


PREAMBLE = r"""\documentclass[10pt]{article}
\usepackage[a4paper,margin=0.6in]{geometry}
\usepackage[hidelinks]{hyperref}
\usepackage{enumitem}
\usepackage{titlesec}
\pagestyle{empty}
\setlength{\parindent}{0pt}
\titleformat{\section}{\large\bfseries}{}{0pt}{}[\titlerule]
\titlespacing*{\section}{0pt}{8pt}{4pt}
\setlist[itemize]{leftmargin=1.2em,itemsep=1pt,topsep=2pt,parsep=0pt}
\begin{document}
"""


def build_tex(r: dict) -> str:
    p = r["personal"]
    contact = [esc(p[k]) for k in ("email", "phone", "location") if p.get(k)]
    links = _links(p.get("links"))
    if links:
        contact.append(links)

    out = [PREAMBLE]
    out.append(
        "\\begin{center}\n"
        f"{{\\LARGE\\bfseries {esc(p.get('name'))}}}\\\\[3pt]\n"
        + " \\textbar{} ".join(contact)
        + "\n\\end{center}\n"
    )

    if p.get("summary"):
        out.append(f"\\section*{{Summary}}\n{esc(p['summary'])}\n")

    if r["skills"]:
        rows = [
            f"\\textbf{{{esc(s.get('category'))}:}} {esc(', '.join(s.get('items', [])))}"
            for s in r["skills"]
        ]
        out.append("\\section*{Skills}\n" + " \\\\\n".join(rows) + "\n")

    if r["experience"]:
        out.append("\\section*{Experience}\n")
        for e in r["experience"]:
            out.append(
                f"\\textbf{{{esc(e.get('company'))}}} \\hfill {_dates(e.get('start'), e.get('end'))}\\\\\n"
                f"\\textit{{{esc(e.get('role'))}}} \\hfill {esc(e.get('location'))}\n"
                + _bullets(e.get("bullets")) + "\\vspace{3pt}\n"
            )

    if r["projects"]:
        out.append("\\section*{Projects}\n")
        for pr in r["projects"]:
            tech = ", ".join(pr.get("tech", []))
            out.append(
                f"\\textbf{{{esc(pr.get('name'))}}} \\hfill {_links(pr.get('links'))}\\\\\n"
                + (f"\\textit{{{esc(tech)}}}\n" if tech else "")
                + _bullets(pr.get("bullets")) + "\\vspace{3pt}\n"
            )

    if r["education"]:
        out.append("\\section*{Education}\n")
        for ed in r["education"]:
            deg = ", ".join(x for x in (ed.get("degree"), ed.get("field")) if x)
            out.append(
                f"\\textbf{{{esc(ed.get('institution'))}}} \\hfill {_dates(ed.get('start'), ed.get('end'))}\\\\\n"
                f"{esc(deg)} \\hfill {esc(ed.get('grade'))}\\\\[3pt]\n"
            )

    if r["certifications"]:
        items = [
            " -- ".join(x for x in (c.get("name"), c.get("issuer"), c.get("year")) if x)
            for c in r["certifications"]
        ]
        out.append("\\section*{Certifications}\n" + _bullets(items))

    if r["achievements"]:
        out.append("\\section*{Achievements}\n" + _bullets([a.get("text") for a in r["achievements"]]))

    out.append("\\end{document}\n")
    return "\n".join(out)


def compile_tex(tex_path: Path):
    exe = shutil.which("tectonic")
    if not exe:
        return False, "Tectonic is not installed or not on PATH."
    pdf = tex_path.with_suffix(".pdf")
    pdf.unlink(missing_ok=True)
    with _lock:  # one compile at a time
        try:
            r = subprocess.run(
                [exe, "-X", "compile", tex_path.name],
                cwd=tex_path.parent, capture_output=True, text=True, timeout=180,
            )
        except subprocess.TimeoutExpired:
            return False, "Compile timed out."
    ok = r.returncode == 0 and pdf.exists()
    return ok, "" if ok else (r.stderr or r.stdout)[-1500:]