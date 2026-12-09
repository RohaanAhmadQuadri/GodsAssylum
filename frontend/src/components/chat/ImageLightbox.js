/**
 * GOD'S ASSYLUM — Fullscreen Image Lightbox Preview
 */
import React, { useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X, Download } from 'lucide-react';

export default function ImageLightbox({ src, alt = 'Shared image', onClose }) {
  useEffect(() => {
    if (!src) return undefined;
    const handleKey = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [src, onClose]);

  return (
    <AnimatePresence>
      {src && (
        <motion.div
          className="lightbox-backdrop"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onClick={onClose}
        >
          <motion.div
            className="lightbox-container"
            initial={{ scale: 0.94, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            exit={{ scale: 0.94, opacity: 0 }}
            transition={{ duration: 0.18 }}
            onClick={(e) => e.stopPropagation()}
          >
            <div className="lightbox-toolbar">
              <a
                href={src}
                download
                className="btn btn-sm btn-secondary"
                title="Download image"
              >
                <Download size={14} /> Download
              </a>
              <button
                type="button"
                className="btn btn-sm btn-secondary"
                onClick={onClose}
                aria-label="Close preview"
              >
                <X size={16} />
              </button>
            </div>
            <img src={src} alt={alt} className="lightbox-image" />
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
