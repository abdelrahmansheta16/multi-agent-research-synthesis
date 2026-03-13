"""ResearchState: the shared state schema for the multi-agent research graph."""
from __future__ import annotations

from typing import Annotated, Any

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


# ── Reducers ─────────────────────────────────────────────────────


def _append_list(existing: list, new: list) -> list:
    """Append new items to existing list (for evidence accumulation)."""
    return existing + new


def _replace(_existing: Any, new: Any) -> Any:
    """Always take the latest value."""
    return new


# ── Sub-state ────────────────────────────────────────────────────


class SubquestionState(TypedDict):
    id: str
    text: str
    order_index: int
    search_queries: list[str]
    evidence_items: list[dict]
    coverage_score: float


# ── Main state ───────────────────────────────────────────────────


class ResearchState(TypedDict):
    # ── Input ────────────────────────────────────────────────────
    run_id: str
    session_id: str
    original_query: str

    # ── Planning output ──────────────────────────────────────────
    report_structure: dict
    subquestions: Annotated[list[SubquestionState], _replace]

    # ── Evidence accumulation ────────────────────────────────────
    evidence_sets: Annotated[list[dict], _append_list]

    # ── Evidence scoring ─────────────────────────────────────────
    coverage_scores: dict
    overall_coverage: float

    # ── Synthesis output ─────────────────────────────────────────
    current_draft: str
    draft_citations: list[dict]
    drafts_history: Annotated[list[dict], _append_list]

    # ── Review output ────────────────────────────────────────────
    review_passed: bool
    review_feedback: str
    evidence_gaps: list[str]
    unsupported_claims: list[str]

    # ── Finalization output ──────────────────────────────────────
    final_report: dict | None

    # ── Control flow ─────────────────────────────────────────────
    retry_count: int
    max_retries: int
    current_node: str
    error: str | None

    # ── LangGraph internals ──────────────────────────────────────
    messages: Annotated[list[BaseMessage], add_messages]
