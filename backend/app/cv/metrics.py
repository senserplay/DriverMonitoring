"""Fatigue and attention metrics calculation."""
from typing import List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from collections import deque
import numpy as np
from app.cv.analyzer import DriverState


@dataclass
class FatigueMetrics:
    """Fatigue analysis metrics."""
    perclos: float  # Percentage of eye closure (0-1)
    blink_rate: float  # Blinks per minute
    yawn_count: int  # Number of yawns in window
    avg_eye_closure_duration: float  # Average closure duration in seconds
    fatigue_score: float  # Overall fatigue score (0-1)
    alert_level: str  # "normal", "warning", "critical"


class AttentionCalculator:
    """
    Smoothed attention score from a rolling window of per-frame values.

    Per-frame AttentionIndex scores are noisy (head micro-movements cause
    sharp jumps). This class accumulates scores in a short sliding window
    and returns their mean, giving a stable value suitable for display
    and ClickHouse storage.
    """

    def __init__(self, window_duration: timedelta = timedelta(seconds=10)):
        """
        Args:
            window_duration: How far back to keep attention samples.
                             10 seconds provides good smoothing with ~0.2s lag at 20 fps.
        """
        self.window_duration = window_duration
        self._history: deque[Tuple[datetime, float]] = deque()

    def add(self, timestamp: datetime, attention_score: float) -> None:
        """Add a new per-frame attention score and evict stale entries."""
        self._history.append((timestamp, attention_score))
        cutoff = timestamp - self.window_duration
        while self._history and self._history[0][0] < cutoff:
            self._history.popleft()

    def get_avg(self) -> float:
        """Return the average attention score over the current window (0–100)."""
        if not self._history:
            return 0.0
        return float(np.mean([v for _, v in self._history]))

    def reset(self) -> None:
        """Clear history (e.g. after calibration)."""
        self._history.clear()


