"""Conservative page triage. Never a declaration that a result is correct."""
import unicodedata


def quality(text: str, has_images: bool = False) -> str:
    if not text.strip(' \t\r\n'):
        return 'image' if has_images else 'empty'
    if any(c == '\ufffd' or (c not in '\t\r\n' and unicodedata.category(c) in ('Cc', 'Co', 'Cs'))
           for c in text):
        return 'corrupt'
    if not any(c.isalnum() for c in text):
        return 'unknown'
    return 'mixed' if has_images else 'text'
