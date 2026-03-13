import uuid

from sqlalchemy import Boolean, Column, ForeignKey, Integer, Text, JSON
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base, TimestampMixin


class Draft(Base, TimestampMixin):
    __tablename__ = "drafts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(
        UUID(as_uuid=True),
        ForeignKey("research_runs.id"),
        nullable=False,
    )
    iteration = Column(Integer, default=1)
    content = Column(Text, nullable=False)
    review_feedback = Column(Text, nullable=True)
    review_passed = Column(Boolean, nullable=True)
    evidence_gaps = Column(JSON, nullable=False, default=list)