class FatigueMetricsCalculator:
    """
    Calculate fatigue metrics from driver state history.

    Implements:
    - PERCLOS (Percentage of Eyelid Closure): percentage of time eyes are >80% closed
    - Blink rate: number of blinks per minute
    - Yawn detection and counting
    - Overall fatigue score
    """

    def __init__(
        self,
        window_duration: timedelta = timedelta(minutes=1),
        perclos_threshold: float = 0.7,
        fatigue_score_threshold: float = 0.75,
        blink_min_duration: timedelta = timedelta(milliseconds=100),
        blink_max_duration: timedelta = timedelta(milliseconds=400)
    ):
        """
        Initialize metrics calculator.

        Args:
            window_duration: Time window for metrics calculation
            perclos_threshold: PERCLOS threshold for fatigue (0-1)
            fatigue_score_threshold: Fatigue score threshold for alerts
            blink_min_duration: Minimum blink duration
            blink_max_duration: Maximum blink duration
        """
        self.window_duration = window_duration
        self.perclos_threshold = perclos_threshold
        self.fatigue_score_threshold = fatigue_score_threshold
        self.blink_min_duration = blink_min_duration
        self.blink_max_duration = blink_max_duration

        # State tracking
        self.state_history: deque[DriverState] = deque()
        self.blink_count = 0
        self._yawn_timestamps: deque[datetime] = deque()  # window-aware yawn tracking
        self.last_eye_state = False  # False = open, True = closed
        self.eye_closed_at: Optional[datetime] = None
        self.last_yawn_state = False

        # EMA state for closure score smoothing (prevents step-function jumps)
        self._smoothed_closure_score: float = 0.0
        self._CLOSURE_EMA_ALPHA: float = 0.15  # ~6-frame lag at 20fps

    def add_state(self, state: DriverState) -> None:
        """
        Add driver state to history.

        Args:
            state: Driver state from current frame
        """
        # Add to history
        self.state_history.append(state)

        # Detect blink
        if state.eyes_closed and not self.last_eye_state:
            # Eyes just closed
            self.eye_closed_at = state.timestamp
        elif not state.eyes_closed and self.last_eye_state and self.eye_closed_at:
            # Eyes just opened - check if it was a blink
            duration = state.timestamp - self.eye_closed_at
            if self.blink_min_duration <= duration <= self.blink_max_duration:
                self.blink_count += 1
            self.eye_closed_at = None

        self.last_eye_state = state.eyes_closed

        # Detect yawn — record timestamp so we can evict from window later
        if state.is_yawning and not self.last_yawn_state:
            self._yawn_timestamps.append(state.timestamp)

        self.last_yawn_state = state.is_yawning

        # Remove old states outside window
        self._clean_old_states()

    def _clean_old_states(self) -> None:
        """Remove states (and yawn events) older than window duration."""
        if not self.state_history:
            return

        cutoff_time = self.state_history[-1].timestamp - self.window_duration

        while self.state_history and self.state_history[0].timestamp < cutoff_time:
            self.state_history.popleft()

        while self._yawn_timestamps and self._yawn_timestamps[0] < cutoff_time:
            self._yawn_timestamps.popleft()

    @property
    def yawn_count(self) -> int:
        """Number of yawns within the current rolling window."""
        return len(self._yawn_timestamps)

    def calculate_perclos(self) -> float:
        """
        Calculate PERCLOS (Percentage of Eyelid Closure).

        PERCLOS is the percentage of time the eyes are closed >80% in a time window.
        Standard indicator of drowsiness.

        Returns:
            PERCLOS value (0-1)
        """
        if not self.state_history:
            return 0.0

        closed_count = sum(1 for state in self.state_history if state.eyes_closed)
        total_count = len(self.state_history)

        return closed_count / total_count if total_count > 0 else 0.0

    def calculate_blink_rate(self) -> float:
        """
        Calculate blink rate (blinks per minute).

        Normal blink rate: 15-20 per minute
        Drowsy: <10 or >30 per minute

        Returns:
            Blink rate (blinks per minute)
        """
        if not self.state_history:
            return 0.0

        # Calculate duration of current window in minutes
        duration = (
            self.state_history[-1].timestamp - self.state_history[0].timestamp
        ).total_seconds() / 60.0

        if duration == 0:
            return 0.0

        return self.blink_count / duration

    def calculate_avg_eye_closure_duration(self) -> float:
        """
        Calculate average eye closure duration.

        Longer closures indicate drowsiness.

        Returns:
            Average closure duration in seconds
        """
        if not self.state_history:
            return 0.0

        closure_durations = []
        in_closure = False
        closure_start = None

        for state in self.state_history:
            if state.eyes_closed and not in_closure:
                in_closure = True
                closure_start = state.timestamp
            elif not state.eyes_closed and in_closure:
                in_closure = False
                if closure_start:
                    duration = (state.timestamp - closure_start).total_seconds()
                    closure_durations.append(duration)

        if not closure_durations:
            return 0.0

        return np.mean(closure_durations)

    def calculate_fatigue_score(
        self,
        perclos: float,
        blink_rate: float,
        yawn_count: int,
        avg_closure_duration: float
    ) -> float:
        """
        Calculate overall fatigue score (0-1).

        Weighted combination of:
        - PERCLOS (50%) — main drowsiness indicator
        - Blink rate deviation from normal (10%) — bonus for abnormal blinking
        - Yawn frequency (25%)
        - Average eye closure duration (25%, EMA-smoothed)

        Weights ensure that even when blink rate is normal (score=0),
        the other three components can together reach 1.0 (no 80% cap).

        Args:
            perclos: PERCLOS value
            blink_rate: Blink rate (per minute)
            yawn_count: Number of yawns in current window
            avg_closure_duration: Average closure duration

        Returns:
            Fatigue score (0 = alert, 1 = very fatigued)
        """
        # PERCLOS score (0-1)
        perclos_score = min(perclos / self.perclos_threshold, 1.0)

        # Blink rate score (0-1) — contributes only when abnormal
        # Normal: 10-30 bpm → score=0; <10 or >30 → increases
        if 10 <= blink_rate <= 30:
            blink_score = 0.0
        elif blink_rate < 10:
            blink_score = (10 - blink_rate) / 10.0
        else:  # > 30
            blink_score = min((blink_rate - 30) / 20.0, 1.0)

        # Yawn score (0-1) — window-based count, 2+ yawns/min is concerning
        yawn_score = min(yawn_count / 2.0, 1.0)

        # Eye closure duration score (0-1) with EMA smoothing.
        # Raw value activates at >0.4s and maxes out at 1.0s.
        # EMA prevents the step-jump when the first long closure event completes.
        raw_closure_score = min(max(avg_closure_duration - 0.4, 0) / 0.6, 1.0)
        self._smoothed_closure_score = (
            self._CLOSURE_EMA_ALPHA * raw_closure_score
            + (1 - self._CLOSURE_EMA_ALPHA) * self._smoothed_closure_score
        )
        closure_score = self._smoothed_closure_score

        # Weighted sum — perclos+yawn+closure = 1.0 max, blink is bonus
        fatigue_score = (
            0.50 * perclos_score +
            0.10 * blink_score +
            0.25 * yawn_score +
            0.25 * closure_score
        )

        return min(fatigue_score, 1.0)

    def get_alert_level(self, fatigue_score: float) -> str:
        """
        Determine alert level based on fatigue score.

        Args:
            fatigue_score: Fatigue score (0-1)

        Returns:
            Alert level: "normal", "warning", or "critical"
        """
        if fatigue_score < 0.5:
            return "normal"
        elif fatigue_score < self.fatigue_score_threshold:
            return "warning"
        else:
            return "critical"

    def calculate_metrics(self) -> FatigueMetrics:
        """
        Calculate all fatigue metrics.

        Returns:
            FatigueMetrics object with all metrics
        """
        perclos = self.calculate_perclos()
        blink_rate = self.calculate_blink_rate()
        avg_closure_duration = self.calculate_avg_eye_closure_duration()
        fatigue_score = self.calculate_fatigue_score(
            perclos,
            blink_rate,
            self.yawn_count,
            avg_closure_duration
        )
        alert_level = self.get_alert_level(fatigue_score)

        return FatigueMetrics(
            perclos=perclos,
            blink_rate=blink_rate,
            yawn_count=self.yawn_count,
            avg_eye_closure_duration=avg_closure_duration,
            fatigue_score=fatigue_score,
            alert_level=alert_level
        )

    def reset(self) -> None:
        """Reset all metrics and state."""
        self.state_history.clear()
        self.blink_count = 0
        self._yawn_timestamps.clear()
        self.last_eye_state = False
        self.eye_closed_at = None
        self.last_yawn_state = False
        self._smoothed_closure_score = 0.0
