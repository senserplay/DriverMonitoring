/**
 * Alert panel for fatigue warnings
 */
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { getDateLocale } from '@/i18n';

interface Alert {
  id: string;
  level: 'warning' | 'critical';
  message: string;
  timestamp: Date;
}

interface AlertPanelProps {
  alertLevel: 'normal' | 'warning' | 'critical';
  fatigueScore: number;
}

export const AlertPanel = ({ alertLevel, fatigueScore }: AlertPanelProps) => {
  const { t, i18n } = useTranslation();
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [showNotification, setShowNotification] = useState(false);

  useEffect(() => {
    if (alertLevel === 'warning' || alertLevel === 'critical') {
      const newAlert: Alert = {
        id: Date.now().toString(),
        level: alertLevel,
        message:
          alertLevel === 'critical'
            ? t('alerts.criticalHistory')
            : t('alerts.warningHistory'),
        timestamp: new Date(),
      };

      setAlerts((prev) => [newAlert, ...prev].slice(0, 10));
      setShowNotification(true);

      const timer = setTimeout(() => setShowNotification(false), 5000);
      return () => clearTimeout(timer);
    }
  }, [alertLevel, fatigueScore, t, i18n.language]);

  const clearAlerts = () => setAlerts([]);

  return (
    <div className="space-y-4">
      {showNotification && (alertLevel === 'warning' || alertLevel === 'critical') && (
        <div
          className={`fixed top-20 left-4 right-4 sm:left-auto sm:right-4 z-50 p-4 rounded-lg shadow-lg sm:max-w-md animate-slide-in ${
            alertLevel === 'critical'
              ? 'bg-red-600 text-white'
              : 'bg-yellow-500 text-gray-900'
          }`}
        >
          <div className="flex items-start">
            <div className="flex-shrink-0">
              <svg className="w-6 h-6" fill="currentColor" viewBox="0 0 20 20">
                <path
                  fillRule="evenodd"
                  d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z"
                  clipRule="evenodd"
                />
              </svg>
            </div>
            <div className="ml-3 flex-1">
              <p className="text-sm font-medium">
                {alertLevel === 'critical'
                  ? t('alerts.criticalTitle')
                  : t('alerts.warningTitle')}
              </p>
              <p className="mt-1 text-sm">
                {alertLevel === 'critical'
                  ? t('alerts.criticalMessage')
                  : t('alerts.warningMessage')}
              </p>
              <p className="mt-1 text-xs opacity-90">
                {t('alerts.fatigueScore', {
                  score: (fatigueScore * 100).toFixed(1),
                })}
              </p>
            </div>
            <button
              onClick={() => setShowNotification(false)}
              className="ml-4 flex-shrink-0"
              type="button"
            >
              <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                <path
                  fillRule="evenodd"
                  d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z"
                  clipRule="evenodd"
                />
              </svg>
            </button>
          </div>
        </div>
      )}

      <div className="bg-white rounded-lg shadow p-4 sm:p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold">{t('alerts.historyTitle')}</h3>
          {alerts.length > 0 && (
            <button
              onClick={clearAlerts}
              className="text-sm text-gray-600 hover:text-gray-900"
              type="button"
            >
              {t('alerts.clearAll')}
            </button>
          )}
        </div>

        {alerts.length === 0 ? (
          <p className="text-gray-500 text-center py-8">{t('alerts.empty')}</p>
        ) : (
          <div className="space-y-2 max-h-96 overflow-y-auto">
            {alerts.map((alert) => (
              <div
                key={alert.id}
                className={`p-3 rounded-lg border ${
                  alert.level === 'critical'
                    ? 'bg-red-50 border-red-200'
                    : 'bg-yellow-50 border-yellow-200'
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <p
                      className={`text-sm font-medium ${
                        alert.level === 'critical' ? 'text-red-900' : 'text-yellow-900'
                      }`}
                    >
                      {alert.message}
                    </p>
                    <p className="text-xs text-gray-600 mt-1">
                      {alert.timestamp.toLocaleTimeString(getDateLocale())}
                    </p>
                  </div>
                  <span
                    className={`shrink-0 px-2 py-1 rounded text-xs font-medium ${
                      alert.level === 'critical'
                        ? 'bg-red-200 text-red-900'
                        : 'bg-yellow-200 text-yellow-900'
                    }`}
                  >
                    {t(`common.alertLevel.${alert.level}`)}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
