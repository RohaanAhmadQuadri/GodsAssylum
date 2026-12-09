/**
 * GOD'S ASSYLUM — Code Golf Arena
 * Multiplayer 1v1 & Solo Practice where the shortest valid solution wins.
 */
import React, { useState, useEffect, useCallback, useMemo } from 'react';
import Editor from '@monaco-editor/react';
import {
  Award,
  Check,
  Clock,
  Code2,
  Flag,
  Play,
  RotateCcw,
  Send,
  Sparkles,
  Swords,
  Trophy,
  Users,
  X,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { codeGolfAPI } from '../../services/api';
import useChatSocket from '../../hooks/useChatSocket';
import LoadingSpinner from '../LoadingSpinner';
import '../../styles/code_golf.css';

const MONACO_LANG_MAP = {
  python: 'python',
  javascript: 'javascript',
  java: 'java',
  cpp: 'cpp',
};

function countNormalizedChars(code) {
  if (!code) return 0;
  return code.replace(/\r\n/g, '\n').replace(/\r/g, '\n').length;
}

function formatCountdown(secs) {
  const s = Math.max(0, Number(secs) || 0);
  const m = Math.floor(s / 60);
  const rem = s % 60;
  return `${String(m).padStart(2, '0')}:${String(rem).padStart(2, '0')}`;
}

function getDifficultyBadgeClass(diff) {
  if (diff === 'Easy') return 'badge-green';
  if (diff === 'Medium') return 'badge-amber';
  if (diff === 'Hard') return 'badge-red';
  return 'badge-blue';
}

export default function CodeGolfArena({
  members = [],
  initialMatchId = null,
  onReturnToArena,
}) {
  const { user } = useAuth();
  const { success, error: showError, info } = useToast();

  const [meta, setMeta] = useState({
    difficulties: ['Any', 'Easy', 'Medium', 'Hard'],
    topics: ['Any', 'Arrays', 'Strings', 'Mathematics', 'Searching', 'Sorting', 'Hashing', 'Recursion', 'Dynamic Programming', 'Bit Manipulation', 'Basic Algorithms'],
    languages: [
      { id: 'python', label: 'Python 3' },
      { id: 'javascript', label: 'JavaScript' },
      { id: 'java', label: 'Java' },
      { id: 'cpp', label: 'C++ 17' },
    ],
    default_duration_seconds: 300,
  });

  const [matches, setMatches] = useState([]);
  const [myStats, setMyStats] = useState(null);
  const [selectedMatchId, setSelectedMatchId] = useState(initialMatchId);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  // Multiplayer Challenge Form
  const [chOpponentId, setChOpponentId] = useState('');
  const [chDifficulty, setChDifficulty] = useState('Easy');
  const [chTopic, setChTopic] = useState('Any');

  // Solo Practice Form
  const [soloDifficulty, setSoloDifficulty] = useState('Any');
  const [soloTopic, setSoloTopic] = useState('Any');

  // Editor State
  const [language, setLanguage] = useState('python');
  const [codeBuffers, setCodeBuffers] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [countdown, setCountdown] = useState(0);

  const upsertMatch = useCallback((updated) => {
    if (!updated?.id) return;
    setMatches((prev) => {
      const idx = prev.findIndex((m) => m.id === updated.id);
      if (idx === -1) return [updated, ...prev];
      const next = [...prev];
      next[idx] = updated;
      return next;
    });
  }, []);

  const loadAll = useCallback(async () => {
    try {
      const [metaData, matchList, statsData] = await Promise.all([
        codeGolfAPI.getMeta(),
        codeGolfAPI.listMatches(),
        codeGolfAPI.getMyStats(),
      ]);
      setMeta(metaData);
      setMatches(Array.isArray(matchList) ? matchList : []);
      setMyStats(statsData);
    } catch (err) {
      showError(err.message || 'Failed to load Code Golf.');
    } finally {
      setLoading(false);
    }
  }, [showError]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const activeMatch = useMemo(
    () => matches.find((m) => m.id === selectedMatchId) || null,
    [matches, selectedMatchId]
  );

  // WebSocket synchronization — auto-enter match on accept, live submit/finish updates
  const handleWsMessage = useCallback(
    (msg) => {
      if (!msg?.type) return;
      if (msg.type === 'code_golf_challenge' && msg.match) {
        upsertMatch(msg.match);
        info(`Code Golf challenge from @${msg.match.player_1?.username}!`);
      } else if (msg.type === 'code_golf_started' && msg.match) {
        upsertMatch(msg.match);
        setSelectedMatchId(msg.match.id);
        success('Code Golf match started! Shortest valid code wins.');
      } else if (msg.type === 'code_golf_declined' && msg.match) {
        upsertMatch(msg.match);
        info('Code Golf challenge was declined or cancelled.');
      } else if (msg.type === 'code_golf_submitted' && msg.match) {
        upsertMatch(msg.match);
        if (msg.submitted_by !== user?.id) {
          info('Opponent has locked in their submission!');
        }
      } else if (msg.type === 'code_golf_finished' && msg.match) {
        upsertMatch(msg.match);
        codeGolfAPI.getMyStats().then(setMyStats).catch(() => {});
      }
    },
    [upsertMatch, user?.id, info, success]
  );

  useChatSocket(handleWsMessage);

  // Server-authoritative synchronized countdown timer
  useEffect(() => {
    if (!activeMatch || activeMatch.mode !== 'multiplayer' || activeMatch.status !== 'active') {
      setCountdown(0);
      return;
    }

    const computeRemaining = () => {
      if (activeMatch.expires_at) {
        const diff = Math.floor((new Date(activeMatch.expires_at).getTime() - Date.now()) / 1000);
        return Math.max(0, diff);
      }
      return Math.max(0, Number(activeMatch.remaining_seconds || 0));
    };

    setCountdown(computeRemaining());
    const interval = setInterval(() => {
      const rem = computeRemaining();
      setCountdown(rem);
      if (rem <= 0) {
        clearInterval(interval);
        codeGolfAPI
          .getMatch(activeMatch.id)
          .then((fresh) => upsertMatch(fresh))
          .catch(() => {});
      }
    }, 1000);

    return () => clearInterval(interval);
  }, [activeMatch, upsertMatch]);

  // Refresh match state on reconnection / selection
  useEffect(() => {
    if (!selectedMatchId) return;
    codeGolfAPI
      .getMatch(selectedMatchId)
      .then((fresh) => upsertMatch(fresh))
      .catch(() => {});
  }, [selectedMatchId, upsertMatch]);

  const bufferKey = activeMatch ? `${activeMatch.id}_${language}` : '';
  const currentCode = useMemo(() => {
    if (!activeMatch) return '';
    if (Object.prototype.hasOwnProperty.call(codeBuffers, bufferKey)) {
      return codeBuffers[bufferKey];
    }
    return activeMatch.problem?.starter_code?.[language] || '';
  }, [activeMatch, bufferKey, codeBuffers, language]);

  const liveCharCount = useMemo(() => countNormalizedChars(currentCode), [currentCode]);

  const handleCodeChange = (val) => {
    if (!bufferKey) return;
    setCodeBuffers((prev) => ({ ...prev, [bufferKey]: val ?? '' }));
  };

  const handleResetCode = () => {
    if (!activeMatch || !bufferKey) return;
    const starter = activeMatch.problem?.starter_code?.[language] || '';
    setCodeBuffers((prev) => ({ ...prev, [bufferKey]: starter }));
  };

  const handleSendChallenge = async () => {
    if (!chOpponentId) {
      showError('Select an opponent first.');
      return;
    }
    setBusy(true);
    try {
      const created = await codeGolfAPI.challenge({
        opponentId: chOpponentId,
        difficulty: chDifficulty,
        topic: chTopic,
        durationSeconds: 300,
      });
      upsertMatch(created);
      success('Code Golf challenge sent! Waiting for opponent to accept.');
    } catch (err) {
      showError(err.message || 'Failed to send challenge.');
    } finally {
      setBusy(false);
    }
  };

  const handleAccept = async (matchId) => {
    setBusy(true);
    try {
      const started = await codeGolfAPI.accept(matchId);
      upsertMatch(started);
      setSelectedMatchId(started.id);
    } catch (err) {
      showError(err.message || 'Failed to accept challenge.');
    } finally {
      setBusy(false);
    }
  };

  const handleDecline = async (matchId) => {
    setBusy(true);
    try {
      const updated = await codeGolfAPI.decline(matchId);
      upsertMatch(updated);
    } catch (err) {
      showError(err.message || 'Failed to decline challenge.');
    } finally {
      setBusy(false);
    }
  };

  const handleStartSolo = async () => {
    setBusy(true);
    try {
      const soloMatch = await codeGolfAPI.startSolo({
        difficulty: soloDifficulty,
        topic: soloTopic,
      });
      upsertMatch(soloMatch);
      setSelectedMatchId(soloMatch.id);
    } catch (err) {
      showError(err.message || 'Failed to start Solo Practice.');
    } finally {
      setBusy(false);
    }
  };

  const handleSubmit = async () => {
    if (!activeMatch || !currentCode.trim()) {
      showError('Write a solution before submitting.');
      return;
    }
    setSubmitting(true);
    try {
      const res = await codeGolfAPI.submit(activeMatch.id, {
        language,
        code: currentCode,
      });
      if (res.match) {
        upsertMatch(res.match);
      }
      const sub = res.submission;
      if (sub?.verdict === 'Accepted') {
        success(`Accepted! (${sub.char_count} characters)`);
      } else {
        showError(`${sub?.verdict || 'Rejected'} (${sub?.passed_count ?? 0}/${sub?.total_count ?? 0} cases)`);
      }
      codeGolfAPI.getMyStats().then(setMyStats).catch(() => {});
    } catch (err) {
      showError(err.message || 'Submission failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleForfeit = async () => {
    if (!activeMatch) return;
    setBusy(true);
    try {
      const updated = await codeGolfAPI.forfeit(activeMatch.id);
      upsertMatch(updated);
    } catch (err) {
      showError(err.message || 'Failed to forfeit.');
    } finally {
      setBusy(false);
    }
  };

  if (loading) {
    return <LoadingSpinner text="Loading Code Golf Arena..." />;
  }

  const incomingChallenges = matches.filter(
    (m) => m.mode === 'multiplayer' && m.status === 'pending' && m.player_2?.id === user?.id
  );
  const myActiveOrRecent = matches.filter((m) => m.status !== 'pending' || m.player_1?.id === user?.id);

  // ── ACTIVE OR COMPLETED MATCH VIEW ──
  if (activeMatch) {
    const prob = activeMatch.problem;
    const isMultiplayer = activeMatch.mode === 'multiplayer';
    const isCompleted = activeMatch.status === 'completed';
    const mySub = activeMatch.submissions?.find((s) => s.user_id === user?.id) || null;
    const oppUser =
      activeMatch.player_1?.id === user?.id ? activeMatch.player_2 : activeMatch.player_1;
    const oppSubmitted =
      activeMatch.player_1?.id === user?.id
        ? activeMatch.player_2_submitted
        : activeMatch.player_1_submitted;
    const winnerUser =
      activeMatch.winner_id === activeMatch.player_1?.id
        ? activeMatch.player_1
        : activeMatch.winner_id === activeMatch.player_2?.id
        ? activeMatch.player_2
        : null;

    const p1Sub = activeMatch.submissions?.find((s) => s.user_id === activeMatch.player_1?.id);
    const p2Sub = activeMatch.submissions?.find((s) => s.user_id === activeMatch.player_2?.id);

    return (
      <div className="cg-container">
        {/* Top Match Bar */}
        <div className="cg-workspace-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
            <button
              className="btn btn-secondary btn-sm"
              onClick={() => setSelectedMatchId(null)}
            >
              Back to Code Golf
            </button>
            <strong style={{ fontSize: '1.05rem' }}>{prob?.title}</strong>
            <span className={`badge ${getDifficultyBadgeClass(prob?.difficulty)}`}>
              {prob?.difficulty}
            </span>
            <span className="badge badge-blue">{prob?.topic}</span>
            <span className="badge badge-purple">
              {isMultiplayer ? `1v1 vs @${oppUser?.username || 'Opponent'}` : 'Solo Practice'}
            </span>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
            {isMultiplayer && activeMatch.status === 'active' && (
              <>
                <span className={`cg-timer-pill ${countdown <= 30 ? 'urgent' : ''}`}>
                  <Clock size={15} />
                  {formatCountdown(countdown)}
                </span>
                <span className={`badge ${oppSubmitted ? 'badge-green' : 'badge-amber'}`}>
                  {oppSubmitted ? 'Opponent Submitted' : 'Opponent Coding'}
                </span>
                <button
                  className="btn btn-danger btn-sm"
                  onClick={handleForfeit}
                  disabled={busy}
                >
                  <Flag size={14} /> Forfeit
                </button>
              </>
            )}
          </div>
        </div>

        {/* Results Screen when Completed */}
        {isCompleted && (
          <div className="cg-results-banner">
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.75rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
                <Trophy size={24} style={{ color: '#fbbf24' }} />
                <div>
                  <h3 style={{ margin: 0 }}>
                    {activeMatch.is_draw
                      ? 'Match Draw'
                      : winnerUser
                      ? `Winner: @${winnerUser.username}`
                      : 'Match Completed'}
                  </h3>
                  <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '0.9rem' }}>
                    {activeMatch.win_reason}
                  </p>
                </div>
              </div>

              <div style={{ display: 'flex', gap: '0.55rem', flexWrap: 'wrap' }}>
                {isMultiplayer && oppUser ? (
                  <button
                    className="btn btn-primary btn-sm"
                    onClick={async () => {
                      setBusy(true);
                      try {
                        const rematch = await codeGolfAPI.challenge({
                          opponentId: oppUser.id,
                          difficulty: activeMatch.difficulty || 'Easy',
                          topic: activeMatch.topic || 'Any',
                          durationSeconds: 300,
                        });
                        upsertMatch(rematch);
                        setSelectedMatchId(null);
                        success(`Rematch challenge sent to @${oppUser.username}!`);
                      } catch (err) {
                        showError(err.message || 'Failed to send rematch.');
                      } finally {
                        setBusy(false);
                      }
                    }}
                    disabled={busy}
                  >
                    <RotateCcw size={14} /> Play Again
                  </button>
                ) : (
                  <button
                    className="btn btn-primary btn-sm"
                    onClick={handleStartSolo}
                    disabled={busy}
                  >
                    <Play size={14} /> Play Again
                  </button>
                )}
                <button
                  className="btn btn-secondary btn-sm"
                  onClick={() => setSelectedMatchId(null)}
                >
                  <Swords size={14} /> Challenge Another Player
                </button>
                {onReturnToArena && (
                  <button className="btn btn-secondary btn-sm" onClick={onReturnToArena}>
                    Return to Arena
                  </button>
                )}
              </div>
            </div>

            {isMultiplayer && (
              <div className="cg-compare-grid">
                {[
                  { player: activeMatch.player_1, sub: p1Sub },
                  { player: activeMatch.player_2, sub: p2Sub },
                ].map(({ player, sub }, idx) => (
                  <div key={player?.id || idx} className="cg-card">
                    <div className="cg-card-header">
                      <strong>@{player?.username}</strong>
                      <span className={`badge ${sub?.verdict === 'Accepted' ? 'badge-green' : 'badge-red'}`}>
                        {sub ? `${sub.verdict} (${sub.passed_count}/${sub.total_count})` : 'No Submission'}
                      </span>
                    </div>
                    <div style={{ fontSize: '0.9rem', marginBottom: '0.6rem', color: 'var(--text-muted)' }}>
                      {sub ? (
                        <>
                          <strong>{sub.char_count} chars</strong> · {sub.language} · Submitted{' '}
                          {sub.created_at ? new Date(sub.created_at).toLocaleTimeString() : ''}
                        </>
                      ) : (
                        'Did not submit before timer expired.'
                      )}
                    </div>
                    {sub?.code && <pre className="cg-code-preview">{sub.code}</pre>}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Problem + Code Editor Split */}
        <div className="cg-split-grid">
          <div className="cg-problem-panel">
            <h3 style={{ margin: 0 }}>{prob?.title}</h3>
            <p style={{ margin: 0, lineHeight: 1.6, whiteSpace: 'pre-wrap' }}>{prob?.description}</p>

            <div>
              <strong style={{ fontSize: '0.85rem', color: '#67e8f9' }}>Input Format</strong>
              <p style={{ margin: '0.25rem 0 0', fontSize: '0.9rem', color: 'var(--text-muted)' }}>
                {prob?.input_format}
              </p>
            </div>

            <div>
              <strong style={{ fontSize: '0.85rem', color: '#67e8f9' }}>Output Format</strong>
              <p style={{ margin: '0.25rem 0 0', fontSize: '0.9rem', color: 'var(--text-muted)' }}>
                {prob?.output_format}
              </p>
            </div>

            <div>
              <strong style={{ fontSize: '0.85rem', color: '#67e8f9' }}>Examples</strong>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', marginTop: '0.35rem' }}>
                {prob?.examples?.map((ex, i) => (
                  <div key={i} className="cg-example-box">
                    <div><strong>Input:</strong> <code>{ex.input}</code></div>
                    <div><strong>Output:</strong> <code>{ex.output}</code></div>
                    {ex.explanation && (
                      <div style={{ color: 'var(--text-muted)', marginTop: '0.2rem' }}>
                        {ex.explanation}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>

            <div>
              <strong style={{ fontSize: '0.85rem', color: '#67e8f9' }}>Constraints</strong>
              <ul style={{ margin: '0.35rem 0 0', paddingLeft: '1.2rem', fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                {prob?.constraints?.map((c, i) => (
                  <li key={i}>{c}</li>
                ))}
              </ul>
            </div>
          </div>

          <div className="cg-editor-panel">
            <div className="cg-editor-toolbar">
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
                <select
                  className="cg-select"
                  style={{ width: 'auto', minWidth: '150px' }}
                  value={language}
                  onChange={(e) => setLanguage(e.target.value)}
                  disabled={isCompleted || (isMultiplayer && Boolean(mySub))}
                >
                  {meta.languages.map((lang) => (
                    <option key={lang.id} value={lang.id}>
                      {lang.label}
                    </option>
                  ))}
                </select>
                <span className="cg-char-badge" data-testid="live-char-counter">
                  <Code2 size={14} />
                  {liveCharCount} chars
                </span>
              </div>

              <button
                className="btn btn-secondary btn-sm"
                onClick={handleResetCode}
                disabled={isCompleted || (isMultiplayer && Boolean(mySub))}
              >
                <RotateCcw size={14} /> Reset Code
              </button>
            </div>

            <div style={{ height: '420px', width: '100%' }}>
              <Editor
                height="420px"
                language={MONACO_LANG_MAP[language] || 'python'}
                theme="vs-dark"
                value={currentCode}
                onChange={handleCodeChange}
                options={{
                  minimap: { enabled: false },
                  fontSize: 14,
                  tabSize: 4,
                  insertSpaces: true,
                  automaticLayout: true,
                  readOnly: isCompleted || (isMultiplayer && Boolean(mySub)),
                }}
              />
            </div>

            <div className="cg-editor-footer">
              <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                Language: <strong>{language}</strong> · Length: <strong>{liveCharCount}</strong> chars
                {mySub && (
                  <span style={{ marginLeft: '0.75rem' }}>
                    · Last Verdict: <strong>{mySub.verdict}</strong> ({mySub.passed_count}/{mySub.total_count})
                  </span>
                )}
              </div>

              <button
                className="btn btn-primary"
                onClick={handleSubmit}
                disabled={submitting || isCompleted || (isMultiplayer && Boolean(mySub))}
              >
                <Send size={15} />
                {submitting
                  ? 'Judging...'
                  : isMultiplayer && mySub
                  ? 'Submitted'
                  : 'Submit Solution'}
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // ── LOBBY VIEW ──
  return (
    <div className="cg-container">
      {/* Incoming Challenges */}
      {incomingChallenges.length > 0 && (
        <div className="cg-card" style={{ borderColor: 'rgba(139, 92, 246, 0.45)' }}>
          <div className="cg-card-header">
            <div className="cg-card-title">
              <Sparkles size={18} style={{ color: '#a78bfa' }} />
              Incoming Code Golf Challenges ({incomingChallenges.length})
            </div>
          </div>
          <div className="cg-match-list">
            {incomingChallenges.map((m) => (
              <div key={m.id} className="cg-match-row">
                <div>
                  <strong>@{m.player_1?.username}</strong> challenged you ·{' '}
                  <span className={`badge ${getDifficultyBadgeClass(m.difficulty)}`}>
                    {m.difficulty}
                  </span>{' '}
                  <span className="badge badge-blue">{m.topic}</span>
                </div>
                <div style={{ display: 'flex', gap: '0.5rem' }}>
                  <button
                    className="btn btn-primary btn-sm"
                    onClick={() => handleAccept(m.id)}
                    disabled={busy}
                  >
                    <Check size={14} /> Accept
                  </button>
                  <button
                    className="btn btn-danger btn-sm"
                    onClick={() => handleDecline(m.id)}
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

      <div className="cg-lobby-grid">
        {/* Multiplayer 1v1 Card */}
        <div className="cg-card">
          <div className="cg-card-header">
            <div className="cg-card-title">
              <Swords size={18} style={{ color: '#38bdf8' }} />
              Multiplayer Code Golf (1v1)
            </div>
            <span className="badge badge-blue">5:00 Timer</span>
          </div>
          <p style={{ margin: '0 0 1rem', fontSize: '0.88rem', color: 'var(--text-muted)' }}>
            Challenge an inner-circle member. Shortest accepted source code wins.
          </p>

          <div className="cg-form-grid">
            <div className="cg-field">
              <label>Opponent</label>
              <select
                className="cg-select"
                value={chOpponentId}
                onChange={(e) => setChOpponentId(e.target.value)}
              >
                <option value="">Select member...</option>
                {members
                  .filter((m) => m.id !== user?.id)
                  .map((m) => (
                    <option key={m.id} value={m.id}>
                      @{m.username} ({m.display_name})
                    </option>
                  ))}
              </select>
            </div>
            <div className="cg-field">
              <label>Difficulty</label>
              <select
                className="cg-select"
                value={chDifficulty}
                onChange={(e) => setChDifficulty(e.target.value)}
              >
                {meta.difficulties.map((d) => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
            </div>
            <div className="cg-field">
              <label>Topic</label>
              <select
                className="cg-select"
                value={chTopic}
                onChange={(e) => setChTopic(e.target.value)}
              >
                {meta.topics.map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
            </div>
          </div>

          <button className="btn btn-primary" onClick={handleSendChallenge} disabled={busy}>
            <Send size={15} /> Send Code Golf Challenge
          </button>
        </div>

        {/* Solo Practice Card */}
        <div className="cg-card">
          <div className="cg-card-header">
            <div className="cg-card-title">
              <Code2 size={18} style={{ color: '#a78bfa' }} />
              Solo Practice
            </div>
            <span className="badge badge-purple">Personal Records</span>
          </div>
          <p style={{ margin: '0 0 1rem', fontSize: '0.88rem', color: 'var(--text-muted)' }}>
            Practice trimming your solution down to the fewest characters and set personal bests.
          </p>

          <div className="cg-form-grid">
            <div className="cg-field">
              <label>Difficulty</label>
              <select
                className="cg-select"
                value={soloDifficulty}
                onChange={(e) => setSoloDifficulty(e.target.value)}
              >
                {meta.difficulties.map((d) => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
            </div>
            <div className="cg-field">
              <label>Topic</label>
              <select
                className="cg-select"
                value={soloTopic}
                onChange={(e) => setSoloTopic(e.target.value)}
              >
                {meta.topics.map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
            </div>
          </div>

          <button className="btn btn-primary" onClick={handleStartSolo} disabled={busy}>
            <Play size={15} /> Start Random Problem
          </button>
        </div>
      </div>

      {/* Personal Stats & Records */}
      {myStats && (
        <div className="cg-card">
          <div className="cg-card-header">
            <div className="cg-card-title">
              <Award size={18} style={{ color: '#fbbf24' }} />
              Your Code Golf Profile
            </div>
          </div>
          <div style={{ display: 'flex', gap: '1.5rem', flexWrap: 'wrap', fontSize: '0.9rem' }}>
            <div>Matches: <strong>{myStats.total_matches}</strong></div>
            <div>Wins: <strong>{myStats.wins}</strong></div>
            <div>Losses: <strong>{myStats.losses}</strong></div>
            <div>Draws: <strong>{myStats.draws}</strong></div>
            <div>Win Rate: <strong>{myStats.win_rate}%</strong></div>
            <div>
              Shortest Accepted:{' '}
              <strong>
                {myStats.shortest_accepted_chars !== null
                  ? `${myStats.shortest_accepted_chars} chars`
                  : '—'}
              </strong>
            </div>
            <div>
              Avg Length:{' '}
              <strong>
                {myStats.avg_code_length !== null ? `${myStats.avg_code_length} chars` : '—'}
              </strong>
            </div>
            <div>
              Favourite Language: <strong>{myStats.favourite_language || '—'}</strong>
            </div>
          </div>
        </div>
      )}

      {/* Recent / Active Matches */}
      <div className="cg-card">
        <div className="cg-card-header">
          <div className="cg-card-title">
            <Users size={18} style={{ color: '#38bdf8' }} />
            Your Code Golf Matches
          </div>
        </div>
        {myActiveOrRecent.length === 0 ? (
          <p style={{ margin: 0, color: 'var(--text-muted)' }}>
            No Code Golf matches yet. Challenge a member or start Solo Practice above!
          </p>
        ) : (
          <div className="cg-match-list">
            {myActiveOrRecent.map((m) => (
              <div key={m.id} className="cg-match-row">
                <div>
                  <strong>{m.problem?.title}</strong> ·{' '}
                  <span className={`badge ${getDifficultyBadgeClass(m.difficulty)}`}>
                    {m.difficulty}
                  </span>{' '}
                  <span className="badge badge-blue">{m.mode}</span>{' '}
                  <span className="badge badge-purple">{m.status}</span>
                </div>
                <button
                  className="btn btn-secondary btn-sm"
                  onClick={() => setSelectedMatchId(m.id)}
                >
                  {m.status === 'active' ? 'Enter Match' : 'View Details'}
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
