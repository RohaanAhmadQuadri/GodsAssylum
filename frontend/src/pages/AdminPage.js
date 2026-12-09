/**
 * GOD'S ASSYLUM — Admin Dashboard Page
 */
import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Shield,
  Users,
  UserCheck,
  Clock,
  Link as LinkIcon,
  Copy,
  Trash2,
  CheckCircle,
  XCircle,
  FileText,
  Key,
  RefreshCw,
  AlertTriangle,
  Ban,
  PauseCircle,
  PlayCircle,
  Search,
  ExternalLink,
  X,
  Image as ImageIcon,
} from 'lucide-react';
import { adminAPI } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import Avatar from '../components/Avatar';
import LoadingSpinner from '../components/LoadingSpinner';
import GalleryLightbox from '../components/gallery/GalleryLightbox';
import '../styles/admin.css';
import '../styles/gallery.css';

function formatDate(dateStr) {
  if (!dateStr) return '—';
  return new Date(dateStr).toLocaleString();
}

export default function AdminPage() {
  const { user: currentUser } = useAuth();
  const navigate = useNavigate();
  const { success, error: showError } = useToast();
  const [activeTab, setActiveTab] = useState('pending');
  const [loading, setLoading] = useState(true);

  // Data
  const [pendingUsers, setPendingUsers] = useState([]);
  const [allUsers, setAllUsers] = useState([]);
  const [userSearch, setUserSearch] = useState('');
  const [busyUserId, setBusyUserId] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [stats, setStats] = useState(null);
  const [invitations, setInvitations] = useState([]);
  const [securityLogs, setSecurityLogs] = useState({ logs: [], total: 0 });
  const [sessions, setSessions] = useState([]);
  const [recoveryCodes, setRecoveryCodes] = useState(null);
  const [recoveryStatus, setRecoveryStatus] = useState(null);
  const [reauthPassword, setReauthPassword] = useState('');
  const [resetTokenModal, setResetTokenModal] = useState(null);
  const [logSearch, setLogSearch] = useState('');
  const [logSeverity, setLogSeverity] = useState('');
  const [logEventType, setLogEventType] = useState('');
  const [galleryPhotos, setGalleryPhotos] = useState([]);
  const [gallerySearch, setGallerySearch] = useState('');
  const [galleryLightboxIndex, setGalleryLightboxIndex] = useState(-1);

  // Invitation form
  const [inviteHours, setInviteHours] = useState(72);
  const [inviteLoading, setInviteLoading] = useState(false);

  const loadData = useCallback(async () => {
    try {
      setLoading(true);
      const [pending, statsData] = await Promise.all([
        adminAPI.getPendingUsers(),
        adminAPI.getStats(),
      ]);
      setPendingUsers(pending);
      setStats(statsData);
    } catch (err) {
      showError('Failed to load admin data.');
    } finally {
      setLoading(false);
    }
  }, [showError]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Load tab-specific data
  useEffect(() => {
    if (activeTab === 'members') {
      adminAPI.listUsers().then(setAllUsers).catch(() => {});
    } else if (activeTab === 'invitations') {
      adminAPI.listInvitations().then(setInvitations).catch(() => {});
    } else if (activeTab === 'logs') {
      adminAPI
        .getSecurityLogs({
          per_page: 50,
          search: logSearch.trim() || undefined,
          severity: logSeverity || undefined,
          event_type: logEventType || undefined,
        })
        .then(setSecurityLogs)
        .catch(() => {});
    } else if (activeTab === 'sessions') {
      adminAPI.listSessions().then(setSessions).catch(() => {});
    } else if (activeTab === 'recovery') {
      adminAPI.getRecoveryStatus().then(setRecoveryStatus).catch(() => {});
    } else if (activeTab === 'gallery') {
      adminAPI.getGalleryPhotos({ limit: 50 }).then((res) => setGalleryPhotos(res?.photos || [])).catch(() => {});
    }
  }, [activeTab, logSearch, logSeverity, logEventType]);

  const handleApprove = async (userId) => {
    try {
      await adminAPI.approveUser(userId);
      setPendingUsers((prev) => prev.filter((u) => u.id !== userId));
      success('User approved.');
      loadData();
    } catch (err) {
      showError(err.message);
    }
  };

  const handleReject = async (userId) => {
    if (!window.confirm('Are you sure you want to reject this user? This cannot be undone.')) return;
    try {
      await adminAPI.rejectUser(userId);
      setPendingUsers((prev) => prev.filter((u) => u.id !== userId));
      success('User rejected.');
      loadData();
    } catch (err) {
      showError(err.message);
    }
  };

  const handleMemberStatusAction = async (targetUser, action) => {
    try {
      setBusyUserId(targetUser.id);
      let updated;
      if (action === 'suspend') {
        updated = await adminAPI.suspendUser(targetUser.id);
        success(`Suspended @${targetUser.username}.`);
      } else if (action === 'unsuspend') {
        updated = await adminAPI.unsuspendUser(targetUser.id);
        success(`Unsuspended @${targetUser.username}.`);
      } else if (action === 'block') {
        updated = await adminAPI.blockUser(targetUser.id);
        success(`Blocked @${targetUser.username}.`);
      } else if (action === 'unblock') {
        updated = await adminAPI.unblockUser(targetUser.id);
        success(`Unblocked @${targetUser.username}.`);
      } else if (action === 'approve') {
        updated = await adminAPI.approveUser(targetUser.id);
        setPendingUsers((prev) => prev.filter((u) => u.id !== targetUser.id));
        success(`Approved @${targetUser.username}.`);
      }
      if (updated) {
        setAllUsers((prev) => prev.map((u) => (u.id === targetUser.id ? updated : u)));
      }
      loadData();
    } catch (err) {
      showError(err.message || 'Action failed.');
    } finally {
      setBusyUserId(null);
    }
  };

  const handleConfirmDeleteUser = async () => {
    if (!deleteTarget) return;
    try {
      setBusyUserId(deleteTarget.id);
      await adminAPI.deleteUser(deleteTarget.id);
      setAllUsers((prev) => prev.filter((u) => u.id !== deleteTarget.id));
      setPendingUsers((prev) => prev.filter((u) => u.id !== deleteTarget.id));
      success(`Deleted user profile @${deleteTarget.username}.`);
      setDeleteTarget(null);
      loadData();
    } catch (err) {
      showError(err.message || 'Failed to delete user profile.');
    } finally {
      setBusyUserId(null);
    }
  };

  const handleCreateInvitation = async (e) => {
    e.preventDefault();
    try {
      setInviteLoading(true);
      const inv = await adminAPI.createInvitation(inviteHours);
      setInvitations((prev) => [inv, ...prev]);
      success('Invitation created.');
    } catch (err) {
      showError(err.message);
    } finally {
      setInviteLoading(false);
    }
  };

  const handleRevokeInvitation = async (id) => {
    try {
      await adminAPI.revokeInvitation(id);
      setInvitations((prev) => prev.map((i) => (i.id === id ? { ...i, status: 'revoked' } : i)));
      success('Invitation revoked.');
    } catch (err) {
      showError(err.message);
    }
  };

  const handleCopyInviteLink = (token) => {
    const url = `${window.location.origin}/register?token=${token}`;
    navigator.clipboard.writeText(url);
    success('Invitation link copied.');
  };

  const handleRevokeSession = async (sessionId) => {
    try {
      await adminAPI.revokeSession(sessionId);
      setSessions((prev) => prev.filter((s) => s.id !== sessionId));
      success('Session revoked.');
    } catch (err) {
      showError(err.message);
    }
  };

  const handleGenerateRecoveryCodes = async (e) => {
    if (e) e.preventDefault();
    if (!reauthPassword) {
      showError('Enter your current administrator password to regenerate recovery codes.');
      return;
    }
    try {
      const result = await adminAPI.generateRecoveryCodes(reauthPassword);
      setRecoveryCodes(result.codes);
      setReauthPassword('');
      adminAPI.getRecoveryStatus().then(setRecoveryStatus).catch(() => {});
      success('Recovery codes generated. Store them securely!');
    } catch (err) {
      showError(err.message);
    }
  };

  const handleIssuePasswordReset = async (member) => {
    setBusyUserId(member.id);
    try {
      const res = await adminAPI.issuePasswordResetToken(member.id);
      setResetTokenModal(res);
      success(`Single-use reset token issued for ${member.username}.`);
    } catch (err) {
      showError(err.message || 'Failed to issue reset token.');
    } finally {
      setBusyUserId(null);
    }
  };

  const tabs = [
    { id: 'pending', label: 'Pending Users', icon: UserCheck, badge: pendingUsers.length || null },
    { id: 'members', label: 'Members', icon: Users },
    { id: 'invitations', label: 'Invitations', icon: LinkIcon },
    { id: 'logs', label: 'Security Logs', icon: FileText },
    { id: 'sessions', label: 'Sessions', icon: Clock },
    { id: 'gallery', label: 'Photo Moderation', icon: ImageIcon },
    { id: 'recovery', label: 'Recovery Vault', icon: Key },
  ];

  const filteredMembers = allUsers.filter((u) => {
    if (!userSearch.trim()) return true;
    const q = userSearch.toLowerCase();
    return (
      u.username.toLowerCase().includes(q) ||
      u.display_name.toLowerCase().includes(q) ||
      u.email.toLowerCase().includes(q) ||
      u.status.toLowerCase().includes(q)
    );
  });

  if (loading) return <LoadingSpinner text="Loading admin panel..." />;

  return (
    <motion.div
      className="admin-page"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
    >
      {/* Header */}
      <div className="admin-header">
        <h1>
          <Shield size={24} style={{ color: 'var(--accent-violet)' }} />
          Admin Control Panel
        </h1>
        <p>Manage users, invitations, security, and platform settings.</p>
      </div>

      {/* Stats */}
      {stats && (
        <div className="admin-stats">
          <div className="card admin-stat-card">
            <div className="admin-stat-icon" style={{ background: 'rgba(59, 130, 246, 0.15)', color: 'var(--accent-blue)' }}>
              <Users size={20} />
            </div>
            <div>
              <div className="admin-stat-value">{stats.users.total}</div>
              <div className="admin-stat-label">Total Users</div>
            </div>
          </div>
          <div className="card admin-stat-card">
            <div className="admin-stat-icon" style={{ background: 'rgba(16, 185, 129, 0.15)', color: 'var(--accent-emerald)' }}>
              <UserCheck size={20} />
            </div>
            <div>
              <div className="admin-stat-value">{stats.users.active}</div>
              <div className="admin-stat-label">Active Users</div>
            </div>
          </div>
          <div className="card admin-stat-card">
            <div className="admin-stat-icon" style={{ background: 'rgba(245, 158, 11, 0.15)', color: 'var(--accent-amber)' }}>
              <Clock size={20} />
            </div>
            <div>
              <div className="admin-stat-value">{stats.users.pending}</div>
              <div className="admin-stat-label">Pending</div>
            </div>
          </div>
          <div className="card admin-stat-card">
            <div className="admin-stat-icon" style={{ background: 'rgba(239, 68, 68, 0.15)', color: 'var(--accent-red)' }}>
              <Ban size={20} />
            </div>
            <div>
              <div className="admin-stat-value">{(stats.users.suspended || 0) + (stats.users.blocked || 0)}</div>
              <div className="admin-stat-label">
                Suspended / Blocked ({stats.users.suspended || 0}/{stats.users.blocked || 0})
              </div>
            </div>
          </div>
          <div className="card admin-stat-card">
            <div className="admin-stat-icon" style={{ background: 'rgba(139, 92, 246, 0.15)', color: 'var(--accent-violet)' }}>
              <LinkIcon size={20} />
            </div>
            <div>
              <div className="admin-stat-value">{stats.invitations.active}</div>
              <div className="admin-stat-label">Active Invitations</div>
            </div>
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="admin-tabs">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            className={`admin-tab ${activeTab === tab.id ? 'active' : ''}`}
            onClick={() => setActiveTab(tab.id)}
          >
            <tab.icon size={16} />
            <span>{tab.label}</span>
            {tab.badge > 0 && <span className="tab-badge">{tab.badge}</span>}
          </button>
        ))}
      </div>

      {/* Tab content */}
      <AnimatePresence mode="wait">
        <motion.div
          key={activeTab}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.2 }}
        >
          {/* ── Pending Users ── */}
          {activeTab === 'pending' && (
            <div className="admin-user-list">
              {pendingUsers.length === 0 ? (
                <div className="card">
                  <div className="empty-state">
                    <UserCheck size={32} />
                    <h3>No Pending Users</h3>
                    <p>All registration requests have been processed.</p>
                  </div>
                </div>
              ) : (
                pendingUsers.map((user) => (
                  <div key={user.id} className="card admin-user-item">
                    <Avatar user={user} size="md" />
                    <div className="admin-user-info">
                      <div className="admin-user-name">{user.display_name}</div>
                      <div className="admin-user-email">@{user.username} · {user.email}</div>
                      <div className="admin-user-meta">
                        <span>Registered: {formatDate(user.created_at)}</span>
                      </div>
                    </div>
                    <div className="admin-user-actions">
                      <button className="btn btn-sm btn-primary" onClick={() => handleApprove(user.id)}>
                        <CheckCircle size={14} /> Approve
                      </button>
                      <button className="btn btn-sm btn-danger" onClick={() => handleReject(user.id)}>
                        <XCircle size={14} /> Reject
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          )}

          {/* ── Members Management (Block / Suspend / Delete) ── */}
          {activeTab === 'members' && (
            <div>
              <div style={{ display: 'flex', gap: 'var(--space-3)', marginBottom: 'var(--space-4)', flexWrap: 'wrap', alignItems: 'center' }}>
                <div style={{ position: 'relative', flex: 1, minWidth: 220 }}>
                  <Search
                    size={15}
                    style={{
                      position: 'absolute',
                      left: 12,
                      top: '50%',
                      transform: 'translateY(-50%)',
                      color: 'var(--text-muted)',
                      pointerEvents: 'none',
                    }}
                  />
                  <input
                    type="text"
                    className="form-input"
                    style={{ paddingLeft: 36 }}
                    placeholder="Search by username, display name, email, or status..."
                    value={userSearch}
                    onChange={(e) => setUserSearch(e.target.value)}
                  />
                </div>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => adminAPI.listUsers().then(setAllUsers).catch(() => {})}
                >
                  <RefreshCw size={14} /> Refresh
                </button>
              </div>

              <div className="admin-user-list">
                {filteredMembers.length === 0 ? (
                  <div className="card">
                    <div className="empty-state">
                      <Users size={32} />
                      <h3>No Matching Accounts</h3>
                      <p>No user accounts matched your filter.</p>
                    </div>
                  </div>
                ) : (
                  filteredMembers.map((member) => {
                    const isSelf = member.id === currentUser?.id;
                    const busy = busyUserId === member.id;
                    const statusBadgeClass =
                      member.status === 'active'
                        ? 'badge-green'
                        : member.status === 'pending'
                        ? 'badge-amber'
                        : 'badge-red';

                    return (
                      <div key={member.id} className="card admin-user-item">
                        <Avatar user={member} size="md" />
                        <div className="admin-user-info">
                          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', flexWrap: 'wrap' }}>
                            <span className="admin-user-name">{member.display_name}</span>
                            <span className={`badge ${member.role === 'admin' ? 'badge-violet' : 'badge-blue'}`}>
                              {member.role}
                            </span>
                            <span className={`badge ${statusBadgeClass}`}>
                              {member.status}
                            </span>
                            {isSelf && <span className="badge badge-blue">You</span>}
                          </div>
                          <div className="admin-user-email">
                            @{member.username} · {member.email}
                          </div>
                          <div className="admin-user-meta">
                            <span>Joined: {formatDate(member.created_at)}</span>
                            <span>Points: {member.total_points}</span>
                            <span>Games: {member.games_played} ({member.games_won}W/{member.games_lost}L)</span>
                          </div>
                        </div>

                        <div className="admin-user-actions" style={{ flexWrap: 'wrap' }}>
                          {member.status === 'active' && (
                            <button
                              type="button"
                              className="btn btn-sm btn-ghost"
                              onClick={() => navigate(`/profile/${member.username}`)}
                              title="View profile"
                            >
                              <ExternalLink size={14} /> Profile
                            </button>
                          )}

                          {!isSelf && (
                            <>
                              {member.status === 'pending' && (
                                <button
                                  type="button"
                                  className="btn btn-sm btn-primary"
                                  disabled={busy}
                                  onClick={() => handleMemberStatusAction(member, 'approve')}
                                >
                                  <CheckCircle size={14} /> Approve
                                </button>
                              )}

                              {member.status === 'active' && (
                                <>
                                  <button
                                    type="button"
                                    className="btn btn-sm btn-secondary"
                                    disabled={busy}
                                    onClick={() => handleIssuePasswordReset(member)}
                                    title="Issue single-use password reset token"
                                  >
                                    <Key size={14} /> Reset Password
                                  </button>
                                  <button
                                    type="button"
                                    className="btn btn-sm btn-secondary"
                                    disabled={busy}
                                    onClick={() => handleMemberStatusAction(member, 'suspend')}
                                    title="Temporarily suspend access"
                                  >
                                    <PauseCircle size={14} /> Suspend
                                  </button>
                                  <button
                                    type="button"
                                    className="btn btn-sm btn-danger"
                                    disabled={busy}
                                    onClick={() => handleMemberStatusAction(member, 'block')}
                                    title="Block account and revoke sessions"
                                  >
                                    <Ban size={14} /> Block
                                  </button>
                                </>
                              )}

                              {member.status === 'suspended' && (
                                <>
                                  <button
                                    type="button"
                                    className="btn btn-sm btn-primary"
                                    disabled={busy}
                                    onClick={() => handleMemberStatusAction(member, 'unsuspend')}
                                  >
                                    <PlayCircle size={14} /> Unsuspend
                                  </button>
                                  <button
                                    type="button"
                                    className="btn btn-sm btn-danger"
                                    disabled={busy}
                                    onClick={() => handleMemberStatusAction(member, 'block')}
                                  >
                                    <Ban size={14} /> Block
                                  </button>
                                </>
                              )}

                              {member.status === 'blocked' && (
                                <button
                                  type="button"
                                  className="btn btn-sm btn-primary"
                                  disabled={busy}
                                  onClick={() => handleMemberStatusAction(member, 'unblock')}
                                >
                                  <PlayCircle size={14} /> Unblock
                                </button>
                              )}

                              <button
                                type="button"
                                className="btn btn-sm btn-danger"
                                disabled={busy}
                                onClick={() => setDeleteTarget(member)}
                                title="Permanently delete user profile"
                              >
                                <Trash2 size={14} /> Delete
                              </button>
                            </>
                          )}
                        </div>
                      </div>
                    );
                  })
                )}
              </div>
            </div>
          )}

          {/* ── Invitations ── */}
          {activeTab === 'invitations' && (
            <div>
              <form className="create-invitation-form" onSubmit={handleCreateInvitation}>
                <div className="form-group">
                  <label className="form-label">Expiry (hours)</label>
                  <input
                    type="number"
                    className="form-input"
                    value={inviteHours}
                    onChange={(e) => setInviteHours(parseInt(e.target.value) || 72)}
                    min={1}
                    max={720}
                  />
                </div>
                <button type="submit" className="btn btn-primary" disabled={inviteLoading}>
                  {inviteLoading ? <span className="spinner spinner-sm" /> : <><LinkIcon size={14} /> Create Invitation</>}
                </button>
              </form>

              <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
                {invitations.map((inv) => (
                  <div key={inv.id} className="card invitation-item">
                    <div className="invitation-info">
                      <div className="invitation-token" title={inv.token}>{inv.token}</div>
                      <div className="invitation-meta">
                        <span className={`badge badge-${inv.status === 'active' ? 'green' : inv.status === 'used' ? 'blue' : 'red'}`}>
                          {inv.status}
                        </span>
                        <span>Created: {formatDate(inv.created_at)}</span>
                        <span>Expires: {formatDate(inv.expires_at)}</span>
                      </div>
                    </div>
                    <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
                      {inv.status === 'active' && (
                        <>
                          <button className="btn btn-sm btn-secondary" onClick={() => handleCopyInviteLink(inv.token)}>
                            <Copy size={14} /> Copy Link
                          </button>
                          <button className="btn btn-sm btn-danger" onClick={() => handleRevokeInvitation(inv.id)}>
                            <Trash2 size={14} />
                          </button>
                        </>
                      )}
                    </div>
                  </div>
                ))}
                {invitations.length === 0 && (
                  <div className="card">
                    <div className="empty-state">
                      <LinkIcon size={32} />
                      <h3>No Invitations</h3>
                      <p>Create an invitation to bring someone into the circle.</p>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* ── Security Logs ── */}
          {activeTab === 'logs' && (
            <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
              <div
                style={{
                  display: 'flex',
                  flexWrap: 'wrap',
                  gap: 'var(--space-2)',
                  padding: 'var(--space-3) var(--space-4)',
                  borderBottom: '1px solid var(--border-secondary)',
                  background: 'var(--bg-secondary)',
                  alignItems: 'center',
                }}
              >
                <input
                  type="text"
                  className="input"
                  style={{ flex: '1 1 200px', minWidth: 180 }}
                  placeholder="Search descriptions, event types, user IDs..."
                  value={logSearch}
                  onChange={(e) => setLogSearch(e.target.value)}
                />
                <select
                  className="input"
                  style={{ width: 'auto', minWidth: 160 }}
                  value={logEventType}
                  onChange={(e) => setLogEventType(e.target.value)}
                >
                  <option value="">All Categories</option>
                  <option value="login_success">Login Success</option>
                  <option value="login_fail">Login Failed</option>
                  <option value="logout">Logout</option>
                  <option value="password_reset">Password Reset</option>
                  <option value="recovery_code_used">Recovery Code Used</option>
                  <option value="invitation_created">Invitation Created</option>
                  <option value="invitation_used">Invitation Used</option>
                  <option value="account_approved">Account Approved</option>
                  <option value="account_suspended">Account Suspended</option>
                  <option value="session_revoked">Session Revoked</option>
                  <option value="suspicious_activity">Suspicious Activity</option>
                  <option value="admin_action">Admin Action</option>
                </select>
                <select
                  className="input"
                  style={{ width: 'auto', minWidth: 130 }}
                  value={logSeverity}
                  onChange={(e) => setLogSeverity(e.target.value)}
                >
                  <option value="">All Severities</option>
                  <option value="info">Info</option>
                  <option value="warning">Warning</option>
                  <option value="critical">Critical</option>
                </select>
                <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
                  {securityLogs.total} events
                </span>
              </div>
              {securityLogs.logs.length === 0 ? (
                <div className="empty-state">
                  <FileText size={32} />
                  <h3>No Security Events</h3>
                  <p>No security events match your current filters.</p>
                </div>
              ) : (
                securityLogs.logs.map((log) => (
                  <div key={log.id} className="log-item">
                    <div className={`log-severity ${log.severity}`} />
                    <div className="log-content">
                      <div className="log-description">{log.description}</div>
                      <div className="log-meta">
                        <span className={`badge badge-${log.severity === 'critical' ? 'red' : log.severity === 'warning' ? 'amber' : 'blue'}`}>
                          {log.event_type.replace(/_/g, ' ')}
                        </span>
                        {log.user_id && (
                          <span style={{ fontFamily: 'monospace', fontSize: 11 }}>
                            uid:{log.user_id.slice(0, 8)}
                          </span>
                        )}
                        <span>{formatDate(log.created_at)}</span>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>
          )}

          {/* ── Sessions ── */}
          {activeTab === 'sessions' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              <button className="btn btn-secondary" style={{ alignSelf: 'flex-start' }} onClick={() => adminAPI.listSessions().then(setSessions)}>
                <RefreshCw size={14} /> Refresh
              </button>
              {sessions.length === 0 ? (
                <div className="card">
                  <div className="empty-state">
                    <Clock size={32} />
                    <h3>No Active Sessions</h3>
                  </div>
                </div>
              ) : (
                sessions.map((s) => (
                  <div key={s.id} className="card admin-user-item">
                    <div className="admin-user-info">
                      <div className="admin-user-name" style={{ fontFamily: 'var(--font-mono)', fontSize: 'var(--text-xs)' }}>
                        Session: {s.id.slice(0, 8)}...
                      </div>
                      <div className="admin-user-meta">
                        <span>User: {s.user_id.slice(0, 8)}...</span>
                        <span>Last active: {formatDate(s.last_active_at)}</span>
                        <span>Expires: {formatDate(s.expires_at)}</span>
                      </div>
                    </div>
                    <button className="btn btn-sm btn-danger" onClick={() => handleRevokeSession(s.id)}>
                      <XCircle size={14} /> Revoke
                    </button>
                  </div>
                ))
              )}
            </div>
          )}

          {/* ── Recovery Vault ── */}
          {activeTab === 'recovery' && (
            <div className="card">
              <h3 style={{ marginBottom: 'var(--space-4)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                <Key size={18} style={{ color: 'var(--accent-amber)' }} />
                Administrator Recovery Vault
              </h3>
              <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginBottom: 'var(--space-4)' }}>
                Generate one-time recovery codes for emergency administrator access.
                Each code can only be used once and is stored exclusively as an Argon2id hash.
              </p>

              {recoveryStatus && (
                <div style={{ display: 'flex', gap: 'var(--space-3)', flexWrap: 'wrap', marginBottom: 'var(--space-4)' }}>
                  <span className="badge badge-blue">Total Codes: {recoveryStatus.total}</span>
                  <span className="badge badge-emerald">Remaining: {recoveryStatus.remaining}</span>
                  <span className="badge badge-amber">Used: {recoveryStatus.used}</span>
                </div>
              )}

              <div style={{ background: 'rgba(245, 158, 11, 0.1)', border: '1px solid rgba(245, 158, 11, 0.2)', borderRadius: 'var(--radius-md)', padding: 'var(--space-3) var(--space-4)', marginBottom: 'var(--space-4)', display: 'flex', gap: 'var(--space-2)', alignItems: 'center', fontSize: 'var(--text-sm)', color: 'var(--accent-amber)' }}>
                <AlertTriangle size={16} />
                Generating new codes requires password re-authentication and invalidates all previous codes.
              </div>

              {recoveryCodes && (
                <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
                  <div className="recovery-codes-grid">
                    {recoveryCodes.map((code, i) => (
                      <div key={i} className="recovery-code">{code}</div>
                    ))}
                  </div>
                  <p style={{ color: 'var(--accent-red)', fontSize: 'var(--text-xs)', textAlign: 'center', marginBottom: 'var(--space-4)' }}>
                    ⚠ These codes will NOT be shown again. Copy and store them securely now.
                  </p>
                </motion.div>
              )}

              <form onSubmit={handleGenerateRecoveryCodes} style={{ display: 'flex', gap: 'var(--space-2)', flexWrap: 'wrap', alignItems: 'center', marginTop: 'var(--space-3)' }}>
                <input
                  type="password"
                  className="input"
                  style={{ maxWidth: 260 }}
                  placeholder="Re-enter admin password"
                  value={reauthPassword}
                  onChange={(e) => setReauthPassword(e.target.value)}
                  required
                />
                <button type="submit" className="btn btn-primary">
                  <Key size={14} />
                  {recoveryCodes ? 'Regenerate Codes' : 'Generate Recovery Codes'}
                </button>
              </form>

              {recoveryStatus?.recent_events?.length > 0 && (
                <div style={{ marginTop: 'var(--space-6)' }}>
                  <h4 style={{ fontSize: 'var(--text-sm)', marginBottom: 'var(--space-3)', color: 'var(--text-secondary)' }}>
                    Recent Recovery Activity Notifications
                  </h4>
                  <div style={{ border: '1px solid var(--border-secondary)', borderRadius: 'var(--radius-md)', overflow: 'hidden' }}>
                    {recoveryStatus.recent_events.map((ev) => (
                      <div key={ev.id} className="log-item">
                        <div className={`log-severity ${ev.severity}`} />
                        <div className="log-content">
                          <div className="log-description">{ev.description}</div>
                          <div className="log-meta">
                            <span>{ev.event_type.replace(/_/g, ' ')}</span>
                            <span>{formatDate(ev.created_at)}</span>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* ── Photo Moderation ── */}
          {activeTab === 'gallery' && (
            <div className="card">
              <div className="admin-members-toolbar" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 'var(--space-3)', flexWrap: 'wrap', marginBottom: 'var(--space-4)' }}>
                <h3 style={{ margin: 0 }}>Gallery Photo Moderation ({galleryPhotos.length})</h3>
                <div style={{ display: 'flex', gap: 'var(--space-2)', alignItems: 'center' }}>
                  <input
                    type="text"
                    className="gallery-search-input"
                    style={{ width: 220, paddingLeft: 12 }}
                    placeholder="Filter by caption or user..."
                    value={gallerySearch}
                    onChange={(e) => setGallerySearch(e.target.value)}
                  />
                  <button
                    type="button"
                    className="btn btn-sm btn-secondary"
                    onClick={() =>
                      adminAPI
                        .getGalleryPhotos({ limit: 50, search: gallerySearch.trim() })
                        .then((res) => setGalleryPhotos(res?.photos || []))
                        .catch(() => {})
                    }
                  >
                    <RefreshCw size={14} /> Refresh
                  </button>
                </div>
              </div>

              {galleryPhotos.length === 0 ? (
                <div className="empty-state" style={{ padding: 'var(--space-8)' }}>
                  <ImageIcon size={32} />
                  <h3>No Gallery Photos</h3>
                  <p>No shared photos found in the private vault.</p>
                </div>
              ) : (
                <div className="gallery-grid">
                  {galleryPhotos
                    .filter((p) => {
                      if (!gallerySearch.trim()) return true;
                      const q = gallerySearch.toLowerCase();
                      return (
                        (p.caption || '').toLowerCase().includes(q) ||
                        (p.uploader?.username || '').toLowerCase().includes(q) ||
                        (p.uploader?.display_name || '').toLowerCase().includes(q)
                      );
                    })
                    .map((photo, idx) => (
                      <div key={photo.id} className="gallery-card">
                        <div
                          className="gallery-card-media"
                          onClick={() => setGalleryLightboxIndex(idx)}
                        >
                          <img src={photo.image_url} alt={photo.caption || 'Moderated photo'} loading="lazy" />
                        </div>
                        <div className="gallery-card-body">
                          <p className={`gallery-card-caption ${photo.caption ? '' : 'empty'}`}>
                            {photo.caption || 'No caption'}
                          </p>
                          <div className="gallery-card-footer">
                            <div className="gallery-uploader">
                              <Avatar user={photo.uploader} size="xs" />
                              <div className="gallery-uploader-meta">
                                <span className="gallery-uploader-name">
                                  {photo.uploader?.display_name || photo.uploader?.username}
                                </span>
                                <span className="gallery-upload-date">
                                  {new Date(photo.created_at).toLocaleDateString()}
                                </span>
                              </div>
                            </div>
                            <button
                              type="button"
                              className="btn btn-sm btn-danger"
                              title="Remove photo"
                              onClick={async () => {
                                try {
                                  await adminAPI.deleteGalleryPhoto(photo.id);
                                  setGalleryPhotos((prev) => prev.filter((p) => p.id !== photo.id));
                                  setGalleryLightboxIndex(-1);
                                  success('Photo removed by moderator.');
                                } catch (err) {
                                  showError(err.message || 'Failed to remove photo.');
                                }
                              }}
                            >
                              <Trash2 size={14} />
                            </button>
                          </div>
                        </div>
                      </div>
                    ))}
                </div>
              )}

              <GalleryLightbox
                photo={galleryLightboxIndex >= 0 ? galleryPhotos[galleryLightboxIndex] : null}
                hasPrev={galleryLightboxIndex > 0}
                hasNext={galleryLightboxIndex >= 0 && galleryLightboxIndex < galleryPhotos.length - 1}
                onPrev={() => setGalleryLightboxIndex((i) => Math.max(0, i - 1))}
                onNext={() => setGalleryLightboxIndex((i) => Math.min(galleryPhotos.length - 1, i + 1))}
                onClose={() => setGalleryLightboxIndex(-1)}
                onDelete={async (photoId) => {
                  try {
                    await adminAPI.deleteGalleryPhoto(photoId);
                    setGalleryPhotos((prev) => prev.filter((p) => p.id !== photoId));
                    setGalleryLightboxIndex(-1);
                    success('Photo removed by moderator.');
                  } catch (err) {
                    showError(err.message || 'Failed to remove photo.');
                  }
                }}
              />
            </div>
          )}
        </motion.div>
      </AnimatePresence>

      {/* Delete User Profile Confirmation Modal */}
      <AnimatePresence>
        {resetTokenModal && (
          <motion.div
            className="modal-backdrop"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setResetTokenModal(null)}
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
                  <Key size={18} style={{ color: 'var(--accent-cyan)' }} />
                  Single-Use Password Reset Token
                </h3>
                <button type="button" className="btn-icon" onClick={() => setResetTokenModal(null)}>
                  <X size={18} />
                </button>
              </div>
              <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginBottom: 'var(--space-3)' }}>
                Share this one-time token securely with <strong>@{resetTokenModal.username}</strong>. It expires in 30 minutes and can only be used once.
              </p>
              <div style={{ background: 'var(--bg-primary)', border: '1px solid var(--border-secondary)', borderRadius: 'var(--radius-md)', padding: 'var(--space-3)', fontFamily: 'monospace', fontSize: 'var(--text-xs)', wordBreak: 'break-all', marginBottom: 'var(--space-4)' }}>
                {resetTokenModal.reset_token}
              </div>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 'var(--space-2)' }}>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => {
                    navigator.clipboard.writeText(resetTokenModal.reset_token);
                    success('Reset token copied to clipboard.');
                  }}
                >
                  <Copy size={14} /> Copy Token
                </button>
                <button type="button" className="btn btn-primary" onClick={() => setResetTokenModal(null)}>
                  Done
                </button>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      <AnimatePresence>
        {deleteTarget && (
          <motion.div
            className="modal-backdrop"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setDeleteTarget(null)}
          >
            <motion.div
              className="modal-content"
              initial={{ scale: 0.95, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.95, opacity: 0 }}
              onClick={(e) => e.stopPropagation()}
            >
              <div className="modal-header">
                <h3 className="modal-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', color: 'var(--accent-red)' }}>
                  <AlertTriangle size={20} />
                  Delete User Profile
                </h3>
                <button
                  type="button"
                  className="btn-icon"
                  onClick={() => setDeleteTarget(null)}
                >
                  <X size={18} />
                </button>
              </div>

              <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginBottom: 'var(--space-4)', lineHeight: 1.6 }}>
                You are about to permanently delete <strong>{deleteTarget.display_name}</strong> (<code>@{deleteTarget.username}</code>).
                This removes their profile, avatar, sessions, messages, and match records, and cannot be undone.
                If you only want to lock them out temporarily, use <strong>Suspend</strong> or <strong>Block</strong> instead.
              </p>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 'var(--space-2)' }}>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setDeleteTarget(null)}
                  disabled={busyUserId === deleteTarget.id}
                >
                  Cancel
                </button>
                <button
                  type="button"
                  className="btn btn-danger"
                  onClick={handleConfirmDeleteUser}
                  disabled={busyUserId === deleteTarget.id}
                >
                  <Trash2 size={14} />
                  {busyUserId === deleteTarget.id ? 'Deleting...' : 'Permanently Delete'}
                </button>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}
