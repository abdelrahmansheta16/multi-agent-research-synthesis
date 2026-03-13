from __future__ import annotations

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, VectorParams

from app.core.config import config

_client: AsyncQdrantClient | None = None


async def get_qdrant_client() -> AsyncQdrantClient:
    global _client
    if _client is None:
        _client = AsyncQdrantClient(
            host=config.qdrant_host, port=config.qdrant_port
        )
    return _client


async def ensure_collection_exists() -> None:
    """Create the vector collection if it does not already exist."""
    client = await get_qdrant_client()
    collections = await client.get_collections()
    names = [c.name for c in collections.collections]
    if config.qdrant_collection not in names:
        await client.create_collection(
            collection_name=config.qdrant_collection,
            vectors_config=VectorParams(
                size=config.embedding_dimensions,
                distance=Distance.COSINE,
            ),
        )
