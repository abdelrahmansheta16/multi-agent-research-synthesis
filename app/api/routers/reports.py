"""Report retrieval and export endpoints."""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import ReportListItem, ReportResponse
from app.core.database import get_db
from app.models.report import FinalReport

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("", response_model=list[ReportListItem])
async def list_reports(db: AsyncSession = Depends(get_db)):
    """List all final reports."""
    result = await db.execute(
        select(FinalReport).order_by(FinalReport.created_at.desc())
    )
    reports = result.scalars().all()
    return [
        ReportListItem(
            id=str(r.id),
            run_id=str(r.run_id),
            title=r.title,
            word_count=r.word_count,
            created_at=r.created_at.isoformat(),
        )
        for r in reports
    ]


@router.get("/{report_id}", response_model=ReportResponse)
async def get_report(
    report_id: str,
    format: str = Query(default="markdown", pattern="^(markdown|html|json)$"),
    db: AsyncSession = Depends(get_db),
):
    """Fetch a report by ID in the requested format."""
    report = await db.get(FinalReport, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    body = {
        "markdown": report.body_markdown,
        "html": report.body_html or report.body_markdown,
        "json": json.dumps(report.body_json) if report.body_json else report.body_markdown,
    }.get(format, report.body_markdown)

    return ReportResponse(
        report_id=str(report.id),
        run_id=str(report.run_id),
        title=report.title,
        executive_summary=report.executive_summary,
        body=body,
        format=format,
        citations=report.citations or [],
        word_count=report.word_count or 0,
        created_at=report.created_at.isoformat(),
    )


@router.get("/by-run/{run_id}", response_model=ReportResponse)
async def get_report_by_run(
    run_id: str,
    format: str = Query(default="markdown", pattern="^(markdown|html|json)$"),
    db: AsyncSession = Depends(get_db),
):
    """Fetch a report by its research run ID."""
    result = await db.execute(
        select(FinalReport).where(FinalReport.run_id == run_id)
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found for this run")

    body = {
        "markdown": report.body_markdown,
        "html": report.body_html or report.body_markdown,
        "json": json.dumps(report.body_json) if report.body_json else report.body_markdown,
    }.get(format, report.body_markdown)

    return ReportResponse(
        report_id=str(report.id),
        run_id=str(report.run_id),
        title=report.title,
        executive_summary=report.executive_summary,
        body=body,
        format=format,
        citations=report.citations or [],
        word_count=report.word_count or 0,
        created_at=report.created_at.isoformat(),
    )
