"""Research run endpoints: start, poll status."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import ResearchRequest, ResearchRunResponse, ResearchRunStatus, SubquestionStatus
from app.core.database import async_session_factory, get_db
from app.core.logging import get_logger
from app.models.run import ResearchRun, RunStatus, Subquestion
from app.models.session import ResearchSession, SessionStatus

logger = get_logger(__name__)

router = APIRouter(prefix="/research", tags=["research"])


@router.post("/run", response_model=ResearchRunResponse)
async def start_research_run(
    request: ResearchRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Start a research run. Returns immediately; graph runs in background."""
    session_id = request.session_id or str(uuid.uuid4())
    run_id = str(uuid.uuid4())

    # Ensure session exists
    existing = await db.get(ResearchSession, session_id)
    if not existing:
        session = ResearchSession(id=session_id, title=request.query[:200])
        db.add(session)
        await db.flush()

    # Create run record
    run = ResearchRun(
        id=run_id,
        session_id=session_id,
        original_query=request.query,
        status=RunStatus.PENDING,
    )
    db.add(run)
    await db.commit()

    # Launch graph in background
    background_tasks.add_task(
        _run_research_graph,
        run_id=run_id,
        session_id=session_id,
        query=request.query,
    )

    return ResearchRunResponse(run_id=run_id, session_id=session_id, status="pending")


@router.get("/{run_id}", response_model=ResearchRunStatus)
async def get_run_status(run_id: str, db: AsyncSession = Depends(get_db)):
    """Poll research run status and subquestion progress."""
    run = await db.get(ResearchRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Research run not found")

    subquestions = []
    for sq in run.subquestions:
        subquestions.append(
            SubquestionStatus(
                id=str(sq.id),
                text=sq.text,
                query_count=len(sq.search_queries or []),
                evidence_count=0,
                coverage_score=0.0,
            )
        )

    return ResearchRunStatus(
        run_id=str(run.id),
        session_id=str(run.session_id),
        status=run.status.value if isinstance(run.status, RunStatus) else run.status,
        current_node=run.current_node,
        retry_count=run.retry_count or 0,
        subquestions=subquestions,
        created_at=run.created_at.isoformat(),
        updated_at=run.updated_at.isoformat(),
    )


@router.get("", response_model=list[dict])
async def list_runs(db: AsyncSession = Depends(get_db)):
    """List all research runs."""
    result = await db.execute(
        select(ResearchRun).order_by(ResearchRun.created_at.desc()).limit(50)
    )
    runs = result.scalars().all()
    return [
        {
            "run_id": str(r.id),
            "session_id": str(r.session_id),
            "query": r.original_query[:100],
            "status": r.status.value if isinstance(r.status, RunStatus) else r.status,
            "current_node": r.current_node,
            "retry_count": r.retry_count or 0,
            "created_at": r.created_at.isoformat(),
        }
        for r in runs
    ]


# ── Background task ──────────────────────────────────────────────


async def _run_research_graph(run_id: str, session_id: str, query: str):
    """Background task: execute the LangGraph workflow and update DB status."""
    from app.orchestration.graph import get_research_graph

    graph = get_research_graph()
    initial_state = {
        "run_id": run_id,
        "session_id": session_id,
        "original_query": query,
        "retry_count": 0,
        "evidence_sets": [],
        "drafts_history": [],
        "messages": [],
    }
    config_dict = {"configurable": {"thread_id": run_id}}

    try:
        await _update_run_status(run_id, RunStatus.PLANNING)
        async for event in graph.astream(initial_state, config=config_dict):
            node_name = list(event.keys())[0]
            await _update_run_status(
                run_id, _node_to_status(node_name), current_node=node_name
            )
        await _update_run_status(run_id, RunStatus.COMPLETED)
    except Exception as e:
        logger.error("Research graph failed for run %s: %s", run_id, e)
        await _update_run_status(run_id, RunStatus.FAILED, error=str(e))


async def _update_run_status(
    run_id: str,
    status: RunStatus,
    current_node: str | None = None,
    error: str | None = None,
):
    """Update the run status in the database."""
    async with async_session_factory() as db:
        run = await db.get(ResearchRun, run_id)
        if run:
            run.status = status
            if current_node:
                run.current_node = current_node
            if error:
                run.error_message = error
            await db.commit()


def _node_to_status(node_name: str) -> RunStatus:
    """Map graph node names to RunStatus values."""
    mapping = {
        "task_intake": RunStatus.PENDING,
        "planning": RunStatus.PLANNING,
        "search_query_generation": RunStatus.SEARCHING,
        "retrieval": RunStatus.RETRIEVING,
        "evidence_scoring": RunStatus.RETRIEVING,
        "synthesis": RunStatus.SYNTHESIZING,
        "review": RunStatus.REVIEWING,
        "finalize_output": RunStatus.FINALIZING,
    }
    return mapping.get(node_name, RunStatus.PENDING)
