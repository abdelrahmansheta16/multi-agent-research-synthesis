import enum
import uuid

from sqlalchemy import Column, String
from sqlalchemy.dialects.postgresql import ENUM as SAEnum, UUID
from sqlalchemy.orm import relationship

from app.models.base import Base, TimestampMixin


class SessionStatus(str, enum.Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    FAILED = "failed"


class ResearchSession(Base, TimestampMixin):
    __tablename__ = "research_sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(500), nullable=True)
    status = Column(
        SAEnum(SessionStatus, name="session_status"),
        default=SessionStatus.ACTIVE,
        nullable=False,
    )

    runs = relationship("ResearchRun", back_populates="session", lazy="selectin")
