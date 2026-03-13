"""Document upload, list, and management endpoints."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import DocumentResponse, DocumentUploadResponse
from app.core.database import get_db
from app.ingestion.pipeline import delete_document, ingest_document, reindex_document
from app.models.document import Document

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    tags: str = Form(default=""),
    db: AsyncSession = Depends(get_db),
):
    """Upload and ingest a document."""
    file_bytes = await file.read()
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []

    try:
        result = await ingest_document(
            file_bytes=file_bytes,
            filename=file.filename or f"upload-{uuid.uuid4().hex[:8]}",
            file_size=len(file_bytes),
            db=db,
            tags=tag_list,
        )
        return DocumentUploadResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("", response_model=list[DocumentResponse])
async def list_documents(db: AsyncSession = Depends(get_db)):
    """List all indexed documents."""
    result = await db.execute(
        select(Document).order_by(Document.created_at.desc())
    )
    docs = result.scalars().all()
    return [
        DocumentResponse(
            id=str(doc.id),
            filename=doc.filename,
            file_type=doc.file_type,
            file_size_bytes=doc.file_size_bytes,
            chunk_count=doc.chunk_count,
            tags=doc.tags or [],
            status=doc.status,
            created_at=doc.created_at.isoformat(),
        )
        for doc in docs
    ]


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(document_id: str, db: AsyncSession = Depends(get_db)):
    """Get a single document by ID."""
    doc = await db.get(Document, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return DocumentResponse(
        id=str(doc.id),
        filename=doc.filename,
        file_type=doc.file_type,
        file_size_bytes=doc.file_size_bytes,
        chunk_count=doc.chunk_count,
        tags=doc.tags or [],
        status=doc.status,
        created_at=doc.created_at.isoformat(),
    )


@router.delete("/{document_id}")
async def remove_document(document_id: str, db: AsyncSession = Depends(get_db)):
    """Delete a document and its chunks."""
    deleted = await delete_document(document_id, db)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"deleted": True, "document_id": document_id}


@router.post("/{document_id}/reindex")
async def reindex(document_id: str, db: AsyncSession = Depends(get_db)):
    """Re-chunk and re-embed a document."""
    try:
        result = await reindex_document(document_id, db)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
