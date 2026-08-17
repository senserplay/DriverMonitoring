"""Per-frame attention and tiredness index calculators.

Ported from indexes-python-back, adapted for driver monitoring.
Both indexes output a score in the range 0–100.

Baseline calibration:
  Call set_baseline(landmarks) once at session start with a frame where
  the driver is looking at the road in their normal position.
  Subsequent calculate() calls measure deviation from that baseline,
  making the indexes robust to non-frontal camera placement.
"""
import numpy as np


def _vec_norm_2d(p_start: np.ndarray, p_end: np.ndarray) -> float:
    """2D Euclidean distance between two landmark points (ignores z)."""
    return float(np.linalg.norm((p_end - p_start)[:2]))


def _vec_angle_3d(v1: np.ndarray, v2: np.ndarray) -> float:
    """Angle between two 3D vectors in degrees."""
    l1, l2 = np.linalg.norm(v1), np.linalg.norm(v2)
    if l1 == 0 or l2 == 0:
        return 0.0
    cos = np.dot(v1, v2) / (l1 * l2)
    return float(np.degrees(np.arccos(np.clip(cos, -1.0, 1.0))))


def _lerp(x: float, in_start: float, in_end: float, out_start: float, out_end: float) -> float:
    """Linear interpolation, clamped to [out_start, out_end]."""
    if in_end == in_start:
        return out_start
    t = float(np.clip((x - in_start) / (in_end - in_start), 0.0, 1.0))
    return out_start + t * (out_end - out_start)


def _signed_yaw_deg(looking_vec: np.ndarray) -> float:
    """
    Signed yaw angle of a face 'looking' vector in the XZ plane (degrees).

    Uses arctan2(z, x) so the sign correctly distinguishes left vs right rotation,
    unlike the unsigned _vec_angle_3d which maps both directions to the same value.
    """
    return float(np.degrees(np.arctan2(float(looking_vec[2]), float(looking_vec[0]))))


class AttentionIndex:
    """
    Per-frame attention score (0–100).

    Score is based on two signals:
      1. isLookingAtScreen — whether the face is roughly frontal (depth angle deviation < 45°)
      2. reverseHeadYaw — how much the head is turned sideways vs the calibrated baseline

    Formula:
      score = isLookingAtScreen * 50 + reverseHeadYaw * 0.5
      Max score = 100 when facing the same direction as during calibration.
    """

    # MediaPipe Face Mesh landmark indices
    LOOKING_DIRECTION = (123, 352)   # left cheek → right cheek
    HORIZONTAL_ON_FACE = (122, 351)  # parallel horizontal line on face

    X_AXIS = np.array([1.0, 0.0, 0.0])
    Z_AXIS = np.array([0.0, 0.0, 1.0])

    HEAD_YAW_MAX_DEG = 65.0   # yaw deviation mapped to 0–100

    def __init__(self):
        # Baseline values set during calibration (default = frontal camera)
        self._baseline_yaw: float = 0.0
        self._baseline_angle_z: float = 0.0

    def set_baseline(self, landmarks: np.ndarray) -> None:
        """
        Record the driver's neutral head orientation as the attention baseline.

        Args:
            landmarks: (468, 3) array from a calibration frame where the driver
                       is looking at the road in their normal driving position.
        """
        looking_vec = landmarks[self.LOOKING_DIRECTION[1]] - landmarks[self.LOOKING_DIRECTION[0]]
        # Use signed yaw so left and right rotations are distinguishable
        self._baseline_yaw = _signed_yaw_deg(looking_vec)

        horiz_vec = landmarks[self.HORIZONTAL_ON_FACE[1]] - landmarks[self.HORIZONTAL_ON_FACE[0]]
        self._baseline_angle_z = abs(90.0 - _vec_angle_3d(horiz_vec, self.Z_AXIS))

    def calculate(self, landmarks: np.ndarray) -> float:
        """
        Args:
            landmarks: (468, 3) array with pixel-space coordinates (x, y, z*w)
        Returns:
            Attention score in [0, 100]
        """
        # --- Head yaw deviation from baseline (signed: distinguishes left vs right) ---
        looking_vec = landmarks[self.LOOKING_DIRECTION[1]] - landmarks[self.LOOKING_DIRECTION[0]]
        current_yaw = _signed_yaw_deg(looking_vec)
        head_yaw_deviation = abs(current_yaw - self._baseline_yaw)
        head_yaw_interp = _lerp(head_yaw_deviation, 0, self.HEAD_YAW_MAX_DEG, 0, 100)
        reverse_head_yaw = 100 - head_yaw_interp

        # --- Is looking at screen (deviation from baseline z-angle) ---
        horiz_vec = landmarks[self.HORIZONTAL_ON_FACE[1]] - landmarks[self.HORIZONTAL_ON_FACE[0]]
        head_angle_z = abs(90.0 - _vec_angle_3d(horiz_vec, self.Z_AXIS))
        head_angle_z_deviation = abs(head_angle_z - self._baseline_angle_z)
        is_looking_at_screen = 1.0 if head_angle_z_deviation < 45.0 else 0.0

        score = is_looking_at_screen * 50 + reverse_head_yaw * 0.5
        return float(np.clip(score, 0.0, 100.0))


