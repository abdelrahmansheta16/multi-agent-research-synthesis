"""Qdrant vector store operations: upsert, search, delete."""
from __future__ import annotations

from qdrant_client.models import (
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    ScoredPoint,
)

from app.core.config import config
from app.core.logging import get_logger
from app.core.qdrant_client import get_qdrant_client

logger = get_logger(__name__)

_BATCH_SIZE = 100


async def upsert_chunks(chunks: list[dict]) -> int:
    """Upsert chunk vectors and payloads into Qdrant.

    Each chunk dict must have: id, document_id, chunk_index, content,
    embedding (list[float]), token_count, metadata.
    """
    client = await get_qdrant_client()
    points = []
    for chunk in chunks:
        payload = {
            "document_id": str(chunk["document_id"]),
            "chunk_index": chunk["chunk_index"],
            "content": chunk["content"],
            "token_count": chunk["token_count"],
            **chunk.get("metadata", {}),
        }
        points.append(
            PointStruct(
                id=chunk["id"],
                vector=chunk["embedding"],
                payload=payload,
            )
        )

    for i in range(0, len(points), _BATCH_SIZE):
        await client.upsert(
            collection_name=config.qdrant_collection,
            points=points[i : i + _BATCH_SIZE],
            wait=True,
        )

    logger.info("Upserted %d points to Qdrant collection %s", len(points), config.qdrant_collection)
    return len(points)


async def similarity_search(
    query_embedding: list[float],
    top_k: int = 8,
    score_threshold: float = 0.65,
    payload_filter: dict | None = None,
) -> list[dict]:
    """Dense cosine search with optional payload filter."""
    client = await get_qdrant_client()
    qdrant_filter = _build_filter(payload_filter) if payload_filter else None

    results: list[ScoredPoint] = await client.search(
        collection_name=config.qdrant_collection,
        query_vector=query_embedding,
        limit=top_k,
        score_threshold=score_threshold,
        query_filter=qdrant_filter,
        with_payload=True,
    )
    return [_scored_point_to_dict(r) for r in results]


async def delete_document_chunks(document_id: str) -> int:
    """Delete all chunks belonging to a document."""
    client = await get_qdrant_client()
    result = await client.delete(
        collection_name=config.qdrant_collection,
        points_selector=Filter(
            must=[FieldCondition(key="document_id", match=MatchValue(value=str(document_id)))]
        ),
    )
    logger.info("Deleted chunks for document %s", document_id)
    return getattr(result, "deleted", 0)


async def get_collection_info() -> dict:
    """Return info about the Qdrant collection."""
    client = await get_qdrant_client()
    info = await client.get_collection(config.qdrant_collection)
    return {
        "name": config.qdrant_collection,
        "vectors_count": info.vectors_count,
        "points_count": info.points_count,
    }


def _build_filter(filter_dict: dict) -> Filter:
    """Convert simple {key: value} dict to Qdrant Filter."""
    conditions = [
        FieldCondition(key=k, match=MatchValue(value=v))
        for k, v in filter_dict.items()
    ]
    return Filter(must=conditions)


def _scored_point_to_dict(point: ScoredPoint) -> dict:
    return {
        "id": str(point.id),
        "similarity": point.score,
        "content": point.payload.get("content", ""),
        "document_id": point.payload.get("document_id"),
        "chunk_index": point.payload.get("chunk_index"),
        "metadata": {
            k: v
            for k, v in point.payload.items()
            if k not in ("content", "document_id", "chunk_index")
        },
    }
