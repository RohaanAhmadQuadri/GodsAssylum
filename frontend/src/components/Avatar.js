/**
 * Avatar component with fallback to initials
 */
import React from 'react';

const API_BASE = process.env.REACT_APP_API_URL || '';

export default function Avatar({ user, size = 'md', className = '' }) {
  const sizeMap = { sm: 32, md: 40, lg: 56, xl: 80 };
  const px = sizeMap[size] || 40;
  const fontSize = px * 0.4;

  if (user?.avatar_filename) {
    return (
      <img
        src={`${API_BASE}/api/uploads/avatars/${user.avatar_filename}`}
        alt={user.display_name || user.username}
        className={`avatar avatar-${size} ${className}`}
        style={{ width: px, height: px }}
        onError={(e) => {
          e.target.style.display = 'none';
          e.target.nextSibling.style.display = 'flex';
        }}
      />
    );
  }

  const initials = (user?.display_name || user?.username || '?')
    .split(' ')
    .map((w) => w[0])
    .slice(0, 2)
    .join('')
    .toUpperCase();

  return (
    <div
      className={`avatar-placeholder avatar-${size} ${className}`}
      style={{ width: px, height: px, fontSize }}
    >
      {initials}
    </div>
  );
}
