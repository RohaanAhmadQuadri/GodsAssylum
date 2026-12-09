/**
 * GOD'S ASSYLUM — Fullscreen Gallery Lightbox Viewer
 */
import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  X,
  Download,
  Trash2,
  ChevronLeft,
  ChevronRight,
  Edit2,
  Check,
} from 'lucide-react';
import Avatar from '../Avatar';

function formatBytes(bytes) {
  if (!bytes && bytes !== 0) return '—';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function GalleryLightbox({
  photo,
  hasPrev = false,
  hasNext = false,
  onPrev,
  onNext,
  onClose,
  onDelete,
  onUpdateCaption,
}) {
  const navigate = useNavigate();
  const [editing, setEditing] = useState(false);
  const [captionDraft, setCaptionDraft] = useState('');
  const [saving, setSaving] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);

  useEffect(() => {
    setEditing(false);
    setConfirmDelete(false);
    setCaptionDraft(photo?.caption || '');
  }, [photo?.id, photo?.caption]);

  useEffect(() => {
    if (!photo) return undefined;
    const handleKey = (e) => {
      if (e.key === 'Escape') onClose();
      if (!editing && e.key === 'ArrowLeft' && hasPrev && onPrev) onPrev();
      if (!editing && e.key === 'ArrowRight' && hasNext && onNext) onNext();
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [photo, editing, hasPrev, hasNext, onPrev, onNext, onClose]);

  const handleSaveCaption = async () => {
    if (!onUpdateCaption || !photo) return;
    setSaving(true);
    try {
      await onUpdateCaption(photo.id, captionDraft);
      setEditing(false);
    } finally {
      setSaving(false);
    }
  };

  return (
    <AnimatePresence>
      {photo && (
        <motion.div
          className="gallery-lightbox-backdrop"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onClick={onClose}
        >
          <motion.div
            className="gallery-lightbox-dialog"
            initial={{ scale: 0.95, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            exit={{ scale: 0.95, opacity: 0 }}
            transition={{ duration: 0.18 }}
            onClick={(e) => e.stopPropagation()}
          >
            <div className="gallery-lightbox-stage">
              <img src={photo.image_url} alt={photo.caption || 'Gallery photo'} />
              {hasPrev && onPrev && (
                <button
                  type="button"
                  className="gallery-lightbox-nav prev"
                  onClick={onPrev}
                  aria-label="Previous photo"
                >
                  <ChevronLeft size={20} />
                </button>
              )}
              {hasNext && onNext && (
                <button
                  type="button"
                  className="gallery-lightbox-nav next"
                  onClick={onNext}
                  aria-label="Next photo"
                >
                  <ChevronRight size={20} />
                </button>
              )}
            </div>

            <div className="gallery-lightbox-sidebar">
              <div className="gallery-lightbox-top">
                <div
                  className="gallery-uploader"
                  onClick={() => {
                    onClose();
                    navigate(`/profile/${photo.uploader?.username}`);
                  }}
                >
                  <Avatar user={photo.uploader} size="sm" />
                  <div className="gallery-uploader-meta">
                    <span className="gallery-uploader-name">
                      {photo.uploader?.display_name || photo.uploader?.username}
                    </span>
                    <span className="gallery-upload-date">
                      @{photo.uploader?.username}
                    </span>
                  </div>
                </div>
                <button
                  type="button"
                  className="btn btn-sm btn-ghost"
                  onClick={onClose}
                  aria-label="Close viewer"
                >
                  <X size={18} />
                </button>
              </div>

              <div>
                <div
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    marginBottom: 6,
                  }}
                >
                  <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', fontWeight: 600 }}>
                    CAPTION
                  </span>
                  {photo.can_delete && onUpdateCaption && !editing && (
                    <button
                      type="button"
                      className="btn btn-sm btn-ghost"
                      onClick={() => setEditing(true)}
                      style={{ padding: '2px 6px' }}
                    >
                      <Edit2 size={13} /> Edit
                    </button>
                  )}
                </div>

                {editing ? (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                    <textarea
                      className="gallery-caption-textarea"
                      maxLength={500}
                      value={captionDraft}
                      onChange={(e) => setCaptionDraft(e.target.value)}
                      placeholder="Add a caption..."
                    />
                    <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
                      <button
                        type="button"
                        className="btn btn-sm btn-secondary"
                        onClick={() => {
                          setEditing(false);
                          setCaptionDraft(photo.caption || '');
                        }}
                        disabled={saving}
                      >
                        Cancel
                      </button>
                      <button
                        type="button"
                        className="btn btn-sm btn-primary"
                        onClick={handleSaveCaption}
                        disabled={saving}
                      >
                        <Check size={14} /> {saving ? 'Saving...' : 'Save'}
                      </button>
                    </div>
                  </div>
                ) : (
                  <p
                    style={{
                      margin: 0,
                      fontSize: 'var(--text-sm)',
                      color: photo.caption ? 'var(--text-primary)' : 'var(--text-muted)',
                      fontStyle: photo.caption ? 'normal' : 'italic',
                      lineHeight: 1.5,
                      whiteSpace: 'pre-wrap',
                      wordBreak: 'break-word',
                    }}
                  >
                    {photo.caption || 'No caption provided.'}
                  </p>
                )}
              </div>

              <div className="gallery-lightbox-meta-list">
                <div className="gallery-lightbox-meta-row">
                  <span>Uploaded</span>
                  <span>{new Date(photo.created_at).toLocaleString()}</span>
                </div>
                {photo.width && photo.height && (
                  <div className="gallery-lightbox-meta-row">
                    <span>Resolution</span>
                    <span>{photo.width} × {photo.height}</span>
                  </div>
                )}
                <div className="gallery-lightbox-meta-row">
                  <span>Size</span>
                  <span>{formatBytes(photo.file_size)}</span>
                </div>
                <div className="gallery-lightbox-meta-row">
                  <span>Format</span>
                  <span>{photo.mime_type}</span>
                </div>
              </div>

              <div className="gallery-lightbox-actions">
                <a
                  href={photo.image_url}
                  download
                  className="btn btn-sm btn-secondary"
                  style={{ flex: 1, justifyContent: 'center' }}
                >
                  <Download size={14} /> Download
                </a>
                {photo.can_delete && onDelete && (
                  confirmDelete ? (
                    <button
                      type="button"
                      className="btn btn-sm btn-danger"
                      onClick={() => onDelete(photo.id)}
                      style={{ flex: 1, justifyContent: 'center' }}
                    >
                      Confirm Delete
                    </button>
                  ) : (
                    <button
                      type="button"
                      className="btn btn-sm btn-danger"
                      onClick={() => setConfirmDelete(true)}
                      style={{ flex: 1, justifyContent: 'center' }}
                    >
                      <Trash2 size={14} /> Delete
                    </button>
                  )
                )}
              </div>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
