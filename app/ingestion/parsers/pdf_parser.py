from __future__ import annotations

import io

from app.core.logging import get_logger
from app.ingestion.parsers.base import BaseParser, ParseResult

logger = get_logger(__name__)


class PDFParser(BaseParser):
    """Parse PDF files using pdfplumber with PyMuPDF fallback."""
    supported_extensions = [".pdf"]

    def parse(self, file_bytes: bytes, filename: str) -> ParseResult:
        # Try pdfplumber first
        try:
            return self._parse_pdfplumber(file_bytes, filename)
        except Exception as e:
            logger.warning("pdfplumber failed for %s: %s, trying PyMuPDF", filename, e)

        # Fallback to PyMuPDF
        try:
            return self._parse_pymupdf(file_bytes, filename)
        except Exception as e:
            logger.error("Both PDF parsers failed for %s: %s", filename, e)
            return ParseResult(
                text="",
                page_count=0,
                success=False,
                error=f"Failed to parse PDF: {e}",
            )

    def _parse_pdfplumber(self, file_bytes: bytes, filename: str) -> ParseResult:
        import pdfplumber

        pages_text = []
        page_boundaries = []

        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            page_count = len(pdf.pages)
            for i, page in enumerate(pdf.pages):
                text = page.extract_text() or ""
                if text.strip():
                    page_boundaries.append({"page": i + 1, "char_start": sum(len(t) for t in pages_text)})
                    pages_text.append(text)

        full_text = "\n\n".join(pages_text)
        return ParseResult(
            text=full_text,
            page_count=page_count,
            metadata={"parser": "pdfplumber", "page_boundaries": page_boundaries},
        )

    def _parse_pymupdf(self, file_bytes: bytes, filename: str) -> ParseResult:
        import fitz  # PyMuPDF

        pages_text = []
        page_boundaries = []

        doc = fitz.open(stream=file_bytes, filetype="pdf")
        page_count = len(doc)
        for i, page in enumerate(doc):
            text = page.get_text()
            if text.strip():
                page_boundaries.append({"page": i + 1, "char_start": sum(len(t) for t in pages_text)})
                pages_text.append(text)
        doc.close()

        full_text = "\n\n".join(pages_text)
        return ParseResult(
            text=full_text,
            page_count=page_count,
            metadata={"parser": "pymupdf", "page_boundaries": page_boundaries},
        )
