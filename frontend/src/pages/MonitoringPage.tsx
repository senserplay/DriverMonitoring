/**
 * Monitoring page with video stream and real-time analysis
 */
import { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { getDateLocale } from '@/i18n';
import i18n from '@/i18n';
import { Layout } from '@/components/common/Layout';
import { VideoStream, type VideoStreamHandle } from '@/components/monitoring/VideoStream';
import { MetricsDisplay } from '@/components/monitoring/MetricsDisplay';
import { AlertPanel } from '@/components/monitoring/AlertPanel';
import { useAuth } from '@/hooks/useAuth';
import { useWebSocket } from '@/hooks/useWebSocket';
import { monitoringService } from '@/services/monitoring';
import type { MonitoringSession, DriverState, FatigueMetrics } from '@/types';

type InitPhase = 'idle' | 'countdown' | 'calibrating' | 'monitoring';

const CALIBRATION_SECONDS = 5;

export const MonitoringPage = () => {
  const { t } = useTranslation();
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();

  const [session, setSession] = useState<MonitoringSession | null>(null);
  const [initPhase, setInitPhase] = useState<InitPhase>('idle');
  const [countdown, setCountdown] = useState(CALIBRATION_SECONDS);
  const [isMonitoring, setIsMonitoring] = useState(false);
  const [driverState, setDriverState] = useState<DriverState | null>(null);
  const [fatigueMetrics, setFatigueMetrics] = useState<FatigueMetrics | null>(null);
  const [annotatedFrame, setAnnotatedFrame] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const videoStreamRef = useRef<VideoStreamHandle | null>(null);

  const { isConnected, sendFrame } = useWebSocket(session?.id || null, {
    onAnalysis: (data) => {
      setDriverState(data.driver_state);
      setFatigueMetrics(data.fatigue_metrics);
      setAnnotatedFrame(data.annotated_frame || null);
    },
    onAlert: (data) => {
      console.log('Alert received:', data);
    },
    onError: (errorMsg) => {
      console.error('WebSocket error:', errorMsg);
      setError(errorMsg);
    },
    onConnected: () => {
      console.log('WebSocket connected');
    },
  });

  useEffect(() => {
    if (!isAuthenticated) {
      navigate('/login');
    }
  }, [isAuthenticated, navigate]);

  useEffect(() => {
    if (initPhase !== 'countdown') return;

    if (countdown <= 0) {
      handleCalibration();
      return;
    }

    const timer = setTimeout(() => setCountdown((c) => c - 1), 1000);
    return () => clearTimeout(timer);
  }, [initPhase, countdown]);

  const handleCalibration = async () => {
    setInitPhase('calibrating');

    const frameData = videoStreamRef.current?.captureFrame() ?? null;

    if (frameData && session) {
      try {
        await monitoringService.calibrateSession(session.id, frameData);
      } catch (e) {
        console.warn('Calibration request failed, using default baseline:', e);
      }
    }

    setInitPhase('monitoring');
    setIsMonitoring(true);
  };

  const startMonitoring = async () => {
    try {
      setError(null);
      const dateStr = new Date().toLocaleString(getDateLocale());
      const newSession = await monitoringService.createSession({
        title: t('monitoring.sessionTitle', { date: dateStr }),
      });
      setSession(newSession);
      setCountdown(CALIBRATION_SECONDS);
      setInitPhase('countdown');
    } catch (err: any) {
      setError(err.response?.data?.detail || i18n.t('errors.startSessionFailed'));
    }
  };

  const stopMonitoring = async () => {
    if (!session) return;

    setIsMonitoring(false);
    setInitPhase('idle');
    const sessionId = session.id;

    try {
      await monitoringService.endSession(sessionId);
      setSession(null);
      setDriverState(null);
      setFatigueMetrics(null);
      setAnnotatedFrame(null);
    } catch (err: any) {
      setIsMonitoring(true);
      setInitPhase('monitoring');
      setError(err.response?.data?.detail || i18n.t('errors.stopSessionFailed'));
    }
  };

  const handleFrameCapture = useCallback(
    (frameData: string) => {
      if (isMonitoring && isConnected) {
        sendFrame(frameData);
      }
    },
    [isMonitoring, isConnected, sendFrame]
  );

  if (!isAuthenticated) return null;

  const isCalibrationPhase = initPhase === 'countdown' || initPhase === 'calibrating';

  return (
    <Layout>
      <div className="space-y-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold text-gray-900">
              {t('monitoring.title')}
            </h1>
            <p className="mt-2 text-gray-600">{t('monitoring.subtitle')}</p>
          </div>

          <div className="flex flex-col sm:flex-row sm:items-center gap-3 sm:gap-4">
            {session && (
              <div className="text-sm text-gray-600 break-all">
                <span className="font-medium">{t('monitoring.sessionId')}</span>{' '}
                {session.id.slice(0, 8)}...
              </div>
            )}

            {initPhase === 'idle' ? (
              <button
                onClick={startMonitoring}
                type="button"
                className="w-full sm:w-auto bg-primary-600 hover:bg-primary-700 text-white px-6 py-3 rounded-lg font-medium flex items-center justify-center space-x-2"
              >
                <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                  <path
                    fillRule="evenodd"
                    d="M10 18a8 8 0 100-16 8 8 0 000 16zM9.555 7.168A1 1 0 008 8v4a1 1 0 001.555.832l3-2a1 1 0 000-1.664l-3-2z"
                    clipRule="evenodd"
                  />
                </svg>
                <span>{t('monitoring.start')}</span>
              </button>
            ) : (
              <button
                onClick={stopMonitoring}
                type="button"
                className="w-full sm:w-auto bg-red-600 hover:bg-red-700 text-white px-6 py-3 rounded-lg font-medium flex items-center justify-center space-x-2"
              >
                <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                  <path
                    fillRule="evenodd"
                    d="M10 18a8 8 0 100-16 8 8 0 000 16zM8 7a1 1 0 00-1 1v4a1 1 0 001 1h4a1 1 0 001-1V8a1 1 0 00-1-1H8z"
                    clipRule="evenodd"
                  />
                </svg>
                <span>{t('monitoring.stop')}</span>
              </button>
            )}
          </div>
        </div>

        {error && (
          <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
            <p className="font-semibold">{t('common.error')}</p>
            <p className="text-sm">{error}</p>
          </div>
        )}

        {session && initPhase === 'monitoring' && (
          <div className="bg-blue-50 border border-blue-200 px-4 py-3 rounded-lg">
            <div className="flex items-center space-x-2">
              <div
                className={`w-3 h-3 rounded-full shrink-0 ${
                  isConnected ? 'bg-green-500 animate-pulse' : 'bg-gray-400'
                }`}
              />
              <span className="text-sm font-medium text-blue-900">
                {isConnected ? t('monitoring.connected') : t('monitoring.connecting')}
              </span>
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2">
            <div className="bg-white rounded-lg shadow p-4 sm:p-6">
              <h3 className="text-lg font-semibold mb-4">{t('monitoring.videoFeed')}</h3>

              <div className="relative">
                <VideoStream
                  ref={videoStreamRef}
                  onFrameCapture={handleFrameCapture}
                  isActive={isMonitoring}
                  annotatedFrame={annotatedFrame}
                />

                {isCalibrationPhase && (
                  <div className="absolute inset-0 flex flex-col items-center justify-center bg-black bg-opacity-60 rounded-lg">
                    {initPhase === 'countdown' && (
                      <>
                        <p className="text-white text-base sm:text-lg font-semibold mb-2 text-center px-4">
                          {t('monitoring.calibrationLook')}
                        </p>
                        <p className="text-gray-300 text-sm mb-6 text-center px-4">
                          {t('monitoring.calibrationCountdown')}
                        </p>
                        <div className="text-white font-bold text-6xl sm:text-8xl leading-none">
                          {countdown}
                        </div>
                      </>
                    )}
                    {initPhase === 'calibrating' && (
                      <>
                        <svg
                          className="w-16 h-16 text-white animate-spin mb-4"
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
                        <p className="text-white text-lg font-semibold">
                          {t('monitoring.calibrating')}
                        </p>
                      </>
                    )}
                  </div>
                )}
              </div>

              {session && initPhase === 'monitoring' && (
                <div className="mt-4 pt-4 border-t border-gray-200">
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 text-sm">
                    <div>
                      <p className="text-gray-600">{t('monitoring.framesProcessed')}</p>
                      <p className="text-xl font-bold text-gray-900">{session.total_frames}</p>
                    </div>
                    <div>
                      <p className="text-gray-600">{t('monitoring.alertsTriggered')}</p>
                      <p className="text-xl font-bold text-red-600">{session.total_alerts}</p>
                    </div>
                    <div className="col-span-2 sm:col-span-1">
                      <p className="text-gray-600">{t('monitoring.duration')}</p>
                      <p className="text-xl font-bold text-gray-900">
                        {session.duration_seconds
                          ? `${Math.floor(session.duration_seconds / 60)}m`
                          : '-'}
                      </p>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>

          <div className="space-y-6">
            <MetricsDisplay driverState={driverState} fatigueMetrics={fatigueMetrics} />
          </div>
        </div>

        {fatigueMetrics && (
          <AlertPanel
            alertLevel={fatigueMetrics.alert_level}
            fatigueScore={fatigueMetrics.fatigue_score}
          />
        )}

        {initPhase === 'idle' && (
          <div className="bg-gray-50 rounded-lg p-4 sm:p-6">
            <h3 className="text-lg font-semibold mb-4">{t('monitoring.instructionsTitle')}</h3>
            <ol className="list-decimal list-inside space-y-2 text-gray-700 text-sm sm:text-base">
              <li>{t('monitoring.instruction1')}</li>
              <li>{t('monitoring.instruction2')}</li>
              <li>{t('monitoring.instruction3')}</li>
              <li>{t('monitoring.instruction4')}</li>
              <li>{t('monitoring.instruction5')}</li>
              <li>{t('monitoring.instruction6')}</li>
              <li>{t('monitoring.instruction7')}</li>
            </ol>
          </div>
        )}
      </div>
    </Layout>
  );
};
