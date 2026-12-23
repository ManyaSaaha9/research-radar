import re


def clean_page_text(raw_text: str) -> str:
    """Normalize extracted PDF page text while preserving paragraph structure."""
    if not raw_text:
        return ""

    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    # Rejoin words hyphenated across line breaks
    text = re.sub(r"([A-Za-z])-\n([a-z])", r"\1\2", text)
    # Remove isolated page number lines
    lines = []
    for line in text.split("\n"):
        stripped = line.strip()
        if re.fullmatch(r"(?:Page\s*)?\d{1,4}", stripped, flags=re.IGNORECASE):
            continue
        lines.append(re.sub(r"[ \t]+", " ", stripped))

    cleaned = "\n".join(lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()
