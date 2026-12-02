import re


def clean_whitespace(text: str) -> str:
    """Collapses multiple spaces, tabs, and newlines into single spaces."""
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def normalize_text(text: str) -> str:
    """Lowercases and cleans whitespace for standard text processing."""
    if not text:
        return ""
    return clean_whitespace(text.lower())


def strip_punctuation(text: str) -> str:
    """Removes special punctuation while preserving hyphenated and dotted tokens."""
    if not text:
        return ""
    return re.sub(r"[^\w\s+#.]", " ", text)


def tokenize(text: str) -> list[str]:
    """Tokenizes text into cleaned individual alphanumeric word tokens."""
    if not text:
        return []
    normalized = normalize_text(text)
    tokens = re.findall(r"[a-z0-9+#.]+", normalized)
    return [t.strip(".,;:!?()[]{}'\"") for t in tokens if t.strip(".,;:!?()[]{}'\"")]

