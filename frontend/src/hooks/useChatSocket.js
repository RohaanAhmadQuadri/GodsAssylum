/**
 * GOD'S ASSYLUM — Authenticated Chat WebSocket Hook
 * Handles connection lifecycle, room subscriptions, auto-reconnect, and heartbeat.
 * Does NOT track or expose user presence/online status.
 */
import { useEffect, useRef, useState, useCallback } from 'react';

function getWebSocketUrl() {
  if (process.env.REACT_APP_WS_URL) {
    return `${process.env.REACT_APP_WS_URL.replace(/\/$/, '')}/api/ws/chat`;
  }
  if (process.env.REACT_APP_API_URL) {
    const apiUrl = process.env.REACT_APP_API_URL.replace(/\/$/, '');
    const wsUrl = apiUrl.replace(/^http:/i, 'ws:').replace(/^https:/i, 'wss:');
    return `${wsUrl}/api/ws/chat`;
  }
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${protocol}//${window.location.host}/api/ws/chat`;
}

export default function useChatSocket({ room, onEvent, enabled = true }) {
  const [connectionState, setConnectionState] = useState('disconnected');
  const wsRef = useRef(null);
  const onEventRef = useRef(onEvent);
  const roomRef = useRef(room);
  const subscribedRoomRef = useRef(null);
  const reconnectAttemptRef = useRef(0);
  const reconnectTimerRef = useRef(null);
  const pingTimerRef = useRef(null);
  const unmountedRef = useRef(false);

  onEventRef.current = onEvent;

  const clearTimers = useCallback(() => {
    if (reconnectTimerRef.current) {
      clearTimeout(reconnectTimerRef.current);
      reconnectTimerRef.current = null;
    }
    if (pingTimerRef.current) {
      clearInterval(pingTimerRef.current);
      pingTimerRef.current = null;
    }
  }, []);

  const sendAction = useCallback((payload) => {
    const ws = wsRef.current;
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify(payload));
      return true;
    }
    return false;
  }, []);

  useEffect(() => {
    unmountedRef.current = false;
    if (!enabled) {
      return undefined;
    }

    const connect = () => {
      if (unmountedRef.current) return;
      clearTimers();

      setConnectionState(
        reconnectAttemptRef.current > 0 ? 'reconnecting' : 'connecting'
      );

      const ws = new WebSocket(getWebSocketUrl());
      wsRef.current = ws;

      ws.onopen = () => {
        if (unmountedRef.current) {
          ws.close();
          return;
        }
        reconnectAttemptRef.current = 0;
        setConnectionState('connected');

        if (roomRef.current) {
          ws.send(JSON.stringify({ action: 'subscribe', room: roomRef.current }));
          subscribedRoomRef.current = roomRef.current;
        }

        pingTimerRef.current = setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ action: 'ping' }));
          }
        }, 25000);
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'pong') return;
          if (onEventRef.current) {
            onEventRef.current(data);
          }
        } catch {
          // Ignore malformed server frame
        }
      };

      ws.onclose = (event) => {
        clearTimers();
        subscribedRoomRef.current = null;
        if (unmountedRef.current) return;

        // 4001 / 4003 = unauthorized / forbidden origin — do not spin reconnects
        if (event.code === 4001 || event.code === 4003) {
          setConnectionState('disconnected');
          return;
        }

        setConnectionState('reconnecting');
        const delay = Math.min(1000 * 2 ** reconnectAttemptRef.current, 15000);
        reconnectAttemptRef.current += 1;
        reconnectTimerRef.current = setTimeout(connect, delay);
      };

      ws.onerror = () => {
        // onclose handles cleanup & backoff
      };
    };

    connect();

    return () => {
      unmountedRef.current = true;
      clearTimers();
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
      subscribedRoomRef.current = null;
    };
  }, [enabled, clearTimers]);

  // Handle dynamic room switching without tearing down socket
  useEffect(() => {
    const prevRoom = subscribedRoomRef.current;
    roomRef.current = room;

    const ws = wsRef.current;
    if (!ws || ws.readyState !== WebSocket.OPEN) return;

    if (prevRoom && prevRoom !== room) {
      ws.send(JSON.stringify({ action: 'unsubscribe', room: prevRoom }));
      subscribedRoomRef.current = null;
    }

    if (room && subscribedRoomRef.current !== room) {
      ws.send(JSON.stringify({ action: 'subscribe', room }));
      subscribedRoomRef.current = room;
    }
  }, [room]);

  return {
    connectionState,
    sendAction,
  };
}
