"""Document chunking strategies with metadata inheritance."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import tiktoken


@dataclass
class Chunk:
    """A single chunk of text with its metadata."""
    content: str
    chunk_index: int
    token_count: int
    metadata: dict = field(default_factory=dict)


@dataclass
class ChunkerConfig:
    """Configuration for the chunking strategy."""
    size: int = 512
    overlap: int = 64
    strategy: str = "recursive"  # recursive | heading


_encoder: tiktoken.Encoding | None = None


def _get_encoder() -> tiktoken.Encoding:
    global _encoder
    if _encoder is None:
        _encoder = tiktoken.encoding_for_model("gpt-4o-mini")
    return _encoder


def count_tokens(text: str) -> int:
    """Count tokens using tiktoken."""
    return len(_get_encoder().encode(text))


def chunk_text(
    text: str,
    config: ChunkerConfig | None = None,
    document_metadata: dict | None = None,
) -> list[Chunk]:
    if not text or not text.strip():
        return []

    config = config or ChunkerConfig()
    doc_meta = document_metadata or {}

    if config.strategy == "heading":
        raw_chunks = _heading_aware_split(text, config.size, config.overlap)
    else:
        raw_chunks = _recursive_split(text, config.size, config.overlap)

    chunks = []
    for i, (content, chunk_meta) in enumerate(raw_chunks):
        metadata = {**doc_meta, **chunk_meta}
        chunks.append(Chunk(
            content=content,
            chunk_index=i,
            token_count=count_tokens(content),
            metadata=metadata,
        ))

    return chunks


def _recursive_split(
    text: str, max_tokens: int, overlap_tokens: int,
) -> list[tuple[str, dict]]:
    paragraphs = re.split(r"\n\n+", text)
    paragraphs = [p.strip() for p in paragraphs if p.strip()]

    result_chunks: list[tuple[str, dict]] = []
    current_parts: list[str] = []
    current_tokens = 0

    for para in paragraphs:
        para_tokens = count_tokens(para)

        if para_tokens > max_tokens:
            if current_parts:
                result_chunks.append(("\n\n".join(current_parts), {}))
                current_parts = _get_overlap_parts(current_parts, overlap_tokens)
                current_tokens = sum(count_tokens(p) for p in current_parts)
            sentence_chunks = _split_by_sentences(para, max_tokens, overlap_tokens)
            result_chunks.extend(sentence_chunks)
            continue

        if current_tokens + para_tokens > max_tokens and current_parts:
            result_chunks.append(("\n\n".join(current_parts), {}))
            current_parts = _get_overlap_parts(current_parts, overlap_tokens)
            current_tokens = sum(count_tokens(p) for p in current_parts)

        current_parts.append(para)
        current_tokens += para_tokens

    if current_parts:
        result_chunks.append(("\n\n".join(current_parts), {}))

    return result_chunks


def _split_by_sentences(
    text: str, max_tokens: int, overlap_tokens: int,
) -> list[tuple[str, dict]]:
    sentences = re.split(r"(?<=[.!?])\s+", text)
    sentences = [s.strip() for s in sentences if s.strip()]

    result: list[tuple[str, dict]] = []
    current: list[str] = []
    current_tokens = 0

    for sentence in sentences:
        s_tokens = count_tokens(sentence)

        if s_tokens > max_tokens:
            if current:
                result.append((" ".join(current), {}))
                current = []
                current_tokens = 0
            char_chunks = _split_by_chars(sentence, max_tokens, overlap_tokens)
            result.extend(char_chunks)
            continue

        if current_tokens + s_tokens > max_tokens and current:
            result.append((" ".join(current), {}))
            current = _get_overlap_parts(current, overlap_tokens)
            current_tokens = sum(count_tokens(s) for s in current)

        current.append(sentence)
        current_tokens += s_tokens

    if current:
        result.append((" ".join(current), {}))

    return result


def _split_by_chars(
    text: str, max_tokens: int, overlap_tokens: int,
) -> list[tuple[str, dict]]:
    encoder = _get_encoder()
    tokens = encoder.encode(text)

    result: list[tuple[str, dict]] = []
    start = 0
    step = max(1, max_tokens - overlap_tokens)

    while start < len(tokens):
        end = min(start + max_tokens, len(tokens))
        chunk_text = encoder.decode(tokens[start:end])
        result.append((chunk_text, {}))
        start += step

    return result


def _get_overlap_parts(parts: list[str], overlap_tokens: int) -> list[str]:
    if not parts or overlap_tokens <= 0:
        return []

    overlap_parts: list[str] = []
    total = 0
    for part in reversed(parts):
        t = count_tokens(part)
        if total + t > overlap_tokens:
            break
        overlap_parts.insert(0, part)
        total += t

    return overlap_parts


def _heading_aware_split(
    text: str, max_tokens: int, overlap_tokens: int,
) -> list[tuple[str, dict]]:
    heading_pattern = re.compile(
        r"^(#{1,6})\s+(.+)$|^([A-Z][A-Z\s]{2,}[A-Z])$", re.MULTILINE
    )

    sections: list[tuple[str, dict]] = []
    current_heading = ""
    last_pos = 0

    for match in heading_pattern.finditer(text):
        section_text = text[last_pos:match.start()].strip()
        if section_text:
            sections.append((section_text, {"heading": current_heading}))

        if match.group(1):
            current_heading = match.group(2).strip()
        else:
            current_heading = match.group(3).strip()

        last_pos = match.end()

    remaining = text[last_pos:].strip()
    if remaining:
        sections.append((remaining, {"heading": current_heading}))

    result: list[tuple[str, dict]] = []
    for section_text, meta in sections:
        if count_tokens(section_text) <= max_tokens:
            result.append((section_text, meta))
        else:
            sub_chunks = _recursive_split(section_text, max_tokens, overlap_tokens)
            for content, sub_meta in sub_chunks:
                result.append((content, {**meta, **sub_meta}))

    return result
