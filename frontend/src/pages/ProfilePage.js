/**
 * GOD'S ASSYLUM — User Profile Page
 * Supports viewing own profile (editable) and other members' profiles (read-only).
 */
import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Trophy,
  Swords,
  Clock,
  Calendar,
  Camera,
  Edit2,
  Check,
  X,
  Target,
  Zap,
  Award,
  History,
  Image as ImageIcon,
  Flame,
  Mail,
  Code2,
  ExternalLink,
  Bug,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { usersAPI, chatAPI, arenaAPI, galleryAPI, codeBattleAPI, codeGolfAPI, bugHunterAPI } from '../services/api';
import Avatar from '../components/Avatar';
import LoadingSpinner from '../components/LoadingSpinner';
import GalleryLightbox from '../components/gallery/GalleryLightbox';
import '../styles/profile.css';
import '../styles/gallery.css';

export default function ProfilePage() {
  const { username } = useParams();
  const { user: currentUser, refreshUser } = useAuth();
  const { success, error: showError } = useToast();
  const navigate = useNavigate();

  const fileInputRef = useRef(null);

  // Determine whether this is viewing self
  const isOwnProfile = !username || username.toLowerCase() === currentUser?.username?.toLowerCase();

  const [profileData, setProfileData] = useState(isOwnProfile ? currentUser : null);
  const [loading, setLoading] = useState(!isOwnProfile);
  const [activeTab, setActiveTab] = useState('overview');

  // Edit states for own profile
  const [editingBio, setEditingBio] = useState(false);
  const [bioText, setBioText] = useState(currentUser?.bio || '');
  const [editingName, setEditingName] = useState(false);
  const [displayNameText, setDisplayNameText] = useState(currentUser?.display_name || '');
  const [updating, setUpdating] = useState(false);
  const [avatarUploading, setAvatarUploading] = useState(false);
  const [matchHistory, setMatchHistory] = useState([]);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [userPhotos, setUserPhotos] = useState([]);
  const [loadingPhotos, setLoadingPhotos] = useState(false);
  const [lightboxIndex, setLightboxIndex] = useState(-1);
  const [codeStats, setCodeStats] = useState(null);
  const [golfStats, setGolfStats] = useState(null);
  const [bugStats, setBugStats] = useState(null);
  const [lcInput, setLcInput] = useState('');
  const [savingLc, setSavingLc] = useState(false);

  // Fetch target user if not own profile
  const loadProfile = useCallback(async () => {
    if (isOwnProfile) {
      setProfileData(currentUser);
      setBioText(currentUser?.bio || '');
      setDisplayNameText(currentUser?.display_name || '');
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      const data = await usersAPI.getUserProfile(username);
      setProfileData(data);
    } catch (err) {
      showError(err.message || 'Failed to load profile.');
      navigate('/');
    } finally {
      setLoading(false);
    }
  }, [username, isOwnProfile, currentUser, showError, navigate]);

  useEffect(() => {
    loadProfile();
  }, [loadProfile]);

  useEffect(() => {
    const targetUsername = isOwnProfile ? currentUser?.username : username;
    if (!targetUsername) return undefined;
    let active = true;
    codeBattleAPI
      .getMemberProfile(targetUsername)
      .then((res) => {
        if (active) {
          setCodeStats(res);
          setLcInput(res?.leetcode_username || '');
        }
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [isOwnProfile, currentUser?.username, username]);

  useEffect(() => {
    const targetId = isOwnProfile ? currentUser?.id : profileData?.id;
    if (!targetId) return undefined;
    let active = true;
    codeGolfAPI
      .getUserStats(targetId)
      .then((res) => {
        if (active) setGolfStats(res);
      })
      .catch(() => {});
    bugHunterAPI
      .getUserStats(targetId)
      .then((res) => {
        if (active) setBugStats(res);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [isOwnProfile, currentUser?.id, profileData?.id]);

  useEffect(() => {
    const targetUsername = isOwnProfile ? currentUser?.username : username;
    if (activeTab !== 'history' || !targetUsername) return undefined;
    let active = true;
    setLoadingHistory(true);
    arenaAPI
      .getUserHistory(targetUsername)
      .then((list) => {
        if (active) setMatchHistory(list || []);
      })
      .catch(() => {
        if (active) setMatchHistory([]);
      })
      .finally(() => {
        if (active) setLoadingHistory(false);
      });
    return () => {
      active = false;
    };
  }, [activeTab, isOwnProfile, currentUser?.username, username]);

  useEffect(() => {
    const targetUsername = isOwnProfile ? currentUser?.username : username;
    if (activeTab !== 'gallery' || !targetUsername) return undefined;
    let active = true;
    setLoadingPhotos(true);
    galleryAPI
      .listPhotos({ username: targetUsername, limit: 24 })
      .then((res) => {
        if (active) setUserPhotos(res?.photos || []);
      })
      .catch(() => {
        if (active) setUserPhotos([]);
      })
      .finally(() => {
        if (active) setLoadingPhotos(false);
      });
    return () => {
      active = false;
    };
  }, [activeTab, isOwnProfile, currentUser?.username, username]);

  // Handle avatar upload
  const handleAvatarChange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (file.size > 5 * 1024 * 1024) {
      showError('Avatar must be under 5 MB.');
      return;
    }

    const allowedTypes = ['image/jpeg', 'image/png', 'image/webp', 'image/gif'];
    if (!allowedTypes.includes(file.type)) {
      showError('Only JPEG, PNG, WebP, or GIF images are allowed.');
      return;
    }

    try {
      setAvatarUploading(true);
      await usersAPI.uploadAvatar(file);
      await refreshUser();
      success('Avatar updated successfully.');
    } catch (err) {
      showError(err.message || 'Avatar upload failed.');
    } finally {
      setAvatarUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  // Handle saving profile changes
  const handleSaveProfile = async () => {
    try {
      setUpdating(true);
      const updated = await usersAPI.updateMyProfile({
        display_name: displayNameText.trim() || undefined,
        bio: bioText,
      });
      setProfileData((prev) => ({
        ...prev,
        display_name: updated.display_name,
        bio: updated.bio,
      }));
      setEditingBio(false);
      setEditingName(false);
      await refreshUser();
      success('Profile updated.');
    } catch (err) {
      showError(err.message || 'Failed to update profile.');
    } finally {
      setUpdating(false);
    }
  };

  if (loading) {
    return <LoadingSpinner text="Retrieving dossier..." />;
  }

  const p = profileData || currentUser;
  const gamesPlayed = p?.games_played || 0;
  const gamesWon = p?.games_won || 0;
  const gamesLost = p?.games_lost || 0;
  const totalPoints = p?.total_points || 0;
  const winRate = gamesPlayed > 0 ? Math.round((gamesWon / gamesPlayed) * 100) : 0;

  // Format platform time (seconds -> hours & mins)
  const platformSeconds = p?.platform_time_seconds || 0;
  const hours = Math.floor(platformSeconds / 3600);
  const minutes = Math.floor((platformSeconds % 3600) / 60);
  const formattedTime = hours > 0 ? `${hours}h ${minutes}m` : `${minutes}m`;

  const memberSince = p?.created_at
    ? new Date(p.created_at).toLocaleDateString(undefined, {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
      })
    : 'Unknown';

  // Dynamic achievements computation
  const achievements = [
    {
      id: 'initiate',
      title: 'Inner Circle Initiate',
      desc: 'Officially accepted into God’s Assylum.',
      icon: '🛡️',
      unlocked: true,
    },
    {
      id: 'first_blood',
      title: 'First Blood',
      desc: 'Win your first multiplayer or arena duel.',
      icon: '⚔️',
      unlocked: gamesWon >= 1,
    },
    {
      id: 'veteran',
      title: 'Arena Veteran',
      desc: 'Participate in 10 or more competitive games.',
      icon: '🔥',
      unlocked: gamesPlayed >= 10,
    },
    {
      id: 'centurion',
      title: 'Centurion',
      desc: 'Accumulate over 100 reputation points.',
      icon: '💎',
      unlocked: totalPoints >= 100,
    },
    {
      id: 'sharpshooter',
      title: 'Dominator',
      desc: 'Win 5 or more games against peers.',
      icon: '👑',
      unlocked: gamesWon >= 5,
    },
    {
      id: 'dedication',
      title: 'Command Vigil',
      desc: 'Log over 1 hour of active authenticated presence.',
      icon: '⏳',
      unlocked: platformSeconds >= 3600,
    },
  ];

  return (
    <motion.div
      className="profile-page"
      initial={{ opacity: 0, y: 15 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
    >
      {/* Banner */}
      <div className="profile-banner" />

      {/* Header Card */}
      <div className="profile-header-card">
        <div className="profile-header-content">
          <div className="profile-avatar-wrapper">
            <Avatar user={p} size="xl" />
            {isOwnProfile && (
              <>
                <input
                  type="file"
                  ref={fileInputRef}
                  style={{ display: 'none' }}
                  accept="image/jpeg,image/png,image/webp,image/gif"
                  onChange={handleAvatarChange}
                />
                <button
                  className="profile-avatar-upload-btn"
                  onClick={() => fileInputRef.current?.click()}
                  title="Change Avatar"
                  disabled={avatarUploading}
                >
                  {avatarUploading ? (
                    <span className="spinner spinner-sm" style={{ borderTopColor: 'white' }} />
                  ) : (
                    <Camera size={16} />
                  )}
                </button>
              </>
            )}
          </div>

          <div className="profile-user-details">
            <div className="profile-name-row">
              {editingName ? (
                <div style={{ display: 'flex', gap: 'var(--space-2)', alignItems: 'center' }}>
                  <input
                    type="text"
                    className="form-input"
                    value={displayNameText}
                    onChange={(e) => setDisplayNameText(e.target.value)}
                    maxLength={64}
                    style={{ width: 240 }}
                    autoFocus
                  />
                  <button
                    className="btn btn-sm btn-primary"
                    onClick={handleSaveProfile}
                    disabled={updating}
                  >
                    <Check size={14} />
                  </button>
                  <button
                    className="btn btn-sm btn-secondary"
                    onClick={() => {
                      setEditingName(false);
                      setDisplayNameText(p.display_name);
                    }}
                  >
                    <X size={14} />
                  </button>
                </div>
              ) : (
                <>
                  <h1 className="profile-display-name">{p?.display_name || p?.username}</h1>
                  {isOwnProfile && (
                    <button
                      className="btn-icon"
                      onClick={() => setEditingName(true)}
                      title="Edit display name"
                      style={{ opacity: 0.6 }}
                    >
                      <Edit2 size={15} />
                    </button>
                  )}
                </>
              )}

              <span className="profile-username">@{p?.username}</span>

              <span className={`badge ${p?.role === 'admin' ? 'badge-red' : 'badge-blue'}`}>
                {p?.role === 'admin' ? 'Administrator' : 'Inner Circle'}
              </span>

              {!isOwnProfile && p?.id && (
                <button
                  type="button"
                  className="btn btn-sm btn-primary"
                  style={{ marginLeft: 'auto' }}
                  onClick={async () => {
                    try {
                      const conv = await chatAPI.startConversation(p.id);
                      navigate(`/private-chat/${conv.id}`);
                    } catch (err) {
                      showError(err.message || 'Could not open private chat.');
                    }
                  }}
                >
                  <Mail size={14} /> Message
                </button>
              )}
            </div>

            <div className="profile-meta-row">
              <div className="profile-meta-item">
                <Calendar size={13} style={{ color: 'var(--text-muted)' }} />
                <span>Member since {memberSince}</span>
              </div>
              <div className="profile-meta-item">
                <Clock size={13} style={{ color: 'var(--text-muted)' }} />
                <span>Active Duty: {formattedTime}</span>
              </div>
            </div>
          </div>
        </div>

        {/* Bio Section */}
        <div className="profile-bio-box">
          {editingBio ? (
            <div className="profile-bio-edit">
              <textarea
                className="profile-bio-textarea"
                placeholder="Share your personal frequency or motto..."
                value={bioText}
                onChange={(e) => setBioText(e.target.value)}
                maxLength={1000}
                autoFocus
              />
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span className="form-hint">{bioText.length}/1000 characters</span>
                <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
                  <button
                    className="btn btn-sm btn-secondary"
                    onClick={() => {
                      setEditingBio(false);
                      setBioText(p.bio || '');
                    }}
                  >
                    Cancel
                  </button>
                  <button
                    className="btn btn-sm btn-primary"
                    onClick={handleSaveProfile}
                    disabled={updating}
                  >
                    Save Biography
                  </button>
                </div>
              </div>
            </div>
          ) : (
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
              <p className="profile-bio-text">
                {p?.bio || (
                  <span style={{ color: 'var(--text-muted)', fontStyle: 'italic' }}>
                    {isOwnProfile
                      ? 'No biography recorded. Transmit your dossier to the syndicate.'
                      : 'This agent has kept their biography classified.'}
                  </span>
                )}
              </p>
              {isOwnProfile && (
                <button
                  className="btn btn-sm btn-ghost"
                  onClick={() => setEditingBio(true)}
                  style={{ gap: 'var(--space-1)' }}
                >
                  <Edit2 size={13} /> {p?.bio ? 'Edit' : 'Add Bio'}
                </button>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="profile-tabs">
        <button
          className={`profile-tab ${activeTab === 'overview' ? 'active' : ''}`}
          onClick={() => setActiveTab('overview')}
        >
          <Zap size={16} /> Overview & Statistics
        </button>
        <button
          className={`profile-tab ${activeTab === 'achievements' ? 'active' : ''}`}
          onClick={() => setActiveTab('achievements')}
        >
          <Award size={16} /> Achievements ({achievements.filter((a) => a.unlocked).length})
        </button>
        <button
          className={`profile-tab ${activeTab === 'history' ? 'active' : ''}`}
          onClick={() => setActiveTab('history')}
        >
          <History size={16} /> Match History
        </button>
        <button
          className={`profile-tab ${activeTab === 'gallery' ? 'active' : ''}`}
          onClick={() => setActiveTab('gallery')}
        >
          <ImageIcon size={16} /> Personal Vault
        </button>
      </div>

      {/* Tab Panels */}
      <AnimatePresence mode="wait">
        <motion.div
          key={activeTab}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.2 }}
        >
          {/* ── Overview ── */}
          {activeTab === 'overview' && (
            <div>
              {/* Stats Grid */}
              <div className="profile-stats-grid">
                <div className="profile-stat-card">
                  <div className="profile-stat-icon" style={{ background: 'rgba(139, 92, 246, 0.15)', color: 'var(--accent-violet)' }}>
                    <Zap size={20} />
                  </div>
                  <div>
                    <div className="profile-stat-value">{totalPoints}</div>
                    <div className="profile-stat-label">Total Points</div>
                  </div>
                </div>

                <div className="profile-stat-card">
                  <div className="profile-stat-icon" style={{ background: 'rgba(59, 130, 246, 0.15)', color: 'var(--accent-blue)' }}>
                    <Swords size={20} />
                  </div>
                  <div>
                    <div className="profile-stat-value">{gamesPlayed}</div>
                    <div className="profile-stat-label">Games Played</div>
                  </div>
                </div>

                <div className="profile-stat-card">
                  <div className="profile-stat-icon" style={{ background: 'rgba(16, 185, 129, 0.15)', color: 'var(--accent-emerald)' }}>
                    <Trophy size={20} />
                  </div>
                  <div>
                    <div className="profile-stat-value">{gamesWon}</div>
                    <div className="profile-stat-label">Victories</div>
                  </div>
                </div>

                <div className="profile-stat-card">
                  <div className="profile-stat-icon" style={{ background: 'rgba(239, 68, 68, 0.15)', color: 'var(--accent-red)' }}>
                    <Flame size={20} />
                  </div>
                  <div>
                    <div className="profile-stat-value">{gamesLost}</div>
                    <div className="profile-stat-label">Defeats</div>
                  </div>
                </div>

                <div className="profile-stat-card">
                  <div className="profile-stat-icon" style={{ background: 'rgba(6, 182, 212, 0.15)', color: 'var(--accent-cyan)' }}>
                    <Target size={20} />
                  </div>
                  <div>
                    <div className="profile-stat-value">{winRate}%</div>
                    <div className="profile-stat-label">Win Rate</div>
                  </div>
                </div>
              </div>

              {/* Code Battle & Public LeetCode Profile */}
              {codeStats && (
                <div className="card" style={{ marginBottom: 'var(--space-6)' }}>
                  <div className="card-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
                    <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <Code2 size={18} style={{ color: 'var(--accent-cyan)' }} />
                      Code Battle &amp; LeetCode Profile
                    </h3>
                    {codeStats.leetcode_profile_url && (
                      <a
                        href={codeStats.leetcode_profile_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="btn btn-sm btn-secondary"
                      >
                        <ExternalLink size={13} /> LeetCode: {codeStats.leetcode_username}
                      </a>
                    )}
                  </div>

                  <div className="profile-stats-grid" style={{ marginTop: 'var(--space-3)' }}>
                    <div className="profile-stat-card">
                      <div className="profile-stat-value" style={{ color: 'var(--accent-cyan)' }}>{codeStats.coding_rating}</div>
                      <div className="profile-stat-label">Coding Rating</div>
                    </div>
                    <div className="profile-stat-card">
                      <div className="profile-stat-value">{codeStats.total_battles}</div>
                      <div className="profile-stat-label">Battles ({codeStats.wins}W / {codeStats.losses}L / {codeStats.draws}D)</div>
                    </div>
                    <div className="profile-stat-card">
                      <div className="profile-stat-value">{codeStats.win_rate}%</div>
                      <div className="profile-stat-label">Battle Win Rate</div>
                    </div>
                    <div className="profile-stat-card">
                      <div className="profile-stat-value" style={{ textTransform: 'capitalize' }}>{codeStats.favourite_language}</div>
                      <div className="profile-stat-label">Favourite Language</div>
                    </div>
                  </div>

                  {codeStats.leetcode_public?.available && (
                    <div style={{ marginTop: 'var(--space-3)', fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', display: 'flex', gap: 'var(--space-3)', flexWrap: 'wrap' }}>
                      <span>LeetCode Public Solved: <strong>{codeStats.leetcode_public.solved_total}</strong></span>
                      <span>Easy: {codeStats.leetcode_public.solved_easy}</span>
                      <span>Medium: {codeStats.leetcode_public.solved_medium}</span>
                      <span>Hard: {codeStats.leetcode_public.solved_hard}</span>
                    </div>
                  )}

                  {isOwnProfile && (
                    <form
                      style={{ display: 'flex', gap: 'var(--space-2)', marginTop: 'var(--space-4)', flexWrap: 'wrap', alignItems: 'center' }}
                      onSubmit={async (e) => {
                        e.preventDefault();
                        setSavingLc(true);
                        try {
                          const updated = await codeBattleAPI.updateLeetCodeProfile({ leetcodeUsername: lcInput });
                          setCodeStats((prev) => ({ ...prev, ...updated }));
                          success('LeetCode public username updated.');
                        } catch (err) {
                          showError(err.message || 'Failed to update LeetCode username.');
                        } finally {
                          setSavingLc(false);
                        }
                      }}
                    >
                      <input
                        type="text"
                        className="form-input"
                        style={{ maxWidth: 260 }}
                        placeholder="Public LeetCode username (no password)"
                        value={lcInput}
                        onChange={(e) => setLcInput(e.target.value)}
                        maxLength={64}
                      />
                      <button type="submit" className="btn btn-sm btn-primary" disabled={savingLc}>
                        {savingLc ? 'Saving...' : 'Connect Public LeetCode'}
                      </button>
                    </form>
                  )}
                </div>
              )}

              {golfStats && (
                <div className="card" style={{ marginBottom: 'var(--space-6)' }}>
                  <div className="card-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
                    <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <Zap size={18} style={{ color: 'var(--accent-violet, #8b5cf6)' }} />
                      Code Golf Statistics
                    </h3>
                    <span className="badge badge-purple">
                      Favourite: {golfStats.favourite_language || '—'}
                    </span>
                  </div>

                  <div className="profile-stats-grid" style={{ marginTop: 'var(--space-3)' }}>
                    <div className="profile-stat-card">
                      <div className="profile-stat-value">{golfStats.total_matches}</div>
                      <div className="profile-stat-label">
                        Matches ({golfStats.wins}W / {golfStats.losses}L / {golfStats.draws}D)
                      </div>
                    </div>
                    <div className="profile-stat-card">
                      <div className="profile-stat-value">{golfStats.win_rate}%</div>
                      <div className="profile-stat-label">Golf Win Rate</div>
                    </div>
                    <div className="profile-stat-card">
                      <div className="profile-stat-value" style={{ color: '#a78bfa' }}>
                        {golfStats.shortest_accepted_chars !== null
                          ? `${golfStats.shortest_accepted_chars} ch`
                          : '—'}
                      </div>
                      <div className="profile-stat-label">Shortest Accepted</div>
                    </div>
                    <div className="profile-stat-card">
                      <div className="profile-stat-value">
                        {golfStats.avg_code_length !== null
                          ? `${golfStats.avg_code_length} ch`
                          : '—'}
                      </div>
                      <div className="profile-stat-label">Average Code Length</div>
                    </div>
                  </div>
                </div>
              )}

              {bugStats && (
                <div className="card" style={{ marginBottom: 'var(--space-6)' }}>
                  <div className="card-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
                    <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <Bug size={18} style={{ color: '#34d399' }} />
                      Bug Hunter Statistics
                    </h3>
                    <span className="badge badge-green">
                      Best Category: {bugStats.best_category || '—'}
                    </span>
                  </div>

                  <div className="profile-stats-grid" style={{ marginTop: 'var(--space-3)' }}>
                    <div className="profile-stat-card">
                      <div className="profile-stat-value">{bugStats.total_games}</div>
                      <div className="profile-stat-label">
                        Total Games ({bugStats.total_wins}W / {bugStats.total_losses}L / {bugStats.draws}D)
                      </div>
                    </div>
                    <div className="profile-stat-card">
                      <div className="profile-stat-value">{bugStats.solo_completed}</div>
                      <div className="profile-stat-label">Solo Challenges Solved</div>
                    </div>
                    <div className="profile-stat-card">
                      <div className="profile-stat-value">{bugStats.accuracy}%</div>
                      <div className="profile-stat-label">Accuracy</div>
                    </div>
                    <div className="profile-stat-card">
                      <div className="profile-stat-value" style={{ color: '#34d399' }}>
                        {bugStats.highest_score} pts
                      </div>
                      <div className="profile-stat-label">
                        Highest Score · Avg {bugStats.avg_completion_seconds !== null ? `${bugStats.avg_completion_seconds}s` : '—'}
                      </div>
                    </div>
                  </div>

                  <div style={{ marginTop: 'var(--space-3)', fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', display: 'flex', gap: 'var(--space-3)', flexWrap: 'wrap' }}>
                    <span>Favourite Language: <strong>{bugStats.favourite_language || '—'}</strong></span>
                    <span>Daily Streak: <strong>{bugStats.daily_streak || 0}</strong></span>
                    <span>Blitz Best: <strong>{bugStats.blitz_best_score || 0} pts</strong></span>
                    <span>Boss Clears: <strong>{bugStats.boss_completions || 0}</strong></span>
                  </div>

                  {bugStats.achievements?.length > 0 && (
                    <div style={{ display: 'flex', gap: '0.45rem', flexWrap: 'wrap', marginTop: 'var(--space-3)' }}>
                      {bugStats.achievements.map((a) => (
                        <span key={a} className="badge badge-amber">{a}</span>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* Achievements Highlight */}
              <div className="card" style={{ marginBottom: 'var(--space-6)' }}>
                <div className="card-header">
                  <h3 className="card-title">Unlocked Accolades</h3>
                  <button
                    className="btn btn-sm btn-ghost"
                    onClick={() => setActiveTab('achievements')}
                  >
                    View All →
                  </button>
                </div>
                <div className="achievements-grid">
                  {achievements
                    .filter((a) => a.unlocked)
                    .slice(0, 3)
                    .map((a) => (
                      <div key={a.id} className="achievement-card unlocked">
                        <div className="achievement-icon">{a.icon}</div>
                        <div>
                          <div className="achievement-title">{a.title}</div>
                          <div className="achievement-desc">{a.desc}</div>
                        </div>
                      </div>
                    ))}
                </div>
              </div>
            </div>
          )}

          {/* ── Achievements ── */}
          {activeTab === 'achievements' && (
            <div className="card">
              <div className="card-header">
                <div>
                  <h3 className="card-title">Syndicate Accolades</h3>
                  <p className="card-subtitle">Badges recognized across the entire Inner Circle.</p>
                </div>
              </div>
              <div className="achievements-grid">
                {achievements.map((a) => (
                  <div
                    key={a.id}
                    className={`achievement-card ${a.unlocked ? 'unlocked' : 'locked'}`}
                  >
                    <div className="achievement-icon">{a.icon}</div>
                    <div style={{ flex: 1 }}>
                      <div className="achievement-title" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                        <span>{a.title}</span>
                        {a.unlocked && <span className="badge badge-green">Unlocked</span>}
                      </div>
                      <div className="achievement-desc">{a.desc}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* ── Match History ── */}
          {activeTab === 'history' && (
            <div className="card">
              <div className="card-header">
                <div>
                  <h3 className="card-title">Combat Records</h3>
                  <p className="card-subtitle">Verified multiplayer and 1v1 battle outcomes.</p>
                </div>
                {isOwnProfile && (
                  <button
                    type="button"
                    className="btn btn-sm btn-primary"
                    onClick={() => navigate('/arena')}
                  >
                    <Swords size={14} /> Open Arena
                  </button>
                )}
              </div>
              {loadingHistory ? (
                <LoadingSpinner text="Loading match records..." />
              ) : matchHistory.length === 0 ? (
                <div className="empty-state" style={{ padding: 'var(--space-8)' }}>
                  <Swords size={32} />
                  <h3>No Matches Recorded Yet</h3>
                  <p>Enter the Gaming Arena or Multiplayer Zone to forge your legacy in God's Assylum.</p>
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
                  {matchHistory.map((m) => {
                    const opp = m.player_x_id === p?.id ? m.player_o : m.player_x;
                    const outcome = m.is_draw
                      ? 'Draw'
                      : m.winner_id === p?.id
                      ? 'Victory'
                      : 'Defeat';
                    const badgeClass = m.is_draw
                      ? 'badge-blue'
                      : m.winner_id === p?.id
                      ? 'badge-green'
                      : 'badge-red';
                    return (
                      <div
                        key={m.id}
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          gap: 'var(--space-3)',
                          padding: 'var(--space-3)',
                          borderRadius: 'var(--radius-md)',
                          background: 'var(--bg-secondary)',
                          border: '1px solid var(--border-secondary)',
                        }}
                      >
                        <Avatar user={opp} size="sm" />
                        <div style={{ flex: 1, minWidth: 0 }}>
                          <div style={{ fontWeight: 600, fontSize: 'var(--text-sm)' }}>
                            {(m.game_type || 'tic_tac_toe').replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())} vs {opp?.display_name || opp?.username}
                          </div>
                          <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
                            {m.ended_at ? new Date(m.ended_at).toLocaleString() : ''} · {m.moves_count} moves
                          </div>
                        </div>
                        <span className={`badge ${badgeClass}`}>{outcome}</span>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          )}

          {/* ── Personal Vault ── */}
          {activeTab === 'gallery' && (
            <div className="card">
              <div
                className="card-header"
                style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 'var(--space-3)', flexWrap: 'wrap' }}
              >
                <div>
                  <h3 className="card-title">Personal Media Vault</h3>
                  <p className="card-subtitle">Private snapshots uploaded by {profileData?.display_name || profileData?.username}.</p>
                </div>
                <button
                  type="button"
                  className="btn btn-sm btn-primary"
                  onClick={() => navigate('/gallery')}
                >
                  Open Full Gallery
                </button>
              </div>
              {loadingPhotos ? (
                <div style={{ display: 'flex', justifyContent: 'center', padding: 'var(--space-8)' }}>
                  <LoadingSpinner />
                </div>
              ) : userPhotos.length === 0 ? (
                <div className="empty-state" style={{ padding: 'var(--space-8)' }}>
                  <ImageIcon size={32} />
                  <h3>No Photos Yet</h3>
                  <p>
                    {isOwnProfile
                      ? 'Upload snapshots in the Private Photo Gallery to showcase them here.'
                      : 'This member has not shared any photos yet.'}
                  </p>
                </div>
              ) : (
                <div className="gallery-grid" style={{ marginTop: 'var(--space-3)' }}>
                  {userPhotos.map((photo, idx) => (
                    <div key={photo.id} className="gallery-card">
                      <div className="gallery-card-media" onClick={() => setLightboxIndex(idx)}>
                        <img src={photo.image_url} alt={photo.caption || 'User photo'} loading="lazy" />
                      </div>
                      <div className="gallery-card-body">
                        <p className={`gallery-card-caption ${photo.caption ? '' : 'empty'}`}>
                          {photo.caption || 'No caption'}
                        </p>
                        <div className="gallery-card-footer">
                          <span className="gallery-upload-date">
                            {new Date(photo.created_at).toLocaleDateString()}
                          </span>
                          {photo.can_delete && (
                            <button
                              type="button"
                              className="btn btn-sm btn-ghost"
                              style={{ color: 'var(--accent-red)', padding: '2px 6px' }}
                              onClick={async () => {
                                try {
                                  await galleryAPI.deletePhoto(photo.id);
                                  setUserPhotos((prev) => prev.filter((p) => p.id !== photo.id));
                                  setLightboxIndex(-1);
                                  success('Photo deleted.');
                                } catch (err) {
                                  showError(err.message || 'Failed to delete photo.');
                                }
                              }}
                            >
                              Delete
                            </button>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
              <GalleryLightbox
                photo={lightboxIndex >= 0 ? userPhotos[lightboxIndex] : null}
                hasPrev={lightboxIndex > 0}
                hasNext={lightboxIndex >= 0 && lightboxIndex < userPhotos.length - 1}
                onPrev={() => setLightboxIndex((i) => Math.max(0, i - 1))}
                onNext={() => setLightboxIndex((i) => Math.min(userPhotos.length - 1, i + 1))}
                onClose={() => setLightboxIndex(-1)}
                onDelete={async (photoId) => {
                  try {
                    await galleryAPI.deletePhoto(photoId);
                    setUserPhotos((prev) => prev.filter((p) => p.id !== photoId));
                    setLightboxIndex(-1);
                    success('Photo deleted.');
                  } catch (err) {
                    showError(err.message || 'Failed to delete photo.');
                  }
                }}
              />
            </div>
          )}
        </motion.div>
      </AnimatePresence>
    </motion.div>
  );
}
