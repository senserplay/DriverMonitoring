/**
 * TypeScript type definitions for the application
 */

export interface User {
  id: string;
  email: string;
  full_name: string | null;
  role: 'owner' | 'admin' | 'manager' | 'member';
  is_active: boolean;
  organization_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  full_name?: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface MonitoringSession {
  id: string;
  user_id: string;
  title: string | null;
  description: string | null;
  started_at: string;
  ended_at: string | null;
  duration_seconds: number | null;
  total_frames: number;
  total_alerts: number;
  avg_fatigue_score: number | null;
  max_fatigue_score: number | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface DriverState {
  timestamp: string;
  eyes_closed: boolean;
  left_eye_aspect_ratio: number;
  right_eye_aspect_ratio: number;
  avg_eye_aspect_ratio: number;
  mouth_aspect_ratio: number;
  is_yawning: boolean;
  head_pitch: number;
  head_yaw: number;
  head_roll: number;
  head_tilted: boolean;
  face_detected: boolean;
  attention_score?: number;
  tiredness_score?: number;
}

export interface FatigueMetrics {
  perclos: number;
  blink_rate: number;
  yawn_count: number;
  avg_eye_closure_duration: number;
  fatigue_score: number;
  alert_level: 'normal' | 'warning' | 'critical';
}

export interface FrameAnalysisResponse {
  session_id: string;
  driver_state: DriverState;
  fatigue_metrics: FatigueMetrics;
  alert_triggered: boolean;
}

export interface DashboardMetrics {
  total_sessions: number;
  total_alerts: number;
  avg_fatigue_score: number;
  max_fatigue_score: number;
  total_monitoring_time_minutes: number;
  sessions_by_day: Array<{ date: string; session_count: number }>;
  fatigue_trends: Array<{
    date: string;
    avg_fatigue_score: number;
    max_fatigue_score: number;
  }>;
  alert_distribution: {
    warning: number;
    critical: number;
  };
}

export interface SessionAnalytics {
  session_id: string;
  total_frames: number;
  avg_perclos: number;
  avg_blink_rate: number;
  yawn_count: number;
  alert_count: number;
  avg_fatigue_score: number;
  max_fatigue_score: number;
  fatigue_over_time: Array<{ timestamp: string; fatigue_score: number }>;
  attention_over_time: Array<{ timestamp: string; attention_score: number }>;
}

export interface WebSocketMessage {
  type: 'connected' | 'analysis' | 'alert' | 'error' | 'pong';
  data: any;
  timestamp: string;
}
