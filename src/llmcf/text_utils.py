import re

_SENT_SPLIT_RE = re.compile(r"[。！？!?；;]\s*")

def split_sentences(text: str):
    text = text.strip()
    if not text:
        return []
    sents = _SENT_SPLIT_RE.split(text)
    return [s.strip() for s in sents if s.strip()]

def normalize_text(text: str) -> str:
    return text.replace("\u3000", " ").strip()