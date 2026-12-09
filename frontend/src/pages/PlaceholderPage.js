import React from 'react';
import { motion } from 'framer-motion';
import { ShieldAlert, ArrowLeft } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

export default function PlaceholderPage({ title, phase, description, icon: Icon = ShieldAlert }) {
  const navigate = useNavigate();

  return (
    <motion.div
      initial={{ opacity: 0, y: 15 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      style={{ maxWidth: 800, margin: '0 auto', paddingTop: 'var(--space-8)' }}
    >
      <button
        onClick={() => navigate(-1)}
        className="btn btn-secondary btn-sm"
        style={{ marginBottom: 'var(--space-6)' }}
      >
        <ArrowLeft size={16} /> Back
      </button>

      <div className="card" style={{ textAlign: 'center', padding: 'var(--space-12) var(--space-6)' }}>
        <div
          style={{
            width: 64,
            height: 64,
            borderRadius: 'var(--radius-xl)',
            background: 'rgba(139, 92, 246, 0.15)',
            color: 'var(--accent-violet)',
            display: 'inline-flex',
            alignItems: 'center',
            justifyContent: 'center',
            marginBottom: 'var(--space-4)',
          }}
        >
          <Icon size={32} />
        </div>

        <h1 style={{ fontSize: 'var(--text-2xl)', fontWeight: 700, marginBottom: 'var(--space-2)' }}>
          {title}
        </h1>

        <div
          className="badge badge-violet"
          style={{ marginBottom: 'var(--space-4)', display: 'inline-flex' }}
        >
          {phase || 'Upcoming Phase'}
        </div>

        <p
          style={{
            color: 'var(--text-secondary)',
            fontSize: 'var(--text-sm)',
            maxWidth: 500,
            margin: '0 auto var(--space-6)',
          }}
        >
          {description ||
            "This sector of God's Assylum is currently being reinforced under strict protocol. Access will be unlocked in the scheduled operational phase."}
        </p>

        <div
          style={{
            fontFamily: 'var(--font-mono)',
            fontSize: 'var(--text-xs)',
            color: 'var(--text-muted)',
            letterSpacing: '1px',
          }}
        >
          SECURITY LEVEL: RESTRICTED // CLEARANCE REQUIRED
        </div>
      </div>
    </motion.div>
  );
}
