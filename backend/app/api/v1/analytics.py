"""Analytics API endpoints."""
import logging
from typing import Optional
from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_active_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.analytics import DashboardMetrics, SessionAnalytics
from app.services.analytics import AnalyticsService
from app.repositories.session import MonitoringSessionRepository

logger = logging.getLogger(__name__)

router = APIRouter()


async def _pg_fallback_dashboard(user_id: UUID, db: AsyncSession) -> DashboardMetrics:
    """Build basic dashboard metrics from PostgreSQL when ClickHouse is unavailable."""
    session_repo = MonitoringSessionRepository(db)
    sessions = await session_repo.get_user_sessions(user_id=user_id, skip=0, limit=10000)
    total = len(sessions)
    total_alerts = sum(s.total_alerts or 0 for s in sessions)
    avg_fatigue = (
        sum(s.avg_fatigue_score or 0.0 for s in sessions) / total if total else 0.0
    )
    max_fatigue = max((s.max_fatigue_score or 0.0 for s in sessions), default=0.0)
    total_minutes = sum((s.duration_seconds or 0) // 60 for s in sessions)
    return DashboardMetrics(
        total_sessions=total,
        total_alerts=total_alerts,
        avg_fatigue_score=avg_fatigue,
        max_fatigue_score=max_fatigue,
        total_monitoring_time_minutes=total_minutes,
        sessions_by_day=[],
        fatigue_trends=[],
        alert_distribution={"warning": total_alerts, "critical": 0},
    )


@router.get("/dashboard", response_model=DashboardMetrics)
async def get_dashboard(
    from_date: Optional[datetime] = Query(None, description="Start date for analytics"),
    to_date: Optional[datetime] = Query(None, description="End date for analytics"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get dashboard analytics for current user.

    Args:
        from_date: Start date (optional)
        to_date: End date (optional)
        current_user: Current authenticated user

    Returns:
        Dashboard metrics
    """
    analytics_service = AnalyticsService()
    try:
        metrics = analytics_service.get_dashboard_metrics(
            user_id=current_user.id,
            from_date=from_date,
            to_date=to_date
        )
        return metrics
    except Exception as exc:
        # ClickHouse unavailable — fall back to PostgreSQL session data
        logger.warning("ClickHouse unavailable, using PostgreSQL fallback: %s", exc)
        return await _pg_fallback_dashboard(current_user.id, db)
    finally:
        try:
            analytics_service.close()
        except Exception:
            pass


@router.get("/sessions/{session_id}", response_model=SessionAnalytics)
async def get_session_analytics(
    session_id: UUID,
    current_user: User = Depends(get_current_active_user)
):
    """
    Get analytics for a specific session.

    Args:
        session_id: Session ID
        current_user: Current authenticated user

    Returns:
        Session analytics
    """
    analytics_service = AnalyticsService()
    try:
        analytics = analytics_service.get_session_analytics(session_id)
        return analytics
    except Exception:
        from app.schemas.analytics import SessionAnalytics
        return SessionAnalytics(
            session_id=session_id,
            total_frames=0,
            avg_perclos=0.0,
            avg_blink_rate=0.0,
            yawn_count=0,
            alert_count=0,
            avg_fatigue_score=0.0,
            max_fatigue_score=0.0,
            fatigue_over_time=[],
            attention_over_time=[],
        )
    finally:
        try:
            analytics_service.close()
        except Exception:
            pass
