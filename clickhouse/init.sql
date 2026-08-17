-- Create database if not exists
CREATE DATABASE IF NOT EXISTS driver_monitoring;

-- Use the database
USE driver_monitoring;

-- Driver metrics time-series table
CREATE TABLE IF NOT EXISTS driver_metrics (
    timestamp DateTime64(3) DEFAULT now64(),
    session_id UUID,
    user_id UUID,
    perclos Float32,
    blink_rate Float32,
    yawn_detected UInt8,
    head_pitch Float32,
    head_yaw Float32,
    head_roll Float32,
    fatigue_score Float32,
    alert_triggered UInt8 DEFAULT 0,
    INDEX idx_session_id session_id TYPE bloom_filter GRANULARITY 1,
    INDEX idx_user_id user_id TYPE bloom_filter GRANULARITY 1
) ENGINE = MergeTree()
PARTITION BY toYYYYMM(timestamp)
ORDER BY (timestamp, session_id)
TTL timestamp + INTERVAL 90 DAY
SETTINGS index_granularity = 8192;

-- Aggregated daily statistics
CREATE TABLE IF NOT EXISTS daily_statistics (
    date Date,
    user_id UUID,
    total_sessions UInt32,
    total_duration_minutes UInt32,
    avg_fatigue_score Float32,
    max_fatigue_score Float32,
    total_alerts UInt32,
    avg_perclos Float32,
    avg_blink_rate Float32,
    yawn_count UInt32
) ENGINE = SummingMergeTree()
PARTITION BY toYYYYMM(date)
ORDER BY (date, user_id)
SETTINGS index_granularity = 8192;

-- Materialized view for daily statistics
CREATE MATERIALIZED VIEW IF NOT EXISTS daily_statistics_mv
TO daily_statistics
AS SELECT
    toDate(timestamp) AS date,
    user_id,
    uniqExact(session_id) AS total_sessions,
    0 AS total_duration_minutes,
    avg(fatigue_score) AS avg_fatigue_score,
    max(fatigue_score) AS max_fatigue_score,
    sum(alert_triggered) AS total_alerts,
    avg(perclos) AS avg_perclos,
    avg(blink_rate) AS avg_blink_rate,
    sum(yawn_detected) AS yawn_count
FROM driver_metrics
GROUP BY date, user_id;
