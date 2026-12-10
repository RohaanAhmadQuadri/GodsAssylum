/**
 * GOD'S ASSYLUM — Login Page
 */
import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { motion } from 'framer-motion';
import { AlertCircle, Lock, User, Key, ShieldAlert } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { authAPI } from '../services/api';
import Logo from '../components/Logo';
import ArmorPortrait from '../components/ArmorPortrait';
import '../styles/auth.css';

export default function LoginPage() {
  const { login } = useAuth();
  const { success } = useToast();
  const navigate = useNavigate();
  const location = useLocation();

  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [totpCode, setTotpCode] = useState('');
  const [showTotp, setShowTotp] = useState(false);
  const [mode, setMode] = useState('login'); // 'login' | 'token-reset' | 'admin-recovery'
  const [resetToken, setResetToken] = useState('');
  const [recoveryCode, setRecoveryCode] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const from = location.state?.from?.pathname || '/';

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!username.trim() || !password.trim()) {
      setError('Username and password are required.');
      return;
    }

    try {
      setLoading(true);
      setError('');
      const result = await login(username, password, showTotp ? totpCode : null);

      if (result?.totpRequired) {
        setShowTotp(true);
        return;
      }

      success('Welcome back.');
      navigate(from, { replace: true });
    } catch (err) {
      setError(err.message || 'Login failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="animated-bg" />
      <div className="auth-layout">
        <motion.div
          className="auth-container"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
        >
        <div className="auth-card">
          <div className="auth-header">
            <div style={{ marginBottom: 'var(--space-4)' }}>
              <Logo size={64} />
            </div>
            <h1 className="auth-title">Welcome Back</h1>
            <p className="auth-subtitle">Not everyone belongs here.</p>
          </div>

          {error && (
            <motion.div
              className="auth-error"
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
            >
              <AlertCircle size={16} />
              <span>{error}</span>
            </motion.div>
          )}

          <form className="auth-form" onSubmit={handleSubmit}>
            {!showTotp ? (
              <>
                <div className="form-group">
                  <label className="form-label" htmlFor="username">
                    <User size={14} style={{ display: 'inline', marginRight: 6, verticalAlign: 'middle' }} />
                    Username
                  </label>
                  <input
                    id="username"
                    type="text"
                    className="form-input"
                    placeholder="Enter your username"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    autoComplete="username"
                    autoFocus
                  />
                </div>

                <div className="form-group">
                  <label className="form-label" htmlFor="password">
                    <Lock size={14} style={{ display: 'inline', marginRight: 6, verticalAlign: 'middle' }} />
                    Password
                  </label>
                  <input
                    id="password"
                    type="password"
                    className="form-input"
                    placeholder="Enter your password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    autoComplete="current-password"
                  />
                </div>
              </>
            ) : (
              <div className="mfa-section">
                <p style={{ color: 'var(--text-secondary)', marginBottom: 'var(--space-4)', fontSize: 'var(--text-sm)' }}>
                  Enter the 6-digit code from your authenticator app.
                </p>
                <div className="form-group">
                  <input
                    type="text"
                    className="form-input mfa-input"
                    placeholder="000000"
                    value={totpCode}
                    onChange={(e) => setTotpCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                    maxLength={6}
                    autoFocus
                  />
                </div>
              </div>
            )}

            <button type="submit" className="btn btn-primary auth-submit" disabled={loading}>
              {loading ? (
                <span className="spinner spinner-sm" style={{ borderTopColor: 'white' }} />
              ) : showTotp ? (
                'Verify Code'
              ) : (
                'Sign In'
              )}
            </button>
          </form>

          {mode === 'login' && !showTotp && (
            <div className="auth-footer" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => {
                  setMode('token-reset');
                  setError('');
                }}
              >
                <Key size={13} /> Reset password with admin token
              </button>
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => {
                  setMode('admin-recovery');
                  setError('');
                }}
              >
                <ShieldAlert size={13} /> Administrator recovery code
              </button>
            </div>
          )}

          {mode === 'token-reset' && (
            <form
              className="auth-form"
              style={{ marginTop: 'var(--space-4)', borderTop: '1px solid var(--border-secondary)', paddingTop: 'var(--space-4)' }}
              onSubmit={async (e) => {
                e.preventDefault();
                setLoading(true);
                setError('');
                try {
                  await authAPI.getCSRFToken();
                  await authAPI.resetPassword(resetToken.trim(), newPassword);
                  success('Password reset successful. Sign in with your new password.');
                  setMode('login');
                  setResetToken('');
                  setNewPassword('');
                } catch (err) {
                  setError(err.message || 'Password reset failed.');
                } finally {
                  setLoading(false);
                }
              }}
            >
              <div className="input-group">
                <label className="input-label">Single-Use Reset Token</label>
                <input
                  type="text"
                  className="input"
                  placeholder="Paste admin-issued reset token"
                  value={resetToken}
                  onChange={(e) => setResetToken(e.target.value)}
                  required
                />
              </div>
              <div className="input-group">
                <label className="input-label">New Password</label>
                <input
                  type="password"
                  className="input"
                  placeholder="Min 10 chars, upper, lower, digit, symbol"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  required
                />
              </div>
              <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setMode('login')}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" style={{ flex: 1 }} disabled={loading}>
                  {loading ? 'Resetting...' : 'Reset Password'}
                </button>
              </div>
            </form>
          )}

          {mode === 'admin-recovery' && (
            <form
              className="auth-form"
              style={{ marginTop: 'var(--space-4)', borderTop: '1px solid var(--border-secondary)', paddingTop: 'var(--space-4)' }}
              onSubmit={async (e) => {
                e.preventDefault();
                setLoading(true);
                setError('');
                try {
                  await authAPI.getCSRFToken();
                  await authAPI.adminRecovery(username.trim(), recoveryCode.trim(), newPassword);
                  success('Administrator password recovered. Sign in with your new password.');
                  setMode('login');
                  setRecoveryCode('');
                  setNewPassword('');
                } catch (err) {
                  setError(err.message || 'Admin recovery failed.');
                } finally {
                  setLoading(false);
                }
              }}
            >
              <div className="input-group">
                <label className="input-label">Admin Username</label>
                <input
                  type="text"
                  className="input"
                  placeholder="Administrator username"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  required
                />
              </div>
              <div className="input-group">
                <label className="input-label">One-Time Recovery Code</label>
                <input
                  type="text"
                  className="input"
                  placeholder="XXXX-XXXX-XXXX-XXXX"
                  value={recoveryCode}
                  onChange={(e) => setRecoveryCode(e.target.value)}
                  required
                />
              </div>
              <div className="input-group">
                <label className="input-label">New Password</label>
                <input
                  type="password"
                  className="input"
                  placeholder="Min 10 chars, upper, lower, digit, symbol"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  required
                />
              </div>
              <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setMode('login')}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" style={{ flex: 1 }} disabled={loading}>
                  {loading ? 'Recovering...' : 'Recover Admin Access'}
                </button>
              </div>
            </form>
          )}

          {showTotp && (
            <div className="auth-footer">
              <button
                className="btn btn-ghost"
                onClick={() => {
                  setShowTotp(false);
                  setTotpCode('');
                  setError('');
                }}
              >
                ← Back to login
              </button>
            </div>
          )}
        </div>
      </motion.div>
      <div className="auth-portrait-panel">
        <ArmorPortrait />
      </div>
    </div>
  </div>
  );
}