class TirednessIndex:
    """
    Per-frame tiredness score (0–100).

    Score is based on two signals:
      1. Eye closure — how closed the eyes are vs their max open height
      2. Head angle deviation from calibrated baseline (roll and nod)

    Special case: if head nod deviation exceeds the "head down" threshold, the eye
    closure component is forced to 100 (head drooping = maximum tiredness).

    Formula:
      score = eyeClosureWithFlag * 0.6 + maxHeadAngle * 0.4
    """

    # Eye height measurement (top → bottom eyelid)
    LEFT_EYE = (386, 374)
    RIGHT_EYE = (159, 145)
    # Reference max-open eye height (forehead landmarks above each eye)
    LEFT_EYE_MAX = (27, 23)
    RIGHT_EYE_MAX = (257, 253)
    # Head height vector (top of skull → chin)
    HEAD_HEIGHT = (151, 199)

    X_AXIS = np.array([1.0, 0.0, 0.0])
    Z_AXIS = np.array([0.0, 0.0, 1.0])

    EYE_CLOSURE_THRESHOLD = 0.3    # fraction of max height below which eye is "closed"
    EYE_CLOSURE_INTERP_END = 0.4   # closure ratio mapped to 0–100

    HEAD_ROLL_MAX_DEG = 65.0   # roll deviation mapped to 0–100
    HEAD_NOD_MAX_DEG = 40.0    # nod deviation mapped to 0–100
    HEAD_DOWN_THRESHOLD = 90.0 # interpolated nod score above which head is "down"

    def __init__(self):
        # Baseline head angles set during calibration (default = upright/frontal)
        self._baseline_roll_abs: float = 0.0
        self._baseline_nod_abs: float = 0.0

    def set_baseline(self, landmarks: np.ndarray) -> None:
        """
        Record the driver's neutral head orientation as the tiredness baseline.

        Args:
            landmarks: (468, 3) array from a calibration frame where the driver
                       is looking at the road in their normal driving position.
        """
        head_vec = landmarks[self.HEAD_HEIGHT[1]] - landmarks[self.HEAD_HEIGHT[0]]
        self._baseline_roll_abs = abs(_vec_angle_3d(head_vec, self.X_AXIS) - 90)
        self._baseline_nod_abs = abs(_vec_angle_3d(head_vec, self.Z_AXIS) - 90)

    def calculate(self, landmarks: np.ndarray) -> float:
        """
        Args:
            landmarks: (468, 3) array with pixel-space coordinates (x, y, z*w)
        Returns:
            Tiredness score in [0, 100]
        """
        # --- Eye closure ---
        left_eye_h = _vec_norm_2d(landmarks[self.LEFT_EYE[0]], landmarks[self.LEFT_EYE[1]])
        right_eye_h = _vec_norm_2d(landmarks[self.RIGHT_EYE[0]], landmarks[self.RIGHT_EYE[1]])
        left_max_h = _vec_norm_2d(landmarks[self.LEFT_EYE_MAX[0]], landmarks[self.LEFT_EYE_MAX[1]])
        right_max_h = _vec_norm_2d(landmarks[self.RIGHT_EYE_MAX[0]], landmarks[self.RIGHT_EYE_MAX[1]])

        left_thresh = left_max_h * self.EYE_CLOSURE_THRESHOLD
        right_thresh = right_max_h * self.EYE_CLOSURE_THRESHOLD

        left_closure = (1 - left_eye_h / left_thresh) if (left_thresh > 0 and left_eye_h < left_thresh) else 0.0
        right_closure = (1 - right_eye_h / right_thresh) if (right_thresh > 0 and right_eye_h < right_thresh) else 0.0
        avg_closure = (left_closure + right_closure) * 0.5
        avg_closure_interp = _lerp(avg_closure, 0, self.EYE_CLOSURE_INTERP_END, 0, 100)

        # --- Head angles (deviation from calibrated baseline) ---
        head_vec = landmarks[self.HEAD_HEIGHT[1]] - landmarks[self.HEAD_HEIGHT[0]]

        roll_abs = abs(_vec_angle_3d(head_vec, self.X_AXIS) - 90)
        nod_abs = abs(_vec_angle_3d(head_vec, self.Z_AXIS) - 90)

        # Only penalise deviation beyond the calibrated baseline
        roll_deviation = min(max(roll_abs - self._baseline_roll_abs, 0.0), self.HEAD_ROLL_MAX_DEG)
        nod_deviation = min(max(nod_abs - self._baseline_nod_abs, 0.0), self.HEAD_NOD_MAX_DEG)

        roll_interp = _lerp(roll_deviation, 0, self.HEAD_ROLL_MAX_DEG, 0, 100)
        nod_interp = _lerp(nod_deviation, 0, self.HEAD_NOD_MAX_DEG, 0, 100)
        max_head_angle_interp = max(roll_interp, nod_interp)

        # If head has nodded past threshold beyond baseline, treat as maximum tiredness
        head_down = nod_interp > self.HEAD_DOWN_THRESHOLD
        eye_closure_with_flag = 100.0 if head_down else avg_closure_interp

        score = eye_closure_with_flag * 0.6 + max_head_angle_interp * 0.4
        return float(np.clip(score, 0.0, 100.0))
