"""Driver monitoring API endpoints."""
from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
import json
from datetime import datetime
from app.core.database import get_db
from app.api.deps import get_current_active_user
from app.models.user import User
from app.schemas.monitoring import (
    MonitoringSession,
    MonitoringSessionCreate,
    FrameAnalysisRequest,
    FrameAnalysisResponse,
    WebSocketMessage
)
from app.services.monitoring import MonitoringService


router = APIRouter()


@router.post("/sessions", response_model=MonitoringSession, status_code=status.HTTP_201_CREATED)
async def create_monitoring_session(
    session_create: MonitoringSessionCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new monitoring session.

    Args:
        session_create: Session creation data
        current_user: Current authenticated user
        db: Database session

    Returns:
        Created monitoring session

    Raises:
        HTTPException: If user already has an active session
    """
    monitoring_service = MonitoringService(db)
    session = await monitoring_service.create_session(current_user.id, session_create)
    return session


@router.get("/sessions", response_model=List[MonitoringSession])
async def list_monitoring_sessions(
    skip: int = 0,
    limit: int = 100,
    active_only: bool = False,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List monitoring sessions for current user.

    Args:
        skip: Number of records to skip
        limit: Maximum number of records
        active_only: Only return active sessions
        current_user: Current authenticated user
        db: Database session

    Returns:
        List of monitoring sessions
    """
    monitoring_service = MonitoringService(db)
    sessions = await monitoring_service.session_repo.get_user_sessions(
        user_id=current_user.id,
        skip=skip,
        limit=limit,
        active_only=active_only
    )
    return sessions


@router.get("/sessions/{session_id}", response_model=MonitoringSession)
async def get_monitoring_session(
    session_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get monitoring session by ID.

    Args:
        session_id: Session ID
        current_user: Current authenticated user
        db: Database session

    Returns:
        Monitoring session

    Raises:
        HTTPException: If session not found or not owned by user
    """
    monitoring_service = MonitoringService(db)
    session = await monitoring_service.get_session(session_id)

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Monitoring session not found"
        )

    # Check if session belongs to current user
    if session.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this session"
        )

    return session


@router.post("/sessions/{session_id}/end", response_model=MonitoringSession)
async def end_monitoring_session(
    session_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    End a monitoring session.

    Args:
        session_id: Session ID
        current_user: Current authenticated user
        db: Database session

    Returns:
        Updated monitoring session

    Raises:
        HTTPException: If session not found or not owned by user
    """
    monitoring_service = MonitoringService(db)

    # First verify session exists and belongs to user
    session = await monitoring_service.get_session(session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Monitoring session not found"
        )

    if session.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this session"
        )

    # End session
    updated_session = await monitoring_service.end_session(session_id)
    return updated_session


@router.post("/sessions/{session_id}/calibrate")
async def calibrate_session(
    session_id: UUID,
    frame_request: FrameAnalysisRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Set head-pose baseline for the session from a calibration frame.

    The driver should be looking at the road in their intended driving position
    when this frame is captured. This call must be made after creating the session
    and before submitting regular monitoring frames.

    Returns:
        {"success": bool, "message": str}
    """
    monitoring_service = MonitoringService(db)

    session = await monitoring_service.get_session(session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Monitoring session not found"
        )
    if session.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this session"
        )

    face_detected = await monitoring_service.calibrate_session(
        session_id, frame_request.frame_data
    )
    return {
        "success": face_detected,
        "message": "Baseline set" if face_detected else "No face detected in calibration frame",
    }


@router.post("/sessions/{session_id}/frame", response_model=FrameAnalysisResponse)
async def process_frame(
    session_id: UUID,
    frame_request: FrameAnalysisRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Process a video frame for fatigue analysis.

    Args:
        session_id: Session ID
        frame_request: Frame data
        current_user: Current authenticated user
        db: Database session

    Returns:
        Frame analysis results

    Raises:
        HTTPException: If session not found, not owned by user, or inactive
    """
    monitoring_service = MonitoringService(db)

    # Verify session exists and belongs to user
    session = await monitoring_service.get_session(session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Monitoring session not found"
        )

    if session.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this session"
        )

    # Process frame
    result = await monitoring_service.process_frame(
        session_id,
        frame_request.frame_data
    )

    return result


@router.websocket("/sessions/{session_id}/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    session_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    WebSocket endpoint for real-time monitoring updates.

    Clients can send frame data and receive real-time analysis results.

    Args:
        websocket: WebSocket connection
        session_id: Session ID
        db: Database session
    """
    await websocket.accept()

    monitoring_service = MonitoringService(db)

    try:
        # Verify session exists
        session = await monitoring_service.get_session(session_id)
        if not session:
            await websocket.send_json({
                "type": "error",
                "data": {"message": "Session not found"},
                "timestamp": datetime.utcnow().isoformat()
            })
            await websocket.close()
            return

        # Send connection confirmation
        await websocket.send_json({
            "type": "connected",
            "data": {"session_id": str(session_id)},
            "timestamp": datetime.utcnow().isoformat()
        })

        # Handle incoming messages
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)

            if message.get("type") == "frame":
                # Process frame
                try:
                    frame_data = message.get("data", {}).get("frame_data")
                    if not frame_data:
                        await websocket.send_json({
                            "type": "error",
                            "data": {"message": "No frame data provided"},
                            "timestamp": datetime.utcnow().isoformat()
                        })
                        continue

                    result = await monitoring_service.process_frame(
                        session_id,
                        frame_data
                    )

                    # Send analysis results
                    await websocket.send_json({
                        "type": "analysis",
                        "data": {
                            "driver_state": {
                                "timestamp": result.driver_state.timestamp.isoformat(),
                                "eyes_closed": result.driver_state.eyes_closed,
                                "avg_eye_aspect_ratio": result.driver_state.avg_eye_aspect_ratio,
                                "is_yawning": result.driver_state.is_yawning,
                                "head_pitch": result.driver_state.head_pitch,
                                "head_yaw": result.driver_state.head_yaw,
                                "head_roll": result.driver_state.head_roll,
                                "face_detected": result.driver_state.face_detected,
                                "attention_score": result.driver_state.attention_score,
                                "tiredness_score": result.driver_state.tiredness_score,
                            },
                            "fatigue_metrics": {
                                "perclos": result.fatigue_metrics.perclos,
                                "blink_rate": result.fatigue_metrics.blink_rate,
                                "yawn_count": result.fatigue_metrics.yawn_count,
                                "fatigue_score": result.fatigue_metrics.fatigue_score,
                                "alert_level": result.fatigue_metrics.alert_level
                            },
                            "alert_triggered": result.alert_triggered,
                            "annotated_frame": result.annotated_frame,
                        },
                        "timestamp": datetime.utcnow().isoformat()
                    })

                    # Send alert if triggered
                    if result.alert_triggered:
                        await websocket.send_json({
                            "type": "alert",
                            "data": {
                                "alert_level": result.fatigue_metrics.alert_level,
                                "fatigue_score": result.fatigue_metrics.fatigue_score,
                                "message": f"Fatigue detected: {result.fatigue_metrics.alert_level}"
                            },
                            "timestamp": datetime.utcnow().isoformat()
                        })

                except Exception as e:
                    await websocket.send_json({
                        "type": "error",
                        "data": {"message": str(e)},
                        "timestamp": datetime.utcnow().isoformat()
                    })

            elif message.get("type") == "ping":
                # Respond to ping
                await websocket.send_json({
                    "type": "pong",
                    "data": {},
                    "timestamp": datetime.utcnow().isoformat()
                })

    except WebSocketDisconnect:
        # Auto-end session on client disconnect (handles page reload / tab close)
        try:
            await monitoring_service.end_session(session_id)
        except Exception:
            pass
    except Exception as e:
        # Error occurred
        try:
            await websocket.send_json({
                "type": "error",
                "data": {"message": str(e)},
                "timestamp": datetime.utcnow().isoformat()
            })
        except Exception:
            pass
        finally:
            await websocket.close()
