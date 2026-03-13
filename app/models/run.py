import enum
import uuid

from sqlalchemy import Column, ForeignKey, Integer, String, Text, JSON
from sqlalchemy.dialects.postgresql import ENUM as SAEnum, UUID
from sqlalchemy.orm import relationship

from app.models.base import Base, TimestampMixin


class RunStatus(str, enum.Enum):
    PENDING = "pending"
    PLANNING = "planning"
    SEARCHING = "searching"
    RETRIEVING = "retrieving"
    SYNTHESIZING = "synthesizing"
    REVIEWING = "reviewing"
    FINALIZING = "finalizing"
    COMPLETED = "completed"
    FAILED = "failed"


class ResearchRun(Base, TimestampMixin):
    __tablename__ = "research_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(
        UUID(as_uuid=True),
        ForeignKey("research_sessions.id"),
        nullable=False,
    )
    original_query = Column(Text, nullable=False)
    status = Column(
        SAEnum(RunStatus, name="run_status"),
        default=RunStatus.PENDING,
        nullable=False,
    )
    current_node = Column(String(100), nullable=True)
    retry_count = Column(Integer, default=0)
    state_snapshot = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)

    session = relationship("ResearchSession", back_populates="runs")
    subquestions = relationship(
        "Subquestion", back_populates="run", lazy="selectin"
    )


class Subquestion(Base, TimestampMixin):
    __tablename__ = "subquestions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(
        UUID(as_uuid=True),
        ForeignKey("research_runs.id"),
        nullable=False,
    )
    text = Column(Text, nullable=False)
    order_index = Column(Integer, nullable=False)
    search_queries = Column(JSON, nullable=False, default=list)

    run = relationship("ResearchRun", back_populates="subquestions")
