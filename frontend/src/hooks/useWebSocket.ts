/**
 * WebSocket hook for real-time monitoring
 */
import { useEffect, useRef, useState, useCallback } from 'react';
import { getWebSocketUrl } from '@/utils/apiOrigin';
import type { WebSocketMessage } from '@/types';

interface UseWebSocketOptions {
  onAnalysis?: (data: any) => void;
  onAlert?: (data: any) => void;
  onError?: (error: string) => void;
  onConnected?: () => void;
}

export const useWebSocket = (
  sessionId: string | null,
  options: UseWebSocketOptions = {}
) => {
  const [isConnected, setIsConnected] = useState(false);
  const [lastMessage, setLastMessage] = useState<WebSocketMessage | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  // Keep options in a ref so the WebSocket effect doesn't re-run on every render
  const optionsRef = useRef(options);
  optionsRef.current = options;

  const sendFrame = useCallback((frameData: string) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: 'frame',
          data: { frame_data: frameData },
        })
      );
    }
  }, []);

  const sendPing = useCallback(() => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: 'ping',
          data: {},
        })
      );
    }
  }, []);

  useEffect(() => {
    if (!sessionId) return;

    const ws = new WebSocket(getWebSocketUrl(sessionId));

    ws.onopen = () => {
      console.log('WebSocket connected');
      setIsConnected(true);
    };

    ws.onmessage = (event) => {
      try {
        const message: WebSocketMessage = JSON.parse(event.data);
        setLastMessage(message);

        switch (message.type) {
          case 'connected':
            optionsRef.current.onConnected?.();
            break;
          case 'analysis':
            optionsRef.current.onAnalysis?.(message.data);
            break;
          case 'alert':
            optionsRef.current.onAlert?.(message.data);
            break;
          case 'error':
            optionsRef.current.onError?.(message.data.message);
            break;
        }
      } catch (error) {
        console.error('Failed to parse WebSocket message:', error);
      }
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      optionsRef.current.onError?.('WebSocket connection error');
    };

    ws.onclose = () => {
      console.log('WebSocket disconnected');
      setIsConnected(false);
    };

    wsRef.current = ws;

    // Cleanup on unmount
    return () => {
      if (ws.readyState === WebSocket.OPEN) {
        ws.close();
      }
    };
  }, [sessionId]); // Only reconnect when sessionId changes, not on every render

  return {
    isConnected,
    lastMessage,
    sendFrame,
    sendPing,
  };
};
