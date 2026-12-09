/**
 * GOD'S ASSYLUM — Chat Composer / Input Bar
 * Supports multi-line text, emoji picker, image selection + preview, reply cancellation,
 * and optional 1v1 challenge trigger for Private Chat.
 */
import React, { useState, useRef, useEffect } from 'react';
import { AnimatePresence } from 'framer-motion';
import {
  Send,
  Image as ImageIcon,
  Smile,
  Swords,
  X,
  Reply,
} from 'lucide-react';
import EmojiPickerPopover from './EmojiPickerPopover';

const ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp', 'image/gif'];
const MAX_IMAGE_SIZE = 5 * 1024 * 1024;
const MAX_MESSAGE_LEN = 2000;

export default function MessageInputBar({
  placeholder = 'Transmit a message...',
  replyTo,
  onCancelReply,
  onSendText,
  onSendImage,
  onOpenChallengeModal,
  onError,
  disabled = false,
}) {
  const [text, setText] = useState('');
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [showEmoji, setShowEmoji] = useState(false);
  const [sending, setSending] = useState(false);

  const fileInputRef = useRef(null);
  const textareaRef = useRef(null);
  const emojiContainerRef = useRef(null);

  useEffect(() => {
    if (!selectedFile) {
      setPreviewUrl(null);
      return undefined;
    }
    const url = URL.createObjectURL(selectedFile);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [selectedFile]);

  useEffect(() => {
    if (!showEmoji) return undefined;
    const handleOutside = (e) => {
      if (emojiContainerRef.current && !emojiContainerRef.current.contains(e.target)) {
        setShowEmoji(false);
      }
    };
    document.addEventListener('mousedown', handleOutside);
    return () => document.removeEventListener('mousedown', handleOutside);
  }, [showEmoji]);

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!ALLOWED_IMAGE_TYPES.includes(file.type)) {
      onError && onError('Only JPEG, PNG, WebP, or GIF images are allowed.');
      e.target.value = '';
      return;
    }
    if (file.size > MAX_IMAGE_SIZE) {
      onError && onError('Image must be 5 MB or smaller.');
      e.target.value = '';
      return;
    }

    setSelectedFile(file);
    e.target.value = '';
  };

  const handleEmojiSelect = (emoji) => {
    setText((prev) => {
      if (prev.length + emoji.length > MAX_MESSAGE_LEN) return prev;
      return prev + emoji;
    });
    textareaRef.current?.focus();
  };

  const handleSubmit = async (e) => {
    if (e) e.preventDefault();
    if (sending || disabled) return;

    const trimmed = text.trim();
    if (!trimmed && !selectedFile) return;

    try {
      setSending(true);
      setShowEmoji(false);

      if (selectedFile) {
        await onSendImage(selectedFile, trimmed, replyTo?.id || null);
        setSelectedFile(null);
      } else {
        await onSendText(trimmed, replyTo?.id || null);
      }

      setText('');
      if (onCancelReply) onCancelReply();
    } catch (err) {
      onError && onError(err?.message || 'Failed to send message.');
    } finally {
      setSending(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <div className="chat-composer-wrapper">
      {/* Reply Banner */}
      {replyTo && (
        <div className="chat-composer-banner">
          <div className="chat-composer-banner-info">
            <Reply size={14} style={{ color: 'var(--accent-blue)' }} />
            <span>
              Replying to <strong>{replyTo.sender?.display_name || replyTo.sender?.username}</strong>
            </span>
            <span className="chat-composer-banner-snippet">
              {replyTo.content || (replyTo.image_url ? '[Image]' : '')}
            </span>
          </div>
          <button
            type="button"
            className="btn-icon chat-banner-close"
            onClick={onCancelReply}
            aria-label="Cancel reply"
          >
            <X size={14} />
          </button>
        </div>
      )}

      {/* Selected Image Preview */}
      {selectedFile && previewUrl && (
        <div className="chat-image-staging">
          <img src={previewUrl} alt="Selected upload" className="chat-staging-thumb" />
          <div className="chat-staging-meta">
            <span className="chat-staging-name">{selectedFile.name}</span>
            <span className="chat-staging-size">
              {(selectedFile.size / 1024).toFixed(1)} KB
            </span>
          </div>
          <button
            type="button"
            className="btn-icon chat-banner-close"
            onClick={() => setSelectedFile(null)}
            aria-label="Remove image"
          >
            <X size={14} />
          </button>
        </div>
      )}

      {/* Input Row */}
      <form className="chat-composer" onSubmit={handleSubmit}>
        <input
          ref={fileInputRef}
          type="file"
          accept="image/jpeg,image/png,image/webp,image/gif"
          style={{ display: 'none' }}
          onChange={handleFileChange}
        />

        <div className="chat-composer-tools">
          <button
            type="button"
            className="chat-tool-btn"
            onClick={() => fileInputRef.current?.click()}
            title="Attach image"
            disabled={sending || disabled}
          >
            <ImageIcon size={18} />
          </button>

          <div className="emoji-anchor" ref={emojiContainerRef}>
            <button
              type="button"
              className={`chat-tool-btn ${showEmoji ? 'active' : ''}`}
              onClick={() => setShowEmoji((v) => !v)}
              title="Insert emoji"
              disabled={sending || disabled}
            >
              <Smile size={18} />
            </button>
            <AnimatePresence>
              {showEmoji && <EmojiPickerPopover onSelect={handleEmojiSelect} />}
            </AnimatePresence>
          </div>

          {onOpenChallengeModal && (
            <button
              type="button"
              className="chat-tool-btn challenge"
              onClick={onOpenChallengeModal}
              title="Send 1v1 game challenge"
              disabled={sending || disabled}
            >
              <Swords size={18} />
            </button>
          )}
        </div>

        <textarea
          ref={textareaRef}
          className="chat-textarea"
          placeholder={placeholder}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={handleKeyDown}
          rows={1}
          maxLength={MAX_MESSAGE_LEN}
          disabled={sending || disabled}
        />

        {text.length > 1600 && (
          <span className="chat-char-count">
            {text.length}/{MAX_MESSAGE_LEN}
          </span>
        )}

        <button
          type="submit"
          className="btn btn-primary chat-send-btn"
          disabled={sending || disabled || (!text.trim() && !selectedFile)}
          aria-label="Send message"
        >
          {sending ? (
            <span className="spinner spinner-sm" style={{ borderTopColor: 'white' }} />
          ) : (
            <Send size={16} />
          )}
        </button>
      </form>
    </div>
  );
}
