/**
 * GOD'S ASSYLUM — Live Group Chat Page
 * Real-time authenticated group messaging with replies, images, emojis, pagination & deletion.
 */
import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Hash,
  ArrowDown,
  ChevronUp,
  MessageSquare,
  Radio,
  Code2,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { chatAPI } from '../services/api';
import useChatSocket from '../hooks/useChatSocket';
import LoadingSpinner from '../components/LoadingSpinner';
import MessageBubble from '../components/chat/MessageBubble';
import MessageInputBar from '../components/chat/MessageInputBar';
import ImageLightbox from '../components/chat/ImageLightbox';
import '../styles/chat.css';

export default function GroupChatPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { error: showError, success: showSuccess } = useToast();

  const [messages, setMessages] = useState([]);
  const [hasMore, setHasMore] = useState(false);
  const [nextCursor, setNextCursor] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadingOlder, setLoadingOlder] = useState(false);
  const [replyTo, setReplyTo] = useState(null);
  const [lightboxSrc, setLightboxSrc] = useState(null);
  const [showScrollBottom, setShowScrollBottom] = useState(false);

  const feedRef = useRef(null);
  const isNearBottomRef = useRef(true);

  const scrollToBottom = useCallback((behavior = 'smooth') => {
    const el = feedRef.current;
    if (!el) return;
    el.scrollTo({ top: el.scrollHeight, behavior });
    setShowScrollBottom(false);
  }, []);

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

  const handleSocketEvent = useCallback(
    (event) => {
      if (event.type === 'group_message' && event.message) {
        const shouldScroll = isNearBottomRef.current || event.message.sender_id === user?.id;
        mergeMessage(event.message);
        if (shouldScroll) {
          requestAnimationFrame(() => scrollToBottom('smooth'));
        } else {
          setShowScrollBottom(true);
        }
      } else if (event.type === 'group_message_deleted' && event.message) {
        mergeMessage(event.message);
      } else if (event.type === 'error' && event.detail) {
        showError(event.detail);
      }
    },
    [mergeMessage, scrollToBottom, showError, user?.id]
  );

  const { connectionState, sendAction } = useChatSocket({
    room: 'group',
    onEvent: handleSocketEvent,
    enabled: !!user,
  });

  // Load initial messages
  useEffect(() => {
    let active = true;
    (async () => {
      try {
        setLoading(true);
        const data = await chatAPI.getGroupMessages(40);
        if (!active) return;
        setMessages(data.messages || []);
        setHasMore(!!data.has_more);
        setNextCursor(data.next_cursor || null);
        requestAnimationFrame(() => scrollToBottom('auto'));
      } catch (err) {
        if (active) showError(err.message || 'Failed to load group chat.');
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [scrollToBottom, showError]);

  const handleScroll = () => {
    const el = feedRef.current;
    if (!el) return;
    const distanceFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
    const near = distanceFromBottom < 120;
    isNearBottomRef.current = near;
    if (near) setShowScrollBottom(false);
  };

  const handleLoadOlder = async () => {
    if (!hasMore || !nextCursor || loadingOlder) return;
    const el = feedRef.current;
    const prevScrollHeight = el ? el.scrollHeight : 0;

    try {
      setLoadingOlder(true);
      const data = await chatAPI.getGroupMessages(40, nextCursor);
      setMessages((prev) => {
        const existingIds = new Set(prev.map((m) => m.id));
        const older = (data.messages || []).filter((m) => !existingIds.has(m.id));
        return [...older, ...prev];
      });
      setHasMore(!!data.has_more);
      setNextCursor(data.next_cursor || null);

      requestAnimationFrame(() => {
        if (el) {
          el.scrollTop = el.scrollHeight - prevScrollHeight;
        }
      });
    } catch (err) {
      showError(err.message || 'Failed to load older messages.');
    } finally {
      setLoadingOlder(false);
    }
  };

  const handleSendText = async (content, replyToId) => {
    // Prefer WebSocket when linked, fallback seamlessly to REST
    if (connectionState === 'connected') {
      const sent = sendAction({
        action: 'send_group_message',
        content,
        reply_to_id: replyToId,
      });
      if (sent) return;
    }
    const created = await chatAPI.sendGroupMessage(content, replyToId);
    mergeMessage(created);
    requestAnimationFrame(() => scrollToBottom('smooth'));
  };

  const handleSendImage = async (file, content, replyToId) => {
    const created = await chatAPI.uploadGroupImage(file, content, replyToId);
    mergeMessage(created);
    requestAnimationFrame(() => scrollToBottom('smooth'));
  };

  const handleDelete = async (messageId) => {
    try {
      const updated = await chatAPI.deleteGroupMessage(messageId);
      mergeMessage(updated);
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

  return (
    <motion.div
      className="chat-page-shell"
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
    >
      {/* Header */}
      <div className="chat-header-bar">
        <div className="chat-header-title-group">
          <div className="chat-channel-icon">
            <Hash size={18} />
          </div>
          <div>
            <h1 className="chat-header-title">Inner Circle Frequency</h1>
            <p className="chat-header-subtitle">
              Encrypted syndicate group channel — persistent &amp; moderated
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
          <button
            type="button"
            className="btn btn-sm btn-secondary"
            onClick={() => navigate('/arena?mode=code_battle')}
            title="Challenge members to a Code Battle"
          >
            <Code2 size={14} /> Code Battle
          </button>
          <div className={`chat-link-status state-${connectionState}`}>
            <Radio size={13} />
            <span>
              {connectionState === 'connected'
                ? 'Channel Linked'
                : connectionState === 'reconnecting'
                ? 'Reconnecting...'
                : 'Connecting...'}
            </span>
          </div>
        </div>
      </div>

      {/* Feed */}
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

          {loading ? (
            <LoadingSpinner text="Synchronizing channel history..." />
          ) : messages.length === 0 ? (
            <div className="empty-state chat-empty">
              <MessageSquare size={36} />
              <h3>Silence on the Frequency</h3>
              <p>Be the first member of the Inner Circle to transmit a message.</p>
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
        placeholder="Message #inner-circle..."
        replyTo={replyTo}
        onCancelReply={() => setReplyTo(null)}
        onSendText={handleSendText}
        onSendImage={handleSendImage}
        onError={showError}
      />

      <ImageLightbox src={lightboxSrc} onClose={() => setLightboxSrc(null)} />
    </motion.div>
  );
}
