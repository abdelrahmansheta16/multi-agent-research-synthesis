"""Health and model info endpoints."""
from __future__ import annotations

from fastapi import APIRouter

from app.core.config import config

router = APIRouter(tags=["health"])


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.get("/model-info")
async def model_info():
    return {
        "llm_provider": config.llm_provider,
        "chat_model": config.chat_model,
        "embedding_model": config.embedding_model,
        "vector_store": "qdrant",
        "qdrant_collection": config.qdrant_collection,
        "retrieval_top_k": config.retrieval_top_k,
        "max_review_retries": config.max_review_retries,
    }
