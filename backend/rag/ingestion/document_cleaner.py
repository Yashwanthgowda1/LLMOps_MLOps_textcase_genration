import re


def clean_document(text: str) -> str:

    if not text:
        return ""

    # Normalize Windows and Mac line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Remove null characters
    text = text.replace("\x00", "")

    # Remove excessive spaces and tabs
    text = re.sub(r"[ \t]+", " ", text)

    # Remove spaces at the beginning of lines
    text = re.sub(r"(?m)^ +", "", text)

    # Reduce excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    
    # Remove lines containing only repeated hyphens
    text = re.sub(r"(?m)^\s*-{3,}\s*$", "", text)

    # Normalize newlines
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Remove excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Remove whitespace at start and end
    text = text.strip()

    return text