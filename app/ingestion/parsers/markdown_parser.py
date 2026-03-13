from __future__ import annotations

import re

from app.ingestion.parsers.base import BaseParser, ParseResult


class MarkdownParser(BaseParser):
    """Parse Markdown files, extracting headings and clean text."""
    supported_extensions = [".md", ".markdown"]

    def parse(self, file_bytes: bytes, filename: str) -> ParseResult:
        try:
            text = file_bytes.decode("utf-8")
        except UnicodeDecodeError:
            text = file_bytes.decode("latin-1")

        headings = []
        for match in re.finditer(r"^(#{1,6})\s+(.+)$", text, re.MULTILINE):
            headings.append({
                "text": match.group(2).strip(),
                "level": len(match.group(1)),
                "char_start": match.start(),
            })

        return ParseResult(
            text=text,
            page_count=0,
            metadata={"parser": "markdown", "headings": headings},
        )
