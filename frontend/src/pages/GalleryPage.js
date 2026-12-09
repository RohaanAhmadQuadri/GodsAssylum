/**
 * GOD'S ASSYLUM — Private Photo Gallery Page (Phase 8)
 */
import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Image as ImageIcon,
  Upload,
  Search,
  Trash2,
  Maximize2,
  X,
  Lock,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { galleryAPI } from '../services/api';
import Avatar from '../components/Avatar';
import LoadingSpinner from '../components/LoadingSpinner';
import GalleryLightbox from '../components/gallery/GalleryLightbox';
import '../styles/gallery.css';

const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp', 'image/gif'];
const MAX_FILE_BYTES = 10 * 1024 * 1024;

export default function GalleryPage() {
  const { user } = useAuth();
  const { success, error: showError } = useToast();
  const navigate = useNavigate();

  const [photos, setPhotos] = useState([]);
  const [total, setTotal] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [nextOffset, setNextOffset] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);

  const [filterMode, setFilterMode] = useState('all'); // 'all' | 'mine'
  const [searchTerm, setSearchTerm] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');

  // Upload Modal State
  const [uploadOpen, setUploadOpen] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [caption, setCaption] = useState('');
  const [uploading, setUploading] = useState(false);
  const [dragging, setDragging] = useState(false);
  const fileInputRef = useRef(null);

  // Lightbox State
  const [activeIndex, setActiveIndex] = useState(-1);

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedSearch(searchTerm.trim()), 280);
    return () => clearTimeout(timer);
  }, [searchTerm]);

  const fetchPhotos = useCallback(
    async ({ append = false, offsetVal = 0 } = {}) => {
      if (append) {
        setLoadingMore(true);
      } else {
        setLoading(true);
      }
      try {
        const res = await galleryAPI.listPhotos({
          limit: 24,
          offset: offsetVal,
          username: filterMode === 'mine' ? user?.username : '',
          search: debouncedSearch,
        });
        setPhotos((prev) => (append ? [...prev, ...(res.photos || [])] : res.photos || []));
        setTotal(res.total || 0);
        setHasMore(Boolean(res.has_more));
        setNextOffset(res.next_offset ?? null);
      } catch (err) {
        showError(err.message || 'Failed to load photo gallery.');
      } finally {
        setLoading(false);
        setLoadingMore(false);
      }
    },
    [filterMode, debouncedSearch, user?.username, showError]
  );

  useEffect(() => {
    fetchPhotos({ append: false, offsetVal: 0 });
  }, [fetchPhotos]);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleFileSelect = (file) => {
    if (!file) return;
    if (!ALLOWED_TYPES.includes(file.type)) {
      showError('Only JPEG, PNG, WebP, or GIF images are allowed.');
      return;
    }
    if (file.size > MAX_FILE_BYTES) {
      showError('Photo must be 10 MB or smaller.');
      return;
    }
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  };

  const resetUploadModal = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(null);
    setPreviewUrl('');
    setCaption('');
    setUploadOpen(false);
  };

  const handleUploadSubmit = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      showError('Please select a photo to upload.');
      return;
    }
    setUploading(true);
    try {
      const created = await galleryAPI.uploadPhoto(selectedFile, caption);
      setPhotos((prev) => [created, ...prev]);
      setTotal((t) => t + 1);
      success('Photo uploaded to the private vault.');
      resetUploadModal();
    } catch (err) {
      showError(err.message || 'Failed to upload photo.');
    } finally {
      setUploading(false);
    }
  };

  const handleDeletePhoto = async (photoId) => {
    try {
      await galleryAPI.deletePhoto(photoId);
      setPhotos((prev) => prev.filter((p) => p.id !== photoId));
      setTotal((t) => Math.max(0, t - 1));
      setActiveIndex(-1);
      success('Photo removed from gallery.');
    } catch (err) {
      showError(err.message || 'Failed to delete photo.');
    }
  };

  const handleUpdateCaption = async (photoId, newCaption) => {
    try {
      const updated = await galleryAPI.updateCaption(photoId, newCaption);
      setPhotos((prev) => prev.map((p) => (p.id === photoId ? updated : p)));
      success('Caption updated.');
    } catch (err) {
      showError(err.message || 'Failed to update caption.');
      throw err;
    }
  };

  const activePhoto = activeIndex >= 0 && activeIndex < photos.length ? photos[activeIndex] : null;

  return (
    <motion.div
      className="gallery-page"
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
    >
      {/* Header */}
      <div className="gallery-header">
        <div className="gallery-header-title">
          <div className="gallery-header-icon">
            <ImageIcon size={22} />
          </div>
          <div className="gallery-header-text">
            <h1>Private Photo Gallery</h1>
            <p>
              <Lock size={12} style={{ display: 'inline', verticalAlign: '-1px', marginRight: 4 }} />
              Private inner-circle vault · {total} {total === 1 ? 'photo' : 'photos'}
            </p>
          </div>
        </div>

        <button
          type="button"
          className="btn btn-primary"
          onClick={() => setUploadOpen(true)}
        >
          <Upload size={16} /> Upload Photo
        </button>
      </div>

      {/* Toolbar */}
      <div className="gallery-toolbar">
        <div className="gallery-filter-tabs">
          <button
            type="button"
            className={`gallery-filter-tab ${filterMode === 'all' ? 'active' : ''}`}
            onClick={() => setFilterMode('all')}
          >
            All Photos
          </button>
          <button
            type="button"
            className={`gallery-filter-tab ${filterMode === 'mine' ? 'active' : ''}`}
            onClick={() => setFilterMode('mine')}
          >
            My Uploads
          </button>
        </div>

        <div className="gallery-search-wrap">
          <Search size={15} className="gallery-search-icon" />
          <input
            type="text"
            className="gallery-search-input"
            placeholder="Search captions or members..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>
      </div>

      {/* Grid */}
      {loading ? (
        <div style={{ display: 'flex', justifyContent: 'center', padding: 'var(--space-10)' }}>
          <LoadingSpinner />
        </div>
      ) : photos.length === 0 ? (
        <div className="card">
          <div className="empty-state" style={{ padding: 'var(--space-10)' }}>
            <ImageIcon size={36} />
            <h3>No Photos Found</h3>
            <p>
              {debouncedSearch
                ? 'No photos match your current search filter.'
                : 'Share the first memory with the inner circle.'}
            </p>
            {!debouncedSearch && (
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => setUploadOpen(true)}
                style={{ marginTop: 'var(--space-3)' }}
              >
                <Upload size={15} /> Upload First Photo
              </button>
            )}
          </div>
        </div>
      ) : (
        <>
          <div className="gallery-grid">
            {photos.map((photo, idx) => (
              <motion.div
                key={photo.id}
                className="gallery-card"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: Math.min(idx * 0.03, 0.3) }}
              >
                <div
                  className="gallery-card-media"
                  onClick={() => setActiveIndex(idx)}
                >
                  <img
                    src={photo.image_url}
                    alt={photo.caption || 'Shared photo'}
                    loading="lazy"
                  />
                  <div className="gallery-card-overlay">
                    <span
                      style={{
                        fontSize: 'var(--text-xs)',
                        color: '#fff',
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: 4,
                      }}
                    >
                      <Maximize2 size={13} /> Inspect
                    </span>
                  </div>
                </div>

                <div className="gallery-card-body">
                  <p className={`gallery-card-caption ${photo.caption ? '' : 'empty'}`}>
                    {photo.caption || 'No caption'}
                  </p>

                  <div className="gallery-card-footer">
                    <div
                      className="gallery-uploader"
                      onClick={() => navigate(`/profile/${photo.uploader?.username}`)}
                    >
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

                    {photo.can_delete && (
                      <button
                        type="button"
                        className="btn btn-sm btn-ghost"
                        title="Delete photo"
                        onClick={() => handleDeletePhoto(photo.id)}
                        style={{ color: 'var(--accent-red)', padding: '4px 6px' }}
                      >
                        <Trash2 size={14} />
                      </button>
                    )}
                  </div>
                </div>
              </motion.div>
            ))}
          </div>

          {hasMore && nextOffset !== null && (
            <div className="gallery-load-more">
              <button
                type="button"
                className="btn btn-secondary"
                disabled={loadingMore}
                onClick={() => fetchPhotos({ append: true, offsetVal: nextOffset })}
              >
                {loadingMore ? 'Loading...' : 'Load More Photos'}
              </button>
            </div>
          )}
        </>
      )}

      {/* Upload Modal */}
      <AnimatePresence>
        {uploadOpen && (
          <motion.div
            className="gallery-upload-backdrop"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={resetUploadModal}
          >
            <motion.form
              className="gallery-upload-modal"
              initial={{ scale: 0.95, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.95, opacity: 0 }}
              onClick={(e) => e.stopPropagation()}
              onSubmit={handleUploadSubmit}
            >
              <div className="gallery-upload-header">
                <h2>Upload to Private Vault</h2>
                <button
                  type="button"
                  className="btn btn-sm btn-ghost"
                  onClick={resetUploadModal}
                  aria-label="Close upload modal"
                >
                  <X size={18} />
                </button>
              </div>

              <input
                ref={fileInputRef}
                type="file"
                accept="image/jpeg,image/png,image/webp,image/gif"
                style={{ display: 'none' }}
                onChange={(e) => handleFileSelect(e.target.files?.[0])}
              />

              {previewUrl ? (
                <div className="gallery-dropzone-preview">
                  <img src={previewUrl} alt="Upload preview" />
                  <button
                    type="button"
                    className="btn btn-sm btn-secondary gallery-preview-remove"
                    onClick={() => {
                      URL.revokeObjectURL(previewUrl);
                      setPreviewUrl('');
                      setSelectedFile(null);
                    }}
                  >
                    <X size={14} /> Change
                  </button>
                </div>
              ) : (
                <div
                  className={`gallery-dropzone ${dragging ? 'dragging' : ''}`}
                  onClick={() => fileInputRef.current?.click()}
                  onDragOver={(e) => {
                    e.preventDefault();
                    setDragging(true);
                  }}
                  onDragLeave={() => setDragging(false)}
                  onDrop={(e) => {
                    e.preventDefault();
                    setDragging(false);
                    handleFileSelect(e.dataTransfer.files?.[0]);
                  }}
                >
                  <Upload size={28} style={{ color: 'var(--accent-cyan)' }} />
                  <div style={{ fontWeight: 600, fontSize: 'var(--text-sm)' }}>
                    Click or drag a photo here
                  </div>
                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
                    JPEG, PNG, WebP, or GIF · Max 10 MB · EXIF metadata stripped
                  </div>
                </div>
              )}

              <div className="gallery-caption-field">
                <label htmlFor="gallery-caption-input">
                  <span>Caption (optional)</span>
                  <span>{caption.length}/500</span>
                </label>
                <textarea
                  id="gallery-caption-input"
                  className="gallery-caption-textarea"
                  maxLength={500}
                  value={caption}
                  onChange={(e) => setCaption(e.target.value)}
                  placeholder="Describe this moment..."
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 'var(--space-2)' }}>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={resetUploadModal}
                  disabled={uploading}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="btn btn-primary"
                  disabled={uploading || !selectedFile}
                >
                  <Upload size={15} /> {uploading ? 'Uploading...' : 'Upload Photo'}
                </button>
              </div>
            </motion.form>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Fullscreen Lightbox */}
      <GalleryLightbox
        photo={activePhoto}
        hasPrev={activeIndex > 0}
        hasNext={activeIndex >= 0 && activeIndex < photos.length - 1}
        onPrev={() => setActiveIndex((i) => Math.max(0, i - 1))}
        onNext={() => setActiveIndex((i) => Math.min(photos.length - 1, i + 1))}
        onClose={() => setActiveIndex(-1)}
        onDelete={handleDeletePhoto}
        onUpdateCaption={handleUpdateCaption}
      />
    </motion.div>
  );
}
