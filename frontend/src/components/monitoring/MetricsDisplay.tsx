/**
 * Real-time fatigue metrics display
 */
import { useTranslation } from 'react-i18next';
import { DriverState, FatigueMetrics } from '@/types';
import { ALERT_COLORS } from '@/utils/constants';

interface MetricsDisplayProps {
  driverState: DriverState | null;
  fatigueMetrics: FatigueMetrics | null;
}

export const MetricsDisplay = ({ driverState, fatigueMetrics }: MetricsDisplayProps) => {
  const { t } = useTranslation();

  if (!driverState || !fatigueMetrics) {
    return (
      <div className="bg-white rounded-lg shadow p-4 sm:p-6">
        <h3 className="text-lg font-semibold mb-4">{t('metrics.title')}</h3>
        <p className="text-gray-500 text-center py-8">{t('metrics.empty')}</p>
      </div>
    );
  }

  const alertColorClass = ALERT_COLORS[fatigueMetrics.alert_level] || ALERT_COLORS.normal;
  const levelKey = fatigueMetrics.alert_level as 'normal' | 'warning' | 'critical';

  return (
    <div className="bg-white rounded-lg shadow p-4 sm:p-6">
      <div className="flex items-center justify-between mb-4 gap-2">
        <h3 className="text-lg font-semibold">{t('metrics.title')}</h3>
        <span className={`px-3 py-1 rounded-full text-sm font-medium shrink-0 ${alertColorClass}`}>
          {t(`common.alertLevel.${levelKey}`)}
        </span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div className="p-4 bg-gray-50 rounded-lg">
          <p className="text-sm text-gray-600 mb-1">{t('metrics.fatigueScore')}</p>
          <p className="text-2xl font-bold">
            {(fatigueMetrics.fatigue_score * 100).toFixed(1)}%
          </p>
          <div className="mt-2 w-full bg-gray-200 rounded-full h-2">
            <div
              className={`h-2 rounded-full transition-all ${
                fatigueMetrics.fatigue_score > 0.75
                  ? 'bg-red-600'
                  : fatigueMetrics.fatigue_score > 0.5
                  ? 'bg-yellow-600'
                  : 'bg-green-600'
              }`}
              style={{ width: `${fatigueMetrics.fatigue_score * 100}%` }}
            />
          </div>
        </div>

        <div className="p-4 bg-gray-50 rounded-lg">
          <p className="text-sm text-gray-600 mb-1">{t('metrics.attention')}</p>
          <p
            className={`text-2xl font-bold ${
              (driverState.attention_score ?? 0) >= 70
                ? 'text-green-600'
                : (driverState.attention_score ?? 0) >= 40
                ? 'text-yellow-600'
                : 'text-red-600'
            }`}
          >
            {(driverState.attention_score ?? 0).toFixed(0)}
          </p>
          <div className="mt-2 w-full bg-gray-200 rounded-full h-2">
            <div
              className={`h-2 rounded-full transition-all ${
                (driverState.attention_score ?? 0) >= 70
                  ? 'bg-green-500'
                  : (driverState.attention_score ?? 0) >= 40
                  ? 'bg-yellow-500'
                  : 'bg-red-500'
              }`}
              style={{ width: `${driverState.attention_score ?? 0}%` }}
            />
          </div>
          <p className="text-xs text-gray-500 mt-1">{t('metrics.attentionNorm')}</p>
        </div>

        <div className="p-4 bg-gray-50 rounded-lg">
          <p className="text-sm text-gray-600 mb-1">{t('metrics.perclos')}</p>
          <p className="text-2xl font-bold">
            {(fatigueMetrics.perclos * 100).toFixed(1)}%
          </p>
          <p className="text-xs text-gray-500 mt-1">{t('metrics.perclosHint')}</p>
        </div>

        <div className="p-4 bg-gray-50 rounded-lg">
          <p className="text-sm text-gray-600 mb-1">{t('metrics.blinkRate')}</p>
          <p className="text-2xl font-bold">{fatigueMetrics.blink_rate.toFixed(1)}</p>
          <p className="text-xs text-gray-500 mt-1">{t('metrics.blinksPerMin')}</p>
        </div>

        <div className="p-4 bg-gray-50 rounded-lg sm:col-span-2">
          <p className="text-sm text-gray-600 mb-1">{t('metrics.yawns')}</p>
          <p className="text-2xl font-bold">{fatigueMetrics.yawn_count}</p>
          <p className="text-xs text-gray-500 mt-1">{t('metrics.yawnsHint')}</p>
        </div>
      </div>

      <div className="mt-4 pt-4 border-t border-gray-200">
        <h4 className="text-sm font-semibold mb-2">{t('metrics.driverState')}</h4>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-sm">
          <div className="flex justify-between">
            <span className="text-gray-600">{t('metrics.eyes')}</span>
            <span
              className={
                driverState.eyes_closed ? 'text-red-600 font-semibold' : 'text-green-600'
              }
            >
              {driverState.eyes_closed ? t('metrics.eyesClosed') : t('metrics.eyesOpen')}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-600">{t('metrics.yawning')}</span>
            <span
              className={
                driverState.is_yawning ? 'text-yellow-600 font-semibold' : 'text-gray-400'
              }
            >
              {driverState.is_yawning ? t('common.yes') : t('common.no')}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-600">{t('metrics.face')}</span>
            <span className={driverState.face_detected ? 'text-green-600' : 'text-red-600'}>
              {driverState.face_detected
                ? t('metrics.faceDetected')
                : t('metrics.faceNotDetected')}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-600">{t('metrics.headTilted')}</span>
            <span
              className={
                driverState.head_tilted ? 'text-yellow-600 font-semibold' : 'text-gray-400'
              }
            >
              {driverState.head_tilted ? t('common.yes') : t('common.no')}
            </span>
          </div>
        </div>

        <div className="mt-3 pt-3 border-t border-gray-100">
          <h5 className="text-xs font-semibold text-gray-600 mb-2">{t('metrics.headPose')}</h5>
          <div className="grid grid-cols-3 gap-2 text-xs">
            <div>
              <span className="text-gray-500">{t('metrics.pitch')}</span>
              <span className="ml-1 font-medium">{driverState.head_pitch.toFixed(1)}°</span>
            </div>
            <div>
              <span className="text-gray-500">{t('metrics.yaw')}</span>
              <span className="ml-1 font-medium">{driverState.head_yaw.toFixed(1)}°</span>
            </div>
            <div>
              <span className="text-gray-500">{t('metrics.roll')}</span>
              <span className="ml-1 font-medium">{driverState.head_roll.toFixed(1)}°</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
