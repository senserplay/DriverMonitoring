"""Monitoring service for processing video frames and calculating fatigue."""
import asyncio
import base64
from typing import Optional, Dict
from uuid import UUID
import numpy as np
import cv2
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status
from app.repositories.session import MonitoringSessionRepository
from app.repositories.analytics import AnalyticsRepository
from app.schemas.analytics import DriverMetricCreate
from app.schemas.monitoring import (
    MonitoringSessionCreate,
    MonitoringSession,
    DriverStateResponse,
    FatigueMetricsResponse,
    FrameAnalysisResponse
)
from app.cv.analyzer import DriverStateAnalyzer, DriverState
from app.cv.metrics import FatigueMetricsCalculator, AttentionCalculator
from app.core.config import settings


class MonitoringService:
    """Service for driver monitoring operations."""

    # Store active analyzers and calculators per session
    _session_analyzers: Dict[UUID, DriverStateAnalyzer] = {}
    _session_calculators: Dict[UUID, FatigueMetricsCalculator] = {}
    _session_attention: Dict[UUID, AttentionCalculator] = {}

    def __init__(self, db: AsyncSession):
        """
        Initialize monitoring service.

        Args:
            db: Database session
        """
        self.db = db
        self.session_repo = MonitoringSessionRepository(db)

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

        Raises:
            HTTPException: If user already has an active session
        """
        # Auto-close any existing active session (handles page reload case)
        active_session = await self.session_repo.get_active_session(user_id)
        if active_session:
            await self._cleanup_session_state(active_session.id)
            await self.session_repo.end_session(active_session.id)

        # Create session
        session = await self.session_repo.create_session(user_id, session_create)

        # Initialize per-session CV objects
        self._session_analyzers[session.id] = DriverStateAnalyzer()
        self._session_calculators[session.id] = FatigueMetricsCalculator(
            perclos_threshold=settings.PERCLOS_THRESHOLD
        )
        self._session_attention[session.id] = AttentionCalculator()

        return session

    async def get_session(self, session_id: UUID) -> Optional[MonitoringSession]:
        """
        Get monitoring session by ID.

        Args:
            session_id: Session ID

        Returns:
            Session if found, None otherwise
        """
        return await self.session_repo.get_by_id(session_id)

    async def end_session(self, session_id: UUID) -> MonitoringSession:
        """
        End a monitoring session.

        Args:
            session_id: Session ID

        Returns:
            Updated session

        Raises:
            HTTPException: If session not found
        """
        session = await self.session_repo.end_session(session_id)

        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Monitoring session not found"
            )

        await self._cleanup_session_state(session_id)
        return session

    async def process_frame(
        self,
        session_id: UUID,
        frame_data_base64: str
    ) -> FrameAnalysisResponse:
        """
        Process a video frame and return analysis results.

        Args:
            session_id: Session ID
            frame_data_base64: Base64 encoded image data

        Returns:
            Frame analysis results

        Raises:
            HTTPException: If session not found or inactive
        """
        # Get session
        session = await self.get_session(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Monitoring session not found"
            )

        if not session.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Monitoring session is not active"
            )

        # Get or lazily re-create analyzer and calculator (handles server restart)
        analyzer = self._session_analyzers.get(session_id)
        calculator = self._session_calculators.get(session_id)

        attention_calc = self._session_attention.get(session_id)

        if not analyzer or not calculator:
            analyzer = DriverStateAnalyzer()
            calculator = FatigueMetricsCalculator(
                perclos_threshold=settings.PERCLOS_THRESHOLD
            )
            self._session_analyzers[session_id] = analyzer
            self._session_calculators[session_id] = calculator

        if not attention_calc:
            attention_calc = AttentionCalculator()
            self._session_attention[session_id] = attention_calc

        # Decode frame
        try:
            frame = self._decode_frame(frame_data_base64)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid frame data: {str(e)}"
            )

        # Analyze frame (with landmark drawing enabled)
        driver_state = analyzer.analyze_frame(frame, draw_landmarks=True)

        # Update metrics calculator
        calculator.add_state(driver_state)

        # Smooth attention score over rolling window
        attention_calc.add(driver_state.timestamp, driver_state.attention_score)
        smoothed_attention = attention_calc.get_avg()

        # Calculate fatigue metrics
        fatigue_metrics = calculator.calculate_metrics()

        # Check if alert should be triggered
        alert_triggered = fatigue_metrics.alert_level in ["warning", "critical"]

        # Record metric to ClickHouse via thread pool (non-blocking)
        metric = DriverMetricCreate(
            session_id=session_id,
            user_id=session.user_id,
            perclos=fatigue_metrics.perclos,
            blink_rate=fatigue_metrics.blink_rate,
            yawn_detected=driver_state.is_yawning,
            head_pitch=driver_state.head_pitch,
            head_yaw=driver_state.head_yaw,
            head_roll=driver_state.head_roll,
            fatigue_score=fatigue_metrics.fatigue_score,
            alert_triggered=alert_triggered,
            attention_score=smoothed_attention / 100.0,
        )

        def _insert_metric_sync(m: DriverMetricCreate) -> None:
            repo = AnalyticsRepository()
            try:
                repo.insert_metric(m)
            finally:
                repo.close()

        try:
            await asyncio.to_thread(_insert_metric_sync, metric)
        except Exception as exc:
            import logging
            logging.getLogger(__name__).warning("ClickHouse insert failed: %s", exc)

        # Update session statistics
        total_frames = session.total_frames + 1
        total_alerts = session.total_alerts + (1 if alert_triggered else 0)

        # Calculate average fatigue score
        if session.avg_fatigue_score is None:
            avg_fatigue_score = fatigue_metrics.fatigue_score
        else:
            # Running average
            avg_fatigue_score = (
                (session.avg_fatigue_score * session.total_frames +
                 fatigue_metrics.fatigue_score) / total_frames
            )

        # Update max fatigue score
        max_fatigue_score = max(
            session.max_fatigue_score or 0.0,
            fatigue_metrics.fatigue_score
        )

        await self.session_repo.update_session_stats(
            session_id=session_id,
            total_frames=total_frames,
            total_alerts=total_alerts,
            avg_fatigue_score=avg_fatigue_score,
            max_fatigue_score=max_fatigue_score
        )

        # Encode annotated frame (JPEG, 80% quality)
        annotated_frame_b64 = None
        if driver_state.annotated_frame is not None:
            _, buffer = cv2.imencode('.jpg', driver_state.annotated_frame, [cv2.IMWRITE_JPEG_QUALITY, 50])
            annotated_frame_b64 = base64.b64encode(buffer).decode('utf-8')

        # Create response
        return FrameAnalysisResponse(
            session_id=session_id,
            driver_state=DriverStateResponse(
                timestamp=driver_state.timestamp,
                eyes_closed=driver_state.eyes_closed,
                left_eye_aspect_ratio=driver_state.left_eye_aspect_ratio,
                right_eye_aspect_ratio=driver_state.right_eye_aspect_ratio,
                avg_eye_aspect_ratio=driver_state.avg_eye_aspect_ratio,
                mouth_aspect_ratio=driver_state.mouth_aspect_ratio,
                is_yawning=driver_state.is_yawning,
                head_pitch=driver_state.head_pitch,
                head_yaw=driver_state.head_yaw,
                head_roll=driver_state.head_roll,
                head_tilted=driver_state.head_tilted,
                face_detected=driver_state.face_detected,
                attention_score=smoothed_attention,
                tiredness_score=driver_state.tiredness_score,
            ),
            fatigue_metrics=FatigueMetricsResponse(
                perclos=fatigue_metrics.perclos,
                blink_rate=fatigue_metrics.blink_rate,
                yawn_count=fatigue_metrics.yawn_count,
                avg_eye_closure_duration=fatigue_metrics.avg_eye_closure_duration,
                fatigue_score=fatigue_metrics.fatigue_score,
                alert_level=fatigue_metrics.alert_level
            ),
            alert_triggered=alert_triggered,
            annotated_frame=annotated_frame_b64,
        )

    async def calibrate_session(
        self,
        session_id: UUID,
        frame_data_base64: str
    ) -> bool:
        """
        Set the head-pose baseline for a session from a calibration frame.

        The driver should be looking at the road in their intended driving position
        when this frame is captured.

        Args:
            session_id: Session ID
            frame_data_base64: Base64-encoded calibration frame

        Returns:
            True if a face was detected and baseline was set, False otherwise.
        """
        analyzer = self._session_analyzers.get(session_id)
        if not analyzer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session analyzer not found — session may not be active"
            )

        try:
            frame = self._decode_frame(frame_data_base64)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid frame data: {str(e)}"
            )

        success = await asyncio.to_thread(analyzer.set_baseline, frame)

        # Reset attention history so pre-calibration scores don't skew the window
        if success and session_id in self._session_attention:
            self._session_attention[session_id].reset()

        return success

    async def _cleanup_session_state(self, session_id: UUID) -> None:
        """Release in-memory analyzer/calculator for a session."""
        if session_id in self._session_analyzers:
            self._session_analyzers[session_id].close()
            del self._session_analyzers[session_id]
        if session_id in self._session_calculators:
            del self._session_calculators[session_id]
        if session_id in self._session_attention:
            del self._session_attention[session_id]

    def _decode_frame(self, frame_data_base64: str) -> np.ndarray:
        """
        Decode base64 image data to numpy array.

        Args:
            frame_data_base64: Base64 encoded image

        Returns:
            Decoded image as numpy array

        Raises:
            ValueError: If decoding fails
        """
        try:
            # Remove data URL prefix if present
            if "base64," in frame_data_base64:
                frame_data_base64 = frame_data_base64.split("base64,")[1]

            # Decode base64
            img_data = base64.b64decode(frame_data_base64)

            # Convert to numpy array
            nparr = np.frombuffer(img_data, np.uint8)

            # Decode image
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

            if frame is None:
                raise ValueError("Failed to decode image")

            return frame

        except Exception as e:
            raise ValueError(f"Failed to decode frame: {str(e)}")
