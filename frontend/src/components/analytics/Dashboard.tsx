/**
 * Analytics dashboard component
 */
import { useTranslation } from 'react-i18next';
import { DashboardMetrics } from '@/types';

interface DashboardProps {
  metrics: DashboardMetrics;
}

export const Dashboard = ({ metrics }: DashboardProps) => {
  const { t } = useTranslation();

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
      <div className="bg-white rounded-lg shadow p-4 sm:p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm text-gray-600">{t('analyticsDashboard.totalSessions')}</p>
            <p className="text-3xl font-bold text-gray-900 mt-2">{metrics.total_sessions}</p>
          </div>
          <div className="p-3 bg-blue-100 rounded-full shrink-0">
            <svg className="w-8 h-8 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
            </svg>
          </div>
        </div>
      </div>

      <div className="bg-white rounded-lg shadow p-4 sm:p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm text-gray-600">{t('analyticsDashboard.totalAlerts')}</p>
            <p className="text-3xl font-bold text-red-600 mt-2">{metrics.total_alerts}</p>
            <div className="flex flex-wrap items-center mt-2 text-xs text-gray-500 gap-1">
              <span className="text-yellow-600">
                {t('analyticsDashboard.warnings', {
                  count: metrics.alert_distribution.warning,
                })}
              </span>
              <span>•</span>
              <span className="text-red-600">
                {t('analyticsDashboard.critical', {
                  count: metrics.alert_distribution.critical,
                })}
              </span>
            </div>
          </div>
          <div className="p-3 bg-red-100 rounded-full shrink-0">
            <svg className="w-8 h-8 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
          </div>
        </div>
      </div>

      <div className="bg-white rounded-lg shadow p-4 sm:p-6">
        <div className="flex items-center justify-between">
          <div className="flex-1 min-w-0">
            <p className="text-sm text-gray-600">{t('analyticsDashboard.avgFatigue')}</p>
            <p className="text-3xl font-bold text-gray-900 mt-2">
              {(metrics.avg_fatigue_score * 100).toFixed(1)}%
            </p>
            <div className="mt-2 w-full bg-gray-200 rounded-full h-2">
              <div
                className={`h-2 rounded-full ${
                  metrics.avg_fatigue_score > 0.75
                    ? 'bg-red-600'
                    : metrics.avg_fatigue_score > 0.5
                    ? 'bg-yellow-600'
                    : 'bg-green-600'
                }`}
                style={{ width: `${metrics.avg_fatigue_score * 100}%` }}
              />
            </div>
          </div>
          <div className="p-3 bg-yellow-100 rounded-full shrink-0 ml-2">
            <svg className="w-8 h-8 text-yellow-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
            </svg>
          </div>
        </div>
      </div>

      <div className="bg-white rounded-lg shadow p-4 sm:p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm text-gray-600">{t('analyticsDashboard.maxFatigue')}</p>
            <p className="text-3xl font-bold text-red-600 mt-2">
              {(metrics.max_fatigue_score * 100).toFixed(1)}%
            </p>
          </div>
          <div className="p-3 bg-purple-100 rounded-full shrink-0">
            <svg className="w-8 h-8 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
            </svg>
          </div>
        </div>
      </div>
    </div>
  );
};
