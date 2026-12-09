/**
 * GOD'S ASSYLUM — Bug Hunter Arena (Phase 1: Core Engine + Solo Hunt)
 */
import React, { useState, useEffect, useCallback, useMemo } from 'react';
import Editor from '@monaco-editor/react';
import {
  Bug,
  CheckCircle2,
  Flame,
  Lightbulb,
  Lock,
  Play,
  RotateCcw,
  Send,
  ShieldAlert,
  Swords,
  Trophy,
  Zap,
} from 'lucide-react';
import { useToast } from '../../context/ToastContext';
import { bugHunterAPI } from '../../services/api';
import LoadingSpinner from '../LoadingSpinner';
import '../../styles/bug_hunter.css';

const MONACO_LANG_MAP = {
  python: 'python',
  javascript: 'javascript',
  java: 'java',
  cpp: 'cpp',
};

function getDiffBadge(diff) {
  if (diff === 'Easy') return 'badge-green';
  if (diff === 'Medium') return 'badge-amber';
  if (diff === 'Hard') return 'badge-red';
  return 'badge-blue';
}

export default function BugHunterArena() {
  const { success, error: showError, info } = useToast();

  const [meta, setMeta] = useState({
    difficulties: ['Any', 'Easy', 'Medium', 'Hard'],
    categories: ['Any'],
    languages: [{ id: 'python', label: 'Python 3', available: true }],
    modes: [],
  });
  const [stats, setStats] = useState(null);
  const [recentAttempts, setRecentAttempts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  // Selection form
  const [difficulty, setDifficulty] = useState('Any');
  const [category, setCategory] = useState('Any');
  const [language, setLanguage] = useState('python');

  // Active Solo Hunt attempt
  const [attempt, setAttempt] = useState(null);
  const [codeBuffers, setCodeBuffers] = useState({});
  const [runResult, setRunResult] = useState(null);
  const [submitResult, setSubmitResult] = useState(null);
  const [running, setRunning] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const loadData = useCallback(async () => {
    try {
      const [metaData, statsData] = await Promise.all([
        bugHunterAPI.getMeta(),
        bugHunterAPI.getMyStats(),
      ]);
      setMeta(metaData);
      setStats(statsData?.stats || null);
      setRecentAttempts(statsData?.recent_attempts || []);
    } catch (err) {
      showError(err.message || 'Failed to load Bug Hunter.');
    } finally {
      setLoading(false);
    }
  }, [showError]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const activeLang = attempt ? attempt.language : language;
  const bufferKey = attempt ? `${attempt.id}_${activeLang}` : '';

  const currentCode = useMemo(() => {
    if (!attempt) return '';
    if (Object.prototype.hasOwnProperty.call(codeBuffers, bufferKey)) {
      return codeBuffers[bufferKey];
    }
    return attempt.challenge?.broken_code?.[activeLang] || '';
  }, [attempt, activeLang, bufferKey, codeBuffers]);

  const handleStartSolo = async () => {
    setBusy(true);
    setRunResult(null);
    setSubmitResult(null);
    try {
      const created = await bugHunterAPI.startSolo({
        difficulty,
        category,
        language,
      });
      setAttempt(created);
      setCodeBuffers({});
    } catch (err) {
      showError(err.message || 'Failed to start Solo Hunt.');
    } finally {
      setBusy(false);
    }
  };

  const handleResetCode = () => {
    if (!attempt || !bufferKey) return;
    const broken = attempt.challenge?.broken_code?.[activeLang] || '';
    setCodeBuffers((prev) => ({ ...prev, [bufferKey]: broken }));
    setRunResult(null);
  };

  const handleRunSamples = async () => {
    if (!attempt || !currentCode.trim()) return;
    setRunning(true);
    setRunResult(null);
    try {
      const res = await bugHunterAPI.runSamples(attempt.id, {
        language: activeLang,
        code: currentCode,
      });
      setRunResult(res);
    } catch (err) {
      showError(err.message || 'Failed to run sample tests.');
    } finally {
      setRunning(false);
    }
  };

  const handleRequestHint = async () => {
    if (!attempt) return;
    setBusy(true);
    try {
      const updated = await bugHunterAPI.requestHint(attempt.id);
      setAttempt(updated);
      info('Hint unlocked (-10 pts on solve).');
    } catch (err) {
      showError(err.message || 'Could not unlock hint.');
    } finally {
      setBusy(false);
    }
  };

  const handleSubmitFix = async () => {
    if (!attempt || !currentCode.trim()) {
      showError('Edit the code before submitting.');
      return;
    }
    setSubmitting(true);
    try {
      const res = await bugHunterAPI.submitFix(attempt.id, {
        language: activeLang,
        code: currentCode,
      });
      setSubmitResult(res);
      if (res.attempt) {
        setAttempt(res.attempt);
      }
      if (res.verdict === 'Accepted') {
        success(`Bug Squashed! +${res.score_breakdown?.total || 0} pts`);
        loadData();
      } else {
        showError(`${res.verdict} (${res.passed_count}/${res.total_count} tests passed)`);
      }
    } catch (err) {
      showError(err.message || 'Submission failed.');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <LoadingSpinner text="Loading Bug Hunter..." />;
  }

  // ── ACTIVE SOLO HUNT WORKSPACE ──
  if (attempt) {
    const ch = attempt.challenge;
    const isSolved = attempt.status === 'completed' && attempt.is_solved;
    const hintsRemaining = (ch?.total_hints || 0) - (attempt.hints_used || 0);

    return (
      <div className="bh-container">
        <div className="bh-card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem', flexWrap: 'wrap' }}>
            <button
              className="btn btn-secondary btn-sm"
              onClick={() => {
                setAttempt(null);
                setRunResult(null);
                setSubmitResult(null);
                loadData();
              }}
            >
              Back to Bug Hunter
            </button>
            <strong style={{ fontSize: '1.05rem' }}>{ch?.title}</strong>
            <span className={`badge ${getDiffBadge(ch?.difficulty)}`}>{ch?.difficulty}</span>
            <span className="badge badge-purple">{ch?.category}</span>
            <span className="badge badge-blue">Language: {activeLang}</span>
          </div>
          <div style={{ fontSize: '0.88rem', color: 'var(--text-muted)' }}>
            Attempts: <strong>{attempt.attempts_count}</strong> · Hints Used:{' '}
            <strong>{attempt.hints_used}</strong>
          </div>
        </div>

        {/* Solved Results Banner */}
        {isSolved && (
          <div className="bh-solved-banner">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                <CheckCircle2 size={24} style={{ color: '#34d399' }} />
                <div>
                  <h3 style={{ margin: 0 }}>Bug Squashed! +{attempt.score} pts</h3>
                  <div style={{ fontSize: '0.88rem', color: 'var(--text-muted)' }}>
                    Solved in {attempt.completion_seconds}s · {attempt.attempts_count} attempt(s)
                    {submitResult?.score_breakdown && (
                      <>
                        {' '}· Base +{submitResult.score_breakdown.base} · Hidden +
                        {submitResult.score_breakdown.hidden_bonus} · First-Attempt +
                        {submitResult.score_breakdown.first_attempt_bonus} · Speed +
                        {submitResult.score_breakdown.time_bonus}
                        {submitResult.score_breakdown.hint_penalty < 0
                          ? ` · Hints ${submitResult.score_breakdown.hint_penalty}`
                          : ''}
                      </>
                    )}
                  </div>
                </div>
              </div>
              <button className="btn btn-primary" onClick={handleStartSolo} disabled={busy}>
                <Play size={15} /> Next Challenge
              </button>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '0.85rem' }}>
              <div className="bh-result-box">
                <strong>Why It Failed:</strong>
                <p style={{ margin: '0.35rem 0 0', color: 'var(--text-muted)' }}>{ch?.bug_explanation}</p>
              </div>
              <div className="bh-result-box">
                <strong>How to Fix It:</strong>
                <p style={{ margin: '0.35rem 0 0', color: 'var(--text-muted)' }}>{ch?.fix_explanation}</p>
              </div>
            </div>

            {ch?.reference_solution?.[activeLang] && (
              <div>
                <strong style={{ fontSize: '0.85rem', color: '#6ee7b7' }}>Reference Solution ({activeLang})</strong>
                <pre className="bh-code-block" style={{ marginTop: '0.35rem' }}>
                  {ch.reference_solution[activeLang]}
                </pre>
              </div>
            )}
          </div>
        )}

        <div className="bh-split-grid">
          {/* Left Panel: Description, Expected Behavior, Samples, Hints */}
          <div className="bh-problem-panel">
            <div>
              <h3 style={{ margin: '0 0 0.4rem' }}>{ch?.title}</h3>
              <p style={{ margin: 0, lineHeight: 1.6 }}>{ch?.description}</p>
            </div>

            <div>
              <strong style={{ fontSize: '0.85rem', color: '#67e8f9' }}>Expected Behavior</strong>
              <p style={{ margin: '0.25rem 0 0', fontSize: '0.9rem', color: 'var(--text-muted)' }}>
                {ch?.expected_behavior}
              </p>
            </div>

            <div>
              <strong style={{ fontSize: '0.85rem', color: '#67e8f9' }}>
                Sample Test Cases ({ch?.sample_test_cases?.length || 0} public · {ch?.total_test_cases || 0} total)
              </strong>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.45rem', marginTop: '0.35rem' }}>
                {ch?.sample_test_cases?.map((tc, i) => (
                  <div key={i} className="bh-result-box" style={{ padding: '0.55rem 0.75rem' }}>
                    <div><strong>Input:</strong> <code>{JSON.stringify(tc.input)}</code></div>
                    <div><strong>Expected:</strong> <code>{JSON.stringify(tc.expected)}</code></div>
                  </div>
                ))}
              </div>
            </div>

            {ch?.unlocked_hints?.length > 0 && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.45rem' }}>
                <strong style={{ fontSize: '0.85rem', color: '#fbbf24' }}>Unlocked Hints</strong>
                {ch.unlocked_hints.map((h, i) => (
                  <div key={i} className="bh-hint-box">
                    <strong>Hint {i + 1}:</strong> {h}
                  </div>
                ))}
              </div>
            )}

            {!isSolved && hintsRemaining > 0 && (
              <button
                className="btn btn-secondary btn-sm"
                onClick={handleRequestHint}
                disabled={busy}
                style={{ alignSelf: 'flex-start' }}
              >
                <Lightbulb size={14} /> Request Hint (-10 pts) · {hintsRemaining} left
              </button>
            )}
          </div>

          {/* Right Panel: Monaco Code Editor + Run / Submit */}
          <div className="bh-editor-panel">
            <div className="bh-toolbar">
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                <span className="badge badge-green">
                  <Bug size={13} style={{ marginRight: 4 }} />
                  Debug Mode · {activeLang}
                </span>
              </div>

              <button
                className="btn btn-secondary btn-sm"
                onClick={handleResetCode}
                disabled={isSolved}
              >
                <RotateCcw size={14} /> Reset Code
              </button>
            </div>

            <div style={{ height: '420px', width: '100%' }}>
              <Editor
                height="420px"
                language={MONACO_LANG_MAP[activeLang] || 'python'}
                theme="vs-dark"
                value={currentCode}
                onChange={(val) => {
                  if (bufferKey) setCodeBuffers((prev) => ({ ...prev, [bufferKey]: val ?? '' }));
                }}
                options={{
                  minimap: { enabled: false },
                  fontSize: 14,
                  lineNumbers: 'on',
                  tabSize: 4,
                  insertSpaces: true,
                  automaticLayout: true,
                  readOnly: isSolved,
                }}
              />
            </div>

            <div className="bh-footer">
              <div style={{ display: 'flex', gap: '0.55rem', flexWrap: 'wrap' }}>
                <button
                  className="btn btn-secondary"
                  onClick={handleRunSamples}
                  disabled={running || submitting || isSolved}
                >
                  <Play size={15} /> {running ? 'Running...' : 'Run Code'}
                </button>
                <button
                  className="btn btn-primary"
                  onClick={handleSubmitFix}
                  disabled={submitting || running || isSolved}
                >
                  <Send size={15} /> {submitting ? 'Validating...' : 'Submit Fix'}
                </button>
              </div>
            </div>

            {(runResult || submitResult) && (
              <div style={{ padding: '0.85rem 1rem', borderTop: '1px solid rgba(148,163,184,0.14)' }}>
                {runResult && (
                  <div className="bh-result-box" style={{ marginBottom: submitResult ? '0.6rem' : 0 }}>
                    <strong>Sample Run:</strong>{' '}
                    <span className={`badge ${runResult.verdict === 'Accepted' ? 'badge-green' : 'badge-red'}`}>
                      {runResult.verdict}
                    </span>{' '}
                    ({runResult.passed_count}/{runResult.total_count} passed · {runResult.runtime_ms}ms)
                    {runResult.error_output && (
                      <pre className="bh-code-block" style={{ marginTop: '0.5rem', color: '#fca5a5' }}>
                        {runResult.error_output}
                      </pre>
                    )}
                  </div>
                )}
                {submitResult && !isSolved && (
                  <div className="bh-result-box">
                    <strong>Submission Result:</strong>{' '}
                    <span className="badge badge-red">{submitResult.verdict}</span>{' '}
                    ({submitResult.passed_count}/{submitResult.total_count} total tests passed)
                    {submitResult.error_output && (
                      <pre className="bh-code-block" style={{ marginTop: '0.5rem', color: '#fca5a5' }}>
                        {submitResult.error_output}
                      </pre>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    );
  }

  // ── BUG HUNTER LANDING PAGE ──
  return (
    <div className="bh-container">
      {/* 4 Game Modes (Only Solo Hunt active in Phase 1) */}
      <div className="bh-modes-grid">
        <div className="bh-mode-card active">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <strong style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <Bug size={17} style={{ color: '#34d399' }} /> Solo Hunt
            </strong>
            <span className="badge badge-green">Playable</span>
          </div>
          <p style={{ margin: 0, fontSize: '0.85rem', color: 'var(--text-muted)' }}>
            Inspect broken programs, fix bugs, pass hidden tests, and earn speed + accuracy points.
          </p>
        </div>

        <div className="bh-mode-card locked">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <strong style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <Swords size={17} /> 1v1 Bug Duel
            </strong>
            <span className="badge badge-amber"><Lock size={11} /> Phase 2</span>
          </div>
          <p style={{ margin: 0, fontSize: '0.85rem', color: 'var(--text-muted)' }}>
            Real-time head-to-head debugging duels. Coming in Phase 2.
          </p>
        </div>

        <div className="bh-mode-card locked">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <strong style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <Zap size={17} /> Bug Blitz
            </strong>
            <span className="badge badge-amber"><Lock size={11} /> Phase 3</span>
          </div>
          <p style={{ margin: 0, fontSize: '0.85rem', color: 'var(--text-muted)' }}>
            Timed multi-round debugging sprints with streak multipliers. Coming in Phase 3.
          </p>
        </div>

        <div className="bh-mode-card locked">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <strong style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <ShieldAlert size={17} /> Boss Hunt
            </strong>
            <span className="badge badge-amber"><Lock size={11} /> Phase 3</span>
          </div>
          <p style={{ margin: 0, fontSize: '0.85rem', color: 'var(--text-muted)' }}>
            Large multi-bug programs requiring full system fixes. Coming in Phase 3.
          </p>
        </div>
      </div>

      {/* Solo Hunt Launcher */}
      <div className="bh-card">
        <h3 style={{ margin: '0 0 0.35rem', display: 'flex', alignItems: 'center', gap: 8 }}>
          <Flame size={18} style={{ color: '#34d399' }} /> Start Solo Hunt
        </h3>
        <p style={{ margin: '0 0 1rem', fontSize: '0.88rem', color: 'var(--text-muted)' }}>
          Choose difficulty, bug category, and language to receive a broken program.
        </p>

        <div className="bh-form-grid">
          <div className="bh-field">
            <label>Difficulty</label>
            <select
              className="bh-select"
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value)}
            >
              {meta.difficulties.map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          </div>

          <div className="bh-field">
            <label>Bug Category</label>
            <select
              className="bh-select"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
            >
              {meta.categories.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>

          <div className="bh-field">
            <label>Programming Language</label>
            <select
              className="bh-select"
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
            >
              {meta.languages.map((lang) => (
                <option key={lang.id} value={lang.id} disabled={!lang.available}>
                  {lang.label}{lang.available ? '' : ' (Compiler Unavailable)'}
                </option>
              ))}
            </select>
          </div>
        </div>

        <button className="btn btn-primary" onClick={handleStartSolo} disabled={busy}>
          <Play size={15} /> {busy ? 'Loading Challenge...' : 'Launch Solo Hunt'}
        </button>
      </div>

      {/* Personal Statistics */}
      {stats && (
        <div className="bh-card">
          <h3 style={{ margin: '0 0 0.75rem', display: 'flex', alignItems: 'center', gap: 8 }}>
            <Trophy size={18} style={{ color: '#fbbf24' }} /> Personal Bug Hunter Stats
          </h3>
          <div style={{ display: 'flex', gap: '1.5rem', flexWrap: 'wrap', fontSize: '0.92rem' }}>
            <div>Solo Solved: <strong>{stats.solo_completed}</strong></div>
            <div>Total Score: <strong>{stats.total_score} pts</strong></div>
            <div>Highest Score: <strong>{stats.highest_score} pts</strong></div>
            <div>Accuracy: <strong>{stats.accuracy}%</strong></div>
            <div>
              Avg Solve Time:{' '}
              <strong>
                {stats.avg_completion_seconds !== null ? `${stats.avg_completion_seconds}s` : '—'}
              </strong>
            </div>
            <div>Favourite Language: <strong>{stats.favourite_language || '—'}</strong></div>
          </div>
        </div>
      )}

      {/* Recent Solo Hunts */}
      {recentAttempts.length > 0 && (
        <div className="bh-card">
          <h3 style={{ margin: '0 0 0.75rem' }}>Recent Solo Hunt Attempts</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.55rem' }}>
            {recentAttempts.map((a) => (
              <div
                key={a.id}
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  flexWrap: 'wrap',
                  gap: '0.5rem',
                  padding: '0.65rem 0.85rem',
                  borderRadius: 10,
                  background: 'rgba(15,23,42,0.6)',
                  border: '1px solid rgba(148,163,184,0.14)',
                }}
              >
                <div>
                  <strong>{a.challenge?.title}</strong> ·{' '}
                  <span className={`badge ${getDiffBadge(a.challenge?.difficulty)}`}>
                    {a.challenge?.difficulty}
                  </span>{' '}
                  <span className="badge badge-purple">{a.challenge?.category}</span>{' '}
                  <span className={`badge ${a.is_solved ? 'badge-green' : 'badge-amber'}`}>
                    {a.is_solved ? `Solved (+${a.score} pts)` : 'In Progress'}
                  </span>
                </div>
                <button
                  className="btn btn-secondary btn-sm"
                  onClick={() => {
                    setAttempt(a);
                    setRunResult(null);
                    setSubmitResult(null);
                  }}
                >
                  {a.status === 'active' ? 'Resume' : 'Review'}
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
