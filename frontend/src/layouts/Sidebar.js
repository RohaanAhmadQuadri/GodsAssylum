/**
 * GOD'S ASSYLUM — Sidebar Navigation
 */
import React, { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Home,
  MessageSquare,
  Mail,
  Swords,
  Users,
  Trophy,
  History,
  BookOpen,
  Image,
  User,
  Settings,
  Shield,
  LogOut,
  Menu,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useNotifications } from '../context/NotificationContext';
import Avatar from '../components/Avatar';
import Logo from '../components/Logo';
import '../styles/sidebar.css';

const navItems = [
  { label: 'Home', icon: Home, path: '/' },
  { label: 'Group Chat', icon: MessageSquare, path: '/chat' },
  { label: 'Private Chat', icon: Mail, path: '/private-chat' },
  { label: 'Gaming Arena', icon: Swords, path: '/arena' },
  { label: 'Multiplayer Zone', icon: Users, path: '/multiplayer' },
  { label: 'Leaderboard', icon: Trophy, path: '/leaderboard' },
  { label: 'Game History', icon: History, path: '/history' },
  { label: 'Question Bank', icon: BookOpen, path: '/questions' },
  { label: 'Photo Gallery', icon: Image, path: '/gallery' },
];

const userItems = [
  { label: 'My Profile', icon: User, path: '/profile' },
  { label: 'Settings', icon: Settings, path: '/settings' },
];

export default function Sidebar() {
  const { user, isAdmin, logout } = useAuth();
  const { groupUnreadCount, totalDmUnread, pendingArenaCount, totalNotifications } = useNotifications();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const badgeByPath = {
    '/chat': groupUnreadCount,
    '/private-chat': totalDmUnread,
    '/arena': pendingArenaCount,
  };

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const closeMobile = () => setMobileOpen(false);

  return (
    <>
      {/* Mobile toggle */}
      <button className="mobile-toggle" onClick={() => setMobileOpen(true)}>
        <Menu size={20} />
        {totalNotifications > 0 && <span className="nav-notif-dot mobile" />}
      </button>

      {/* Mobile overlay */}
      <AnimatePresence>
        {mobileOpen && (
          <motion.div
            className="sidebar-overlay"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={closeMobile}
          />
        )}
      </AnimatePresence>

      {/* Sidebar */}
      <aside className={`sidebar ${mobileOpen ? 'open' : ''}`}>
        {/* Header */}
        <div className="sidebar-header">
          <NavLink to="/" className="sidebar-logo" onClick={closeMobile}>
            <Logo size={36} />
            <div className="sidebar-logo-text">
              <span className="sidebar-logo-title">God's Assylum</span>
              <span className="sidebar-logo-subtitle">The Inner Circle</span>
            </div>
          </NavLink>
          {mobileOpen && (
            <button className="btn-icon show-mobile-only" onClick={closeMobile} style={{ marginLeft: 'auto' }}>
              <X size={18} />
            </button>
          )}
        </div>

        {/* Navigation */}
        <nav className="sidebar-nav">
          <div className="sidebar-section">
            <div className="sidebar-section-label">Main</div>
            {navItems.map((item) => {
              const count = badgeByPath[item.path] || 0;
              return (
                <NavLink
                  key={item.path}
                  to={item.path}
                  end={item.path === '/'}
                  className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}
                  onClick={closeMobile}
                >
                  <item.icon />
                  <span style={{ flex: 1 }}>{item.label}</span>
                  {count > 0 && (
                    <span className="nav-notif-pill" aria-label={`${count} unread`}>
                      <span className="nav-notif-dot" />
                      {count > 99 ? '99+' : count}
                    </span>
                  )}
                </NavLink>
              );
            })}
          </div>

          <div className="sidebar-section">
            <div className="sidebar-section-label">Account</div>
            {userItems.map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}
                onClick={closeMobile}
              >
                <item.icon />
                <span>{item.label}</span>
              </NavLink>
            ))}
          </div>

          {isAdmin && (
            <div className="sidebar-section">
              <div className="sidebar-section-label">Admin</div>
              <NavLink
                to="/admin"
                className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}
                onClick={closeMobile}
              >
                <Shield />
                <span>Admin Panel</span>
              </NavLink>
            </div>
          )}
        </nav>

        {/* Footer / User */}
        <div className="sidebar-footer">
          <div className="sidebar-user" onClick={() => { navigate('/profile'); closeMobile(); }}>
            <Avatar user={user} size="sm" />
            <div className="sidebar-user-info">
              <div className="sidebar-user-name">{user?.display_name || user?.username}</div>
              <div className="sidebar-user-role">{user?.role}</div>
            </div>
          </div>
          <button className="sidebar-link" onClick={handleLogout} style={{ width: '100%', marginTop: 'var(--space-2)' }}>
            <LogOut />
            <span>Log Out</span>
          </button>
        </div>
      </aside>
    </>
  );
}
