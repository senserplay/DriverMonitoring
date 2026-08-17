"""Driver state analyzer using face landmarks."""
from typing import Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import numpy as np
from app.cv.detector import FaceDetector, FaceLandmarks
from app.cv.indexes import AttentionIndex, TirednessIndex


@dataclass
class DriverState:
    """Driver state analysis result."""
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
    # New indexes (0–100 scale)
    attention_score: float = 0.0
    tiredness_score: float = 0.0
    # Annotated frame with drawn landmarks (None when face not detected)
    annotated_frame: Optional[np.ndarray] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class DriverStateAnalyzer:
    """
    Analyze driver state from video frames.

    Processes individual frames and determines:
    - Eye closure (EAR-based)
    - Yawning (MAR-based)
    - Head pose (pitch/yaw/roll)
    - Attention score 0–100 (head orientation towards screen)
    - Tiredness score 0–100 (eye closure + head droop)
    """

    # EAR/MAR thresholds — defaults used before calibration.
    # After calibration set_baseline() overrides these with person-specific values.
    EYE_ASPECT_RATIO_THRESHOLD = 0.21
    # Default MAR threshold lowered to match the inner-lip formula (values ≈ 0–0.5)
    MOUTH_ASPECT_RATIO_THRESHOLD = 0.35
    HEAD_PITCH_THRESHOLD = 20.0
    HEAD_YAW_THRESHOLD = 25.0
    HEAD_ROLL_THRESHOLD = 20.0

    def __init__(
        self,
        ear_threshold: float = EYE_ASPECT_RATIO_THRESHOLD,
        mar_threshold: float = MOUTH_ASPECT_RATIO_THRESHOLD,
        head_pitch_threshold: float = HEAD_PITCH_THRESHOLD,
        head_yaw_threshold: float = HEAD_YAW_THRESHOLD,
        head_roll_threshold: float = HEAD_ROLL_THRESHOLD,
    ):
        self.detector = FaceDetector()
        self.ear_threshold = ear_threshold
        self.mar_threshold = mar_threshold
        self.head_pitch_threshold = head_pitch_threshold
        self.head_yaw_threshold = head_yaw_threshold
        self.head_roll_threshold = head_roll_threshold
        self.attention_index = AttentionIndex()
        self.tiredness_index = TirednessIndex()

    def analyze_frame(self, frame: np.ndarray, draw_landmarks: bool = False) -> DriverState:
        """
        Analyze a single video frame.

        Args:
            frame: BGR image from OpenCV
            draw_landmarks: If True, draw face mesh on the frame and store in
                            DriverState.annotated_frame (JPEG-ready BGR array)

        Returns:
            DriverState with all analysis results
        """
        timestamp = datetime.utcnow()
        face_landmarks = self.detector.detect(frame)

        if face_landmarks is None:
            return DriverState(
                timestamp=timestamp,
                eyes_closed=False,
                left_eye_aspect_ratio=0.0,
                right_eye_aspect_ratio=0.0,
                avg_eye_aspect_ratio=0.0,
                mouth_aspect_ratio=0.0,
                is_yawning=False,
                head_pitch=0.0,
                head_yaw=0.0,
                head_roll=0.0,
                head_tilted=False,
                face_detected=False,
                attention_score=0.0,
                tiredness_score=0.0,
                annotated_frame=None,
                metadata={"error": "No face detected"},
            )

        lm = face_landmarks.landmarks  # (468, 3) pixel coords

        # --- EAR / eye state ---
        left_eye = self.detector.get_eye_landmarks(face_landmarks, "left")
        right_eye = self.detector.get_eye_landmarks(face_landmarks, "right")
        left_ear = self.detector.calculate_eye_aspect_ratio(left_eye)
        right_ear = self.detector.calculate_eye_aspect_ratio(right_eye)
        avg_ear = (left_ear + right_ear) / 2.0
        eyes_closed = avg_ear < self.ear_threshold

        # --- MAR / yawning ---
        mouth = self.detector.get_mouth_landmarks(face_landmarks)
        mar = self.detector.calculate_mouth_aspect_ratio(mouth)
        is_yawning = mar > self.mar_threshold

        # --- Head pose ---
        pitch, yaw, roll = self.detector.estimate_head_pose(face_landmarks)
        head_tilted = (
            abs(pitch) > self.head_pitch_threshold
            or abs(yaw) > self.head_yaw_threshold
            or abs(roll) > self.head_roll_threshold
        )

        # --- Attention / tiredness indexes ---
        attention_score = self.attention_index.calculate(lm)
        tiredness_score = self.tiredness_index.calculate(lm)

        # --- Landmark visualisation ---
        annotated = self.detector.draw_landmarks(frame, face_landmarks) if draw_landmarks else None

        return DriverState(
            timestamp=timestamp,
            eyes_closed=eyes_closed,
            left_eye_aspect_ratio=float(left_ear),
            right_eye_aspect_ratio=float(right_ear),
            avg_eye_aspect_ratio=float(avg_ear),
            mouth_aspect_ratio=float(mar),
            is_yawning=is_yawning,
            head_pitch=float(pitch),
            head_yaw=float(yaw),
            head_roll=float(roll),
            head_tilted=head_tilted,
            face_detected=True,
            attention_score=attention_score,
            tiredness_score=tiredness_score,
            annotated_frame=annotated,
            metadata={},
        )

    def set_baseline(self, frame: np.ndarray) -> bool:
        """
        Process a calibration frame and set all per-session baselines:

        1. Head-pose baseline (AttentionIndex + TirednessIndex) — for correct
           attention/tiredness calculation when camera is not placed frontally.
        2. Adaptive EAR threshold — calibrated to this person's natural open-eye
           EAR so that the eyes_closed flag does not fire on normally open eyes.
        3. Adaptive MAR threshold — calibrated to this person's resting MAR so
           that a genuine yawn is distinguished from normal mouth rest position.

        Args:
            frame: BGR image from OpenCV captured while the driver looks at the
                   road in their intended driving position with mouth closed.

        Returns:
            True if a face was detected and baselines were set, False otherwise.
        """
        face_landmarks = self.detector.detect(frame)
        if face_landmarks is None:
            return False

        lm = face_landmarks.landmarks

        # --- 1. Head-pose baselines ---
        self.attention_index.set_baseline(lm)
        self.tiredness_index.set_baseline(lm)

        # --- 2. Adaptive EAR threshold ---
        left_eye = self.detector.get_eye_landmarks(face_landmarks, "left")
        right_eye = self.detector.get_eye_landmarks(face_landmarks, "right")
        left_ear = self.detector.calculate_eye_aspect_ratio(left_eye)
        right_ear = self.detector.calculate_eye_aspect_ratio(right_eye)
        baseline_ear = (left_ear + right_ear) / 2.0
        # Eyes are considered "closed" when EAR drops to ≤65% of the normal open value.
        # Clamp so the threshold stays in a sensible range even with poor calibration.
        self.ear_threshold = float(np.clip(baseline_ear * 0.65, 0.10, 0.30))

        # --- 3. Adaptive MAR threshold ---
        mouth = self.detector.get_mouth_landmarks(face_landmarks)
        baseline_mar = self.detector.calculate_mouth_aspect_ratio(mouth)
        # Yawn when MAR exceeds the resting value by at least 0.20 (absolute),
        # but never below 0.25 (hard floor to avoid sensitivity to talking).
        self.mar_threshold = float(max(0.25, baseline_mar + 0.20))

        return True

    def close(self):
        """Release resources."""
        self.detector.close()

    def __del__(self):
        """Cleanup on deletion."""
        self.close()
