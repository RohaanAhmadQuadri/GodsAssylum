/**
 * GOD'S ASSYLUM — Initial Admin Setup Page
 */
import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { AlertCircle, CheckCircle, User, Mail, Lock, KeyRound } from 'lucide-react';
import { setupAPI } from '../services/api';
import Logo from '../components/Logo';
import '../styles/auth.css';

export default function SetupPage() {
  const navigate = useNavigate();
  const [setupComplete, setSetupComplete] = useState(null); // null = loading
  const [formData, setFormData] = useState({
    setup_key: '',
    username: '',
    display_name: '',
    email: '',
    password: '',
    confirmPassword: '',
  });
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setupAPI.getStatus()
      .then((data) => {
        setSetupComplete(data.setup_complete);
        if (data.setup_complete) {
          setTimeout(() => navigate('/login'), 2000);
        }
      })
      .catch(() => setSetupComplete(false));
  }, [navigate]);

  const handleChange = (field) => (e) => {
    setFormData((prev) => ({ ...prev, [field]: e.target.value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (formData.password !== formData.confirmPassword) {
      setError('Passwords do not match.');
      return;
    }
    if (formData.password.length < 10) {
      setError('Password must be at least 10 characters.');
      return;
    }

    try {
      setLoading(true);
      setError('');
      await setupAPI.createAdmin({
        setup_key: formData.setup_key,
        username: formData.username,
        display_name: formData.display_name,
        email: formData.email,
        password: formData.password,
      });
      setSuccess(true);
    } catch (err) {
      setError(err.message || 'Setup failed.');
    } finally {
      setLoading(false);
    }
  };

  if (setupComplete === null) {
    return (
      <div className="auth-page">
        <div className="animated-bg" />
        <div className="loading-overlay">
          <div className="spinner spinner-lg" />
          <p>Checking setup status...</p>
        </div>
      </div>
    );
  }

  if (setupComplete) {
    return (
      <div className="auth-page">
        <div className="animated-bg" />
        <motion.div
          className="auth-container"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
        >
          <div className="auth-card" style={{ textAlign: 'center' }}>
            <CheckCircle size={48} style={{ color: 'var(--accent-emerald)', marginBottom: 'var(--space-4)' }} />
            <h2 className="auth-title">Setup Complete</h2>
            <p className="auth-subtitle">An administrator already exists. Redirecting to login...</p>
          </div>
        </motion.div>
      </div>
    );
  }

  if (success) {
    return (
      <div className="auth-page">
        <div className="animated-bg" />
        <motion.div
          className="auth-container"
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
        >
          <div className="auth-card" style={{ textAlign: 'center' }}>
            <CheckCircle size={48} style={{ color: 'var(--accent-emerald)', marginBottom: 'var(--space-4)' }} />
            <h2 className="auth-title">Admin Account Created</h2>
            <p className="auth-subtitle" style={{ marginBottom: 'var(--space-6)' }}>
              Your administrator account is ready. You can now sign in.
            </p>
            <button className="btn btn-primary" onClick={() => navigate('/login')}>
              Go to Login
            </button>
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
            <h1 className="auth-title">Initial Setup</h1>
            <p className="auth-subtitle">Create the first administrator account</p>
          </div>

          {error && (
            <motion.div className="auth-error" initial={{ opacity: 0 }} animate={{ opacity: 1 }} style={{ marginBottom: 'var(--space-4)' }}>
              <AlertCircle size={16} />
              <span>{error}</span>
            </motion.div>
          )}

          <form className="auth-form" onSubmit={handleSubmit}>
            <div className="form-group">
              <label className="form-label" htmlFor="setup_key">
                <KeyRound size={14} style={{ display: 'inline', marginRight: 6, verticalAlign: 'middle' }} />
                Setup Key
              </label>
              <input
                id="setup_key"
                type="password"
                className="form-input"
                placeholder="From ADMIN_SETUP_KEY env variable"
                value={formData.setup_key}
                onChange={handleChange('setup_key')}
                autoFocus
              />
              <span className="form-hint">Must match the ADMIN_SETUP_KEY in your .env file</span>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="setup-username">
                <User size={14} style={{ display: 'inline', marginRight: 6, verticalAlign: 'middle' }} />
                Username
              </label>
              <input
                id="setup-username"
                type="text"
                className="form-input"
                placeholder="Admin username"
                value={formData.username}
                onChange={handleChange('username')}
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="setup-display">Display Name</label>
              <input
                id="setup-display"
                type="text"
                className="form-input"
                placeholder="Your display name"
                value={formData.display_name}
                onChange={handleChange('display_name')}
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="setup-email">
                <Mail size={14} style={{ display: 'inline', marginRight: 6, verticalAlign: 'middle' }} />
                Email
              </label>
              <input
                id="setup-email"
                type="email"
                className="form-input"
                placeholder="admin@example.com"
                value={formData.email}
                onChange={handleChange('email')}
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="setup-password">
                <Lock size={14} style={{ display: 'inline', marginRight: 6, verticalAlign: 'middle' }} />
                Password
              </label>
              <input
                id="setup-password"
                type="password"
                className="form-input"
                placeholder="At least 10 characters"
                value={formData.password}
                onChange={handleChange('password')}
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="setup-confirm">Confirm Password</label>
              <input
                id="setup-confirm"
                type="password"
                className="form-input"
                placeholder="Re-enter password"
                value={formData.confirmPassword}
                onChange={handleChange('confirmPassword')}
              />
            </div>

            <button type="submit" className="btn btn-primary auth-submit" disabled={loading}>
              {loading ? (
                <span className="spinner spinner-sm" style={{ borderTopColor: 'white' }} />
              ) : (
                'Create Administrator'
              )}
            </button>
          </form>
        </div>
      </motion.div>
    </div>
  );
}
