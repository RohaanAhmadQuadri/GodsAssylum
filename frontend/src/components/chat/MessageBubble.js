/**
 * GOD'S ASSYLUM — Reusable Chat Message Bubble
 * Supports text, replies, image attachments, deletion, and 1v1 game challenge invites.
 */
import React from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Reply,
  Trash2,
  Swords,
  Check,
  X,
  Image as ImageIcon,
  Shield,
  Ban,
} from 'lucide-react';
import Avatar from '../Avatar';

const GAME_LABELS = {
  tic_tac_toe: 'Tic-Tac-Toe',
  rock_paper_scissors: 'Rock Paper Scissors',
  connect_four: 'Connect Four',
  chess: 'Chess',
  battleship: 'Battleship',
  word_guessing: 'Word Guessing',
  reaction_time: 'Reaction-Time Challenge',
};

function formatMessageTime(isoString) {
  if (!isoString) return '';
  const date = new Date(isoString);
  const now = new Date();
  const isToday =
    date.getFullYear() === now.getFullYear() &&
    date.getMonth() === now.getMonth() &&
    date.getDate() === now.getDate();

  const time = date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  if (isToday) return time;
  const day = date.toLocaleDateString([], { month: 'short', day: 'numeric' });
  return `${day}, ${time}`;
}

export default function MessageBubble({
  message,
  currentUser,
  onReply,
  onDelete,
  onOpenImage,
  onChallengeAction,
  busyChallengeId,
  onJumpToReply,
}) {
  const navigate = useNavigate();
  const isOwn = message.sender_id === currentUser?.id;
  const canDelete = !message.is_deleted && (isOwn || currentUser?.role === 'admin');
  const sender = message.sender || {};

  const fullTimestamp = message.created_at
    ? new Date(message.created_at).toLocaleString()
    : '';

  const gameLabel = GAME_LABELS[message.game_type] || message.game_type || 'Arena Duel';

  return (
    <motion.div
      id={`msg-${message.id}`}
      className={`chat-message-row ${isOwn ? 'own' : ''}`}
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.18 }}
    >
      <div
        className="chat-message-avatar"
        onClick={() => sender.username && navigate(`/profile/${sender.username}`)}
        title={`View @${sender.username}'s profile`}
      >
        <Avatar user={sender} size="sm" />
      </div>

      <div className="chat-message-body">
        <div className="chat-message-meta">
          <button
            type="button"
            className="chat-sender-name"
            onClick={() => sender.username && navigate(`/profile/${sender.username}`)}
          >
            {sender.display_name || sender.username}
          </button>
          <span className="chat-sender-handle">@{sender.username}</span>
          {sender.role === 'admin' && (
            <span className="chat-role-pill">
              <Shield size={10} /> Admin
            </span>
          )}
          <span className="chat-timestamp" title={fullTimestamp}>
            {formatMessageTime(message.created_at)}
          </span>
        </div>

        {/* Reply Quote */}
        {message.reply_to && (
          <button
            type="button"
            className="chat-reply-quote"
            onClick={() => onJumpToReply && onJumpToReply(message.reply_to.id)}
          >
            <Reply size={12} />
            <span className="chat-reply-author">
              {message.reply_to.sender_display_name || message.reply_to.sender_username}:
            </span>
            <span className="chat-reply-snippet">
              {message.reply_to.is_deleted
                ? '[Message deleted]'
                : message.reply_to.content || (message.reply_to.has_image ? '[Image]' : '')}
            </span>
          </button>
        )}

        {/* Message Card */}
        <div className={`chat-bubble ${message.is_deleted ? 'deleted' : ''} ${isOwn ? 'own' : ''}`}>
          {message.is_deleted ? (
            <span className="chat-deleted-text">
              <Ban size={13} /> This message was removed.
            </span>
          ) : message.message_type === 'game_invite' ? (
            <div className="challenge-card">
              <div className="challenge-card-header">
                <div className="challenge-icon">
                  <Swords size={18} />
                </div>
                <div>
                  <div className="challenge-title">{gameLabel}</div>
                  <div className="challenge-subtitle">
                    1v1 Arena Challenge
                  </div>
                </div>
                <span className={`challenge-status-badge status-${message.challenge_status || 'pending'}`}>
                  {message.challenge_status || 'pending'}
                </span>
              </div>

              {message.content && (
                <p className="challenge-note">{message.content}</p>
              )}

              {message.challenge_status === 'pending' && !isOwn && onChallengeAction && (
                <div className="challenge-actions">
                  <button
                    type="button"
                    className="btn btn-sm btn-primary"
                    disabled={busyChallengeId === message.id}
                    onClick={() => onChallengeAction(message.id, 'accept')}
                  >
                    <Check size={14} /> Accept
                  </button>
                  <button
                    type="button"
                    className="btn btn-sm btn-secondary"
                    disabled={busyChallengeId === message.id}
                    onClick={() => onChallengeAction(message.id, 'reject')}
                  >
                    <X size={14} /> Decline
                  </button>
                </div>
              )}

              {message.challenge_status === 'pending' && isOwn && onChallengeAction && (
                <div className="challenge-actions">
                  <button
                    type="button"
                    className="btn btn-sm btn-ghost"
                    disabled={busyChallengeId === message.id}
                    onClick={() => onChallengeAction(message.id, 'cancel')}
                  >
                    Cancel Invite
                  </button>
                </div>
              )}

              {message.challenge_status === 'accepted' && (
                <div className="challenge-accepted-footer">
                  <span>Challenge accepted — ready for duel.</span>
                  <button
                    type="button"
                    className="btn btn-sm btn-secondary"
                    onClick={() => navigate('/arena')}
                  >
                    <Swords size={13} /> Open Arena
                  </button>
                </div>
              )}
            </div>
          ) : (
            <>
              {message.content && (
                <div className="chat-text">{message.content}</div>
              )}
              {message.image_url && (
                <div
                  className="chat-image-wrapper"
                  onClick={() => onOpenImage && onOpenImage(message.image_url)}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      onOpenImage && onOpenImage(message.image_url);
                    }
                  }}
                >
                  <img
                    src={message.image_url}
                    alt="Shared media"
                    className="chat-image-thumb"
                    loading="lazy"
                  />
                  <span className="chat-image-zoom-hint">
                    <ImageIcon size={12} /> Expand
                  </span>
                </div>
              )}
            </>
          )}
        </div>

        {/* Hover Actions */}
        {!message.is_deleted && (
          <div className="chat-message-actions">
            {onReply && (
              <button
                type="button"
                className="chat-action-btn"
                onClick={() => onReply(message)}
                title="Reply"
              >
                <Reply size={13} />
              </button>
            )}
            {canDelete && onDelete && (
              <button
                type="button"
                className="chat-action-btn danger"
                onClick={() => onDelete(message.id)}
                title="Delete message"
              >
                <Trash2 size={13} />
              </button>
            )}
          </div>
        )}
      </div>
    </motion.div>
  );
}
