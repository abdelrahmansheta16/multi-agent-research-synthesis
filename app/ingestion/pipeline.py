"""Document ingestion pipeline: parse -> clean -> chunk -> embed -> store."""
from __future__ import annotations

import hashlib
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import config
from app.core.logging import get_logger
from app.ingestion.parsers.base import BaseParser
from app.ingestion.parsers.pdf_parser import PDFParser
from app.ingestion.parsers.docx_parser import DocxParser
from app.ingestion.parsers.txt_parser import TxtParser
from app.ingestion.parsers.markdown_parser import MarkdownParser
from app.ingestion.parsers.html_parser import HTMLParser
from app.ingestion.cleaner import clean_text
from app.ingestion.chunker import chunk_text, ChunkerConfig
from app.models.document import Document

logger = get_logger(__name__)

PARSERS: list[BaseParser] = [
    PDFParser(),
    DocxParser(),
    TxtParser(),
    MarkdownParser(),
    HTMLParser(),
]

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md", ".markdown", ".html", ".htm"}


def _get_parser(filename: str) -> BaseParser | None:
    for parser in PARSERS:
        if parser.can_handle(filename):
            return parser
    return None


def _get_file_type(filename: str) -> str:
    if "." in filename:
        return filename.rsplit(".", 1)[-1].lower()
    return "unknown"


async def ingest_document(
    file_bytes: bytes,
    filename: str,
    file_size: int,
    db: AsyncSession,
    tags: list[str] | None = None,
) -> dict:
    """Full ingestion pipeline: parse -> clean -> chunk -> embed -> store.

    Returns dict with document_id, filename, file_type, chunk_count, status.
    """
    # Validate file size
    max_bytes = config.max_upload_size_mb * 1024 * 1024
    if file_size > max_bytes:
        raise ValueError(f"File size {file_size} exceeds maximum {config.max_upload_size_mb}MB")

    # Validate file type
    file_type = _get_file_type(filename)
    ext = "." + file_type
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: {file_type}")

    parser = _get_parser(filename)
    if parser is None:
        raise ValueError(f"No parser available for: {filename}")

    # 1. Parse
    logger.info("Parsing %s (%s)", filename, file_type)
    result = parser.parse(file_bytes, filename)
    if not result.success:
        raise ValueError(f"Failed to parse {filename}: {result.error}")
    if not result.text.strip():
        raise ValueError(f"No text content extracted from {filename}")

    # 2. Clean
    cleaned_text = clean_text(result.text)

    # 3. Content hash for deduplication
    content_hash = hashlib.sha256(cleaned_text.encode("utf-8")).hexdigest()

    existing = await db.execute(
        select(Document.id).where(Document.content_hash == content_hash)
    )
    if existing.scalar_one_or_none():
        raise ValueError(f"Duplicate document detected (hash: {content_hash[:12]}...)")

    # 4. Store document record in PostgreSQL
    document_id = uuid.uuid4()
    doc = Document(
        id=document_id,
        filename=filename,
        file_type=file_type,
        file_size_bytes=file_size,
        content_hash=content_hash,
        page_count=result.page_count,
        tags=tags or [],
        metadata_={
            "parser": result.metadata.get("parser", "unknown"),
            "headings": result.metadata.get("headings", []),
        },
        raw_text=cleaned_text,
    )
    db.add(doc)
    await db.flush()
    logger.info("Stored document %s with ID %s", filename, document_id)

    # 5. Chunk
    chunker_config = ChunkerConfig(
        size=config.chunk_size,
        overlap=config.chunk_overlap,
        strategy=config.chunk_strategy,
    )
    doc_metadata = {
        "source_file": filename,
        "document_id": str(document_id),
        "file_type": file_type,
    }

    page_boundaries = result.metadata.get("page_boundaries", [])
    chunks = chunk_text(cleaned_text, chunker_config, doc_metadata)

    if page_boundaries:
        _assign_page_numbers(chunks, cleaned_text, page_boundaries)

    logger.info("Created %d chunks for %s", len(chunks), filename)

    # 6. Generate embeddings
    from app.embeddings.openai_embeddings import get_embedding_provider

    provider = get_embedding_provider()
    chunk_texts = [c.content for c in chunks]
    embeddings = await provider.embed_texts(chunk_texts)

    # 7. Upsert chunks to Qdrant
    from app.vectorstore.qdrant_store import upsert_chunks

    chunk_records = []
    for chunk, embedding in zip(chunks, embeddings):
        chunk_records.append({
            "id": str(uuid.uuid4()),
            "document_id": str(document_id),
            "chunk_index": chunk.chunk_index,
            "content": chunk.content,
            "embedding": embedding,
            "token_count": chunk.token_count,
            "metadata": chunk.metadata,
        })

    await upsert_chunks(chunk_records)

    # Update chunk count on document
    doc.chunk_count = len(chunks)
    await db.commit()

    logger.info("Indexed %d chunks for document %s", len(chunks), document_id)

    return {
        "document_id": str(document_id),
        "filename": filename,
        "file_type": file_type,
        "chunk_count": len(chunks),
        "status": "indexed",
    }


def _assign_page_numbers(
    chunks: list, full_text: str, page_boundaries: list[dict]
) -> None:
    if not page_boundaries:
        return

    for chunk in chunks:
        pos = full_text.find(chunk.content[:100])
        if pos < 0:
            continue

        page_num = page_boundaries[0].get("page", 1)
        for boundary in page_boundaries:
            if boundary["char_start"] <= pos:
                page_num = boundary["page"]
            else:
                break

        chunk.metadata["page_number"] = page_num


async def delete_document(document_id: str, db: AsyncSession) -> bool:
    """Delete a document and all its chunks."""
    from app.vectorstore.qdrant_store import delete_document_chunks

    doc = await db.get(Document, document_id)
    if not doc:
        return False

    await delete_document_chunks(document_id)
    await db.delete(doc)
    await db.commit()
    logger.info("Deleted document %s", document_id)
    return True


async def reindex_document(document_id: str, db: AsyncSession) -> dict:
    """Re-chunk and re-embed an existing document."""
    doc = await db.get(Document, document_id)
    if not doc:
        raise ValueError(f"Document {document_id} not found")

    from app.vectorstore.qdrant_store import delete_document_chunks

    await delete_document_chunks(str(document_id))

    chunker_config = ChunkerConfig(
        size=config.chunk_size,
        overlap=config.chunk_overlap,
        strategy=config.chunk_strategy,
    )
    doc_metadata = {
        "source_file": doc.filename,
        "document_id": str(document_id),
        "file_type": doc.file_type,
    }

    chunks = chunk_text(doc.raw_text, chunker_config, doc_metadata)

    from app.embeddings.openai_embeddings import get_embedding_provider

    provider = get_embedding_provider()
    embeddings = await provider.embed_texts([c.content for c in chunks])

    from app.vectorstore.qdrant_store import upsert_chunks

    chunk_records = []
    for chunk, embedding in zip(chunks, embeddings):
        chunk_records.append({
            "id": str(uuid.uuid4()),
            "document_id": str(document_id),
            "chunk_index": chunk.chunk_index,
            "content": chunk.content,
            "embedding": embedding,
            "token_count": chunk.token_count,
            "metadata": chunk.metadata,
        })

    await upsert_chunks(chunk_records)

    doc.chunk_count = len(chunks)
    await db.commit()

    logger.info("Re-indexed document %s: %d chunks", document_id, len(chunks))
    return {
        "document_id": str(document_id),
        "chunk_count": len(chunks),
        "status": "reindexed",
    }
