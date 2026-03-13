"""OpenAI embedding provider implementation."""
from __future__ import annotations

from openai import AsyncOpenAI

from app.core.config import config
from app.core.logging import get_logger
from app.embeddings.base import EmbeddingProvider

logger = get_logger(__name__)

_BATCH_SIZE = 2048


class OpenAIEmbeddings(EmbeddingProvider):
    """Generate embeddings using OpenAI's text-embedding models."""

    def __init__(self):
        self.model_name = config.embedding_model
        self.dimensions = config.embedding_dimensions
        self._client = AsyncOpenAI(api_key=config.openai_api_key)

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        all_embeddings: list[list[float]] = []

        for i in range(0, len(texts), _BATCH_SIZE):
            batch = texts[i : i + _BATCH_SIZE]
            response = await self._client.embeddings.create(
                input=batch,
                model=self.model_name,
            )
            batch_embeddings = [item.embedding for item in response.data]
            all_embeddings.extend(batch_embeddings)

        return all_embeddings


_provider: EmbeddingProvider | None = None


def get_embedding_provider() -> EmbeddingProvider:
    """Get the singleton embedding provider."""
    global _provider
    if _provider is None:
        _provider = OpenAIEmbeddings()
        logger.info("Initialized OpenAI embedding provider: %s", config.embedding_model)
    return _provider
