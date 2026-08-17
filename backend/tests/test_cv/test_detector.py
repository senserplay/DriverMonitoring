"""Tests for face detector."""
import pytest
import numpy as np
import cv2
from app.cv.detector import FaceDetector


class TestFaceDetector:
    """Test face detection."""

    @pytest.fixture
    def detector(self):
        """Create face detector instance."""
        return FaceDetector()

    @pytest.fixture
    def sample_image(self):
        """Create a sample image for testing."""
        # Create a blank image (480x640x3)
        image = np.zeros((480, 640, 3), dtype=np.uint8)
        # Fill with gray color
        image.fill(128)
        return image

    def test_detector_initialization(self, detector):
        """Test detector initializes correctly."""
        assert detector is not None
        assert detector.face_mesh is not None

    def test_detect_no_face(self, detector, sample_image):
        """Test detection with no face in image."""
        result = detector.detect(sample_image)
        assert result is None

    def test_eye_aspect_ratio_calculation(self, detector):
        """Test EAR calculation with sample landmarks."""
        # Create sample eye landmarks (6 points)
        eye_landmarks = np.array([
            [0, 0, 0],    # p1 - left corner
            [1, 2, 0],    # p2 - top left
            [2, 2.5, 0],  # p3 - top right
            [4, 0, 0],    # p4 - right corner
            [2, -2.5, 0], # p5 - bottom right
            [1, -2, 0]    # p6 - bottom left
        ])

        ear = detector.calculate_eye_aspect_ratio(eye_landmarks)
        assert isinstance(ear, float)
        assert ear == pytest.approx(1.125)

    def test_mouth_aspect_ratio_calculation(self, detector):
        """Test MAR calculation with sample landmarks."""
        # Create sample mouth landmarks (12 points)
        mouth_landmarks = np.array([
            [0, 0, 0],     # p1 - left corner
            [1, 1, 0],     # p2
            [2, 1.5, 0],   # p3
            [3, 1, 0],     # p4
            [5, 0, 0],     # p5 - right corner
            [3, -1, 0],    # p6
            [2, -1.5, 0],  # p7
            [1, -1, 0],    # p8
            [2.5, 0, 0],   # p9
            [2, 0, 0],     # p10
            [1.5, 0, 0],   # p11
            [2, 0.5, 0]    # p12
        ])

        mar = detector.calculate_mouth_aspect_ratio(mouth_landmarks)
        assert isinstance(mar, float)
        assert mar >= 0.0

    def test_detector_cleanup(self, detector):
        """Test detector cleans up resources."""
        detector.close()
        # Should not raise exception
