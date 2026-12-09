/**
 * GOD'S ASSYLUM — Real-Time Notification Context
 * Tracks unread Group Chat messages, Private Chat messages/challenges,
 * and incoming Arena challenges using the authenticated WebSocket.
 */
import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from './AuthContext';
import { useToast } from './ToastContext';
import { arenaAPI } from '../services/api';
import useChatSocket from '../hooks/useChatSocket';

const NotificationContext = createContext(null);

export function NotificationProvider({ children }) {
  const { user } = useAuth();
  const { info } = useToast();
  const location = useLocation();
  const navigate = useNavigate();

  const [groupUnreadCount, setGroupUnreadCount] = useState(0);
  const [dmUnreadMap, setDmUnreadMap] = useState({}); // { [convId]: count }
  const [pendingArenaIds, setPendingArenaIds] = useState([]);

  // Initial fetch of pending incoming Arena challenges
  useEffect(() => {
    if (!user?.id) return undefined;
    let active = true;
    arenaAPI
      .listMatches()
      .then((list) => {
        if (!active || !Array.isArray(list)) return;
        const incoming = list
          .filter((m) => m.status === 'pending' && m.opponent_id === user.id)
          .map((m) => m.id);
        setPendingArenaIds(incoming);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [user?.id]);

  // Clear unread indicators when visiting the corresponding route
  useEffect(() => {
    if (location.pathname === '/chat') {
      setGroupUnreadCount(0);
    } else if (location.pathname.startsWith('/private-chat/')) {
      const convId = location.pathname.slice('/private-chat/'.length).split('/')[0];
      if (convId) {
        setDmUnreadMap((prev) => {
          if (!prev[convId]) return prev;
          const next = { ...prev };
          delete next[convId];
          return next;
        });
      }
    }
  }, [location.pathname]);

  const handleSocketEvent = useCallback(
    (event) => {
      if (!user?.id) return;

      if (event.type === 'group_message' && event.message) {
        if (event.message.sender_id !== user.id && location.pathname !== '/chat') {
          setGroupUnreadCount((c) => c + 1);
        }
      } else if (event.type === 'dm_message' && event.message) {
        const convId = event.conversation_id;
        const isViewingThisConv = location.pathname === `/private-chat/${convId}`;
        if (event.message.sender_id !== user.id && !isViewingThisConv) {
          setDmUnreadMap((prev) => ({
            ...prev,
            [convId]: (prev[convId] || 0) + 1,
          }));
          if (event.message.message_type === 'game_invite') {
            const senderName =
              event.message.sender?.display_name ||
              event.message.sender?.username ||
              'A member';
            info(`${senderName} sent you a game challenge in Private Chat!`);
          }
        }
      } else if (event.type === 'arena_update' && event.match) {
        const m = event.match;
        setPendingArenaIds((prev) => {
          const isIncomingPending = m.status === 'pending' && m.opponent_id === user.id;
          const exists = prev.includes(m.id);
          if (isIncomingPending && !exists) {
            if (location.pathname !== '/arena') {
              const name = m.challenger?.display_name || m.challenger?.username || 'A member';
              info(`${name} challenged you in the Gaming Arena!`);
            }
            return [...prev, m.id];
          }
          if (!isIncomingPending && exists) {
            return prev.filter((id) => id !== m.id);
          }
          return prev;
        });

        // If a challenge was just accepted (active, 0 moves) while either player is in Private Chat,
        // redirect both players to the same match in the Gaming Arena.
        if (
          m.status === 'active' &&
          m.moves_count === 0 &&
          location.pathname.startsWith('/private-chat')
        ) {
          info('Match accepted! Entering Gaming Arena...');
          navigate(`/arena?match=${m.id}`);
        }
      } else if (event.type === 'code_battle_challenge' && event.match) {
        if (location.pathname !== '/arena' && event.match.player_2?.id === user.id) {
          const name = event.match.player_1?.display_name || event.match.player_1?.username || 'A member';
          info(`${name} challenged you to a Code Battle!`);
        }
      } else if (event.type === 'code_battle_started' && event.match) {
        const isCodeBattleView =
          location.pathname === '/arena' && location.search.includes('mode=code_battle');
        if (!isCodeBattleView) {
          info('Code Battle started! Entering Coding Arena...');
          navigate(`/arena?mode=code_battle&cb=${event.match.id}`);
        }
      }
    },
    [user?.id, location.pathname, location.search, info, navigate]
  );

  useChatSocket({
    room: 'group',
    onEvent: handleSocketEvent,
    enabled: !!user,
  });

  const markDmRead = useCallback((convId) => {
    if (!convId) return;
    setDmUnreadMap((prev) => {
      if (!prev[convId]) return prev;
      const next = { ...prev };
      delete next[convId];
      return next;
    });
  }, []);

  const syncArenaChallenges = useCallback(
    (matches) => {
      if (!user?.id || !Array.isArray(matches)) return;
      const incoming = matches
        .filter((m) => m.status === 'pending' && m.opponent_id === user.id)
        .map((m) => m.id);
      setPendingArenaIds(incoming);
    },
    [user?.id]
  );

  const totalDmUnread = Object.values(dmUnreadMap).reduce((sum, n) => sum + n, 0);
  const pendingArenaCount = pendingArenaIds.length;
  const totalNotifications = groupUnreadCount + totalDmUnread + pendingArenaCount;

  return (
    <NotificationContext.Provider
      value={{
        groupUnreadCount,
        dmUnreadMap,
        totalDmUnread,
        pendingArenaCount,
        totalNotifications,
        markDmRead,
        syncArenaChallenges,
      }}
    >
      {children}
    </NotificationContext.Provider>
  );
}

export function useNotifications() {
  return (
    useContext(NotificationContext) || {
      groupUnreadCount: 0,
      dmUnreadMap: {},
      totalDmUnread: 0,
      pendingArenaCount: 0,
      totalNotifications: 0,
      markDmRead: () => {},
      syncArenaChallenges: () => {},
    }
  );
}
