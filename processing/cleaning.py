# processing/cleaning.py

import re

WHITESPACE_RE = re.compile(r"\s+")
URL_RE = re.compile(r"https?://\S+")
HTML_TAG_RE = re.compile(r"<.*?>", re.DOTALL)

def clean_text(text: str | None) -> str:
    """
    Basic cleaning: remove URLs, HTML tags, collapse whitespace, lowercase.
    """
    if not text:
        return ""
    t = text
    t = URL_RE.sub(" ", t)
    t = HTML_TAG_RE.sub(" ", t)
    t = WHITESPACE_RE.sub(" ", t)
    return t.strip().lower()
