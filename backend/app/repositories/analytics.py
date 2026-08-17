"""ClickHouse analytics repository."""
import logging
import math
from typing import List, Dict, Any, Optional
from uuid import UUID
from datetime import datetime, date, timedelta
from clickhouse_driver import Client
from app.core.config import settings
from app.schemas.analytics import DriverMetricCreate

logger = logging.getLogger(__name__)


def _safe_float(v: Any, default: float = 0.0) -> float:
    """Return default when v is None or NaN (ClickHouse returns NaN for avg/max on empty set)."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return default
    return float(v)


def init_clickhouse() -> None:
    """
    Create ClickHouse database and tables if they don't exist.
    Called once on application startup.
    """
    db = settings.CLICKHOUSE_DB
    # Connect to 'default' database first so we can create our DB
    client = Client(
        host=settings.CLICKHOUSE_HOST,
        port=settings.CLICKHOUSE_PORT,
        user=settings.CLICKHOUSE_USER,
        password=settings.CLICKHOUSE_PASSWORD or "",
        database="default",
    )
    try:
        client.execute(f"CREATE DATABASE IF NOT EXISTS `{db}`")

        client.execute(f"""
            CREATE TABLE IF NOT EXISTS `{db}`.driver_metrics (
                timestamp       DateTime64(3) DEFAULT now64(),
                session_id      UUID,
                user_id         UUID,
                perclos         Float32,
                blink_rate      Float32,
                yawn_detected   UInt8,
                head_pitch      Float32,
                head_yaw        Float32,
                head_roll       Float32,
                fatigue_score   Float32,
                alert_triggered UInt8 DEFAULT 0,
                attention_score Float32 DEFAULT 0
            ) ENGINE = MergeTree()
            PARTITION BY toYYYYMM(timestamp)
            ORDER BY (timestamp, session_id)
            TTL toDateTime(timestamp) + INTERVAL 90 DAY
            SETTINGS index_granularity = 8192
        """)

        # Migrate existing tables that were created without attention_score
        try:
            client.execute(
                f"ALTER TABLE `{db}`.driver_metrics "
                f"ADD COLUMN IF NOT EXISTS attention_score Float32 DEFAULT 0"
            )
        except Exception:
            pass

        client.execute(f"""
            CREATE TABLE IF NOT EXISTS `{db}`.daily_statistics (
                date                   Date,
                user_id                UUID,
                total_sessions         UInt32,
                total_duration_minutes UInt32,
                avg_fatigue_score      Float32,
                max_fatigue_score      Float32,
                total_alerts           UInt32,
                avg_perclos            Float32,
                avg_blink_rate         Float32,
                yawn_count             UInt32
            ) ENGINE = SummingMergeTree()
            PARTITION BY toYYYYMM(date)
            ORDER BY (date, user_id)
            SETTINGS index_granularity = 8192
        """)

        logger.info("ClickHouse tables initialised in database '%s'", db)
    except Exception as exc:
        logger.warning("ClickHouse init failed (tables may already exist or CH unavailable): %s", exc)
    finally:
        client.disconnect()


class AnalyticsRepository:
    """Repository for ClickHouse analytics operations."""

    def __init__(self):
        """Initialize ClickHouse client."""
        self.client = Client(
            host=settings.CLICKHOUSE_HOST,
            port=settings.CLICKHOUSE_PORT,
            database=settings.CLICKHOUSE_DB,
            user=settings.CLICKHOUSE_USER,
            password=settings.CLICKHOUSE_PASSWORD,
        )

    def insert_metric(self, metric: DriverMetricCreate) -> None:
        """
        Insert a driver metric into ClickHouse.

        Args:
            metric: Driver metric data
        """
        query = """
        INSERT INTO driver_metrics (
            session_id, user_id, perclos, blink_rate, yawn_detected,
            head_pitch, head_yaw, head_roll, fatigue_score, alert_triggered,
            attention_score
        ) VALUES
        """

        self.client.execute(
            query,
            [{
                'session_id': str(metric.session_id),
                'user_id': str(metric.user_id),
                'perclos': metric.perclos,
                'blink_rate': metric.blink_rate,
                'yawn_detected': 1 if metric.yawn_detected else 0,
                'head_pitch': metric.head_pitch,
                'head_yaw': metric.head_yaw,
                'head_roll': metric.head_roll,
                'fatigue_score': metric.fatigue_score,
                'alert_triggered': 1 if metric.alert_triggered else 0,
                'attention_score': metric.attention_score,
            }]
        )

    def get_session_metrics(
        self,
        session_id: UUID,
        limit: int = 1000
    ) -> List[Dict[str, Any]]:
        """
        Get all metrics for a session.

        Args:
            session_id: Session ID
            limit: Maximum number of records

        Returns:
            List of metric records
        """
        query = """
        SELECT
            timestamp,
            perclos,
            blink_rate,
            yawn_detected,
            head_pitch,
            head_yaw,
            head_roll,
            fatigue_score,
            alert_triggered,
            attention_score
        FROM driver_metrics
        WHERE session_id = %(session_id)s
        ORDER BY timestamp DESC
        LIMIT %(limit)s
        """

        result = self.client.execute(
            query,
            {'session_id': str(session_id), 'limit': limit}
        )

        return [
            {
                'timestamp': row[0],
                'perclos': row[1],
                'blink_rate': row[2],
                'yawn_detected': bool(row[3]),
                'head_pitch': row[4],
                'head_yaw': row[5],
                'head_roll': row[6],
                'fatigue_score': row[7],
                'alert_triggered': bool(row[8]),
                'attention_score': row[9],
            }
            for row in result
        ]

    def get_session_statistics(self, session_id: UUID) -> Dict[str, Any]:
        """
        Get aggregated statistics for a session.

        Args:
            session_id: Session ID

        Returns:
            Session statistics
        """
        query = """
        SELECT
            count() as total_frames,
            avg(perclos) as avg_perclos,
            avg(blink_rate) as avg_blink_rate,
            sum(yawn_detected) as yawn_count,
            sum(alert_triggered) as alert_count,
            avg(fatigue_score) as avg_fatigue_score,
            max(fatigue_score) as max_fatigue_score
        FROM driver_metrics
        WHERE session_id = %(session_id)s
        """

        result = self.client.execute(query, {'session_id': str(session_id)})

        if not result:
            return {}

        row = result[0]
        return {
            'total_frames': row[0],
            'avg_perclos': row[1],
            'avg_blink_rate': row[2],
            'yawn_count': row[3],
            'alert_count': row[4],
            'avg_fatigue_score': row[5],
            'max_fatigue_score': row[6]
        }

    def get_user_dashboard_metrics(
        self,
        user_id: UUID,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get dashboard metrics for a user.

        Args:
            user_id: User ID
            from_date: Start date (optional)
            to_date: End date (optional)

        Returns:
            Dashboard metrics
        """
        # Default to last 30 days if not specified
        if not to_date:
            to_date = datetime.utcnow()
        if not from_date:
            from_date = to_date - timedelta(days=30)

        # Overall statistics
        query = """
        SELECT
            uniqExact(session_id) as total_sessions,
            sum(alert_triggered) as total_alerts,
            avg(fatigue_score) as avg_fatigue_score,
            max(fatigue_score) as max_fatigue_score
        FROM driver_metrics
        WHERE user_id = %(user_id)s
          AND timestamp >= %(from_date)s
          AND timestamp <= %(to_date)s
        """

        result = self.client.execute(
            query,
            {
                'user_id': str(user_id),
                'from_date': from_date,
                'to_date': to_date
            }
        )

        if not result:
            return {}

        row = result[0]

        return {
            'total_sessions': int(row[0]) if row[0] is not None else 0,
            'total_alerts': int(row[1]) if row[1] is not None else 0,
            'avg_fatigue_score': _safe_float(row[2]),
            'max_fatigue_score': _safe_float(row[3]),
        }

    def get_sessions_by_day(
        self,
        user_id: UUID,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Get session count grouped by day.

        Args:
            user_id: User ID
            from_date: Start date (optional)
            to_date: End date (optional)

        Returns:
            List of daily session counts
        """
        if not to_date:
            to_date = datetime.utcnow()
        if not from_date:
            from_date = to_date - timedelta(days=30)

        query = """
        SELECT
            toDate(timestamp) as date,
            uniqExact(session_id) as session_count
        FROM driver_metrics
        WHERE user_id = %(user_id)s
          AND timestamp >= %(from_date)s
          AND timestamp <= %(to_date)s
        GROUP BY date
        ORDER BY date
        """

        result = self.client.execute(
            query,
            {
                'user_id': str(user_id),
                'from_date': from_date,
                'to_date': to_date
            }
        )

        return [
            {'date': row[0].isoformat(), 'session_count': row[1]}
            for row in result
        ]

    def get_fatigue_trends(
        self,
        user_id: UUID,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Get fatigue score trends over time.

        Args:
            user_id: User ID
            from_date: Start date (optional)
            to_date: End date (optional)

        Returns:
            List of fatigue trends by day
        """
        if not to_date:
            to_date = datetime.utcnow()
        if not from_date:
            from_date = to_date - timedelta(days=30)

        query = """
        SELECT
            toDate(timestamp) as date,
            avg(fatigue_score) as avg_fatigue_score,
            max(fatigue_score) as max_fatigue_score,
            avg(attention_score) as avg_attention_score
        FROM driver_metrics
        WHERE user_id = %(user_id)s
          AND timestamp >= %(from_date)s
          AND timestamp <= %(to_date)s
        GROUP BY date
        ORDER BY date
        """

        result = self.client.execute(
            query,
            {
                'user_id': str(user_id),
                'from_date': from_date,
                'to_date': to_date
            }
        )

        return [
            {
                'date': row[0].isoformat(),
                'avg_fatigue_score': _safe_float(row[1]),
                'max_fatigue_score': _safe_float(row[2]),
                'avg_attention_score': _safe_float(row[3]),
            }
            for row in result
        ]

    def get_alert_distribution(
        self,
        user_id: UUID,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None
    ) -> Dict[str, int]:
        """
        Get distribution of alerts.

        Args:
            user_id: User ID
            from_date: Start date (optional)
            to_date: End date (optional)

        Returns:
            Alert distribution
        """
        if not to_date:
            to_date = datetime.utcnow()
        if not from_date:
            from_date = to_date - timedelta(days=30)

        query = """
        SELECT
            sum(alert_triggered) as total_alerts,
            sum(if(alert_triggered = 1 AND fatigue_score < 0.75, 1, 0)) as warning_alerts,
            sum(if(alert_triggered = 1 AND fatigue_score >= 0.75, 1, 0)) as critical_alerts
        FROM driver_metrics
        WHERE user_id = %(user_id)s
          AND timestamp >= %(from_date)s
          AND timestamp <= %(to_date)s
        """

        result = self.client.execute(
            query,
            {
                'user_id': str(user_id),
                'from_date': from_date,
                'to_date': to_date
            }
        )

        if not result:
            return {'warning': 0, 'critical': 0}

        row = result[0]
        return {
            'warning': row[1],
            'critical': row[2]
        }

    def close(self):
        """Close ClickHouse connection."""
        self.client.disconnect()
