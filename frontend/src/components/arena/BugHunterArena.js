/**
 * GOD'S ASSYLUM — Bug Hunter Arena (Phase 1: Solo Hunt + Phase 2: 1v1 Bug Duel)
 */
import React, { useState, useEffect, useCallback, useMemo } from 'react';
import Editor from '@monaco-editor/react';
import {
  Award,
  Bug,
  Calendar,
  Check,
  CheckCircle2,
  Clock,
  Flag,
  Flame,
  Lightbulb,
  Play,
  RotateCcw,
  Send,
  ShieldAlert,
  Sparkles,
  Swords,
  Trophy,
  Users,
  X,
  Zap,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { bugHunterAPI } from '../../services/api';
import useChatSocket from '../../hooks/useChatSocket';
import LoadingSpinner from '../LoadingSpinner';
import BugBlitzWorkspace from './BugBlitzWorkspace';
import BossHuntWorkspace from './BossHuntWorkspace';
import DailyBugChallenge from './DailyBugChallenge';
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

function formatCountdown(secs) {
  const s = Math.max(0, Number(secs) || 0);
  const m = Math.floor(s / 60);
  const rem = s % 60;
  return `${String(m).padStart(2, '0')}:${String(rem).padStart(2, '0')}`;
}

export default function BugHunterArena({ members = [], initialAttemptId = null, onReturnToArena }) {
  const { user } = useAuth();
  const { success, error: showError, info } = useToast();

  const [meta, setMeta] = useState({
    difficulties: ['Any', 'Easy', 'Medium', 'Hard'],
    categories: ['Any'],
    languages: [{ id: 'python', label: 'Python 3', available: true }],
    in_duel_queue: false,
    modes: [],
  });
  const [stats, setStats] = useState(null);
  const [recentAttempts, setRecentAttempts] = useState([]);
  const [duelMatches, setDuelMatches] = useState([]);
  const [blitzSessions, setBlitzSessions] = useState([]);
  const [bossMatches, setBossMatches] = useState([]);
  const [inQueue, setInQueue] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  // Solo Hunt selection
  const [difficulty, setDifficulty] = useState('Any');
  const [category, setCategory] = useState('Any');
  const [language, setLanguage] = useState('python');

  // 1v1 Bug Duel challenge selection
  const [duelOppId, setDuelOppId] = useState('');
  const [duelDiff, setDuelDiff] = useState('Easy');
  const [duelCat, setDuelCat] = useState('Any');
  const [duelLang, setDuelLang] = useState('python');

  // Active workspaces
  const [attempt, setAttempt] = useState(null);
  const [activeDuelId, setActiveDuelId] = useState(null);
  const [activeBlitzId, setActiveBlitzId] = useState(null);
  const [activeBossId, setActiveBossId] = useState(null);
  const [showDaily, setShowDaily] = useState(false);
  const [achievements, setAchievements] = useState(null);
  const [blitzLang, setBlitzLang] = useState('python');
  const [blitzOppId, setBlitzOppId] = useState('');
  const [bossLang, setBossLang] = useState('python');
  const [bossDiff, setBossDiff] = useState('Any');
  const [bossOppId, setBossOppId] = useState('');
  const [codeBuffers, setCodeBuffers] = useState({});
  const [runResult, setRunResult] = useState(null);
  const [submitResult, setSubmitResult] = useState(null);
  const [running, setRunning] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [duelCountdown, setDuelCountdown] = useState(0);

  const upsertDuel = useCallback((updated) => {
    if (!updated?.id) return;
    setDuelMatches((prev) => {
      const idx = prev.findIndex((m) => m.id === updated.id);
      if (idx === -1) return [updated, ...prev];
      const next = [...prev];
      next[idx] = updated;
      return next;
    });
  }, []);

  const upsertBlitz = useCallback((updated) => {
    if (!updated?.id) return;
    setBlitzSessions((prev) => {
      const idx = prev.findIndex((m) => m.id === updated.id);
      if (idx === -1) return [updated, ...prev];
      const next = [...prev];
      next[idx] = updated;
      return next;
    });
  }, []);

  const upsertBoss = useCallback((updated) => {
    if (!updated?.id) return;
    setBossMatches((prev) => {
      const idx = prev.findIndex((m) => m.id === updated.id);
      if (idx === -1) return [updated, ...prev];
      const next = [...prev];
      next[idx] = updated;
      return next;
    });
  }, []);

  const scrollToLauncher = (id) => {
    const el = document.getElementById(id);
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
  };

  const loadData = useCallback(async () => {
    try {
      const results = await Promise.allSettled([
        bugHunterAPI.getMeta(),
        bugHunterAPI.getMyStats(),
        bugHunterAPI.duelList(),
        bugHunterAPI.blitzList(),
        bugHunterAPI.bossList(),
        bugHunterAPI.getAchievements(),
      ]);
      const [metaRes, statsRes, duelsRes, blitzRes, bossRes, achRes] = results;

      if (metaRes.status === 'fulfilled' && metaRes.value) {
        setMeta(metaRes.value);
        setInQueue(Boolean(metaRes.value?.in_duel_queue));
      }
      if (statsRes.status === 'fulfilled') {
        setStats(statsRes.value?.stats || null);
        setRecentAttempts(statsRes.value?.recent_attempts || []);
      }
      if (duelsRes.status === 'fulfilled') {
        setDuelMatches(Array.isArray(duelsRes.value) ? duelsRes.value : []);
      }
      if (blitzRes.status === 'fulfilled') {
        setBlitzSessions(Array.isArray(blitzRes.value) ? blitzRes.value : []);
      }
      if (bossRes.status === 'fulfilled') {
        setBossMatches(Array.isArray(bossRes.value) ? bossRes.value : []);
      }
      if (achRes.status === 'fulfilled') {
        setAchievements(achRes.value || null);
      }

      const firstErr = results.find((r) => r.status === 'rejected');
      if (firstErr) {
        showError(firstErr.reason?.message || 'Failed to load some Bug Hunter data.');
      }
    } catch (err) {
      showError(err.message || 'Failed to load Bug Hunter.');
    } finally {
      setLoading(false);
    }
  }, [showError]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useEffect(() => {
    if (!initialAttemptId) return;
    bugHunterAPI.getAttempt(initialAttemptId).then(setAttempt).catch(() => {});
  }, [initialAttemptId]);

  const activeDuel = useMemo(
    () => duelMatches.find((m) => m.id === activeDuelId) || null,
    [duelMatches, activeDuelId]
  );
  const activeBlitz = useMemo(
    () => blitzSessions.find((s) => s.id === activeBlitzId) || null,
    [blitzSessions, activeBlitzId]
  );
  const activeBoss = useMemo(
    () => bossMatches.find((m) => m.id === activeBossId) || null,
    [bossMatches, activeBossId]
  );

  // WebSocket synchronization for Phase 2 & Phase 3 Bug Hunter modes
  const handleWsMessage = useCallback(
    (msg) => {
      if (!msg?.type) return;
      if (msg.type === 'bug_hunter_duel_challenge' && msg.match) {
        upsertDuel(msg.match);
        info(`1v1 Bug Duel challenge from @${msg.match.player_1?.username}!`);
      } else if (msg.type === 'bug_hunter_duel_started' && msg.match) {
        upsertDuel(msg.match);
        setAttempt(null);
        setActiveBlitzId(null);
        setActiveBossId(null);
        setRunResult(null);
        setSubmitResult(null);
        setInQueue(false);
        setActiveDuelId(msg.match.id);
        success('1v1 Bug Duel started! Find and fix the bug first.');
      } else if (msg.type === 'bug_hunter_duel_declined' && msg.match) {
        upsertDuel(msg.match);
        info('Bug Duel challenge declined or cancelled.');
      } else if (msg.type === 'bug_hunter_duel_submitted' && msg.match) {
        upsertDuel(msg.match);
      } else if (msg.type === 'bug_hunter_duel_finished' && msg.match) {
        upsertDuel(msg.match);
        bugHunterAPI.getMyStats().then((d) => setStats(d?.stats || null)).catch(() => {});
      } else if (msg.type === 'bug_hunter_blitz_challenge' && msg.session) {
        upsertBlitz(msg.session);
        info(`Bug Blitz challenge from @${msg.session.player_1?.username}!`);
      } else if (msg.type === 'bug_hunter_blitz_started' && msg.session) {
        upsertBlitz(msg.session);
        setActiveBlitzId(msg.session.id);
        success('Bug Blitz started!');
      } else if ((msg.type === 'bug_hunter_blitz_progress' || msg.type === 'bug_hunter_blitz_finished') && msg.session) {
        upsertBlitz(msg.session);
      } else if (msg.type === 'bug_hunter_boss_challenge' && msg.match) {
        upsertBoss(msg.match);
        info(`Boss Hunt challenge from @${msg.match.player_1?.username}!`);
      } else if (msg.type === 'bug_hunter_boss_started' && msg.match) {
        upsertBoss(msg.match);
        setActiveBossId(msg.match.id);
        success('Boss Hunt started!');
      } else if (msg.type === 'bug_hunter_boss_finished' && msg.match) {
        upsertBoss(msg.match);
        bugHunterAPI.getMyStats().then((d) => setStats(d?.stats || null)).catch(() => {});
      }
    },
    [upsertDuel, upsertBlitz, upsertBoss, info, success]
  );

  useChatSocket(handleWsMessage);

  // Synchronized countdown timer for active Bug Duel
  useEffect(() => {
    if (!activeDuel || activeDuel.status !== 'active') {
      setDuelCountdown(0);
      return;
    }
    const computeRem = () => {
      if (activeDuel.expires_at) {
        return Math.max(0, Math.floor((new Date(activeDuel.expires_at).getTime() - Date.now()) / 1000));
      }
      return Math.max(0, Number(activeDuel.remaining_seconds || 0));
    };
    setDuelCountdown(computeRem());
    const timer = setInterval(() => {
      const rem = computeRem();
      setDuelCountdown(rem);
      if (rem <= 0) {
        clearInterval(timer);
        bugHunterAPI.duelGet(activeDuel.id).then(upsertDuel).catch(() => {});
      }
    }, 1000);
    return () => clearInterval(timer);
  }, [activeDuel, upsertDuel]);

  // Reconnection state restoration when entering/selecting a Bug Duel
  useEffect(() => {
    if (!activeDuelId) return;
    bugHunterAPI.duelGet(activeDuelId).then(upsertDuel).catch(() => {});
  }, [activeDuelId, upsertDuel]);

  // ── SOLO HUNT HANDLERS ──
  const handleStartSolo = async () => {
    setBusy(true);
    setRunResult(null);
    setSubmitResult(null);
    try {
      const created = await bugHunterAPI.startSolo({ difficulty, category, language });
      setAttempt(created);
      setActiveDuelId(null);
    } catch (err) {
      showError(err.message || 'Failed to start Solo Hunt.');
    } finally {
      setBusy(false);
    }
  };

  // ── BUG DUEL HANDLERS ──
  const handleSendDuelChallenge = async () => {
    if (!duelOppId) {
      showError('Select an opponent first.');
      return;
    }
    setBusy(true);
    try {
      const created = await bugHunterAPI.duelChallenge({
        opponentId: duelOppId,
        difficulty: duelDiff,
        category: duelCat,
        language: duelLang,
        durationSeconds: 300,
      });
      upsertDuel(created);
      success('1v1 Bug Duel challenge sent!');
    } catch (err) {
      showError(err.message || 'Failed to send Bug Duel challenge.');
    } finally {
      setBusy(false);
    }
  };

  const handleJoinQueue = async () => {
    setBusy(true);
    try {
      const res = await bugHunterAPI.duelJoinQueue({
        difficulty: duelDiff,
        category: duelCat,
        language: duelLang,
      });
      if (res.match) {
        upsertDuel(res.match);
        setActiveDuelId(res.match.id);
        setInQueue(false);
      } else {
        setInQueue(Boolean(res.queued));
        info('Joined 1v1 Bug Duel matchmaking queue...');
      }
    } catch (err) {
      showError(err.message || 'Failed to join queue.');
    } finally {
      setBusy(false);
    }
  };

  const handleLeaveQueue = async () => {
    setBusy(true);
    try {
      await bugHunterAPI.duelLeaveQueue();
      setInQueue(false);
    } catch (err) {
      showError(err.message || 'Failed to leave queue.');
    } finally {
      setBusy(false);
    }
  };

  if (loading) {
    return <LoadingSpinner text="Loading Bug Hunter..." />;
  }

  if (showDaily) {
    return (
      <DailyBugChallenge
        languages={meta.languages}
        onExit={() => {
          setShowDaily(false);
          loadData();
        }}
        onSolved={loadData}
      />
    );
  }

  if (activeBlitz) {
    return (
      <BugBlitzWorkspace
        session={activeBlitz}
        onUpdate={upsertBlitz}
        onExit={() => {
          setActiveBlitzId(null);
          loadData();
        }}
      />
    );
  }

  if (activeBoss) {
    return (
      <BossHuntWorkspace
        match={activeBoss}
        onUpdate={upsertBoss}
        onExit={() => {
          setActiveBossId(null);
          loadData();
        }}
      />
    );
  }

  // ── ACTIVE 1v1 BUG DUEL WORKSPACE ──
  if (activeDuel) {
    const ch = activeDuel.challenge;
    const duelLangActive = activeDuel.language;
    const bKey = `duel_${activeDuel.id}_${duelLangActive}`;
    const duelCode = Object.prototype.hasOwnProperty.call(codeBuffers, bKey)
      ? codeBuffers[bKey]
      : ch?.broken_code?.[duelLangActive] || '';
    const isCompleted = activeDuel.status === 'completed';
    const isP1 = activeDuel.player_1?.id === user?.id;
    const oppUser = isP1 ? activeDuel.player_2 : activeDuel.player_1;
    const mySolved = isP1 ? activeDuel.player_1_solved : activeDuel.player_2_solved;
    const oppSolved = isP1 ? activeDuel.player_2_solved : activeDuel.player_1_solved;
    const oppSubmitted = isP1 ? activeDuel.player_2_submitted : activeDuel.player_1_submitted;
    const myHints = isP1 ? activeDuel.player_1_hints : activeDuel.player_2_hints;
    const hintsRem = (ch?.total_hints || 0) - myHints;
    const winnerUser =
      activeDuel.winner_id === activeDuel.player_1?.id
        ? activeDuel.player_1
        : activeDuel.winner_id === activeDuel.player_2?.id
        ? activeDuel.player_2
        : null;

    const p1Subs = (activeDuel.submissions || []).filter((s) => s.user_id === activeDuel.player_1?.id);
    const p2Subs = (activeDuel.submissions || []).filter((s) => s.user_id === activeDuel.player_2?.id);
    const p1Last = p1Subs[p1Subs.length - 1];
    const p2Last = p2Subs[p2Subs.length - 1];

    return (
      <div className="bh-container">
        <div className="bh-card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem', flexWrap: 'wrap' }}>
            <button
              className="btn btn-secondary btn-sm"
              onClick={() => {
                setActiveDuelId(null);
                setRunResult(null);
                setSubmitResult(null);
              }}
            >
              Back to Bug Hunter
            </button>
            <strong>{ch?.title}</strong>
            <span className={`badge ${getDiffBadge(ch?.difficulty)}`}>{ch?.difficulty}</span>
            <span className="badge badge-purple">{ch?.category}</span>
            <span className="badge badge-blue">1v1 vs @{oppUser?.username} ({duelLangActive})</span>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem', flexWrap: 'wrap' }}>
            {!isCompleted && (
              <>
                <span className="badge badge-blue" style={{ fontVariantNumeric: 'tabular-nums' }}>
                  <Clock size={13} style={{ marginRight: 4 }} />
                  {formatCountdown(duelCountdown)}
                </span>
                <span className={`badge ${oppSolved ? 'badge-green' : oppSubmitted ? 'badge-amber' : 'badge-purple'}`}>
                  {oppSolved ? 'Opponent Fixed Bug' : oppSubmitted ? 'Opponent Submitted' : 'Opponent Debugging'}
                </span>
                <button
                  className="btn btn-danger btn-sm"
                  onClick={async () => {
                    setBusy(true);
                    try {
                      const upd = await bugHunterAPI.duelForfeit(activeDuel.id);
                      upsertDuel(upd);
                    } catch (e) {
                      showError(e.message || 'Forfeit failed.');
                    } finally {
                      setBusy(false);
                    }
                  }}
                  disabled={busy}
                >
                  <Flag size={14} /> Forfeit
                </button>
              </>
            )}
          </div>
        </div>

        {/* Duel Results Screen */}
        {isCompleted && (
          <div className="bh-solved-banner">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                <Trophy size={24} style={{ color: '#fbbf24' }} />
                <div>
                  <h3 style={{ margin: 0 }}>
                    {activeDuel.is_draw
                      ? 'Bug Duel Draw'
                      : winnerUser
                      ? `Winner: @${winnerUser.username}`
                      : 'Bug Duel Completed'}
                  </h3>
                  <div style={{ fontSize: '0.9rem', color: 'var(--text-muted)' }}>
                    {activeDuel.win_reason}
                  </div>
                </div>
              </div>
              <div style={{ display: 'flex', gap: '0.55rem', flexWrap: 'wrap' }}>
                <button
                  className="btn btn-primary btn-sm"
                  onClick={async () => {
                    if (!oppUser?.id) return;
                    setBusy(true);
                    try {
                      const rem = await bugHunterAPI.duelChallenge({
                        opponentId: oppUser.id,
                        difficulty: activeDuel.difficulty || 'Easy',
                        category: activeDuel.category || 'Any',
                        language: duelLangActive,
                      });
                      upsertDuel(rem);
                      setActiveDuelId(null);
                      success(`Rematch sent to @${oppUser.username}!`);
                    } catch (e) {
                      showError(e.message || 'Rematch failed.');
                    } finally {
                      setBusy(false);
                    }
                  }}
                  disabled={busy}
                >
                  <RotateCcw size={14} /> Play Again
                </button>
                {onReturnToArena && (
                  <button className="btn btn-secondary btn-sm" onClick={onReturnToArena}>
                    Return to Arena
                  </button>
                )}
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '0.85rem' }}>
              {[
                { player: activeDuel.player_1, score: activeDuel.player_1_score, last: p1Last },
                { player: activeDuel.player_2, score: activeDuel.player_2_score, last: p2Last },
              ].map(({ player, score, last }, i) => (
                <div key={player?.id || i} className="bh-result-box">
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.35rem' }}>
                    <strong>@{player?.username}</strong>
                    <span className="badge badge-blue">{score} pts</span>
                  </div>
                  <div style={{ fontSize: '0.84rem', color: 'var(--text-muted)', marginBottom: '0.5rem' }}>
                    {last
                      ? `${last.verdict} (${last.passed_count}/${last.total_count} tests) · ${new Date(last.created_at).toLocaleTimeString()}`
                      : 'No submission'}
                  </div>
                  {last?.code && <pre className="bh-code-block">{last.code}</pre>}
                </div>
              ))}
            </div>

            {ch?.reference_solution?.[duelLangActive] && (
              <div className="bh-result-box">
                <strong>Explanation &amp; Reference Solution ({duelLangActive}):</strong>
                <p style={{ margin: '0.35rem 0', color: 'var(--text-muted)' }}>
                  {ch.bug_explanation} {ch.fix_explanation}
                </p>
                <pre className="bh-code-block">{ch.reference_solution[duelLangActive]}</pre>
              </div>
            )}
          </div>
        )}

        <div className="bh-split-grid">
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
                  <div key={i} className="bh-hint-box"><strong>Hint {i + 1}:</strong> {h}</div>
                ))}
              </div>
            )}
            {!isCompleted && !mySolved && hintsRem > 0 && (
              <button
                className="btn btn-secondary btn-sm"
                onClick={async () => {
                  setBusy(true);
                  try {
                    const upd = await bugHunterAPI.duelRequestHint(activeDuel.id);
                    upsertDuel(upd);
                    info('Hint unlocked (-10 pts).');
                  } catch (e) {
                    showError(e.message || 'Could not unlock hint.');
                  } finally {
                    setBusy(false);
                  }
                }}
                disabled={busy}
                style={{ alignSelf: 'flex-start' }}
              >
                <Lightbulb size={14} /> Request Hint (-10 pts) · {hintsRem} left
              </button>
            )}
          </div>

          <div className="bh-editor-panel">
            <div className="bh-toolbar">
              <span className="badge badge-green">
                <Swords size={13} style={{ marginRight: 4 }} />
                1v1 Duel · {duelLangActive}
              </span>
              <button
                className="btn btn-secondary btn-sm"
                onClick={() => {
                  const broken = ch?.broken_code?.[duelLangActive] || '';
                  setCodeBuffers((prev) => ({ ...prev, [bKey]: broken }));
                }}
                disabled={isCompleted || mySolved}
              >
                <RotateCcw size={14} /> Reset Code
              </button>
            </div>

            <div style={{ height: '420px', width: '100%' }}>
              <Editor
                height="420px"
                language={MONACO_LANG_MAP[duelLangActive] || 'python'}
                theme="vs-dark"
                value={duelCode}
                onChange={(val) => setCodeBuffers((prev) => ({ ...prev, [bKey]: val ?? '' }))}
                options={{
                  minimap: { enabled: false },
                  fontSize: 14,
                  lineNumbers: 'on',
                  tabSize: 4,
                  insertSpaces: true,
                  automaticLayout: true,
                  readOnly: isCompleted || mySolved,
                }}
              />
            </div>

            <div className="bh-footer">
              <div style={{ display: 'flex', gap: '0.55rem', flexWrap: 'wrap' }}>
                <button
                  className="btn btn-secondary"
                  onClick={async () => {
                    setRunning(true);
                    setRunResult(null);
                    try {
                      const res = await bugHunterAPI.duelRunSamples(activeDuel.id, {
                        language: duelLangActive,
                        code: duelCode,
                      });
                      setRunResult(res);
                    } catch (e) {
                      showError(e.message || 'Run failed.');
                    } finally {
                      setRunning(false);
                    }
                  }}
                  disabled={running || submitting || isCompleted || mySolved}
                >
                  <Play size={15} /> {running ? 'Running...' : 'Run Code'}
                </button>
                <button
                  className="btn btn-primary"
                  onClick={async () => {
                    setSubmitting(true);
                    try {
                      const res = await bugHunterAPI.duelSubmitFix(activeDuel.id, {
                        language: duelLangActive,
                        code: duelCode,
                      });
                      if (res.match) upsertDuel(res.match);
                      setSubmitResult(res.submission);
                      if (res.submission?.verdict === 'Accepted') {
                        success('Bug fixed! Waiting for opponent / match finalization.');
                      } else {
                        showError(`${res.submission?.verdict} (-20 pts penalty)`);
                      }
                    } catch (e) {
                      showError(e.message || 'Submit failed.');
                    } finally {
                      setSubmitting(false);
                    }
                  }}
                  disabled={submitting || running || isCompleted || mySolved}
                >
                  <Send size={15} /> {mySolved ? 'Solved' : submitting ? 'Validating...' : 'Submit Fix'}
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
                    ({runResult.passed_count}/{runResult.total_count} passed)
                    {runResult.error_output && (
                      <pre className="bh-code-block" style={{ marginTop: '0.45rem', color: '#fca5a5' }}>
                        {runResult.error_output}
                      </pre>
                    )}
                  </div>
                )}
                {submitResult && !isCompleted && (
                  <div className="bh-result-box">
                    <strong>Submission:</strong>{' '}
                    <span className={`badge ${submitResult.verdict === 'Accepted' ? 'badge-green' : 'badge-red'}`}>
                      {submitResult.verdict}
                    </span>{' '}
                    ({submitResult.passed_count}/{submitResult.total_count} total tests)
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    );
  }

  // ── ACTIVE SOLO HUNT WORKSPACE ──
  if (attempt) {
    const ch = attempt.challenge;
    const activeLang = attempt.language;
    const bufferKey = `${attempt.id}_${activeLang}`;
    const currentCode = Object.prototype.hasOwnProperty.call(codeBuffers, bufferKey)
      ? codeBuffers[bufferKey]
      : ch?.broken_code?.[activeLang] || '';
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
            Attempts: <strong>{attempt.attempts_count}</strong> · Hints Used: <strong>{attempt.hints_used}</strong>
          </div>
        </div>

        {isSolved && (
          <div className="bh-solved-banner">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                <CheckCircle2 size={24} style={{ color: '#34d399' }} />
                <div>
                  <h3 style={{ margin: 0 }}>Bug Squashed! +{attempt.score} pts</h3>
                  <div style={{ fontSize: '0.88rem', color: 'var(--text-muted)' }}>
                    Solved in {attempt.completion_seconds}s · {attempt.attempts_count} attempt(s)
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
              <pre className="bh-code-block">{ch.reference_solution[activeLang]}</pre>
            )}
          </div>
        )}

        <div className="bh-split-grid">
          <div className="bh-problem-panel">
            <div>
              <h3 style={{ margin: '0 0 0.4rem' }}>{ch?.title}</h3>
              <p style={{ margin: 0, lineHeight: 1.6 }}>{ch?.description}</p>
            </div>
            <div>
              <strong style={{ fontSize: '0.85rem', color: '#67e8f9' }}>Expected Behavior</strong>
              <p style={{ margin: '0.25rem 0 0', fontSize: '0.9rem', color: 'var(--text-muted)' }}>{ch?.expected_behavior}</p>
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
                  <div key={i} className="bh-hint-box"><strong>Hint {i + 1}:</strong> {h}</div>
                ))}
              </div>
            )}
            {!isSolved && hintsRemaining > 0 && (
              <button
                className="btn btn-secondary btn-sm"
                onClick={async () => {
                  setBusy(true);
                  try {
                    const updated = await bugHunterAPI.requestHint(attempt.id);
                    setAttempt(updated);
                    info('Hint unlocked (-10 pts).');
                  } catch (e) {
                    showError(e.message || 'Could not unlock hint.');
                  } finally {
                    setBusy(false);
                  }
                }}
                disabled={busy}
                style={{ alignSelf: 'flex-start' }}
              >
                <Lightbulb size={14} /> Request Hint (-10 pts) · {hintsRemaining} left
              </button>
            )}
          </div>

          <div className="bh-editor-panel">
            <div className="bh-toolbar">
              <span className="badge badge-green">
                <Bug size={13} style={{ marginRight: 4 }} /> Solo Hunt · {activeLang}
              </span>
              <button
                className="btn btn-secondary btn-sm"
                onClick={() => {
                  const broken = ch?.broken_code?.[activeLang] || '';
                  setCodeBuffers((prev) => ({ ...prev, [bufferKey]: broken }));
                  setRunResult(null);
                }}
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
                onChange={(val) => setCodeBuffers((prev) => ({ ...prev, [bufferKey]: val ?? '' }))}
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
                  onClick={async () => {
                    setRunning(true);
                    setRunResult(null);
                    try {
                      const res = await bugHunterAPI.runSamples(attempt.id, { language: activeLang, code: currentCode });
                      setRunResult(res);
                    } catch (e) {
                      showError(e.message || 'Sample run failed.');
                    } finally {
                      setRunning(false);
                    }
                  }}
                  disabled={running || submitting || isSolved}
                >
                  <Play size={15} /> {running ? 'Running...' : 'Run Code'}
                </button>
                <button
                  className="btn btn-primary"
                  onClick={async () => {
                    setSubmitting(true);
                    try {
                      const res = await bugHunterAPI.submitFix(attempt.id, { language: activeLang, code: currentCode });
                      setSubmitResult(res);
                      if (res.attempt) setAttempt(res.attempt);
                      if (res.verdict === 'Accepted') {
                        success(`Bug Squashed! +${res.score_breakdown?.total || 0} pts`);
                        loadData();
                      } else {
                        showError(`${res.verdict} (${res.passed_count}/${res.total_count} passed)`);
                      }
                    } catch (e) {
                      showError(e.message || 'Submission failed.');
                    } finally {
                      setSubmitting(false);
                    }
                  }}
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
                    ({runResult.passed_count}/{runResult.total_count} passed)
                  </div>
                )}
                {submitResult && !isSolved && (
                  <div className="bh-result-box">
                    <strong>Submission:</strong>{' '}
                    <span className="badge badge-red">{submitResult.verdict}</span>{' '}
                    ({submitResult.passed_count}/{submitResult.total_count} total tests)
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    );
  }

  const incomingDuels = duelMatches.filter(
    (m) => m.status === 'pending' && m.player_2?.id === user?.id
  );
  const incomingBlitz = blitzSessions.filter(
    (s) => s.status === 'pending' && s.player_2?.id === user?.id
  );
  const incomingBoss = bossMatches.filter(
    (m) => m.status === 'pending' && m.player_2?.id === user?.id
  );

  // ── BUG HUNTER LANDING PAGE ──
  return (
    <div className="bh-container">
      {/* Incoming Bug Blitz / Boss Hunt Challenges */}
      {(incomingBlitz.length > 0 || incomingBoss.length > 0) && (
        <div className="bh-card" style={{ borderColor: 'rgba(251, 191, 36, 0.45)' }}>
          <h3 style={{ margin: '0 0 0.75rem', display: 'flex', alignItems: 'center', gap: 8 }}>
            <Sparkles size={18} style={{ color: '#fbbf24' }} /> Incoming Blitz &amp; Boss Challenges
          </h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.55rem' }}>
            {incomingBlitz.map((s) => (
              <div key={s.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.6rem' }}>
                <div>
                  <strong>@{s.player_1?.username}</strong> invited you to <strong>Bug Blitz</strong> ({s.language})
                </div>
                <button
                  className="btn btn-primary btn-sm"
                  onClick={async () => {
                    const started = await bugHunterAPI.blitzAccept(s.id);
                    upsertBlitz(started);
                    setActiveBlitzId(started.id);
                  }}
                >
                  <Check size={14} /> Accept Blitz
                </button>
              </div>
            ))}
            {incomingBoss.map((m) => (
              <div key={m.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.6rem' }}>
                <div>
                  <strong>@{m.player_1?.username}</strong> invited you to <strong>Boss Hunt</strong> ({m.challenge?.title} · {m.language})
                </div>
                <button
                  className="btn btn-primary btn-sm"
                  onClick={async () => {
                    const started = await bugHunterAPI.bossAccept(m.id);
                    upsertBoss(started);
                    setActiveBossId(started.id);
                  }}
                >
                  <Check size={14} /> Accept Boss Hunt
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
      {/* Incoming 1v1 Bug Duels */}
      {incomingDuels.length > 0 && (
        <div className="bh-card" style={{ borderColor: 'rgba(56, 189, 248, 0.45)' }}>
          <h3 style={{ margin: '0 0 0.75rem', display: 'flex', alignItems: 'center', gap: 8 }}>
            <Sparkles size={18} style={{ color: '#38bdf8' }} /> Incoming 1v1 Bug Duels ({incomingDuels.length})
          </h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.55rem' }}>
            {incomingDuels.map((m) => (
              <div key={m.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.6rem' }}>
                <div>
                  <strong>@{m.player_1?.username}</strong> challenged you ·{' '}
                  <span className={`badge ${getDiffBadge(m.difficulty)}`}>{m.difficulty}</span>{' '}
                  <span className="badge badge-purple">{m.category}</span>{' '}
                  <span className="badge badge-blue">{m.language}</span>
                </div>
                <div style={{ display: 'flex', gap: '0.5rem' }}>
                  <button
                    className="btn btn-primary btn-sm"
                    onClick={async () => {
                      setBusy(true);
                      try {
                        const started = await bugHunterAPI.duelAccept(m.id);
                        upsertDuel(started);
                        setActiveDuelId(started.id);
                      } catch (e) {
                        showError(e.message || 'Accept failed.');
                      } finally {
                        setBusy(false);
                      }
                    }}
                    disabled={busy}
                  >
                    <Check size={14} /> Accept
                  </button>
                  <button
                    className="btn btn-danger btn-sm"
                    onClick={async () => {
                      setBusy(true);
                      try {
                        const dec = await bugHunterAPI.duelDecline(m.id);
                        upsertDuel(dec);
                      } catch (e) {
                        showError(e.message || 'Decline failed.');
                      } finally {
                        setBusy(false);
                      }
                    }}
                    disabled={busy}
                  >
                    <X size={14} /> Decline
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 4 Game Modes + Daily Challenge Banner */}
      <div className="bh-card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem', borderColor: 'rgba(56, 189, 248, 0.35)' }}>
        <div>
          <strong style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: '1.02rem' }}>
            <Calendar size={17} style={{ color: '#38bdf8' }} /> Daily Bug Challenge
          </strong>
          <span style={{ fontSize: '0.86rem', color: 'var(--text-muted)' }}>
            One shared debugging challenge every day for all members.
          </span>
        </div>
        <button className="btn btn-primary btn-sm" onClick={() => setShowDaily(true)}>
          <Calendar size={14} /> Open Daily Challenge
        </button>
      </div>

      <div className="bh-modes-grid">
        <div
          className="bh-mode-card active"
          role="button"
          tabIndex={0}
          onClick={() => scrollToLauncher('bh-launcher-solo')}
          onKeyDown={(e) => e.key === 'Enter' && scrollToLauncher('bh-launcher-solo')}
        >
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

        <div
          className="bh-mode-card active"
          role="button"
          tabIndex={0}
          onClick={() => scrollToLauncher('bh-launcher-duel')}
          onKeyDown={(e) => e.key === 'Enter' && scrollToLauncher('bh-launcher-duel')}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <strong style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <Swords size={17} style={{ color: '#38bdf8' }} /> 1v1 Bug Duel
            </strong>
            <span className="badge badge-green">Playable</span>
          </div>
          <p style={{ margin: 0, fontSize: '0.85rem', color: 'var(--text-muted)' }}>
            Real-time head-to-head debugging duels with synchronized 5:00 timer and queue matchmaking.
          </p>
        </div>

        <div
          className="bh-mode-card active"
          role="button"
          tabIndex={0}
          onClick={() => scrollToLauncher('bh-launcher-blitz')}
          onKeyDown={(e) => e.key === 'Enter' && scrollToLauncher('bh-launcher-blitz')}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <strong style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <Zap size={17} style={{ color: '#fbbf24' }} /> Bug Blitz
            </strong>
            <span className="badge badge-green">Playable</span>
          </div>
          <p style={{ margin: 0, fontSize: '0.85rem', color: 'var(--text-muted)' }}>
            Timed 4:00 multi-round debugging sprints with consecutive streak multipliers.
          </p>
        </div>

        <div
          className="bh-mode-card active"
          role="button"
          tabIndex={0}
          onClick={() => scrollToLauncher('bh-launcher-boss')}
          onKeyDown={(e) => e.key === 'Enter' && scrollToLauncher('bh-launcher-boss')}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <strong style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <ShieldAlert size={17} style={{ color: '#f87171' }} /> Boss Hunt
            </strong>
            <span className="badge badge-green">Playable</span>
          </div>
          <p style={{ margin: 0, fontSize: '0.85rem', color: 'var(--text-muted)' }}>
            Large multi-bug programs requiring full system fixes and special achievements.
          </p>
        </div>
      </div>

      {/* Solo Hunt + 1v1 Bug Duel Launchers */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '1.25rem' }}>
        <div className="bh-card" id="bh-launcher-solo">
          <h3 style={{ margin: '0 0 0.35rem', display: 'flex', alignItems: 'center', gap: 8 }}>
            <Flame size={18} style={{ color: '#34d399' }} /> Start Solo Hunt
          </h3>
          <div className="bh-form-grid">
            <div className="bh-field">
              <label>Difficulty</label>
              <select className="bh-select" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
                {meta.difficulties.map((d) => <option key={d} value={d}>{d}</option>)}
              </select>
            </div>
            <div className="bh-field">
              <label>Bug Category</label>
              <select className="bh-select" value={category} onChange={(e) => setCategory(e.target.value)}>
                {meta.categories.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div className="bh-field">
              <label>Language</label>
              <select className="bh-select" value={language} onChange={(e) => setLanguage(e.target.value)}>
                {meta.languages.map((lang) => (
                  <option key={lang.id} value={lang.id} disabled={!lang.available}>
                    {lang.label}{lang.available ? '' : ' (Compiler Unavailable)'}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <button className="btn btn-primary" onClick={handleStartSolo} disabled={busy}>
            <Play size={15} /> Launch Solo Hunt
          </button>
        </div>

        <div className="bh-card" id="bh-launcher-duel">
          <h3 style={{ margin: '0 0 0.35rem', display: 'flex', alignItems: 'center', gap: 8 }}>
            <Swords size={18} style={{ color: '#38bdf8' }} /> 1v1 Bug Duel
          </h3>
          <div className="bh-form-grid">
            <div className="bh-field">
              <label>Opponent (for Friend Challenge)</label>
              <select className="bh-select" value={duelOppId} onChange={(e) => setDuelOppId(e.target.value)}>
                <option value="">Select member...</option>
                {members.filter((m) => m.id !== user?.id).map((m) => (
                  <option key={m.id} value={m.id}>@{m.username} ({m.display_name})</option>
                ))}
              </select>
            </div>
            <div className="bh-field">
              <label>Difficulty</label>
              <select className="bh-select" value={duelDiff} onChange={(e) => setDuelDiff(e.target.value)}>
                {meta.difficulties.map((d) => <option key={d} value={d}>{d}</option>)}
              </select>
            </div>
            <div className="bh-field">
              <label>Category</label>
              <select className="bh-select" value={duelCat} onChange={(e) => setDuelCat(e.target.value)}>
                {meta.categories.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div className="bh-field">
              <label>Language</label>
              <select className="bh-select" value={duelLang} onChange={(e) => setDuelLang(e.target.value)}>
                {meta.languages.map((lang) => (
                  <option key={lang.id} value={lang.id} disabled={!lang.available}>
                    {lang.label}{lang.available ? '' : ' (Unavailable)'}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
            <button className="btn btn-primary" onClick={handleSendDuelChallenge} disabled={busy}>
              <Send size={15} /> Challenge Friend
            </button>
            {inQueue ? (
              <button className="btn btn-danger" onClick={handleLeaveQueue} disabled={busy}>
                <X size={15} /> Leave Duel Queue
              </button>
            ) : (
              <button className="btn btn-secondary" onClick={handleJoinQueue} disabled={busy}>
                <Users size={15} /> Quick Match Queue
              </button>
            )}
          </div>
        </div>

        {/* Bug Blitz Launcher */}
        <div className="bh-card" id="bh-launcher-blitz">
          <h3 style={{ margin: '0 0 0.35rem', display: 'flex', alignItems: 'center', gap: 8 }}>
            <Zap size={18} style={{ color: '#fbbf24' }} /> Bug Blitz (4:00 Sprint)
          </h3>
          <div className="bh-form-grid">
            <div className="bh-field">
              <label>Language</label>
              <select className="bh-select" value={blitzLang} onChange={(e) => setBlitzLang(e.target.value)}>
                {meta.languages.map((lang) => (
                  <option key={lang.id} value={lang.id} disabled={!lang.available}>
                    {lang.label}{lang.available ? '' : ' (Unavailable)'}
                  </option>
                ))}
              </select>
            </div>
            <div className="bh-field">
              <label>Opponent (Optional 1v1)</label>
              <select className="bh-select" value={blitzOppId} onChange={(e) => setBlitzOppId(e.target.value)}>
                <option value="">Solo Sprint</option>
                {members.filter((m) => m.id !== user?.id).map((m) => (
                  <option key={m.id} value={m.id}>@{m.username}</option>
                ))}
              </select>
            </div>
          </div>
          <button
            className="btn btn-primary"
            onClick={async () => {
              setBusy(true);
              try {
                const sess = await bugHunterAPI.blitzStart({
                  language: blitzLang,
                  opponentId: blitzOppId || null,
                });
                upsertBlitz(sess);
                if (!blitzOppId) setActiveBlitzId(sess.id);
                else success('Bug Blitz challenge sent!');
              } catch (e) {
                showError(e.message || 'Failed to start Bug Blitz.');
              } finally {
                setBusy(false);
              }
            }}
            disabled={busy}
          >
            <Zap size={15} /> {blitzOppId ? 'Challenge to Bug Blitz' : 'Start Solo Bug Blitz'}
          </button>
        </div>

        {/* Boss Hunt Launcher */}
        <div className="bh-card" id="bh-launcher-boss">
          <h3 style={{ margin: '0 0 0.35rem', display: 'flex', alignItems: 'center', gap: 8 }}>
            <ShieldAlert size={18} style={{ color: '#f87171' }} /> Boss Hunt (Multi-Bug)
          </h3>
          <div className="bh-form-grid">
            <div className="bh-field">
              <label>Difficulty</label>
              <select className="bh-select" value={bossDiff} onChange={(e) => setBossDiff(e.target.value)}>
                {meta.difficulties.map((d) => <option key={d} value={d}>{d}</option>)}
              </select>
            </div>
            <div className="bh-field">
              <label>Language</label>
              <select className="bh-select" value={bossLang} onChange={(e) => setBossLang(e.target.value)}>
                {meta.languages.map((lang) => (
                  <option key={lang.id} value={lang.id} disabled={!lang.available}>
                    {lang.label}{lang.available ? '' : ' (Unavailable)'}
                  </option>
                ))}
              </select>
            </div>
            <div className="bh-field">
              <label>Opponent (Optional 1v1)</label>
              <select className="bh-select" value={bossOppId} onChange={(e) => setBossOppId(e.target.value)}>
                <option value="">Solo Boss Hunt</option>
                {members.filter((m) => m.id !== user?.id).map((m) => (
                  <option key={m.id} value={m.id}>@{m.username}</option>
                ))}
              </select>
            </div>
          </div>
          <button
            className="btn btn-primary"
            onClick={async () => {
              setBusy(true);
              try {
                const m = await bugHunterAPI.bossStart({
                  language: bossLang,
                  difficulty: bossDiff,
                  opponentId: bossOppId || null,
                });
                upsertBoss(m);
                if (!bossOppId) setActiveBossId(m.id);
                else success('Boss Hunt challenge sent!');
              } catch (e) {
                showError(e.message || 'Failed to start Boss Hunt.');
              } finally {
                setBusy(false);
              }
            }}
            disabled={busy}
          >
            <ShieldAlert size={15} /> {bossOppId ? 'Challenge to Boss Hunt' : 'Start Solo Boss Hunt'}
          </button>
        </div>
      </div>

      {/* Personal Stats & Achievements */}
      {stats && (
        <div className="bh-card">
          <h3 style={{ margin: '0 0 0.75rem', display: 'flex', alignItems: 'center', gap: 8 }}>
            <Trophy size={18} style={{ color: '#fbbf24' }} /> Personal Bug Hunter Stats
          </h3>
          <div style={{ display: 'flex', gap: '1.5rem', flexWrap: 'wrap', fontSize: '0.92rem' }}>
            <div>Solo Solved: <strong>{stats.solo_completed}</strong></div>
            <div>Duels: <strong>{stats.duel_matches || 0} ({stats.duel_wins || 0}W / {stats.duel_losses || 0}L / {stats.duel_draws || 0}D)</strong></div>
            <div>Blitz Best: <strong>{stats.blitz_best_score || 0} pts</strong></div>
            <div>Boss Clears: <strong>{stats.boss_completions || 0}</strong></div>
            <div>Total Score: <strong>{stats.total_score} pts</strong></div>
            <div>Highest Score: <strong>{stats.highest_score} pts</strong></div>
            <div>Accuracy: <strong>{stats.accuracy}%</strong></div>
            <div>Favourite Language: <strong>{stats.favourite_language || '—'}</strong></div>
          </div>
          {achievements?.catalogue?.length > 0 && (
            <div style={{ marginTop: '0.85rem', display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
              {achievements.catalogue.map((a) => {
                const earned = achievements.unlocked?.includes(a.id);
                return (
                  <span
                    key={a.id}
                    className={`badge ${earned ? 'badge-amber' : 'badge-blue'}`}
                    style={{ opacity: earned ? 1 : 0.45 }}
                    title={a.desc}
                  >
                    <Award size={12} style={{ marginRight: 4 }} />
                    {a.id}
                  </span>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* Duel History */}
      {duelMatches.length > 0 && (
        <div className="bh-card">
          <h3 style={{ margin: '0 0 0.75rem' }}>1v1 Bug Duel Matches</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.55rem' }}>
            {duelMatches.map((m) => (
              <div
                key={m.id}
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
                  <strong>{m.challenge?.title}</strong> · @{m.player_1?.username} vs @{m.player_2?.username} ·{' '}
                  <span className="badge badge-blue">{m.status}</span>
                </div>
                <button className="btn btn-secondary btn-sm" onClick={() => setActiveDuelId(m.id)}>
                  {m.status === 'active' ? 'Enter Duel' : 'View Results'}
                </button>
              </div>
            ))}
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
