"""Node functions for the research graph.

Each node is a thin wrapper that delegates to the appropriate agent
and returns a partial state update dict.
"""
from __future__ import annotations

from app.core.config import config
from app.core.logging import get_logger
from app.orchestration.state import ResearchState

logger = get_logger(__name__)


async def task_intake_node(state: ResearchState) -> dict:
    """Validate and initialise the research run."""
    logger.info("task_intake: run_id=%s query=%s", state["run_id"], state["original_query"][:80])

    query = state.get("original_query", "").strip()
    if not query:
        return {"error": "Empty research query", "current_node": "task_intake"}

    return {
        "current_node": "task_intake",
        "retry_count": 0,
        "max_retries": config.max_review_retries,
        "evidence_sets": [],
        "drafts_history": [],
        "messages": [],
        "error": None,
    }


async def planning_node(state: ResearchState) -> dict:
    """Decompose the research query into subquestions and plan report structure."""
    from app.agents.planner import run_planner

    logger.info("planning: query=%s", state["original_query"][:80])

    result = await run_planner(
        query=state["original_query"],
        max_subquestions=config.max_subquestions,
    )

    subquestions = [
        {
            "id": sq["id"],
            "text": sq["text"],
            "order_index": sq["order_index"],
            "search_queries": [],
            "evidence_items": [],
            "coverage_score": 0.0,
        }
        for sq in result["subquestions"]
    ]

    return {
        "current_node": "planning",
        "report_structure": result["report_structure"],
        "subquestions": subquestions,
    }


async def search_query_generation_node(state: ResearchState) -> dict:
    """Generate search queries for each subquestion."""
    from app.agents.searcher import run_searcher

    logger.info("search_query_generation: retry=%d", state.get("retry_count", 0))

    result = await run_searcher(
        subquestions=state["subquestions"],
        evidence_gaps=state.get("evidence_gaps", []),
        retry_count=state.get("retry_count", 0),
    )

    query_map = {
        sq["subquestion_id"]: sq["queries"]
        for sq in result["subquestion_queries"]
    }

    updated_subquestions = [
        {**sq, "search_queries": query_map.get(sq["id"], [sq["text"]])}
        for sq in state["subquestions"]
    ]

    return {
        "current_node": "search_query_generation",
        "subquestions": updated_subquestions,
    }


