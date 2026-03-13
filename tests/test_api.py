"""Tests for FastAPI endpoints (health and model-info only, no DB required)."""
import pytest
from httpx import ASGITransport, AsyncClient

from app.api.main import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_model_info(client):
    resp = await client.get("/model-info")
    assert resp.status_code == 200
    data = resp.json()
    assert "chat_model" in data
    assert "vector_store" in data
    assert data["vector_store"] == "qdrant"
