from __future__ import annotations

from app.core.logging import get_logger
from app.ingestion.parsers.base import BaseParser, ParseResult

logger = get_logger(__name__)


class HTMLParser(BaseParser):
    """Parse HTML files using BeautifulSoup."""
    supported_extensions = [".html", ".htm"]

    def parse(self, file_bytes: bytes, filename: str) -> ParseResult:
        try:
            from bs4 import BeautifulSoup

            try:
                html = file_bytes.decode("utf-8")
            except UnicodeDecodeError:
                html = file_bytes.decode("latin-1")

            soup = BeautifulSoup(html, "html.parser")

            # Remove script and style elements
            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()

            # Extract headings
            headings = []
            for level in range(1, 7):
                for heading in soup.find_all(f"h{level}"):
                    headings.append({
                        "text": heading.get_text(strip=True),
                        "level": level,
                    })

            text = soup.get_text(separator="\n", strip=True)

            return ParseResult(
                text=text,
                page_count=0,
                metadata={"parser": "beautifulsoup", "headings": headings},
            )

        except Exception as e:
            logger.error("Failed to parse HTML %s: %s", filename, e)
            return ParseResult(text="", page_count=0, success=False, error=str(e))
