"""Tests for document parsing and chunking."""
import pytest

from app.ingestion.parsers.txt_parser import TxtParser
from app.ingestion.parsers.markdown_parser import MarkdownParser
from app.ingestion.cleaner import clean_text
from app.ingestion.chunker import chunk_text, ChunkerConfig, count_tokens


class TestTxtParser:
    def test_parse_utf8(self):
        parser = TxtParser()
        result = parser.parse(b"Hello, world!", "test.txt")
        assert result.success
        assert result.text == "Hello, world!"

    def test_parse_latin1_fallback(self):
        parser = TxtParser()
        text = "caf\xe9".encode("latin-1")
        result = parser.parse(text, "test.txt")
        assert result.success
        assert "caf" in result.text


class TestMarkdownParser:
    def test_extract_headings(self):
        parser = MarkdownParser()
        md = b"# Title\n\nSome text\n\n## Section\n\nMore text"
        result = parser.parse(md, "test.md")
        assert result.success
        assert len(result.metadata["headings"]) == 2
        assert result.metadata["headings"][0]["level"] == 1


class TestCleaner:
    def test_smart_quotes(self):
        text = "\u201cHello\u201d \u2018world\u2019"
        cleaned = clean_text(text)
        assert '"Hello" \'world\'' == cleaned

    def test_collapse_whitespace(self):
        text = "hello   world\n\n\n\n\nparagraph"
        cleaned = clean_text(text)
        assert "hello world\n\nparagraph" == cleaned


class TestChunker:
    def test_chunk_creates_chunks(self, sample_text):
        config = ChunkerConfig(size=50, overlap=10, strategy="recursive")
        chunks = chunk_text(sample_text, config)
        assert len(chunks) > 0
        for chunk in chunks:
            assert chunk.content
            assert chunk.token_count > 0

    def test_chunk_respects_max_tokens(self, sample_text):
        config = ChunkerConfig(size=30, overlap=5, strategy="recursive")
        chunks = chunk_text(sample_text, config)
        for chunk in chunks:
            # Allow some slack for boundary effects
            assert chunk.token_count <= config.size + 10

    def test_heading_strategy(self):
        text = "# Intro\n\nSome intro text.\n\n# Methods\n\nSome methods text."
        config = ChunkerConfig(size=100, overlap=0, strategy="heading")
        chunks = chunk_text(text, config)
        assert len(chunks) >= 2

    def test_empty_text(self):
        chunks = chunk_text("", ChunkerConfig())
        assert chunks == []

    def test_metadata_inheritance(self):
        text = "A short paragraph of text for testing."
        config = ChunkerConfig(size=100)
        chunks = chunk_text(text, config, {"source_file": "test.txt"})
        assert chunks[0].metadata["source_file"] == "test.txt"


class TestTokenCounter:
    def test_count_tokens(self):
        tokens = count_tokens("Hello, world!")
        assert tokens > 0
        assert isinstance(tokens, int)
