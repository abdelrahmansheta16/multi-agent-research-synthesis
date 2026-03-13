import uuid

from sqlalchemy import Column, ForeignKey, String, JSON
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base, TimestampMixin


class EvaluationRun(Base, TimestampMixin):
    __tablename__ = "evaluation_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id = Column(
        UUID(as_uuid=True),
        ForeignKey("final_reports.id"),
        nullable=True,
    )
    run_id = Column(
        UUID(as_uuid=True),
        ForeignKey("research_runs.id"),
        nullable=True,
    )
    ragas_metrics = Column(JSON, nullable=True)
    custom_metrics = Column(JSON, nullable=True)
    config_snapshot = Column(JSON, nullable=True)
    status = Column(String(50), default="pending", nullable=False)
