"""Evaluation endpoints: trigger and retrieve RAGAS evaluations."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import EvaluationResponse
from app.core.database import get_db

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


@router.post("/run/{run_id}", response_model=EvaluationResponse)
async def trigger_evaluation(
    run_id: str, db: AsyncSession = Depends(get_db)
):
    """Trigger RAGAS evaluation for a completed research run."""
    from app.evaluation.runner import evaluate_research_run

    try:
        result = await evaluate_research_run(run_id, db)
        return EvaluationResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Evaluation failed: {e}")


@router.get("/{eval_id}")
async def get_evaluation(eval_id: str, db: AsyncSession = Depends(get_db)):
    """Fetch evaluation results by ID."""
    from app.models.evaluation import EvaluationRun

    eval_run = await db.get(EvaluationRun, eval_id)
    if not eval_run:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    return {
        "evaluation_id": str(eval_run.id),
        "run_id": str(eval_run.run_id),
        "status": eval_run.status,
        "ragas_metrics": eval_run.ragas_metrics,
        "config_snapshot": eval_run.config_snapshot,
        "created_at": eval_run.created_at.isoformat(),
    }
