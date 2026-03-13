import uuid

from sqlalchemy import Column, Float, ForeignKey, Integer, String, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import Base, TimestampMixin


class EvidenceSet(Base, TimestampMixin):
    __tablename__ = "evidence_sets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(
        UUID(as_uuid=True),
        ForeignKey("research_runs.id"),
        nullable=False,
    )
    subquestion_id = Column(
        UUID(as_uuid=True),
        ForeignKey("subquestions.id"),
        nullable=True,
    )
    iteration = Column(Integer, default=1)

    items = relationship(
        "EvidenceItem", back_populates="evidence_set", lazy="selectin"
    )


class EvidenceItem(Base, TimestampMixin):
    __tablename__ = "evidence_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evidence_set_id = Column(
        UUID(as_uuid=True),
        ForeignKey("evidence_sets.id"),
        nullable=False,
    )
    chunk_id = Column(String(100), nullable=False)
    document_id = Column(
        UUID(as_uuid=True),
        ForeignKey("documents.id"),
        nullable=False,
    )
    content = Column(Text, nullable=False)
    similarity_score = Column(Float, nullable=False)
    relevance_score = Column(Float, nullable=True)
    metadata_ = Column("metadata", JSON, nullable=False, default=dict)

    evidence_set = relationship("EvidenceSet", back_populates="items")
