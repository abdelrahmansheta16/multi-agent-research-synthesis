"""Pydantic v2 request/response schemas for the API."""
from __future__ import annotations

from pydantic import BaseModel, Field


# ── Documents ────────────────────────────────────────────────────


class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    file_type: str
    chunk_count: int
    status: str


class DocumentResponse(BaseModel):
    id: str
    filename: str
    file_type: str
    file_size_bytes: int | None
    chunk_count: int
    tags: list[str]
    status: str
    created_at: str


# ── Research ─────────────────────────────────────────────────────


class ResearchRequest(BaseModel):
    query: str
    session_id: str | None = None
    format: str = "markdown"
    max_subquestions: int = Field(default=5, ge=1, le=8)


class ResearchRunResponse(BaseModel):
    run_id: str
    session_id: str
    status: str = "pending"


class SubquestionStatus(BaseModel):
    id: str
    text: str
    query_count: int
    evidence_count: int
    coverage_score: float


class ResearchRunStatus(BaseModel):
    run_id: str
    session_id: str
    status: str
    current_node: str | None
    retry_count: int
    subquestions: list[SubquestionStatus]
    created_at: str
    updated_at: str


# ── Reports ──────────────────────────────────────────────────────


class ReportResponse(BaseModel):
    report_id: str
    run_id: str
    title: str
    executive_summary: str
    body: str
    format: str
    citations: list[dict]
    word_count: int
    created_at: str


class ReportListItem(BaseModel):
    id: str
    run_id: str
    title: str
    word_count: int | None
    created_at: str


# ── Evaluation ───────────────────────────────────────────────────


class EvaluationResponse(BaseModel):
    run_id: str
    evaluation_id: str
    gate_passed: bool
    scores: dict
    thresholds: dict
