"""Evaluation orchestrator: run RAGAS, apply quality gates, persist results."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import config
from app.core.logging import get_logger
from app.evaluation.ragas_runner import run_ragas_evaluation
from app.models.evaluation import EvaluationRun
from app.models.report import FinalReport
from app.models.run import ResearchRun

logger = get_logger(__name__)

# Quality gate thresholds
THRESHOLDS = {
    "faithfulness": 0.7,
    "answer_relevancy": 0.6,
    "factual_correctness": 0.6,
    "evidence_grounding": 0.7,
}


async def evaluate_research_run(run_id: str, db: AsyncSession) -> dict:
    """Full evaluation pipeline for a completed research run."""
    run = await db.get(ResearchRun, run_id)
    if not run:
        raise ValueError(f"Research run {run_id} not found")

    # Fetch report
    result = await db.execute(
        select(FinalReport).where(FinalReport.run_id == run_id)
    )
    report = result.scalar_one_or_none()
    if not report:
        raise ValueError(f"No report found for run {run_id}")

    # Build subquestions with evidence from state snapshot
    subquestions_with_evidence = _get_subquestions_from_state(run)

    # Run RAGAS
    ragas_scores = await run_ragas_evaluation(
        research_run_id=run_id,
        report={"body_markdown": report.body_markdown},
        subquestions=subquestions_with_evidence,
    )

    if "error" in ragas_scores:
        raise ValueError(ragas_scores["error"])

    # Quality gate
    gate_passed = all(
        ragas_scores.get(metric, 0) >= threshold
        for metric, threshold in THRESHOLDS.items()
    )

    # Persist evaluation run
    eval_run = EvaluationRun(
        report_id=report.id,
        run_id=run_id,
        ragas_metrics=ragas_scores,
        config_snapshot={
            "model": config.chat_model,
            "top_k": config.retrieval_top_k,
            "chunk_size": config.chunk_size,
        },
        status="passed" if gate_passed else "failed",
    )
    db.add(eval_run)
    await db.commit()

    return {
        "run_id": run_id,
        "evaluation_id": str(eval_run.id),
        "gate_passed": gate_passed,
        "scores": ragas_scores,
        "thresholds": THRESHOLDS,
    }


def _get_subquestions_from_state(run: ResearchRun) -> list[dict]:
    """Extract subquestions with evidence from the run's state snapshot."""
    if run.state_snapshot and "subquestions" in run.state_snapshot:
        return run.state_snapshot["subquestions"]

    # Fallback: use the subquestion records (without evidence details)
    return [
        {
            "id": str(sq.id),
            "text": sq.text,
            "order_index": sq.order_index,
            "search_queries": sq.search_queries or [],
            "evidence_items": [],
            "coverage_score": 0.0,
        }
        for sq in run.subquestions
    ]
