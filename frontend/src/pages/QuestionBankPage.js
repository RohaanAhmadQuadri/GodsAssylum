import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { BookOpen, Bug, Code2, Filter, Play, Search, ShieldAlert, SortAsc, Sparkles } from 'lucide-react';
import { arenaAPI, bugHunterAPI, codeBattleAPI, codeGolfAPI } from '../services/api';
import { useToast } from '../context/ToastContext';
import LoadingSpinner from '../components/LoadingSpinner';

const DIFF_ORDER = { Easy: 1, Medium: 2, Hard: 3 };

function getDiffBadge(diff) {
  if (diff === 'Easy') return 'badge-green';
  if (diff === 'Medium') return 'badge-amber';
  if (diff === 'Hard') return 'badge-red';
  return 'badge-blue';
}

function getGameBadge(game, subMode) {
  if (game === 'bug_hunter' && subMode === 'boss') {
    return { label: 'Boss Hunt', cls: 'badge-red', Icon: ShieldAlert };
  }
  if (game === 'bug_hunter') {
    return { label: 'Bug Hunter', cls: 'badge-green', Icon: Bug };
  }
  if (game === 'code_golf') {
    return { label: 'Code Golf', cls: 'badge-purple', Icon: Sparkles };
  }
  return { label: 'Code Battle', cls: 'badge-blue', Icon: Code2 };
}

