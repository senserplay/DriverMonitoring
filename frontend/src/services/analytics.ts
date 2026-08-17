/**
 * Analytics service
 */
import api from './api';
import type { DashboardMetrics, SessionAnalytics } from '@/types';

export const analyticsService = {
  /**
   * Get dashboard metrics
   */
  async getDashboard(params?: {
    from_date?: string;
    to_date?: string;
  }): Promise<DashboardMetrics> {
    const response = await api.get<DashboardMetrics>('/analytics/dashboard', {
      params,
    });
    return response.data;
  },

  /**
   * Get session analytics
   */
  async getSessionAnalytics(sessionId: string): Promise<SessionAnalytics> {
    const response = await api.get<SessionAnalytics>(`/analytics/sessions/${sessionId}`);
    return response.data;
  },
};
