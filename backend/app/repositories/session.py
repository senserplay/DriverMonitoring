"""Monitoring session repository."""
from typing import List, Optional
from uuid import UUID
from datetime import datetime
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.session import MonitoringSession
from app.schemas.monitoring import MonitoringSessionCreate, MonitoringSessionUpdate
from app.repositories.base import BaseRepository


class MonitoringSessionRepository(BaseRepository[
    MonitoringSession,
    MonitoringSessionCreate,
    MonitoringSessionUpdate
]):
    """Repository for MonitoringSession model."""

    def __init__(self, db: AsyncSession):
        """Initialize session repository."""
        super().__init__(MonitoringSession, db)

    async def get_user_sessions(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        active_only: bool = False
    ) -> List[MonitoringSession]:
        """
        Get monitoring sessions for a user.

        Args:
            user_id: User ID
            skip: Number of records to skip
            limit: Maximum number of records
            active_only: Only return active sessions

        Returns:
            List of monitoring sessions
        """
        query = select(MonitoringSession).where(
            MonitoringSession.user_id == user_id
        )

        if active_only:
            query = query.where(MonitoringSession.is_active == True)

        query = query.offset(skip).limit(limit).order_by(
            MonitoringSession.started_at.desc()
        )

        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_active_session(self, user_id: UUID) -> Optional[MonitoringSession]:
        """
        Get active monitoring session for a user.

        Args:
            user_id: User ID

        Returns:
            Active session if exists, None otherwise
        """
        result = await self.db.execute(
            select(MonitoringSession).where(
                and_(
                    MonitoringSession.user_id == user_id,
                    MonitoringSession.is_active == True
                )
            )
        )
        return result.scalar_one_or_none()

    async def create_session(
        self,
        user_id: UUID,
        session_create: MonitoringSessionCreate
    ) -> MonitoringSession:
        """
        Create a new monitoring session.

        Args:
            user_id: User ID
            session_create: Session creation data

        Returns:
            Created session
        """
        session = MonitoringSession(
            user_id=user_id,
            title=session_create.title,
            description=session_create.description,
            is_active=True
        )
        self.db.add(session)
        await self.db.commit()
        await self.db.refresh(session)
        return session

    async def end_session(self, session_id: UUID) -> Optional[MonitoringSession]:
        """
        End a monitoring session.

        Args:
            session_id: Session ID

        Returns:
            Updated session if found, None otherwise
        """
        session = await self.get_by_id(session_id)
        if not session:
            return None

        session.is_active = False
        session.ended_at = datetime.utcnow()

        if session.started_at:
            duration = (session.ended_at - session.started_at).total_seconds()
            session.duration_seconds = int(duration)

        await self.db.commit()
        await self.db.refresh(session)
        return session

    async def update_session_stats(
        self,
        session_id: UUID,
        total_frames: Optional[int] = None,
        total_alerts: Optional[int] = None,
        avg_fatigue_score: Optional[float] = None,
        max_fatigue_score: Optional[float] = None
    ) -> Optional[MonitoringSession]:
        """
        Update session statistics.

        Args:
            session_id: Session ID
            total_frames: Total frames processed
            total_alerts: Total alerts triggered
            avg_fatigue_score: Average fatigue score
            max_fatigue_score: Maximum fatigue score

        Returns:
            Updated session if found, None otherwise
        """
        session = await self.get_by_id(session_id)
        if not session:
            return None

        if total_frames is not None:
            session.total_frames = total_frames
        if total_alerts is not None:
            session.total_alerts = total_alerts
        if avg_fatigue_score is not None:
            session.avg_fatigue_score = avg_fatigue_score
        if max_fatigue_score is not None:
            session.max_fatigue_score = max_fatigue_score

        await self.db.commit()
        await self.db.refresh(session)
        return session