async def retrieval_node(state: ResearchState) -> dict:
    """Retrieve evidence for all subquestions in parallel."""
    import asyncio

    from app.agents.retriever import run_retriever_for_subquestion

    logger.info("retrieval: %d subquestions", len(state["subquestions"]))

    tasks = [
        run_retriever_for_subquestion(sq)
        for sq in state["subquestions"]
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    updated_subquestions = list(state["subquestions"])
    new_evidence_sets = []
    current_iteration = state.get("retry_count", 0) + 1

    for i, (sq, result) in enumerate(zip(updated_subquestions, results)):
        if isinstance(result, Exception):
            logger.error("Retrieval failed for subquestion %s: %s", sq["id"], result)
            continue
        updated_subquestions[i] = {**sq, "evidence_items": result["items"]}
        new_evidence_sets.append({
            "subquestion_id": sq["id"],
            "iteration": current_iteration,
            "items": result["items"],
        })

    return {
        "current_node": "retrieval",
        "subquestions": updated_subquestions,
        "evidence_sets": new_evidence_sets,
    }


async def evidence_scoring_node(state: ResearchState) -> dict:
    """Score evidence relevance per subquestion and compute coverage."""
    import json

    from app.agents.base import extract_json, get_llm

    logger.info("evidence_scoring: scoring evidence for %d subquestions", len(state["subquestions"]))

    llm = get_llm(temperature=0)
    coverage_scores = {}

    scoring_prompt = """Rate the relevance of these evidence chunks to the subquestion.
For each chunk, assign a relevance score 0.0-1.0.

Subquestion: {subquestion}

Evidence chunks:
{chunks_json}

Respond with JSON: {{"scores": [{{"chunk_id": "...", "relevance": 0.0}}]}}"""

    for sq in state["subquestions"]:
        if not sq["evidence_items"]:
            coverage_scores[sq["id"]] = 0.0
            continue

        chunks_json = json.dumps(
            [
                {"chunk_id": item["id"], "content": item["content"][:300]}
                for item in sq["evidence_items"][:10]
            ],
            indent=2,
        )
        prompt = scoring_prompt.format(
            subquestion=sq["text"], chunks_json=chunks_json
        )
        response = await llm.ainvoke(prompt)
        scores_data = extract_json(response.content, {"scores": []})
        score_map = {
            s["chunk_id"]: s["relevance"]
            for s in scores_data.get("scores", [])
        }

        for item in sq["evidence_items"]:
            item["relevance_score"] = score_map.get(
                item["id"], item.get("similarity", 0.5)
            )

        high_quality = [
            it for it in sq["evidence_items"]
            if it.get("relevance_score", 0) > 0.6
        ]
        coverage_scores[sq["id"]] = min(
            1.0, len(high_quality) / max(1, len(sq["evidence_items"]))
        )

    overall = sum(coverage_scores.values()) / max(1, len(coverage_scores))

    return {
        "current_node": "evidence_scoring",
        "coverage_scores": coverage_scores,
        "overall_coverage": overall,
        "subquestions": state["subquestions"],
    }


async def synthesis_node(state: ResearchState) -> dict:
    """Synthesize a draft report from the collected evidence."""
    from app.agents.synthesizer import run_synthesizer

    iteration = state.get("retry_count", 0) + 1
    logger.info("synthesis: iteration=%d", iteration)

    result = await run_synthesizer(
        original_query=state["original_query"],
        subquestions=state["subquestions"],
        report_structure=state["report_structure"],
        previous_feedback=state.get("review_feedback"),
        iteration=iteration,
    )

    draft_record = {
        "iteration": iteration,
        "content": result["draft_markdown"],
        "review_feedback": None,
        "review_passed": None,
    }

    return {
        "current_node": "synthesis",
        "current_draft": result["draft_markdown"],
        "draft_citations": result["citations"],
        "drafts_history": [draft_record],
    }


async def review_node(state: ResearchState) -> dict:
    """Review the draft for evidence sufficiency and logical consistency."""
    from app.agents.reviewer import run_reviewer

    logger.info("review: checking draft (iteration %d)", state.get("retry_count", 0) + 1)

    result = await run_reviewer(
        original_query=state["original_query"],
        draft=state["current_draft"],
        subquestions=state["subquestions"],
        coverage_scores=state.get("coverage_scores", {}),
        iteration=state.get("retry_count", 0) + 1,
        max_retries=state.get("max_retries", 3),
    )

    new_retry_count = state.get("retry_count", 0) + (
        0 if result["review_passed"] else 1
    )

    return {
        "current_node": "review",
        "review_passed": result["review_passed"],
        "review_feedback": result["feedback"],
        "evidence_gaps": result["evidence_gaps"],
        "unsupported_claims": result["unsupported_claims"],
        "retry_count": new_retry_count,
    }


async def finalize_output_node(state: ResearchState) -> dict:
    """Format and persist the final report."""
    from app.agents.formatter import run_formatter
    from app.core.database import async_session_factory
    from app.models.report import FinalReport

    logger.info("finalize_output: generating final report")

    result = await run_formatter(
        draft_markdown=state["current_draft"],
        draft_citations=state.get("draft_citations", []),
        report_structure=state.get("report_structure", {}),
        original_query=state["original_query"],
    )

    # Persist to PostgreSQL
    async with async_session_factory() as db:
        report = FinalReport(
            run_id=state["run_id"],
            title=result["title"],
            executive_summary=result["executive_summary"],
            body_markdown=result["body_markdown"],
            body_html=result.get("body_html"),
            body_json=result.get("body_json"),
            citations=result["citations"],
            word_count=result.get("word_count"),
            sections=result.get("sections", []),
        )
        db.add(report)
        await db.commit()
        report_id = str(report.id)

    return {
        "current_node": "finalize_output",
        "final_report": {**result, "report_id": report_id},
    }
