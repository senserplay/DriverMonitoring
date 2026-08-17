"""Monitoring session model."""
import uuid
from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, String, ForeignKey, Integer, Float
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base


class MonitoringSession(Base):
    """Monitoring session model."""

    __tablename__ = "monitoring_sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)

    # Session metadata
    title = Column(String(255), nullable=True)
    description = Column(String(1000), nullable=True)

    # Session timing
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    ended_at = Column(DateTime, nullable=True)
    duration_seconds = Column(Integer, nullable=True)

    # Session statistics
    total_frames = Column(Integer, default=0, nullable=False)
    total_alerts = Column(Integer, default=0, nullable=False)
    avg_fatigue_score = Column(Float, nullable=True)
    max_fatigue_score = Column(Float, nullable=True)

    # Session status
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    user = relationship("User", back_populates="sessions")

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<MonitoringSession(id={self.id}, user_id={self.user_id}, active={self.is_active})>"
