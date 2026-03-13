from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class ParseResult:
    """Result from parsing a document."""
    text: str
    page_count: int
    metadata: dict = field(default_factory=dict)
    success: bool = True
    error: str | None = None


class BaseParser(ABC):
    """Abstract base class for document parsers."""
    supported_extensions: list[str] = []

    @abstractmethod
    def parse(self, file_bytes: bytes, filename: str) -> ParseResult:
        ...

    @classmethod
    def can_handle(cls, filename: str) -> bool:
        ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        return ext in cls.supported_extensions
