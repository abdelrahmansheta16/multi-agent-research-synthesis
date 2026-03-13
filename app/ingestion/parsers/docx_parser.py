from __future__ import annotations

import io

from app.core.logging import get_logger
from app.ingestion.parsers.base import BaseParser, ParseResult

logger = get_logger(__name__)


class DocxParser(BaseParser):
    """Parse DOCX files using python-docx."""
    supported_extensions = [".docx"]

    def parse(self, file_bytes: bytes, filename: str) -> ParseResult:
        try:
            from docx import Document

            doc = Document(io.BytesIO(file_bytes))

            paragraphs = []
            headings = []

            for para in doc.paragraphs:
                text = para.text.strip()
                if not text:
                    continue

                if para.style and para.style.name.startswith("Heading"):
                    level = para.style.name.replace("Heading ", "").strip()
                    headings.append({
                        "text": text,
                        "level": int(level) if level.isdigit() else 1,
                        "char_start": sum(len(p) + 1 for p in paragraphs),
                    })

                paragraphs.append(text)

            full_text = "\n".join(paragraphs)

            return ParseResult(
                text=full_text,
                page_count=0,
                metadata={"parser": "python-docx", "headings": headings},
            )

        except Exception as e:
            logger.error("Failed to parse DOCX %s: %s", filename, e)
            return ParseResult(text="", page_count=0, success=False, error=str(e))
