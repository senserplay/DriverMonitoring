"""Analytics service."""
from typing import Optional
from uuid import UUID
from datetime import datetime
from app.repositories.analytics import AnalyticsRepository
from app.schemas.analytics import (
    DriverMetricCreate,
    DashboardMetrics,
    SessionAnalytics
)


class AnalyticsService:
    """Service for analytics operations."""

    def __init__(self):
        """Initialize analytics service."""
        self.analytics_repo = AnalyticsRepository()

    def record_metric(self, metric: DriverMetricCreate) -> None:
        """
        Record a driver metric.

        Args:
            metric: Metric data
        """
        self.analytics_repo.insert_metric(metric)

    def get_dashboard_metrics(
        self,
        user_id: UUID,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None
    ) -> DashboardMetrics:
        """
        Get dashboard metrics for a user.

        Args:
            user_id: User ID
            from_date: Start date (optional)
            to_date: End date (optional)

        Returns:
            Dashboard metrics
        """
        # Get overall metrics
        overall = self.analytics_repo.get_user_dashboard_metrics(
            user_id, from_date, to_date
        )

        # Get sessions by day
        sessions_by_day = self.analytics_repo.get_sessions_by_day(
            user_id, from_date, to_date
        )

        # Get fatigue trends
        fatigue_trends = self.analytics_repo.get_fatigue_trends(
            user_id, from_date, to_date
        )

        # Get alert distribution
        alert_distribution = self.analytics_repo.get_alert_distribution(
            user_id, from_date, to_date
        )

        return DashboardMetrics(
            total_sessions=overall.get('total_sessions', 0),
            total_alerts=overall.get('total_alerts', 0),
            avg_fatigue_score=overall.get('avg_fatigue_score', 0.0),
            max_fatigue_score=overall.get('max_fatigue_score', 0.0),
            total_monitoring_time_minutes=0,  # TODO: Calculate from sessions
            sessions_by_day=sessions_by_day,
            fatigue_trends=fatigue_trends,
            alert_distribution=alert_distribution
        )

    def get_session_analytics(self, session_id: UUID) -> SessionAnalytics:
        """
        Get analytics for a specific session.

        Args:
            session_id: Session ID

        Returns:
            Session analytics
        """
        # Get session statistics
        stats = self.analytics_repo.get_session_statistics(session_id)

        # Get metrics over time
        metrics = self.analytics_repo.get_session_metrics(session_id, limit=1000)

        # Format time-series data (metrics are in DESC order, reverse for charts)
        metrics_asc = list(reversed(metrics))
        fatigue_over_time = [
            {
                'timestamp': m['timestamp'].isoformat(),
                'fatigue_score': m['fatigue_score']
            }
            for m in metrics_asc
        ]
        attention_over_time = [
            {
                'timestamp': m['timestamp'].isoformat(),
                'attention_score': m['attention_score']
            }
            for m in metrics_asc
        ]

        return SessionAnalytics(
            session_id=session_id,
            total_frames=stats.get('total_frames', 0),
            avg_perclos=stats.get('avg_perclos', 0.0),
            avg_blink_rate=stats.get('avg_blink_rate', 0.0),
            yawn_count=stats.get('yawn_count', 0),
            alert_count=stats.get('alert_count', 0),
            avg_fatigue_score=stats.get('avg_fatigue_score', 0.0),
            max_fatigue_score=stats.get('max_fatigue_score', 0.0),
            fatigue_over_time=fatigue_over_time,
            attention_over_time=attention_over_time,
        )

    def close(self):
        """Close analytics repository connection."""
        self.analytics_repo.close()
