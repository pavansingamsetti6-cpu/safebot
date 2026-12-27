from ..config import settings


def pre_check(text: str) -> bool:
    t = text.lower()
    if any(b.strip().lower() in t for b in settings.SAFETY_BLACKLIST if b.strip()):
        if not any(w.strip().lower() in t for w in settings.SAFETY_WHITELIST if w.strip()):
            return False
    return True


def post_check(text: str) -> bool:
    # Simple same logic for now. Can be extended with classifiers/rule engine.
    return pre_check(text)
