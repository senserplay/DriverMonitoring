"""Analytics Pydantic schemas."""
from datetime import datetime, date
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel


class DriverMetricCreate(BaseModel):
    """Schema for creating a driver metric entry."""
    session_id: UUID
    user_id: UUID
    perclos: float
    blink_rate: float
    yawn_detected: bool
    head_pitch: float
    head_yaw: float
    head_roll: float
    fatigue_score: float
    alert_triggered: bool
    attention_score: float = 0.0


class DriverMetric(BaseModel):
    """Schema for driver metric."""
    timestamp: datetime
    session_id: UUID
    user_id: UUID
    perclos: float
    blink_rate: float
    yawn_detected: bool
    head_pitch: float
    head_yaw: float
    head_roll: float
    fatigue_score: float
    alert_triggered: bool


class DailyStatistics(BaseModel):
    """Schema for daily statistics."""
    date: date
    user_id: UUID
    total_sessions: int
    total_duration_minutes: int
    avg_fatigue_score: float
    max_fatigue_score: float
    total_alerts: int
    avg_perclos: float
    avg_blink_rate: float
    yawn_count: int


class DashboardMetrics(BaseModel):
    """Schema for dashboard metrics."""
    total_sessions: int
    total_alerts: int
    avg_fatigue_score: float
    max_fatigue_score: float
    total_monitoring_time_minutes: int
    sessions_by_day: List[dict]
    fatigue_trends: List[dict]
    alert_distribution: dict


class SessionAnalytics(BaseModel):
    """Schema for session analytics."""
    session_id: UUID
    total_frames: int
    avg_perclos: float
    avg_blink_rate: float
    yawn_count: int
    alert_count: int
    avg_fatigue_score: float
    max_fatigue_score: float
    fatigue_over_time: List[dict]
    attention_over_time: List[dict] = []


class TimeRangeFilter(BaseModel):
    """Schema for time range filter."""
    from_date: Optional[datetime] = None
    to_date: Optional[datetime] = None
    user_id: Optional[UUID] = None
