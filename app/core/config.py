from pydantic import BaseModel

from app.core.settings import get_env, get_env_bool, get_env_int


class AppConfig(BaseModel):
    # ── LLM Provider ─────────────────────────────────────────────
    llm_provider: str = get_env("LLM_PROVIDER", "openai")  # openai | anthropic
    openai_api_key: str = get_env("OPENAI_API_KEY")
    anthropic_api_key: str = get_env("ANTHROPIC_API_KEY")
    chat_model: str = get_env("CHAT_MODEL", "gpt-4o-mini")
    embedding_model: str = get_env("EMBEDDING_MODEL", "text-embedding-3-small")
    embedding_dimensions: int = get_env_int("EMBEDDING_DIMENSIONS", 1536)

    # ── PostgreSQL ───────────────────────────────────────────────
    database_url: str = get_env(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@localhost:5432/research_db",
    )
    database_url_sync: str = get_env(
        "DATABASE_URL_SYNC",
        "postgresql://postgres:postgres@localhost:5432/research_db",
    )

    # ── Qdrant ───────────────────────────────────────────────────
    qdrant_host: str = get_env("QDRANT_HOST", "localhost")
    qdrant_port: int = get_env_int("QDRANT_PORT", 6333)
    qdrant_collection: str = get_env("QDRANT_COLLECTION", "research_chunks")

    # ── Chunking ─────────────────────────────────────────────────
    chunk_size: int = get_env_int("CHUNK_SIZE", 512)
    chunk_overlap: int = get_env_int("CHUNK_OVERLAP", 64)
    chunk_strategy: str = get_env("CHUNK_STRATEGY", "heading")

    # ── Retrieval ────────────────────────────────────────────────
    retrieval_top_k: int = get_env_int("RETRIEVAL_TOP_K", 8)
    evidence_score_threshold: float = float(
        get_env("EVIDENCE_SCORE_THRESHOLD", "0.65")
    )

    # ── Research Orchestration ───────────────────────────────────
    max_review_retries: int = get_env_int("MAX_REVIEW_RETRIES", 3)
    max_subquestions: int = get_env_int("MAX_SUBQUESTIONS", 5)

    # ── Generation ───────────────────────────────────────────────
    max_response_tokens: int = get_env_int("MAX_RESPONSE_TOKENS", 4096)
    temperature: float = float(get_env("TEMPERATURE", "0.1"))

    # ── API ──────────────────────────────────────────────────────
    cors_origins: str = get_env("CORS_ORIGINS", "*")
    max_upload_size_mb: int = get_env_int("MAX_UPLOAD_SIZE_MB", 50)


config = AppConfig()


def get_config() -> AppConfig:
    return config
