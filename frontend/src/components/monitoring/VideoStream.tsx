/**
 * Video stream component with camera access and frame capture
 */
import { useEffect, useRef, useState, forwardRef, useImperativeHandle } from 'react';
import { useTranslation } from 'react-i18next';
import i18n from '@/i18n';
import { VIDEO_CONSTRAINTS, FRAME_CAPTURE_INTERVAL } from '@/utils/constants';

export interface VideoStreamHandle {
  captureFrame: () => string | null;
}

interface VideoStreamProps {
  onFrameCapture: (frameData: string) => void;
  isActive: boolean;
  annotatedFrame?: string | null;
}

export const VideoStream = forwardRef<VideoStreamHandle, VideoStreamProps>(
  ({ onFrameCapture, isActive, annotatedFrame }, ref) => {
    const { t } = useTranslation();
    const videoRef = useRef<HTMLVideoElement>(null);
    const canvasRef = useRef<HTMLCanvasElement>(null);
    const streamRef = useRef<MediaStream | null>(null);
    const intervalRef = useRef<number | null>(null);

    const [error, setError] = useState<string | null>(null);
    const [isStreamActive, setIsStreamActive] = useState(false);

    const startCamera = async () => {
      try {
        setError(null);
        const stream = await navigator.mediaDevices.getUserMedia(VIDEO_CONSTRAINTS);

        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          streamRef.current = stream;
          setIsStreamActive(true);
        }
      } catch (err: any) {
        console.error('Error accessing camera:', err);
        setError(err.message || i18n.t('errors.cameraAccessFailed'));
        setIsStreamActive(false);
      }
    };

    const stopCamera = () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
        streamRef.current = null;
      }
      if (videoRef.current) {
        videoRef.current.srcObject = null;
      }
      setIsStreamActive(false);
    };

    const captureFrame = (): string | null => {
      if (!videoRef.current || !canvasRef.current) return null;

      const video = videoRef.current;
      const canvas = canvasRef.current;
      const context = canvas.getContext('2d');

      if (!context) return null;

      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      context.drawImage(video, 0, 0, canvas.width, canvas.height);

      return canvas.toDataURL('image/jpeg', 0.8);
    };

    useImperativeHandle(ref, () => ({ captureFrame }));

    useEffect(() => {
      if (isActive && isStreamActive) {
        intervalRef.current = window.setInterval(() => {
          const frameData = captureFrame();
          if (frameData) {
            onFrameCapture(frameData);
          }
        }, FRAME_CAPTURE_INTERVAL);
      } else {
        if (intervalRef.current) {
          clearInterval(intervalRef.current);
          intervalRef.current = null;
        }
      }

      return () => {
        if (intervalRef.current) {
          clearInterval(intervalRef.current);
        }
      };
    }, [isActive, isStreamActive, onFrameCapture]);

    useEffect(() => {
      startCamera();
      return () => stopCamera();
    }, []);

    return (
      <div className="relative">
        {error && (
          <div className="mb-4 p-4 bg-red-100 border border-red-400 text-red-700 rounded">
            <p className="font-semibold">{t('video.cameraError')}</p>
            <p className="text-sm">{error}</p>
            <button
              onClick={startCamera}
              type="button"
              className="mt-2 px-3 py-1 bg-red-600 text-white rounded hover:bg-red-700 text-sm"
            >
              {t('video.retry')}
            </button>
          </div>
        )}

        <div className="relative bg-black rounded-lg overflow-hidden">
          <video
            ref={videoRef}
            autoPlay
            playsInline
            muted
            className={`w-full h-auto ${annotatedFrame ? 'invisible absolute' : ''}`}
          />

          {annotatedFrame && (
            <img
              src={`data:image/jpeg;base64,${annotatedFrame}`}
              className="w-full h-auto"
              alt={t('video.landmarksAlt')}
            />
          )}

          {!isStreamActive && !error && (
            <div className="absolute inset-0 flex items-center justify-center bg-gray-800">
              <div className="text-white text-center px-4">
                <svg
                  className="w-16 h-16 mx-auto mb-2 animate-spin"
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
                <p>{t('video.initializing')}</p>
              </div>
            </div>
          )}

          {isStreamActive && (
            <div className="absolute top-2 right-2 sm:top-4 sm:right-4">
              <div className="flex items-center space-x-2 bg-black bg-opacity-50 px-2 py-1 sm:px-3 rounded-full">
                <div
                  className={`w-3 h-3 rounded-full ${
                    isActive ? 'bg-green-500 animate-pulse' : 'bg-gray-500'
                  }`}
                />
                <span className="text-white text-xs sm:text-sm">
                  {isActive ? t('video.recording') : t('video.paused')}
                </span>
              </div>
            </div>
          )}
        </div>

        <canvas ref={canvasRef} className="hidden" />
      </div>
    );
  }
);

VideoStream.displayName = 'VideoStream';
