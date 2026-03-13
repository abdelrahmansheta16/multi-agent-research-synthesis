import enum
import uuid

from sqlalchemy import Column, ForeignKey, Integer, String, Text, JSON
from sqlalchemy.dialects.postgresql import ENUM as SAEnum, UUID

from app.models.base import Base, TimestampMixin


class ReportFormat(str, enum.Enum):
    MARKDOWN = "markdown"
    HTML = "html"
    JSON = "json"


class FinalReport(Base, TimestampMixin):
    __tablename__ = "final_reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(
        UUID(as_uuid=True),
        ForeignKey("research_runs.id"),
        nullable=False,
        unique=True,
    )
    title = Column(String(500), nullable=False)
    executive_summary = Column(Text, nullable=False)
    body_markdown = Column(Text, nullable=False)
    body_html = Column(Text, nullable=True)
    body_json = Column(JSON, nullable=True)
    citations = Column(JSON, nullable=False, default=list)
    word_count = Column(Integer, nullable=True)
    sections = Column(JSON, nullable=False, default=list)
