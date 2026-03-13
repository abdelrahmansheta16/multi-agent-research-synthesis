"""Text cleaning and normalization for ingested documents."""
from __future__ import annotations

import re


def clean_text(raw: str) -> str:
    """Normalize whitespace and encoding artifacts while preserving paragraph structure."""
    if not raw:
        return ""

    text = raw

    # Fix common encoding artifacts
    replacements = {
        "\u2018": "'", "\u2019": "'",
        "\u201c": '"', "\u201d": '"',
        "\u2013": "-", "\u2014": "--",
        "\u2026": "...",
        "\u00a0": " ",
        "\ufeff": "",
        "\r\n": "\n", "\r": "\n",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)

    # Collapse multiple spaces (but not newlines)
    text = re.sub(r"[^\S\n]+", " ", text)

    # Collapse 3+ consecutive newlines into 2
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Strip leading/trailing whitespace per line
    lines = [line.strip() for line in text.split("\n")]
    text = "\n".join(lines)

    return text.strip()


def extract_headings(text: str) -> list[dict]:
    """Extract section headings from plain text using heuristics."""
    headings = []
    lines = text.split("\n")

    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or len(stripped) < 3:
            continue

        is_heading = False
        level = 2

        if stripped.isupper() and len(stripped) < 80:
            is_heading = True
            level = 1
        elif i + 1 < len(lines):
            next_line = lines[i + 1].strip()
            if re.match(r"^={3,}$", next_line):
                is_heading = True
                level = 1
            elif re.match(r"^-{3,}$", next_line):
                is_heading = True
                level = 2

        if is_heading:
            headings.append({
                "text": stripped,
                "level": level,
                "char_start": text.find(stripped),
            })

    return headings
