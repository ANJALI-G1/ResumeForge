import re

TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9+#.\-/]*[A-Za-z0-9+#]|[A-Za-z0-9]")
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def _vocab(text: str) -> set:
    v = set()
    for t in TOKEN.findall(text.lower()):
        v.add(t)
        v.update(p for p in re.split(r"[-/.]", t) if p)
    return v


def check(output: str, source: str, forbidden=()) -> list:
    """Return a list of problems. Empty list = every claim is backed by the source."""
    problems = []

    for n in sorted(set(NUMBER.findall(output)) - set(NUMBER.findall(source))):
        problems.append(f"number '{n}' is not in your profile")

    low = output.lower()
    banned = {f.strip().lower() for f in forbidden if f and f.strip()}
    for f in sorted(banned):
        if re.search(rf"(?<![a-z0-9+#]){re.escape(f)}(?![a-z0-9+#])", low):
            problems.append(f"skill '{f}' is not in your profile")

    vocab = _vocab(source)
    for m in TOKEN.finditer(output):
        t = m.group()
        if m.start() == 0 or len(t) == 1 or t[0].isdigit() or t.lower() in banned:
            continue
        before = output[: m.start()].rstrip()
        if before.endswith((".", "!", "?")):
            continue  # normal start of a sentence
        proper = t[0].isupper() or any(c.isupper() for c in t[1:]) or any(c in "+#." for c in t)
        parts = [p for p in re.split(r"[-/.]", t.lower()) if p]
        known = t.lower() in vocab or all(p in vocab for p in parts)
        if proper and not known:
            problems.append(f"'{t}' does not appear in your profile")
    return problems