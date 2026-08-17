/**
 * Monitoring service
 */
import { getWebSocketUrl } from '@/utils/apiOrigin';
import api from './api';
import type { MonitoringSession, FrameAnalysisResponse } from '@/types';

export const monitoringService = {
  /**
   * Create a new monitoring session
   */
  async createSession(data: {
    title?: string;
    description?: string;
  }): Promise<MonitoringSession> {
    const response = await api.post<MonitoringSession>(
      '/driver-monitoring/sessions',
      data
    );
    return response.data;
  },

  /**
   * Get user's monitoring sessions
   */
  async getSessions(params?: {
    skip?: number;
    limit?: number;
    active_only?: boolean;
  }): Promise<MonitoringSession[]> {
    const response = await api.get<MonitoringSession[]>(
      '/driver-monitoring/sessions',
      { params }
    );
    return response.data;
  },

  /**
   * Get session by ID
   */
  async getSession(sessionId: string): Promise<MonitoringSession> {
    const response = await api.get<MonitoringSession>(
      `/driver-monitoring/sessions/${sessionId}`
    );
    return response.data;
  },

  /**
   * End a monitoring session
   */
  async endSession(sessionId: string): Promise<MonitoringSession> {
    const response = await api.post<MonitoringSession>(
      `/driver-monitoring/sessions/${sessionId}/end`
    );
    return response.data;
  },

  /**
   * Process a video frame
   */
  async processFrame(
    sessionId: string,
    frameData: string
  ): Promise<FrameAnalysisResponse> {
    const response = await api.post<FrameAnalysisResponse>(
      `/driver-monitoring/sessions/${sessionId}/frame`,
      { frame_data: frameData }
    );
    return response.data;
  },

  /**
   * Calibrate head-pose baseline for a session.
   * Send a frame captured while the driver looks at the road in normal position.
   */
  async calibrateSession(
    sessionId: string,
    frameData: string
  ): Promise<{ success: boolean; message: string }> {
    const response = await api.post<{ success: boolean; message: string }>(
      `/driver-monitoring/sessions/${sessionId}/calibrate`,
      { frame_data: frameData }
    );
    return response.data;
  },

  /**
   * Create WebSocket connection for real-time monitoring
   */
  createWebSocket(sessionId: string): WebSocket {
    return new WebSocket(getWebSocketUrl(sessionId));
  },
};