export default function QuestionBankPage() {
  const navigate = useNavigate();
  const { error: showError } = useToast();

  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [launchingId, setLaunchingId] = useState(null);

  const [search, setSearch] = useState('');
  const [gameFilter, setGameFilter] = useState('all');
  const [categoryFilter, setCategoryFilter] = useState('All');
  const [difficultyFilter, setDifficultyFilter] = useState('All');
  const [sortBy, setSortBy] = useState('default');
  const [language, setLanguage] = useState('python');

  useEffect(() => {
    let active = true;
    arenaAPI
      .getQuestionBank()
      .then((res) => {
        if (!active) return;
        setItems(Array.isArray(res?.items) ? res.items : []);
      })
      .catch((err) => {
        if (!active) return;
        showError(err.message || 'Failed to load Question Bank.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [showError]);

  const categories = useMemo(() => {
    const scoped = items.filter((item) => {
      if (gameFilter === 'all') return true;
      if (gameFilter === 'bug_hunter_boss') {
        return item.game === 'bug_hunter' && item.sub_mode === 'boss';
      }
      if (gameFilter === 'bug_hunter') {
        return item.game === 'bug_hunter' && item.sub_mode !== 'boss';
      }
      return item.game === gameFilter;
    });
    const unique = Array.from(new Set(scoped.map((i) => i.category).filter(Boolean))).sort();
    return ['All', ...unique];
  }, [items, gameFilter]);

  useEffect(() => {
    if (!categories.includes(categoryFilter)) {
      setCategoryFilter('All');
    }
  }, [categories, categoryFilter]);

  const filteredItems = useMemo(() => {
    const q = search.trim().toLowerCase();
    const list = items.filter((item) => {
      if (gameFilter === 'bug_hunter_boss') {
        if (!(item.game === 'bug_hunter' && item.sub_mode === 'boss')) return false;
      } else if (gameFilter === 'bug_hunter') {
        if (!(item.game === 'bug_hunter' && item.sub_mode !== 'boss')) return false;
      } else if (gameFilter !== 'all' && item.game !== gameFilter) {
        return false;
      }

      if (categoryFilter !== 'All' && item.category !== categoryFilter) return false;
      if (difficultyFilter !== 'All' && item.difficulty !== difficultyFilter) return false;

      if (q) {
        const hay = `${item.title} ${item.description} ${item.category} ${item.game_label}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    const sorted = [...list];
    if (sortBy === 'title_asc') {
      sorted.sort((a, b) => a.title.localeCompare(b.title));
    } else if (sortBy === 'title_desc') {
      sorted.sort((a, b) => b.title.localeCompare(a.title));
    } else if (sortBy === 'diff_asc') {
      sorted.sort(
        (a, b) =>
          (DIFF_ORDER[a.difficulty] || 99) - (DIFF_ORDER[b.difficulty] || 99) ||
          a.title.localeCompare(b.title)
      );
    } else if (sortBy === 'diff_desc') {
      sorted.sort(
        (a, b) =>
          (DIFF_ORDER[b.difficulty] || 0) - (DIFF_ORDER[a.difficulty] || 0) ||
          a.title.localeCompare(b.title)
      );
    } else if (sortBy === 'game') {
      sorted.sort(
        (a, b) => a.game_label.localeCompare(b.game_label) || a.title.localeCompare(b.title)
      );
    } else if (sortBy === 'category') {
      sorted.sort(
        (a, b) => a.category.localeCompare(b.category) || a.title.localeCompare(b.title)
      );
    }
    return sorted;
  }, [items, gameFilter, categoryFilter, difficultyFilter, search, sortBy]);

  const handlePlay = async (item) => {
    setLaunchingId(`${item.game}_${item.id}`);
    try {
      if (item.game === 'bug_hunter') {
        const attempt = await bugHunterAPI.startSolo({
          difficulty: item.difficulty,
          category: item.category,
          language,
          challengeId: item.id,
        });
        navigate(`/arena?mode=bug_hunter&bh=${encodeURIComponent(attempt.id)}`);
      } else if (item.game === 'code_golf') {
        const match = await codeGolfAPI.startSolo({
          difficulty: item.difficulty,
          topic: item.category,
          language,
          problemId: item.id,
        });
        navigate(`/arena?mode=code_golf&cg=${encodeURIComponent(match.id)}`);
      } else {
        const match = await codeBattleAPI.startSolo({
          difficulty: item.difficulty,
          topic: item.category,
          problemId: item.id,
        });
        navigate(`/arena?mode=code_battle&cb=${encodeURIComponent(match.id)}`);
      }
    } catch (err) {
      showError(err.message || 'Failed to launch question.');
    } finally {
      setLaunchingId(null);
    }
  };

  if (loading) {
    return <LoadingSpinner text="Loading Question Bank..." />;
  }

  return (
    <motion.div
      className="page-container"
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}
    >
      <div className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h1 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: '0.6rem', fontSize: '1.5rem' }}>
            <BookOpen size={24} style={{ color: 'var(--accent-cyan, #38bdf8)' }} />
            Question Bank
          </h1>
          <p style={{ margin: '0.35rem 0 0', color: 'var(--text-muted)', fontSize: '0.92rem' }}>
            Browse, filter, sort, and play any challenge across Bug Hunter, Code Golf, and Code Battle.
          </p>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
          <span className="badge badge-blue">{filteredItems.length} / {items.length} Questions</span>
        </div>
      </div>

      {/* Filters & Sorting Bar */}
      <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '0.9rem' }}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(175px, 1fr))', gap: '0.75rem' }}>
          <div className="input-group" style={{ marginBottom: 0 }}>
            <label className="input-label" style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
              <Search size={13} /> Search
            </label>
            <input
              type="text"
              className="input"
              placeholder="Search title or topic..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          <div className="input-group" style={{ marginBottom: 0 }}>
            <label className="input-label" style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
              <Filter size={13} /> Game Mode
            </label>
            <select className="input" value={gameFilter} onChange={(e) => setGameFilter(e.target.value)}>
              <option value="all">All Games</option>
              <option value="bug_hunter">Bug Hunter</option>
              <option value="bug_hunter_boss">Bug Hunter (Boss)</option>
              <option value="code_golf">Code Golf</option>
              <option value="code_battle">Code Battle</option>
            </select>
          </div>

          <div className="input-group" style={{ marginBottom: 0 }}>
            <label className="input-label">Category</label>
            <select className="input" value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)}>
              {categories.map((cat) => (
                <option key={cat} value={cat}>{cat}</option>
              ))}
            </select>
          </div>

          <div className="input-group" style={{ marginBottom: 0 }}>
            <label className="input-label">Difficulty</label>
            <select className="input" value={difficultyFilter} onChange={(e) => setDifficultyFilter(e.target.value)}>
              <option value="All">All Difficulties</option>
              <option value="Easy">Easy</option>
              <option value="Medium">Medium</option>
              <option value="Hard">Hard</option>
            </select>
          </div>

          <div className="input-group" style={{ marginBottom: 0 }}>
            <label className="input-label" style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
              <SortAsc size={13} /> Sort By
            </label>
            <select className="input" value={sortBy} onChange={(e) => setSortBy(e.target.value)}>
              <option value="default">Default Order</option>
              <option value="title_asc">Title (A → Z)</option>
              <option value="title_desc">Title (Z → A)</option>
              <option value="diff_asc">Difficulty (Easy → Hard)</option>
              <option value="diff_desc">Difficulty (Hard → Easy)</option>
              <option value="game">Game Mode</option>
              <option value="category">Category</option>
            </select>
          </div>

          <div className="input-group" style={{ marginBottom: 0 }}>
            <label className="input-label">Launch Language</label>
            <select className="input" value={language} onChange={(e) => setLanguage(e.target.value)}>
              <option value="python">Python 3</option>
              <option value="javascript">JavaScript</option>
              <option value="java">Java</option>
              <option value="cpp">C++ 17</option>
            </select>
          </div>
        </div>
      </div>

      {/* Question Cards */}
      {filteredItems.length === 0 ? (
        <div className="card">
          <div className="empty-state" style={{ padding: 'var(--space-10)' }}>
            <BookOpen size={36} />
            <h3>No Matching Questions</h3>
            <p>Try clearing your search or changing the game, category, or difficulty filter.</p>
          </div>
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(310px, 1fr))', gap: '1rem' }}>
          {filteredItems.map((item) => {
            const { label: gameLabel, cls: gameCls, Icon } = getGameBadge(item.game, item.sub_mode);
            const key = `${item.game}_${item.id}`;
            const isLaunching = launchingId === key;
            return (
              <div
                key={key}
                className="card"
                style={{
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                  gap: '0.85rem',
                }}
              >
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.55rem' }}>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem', alignItems: 'center' }}>
                    <span className={`badge ${gameCls}`} style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                      <Icon size={12} /> {gameLabel}
                    </span>
                    <span className={`badge ${getDiffBadge(item.difficulty)}`}>{item.difficulty}</span>
                    <span className="badge badge-purple">{item.category}</span>
                  </div>
                  <h3 style={{ margin: 0, fontSize: '1.05rem' }}>{item.title}</h3>
                  <p
                    style={{
                      margin: 0,
                      fontSize: '0.86rem',
                      color: 'var(--text-muted)',
                      display: '-webkit-box',
                      WebkitLineClamp: 3,
                      WebkitBoxOrient: 'vertical',
                      overflow: 'hidden',
                    }}
                  >
                    {item.description}
                  </p>
                </div>

                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingTop: '0.4rem', borderTop: '1px solid rgba(255,255,255,0.06)' }}>
                  <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                    {item.game === 'code_battle' ? 'Solo Practice' : `Starts in ${language}`}
                  </span>
                  <button
                    className="btn btn-primary btn-sm"
                    onClick={() => handlePlay(item)}
                    disabled={Boolean(launchingId)}
                  >
                    <Play size={14} /> {isLaunching ? 'Launching...' : 'Play'}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </motion.div>
  );
}
