/**
 * GOD'S ASSYLUM — Settings Page (Security & Account)
 */
import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { Shield, KeyRound, CheckCircle, Copy } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { authAPI } from '../services/api';
import '../styles/auth.css';

export default function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const { success, error: showError } = useToast();

  const [mfaData, setMfaData] = useState(null); // { secret, uri, qr_base64 }
  const [totpVerifyCode, setTotpVerifyCode] = useState('');
  const [disablePassword, setDisablePassword] = useState('');
  const [disableCode, setDisableCode] = useState('');
  const [loading, setLoading] = useState(false);
  const [showDisableModal, setShowDisableModal] = useState(false);

  // Start MFA Setup
  const handleStartMfaSetup = async () => {
    try {
      setLoading(true);
      const res = await authAPI.setupMFA();
      setMfaData(res);
    } catch (err) {
      showError(err.message || 'Failed to initiate MFA setup.');
    } finally {
      setLoading(false);
    }
  };

  // Verify and activate MFA
  const handleVerifyMfa = async (e) => {
    e.preventDefault();
    if (!totpVerifyCode || totpVerifyCode.length !== 6) {
      showError('Please enter a 6-digit verification code.');
      return;
    }

    try {
      setLoading(true);
      await authAPI.verifyMFA(totpVerifyCode);
      await refreshUser();
      setMfaData(null);
      setTotpVerifyCode('');
      success('Two-factor authentication enabled successfully.');
    } catch (err) {
      showError(err.message || 'Invalid verification code.');
    } finally {
      setLoading(false);
    }
  };

  // Disable MFA
  const handleDisableMfa = async (e) => {
    e.preventDefault();
    try {
      setLoading(true);
      await authAPI.disableMFA(disablePassword, disableCode || undefined);
      await refreshUser();
      setShowDisableModal(false);
      setDisablePassword('');
      setDisableCode('');
      success('Two-factor authentication disabled.');
    } catch (err) {
      showError(err.message || 'Failed to disable MFA.');
    } finally {
      setLoading(false);
    }
  };

  const copySecret = () => {
    if (mfaData?.secret) {
      navigator.clipboard.writeText(mfaData.secret);
      success('Secret key copied.');
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 15 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      style={{ maxWidth: 800, margin: '0 auto' }}
    >
      <div style={{ marginBottom: 'var(--space-6)' }}>
        <h1 style={{ fontSize: 'var(--text-2xl)', fontWeight: 700, marginBottom: 'var(--space-1)' }}>
          Security & Account Protocols
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>
          Manage your credentials, authentication factors, and encryption keys.
        </p>
      </div>

      {/* Account Info */}
      <div className="card" style={{ marginBottom: 'var(--space-6)' }}>
        <div className="card-header">
          <h3 className="card-title">Account Identity</h3>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 'var(--space-4)' }}>
          <div>
            <label className="form-label">Username</label>
            <div style={{ fontFamily: 'var(--font-mono)', fontSize: 'var(--text-sm)', color: 'var(--text-primary)' }}>
              @{user?.username}
            </div>
          </div>
          <div>
            <label className="form-label">Email Clearance</label>
            <div style={{ fontSize: 'var(--text-sm)', color: 'var(--text-primary)' }}>
              {user?.email}
            </div>
          </div>
          <div>
            <label className="form-label">Role Classification</label>
            <span className={`badge ${user?.role === 'admin' ? 'badge-red' : 'badge-blue'}`}>
              {user?.role}
            </span>
          </div>
          <div>
            <label className="form-label">Operational Status</label>
            <span className="badge badge-green">
              {user?.status}
            </span>
          </div>
        </div>
      </div>

      {/* Two-Factor Authentication */}
      <div className="card" style={{ marginBottom: 'var(--space-6)' }}>
        <div className="card-header">
          <div>
            <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
              <Shield size={18} style={{ color: 'var(--accent-cyan)' }} />
              Two-Factor Authentication (TOTP)
            </h3>
            <p className="card-subtitle">
              Add a secondary biometric / cryptographic verification layer for your account.
            </p>
          </div>
          <span className={`badge ${user?.totp_enabled ? 'badge-green' : 'badge-amber'}`}>
            {user?.totp_enabled ? 'Active' : 'Unprotected'}
          </span>
        </div>

        {!user?.totp_enabled ? (
          <div>
            {!mfaData ? (
              <div>
                <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginBottom: 'var(--space-4)' }}>
                  Enabling MFA requires an authenticator app (such as Google Authenticator, Authy, or 1Password) each time you log in.
                </p>
                <button
                  className="btn btn-primary"
                  onClick={handleStartMfaSetup}
                  disabled={loading}
                >
                  <KeyRound size={16} /> Enable Two-Factor Authentication
                </button>
              </div>
            ) : (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                style={{
                  background: 'var(--bg-secondary)',
                  padding: 'var(--space-6)',
                  borderRadius: 'var(--radius-lg)',
                  border: '1px solid var(--border-primary)',
                }}
              >
                <h4 style={{ fontSize: 'var(--text-base)', fontWeight: 600, marginBottom: 'var(--space-2)' }}>
                  Scan Authenticator Code
                </h4>
                <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-xs)', marginBottom: 'var(--space-4)' }}>
                  Scan this QR code using your authenticator application.
                </p>

                <div style={{ display: 'flex', gap: 'var(--space-6)', alignItems: 'center', flexWrap: 'wrap' }}>
                  <div
                    style={{
                      background: 'white',
                      padding: 12,
                      borderRadius: 'var(--radius-md)',
                      display: 'inline-block',
                    }}
                  >
                    <img
                      src={`data:image/png;base64,${mfaData.qr_base64}`}
                      alt="TOTP QR Code"
                      style={{ width: 140, height: 140 }}
                    />
                  </div>

                  <div style={{ flex: 1, minWidth: 240 }}>
                    <label className="form-label">Manual Entry Key</label>
                    <div style={{ display: 'flex', gap: 'var(--space-2)', marginBottom: 'var(--space-4)' }}>
                      <input
                        type="text"
                        readOnly
                        value={mfaData.secret}
                        className="form-input"
                        style={{ fontFamily: 'var(--font-mono)', fontSize: 'var(--text-xs)' }}
                      />
                      <button className="btn btn-secondary btn-sm" onClick={copySecret}>
                        <Copy size={14} />
                      </button>
                    </div>

                    <form onSubmit={handleVerifyMfa}>
                      <div className="form-group" style={{ marginBottom: 'var(--space-3)' }}>
                        <label className="form-label">Enter 6-Digit Code to Confirm</label>
                        <input
                          type="text"
                          className="form-input mfa-input"
                          placeholder="000000"
                          maxLength={6}
                          value={totpVerifyCode}
                          onChange={(e) => setTotpVerifyCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                          autoFocus
                        />
                      </div>
                      <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
                        <button type="submit" className="btn btn-primary" disabled={loading}>
                          Activate Protection
                        </button>
                        <button
                          type="button"
                          className="btn btn-secondary"
                          onClick={() => setMfaData(null)}
                        >
                          Cancel
                        </button>
                      </div>
                    </form>
                  </div>
                </div>
              </motion.div>
            )}
          </div>
        ) : (
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)', color: 'var(--accent-emerald)', fontSize: 'var(--text-sm)', marginBottom: 'var(--space-4)' }}>
              <CheckCircle size={18} />
              <span>Your account is protected by hardware/software two-factor authentication.</span>
            </div>
            <button
              className="btn btn-danger btn-sm"
              onClick={() => setShowDisableModal(true)}
            >
              Disable Two-Factor Authentication
            </button>
          </div>
        )}
      </div>

      {/* Disable Modal */}
      {showDisableModal && (
        <div className="modal-backdrop">
          <div className="modal-content">
            <h3 className="modal-title">Disable Two-Factor Auth</h3>
            <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginBottom: 'var(--space-4)' }}>
              Please confirm your password to disable two-factor authentication.
            </p>
            <form onSubmit={handleDisableMfa}>
              <div className="form-group" style={{ marginBottom: 'var(--space-4)' }}>
                <label className="form-label">Current Password</label>
                <input
                  type="password"
                  className="form-input"
                  value={disablePassword}
                  onChange={(e) => setDisablePassword(e.target.value)}
                  placeholder="Enter your password"
                  autoFocus
                  required
                />
              </div>
              <div className="form-group" style={{ marginBottom: 'var(--space-6)' }}>
                <label className="form-label">Current TOTP Code (Optional)</label>
                <input
                  type="text"
                  className="form-input"
                  value={disableCode}
                  onChange={(e) => setDisableCode(e.target.value)}
                  placeholder="6-digit code"
                  maxLength={6}
                />
              </div>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 'var(--space-2)' }}>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setShowDisableModal(false)}
                >
                  Cancel
                </button>
                <button type="submit" className="btn btn-danger" disabled={loading}>
                  Confirm & Disable
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </motion.div>
  );
}
