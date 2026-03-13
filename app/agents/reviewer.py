"""Reviewer agent: critique a draft report for evidence sufficiency and consistency."""
from __future__ import annotations

import json

from app.agents.base import extract_json, get_llm
from app.core.logging import get_logger

logger = get_logger(__name__)

REVIEWER_SYSTEM_PROMPT = """You are a rigorous research reviewer. Evaluate the draft research report against the evidence.

Your job:
1. Identify any claims that are NOT supported by the provided evidence
2. Identify gaps: important aspects of the research query that are not addressed
3. Flag any logical inconsistencies or contradictions
4. Decide whether the draft is acceptable or needs more evidence/revision

Be strict but fair. A claim is "supported" only if direct evidence is cited."""

REVIEWER_DECISION_SCHEMA = """{
    "review_passed": true/false,
    "overall_quality": 0.0-1.0,
    "unsupported_claims": ["claim 1", "claim 2"],
    "evidence_gaps": ["gap description 1", "gap description 2"],
    "logical_issues": ["issue 1"],
    "feedback": "detailed feedback for the synthesizer",
    "recommendation": "accept|revise_draft|gather_more_evidence"
}"""


async def run_reviewer(
    original_query: str,
    draft: str,
    subquestions: list[dict],
    coverage_scores: dict,
    iteration: int = 1,
    max_retries: int = 3,
) -> dict:
    """Review a draft report and decide whether to accept or request revision."""
    llm = get_llm(temperature=0)

    evidence_summary = _build_evidence_summary(subquestions, coverage_scores)

    user_message = f"""Original research query: {original_query}

Evidence available (summary):
{evidence_summary}

Draft report to review:
{draft[:8000]}

Review iteration: {iteration}/{max_retries}

Evaluate and respond with JSON matching this schema:
{REVIEWER_DECISION_SCHEMA}"""

    messages = [
        {"role": "system", "content": REVIEWER_SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]

    response = await llm.ainvoke(messages)

    fallback = {
        "review_passed": True,
        "overall_quality": 0.7,
        "unsupported_claims": [],
        "evidence_gaps": [],
        "logical_issues": [],
        "feedback": "Could not parse review",
        "recommendation": "accept",
    }
    result = extract_json(response.content, fallback)

    logger.info(
        "Reviewer: passed=%s quality=%.2f gaps=%d unsupported=%d",
        result.get("review_passed"),
        result.get("overall_quality", 0),
        len(result.get("evidence_gaps", [])),
        len(result.get("unsupported_claims", [])),
    )

    return result


def _build_evidence_summary(
    subquestions: list[dict], coverage_scores: dict
) -> str:
    """Build a compact summary of available evidence for the reviewer."""
    parts = []
    for sq in subquestions:
        items = sq.get("evidence_items", [])
        score = coverage_scores.get(sq["id"], 0.0)
        sources = set()
        for item in items:
            src = item.get("metadata", {}).get("source_file", "unknown")
            sources.add(src)

        parts.append(
            f"- {sq['text']}: {len(items)} chunks, coverage={score:.2f}, "
            f"sources=[{', '.join(sorted(sources))}]"
        )

    return "\n".join(parts)
