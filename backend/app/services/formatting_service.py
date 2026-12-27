import re
from typing import Optional

_CATS = {
    "person": ["actor", "actress", "cricketer", "player", "singer", "author", "scientist", "person", "who is"],
    "movie": ["movie", "film", "director", "cast"],
    "place": ["city", "country", "state", "place", "capital", "where is"],
    "product": ["product", "company", "startup", "app", "phone", "laptop"],
    "programming": ["api", "framework", "library", "programming", "code", "function", "class", "python", "javascript"],
}


def detect_category(question: str) -> Optional[str]:
    q = (question or "").lower()
    for cat, keys in _CATS.items():
        if any(k in q for k in keys):
            return cat
    return None


def _wrap_section(title: str, body: str) -> str:
    body = body.strip()
    lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
    if not lines:
        bullets = ["- (details not available)"]
    else:
        # Convert paragraphs into bullets for clarity
        bullets = [f"- {ln}" for ln in lines]
    bullets_text = "\n".join(bullets)
    return f"{title}\n{bullets_text}\n"


def format_answer(question: str, answer: str) -> str:
    cat = detect_category(question)
    if not cat:
        # General step-wise formatting: split into paragraphs and bullet them
        parts = [p.strip() for p in re.split(r"\n\n+", answer.strip()) if p.strip()]
        if not parts:
            return answer.strip()
        bullets = [f"- {p.replace('\n', ' ')}" for p in parts]
        return "\n".join(bullets)
    ans = answer.strip()
    if cat == "person":
        sections = []
        sections.append(_wrap_section("1) Summary", ans))
        sections.append(_wrap_section("2) Personal details", ""))
        sections.append(_wrap_section("3) Notable works / movies", ""))
        sections.append(_wrap_section("4) Awards / recognition", ""))
        return "\n".join(s.strip() for s in sections if s.strip()).strip()
    if cat == "movie":
        sections = []
        sections.append(_wrap_section("1) Overview", ans))
        sections.append(_wrap_section("2) Cast", ""))
        sections.append(_wrap_section("3) Release & reception", ""))
        return "\n".join(s.strip() for s in sections if s.strip()).strip()
    if cat == "place":
        sections = []
        sections.append(_wrap_section("1) Overview", ans))
        sections.append(_wrap_section("2) Location & key facts", ""))
        sections.append(_wrap_section("3) History & landmarks", ""))
        return "\n".join(s.strip() for s in sections if s.strip()).strip()
    if cat == "product":
        sections = []
        sections.append(_wrap_section("1) Summary", ans))
        sections.append(_wrap_section("2) Key features", ""))
        sections.append(_wrap_section("3) Pros / cons", ""))
        return "\n".join(s.strip() for s in sections if s.strip()).strip()
    if cat == "programming":
        sections = []
        sections.append(_wrap_section("1) Definition", ans))
        sections.append(_wrap_section("2) Key points", ""))
        sections.append(_wrap_section("3) Example(s)", ""))
        sections.append(_wrap_section("4) Gotchas", ""))
        return "\n".join(s.strip() for s in sections if s.strip()).strip()
    return ans
