/**
 * API base origin for REST and WebSocket.
 * Empty VITE_API_URL → same host as the SPA (via nginx reverse proxy).
 */
const DEV_FALLBACK = 'http://localhost:8000';

export function getApiOrigin(): string {
  const env = import.meta.env.VITE_API_URL?.trim();
  if (env) {
    return env.replace(/\/$/, '');
  }
  if (typeof window !== 'undefined' && window.location?.origin) {
    return window.location.origin;
  }
  return DEV_FALLBACK;
}

export function getApiV1BaseUrl(): string {
  const origin = getApiOrigin();
  if (!origin) {
    return '/api/v1';
  }
  return `${origin}/api/v1`;
}

export function getWebSocketUrl(sessionId: string): string {
  const origin = getApiOrigin();
  const protocol = origin.startsWith('https') ? 'wss' : 'ws';
  const baseUrl = origin.replace(/^https?:\/\//, '');
  return `${protocol}://${baseUrl}/api/v1/driver-monitoring/sessions/${sessionId}/ws`;
}
