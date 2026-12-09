/**
 * GOD'S ASSYLUM — Private One-to-One Chat Page
 * Strictly private member-to-member channels with persistent history, images,
 * and 1v1 Arena game challenge invitations (no online/last-seen presence).
 */
import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Mail,
  Plus,
  Search,
  ChevronLeft,
  ChevronUp,
  ArrowDown,
  Swords,
  User as UserIcon,
  X,
  Radio,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { useNotifications } from '../context/NotificationContext';
import { chatAPI } from '../services/api';
import useChatSocket from '../hooks/useChatSocket';
import Avatar from '../components/Avatar';
import LoadingSpinner from '../components/LoadingSpinner';
import MessageBubble from '../components/chat/MessageBubble';
import MessageInputBar from '../components/chat/MessageInputBar';
import ImageLightbox from '../components/chat/ImageLightbox';
import '../styles/chat.css';

function formatShortTime(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  const now = new Date();
  const sameDay =
    d.getFullYear() === now.getFullYear() &&
    d.getMonth() === now.getMonth() &&
    d.getDate() === now.getDate();
  if (sameDay) {
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  }
  return d.toLocaleDateString([], { month: 'short', day: 'numeric' });
}

export default function PrivateChatPage() {
  const { conversationId: routeConvId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { error: showError, success: showSuccess } = useToast();
  const { dmUnreadMap, markDmRead } = useNotifications();

  const [conversations, setConversations] = useState([]);
  const [loadingConvs, setLoadingConvs] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');

  const [activeConvId, setActiveConvId] = useState(routeConvId || null);
  const [messages, setMessages] = useState([]);
  const [hasMore, setHasMore] = useState(false);
  const [nextCursor, setNextCursor] = useState(null);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [loadingOlder, setLoadingOlder] = useState(false);

  const [replyTo, setReplyTo] = useState(null);
  const [lightboxSrc, setLightboxSrc] = useState(null);
  const [showScrollBottom, setShowScrollBottom] = useState(false);
  const [busyChallengeId, setBusyChallengeId] = useState(null);

  // Modals
  const [showNewDmModal, setShowNewDmModal] = useState(false);
  const [members, setMembers] = useState([]);
  const [loadingMembers, setLoadingMembers] = useState(false);
  const [memberSearch, setMemberSearch] = useState('');

  const [showChallengeModal, setShowChallengeModal] = useState(false);
  const [games, setGames] = useState([]);
  const [selectedGame, setSelectedGame] = useState('tic_tac_toe');
  const [challengeNote, setChallengeNote] = useState('');
  const [sendingChallenge, setSendingChallenge] = useState(false);

  const feedRef = useRef(null);
  const isNearBottomRef = useRef(true);
  const activeConvIdRef = useRef(activeConvId);
  activeConvIdRef.current = activeConvId;

  useEffect(() => {
    if (routeConvId && routeConvId !== activeConvId) {
      setActiveConvId(routeConvId);
    }
  }, [routeConvId, activeConvId]);

  const scrollToBottom = useCallback((behavior = 'smooth') => {
    const el = feedRef.current;
    if (!el) return;
    el.scrollTo({ top: el.scrollHeight, behavior });
    setShowScrollBottom(false);
  }, []);

  const refreshConversations = useCallback(async () => {
    try {
      const data = await chatAPI.listConversations();
      setConversations(data || []);
      return data || [];
    } catch (err) {
      showError(err.message || 'Failed to load conversations.');
      return [];
    } finally {
      setLoadingConvs(false);
    }
  }, [showError]);

  useEffect(() => {
    refreshConversations();
  }, [refreshConversations]);

  const mergeMessage = useCallback((incoming) => {
    setMessages((prev) => {
      const idx = prev.findIndex((m) => m.id === incoming.id);
      if (idx !== -1) {
        const next = [...prev];
        next[idx] = incoming;
        return next;
      }
      return [...prev, incoming];
    });
  }, []);

  const updateConversationPreview = useCallback(
    (convId, message) => {
      setConversations((prev) => {
        const exists = prev.some((c) => c.id === convId);
        if (!exists) {
          refreshConversations();
          return prev;
        }
        const updated = prev.map((c) =>
          c.id === convId
            ? {
                ...c,
                last_message: message,
                last_message_at: message.created_at,
              }
            : c
        );
        return updated.sort((a, b) => {
          const ta = a.last_message_at ? new Date(a.last_message_at).getTime() : 0;
          const tb = b.last_message_at ? new Date(b.last_message_at).getTime() : 0;
          return tb - ta;
        });
      });
    },
    [refreshConversations]
  );

  const handleSocketEvent = useCallback(
    (event) => {
      if (
        (event.type === 'dm_message' ||
          event.type === 'dm_message_updated' ||
          event.type === 'dm_message_deleted') &&
        event.message
      ) {
        updateConversationPreview(event.conversation_id, event.message);

        if (event.conversation_id === activeConvIdRef.current) {
          const isNew = event.type === 'dm_message';
          const shouldScroll =
            isNew && (isNearBottomRef.current || event.message.sender_id === user?.id);
          mergeMessage(event.message);
          if (shouldScroll) {
            requestAnimationFrame(() => scrollToBottom('smooth'));
          } else if (isNew) {
            setShowScrollBottom(true);
          }
        }
      } else if (event.type === 'error' && event.detail) {
        showError(event.detail);
      }
    },
    [mergeMessage, scrollToBottom, showError, updateConversationPreview, user?.id]
  );

  const { connectionState, sendAction } = useChatSocket({
    room: activeConvId ? `dm:${activeConvId}` : null,
    onEvent: handleSocketEvent,
    enabled: !!user,
  });

  // Load messages for selected conversation
  useEffect(() => {
    if (!activeConvId) {
      setMessages([]);
      setHasMore(false);
      setNextCursor(null);
      return;
    }

    let active = true;
    setReplyTo(null);
    (async () => {
      try {
        setLoadingMessages(true);
        const data = await chatAPI.getPrivateMessages(activeConvId, 40);
        if (!active) return;
        setMessages(data.messages || []);
        setHasMore(!!data.has_more);
        setNextCursor(data.next_cursor || null);
        isNearBottomRef.current = true;
        requestAnimationFrame(() => scrollToBottom('auto'));
      } catch (err) {
        if (active) showError(err.message || 'Failed to load messages.');
      } finally {
        if (active) setLoadingMessages(false);
      }
    })();

    return () => {
      active = false;
    };
  }, [activeConvId, scrollToBottom, showError]);

  const selectConversation = (convId) => {
    setActiveConvId(convId);
    markDmRead(convId);
    navigate(`/private-chat/${convId}`, { replace: true });
  };

  const handleBackToList = () => {
    setActiveConvId(null);
    navigate('/private-chat', { replace: true });
  };

  const handleOpenNewDm = async () => {
    setShowNewDmModal(true);
    setMemberSearch('');
    try {
      setLoadingMembers(true);
      const data = await chatAPI.listMembers();
      setMembers(data || []);
    } catch (err) {
      showError(err.message || 'Failed to load member directory.');
    } finally {
      setLoadingMembers(false);
    }
  };

  const handleStartConversation = async (targetUserId) => {
    try {
      const conv = await chatAPI.startConversation(targetUserId);
      setShowNewDmModal(false);
      setConversations((prev) => {
        if (prev.some((c) => c.id === conv.id)) return prev;
        return [conv, ...prev];
      });
      selectConversation(conv.id);
    } catch (err) {
      showError(err.message || 'Could not start conversation.');
    }
  };

  const handleOpenChallengeModal = async () => {
    setShowChallengeModal(true);
    setChallengeNote('');
    if (games.length === 0) {
      try {
        const list = await chatAPI.listGames();
        setGames(list || []);
        const firstAvailable = (list || []).find((g) => g.available !== false);
        if (firstAvailable) setSelectedGame(firstAvailable.id);
      } catch (err) {
        showError(err.message || 'Failed to load Arena games.');
      }
    }
  };

  const handleSendChallenge = async (e) => {
    e.preventDefault();
    if (!activeConvId || sendingChallenge) return;
    try {
      setSendingChallenge(true);
      const created = await chatAPI.sendPrivateMessage(activeConvId, {
        message_type: 'game_invite',
        game_type: selectedGame,
        content: challengeNote.trim(),
      });
      mergeMessage(created);
      updateConversationPreview(activeConvId, created);
      setShowChallengeModal(false);
      requestAnimationFrame(() => scrollToBottom('smooth'));
      showSuccess('Challenge transmitted.');
    } catch (err) {
      showError(err.message || 'Failed to send challenge.');
    } finally {
      setSendingChallenge(false);
    }
  };

  const handleChallengeAction = async (messageId, action) => {
    if (!activeConvId) return;
    try {
      setBusyChallengeId(messageId);
      const updated = await chatAPI.respondToChallenge(activeConvId, messageId, action);
      mergeMessage(updated);
      updateConversationPreview(activeConvId, updated);
      const labels = {
        accept: 'Challenge accepted! Launching Arena...',
        reject: 'Challenge declined.',
        cancel: 'Challenge cancelled.',
      };
      showSuccess(labels[action] || 'Updated.');
      if (action === 'accept' && updated.game_type) {
        navigate(updated.match_id ? `/arena?match=${updated.match_id}` : '/arena');
      }
    } catch (err) {
      showError(err.message || 'Could not update challenge.');
    } finally {
      setBusyChallengeId(null);
    }
  };

  const handleScroll = () => {
    const el = feedRef.current;
    if (!el) return;
    const distance = el.scrollHeight - el.scrollTop - el.clientHeight;
    const near = distance < 120;
    isNearBottomRef.current = near;
    if (near) setShowScrollBottom(false);
  };

  const handleLoadOlder = async () => {
    if (!activeConvId || !hasMore || !nextCursor || loadingOlder) return;
    const el = feedRef.current;
    const prevHeight = el ? el.scrollHeight : 0;

    try {
      setLoadingOlder(true);
      const data = await chatAPI.getPrivateMessages(activeConvId, 40, nextCursor);
      setMessages((prev) => {
        const ids = new Set(prev.map((m) => m.id));
        const older = (data.messages || []).filter((m) => !ids.has(m.id));
        return [...older, ...prev];
      });
      setHasMore(!!data.has_more);
      setNextCursor(data.next_cursor || null);

      requestAnimationFrame(() => {
        if (el) el.scrollTop = el.scrollHeight - prevHeight;
      });
    } catch (err) {
      showError(err.message || 'Failed to load older messages.');
    } finally {
      setLoadingOlder(false);
    }
  };

  const handleSendText = async (content, replyToId) => {
    if (!activeConvId) return;
    if (connectionState === 'connected') {
      const sent = sendAction({
        action: 'send_dm_message',
        conversation_id: activeConvId,
        content,
        reply_to_id: replyToId,
        message_type: 'text',
      });
      if (sent) return;
    }
    const created = await chatAPI.sendPrivateMessage(activeConvId, {
      content,
      reply_to_id: replyToId,
      message_type: 'text',
    });
    mergeMessage(created);
    updateConversationPreview(activeConvId, created);
    requestAnimationFrame(() => scrollToBottom('smooth'));
  };

  const handleSendImage = async (file, content, replyToId) => {
    if (!activeConvId) return;
    const created = await chatAPI.uploadPrivateImage(activeConvId, file, content, replyToId);
    mergeMessage(created);
    updateConversationPreview(activeConvId, created);
    requestAnimationFrame(() => scrollToBottom('smooth'));
  };

  const handleDelete = async (messageId) => {
    if (!activeConvId) return;
    try {
      const updated = await chatAPI.deletePrivateMessage(activeConvId, messageId);
      mergeMessage(updated);
      updateConversationPreview(activeConvId, updated);
      showSuccess('Message deleted.');
    } catch (err) {
      showError(err.message || 'Could not delete message.');
    }
  };

  const handleJumpToReply = (replyId) => {
    const target = document.getElementById(`msg-${replyId}`);
    if (target) {
      target.scrollIntoView({ behavior: 'smooth', block: 'center' });
      target.classList.add('highlight-flash');
      setTimeout(() => target.classList.remove('highlight-flash'), 1200);
    }
  };

  const activeConv = conversations.find((c) => c.id === activeConvId) || null;
  const filteredConvs = conversations.filter((c) => {
    if (!searchQuery.trim()) return true;
    const q = searchQuery.toLowerCase();
    return (
      c.other_user.display_name.toLowerCase().includes(q) ||
      c.other_user.username.toLowerCase().includes(q)
    );
  });

  const filteredMembers = members.filter((m) => {
    if (!memberSearch.trim()) return true;
    const q = memberSearch.toLowerCase();
    return (
      m.display_name.toLowerCase().includes(q) ||
      m.username.toLowerCase().includes(q)
    );
  });

  return (
    <motion.div
      className={`dm-shell ${activeConvId ? 'thread-open' : ''}`}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
    >
      {/* Left Pane: Conversations */}
      <aside className="dm-sidebar">
        <div className="dm-sidebar-header">
          <div>
            <h1 className="dm-sidebar-title">Direct Channels</h1>
            <p className="dm-sidebar-sub">Private 1-to-1 encrypted threads</p>
          </div>
          <button
            type="button"
            className="btn btn-sm btn-primary"
            onClick={handleOpenNewDm}
            title="Start private conversation"
          >
            <Plus size={15} /> New
          </button>
        </div>

        <div className="dm-search-box">
          <Search size={14} className="dm-search-icon" />
          <input
            type="text"
            className="dm-search-input"
            placeholder="Filter conversations..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
        </div>

        <div className="dm-conv-list">
          {loadingConvs ? (
            <LoadingSpinner text="Loading channels..." />
          ) : filteredConvs.length === 0 ? (
            <div className="empty-state" style={{ padding: 'var(--space-8) var(--space-4)' }}>
              <Mail size={28} />
              <h3>No Direct Channels</h3>
              <p>Start a private thread with any approved member of the Inner Circle.</p>
            </div>
          ) : (
            filteredConvs.map((conv) => {
              const other = conv.other_user;
              const last = conv.last_message;
              const unreadCount = dmUnreadMap[conv.id] || 0;
              let preview = 'Channel initialized';
              if (last) {
                if (last.is_deleted) preview = '[Message deleted]';
                else if (last.message_type === 'game_invite') preview = '⚔️ Arena Challenge';
                else if (last.image_url && !last.content) preview = '📷 Shared an image';
                else preview = last.content;
              }

              return (
                <button
                  key={conv.id}
                  type="button"
                  className={`dm-conv-item ${conv.id === activeConvId ? 'active' : ''}`}
                  onClick={() => selectConversation(conv.id)}
                >
                  <Avatar user={other} size="md" />
                  <div className="dm-conv-info">
                    <div className="dm-conv-top">
                      <span className="dm-conv-name">{other.display_name}</span>
                      <span className="dm-conv-time">
                        {formatShortTime(conv.last_message_at || conv.created_at)}
                      </span>
                    </div>
                    <div className="dm-conv-preview-row">
                      <div className="dm-conv-preview">{preview}</div>
                      {unreadCount > 0 && (
                        <span className="dm-unread-dot" aria-label={`${unreadCount} unread`}>
                          {unreadCount > 9 ? '9+' : unreadCount}
                        </span>
                      )}
                    </div>
                  </div>
                </button>
              );
            })
          )}
        </div>
      </aside>

      {/* Right Pane: Active Thread */}
      <section className="dm-thread-pane">
        {!activeConv ? (
          <div className="dm-empty-thread">
            <Mail size={44} style={{ opacity: 0.35 }} />
            <h2>Select a Direct Channel</h2>
            <p>
              Choose an existing conversation or start a new private 1-to-1 channel.
              No presence or last-seen tracking is ever recorded.
            </p>
            <button type="button" className="btn btn-primary" onClick={handleOpenNewDm}>
              <Plus size={16} /> Start Private Conversation
            </button>
          </div>
        ) : (
          <>
            {/* Thread Header */}
            <div className="chat-header-bar">
              <div className="chat-header-title-group">
                <button
                  type="button"
                  className="btn-icon dm-mobile-back"
                  onClick={handleBackToList}
                  aria-label="Back to conversations"
                >
                  <ChevronLeft size={20} />
                </button>
                <Avatar user={activeConv.other_user} size="sm" />
                <div>
                  <h2 className="chat-header-title">{activeConv.other_user.display_name}</h2>
                  <p className="chat-header-subtitle">@{activeConv.other_user.username}</p>
                </div>
              </div>

              <div className="dm-header-actions">
                <div className={`chat-link-status state-${connectionState} hide-mobile`}>
                  <Radio size={12} />
                  <span>{connectionState === 'connected' ? 'Linked' : 'Syncing'}</span>
                </div>
                <button
                  type="button"
                  className="btn btn-sm btn-secondary"
                  onClick={handleOpenChallengeModal}
                  title="Send 1v1 game challenge"
                >
                  <Swords size={14} /> <span className="hide-mobile">Challenge</span>
                </button>
                <button
                  type="button"
                  className="btn btn-sm btn-ghost"
                  onClick={() => navigate(`/profile/${activeConv.other_user.username}`)}
                  title="View member profile"
                >
                  <UserIcon size={14} /> <span className="hide-mobile">Profile</span>
                </button>
              </div>
            </div>

            {/* Messages Feed */}
            <div className="chat-feed-container">
              <div className="chat-feed-scroll" ref={feedRef} onScroll={handleScroll}>
                {hasMore && (
                  <div className="chat-load-older">
                    <button
                      type="button"
                      className="btn btn-sm btn-secondary"
                      onClick={handleLoadOlder}
                      disabled={loadingOlder}
                    >
                      {loadingOlder ? (
                        <>
                          <span className="spinner spinner-sm" /> Loading history...
                        </>
                      ) : (
                        <>
                          <ChevronUp size={14} /> Load Older Messages
                        </>
                      )}
                    </button>
                  </div>
                )}

                {loadingMessages ? (
                  <LoadingSpinner text="Decrypting private thread..." />
                ) : messages.length === 0 ? (
                  <div className="empty-state chat-empty">
                    <Mail size={34} />
                    <h3>Private Channel Ready</h3>
                    <p>
                      Messages, images, and 1v1 game challenges sent here are visible only to you and{' '}
                      {activeConv.other_user.display_name}.
                    </p>
                  </div>
                ) : (
                  <div className="chat-messages-list">
                    {messages.map((msg) => (
                      <MessageBubble
                        key={msg.id}
                        message={msg}
                        currentUser={user}
                        onReply={setReplyTo}
                        onDelete={handleDelete}
                        onOpenImage={setLightboxSrc}
                        onChallengeAction={handleChallengeAction}
                        busyChallengeId={busyChallengeId}
                        onJumpToReply={handleJumpToReply}
                      />
                    ))}
                  </div>
                )}
              </div>

              {showScrollBottom && (
                <button
                  type="button"
                  className="chat-jump-bottom"
                  onClick={() => scrollToBottom('smooth')}
                >
                  <ArrowDown size={14} /> Latest messages
                </button>
              )}
            </div>

            {/* Composer */}
            <MessageInputBar
              placeholder={`Message @${activeConv.other_user.username}...`}
              replyTo={replyTo}
              onCancelReply={() => setReplyTo(null)}
              onSendText={handleSendText}
              onSendImage={handleSendImage}
              onOpenChallengeModal={handleOpenChallengeModal}
              onError={showError}
            />
          </>
        )}
      </section>

      {/* New Private Chat Member Picker Modal */}
      <AnimatePresence>
        {showNewDmModal && (
          <motion.div
            className="modal-backdrop"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setShowNewDmModal(false)}
          >
            <motion.div
              className="modal-content"
              initial={{ scale: 0.95, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.95, opacity: 0 }}
              onClick={(e) => e.stopPropagation()}
            >
              <div className="modal-header">
                <h3 className="modal-title">New Direct Channel</h3>
                <button
                  type="button"
                  className="btn-icon"
                  onClick={() => setShowNewDmModal(false)}
                >
                  <X size={18} />
                </button>
              </div>

              <div className="dm-search-box" style={{ margin: '0 0 var(--space-4) 0' }}>
                <Search size={14} className="dm-search-icon" />
                <input
                  type="text"
                  className="dm-search-input"
                  placeholder="Search Inner Circle members..."
                  value={memberSearch}
                  onChange={(e) => setMemberSearch(e.target.value)}
                  autoFocus
                />
              </div>

              <div className="dm-member-picker-list">
                {loadingMembers ? (
                  <LoadingSpinner text="Loading members..." />
                ) : filteredMembers.length === 0 ? (
                  <div className="empty-state" style={{ padding: 'var(--space-6)' }}>
                    <p>No matching active members found.</p>
                  </div>
                ) : (
                  filteredMembers.map((m) => (
                    <button
                      key={m.id}
                      type="button"
                      className="dm-member-row"
                      onClick={() => handleStartConversation(m.id)}
                    >
                      <Avatar user={m} size="sm" />
                      <div className="dm-member-row-info">
                        <span className="dm-member-row-name">{m.display_name}</span>
                        <span className="dm-member-row-handle">@{m.username}</span>
                      </div>
                      <span className="badge badge-blue">Message</span>
                    </button>
                  ))
                )}
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Send 1v1 Game Challenge Modal */}
      <AnimatePresence>
        {showChallengeModal && (
          <motion.div
            className="modal-backdrop"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setShowChallengeModal(false)}
          >
            <motion.div
              className="modal-content"
              initial={{ scale: 0.95, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.95, opacity: 0 }}
              onClick={(e) => e.stopPropagation()}
            >
              <div className="modal-header">
                <h3 className="modal-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <Swords size={20} style={{ color: 'var(--accent-violet)' }} />
                  Issue 1v1 Challenge
                </h3>
                <button
                  type="button"
                  className="btn-icon"
                  onClick={() => setShowChallengeModal(false)}
                >
                  <X size={18} />
                </button>
              </div>

              <form onSubmit={handleSendChallenge} style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
                <div className="form-group">
                  <label className="form-label" htmlFor="challenge-game-select">
                    Select Arena Discipline
                  </label>
                  <select
                    id="challenge-game-select"
                    className="form-input"
                    value={selectedGame}
                    onChange={(e) => setSelectedGame(e.target.value)}
                  >
                    {games.map((g) => (
                      <option key={g.id} value={g.id} disabled={g.available === false}>
                        {g.name}{g.available === false ? ' (Coming Soon)' : ''}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-group">
                  <label className="form-label" htmlFor="challenge-note-input">
                    Challenge Message (Optional)
                  </label>
                  <input
                    id="challenge-note-input"
                    type="text"
                    className="form-input"
                    placeholder="Set the stakes or add a taunt..."
                    maxLength={200}
                    value={challengeNote}
                    onChange={(e) => setChallengeNote(e.target.value)}
                  />
                </div>

                <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 'var(--space-2)' }}>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => setShowChallengeModal(false)}
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="btn btn-primary"
                    disabled={sendingChallenge}
                  >
                    {sendingChallenge ? 'Sending...' : 'Transmit Challenge'}
                  </button>
                </div>
              </form>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      <ImageLightbox src={lightboxSrc} onClose={() => setLightboxSrc(null)} />
    </motion.div>
  );
}
