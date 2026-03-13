"""Searcher agent: generate and rewrite search queries for each subquestion."""
from __future__ import annotations

import json

from app.agents.base import extract_json, get_llm
from app.core.logging import get_logger

logger = get_logger(__name__)

SEARCHER_SYSTEM_PROMPT = """You are a research search specialist. For each subquestion, generate
{queries_per_subquestion} diverse search queries that will retrieve different but relevant evidence.

If evidence gaps are provided, generate additional targeted queries to fill those gaps.

Respond ONLY with valid JSON:
{{
    "subquestion_queries": [
        {{
            "subquestion_id": "sq_1",
            "queries": ["query 1", "query 2", "query 3"]
        }}
    ]
}}"""


async def run_searcher(
    subquestions: list[dict],
    evidence_gaps: list[str] | None = None,
    retry_count: int = 0,
    queries_per_subquestion: int = 3,
) -> dict:
    """Generate search queries for each subquestion."""
    llm = get_llm(temperature=0.3)

    gap_context = ""
    if evidence_gaps and retry_count > 0:
        gap_context = "\n\nEvidence gaps to address:\n" + "\n".join(
            f"- {g}" for g in evidence_gaps
        )

    subq_text = json.dumps(
        [{"id": sq["id"], "text": sq["text"]} for sq in subquestions],
        indent=2,
    )

    prompt = SEARCHER_SYSTEM_PROMPT.format(
        queries_per_subquestion=queries_per_subquestion
    )
    user_message = f"Subquestions:\n{subq_text}{gap_context}"

    messages = [
        {"role": "system", "content": prompt},
        {"role": "user", "content": user_message},
    ]

    response = await llm.ainvoke(messages)

    fallback = {
        "subquestion_queries": [
            {"subquestion_id": sq["id"], "queries": [sq["text"]]}
            for sq in subquestions
        ]
    }
    result = extract_json(response.content, fallback)

    total_queries = sum(
        len(sq["queries"]) for sq in result.get("subquestion_queries", [])
    )
    logger.info(
        "Searcher generated %d queries for %d subquestions (retry=%d)",
        total_queries,
        len(subquestions),
        retry_count,
    )
    return result
