/**
 * Analytics page with charts and statistics
 */
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import i18n from '@/i18n';
import { Layout } from '@/components/common/Layout';
import { Dashboard } from '@/components/analytics/Dashboard';
import { Charts } from '@/components/analytics/Charts';
import { Reports } from '@/components/analytics/Reports';
import { SessionsList } from '@/components/analytics/SessionsList';
import { SessionDetail } from '@/components/analytics/SessionDetail';
import { useAuth } from '@/hooks/useAuth';
import { analyticsService } from '@/services/analytics';
import { monitoringService } from '@/services/monitoring';
import type { DashboardMetrics, MonitoringSession } from '@/types';

export const AnalyticsPage = () => {
  const { t } = useTranslation();
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();

  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [dateRange, setDateRange] = useState<{
    from_date?: string;
    to_date?: string;
  }>({});

  const [sessions, setSessions] = useState<MonitoringSession[]>([]);
  const [selectedSession, setSelectedSession] = useState<MonitoringSession | null>(null);

  useEffect(() => {
    if (!isAuthenticated) {
      navigate('/login');
    }
  }, [isAuthenticated, navigate]);

  useEffect(() => {
    const fetchAnalytics = async () => {
      setIsLoading(true);
      setError(null);

      try {
        const data = await analyticsService.getDashboard(dateRange);
        setMetrics(data);
      } catch (err: any) {
        setError(err.response?.data?.detail || i18n.t('errors.loadAnalyticsFailed'));
      } finally {
        setIsLoading(false);
      }
    };

    if (isAuthenticated) {
      fetchAnalytics();
    }
  }, [isAuthenticated, dateRange]);

  useEffect(() => {
    if (!isAuthenticated) return;
    monitoringService
      .getSessions({ limit: 100, active_only: false })
      .then((data) => setSessions(data.filter((s) => !s.is_active)))
      .catch(() => {});
  }, [isAuthenticated]);

  const handleExport = async () => {
    alert(t('analytics.exportSoon'));
  };

  if (!isAuthenticated) return null;

  return (
    <Layout>
      <div className="space-y-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold text-gray-900">{t('analytics.title')}</h1>
            <p className="mt-2 text-gray-600">{t('analytics.subtitle')}</p>
          </div>

          <button
            onClick={() => setDateRange({})}
            type="button"
            className="w-full sm:w-auto px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 text-sm"
          >
            {t('analytics.last30Days')}
          </button>
        </div>

        {isLoading && (
          <div className="flex items-center justify-center py-12">
            <div className="text-center">
              <svg
                className="w-12 h-12 mx-auto mb-4 text-primary-600 animate-spin"
                fill="none"
                viewBox="0 0 24 24"
              >
                <circle
                  className="opacity-25"
                  cx="12"
                  cy="12"
                  r="10"
                  stroke="currentColor"
                  strokeWidth="4"
                />
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                />
              </svg>
              <p className="text-gray-600">{t('analytics.loading')}</p>
            </div>
          </div>
        )}

        {error && (
          <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
            <p className="font-semibold">{t('common.error')}</p>
            <p className="text-sm">{error}</p>
          </div>
        )}

        {!isLoading && metrics && (
          <>
            <Dashboard metrics={metrics} />

            {metrics.sessions_by_day.length > 0 && (
              <Charts
                sessionsByDay={metrics.sessions_by_day}
                fatigueTrends={metrics.fatigue_trends}
              />
            )}

            <div className="bg-white rounded-lg shadow p-4 sm:p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">
                {t('analytics.sessionsHistory')}
              </h3>
              <SessionsList
                sessions={sessions}
                selectedId={selectedSession?.id ?? null}
                onSelect={(s) =>
                  setSelectedSession((prev) => (prev?.id === s.id ? null : s))
                }
              />
            </div>

            {selectedSession && (
              <SessionDetail
                session={selectedSession}
                onClose={() => setSelectedSession(null)}
              />
            )}

            <Reports onExport={handleExport} />

            {metrics.total_sessions === 0 && (
              <div className="bg-blue-50 border border-blue-200 rounded-lg p-6 sm:p-8 text-center">
                <svg
                  className="w-16 h-16 mx-auto mb-4 text-blue-600"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
                  />
                </svg>
                <h3 className="text-lg font-semibold text-gray-900 mb-2">
                  {t('analytics.noDataTitle')}
                </h3>
                <p className="text-gray-600 mb-4">{t('analytics.noDataHint')}</p>
                <button
                  onClick={() => navigate('/monitoring')}
                  type="button"
                  className="w-full sm:w-auto bg-primary-600 hover:bg-primary-700 text-white px-6 py-2 rounded-lg font-medium"
                >
                  {t('analytics.startMonitoring')}
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </Layout>
  );
};
