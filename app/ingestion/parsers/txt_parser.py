from __future__ import annotations

from app.ingestion.parsers.base import BaseParser, ParseResult


class TxtParser(BaseParser):
    """Parse plain text files."""
    supported_extensions = [".txt"]

    def parse(self, file_bytes: bytes, filename: str) -> ParseResult:
        try:
            text = file_bytes.decode("utf-8")
        except UnicodeDecodeError:
            try:
                text = file_bytes.decode("latin-1")
            except Exception as e:
                return ParseResult(text="", page_count=0, success=False, error=str(e))

        return ParseResult(
            text=text,
            page_count=0,
            metadata={"parser": "txt"},
        )
