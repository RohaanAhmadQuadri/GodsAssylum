/**
 * GOD'S ASSYLUM — Categorized Emoji Picker Popover
 */
import React, { useState } from 'react';
import { motion } from 'framer-motion';

const EMOJI_CATEGORIES = [
  {
    id: 'expressions',
    label: 'Faces',
    emojis: [
      '😀', '😂', '🥹', '😎', '🤩', '😏', '🤨', '🤔',
      '😮', '😴', '🤯', '🥳', '😤', '😡', '🫡', '🤫',
      '🫠', '💀', '👀', '😈',
    ],
  },
  {
    id: 'gestures',
    label: 'Signals',
    emojis: [
      '👍', '👎', '👏', '🙌', '🤝', '✌️', '🤞', '💪',
      '🫶', '🙏', '🔥', '⚡', '✨', '💥', '💯', '🎯',
    ],
  },
  {
    id: 'arena',
    label: 'Arena',
    emojis: [
      '⚔️', '🛡️', '🏆', '🥇', '👑', '🎮', '🕹️', '♟️',
      '🎲', '🃏', '🚀', '💎', '🔒', '🗝️', '📡', '🎉',
    ],
  },
];

export default function EmojiPickerPopover({ onSelect }) {
  const [activeCategory, setActiveCategory] = useState('expressions');
  const current = EMOJI_CATEGORIES.find((c) => c.id === activeCategory) || EMOJI_CATEGORIES[0];

  return (
    <motion.div
      className="emoji-popover"
      initial={{ opacity: 0, y: 8, scale: 0.96 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, y: 8, scale: 0.96 }}
      transition={{ duration: 0.15 }}
      onClick={(e) => e.stopPropagation()}
    >
      <div className="emoji-tabs">
        {EMOJI_CATEGORIES.map((cat) => (
          <button
            key={cat.id}
            type="button"
            className={`emoji-tab-btn ${activeCategory === cat.id ? 'active' : ''}`}
            onClick={() => setActiveCategory(cat.id)}
          >
            {cat.label}
          </button>
        ))}
      </div>
      <div className="emoji-grid">
        {current.emojis.map((emoji) => (
          <button
            key={emoji}
            type="button"
            className="emoji-item-btn"
            onClick={() => onSelect(emoji)}
          >
            {emoji}
          </button>
        ))}
      </div>
    </motion.div>
  );
}
