/**
 * Application constants
 */

export const ALERT_LEVELS = {
  NORMAL: 'normal',
  WARNING: 'warning',
  CRITICAL: 'critical',
} as const;

export const ALERT_COLORS = {
  [ALERT_LEVELS.NORMAL]: 'text-green-600 bg-green-100',
  [ALERT_LEVELS.WARNING]: 'text-yellow-600 bg-yellow-100',
  [ALERT_LEVELS.CRITICAL]: 'text-red-600 bg-red-100',
} as const;

export const USER_ROLES = {
  OWNER: 'owner',
  ADMIN: 'admin',
  MANAGER: 'manager',
  MEMBER: 'member',
} as const;

export const FATIGUE_THRESHOLDS = {
  NORMAL: 0.5,
  WARNING: 0.75,
} as const;

export const VIDEO_CONSTRAINTS: MediaStreamConstraints = {
  video: {
    width: { ideal: 640 },
    height: { ideal: 480 },
    facingMode: 'user',
  },
  audio: false,
};

export const FRAME_CAPTURE_INTERVAL = 50; // ms (20 frames per second)
