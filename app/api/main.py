from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import config
from app.core.database import init_db
from app.core.logging import get_logger
from app.core.qdrant_client import ensure_collection_exists

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up: initialising database and Qdrant collection")
    await init_db()
    await ensure_collection_exists()
    yield
    from app.core.qdrant_client import _client

    if _client is not None:
        await _client.close()
    logger.info("Shutdown complete")


app = FastAPI(
    title="Multi-Agent Research & Synthesis API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
from app.api.routers import documents, evaluation, health, reports, research  # noqa: E402

app.include_router(health.router)
app.include_router(documents.router)
app.include_router(research.router)
app.include_router(reports.router)
app.include_router(evaluation.router)
