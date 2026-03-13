"""Conditional edge routing functions for the research graph."""
from __future__ import annotations

from langgraph.graph import END

from app.orchestration.state import ResearchState


def route_after_intake(state: ResearchState) -> str:
    """Route after task intake: proceed to planning or end on error."""
    if state.get("error"):
        return END
    return "planning"


def route_after_review(state: ResearchState) -> str:
    """Route after review: finalize, retry, or end.

    - If review passed: finalize the output.
    - If retry budget remaining: loop back to search_query_generation.
    - If retries exhausted: end (finalize with best draft).
    """
    if state.get("review_passed"):
        return "finalize_output"

    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 3)

    if retry_count >= max_retries:
        # Exhausted retries — finalize with what we have
        return "finalize_output"

    return "search_query_generation"
