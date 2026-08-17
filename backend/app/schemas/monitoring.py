"""Monitoring Pydantic schemas."""
from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field


class MonitoringSessionCreate(BaseModel):
    """Schema for creating a monitoring session."""
    title: Optional[str] = None
    description: Optional[str] = None


class MonitoringSessionUpdate(BaseModel):
    """Schema for updating a monitoring session."""
    title: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class MonitoringSessionInDB(BaseModel):
    """Monitoring session schema for database representation."""
    id: UUID
    user_id: UUID
    title: Optional[str]
    description: Optional[str]
    started_at: datetime
    ended_at: Optional[datetime]
    duration_seconds: Optional[int]
    total_frames: int
    total_alerts: int
    avg_fatigue_score: Optional[float]
    max_fatigue_score: Optional[float]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MonitoringSession(MonitoringSessionInDB):
    """Monitoring session schema for API responses."""
    pass


class FrameAnalysisRequest(BaseModel):
    """Schema for frame analysis request."""
    frame_data: str = Field(..., description="Base64 encoded image data")
    timestamp: Optional[datetime] = None


class DriverStateResponse(BaseModel):
    """Schema for driver state response."""
    timestamp: datetime
    eyes_closed: bool
    left_eye_aspect_ratio: float
    right_eye_aspect_ratio: float
    avg_eye_aspect_ratio: float
    mouth_aspect_ratio: float
    is_yawning: bool
    head_pitch: float
    head_yaw: float
    head_roll: float
    head_tilted: bool
    face_detected: bool
    attention_score: float = 0.0
    tiredness_score: float = 0.0


class FatigueMetricsResponse(BaseModel):
    """Schema for fatigue metrics response."""
    perclos: float
    blink_rate: float
    yawn_count: int
    avg_eye_closure_duration: float
    fatigue_score: float
    alert_level: str


class FrameAnalysisResponse(BaseModel):
    """Schema for complete frame analysis response."""
    session_id: UUID
    driver_state: DriverStateResponse
    fatigue_metrics: FatigueMetricsResponse
    alert_triggered: bool
    annotated_frame: Optional[str] = None  # Base64-encoded JPEG with landmarks drawn


class WebSocketMessage(BaseModel):
    """Schema for WebSocket messages."""
    type: str  # "state", "metrics", "alert", "error"
    data: dict
    timestamp: datetime = Field(default_factory=datetime.utcnow)
