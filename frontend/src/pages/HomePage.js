/**
 * GOD'S ASSYLUM — Home Dashboard
 */
import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Swords,
  Trophy,
  MessageSquare,
  Mail,
  Image,
  Users,
  Target,
  Zap,
  Star,
  Shield,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { chatAPI, galleryAPI } from '../services/api';
import Avatar from '../components/Avatar';
import GalleryLightbox from '../components/gallery/GalleryLightbox';
import '../styles/home.css';

const fadeIn = {
  initial: { opacity: 0, y: 15 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.3 },
};

export default function HomePage() {
  const { user, isAdmin } = useAuth();
  const navigate = useNavigate();
  const [recentMessages, setRecentMessages] = useState([]);
  const [recentPhotos, setRecentPhotos] = useState([]);
  const [lightboxIndex, setLightboxIndex] = useState(-1);

  useEffect(() => {
    let active = true;
    chatAPI
      .getGroupMessages(5)
      .then((res) => {
        if (active && res?.messages) {
          setRecentMessages(res.messages.filter((m) => !m.is_deleted).slice(-5).reverse());
        }
      })
      .catch(() => {});
    galleryAPI
      .listPhotos({ limit: 4 })
      .then((res) => {
        if (active && res?.photos) {
          setRecentPhotos(res.photos);
        }
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const stats = [
    {
      label: 'Games Played',
      value: user?.games_played || 0,
      icon: <Swords size={22} />,
      color: 'var(--accent-blue)',
      bg: 'rgba(59, 130, 246, 0.15)',
    },
    {
      label: 'Victories',
      value: user?.games_won || 0,
      icon: <Trophy size={22} />,
      color: 'var(--accent-emerald)',
      bg: 'rgba(16, 185, 129, 0.15)',
    },
    {
      label: 'Total Points',
      value: user?.total_points || 0,
      icon: <Star size={22} />,
      color: 'var(--accent-violet)',
      bg: 'rgba(139, 92, 246, 0.15)',
    },
    {
      label: 'Win Rate',
      value: user?.games_played
        ? `${Math.round((user.games_won / user.games_played) * 100)}%`
        : '—',
      icon: <Target size={22} />,
      color: 'var(--accent-cyan)',
      bg: 'rgba(6, 182, 212, 0.15)',
    },
  ];

  const quickActions = [
    { label: 'Group Chat', icon: <MessageSquare size={20} />, path: '/chat', color: 'var(--accent-blue)' },
    { label: 'Private Chat', icon: <Mail size={20} />, path: '/private-chat', color: 'var(--accent-cyan)' },
    { label: 'Gaming Arena', icon: <Swords size={20} />, path: '/arena', color: 'var(--accent-violet)' },
    { label: 'Multiplayer', icon: <Users size={20} />, path: '/multiplayer', color: 'var(--accent-cyan)' },
    { label: 'Leaderboard', icon: <Trophy size={20} />, path: '/leaderboard', color: 'var(--accent-emerald)' },
    { label: 'Photo Gallery', icon: <Image size={20} />, path: '/gallery', color: 'var(--accent-amber)' },
    ...(isAdmin
      ? [{ label: 'Admin Panel', icon: <Shield size={20} />, path: '/admin', color: 'var(--accent-red)' }]
      : []),
  ];

  return (
    <motion.div className="home-page" {...fadeIn}>
      {/* Welcome */}
      <div className="home-welcome">
        <div className="home-welcome-row">
          <Avatar user={user} size="xl" />
          <div className="home-welcome-text">
            <h1>
              Welcome back, <span className="text-gradient">{user?.display_name || user?.username}</span>
            </h1>
            <p>Your private digital headquarters awaits.</p>
            <div className="home-tagline">
              <Zap size={12} />
              Not Everyone Belongs Here
            </div>
          </div>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="home-grid">
        {stats.map((stat, i) => (
          <motion.div
            key={stat.label}
            className="card stat-card"
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.08 }}
          >
            <div className="stat-card-content">
              <div className="stat-card-info">
                <h3>{stat.label}</h3>
                <div className="stat-value" style={{ color: stat.color }}>
                  {stat.value}
                </div>
              </div>
              <div className="stat-card-icon" style={{ background: stat.bg, color: stat.color }}>
                {stat.icon}
              </div>
            </div>
          </motion.div>
        ))}
      </div>

      {/* Quick Actions */}
      <div className="home-section">
        <div className="home-section-header">
          <h2 className="home-section-title">
            <Zap size={18} />
            Quick Access
          </h2>
        </div>
        <div className="quick-actions">
          {quickActions.map((action) => (
            <motion.button
              key={action.path}
              className="quick-action-btn"
              onClick={() => navigate(action.path)}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
            >
              <div style={{ color: action.color }}>{action.icon}</div>
              <span>{action.label}</span>
            </motion.button>
          ))}
        </div>
      </div>

      {/* Recent Group Transmissions */}
      <div className="home-section">
        <div className="home-section-header">
          <h2 className="home-section-title">
            <MessageSquare size={18} />
            Recent Transmissions
          </h2>
          <button
            className="btn btn-sm btn-ghost"
            onClick={() => navigate('/chat')}
          >
            Open Group Chat →
          </button>
        </div>
        <div className="card">
          {recentMessages.length === 0 ? (
            <div className="empty-state" style={{ padding: 'var(--space-8)' }}>
              <Zap size={32} />
              <h3>Your Command Center</h3>
              <p>Recent group messages and syndicate activity will appear here as you use the platform.</p>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              {recentMessages.map((msg) => (
                <div
                  key={msg.id}
                  onClick={() => navigate('/chat')}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 'var(--space-3)',
                    padding: 'var(--space-2) var(--space-3)',
                    borderRadius: 'var(--radius-md)',
                    background: 'var(--bg-secondary)',
                    border: '1px solid var(--border-secondary)',
                    cursor: 'pointer',
                  }}
                >
                  <Avatar user={msg.sender} size="sm" />
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', gap: 'var(--space-2)' }}>
                      <span style={{ fontWeight: 600, fontSize: 'var(--text-sm)' }}>
                        {msg.sender?.display_name || msg.sender?.username}
                      </span>
                      <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
                        {new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                      </span>
                    </div>
                    <div
                      style={{
                        fontSize: 'var(--text-xs)',
                        color: 'var(--text-secondary)',
                        overflow: 'hidden',
                        textOverflow: 'ellipsis',
                        whiteSpace: 'nowrap',
                      }}
                    >
                      {msg.content || (msg.image_url ? '📷 Shared an image' : '')}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
      {/* Recently Shared Photos */}
      <div className="home-section">
        <div className="home-section-header">
          <h2 className="home-section-title">
            <Image size={18} />
            Recently Shared Photos
          </h2>
          <button
            className="btn btn-sm btn-ghost"
            onClick={() => navigate('/gallery')}
          >
            Open Gallery →
          </button>
        </div>
        <div className="card">
          {recentPhotos.length === 0 ? (
            <div className="empty-state" style={{ padding: 'var(--space-6)' }}>
              <Image size={28} />
              <h3>No Shared Photos Yet</h3>
              <p>Upload snapshots in the Private Photo Gallery to share memories with the inner circle.</p>
            </div>
          ) : (
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))',
                gap: 'var(--space-3)',
              }}
            >
              {recentPhotos.map((photo, idx) => (
                <div
                  key={photo.id}
                  onClick={() => setLightboxIndex(idx)}
                  style={{
                    borderRadius: 'var(--radius-md)',
                    overflow: 'hidden',
                    border: '1px solid var(--border-secondary)',
                    background: 'var(--bg-secondary)',
                    cursor: 'pointer',
                  }}
                >
                  <div style={{ aspectRatio: '4 / 3', overflow: 'hidden', background: 'var(--bg-primary)' }}>
                    <img
                      src={photo.image_url}
                      alt={photo.caption || 'Shared photo'}
                      style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }}
                      loading="lazy"
                    />
                  </div>
                  <div style={{ padding: '6px 8px', fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                    {photo.caption || `by ${photo.uploader?.display_name || photo.uploader?.username}`}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <GalleryLightbox
        photo={lightboxIndex >= 0 ? recentPhotos[lightboxIndex] : null}
        hasPrev={lightboxIndex > 0}
        hasNext={lightboxIndex >= 0 && lightboxIndex < recentPhotos.length - 1}
        onPrev={() => setLightboxIndex((i) => Math.max(0, i - 1))}
        onNext={() => setLightboxIndex((i) => Math.min(recentPhotos.length - 1, i + 1))}
        onClose={() => setLightboxIndex(-1)}
      />
    </motion.div>
  );
}
