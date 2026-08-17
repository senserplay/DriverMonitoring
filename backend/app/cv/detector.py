"""Face and eye detection using MediaPipe."""
import cv2
import mediapipe as mp
import numpy as np
from typing import Optional, Tuple, List
from dataclasses import dataclass

# MediaPipe drawing helpers (used for landmark visualisation)
_mp_face_mesh_module = mp.solutions.face_mesh


@dataclass
class FaceLandmarks:
    """Face landmarks data class."""
    landmarks: np.ndarray  # 468 3D landmarks
    image_width: int
    image_height: int


class FaceDetector:
    """
    Face and facial landmarks detector using MediaPipe Face Mesh.

    MediaPipe Face Mesh provides 468 3D facial landmarks which we use for:
    - Eye landmarks (for eye closure detection)
    - Mouth landmarks (for yawn detection)
    - Face outline (for head pose estimation)
    """

    # MediaPipe Face Mesh landmark indices
    # Left eye landmarks
    LEFT_EYE_INDICES = [33, 160, 158, 133, 153, 144]
    # Right eye landmarks
    RIGHT_EYE_INDICES = [362, 385, 387, 263, 373, 380]
    # Mouth landmarks — 8 points: corners + inner lip edges (upper & lower)
    # [0]=61  left corner,  [1]=291 right corner
    # [2]=82  upper-left inner,  [3]=87  lower-left inner
    # [4]=13  upper-center inner, [5]=14  lower-center inner
    # [6]=312 upper-right inner, [7]=317 lower-right inner
    MOUTH_INDICES = [61, 291, 82, 87, 13, 14, 312, 317]
    # Face outline for head pose
    FACE_OUTLINE_INDICES = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288,
                            397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136,
                            172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]

    def __init__(
        self,
        static_image_mode: bool = False,
        max_num_faces: int = 1,
        refine_landmarks: bool = True,
        min_detection_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5
    ):
        """
        Initialize face detector.

        Args:
            static_image_mode: Whether to treat input as static images
            max_num_faces: Maximum number of faces to detect
            refine_landmarks: Whether to refine landmarks around eyes and lips
            min_detection_confidence: Minimum confidence for face detection
            min_tracking_confidence: Minimum confidence for face tracking
        """
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            static_image_mode=static_image_mode,
            max_num_faces=max_num_faces,
            refine_landmarks=refine_landmarks,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence
        )

    def detect(self, image: np.ndarray) -> Optional[FaceLandmarks]:
        """
        Detect face and extract landmarks from image.

        Args:
            image: BGR image from OpenCV

        Returns:
            FaceLandmarks if face detected, None otherwise
        """
        # Convert BGR to RGB
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        # Process image
        results = self.face_mesh.process(image_rgb)

        if not results.multi_face_landmarks:
            return None

        # Get first face landmarks
        face_landmarks = results.multi_face_landmarks[0]

        # Convert to numpy array
        h, w = image.shape[:2]
        landmarks_array = np.array([
            [lm.x * w, lm.y * h, lm.z * w]
            for lm in face_landmarks.landmark
        ])

        return FaceLandmarks(
            landmarks=landmarks_array,
            image_width=w,
            image_height=h
        )

    def get_eye_landmarks(
        self,
        face_landmarks: FaceLandmarks,
        eye: str = "left"
    ) -> np.ndarray:
        """
        Get eye landmarks.

        Args:
            face_landmarks: Detected face landmarks
            eye: "left" or "right"

        Returns:
            Eye landmarks as numpy array
        """
        indices = self.LEFT_EYE_INDICES if eye == "left" else self.RIGHT_EYE_INDICES
        return face_landmarks.landmarks[indices]

    def get_mouth_landmarks(self, face_landmarks: FaceLandmarks) -> np.ndarray:
        """
        Get mouth landmarks.

        Args:
            face_landmarks: Detected face landmarks

        Returns:
            Mouth landmarks as numpy array
        """
        return face_landmarks.landmarks[self.MOUTH_INDICES]

    def get_face_outline(self, face_landmarks: FaceLandmarks) -> np.ndarray:
        """
        Get face outline landmarks for head pose estimation.

        Args:
            face_landmarks: Detected face landmarks

        Returns:
            Face outline landmarks as numpy array
        """
        return face_landmarks.landmarks[self.FACE_OUTLINE_INDICES]

    def calculate_eye_aspect_ratio(self, eye_landmarks: np.ndarray) -> float:
        """
        Calculate Eye Aspect Ratio (EAR).

        EAR = (||p2-p6|| + ||p3-p5||) / (2 * ||p1-p4||)
        where p1-p6 are eye landmarks in order

        EAR is approximately constant when eye is open and decreases rapidly when closing.

        Args:
            eye_landmarks: Eye landmarks (6 points)

        Returns:
            Eye aspect ratio (typically 0.2-0.4 for open eyes, <0.2 for closed)
        """
        # Vertical distances
        vertical1 = np.linalg.norm(eye_landmarks[1] - eye_landmarks[5])
        vertical2 = np.linalg.norm(eye_landmarks[2] - eye_landmarks[4])

        # Horizontal distance
        horizontal = np.linalg.norm(eye_landmarks[0] - eye_landmarks[3])

        # Eye Aspect Ratio
        ear = (vertical1 + vertical2) / (2.0 * horizontal)

        return ear

    def calculate_mouth_aspect_ratio(self, mouth_landmarks: np.ndarray) -> float:
        """
        Calculate Mouth Aspect Ratio (MAR).

        Uses inner lip landmarks that directly measure mouth opening:
          MAR = (||upper-left – lower-left|| + ||upper-center – lower-center|| +
                 ||upper-right – lower-right||) / (2 * ||left-corner – right-corner||)

        Landmark layout (8 points from MOUTH_INDICES):
          [0]=61  left corner,   [1]=291 right corner
          [2]=82  upper-left,    [3]=87  lower-left
          [4]=13  upper-center,  [5]=14  lower-center
          [6]=312 upper-right,   [7]=317 lower-right

        Typical values:
          closed mouth  ≈ 0.00 – 0.10
          talking       ≈ 0.10 – 0.25
          yawn          ≈ 0.30+

        Args:
            mouth_landmarks: 8-point array from MOUTH_INDICES

        Returns:
            Mouth aspect ratio (≥ 0)
        """
        # Inner-lip vertical openings (upper edge vs lower edge at 3 positions)
        vertical1 = np.linalg.norm(mouth_landmarks[2] - mouth_landmarks[3])  # left
        vertical2 = np.linalg.norm(mouth_landmarks[4] - mouth_landmarks[5])  # center
        vertical3 = np.linalg.norm(mouth_landmarks[6] - mouth_landmarks[7])  # right

        # Horizontal: corner-to-corner width
        horizontal = np.linalg.norm(mouth_landmarks[0] - mouth_landmarks[1])

        if horizontal == 0:
            return 0.0

        mar = (vertical1 + vertical2 + vertical3) / (2.0 * horizontal)
        return float(mar)

    def estimate_head_pose(
        self,
        face_landmarks: FaceLandmarks
    ) -> Tuple[float, float, float]:
        """
        Estimate head pose (pitch, yaw, roll) using PnP algorithm.

        Args:
            face_landmarks: Detected face landmarks

        Returns:
            Tuple of (pitch, yaw, roll) in degrees
        """
        # 3D model points (generic face model)
        model_points = np.array([
            (0.0, 0.0, 0.0),             # Nose tip
            (0.0, -330.0, -65.0),        # Chin
            (-225.0, 170.0, -135.0),     # Left eye left corner
            (225.0, 170.0, -135.0),      # Right eye right corner
            (-150.0, -150.0, -125.0),    # Left mouth corner
            (150.0, -150.0, -125.0)      # Right mouth corner
        ])

        # 2D image points (corresponding landmarks)
        image_points = np.array([
            face_landmarks.landmarks[1][:2],    # Nose tip
            face_landmarks.landmarks[152][:2],  # Chin
            face_landmarks.landmarks[33][:2],   # Left eye left corner
            face_landmarks.landmarks[263][:2],  # Right eye right corner
            face_landmarks.landmarks[61][:2],   # Left mouth corner
            face_landmarks.landmarks[291][:2]   # Right mouth corner
        ], dtype=np.float64)

        # Camera internals (approximate)
        focal_length = face_landmarks.image_width
        center = (face_landmarks.image_width / 2, face_landmarks.image_height / 2)
        camera_matrix = np.array([
            [focal_length, 0, center[0]],
            [0, focal_length, center[1]],
            [0, 0, 1]
        ], dtype=np.float64)

        # Assume no lens distortion
        dist_coeffs = np.zeros((4, 1))

        # Solve PnP
        success, rotation_vector, translation_vector = cv2.solvePnP(
            model_points,
            image_points,
            camera_matrix,
            dist_coeffs,
            flags=cv2.SOLVEPNP_ITERATIVE
        )

        if not success:
            return 0.0, 0.0, 0.0

        # Convert rotation vector to rotation matrix
        rotation_matrix, _ = cv2.Rodrigues(rotation_vector)

        # Extract Euler angles
        pitch = np.arctan2(rotation_matrix[2, 1], rotation_matrix[2, 2])
        yaw = np.arctan2(-rotation_matrix[2, 0],
                        np.sqrt(rotation_matrix[2, 1]**2 + rotation_matrix[2, 2]**2))
        roll = np.arctan2(rotation_matrix[1, 0], rotation_matrix[0, 0])

        # Convert to degrees
        pitch = np.degrees(pitch)
        yaw = np.degrees(yaw)
        roll = np.degrees(roll)

        return pitch, yaw, roll

    def draw_landmarks(self, image: np.ndarray, face_landmarks: FaceLandmarks) -> np.ndarray:
        """
        Draw face mesh landmarks and connections on the image.

        Renders the full 468-point MediaPipe tessellation (thin lines) and
        the outer contours (thicker lines) in MediaPipe's canonical style.

        Args:
            image: BGR image (will not be modified in-place)
            face_landmarks: Detected face landmarks

        Returns:
            New BGR image with landmarks drawn
        """
        annotated = image.copy()
        pts = face_landmarks.landmarks  # shape (468, 3), pixel coords

        # Draw tesselation (full mesh)
        for start_idx, end_idx in _mp_face_mesh_module.FACEMESH_TESSELATION:
            x1, y1 = int(pts[start_idx][0]), int(pts[start_idx][1])
            x2, y2 = int(pts[end_idx][0]), int(pts[end_idx][1])
            cv2.line(annotated, (x1, y1), (x2, y2), (80, 110, 10), 1, cv2.LINE_AA)

        # Draw outer contours (lips, eyes, face oval)
        for start_idx, end_idx in _mp_face_mesh_module.FACEMESH_CONTOURS:
            x1, y1 = int(pts[start_idx][0]), int(pts[start_idx][1])
            x2, y2 = int(pts[end_idx][0]), int(pts[end_idx][1])
            cv2.line(annotated, (x1, y1), (x2, y2), (0, 200, 100), 1, cv2.LINE_AA)

        # Draw irises (available when refine_landmarks=True)
        if hasattr(_mp_face_mesh_module, 'FACEMESH_IRISES'):
            for start_idx, end_idx in _mp_face_mesh_module.FACEMESH_IRISES:
                if start_idx < len(pts) and end_idx < len(pts):
                    x1, y1 = int(pts[start_idx][0]), int(pts[start_idx][1])
                    x2, y2 = int(pts[end_idx][0]), int(pts[end_idx][1])
                    cv2.line(annotated, (x1, y1), (x2, y2), (0, 255, 255), 1, cv2.LINE_AA)

        return annotated

    def close(self):
        """Release resources."""
        if self.face_mesh is not None:
            self.face_mesh.close()
            self.face_mesh = None

    def __del__(self):
        """Cleanup on deletion."""
        self.close()
