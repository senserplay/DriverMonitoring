"""Tests for fatigue metrics calculation."""
import pytest
from datetime import datetime, timedelta
from app.cv.analyzer import DriverState
from app.cv.metrics import FatigueMetricsCalculator


class TestFatigueMetrics:
    """Test fatigue metrics calculation."""

    @pytest.fixture
    def calculator(self):
        """Create metrics calculator instance."""
        return FatigueMetricsCalculator()

    @pytest.fixture
    def sample_state_open_eyes(self):
        """Create sample driver state with open eyes."""
        return DriverState(
            timestamp=datetime.utcnow(),
            eyes_closed=False,
            left_eye_aspect_ratio=0.3,
            right_eye_aspect_ratio=0.3,
            avg_eye_aspect_ratio=0.3,
            mouth_aspect_ratio=0.3,
            is_yawning=False,
            head_pitch=0.0,
            head_yaw=0.0,
            head_roll=0.0,
            head_tilted=False,
            face_detected=True
        )

    @pytest.fixture
    def sample_state_closed_eyes(self):
        """Create sample driver state with closed eyes."""
        return DriverState(
            timestamp=datetime.utcnow(),
            eyes_closed=True,
            left_eye_aspect_ratio=0.15,
            right_eye_aspect_ratio=0.15,
            avg_eye_aspect_ratio=0.15,
            mouth_aspect_ratio=0.3,
            is_yawning=False,
            head_pitch=0.0,
            head_yaw=0.0,
            head_roll=0.0,
            head_tilted=False,
            face_detected=True
        )

    def test_calculator_initialization(self, calculator):
        """Test calculator initializes correctly."""
        assert calculator is not None
        assert len(calculator.state_history) == 0
        assert calculator.blink_count == 0
        assert calculator.yawn_count == 0

    def test_add_state(self, calculator, sample_state_open_eyes):
        """Test adding state to history."""
        calculator.add_state(sample_state_open_eyes)
        assert len(calculator.state_history) == 1

    def test_perclos_all_open(self, calculator, sample_state_open_eyes):
        """Test PERCLOS with all eyes open."""
        # Add 10 states with eyes open
        for i in range(10):
            state = sample_state_open_eyes
            state.timestamp = datetime.utcnow() + timedelta(milliseconds=i*100)
            calculator.add_state(state)

        perclos = calculator.calculate_perclos()
        assert perclos == 0.0

    def test_perclos_all_closed(self, calculator, sample_state_closed_eyes):
        """Test PERCLOS with all eyes closed."""
        # Add 10 states with eyes closed
        for i in range(10):
            state = sample_state_closed_eyes
            state.timestamp = datetime.utcnow() + timedelta(milliseconds=i*100)
            calculator.add_state(state)

        perclos = calculator.calculate_perclos()
        assert perclos == 1.0

    def test_perclos_mixed(self, calculator, sample_state_open_eyes, sample_state_closed_eyes):
        """Test PERCLOS with mixed states."""
        # Add 7 open, 3 closed
        for i in range(7):
            state = sample_state_open_eyes
            state.timestamp = datetime.utcnow() + timedelta(milliseconds=i*100)
            calculator.add_state(state)

        for i in range(3):
            state = sample_state_closed_eyes
            state.timestamp = datetime.utcnow() + timedelta(milliseconds=(7+i)*100)
            calculator.add_state(state)

        perclos = calculator.calculate_perclos()
        assert 0.2 < perclos < 0.4  # Should be approximately 0.3

    def test_blink_detection(self, calculator, sample_state_open_eyes, sample_state_closed_eyes):
        """Test blink detection."""
        base_time = datetime.utcnow()

        # Simulate a blink: open -> closed -> open
        # Open eyes
        state_open = sample_state_open_eyes
        state_open.timestamp = base_time
        calculator.add_state(state_open)

        # Close eyes
        state_closed = sample_state_closed_eyes
        state_closed.timestamp = base_time + timedelta(milliseconds=50)
        calculator.add_state(state_closed)

        # Open eyes again (complete blink)
        state_open2 = sample_state_open_eyes
        state_open2.timestamp = base_time + timedelta(milliseconds=250)
        calculator.add_state(state_open2)

        # Blink should be detected
        assert calculator.blink_count >= 1

    def test_yawn_detection(self, calculator, sample_state_open_eyes):
        """Test yawn detection."""
        base_time = datetime.utcnow()

        # Normal state
        state1 = sample_state_open_eyes
        state1.timestamp = base_time
        state1.is_yawning = False
        calculator.add_state(state1)

        # Start yawning
        state2 = sample_state_open_eyes
        state2.timestamp = base_time + timedelta(milliseconds=500)
        state2.is_yawning = True
        state2.mouth_aspect_ratio = 0.7
        calculator.add_state(state2)

        # Yawn should be counted
        assert calculator.yawn_count >= 1

    def test_fatigue_score_normal(self, calculator):
        """Test fatigue score with normal (alert) state."""
        score = calculator.calculate_fatigue_score(
            perclos=0.1,
            blink_rate=15,
            yawn_count=0,
            avg_closure_duration=0.2
        )

        assert 0.0 <= score < 0.3  # Should be low

    def test_fatigue_score_high(self, calculator):
        """Test fatigue score with fatigued state."""
        score = calculator.calculate_fatigue_score(
            perclos=0.8,
            blink_rate=8,
            yawn_count=3,
            avg_closure_duration=0.8
        )

        assert 0.7 <= score <= 1.0  # Should be high

    def test_alert_level_normal(self, calculator):
        """Test alert level for normal fatigue."""
        alert = calculator.get_alert_level(0.3)
        assert alert == "normal"

    def test_alert_level_warning(self, calculator):
        """Test alert level for warning fatigue."""
        alert = calculator.get_alert_level(0.6)
        assert alert == "warning"

    def test_alert_level_critical(self, calculator):
        """Test alert level for critical fatigue."""
        alert = calculator.get_alert_level(0.9)
        assert alert == "critical"

    def test_calculate_metrics(self, calculator, sample_state_open_eyes):
        """Test complete metrics calculation."""
        # Add some sample states
        for i in range(10):
            state = sample_state_open_eyes
            state.timestamp = datetime.utcnow() + timedelta(milliseconds=i*100)
            calculator.add_state(state)

        metrics = calculator.calculate_metrics()

        assert metrics is not None
        assert 0.0 <= metrics.perclos <= 1.0
        assert metrics.blink_rate >= 0.0
        assert metrics.yawn_count >= 0
        assert metrics.avg_eye_closure_duration >= 0.0
        assert 0.0 <= metrics.fatigue_score <= 1.0
        assert metrics.alert_level in ["normal", "warning", "critical"]

    def test_reset(self, calculator, sample_state_open_eyes):
        """Test resetting calculator state."""
        # Add some states
        for i in range(5):
            calculator.add_state(sample_state_open_eyes)

        calculator.reset()

        assert len(calculator.state_history) == 0
        assert calculator.blink_count == 0
        assert calculator.yawn_count == 0
