"""Retriever agent: execute vector searches for a subquestion's queries."""
from __future__ import annotations

from app.core.config import config
from app.core.logging import get_logger
from app.embeddings.openai_embeddings import get_embedding_provider
from app.vectorstore.qdrant_store import similarity_search

logger = get_logger(__name__)


async def run_retriever_for_subquestion(
    subquestion: dict,
    top_k_per_query: int | None = None,
    score_threshold: float | None = None,
) -> dict:
    """Retrieve and deduplicate evidence for one subquestion across all its queries."""
    top_k = top_k_per_query or config.retrieval_top_k
    threshold = score_threshold or config.evidence_score_threshold
    provider = get_embedding_provider()
    all_items: dict[str, dict] = {}  # chunk_id -> item (dedup by highest score)

    for query in subquestion.get("search_queries", [subquestion["text"]]):
        embedding = await provider.embed_query(query)
        results = await similarity_search(
            query_embedding=embedding,
            top_k=top_k,
            score_threshold=threshold,
        )
        for item in results:
            chunk_id = item["id"]
            if chunk_id not in all_items or item["similarity"] > all_items[chunk_id]["similarity"]:
                all_items[chunk_id] = item

    items = sorted(all_items.values(), key=lambda x: x["similarity"], reverse=True)

    logger.info(
        "Retriever: subquestion=%s queries=%d unique_chunks=%d",
        subquestion["id"],
        len(subquestion.get("search_queries", [])),
        len(items),
    )

    return {
        "subquestion_id": subquestion["id"],
        "items": items,
        "query_count": len(subquestion.get("search_queries", [])),
        "unique_chunks": len(items),
    }
