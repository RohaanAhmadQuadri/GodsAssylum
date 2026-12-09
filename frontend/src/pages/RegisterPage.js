/**
 * GOD'S ASSYLUM — Registration Page (requires invitation token)
 */
import React, { useState, useEffect } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { AlertCircle, CheckCircle, User, Mail, Lock } from 'lucide-react';
import { authAPI, invitationsAPI } from '../services/api';
import Logo from '../components/Logo';
import '../styles/auth.css';

export default function RegisterPage() {
  const [searchParams] = useSearchParams();

  const token = searchParams.get('token') || '';

  const [formData, setFormData] = useState({
    username: '',
    display_name: '',
    email: '',
    password: '',
    confirmPassword: '',
    invitation_token: token,
  });
  const [tokenValid, setTokenValid] = useState(null); // null = loading, true/false
  const [error, setError] = useState('');
  const [submitted, setSubmitted] = useState(false);
  const [loading, setLoading] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});

  // Validate invitation token on mount
  useEffect(() => {
    if (!token) {
      setTokenValid(false);
      return;
    }
    invitationsAPI.validate(token)
      .then(() => setTokenValid(true))
      .catch(() => setTokenValid(false));
  }, [token]);

  const validate = () => {
    const errors = {};
    if (!formData.username.trim() || formData.username.length < 3) {
      errors.username = 'Username must be at least 3 characters.';
    }
    if (!/^[a-zA-Z0-9_]+$/.test(formData.username)) {
      errors.username = 'Only letters, digits, and underscores allowed.';
    }
    if (!formData.display_name.trim()) {
      errors.display_name = 'Display name is required.';
    }
    if (!formData.email.trim() || !formData.email.includes('@')) {
      errors.email = 'Valid email is required.';
    }
    if (formData.password.length < 10) {
      errors.password = 'Password must be at least 10 characters.';
    }
    if (formData.password !== formData.confirmPassword) {
      errors.confirmPassword = 'Passwords do not match.';
    }
    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleChange = (field) => (e) => {
    setFormData((prev) => ({ ...prev, [field]: e.target.value }));
    // Clear field error on change
    if (fieldErrors[field]) {
      setFieldErrors((prev) => ({ ...prev, [field]: '' }));
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!validate()) return;

    try {
      setLoading(true);
      setError('');
      // Fetch CSRF token first
      await authAPI.getCSRFToken();
      await authAPI.register({
        username: formData.username,
        display_name: formData.display_name,
        email: formData.email,
        password: formData.password,
        invitation_token: formData.invitation_token,
      });
      setSubmitted(true);
    } catch (err) {
      setError(err.message || 'Registration failed.');
    } finally {
      setLoading(false);
    }
  };

  // Invalid/missing token
  if (tokenValid === false) {
    return (
      <div className="auth-page">
        <div className="animated-bg" />
        <motion.div
          className="auth-container"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <div className="auth-card" style={{ textAlign: 'center' }}>
            <div className="auth-header">
              <div style={{ marginBottom: 'var(--space-4)' }}>
                <Logo size={56} />
              </div>
              <h1 className="auth-title">Invalid Invitation</h1>
              <p className="auth-subtitle">
                This invitation link is invalid, expired, or has already been used.
              </p>
            </div>
            <p style={{ color: 'var(--text-muted)', fontSize: 'var(--text-sm)', marginBottom: 'var(--space-6)' }}>
              You need a valid invitation from an existing member to join God's Assylum.
            </p>
            <Link to="/login" className="btn btn-secondary">
              Go to Login
            </Link>
          </div>
        </motion.div>
      </div>
    );
  }

  // Loading token validation
  if (tokenValid === null) {
    return (
      <div className="auth-page">
        <div className="animated-bg" />
        <div className="loading-overlay">
          <div className="spinner spinner-lg" />
          <p>Validating invitation...</p>
        </div>
      </div>
    );
  }

  // Successfully registered
  if (submitted) {
    return (
      <div className="auth-page">
        <div className="animated-bg" />
        <motion.div
          className="auth-container"
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
        >
          <div className="auth-card" style={{ textAlign: 'center' }}>
            <div className="auth-header">
              <div style={{ color: 'var(--accent-emerald)', marginBottom: 'var(--space-4)' }}>
                <CheckCircle size={48} />
              </div>
              <h1 className="auth-title">Application Submitted</h1>
              <p className="auth-subtitle">
                Your account is pending administrator approval.
              </p>
            </div>
            <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginBottom: 'var(--space-6)' }}>
              You'll be able to sign in once an administrator approves your account.
              This is an exclusive community — not everyone belongs here.
            </p>
            <Link to="/login" className="btn btn-primary">
              Go to Login
            </Link>
          </div>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="auth-page">
      <div className="animated-bg" />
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
            <h1 className="auth-title">Join the Circle</h1>
            <p className="auth-subtitle">You've been invited. Complete your registration.</p>
          </div>

          {error && (
            <motion.div
              className="auth-error"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              style={{ marginBottom: 'var(--space-4)' }}
            >
              <AlertCircle size={16} />
              <span>{error}</span>
            </motion.div>
          )}

          <form className="auth-form" onSubmit={handleSubmit}>
            <div className="form-group">
              <label className="form-label" htmlFor="username">
                <User size={14} style={{ display: 'inline', marginRight: 6, verticalAlign: 'middle' }} />
                Username
              </label>
              <input
                id="username"
                type="text"
                className={`form-input ${fieldErrors.username ? 'error' : ''}`}
                placeholder="Choose a username"
                value={formData.username}
                onChange={handleChange('username')}
                autoFocus
              />
              {fieldErrors.username && <span className="form-error">{fieldErrors.username}</span>}
              <span className="form-hint">3–32 characters, letters, digits, underscores only</span>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="display_name">Display Name</label>
              <input
                id="display_name"
                type="text"
                className={`form-input ${fieldErrors.display_name ? 'error' : ''}`}
                placeholder="Your display name"
                value={formData.display_name}
                onChange={handleChange('display_name')}
              />
              {fieldErrors.display_name && <span className="form-error">{fieldErrors.display_name}</span>}
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="email">
                <Mail size={14} style={{ display: 'inline', marginRight: 6, verticalAlign: 'middle' }} />
                Email
              </label>
              <input
                id="email"
                type="email"
                className={`form-input ${fieldErrors.email ? 'error' : ''}`}
                placeholder="your@email.com"
                value={formData.email}
                onChange={handleChange('email')}
              />
              {fieldErrors.email && <span className="form-error">{fieldErrors.email}</span>}
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="password">
                <Lock size={14} style={{ display: 'inline', marginRight: 6, verticalAlign: 'middle' }} />
                Password
              </label>
              <input
                id="password"
                type="password"
                className={`form-input ${fieldErrors.password ? 'error' : ''}`}
                placeholder="At least 10 characters"
                value={formData.password}
                onChange={handleChange('password')}
              />
              {fieldErrors.password && <span className="form-error">{fieldErrors.password}</span>}
              <span className="form-hint">Must include uppercase, lowercase, digit, and special character</span>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="confirmPassword">Confirm Password</label>
              <input
                id="confirmPassword"
                type="password"
                className={`form-input ${fieldErrors.confirmPassword ? 'error' : ''}`}
                placeholder="Re-enter your password"
                value={formData.confirmPassword}
                onChange={handleChange('confirmPassword')}
              />
              {fieldErrors.confirmPassword && <span className="form-error">{fieldErrors.confirmPassword}</span>}
            </div>

            <button type="submit" className="btn btn-primary auth-submit" disabled={loading}>
              {loading ? (
                <span className="spinner spinner-sm" style={{ borderTopColor: 'white' }} />
              ) : (
                'Submit Application'
              )}
            </button>
          </form>

          <div className="auth-footer">
            Already have an account? <Link to="/login">Sign in</Link>
          </div>
        </div>
      </motion.div>
    </div>
  );
}
