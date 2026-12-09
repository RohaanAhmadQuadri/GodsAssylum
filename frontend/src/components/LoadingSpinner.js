/**
 * Loading Spinner component
 */
import React from 'react';
import { motion } from 'framer-motion';

export default function LoadingSpinner({ size = 'md', text = '' }) {
  const sizeClass = `spinner-${size}`;

  return (
    <motion.div
      className="loading-overlay"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.2 }}
    >
      <div className={`spinner ${sizeClass}`} />
      {text && <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>{text}</p>}
    </motion.div>
  );
}
