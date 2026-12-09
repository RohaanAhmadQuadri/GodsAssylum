/**
 * GOD'S ASSYLUM — Code Battle Arena
 * 1v1 competitive coding battles with Monaco Editor, Quick Match, Friend Challenges,
 * synchronized countdown, custom test cases, server-side judging & LeetCode links.
 */
import React, { useState, useEffect, useCallback, useMemo, useRef } from 'react';
import Editor from '@monaco-editor/react';
import {
  Code2,
  Play,
  Send,
  Zap,
  Users,
  Clock,
  Check,
  X,
  Flag,
  RotateCcw,
  ExternalLink,
  Trophy,
  Terminal,
  History,
  FileCode2,
  ArrowLeft,
  Radio,
  Eye,
  EyeOff,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { codeBattleAPI } from '../../services/api';
import useChatSocket from '../../hooks/useChatSocket';
import Avatar from '../Avatar';
import LoadingSpinner from '../LoadingSpinner';
import '../../styles/code_battle.css';

const MONACO_LANG_MAP = {
  python: 'python',
  javascript: 'javascript',
  java: 'java',
  cpp: 'cpp',
};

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

function getVerdictBadgeClass(verdict) {
  if (verdict === 'Accepted' || verdict === 'Executed') return 'badge-green';
  if (verdict === 'Wrong Answer') return 'badge-red';
  if (verdict === 'Time Limit Exceeded' || verdict === 'Memory Limit Exceeded') return 'badge-amber';
  return 'badge-red';
}

export default function CodeBattleArena({ members = [], connectionState = 'connecting', initialMatchId = null }) {
  const { user, refreshUser } = useAuth();
  const { success, error: showError, info } = useToast();

  const [meta, setMeta] = useState({
    difficulties: ['Any', 'Easy', 'Medium', 'Hard'],
    topics: ['Any', 'Arrays', 'Strings', 'Dynamic Programming', 'Stacks', 'Searching', 'Greedy', 'Heaps'],
    languages: [
      { id: 'python', label: 'Python 3' },
      { id: 'javascript', label: 'JavaScript (Node.js)' },
      { id: 'java', label: 'Java' },
      { id: 'cpp', label: 'C++ 17' },
    ],
    in_queue: false,
  });

  const [matches, setMatches] = useState([]);
  const [selectedMatchId, setSelectedMatchId] = useState(initialMatchId);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  // Quick Match preferences
  const [qmDifficulty, setQmDifficulty] = useState('Any');
  const [qmTopic, setQmTopic] = useState('Any');
  const [qmLanguage, setQmLanguage] = useState(user?.preferred_language || 'python');
  const [inQueue, setInQueue] = useState(false);

  // Friend Challenge form
  const [chOpponentId, setChOpponentId] = useState('');
  const [chDifficulty, setChDifficulty] = useState('Easy');
  const [chTopic, setChTopic] = useState('Any');
  const [chDuration, setChDuration] = useState(900);

  // Active Battle Workspace State
  const [language, setLanguage] = useState(user?.preferred_language || 'python');
  const [codeBuffers, setCodeBuffers] = useState({}); // { [matchId_lang]: string }
  const [leftTab, setLeftTab] = useState('description'); // 'description' | 'submissions'
  const [consoleTab, setConsoleTab] = useState('results'); // 'results' | 'custom'
  const [customInputText, setCustomInputText] = useState('');
  const [lastExecResult, setLastExecResult] = useState(null);
  const [runningCode, setRunningCode] = useState(false);
  const [submittingCode, setSubmittingCode] = useState(false);
  const [countdown, setCountdown] = useState(0);
  const [showOpponentLive, setShowOpponentLive] = useState(false);
  const [opponentLiveCode, setOpponentLiveCode] = useState({}); // { [matchId]: { language, code, updatedAt } }
  const typingTimerRef = useRef(null);
  const lastSyncSentAtRef = useRef(0);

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

  const loadCodeBattleData = useCallback(async () => {
    try {
      setLoading(true);
      const [metaRes, matchList] = await Promise.all([
        codeBattleAPI.getMeta(),
        codeBattleAPI.listMatches(),
      ]);
      if (metaRes) {
        setMeta(metaRes);
        setInQueue(Boolean(metaRes.in_queue));
      }
      const list = Array.isArray(matchList) ? matchList : [];
      setMatches(list);
      const firstActive = list.find((m) => m.status === 'active');
      if (initialMatchId && list.some((m) => m.id === initialMatchId)) {
        setSelectedMatchId(initialMatchId);
      } else if (firstActive) {
        setSelectedMatchId((prev) => prev || firstActive.id);
      }
    } catch (err) {
      showError(err.message || 'Failed to load Code Battle data.');
    } finally {
      setLoading(false);
    }
  }, [initialMatchId, showError]);

  useEffect(() => {
    loadCodeBattleData();
  }, [loadCodeBattleData]);

  useEffect(() => {
    if (initialMatchId) {
      setSelectedMatchId(initialMatchId);
    }
  }, [initialMatchId]);

  useEffect(() => {
    if (members.length > 0) {
      setChOpponentId((prev) => (prev && members.some((m) => m.id === prev) ? prev : members[0].id));
    }
  }, [members]);

  // Real-time WebSocket updates for Code Battle
  const handleSocketEvent = useCallback(
    (event) => {
      if (!event) return;
      if (event.type === 'code_battle_challenge' && event.match) {
        upsertMatch(event.match);
        if (event.match.player_2?.id === user?.id) {
          const challenger = event.match.player_1?.display_name || event.match.player_1?.username || 'A member';
          info(`${challenger} challenged you to a Code Battle!`);
        }
      } else if (event.type === 'code_battle_started' && event.match) {
        upsertMatch(event.match);
        setInQueue(false);
        setSelectedMatchId((prev) => {
          if (prev !== event.match.id) {
            setLastExecResult(null);
            success(`Code Battle started: ${event.match.problem?.title || 'Challenge'}!`);
          }
          return event.match.id;
        });
      } else if (event.type === 'code_battle_update' && event.match) {
        upsertMatch(event.match);
        if (event.match.status === 'completed') {
          refreshUser();
        }
      } else if (event.type === 'code_battle_typing' && event.match_id && event.user_id !== user?.id) {
        setOpponentLiveCode((prev) => ({
          ...prev,
          [event.match_id]: {
            language: event.language || 'python',
            code: event.code ?? '',
            updatedAt: Date.now(),
          },
        }));
      }
    },
    [upsertMatch, info, success, refreshUser, user?.id]
  );

  const { connectionState: cbSocketState, sendAction } = useChatSocket({
    room: selectedMatchId ? `cb:${selectedMatchId}` : null,
    onEvent: handleSocketEvent,
    enabled: !!user,
  });

  // Sync missed events on WebSocket reconnect or while waiting for acceptance / queue match
  const syncMatchesFromServer = useCallback(async () => {
    try {
      const list = await codeBattleAPI.listMatches();
      if (!Array.isArray(list)) return;
      setMatches((prev) => {
        const prevPendingIds = new Set(prev.filter((m) => m.status === 'pending').map((m) => m.id));
        const newlyActive = list.find((m) => m.status === 'active' && prevPendingIds.has(m.id));
        if (newlyActive) {
          setInQueue(false);
          setSelectedMatchId((curr) => (curr === newlyActive.id ? curr : newlyActive.id));
        }
        return list;
      });
    } catch {
      // Ignore transient sync failures
    }
  }, []);

  useEffect(() => {
    if (cbSocketState === 'connected') {
      syncMatchesFromServer();
    }
  }, [cbSocketState, syncMatchesFromServer]);

  const hasOutgoingPending = useMemo(
    () => matches.some((m) => m.status === 'pending' && m.player_1?.id === user?.id),
    [matches, user?.id]
  );

  useEffect(() => {
    if (!inQueue && !hasOutgoingPending) return undefined;
    const timer = setInterval(syncMatchesFromServer, 4000);
    return () => clearInterval(timer);
  }, [inQueue, hasOutgoingPending, syncMatchesFromServer]);

  const activeMatch = useMemo(
    () => matches.find((m) => m.id === selectedMatchId) || null,
    [matches, selectedMatchId]
  );

  // Sync countdown from server expires_at
  useEffect(() => {
    if (!activeMatch || activeMatch.status !== 'active' || !activeMatch.expires_at) {
      setCountdown(0);
      return undefined;
    }
    const expiresMs = new Date(activeMatch.expires_at).getTime();
    let timeoutChecked = false;
    const tick = () => {
      const rem = Math.max(0, Math.floor((expiresMs - Date.now()) / 1000));
      setCountdown(rem);
      if (rem === 0 && !timeoutChecked) {
        timeoutChecked = true;
        codeBattleAPI
          .getMatch(activeMatch.id)
          .then((fresh) => upsertMatch(fresh))
          .catch(() => {});
      }
    };
    tick();
    const timer = setInterval(tick, 1000);
    return () => clearInterval(timer);
  }, [activeMatch?.id, activeMatch?.status, activeMatch?.expires_at, upsertMatch]);

  // Initialize default custom input when switching match
  useEffect(() => {
    if (activeMatch?.problem?.public_test_cases?.length > 0) {
      setCustomInputText(JSON.stringify(activeMatch.problem.public_test_cases[0].input));
    } else {
      setCustomInputText('[]');
    }
    setLastExecResult(null);
  }, [activeMatch?.id]);

  const bufferKey = activeMatch ? `${activeMatch.id}__${language}` : '';
  const currentCode = useMemo(() => {
    if (!activeMatch?.problem) return '';
    if (Object.prototype.hasOwnProperty.call(codeBuffers, bufferKey)) {
      return codeBuffers[bufferKey];
    }
    return activeMatch.problem.starter_code?.[language] || '';
  }, [activeMatch, bufferKey, codeBuffers, language]);

  const emitCodeSync = useCallback(
    (matchId, lang, codeVal, immediate = false) => {
      if (!matchId) return;
      const now = Date.now();
      const sendNow = () => {
        lastSyncSentAtRef.current = Date.now();
        sendAction({
          action: 'cb_code_sync',
          match_id: matchId,
          language: lang,
          code: codeVal,
        });
      };

      if (immediate || now - lastSyncSentAtRef.current >= 350) {
        if (typingTimerRef.current) {
          clearTimeout(typingTimerRef.current);
          typingTimerRef.current = null;
        }
        sendNow();
        return;
      }

      if (typingTimerRef.current) {
        clearTimeout(typingTimerRef.current);
      }
      typingTimerRef.current = setTimeout(() => {
        typingTimerRef.current = null;
        sendNow();
      }, 350);
    },
    [sendAction]
  );

  // Sync initial code & language when entering an active match or reconnecting
  useEffect(() => {
    if (activeMatch?.status === 'active' && cbSocketState === 'connected') {
      emitCodeSync(activeMatch.id, language, currentCode, true);
    }
  }, [activeMatch?.id, activeMatch?.status, cbSocketState, language, emitCodeSync]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    return () => {
      if (typingTimerRef.current) clearTimeout(typingTimerRef.current);
    };
  }, []);

  const handleCodeChange = (val) => {
    if (!bufferKey) return;
    const nextCode = val ?? '';
    setCodeBuffers((prev) => ({ ...prev, [bufferKey]: nextCode }));
    if (activeMatch?.status === 'active') {
      emitCodeSync(activeMatch.id, language, nextCode);
    }
  };

  const handleResetStarter = () => {
    if (!activeMatch?.problem || !bufferKey) return;
    setCodeBuffers((prev) => ({
      ...prev,
      [bufferKey]: activeMatch.problem.starter_code?.[language] || '',
    }));
  };

  // ── Matchmaking & Challenge Actions ──
  const handleJoinQueue = async () => {
    try {
      setBusy(true);
      const res = await codeBattleAPI.joinQueue({
        difficulty: qmDifficulty,
        topic: qmTopic,
        language: qmLanguage,
      });
      if (res.queued) {
        setInQueue(true);
        info('Searching for an eligible opponent...');
      } else if (res.match) {
        setInQueue(false);
        upsertMatch(res.match);
        setSelectedMatchId(res.match.id);
        setLanguage(qmLanguage);
        success('Opponent found! Battle started.');
      }
    } catch (err) {
      showError(err.message || 'Could not join Quick Match queue.');
    } finally {
      setBusy(false);
    }
  };

  const handleLeaveQueue = async () => {
    try {
      setBusy(true);
      await codeBattleAPI.leaveQueue();
      setInQueue(false);
    } catch (err) {
      showError(err.message || 'Could not leave queue.');
    } finally {
      setBusy(false);
    }
  };

  const handleSendChallenge = async (e) => {
    e.preventDefault();
    if (!chOpponentId) return;
    try {
      setBusy(true);
      const created = await codeBattleAPI.challengeFriend({
        opponentId: chOpponentId,
        difficulty: chDifficulty,
        topic: chTopic,
        durationSeconds: Number(chDuration),
      });
      upsertMatch(created);
      success('Code Battle challenge sent!');
    } catch (err) {
      showError(err.message || 'Could not send challenge.');
    } finally {
      setBusy(false);
    }
  };

  const handleAccept = async (matchId) => {
    try {
      setBusy(true);
      const updated = await codeBattleAPI.acceptMatch(matchId);
      upsertMatch(updated);
      setSelectedMatchId(updated.id);
      success('Challenge accepted! Battle begins.');
    } catch (err) {
      showError(err.message || 'Could not accept challenge.');
    } finally {
      setBusy(false);
    }
  };

  const handleDeclineOrForfeit = async (matchId) => {
    try {
      setBusy(true);
      const updated = await codeBattleAPI.declineOrForfeit(matchId);
      upsertMatch(updated);
      refreshUser();
      info(updated.status === 'completed' ? 'Match forfeited.' : 'Challenge declined/cancelled.');
    } catch (err) {
      showError(err.message || 'Action failed.');
    } finally {
      setBusy(false);
    }
  };

  // ── Code Execution Actions ──
  const handleRunCode = async (useCustom = false) => {
    if (!activeMatch || activeMatch.status !== 'active') return;
    let parsedCustom = null;
    if (useCustom) {
      try {
        parsedCustom = JSON.parse(customInputText);
        if (!Array.isArray(parsedCustom)) {
          showError('Custom input must be a JSON array of arguments, e.g. [[2,7,11,15], 9].');
          return;
        }
      } catch {
        showError('Invalid JSON in custom input.');
        return;
      }
    }

    try {
      setRunningCode(true);
      const res = await codeBattleAPI.runCode(activeMatch.id, {
        language,
        code: currentCode,
        customInput: parsedCustom,
      });
      setLastExecResult(res);
      setConsoleTab('results');
      // Prepend run record to local match submissions
      setMatches((prev) =>
        prev.map((m) =>
          m.id === activeMatch.id
            ? { ...m, my_submissions: [res.submission, ...(m.my_submissions || [])] }
            : m
        )
      );
    } catch (err) {
      showError(err.message || 'Failed to run code.');
    } finally {
      setRunningCode(false);
    }
  };

  const handleSubmitSolution = async () => {
    if (!activeMatch || activeMatch.status !== 'active') return;
    try {
      setSubmittingCode(true);
      const res = await codeBattleAPI.submitSolution(activeMatch.id, {
        language,
        code: currentCode,
      });
      setLastExecResult({ submission: res.submission, case_results: res.case_results });
      setConsoleTab('results');
      if (res.match) {
        upsertMatch(res.match);
      }
      if (res.submission?.verdict === 'Accepted') {
        success('Accepted! You solved the problem and won the Code Battle!');
        refreshUser();
      } else {
        showError(`Verdict: ${res.submission?.verdict || 'Wrong Answer'}`);
      }
    } catch (err) {
      showError(err.message || 'Submission failed.');
    } finally {
      setSubmittingCode(false);
    }
  };

  if (loading) {
    return <LoadingSpinner text="Initializing Code Battle Engine..." />;
  }

  // ── Active or Selected Match Workspace View ──
  if (activeMatch && (activeMatch.status === 'active' || activeMatch.status === 'completed')) {
    const prob = activeMatch.problem;
    const isWin = activeMatch.status === 'completed' && !activeMatch.is_draw && activeMatch.winner_id === user?.id;
    const isDraw = activeMatch.status === 'completed' && activeMatch.is_draw;

    return (
      <div className="cb-container">
        {/* Top Match Bar */}
        <div className="cb-battle-topbar">
          <div className="cb-players-vs">
            <button
              type="button"
              className="btn btn-sm btn-secondary"
              onClick={() => setSelectedMatchId(null)}
            >
              <ArrowLeft size={14} /> Lobby
            </button>

            <div className="cb-player-chip">
              <Avatar user={activeMatch.player_1} size="xs" />
              <span>{activeMatch.player_1?.display_name || activeMatch.player_1?.username}</span>
            </div>

            <span className="cb-vs-badge">VS</span>

            <div className="cb-player-chip">
              <Avatar user={activeMatch.player_2} size="xs" />
              <span>{activeMatch.player_2?.display_name || activeMatch.player_2?.username}</span>
            </div>

            <span className={`badge ${getDifficultyBadgeClass(activeMatch.difficulty)}`}>
              {activeMatch.difficulty}
            </span>
            <span className="badge badge-violet">{activeMatch.topic}</span>
            <span className="badge badge-blue">
              Opponent Submits: {activeMatch.opponent_attempts ?? 0}
            </span>
            <span
              className={`cb-status-light ${activeMatch.opponent_accepted ? 'solved' : ''}`}
              title={
                activeMatch.opponent_accepted
                  ? 'Opponent has successfully submitted an Accepted solution'
                  : 'Opponent has not submitted an Accepted solution yet'
              }
            >
              <span className={`cb-dot ${activeMatch.opponent_accepted ? 'green' : ''}`} />
              {activeMatch.opponent_accepted ? 'Opponent Solved' : 'Opponent Coding'}
            </span>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
            <button
              type="button"
              className={`btn btn-sm ${showOpponentLive ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setShowOpponentLive((v) => !v)}
              title="Toggle live view of what your opponent is typing"
            >
              {showOpponentLive ? <EyeOff size={14} /> : <Eye size={14} />}
              {showOpponentLive ? 'Hide Opponent Code' : 'Watch Opponent Live'}
            </button>
            {activeMatch.status === 'active' && (
              <>
                <span className={`cb-timer-pill ${countdown <= 60 ? 'urgent' : ''}`}>
                  <Clock size={14} /> {formatCountdown(countdown)}
                </span>
                <button
                  type="button"
                  className="btn btn-sm btn-danger"
                  disabled={busy}
                  onClick={() => handleDeclineOrForfeit(activeMatch.id)}
                >
                  <Flag size={13} /> Forfeit
                </button>
              </>
            )}
          </div>
        </div>

        {/* Result Banner */}
        {activeMatch.status === 'completed' && (
          <div className={`cb-result-banner ${isWin ? 'win' : isDraw ? 'draw' : 'loss'}`}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
              <Trophy size={22} />
              <div>
                <strong>
                  {isWin
                    ? 'Victory! You won this Code Battle!'
                    : isDraw
                    ? 'Draw — No Contest'
                    : 'Defeat — Opponent solved it first'}
                </strong>
                <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                  {activeMatch.win_reason}
                </div>
              </div>
            </div>
            <button
              type="button"
              className="btn btn-sm btn-primary"
              onClick={() => setSelectedMatchId(null)}
            >
              Return to Code Battle Lobby
            </button>
          </div>
        )}

        {/* Split Coding Workspace */}
        <div className="cb-workspace">
          {/* Left Pane: Problem & Submission History */}
          <div className="cb-pane">
            <div className="cb-pane-tabs">
              <div className="cb-tab-group">
                <button
                  type="button"
                  className={`cb-tab-btn ${leftTab === 'description' ? 'active' : ''}`}
                  onClick={() => setLeftTab('description')}
                >
                  <FileCode2 size={14} /> Problem
                </button>
                <button
                  type="button"
                  className={`cb-tab-btn ${leftTab === 'submissions' ? 'active' : ''}`}
                  onClick={() => setLeftTab('submissions')}
                >
                  <History size={14} /> Submissions ({activeMatch.my_submissions?.length || 0})
                </button>
              </div>
              {prob?.leetcode_url && (
                <a
                  href={prob.leetcode_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn btn-xs btn-secondary"
                  style={{ textDecoration: 'none' }}
                >
                  <ExternalLink size={12} /> LeetCode
                </a>
              )}
            </div>

            <div className="cb-problem-body">
              {leftTab === 'description' && prob ? (
                <>
                  <div className="cb-problem-title-row">
                    <h2 className="cb-problem-title">{prob.title}</h2>
                    <div style={{ display: 'flex', gap: 6 }}>
                      <span className={`badge ${getDifficultyBadgeClass(prob.difficulty)}`}>{prob.difficulty}</span>
                      <span className="badge badge-cyan">{prob.topic}</span>
                    </div>
                  </div>

                  <div className="cb-problem-desc">{prob.description}</div>

                  {prob.examples?.length > 0 && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
                      <strong style={{ fontSize: 'var(--text-sm)' }}>Examples</strong>
                      {prob.examples.map((ex, i) => (
                        <div key={i} className="cb-example-card">
                          <div><strong>Input:</strong> {ex.input}</div>
                          <div><strong>Output:</strong> {ex.output}</div>
                          {ex.explanation && (
                            <div style={{ color: 'var(--text-muted)' }}>
                              <strong>Explanation:</strong> {ex.explanation}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}

                  {prob.constraints?.length > 0 && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
                      <strong style={{ fontSize: 'var(--text-sm)' }}>Constraints</strong>
                      <ul className="cb-constraints-list">
                        {prob.constraints.map((c, i) => (
                          <li key={i}>{c}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
                    Limits: {prob.time_limit_ms} ms · {prob.memory_limit_mb} MB · {prob.total_test_cases} total test cases (incl. hidden)
                  </div>
                </>
              ) : (
                <div className="cb-match-list">
                  {(!activeMatch.my_submissions || activeMatch.my_submissions.length === 0) ? (
                    <p style={{ color: 'var(--text-muted)', fontSize: 'var(--text-sm)' }}>
                      No runs or submissions yet. Use Run Code or Submit Solution to test your code.
                    </p>
                  ) : (
                    activeMatch.my_submissions.map((sub) => (
                      <div key={sub.id} className="cb-match-item">
                        <div>
                          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                            <span className={`badge ${getVerdictBadgeClass(sub.verdict)}`}>{sub.verdict}</span>
                            <span className="badge badge-violet">{sub.language}</span>
                            <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
                              {sub.is_submit ? 'Submit' : 'Run'}
                            </span>
                          </div>
                          <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', marginTop: 4 }}>
                            Passed {sub.passed_count}/{sub.total_count} · {sub.runtime_ms} ms · {sub.memory_kb} KB
                          </div>
                        </div>
                        <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                          {new Date(sub.created_at).toLocaleTimeString()}
                        </span>
                      </div>
                    ))
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Right Pane: Monaco Editor + Console */}
          <div className="cb-pane">
            <div className="cb-pane-tabs">
              <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                <select
                  className="form-input"
                  style={{ padding: '4px 10px', fontSize: 'var(--text-xs)', width: 'auto' }}
                  value={language}
                  onChange={(e) => setLanguage(e.target.value)}
                >
                  {meta.languages.map((lang) => (
                    <option key={lang.id} value={lang.id}>
                      {lang.label}
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  className="btn btn-xs btn-secondary"
                  onClick={handleResetStarter}
                  title="Reset to starter code"
                >
                  <RotateCcw size={12} /> Reset
                </button>
              </div>
              <span className={`chat-link-status state-${connectionState}`}>
                <Radio size={11} /> {connectionState === 'connected' ? 'Synced' : 'Connecting'}
              </span>
            </div>

            <div className="cb-editor-wrap">
              <Editor
                height="100%"
                path={`self-${activeMatch.id}-${language}`}
                language={MONACO_LANG_MAP[language] || 'python'}
                theme="vs-dark"
                value={currentCode}
                onChange={handleCodeChange}
                options={{
                  minimap: { enabled: false },
                  fontSize: 14,
                  fontFamily: "'JetBrains Mono', 'Fira Code', Consolas, monospace",
                  scrollBeyondLastLine: false,
                  automaticLayout: true,
                  tabSize: 4,
                  readOnly: activeMatch.status !== 'active',
                }}
              />
            </div>

            <div className="cb-console-wrap">
              <div className="cb-pane-tabs">
                <div className="cb-tab-group">
                  <button
                    type="button"
                    className={`cb-tab-btn ${consoleTab === 'results' ? 'active' : ''}`}
                    onClick={() => setConsoleTab('results')}
                  >
                    <Terminal size={13} /> Execution Results
                  </button>
                  <button
                    type="button"
                    className={`cb-tab-btn ${consoleTab === 'custom' ? 'active' : ''}`}
                    onClick={() => setConsoleTab('custom')}
                  >
                    <Code2 size={13} /> Custom Test Case
                  </button>
                </div>
              </div>

              <div className="cb-console-body">
                {consoleTab === 'custom' ? (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
                    <div style={{ color: 'var(--text-muted)' }}>
                      Arguments JSON array ({prob?.param_types?.join(', ')}):
                    </div>
                    <textarea
                      className="form-input"
                      rows={3}
                      style={{ fontFamily: 'var(--font-mono)', fontSize: 'var(--text-xs)' }}
                      value={customInputText}
                      onChange={(e) => setCustomInputText(e.target.value)}
                      placeholder='e.g. [[2, 7, 11, 15], 9]'
                    />
                    <div>
                      <button
                        type="button"
                        className="btn btn-xs btn-secondary"
                        disabled={runningCode || submittingCode || activeMatch.status !== 'active'}
                        onClick={() => handleRunCode(true)}
                      >
                        <Play size={12} /> {runningCode ? 'Running...' : 'Run Custom Input'}
                      </button>
                    </div>
                  </div>
                ) : lastExecResult ? (
                  <>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                      <span className={`badge ${getVerdictBadgeClass(lastExecResult.submission?.verdict)}`}>
                        {lastExecResult.submission?.verdict}
                      </span>
                      <span>
                        Passed: <strong>{lastExecResult.submission?.passed_count}/{lastExecResult.submission?.total_count}</strong>
                      </span>
                      <span style={{ color: 'var(--text-muted)' }}>
                        {lastExecResult.submission?.runtime_ms} ms · {lastExecResult.submission?.memory_kb} KB
                      </span>
                    </div>
                    {lastExecResult.submission?.error_output && (
                      <div className="cb-error-box">{lastExecResult.submission.error_output}</div>
                    )}
                    {lastExecResult.case_results?.length > 0 && (
                      <div className="cb-case-grid">
                        {lastExecResult.case_results.map((tc) => (
                          <div key={tc.index} className={`cb-case-card ${tc.passed ? 'pass' : 'fail'}`}>
                            <div style={{ fontWeight: 700, marginBottom: 4 }}>
                              Case #{tc.index + 1} {tc.hidden ? '(Hidden)' : ''} — {tc.passed ? 'PASS' : 'FAIL'}
                            </div>
                            {!tc.hidden && (
                              <>
                                <div>In: {JSON.stringify(tc.input)}</div>
                                {tc.expected !== null && tc.expected !== undefined && (
                                  <div>Exp: {JSON.stringify(tc.expected)}</div>
                                )}
                                <div>Out: {JSON.stringify(tc.actual)}</div>
                              </>
                            )}
                            {tc.error && <div style={{ color: '#fca5a5' }}>{tc.error}</div>}
                          </div>
                        ))}
                      </div>
                    )}
                  </>
                ) : (
                  <div style={{ color: 'var(--text-muted)' }}>
                    Click <strong>Run Code</strong> to test against sample cases, or <strong>Submit Solution</strong> to judge all hidden cases.
                  </div>
                )}
              </div>
            </div>

            <div className="cb-action-bar">
              <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
                Sandboxed server-side execution
              </span>
              <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
                <button
                  type="button"
                  className="btn btn-sm btn-secondary"
                  disabled={runningCode || submittingCode || activeMatch.status !== 'active'}
                  onClick={() => handleRunCode(false)}
                >
                  <Play size={14} /> {runningCode ? 'Running...' : 'Run Code'}
                </button>
                <button
                  type="button"
                  className="btn btn-sm btn-primary"
                  disabled={runningCode || submittingCode || activeMatch.status !== 'active'}
                  onClick={handleSubmitSolution}
                >
                  <Send size={14} /> {submittingCode ? 'Judging...' : 'Submit Solution'}
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Optional Live Opponent Typing View */}
        {showOpponentLive && (() => {
          const opp = activeMatch.player_1?.id === user?.id ? activeMatch.player_2 : activeMatch.player_1;
          const live = opponentLiveCode[activeMatch.id];
          return (
            <div className="cb-live-opponent-card">
              <div className="cb-pane-tabs">
                <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <Eye size={14} style={{ color: 'var(--accent-cyan)' }} />
                  <strong style={{ fontSize: 'var(--text-xs)' }}>
                    Live Editor — {opp?.display_name || opp?.username}
                  </strong>
                  <span className="badge badge-cyan">{live?.language || 'waiting...'}</span>
                  <span className={`cb-status-light ${activeMatch.opponent_accepted ? 'solved' : ''}`}>
                    <span className={`cb-dot ${activeMatch.opponent_accepted ? 'green' : ''}`} />
                    {activeMatch.opponent_accepted ? 'Submitted ✓' : 'In Progress'}
                  </span>
                </div>
                <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                  {live?.updatedAt
                    ? `Updated ${new Date(live.updatedAt).toLocaleTimeString()}`
                    : 'Waiting for opponent keystrokes...'}
                </span>
              </div>
              <div className="cb-live-opponent-editor">
                <Editor
                  height="260px"
                  path={`opponent-${activeMatch.id}-${live?.language || 'python'}`}
                  language={MONACO_LANG_MAP[live?.language] || 'python'}
                  theme="vs-dark"
                  value={live?.code ?? '// Waiting for opponent to start typing...'}
                  options={{
                    readOnly: true,
                    minimap: { enabled: false },
                    fontSize: 13,
                    fontFamily: "'JetBrains Mono', 'Fira Code', Consolas, monospace",
                    scrollBeyondLastLine: false,
                    automaticLayout: true,
                  }}
                />
              </div>
            </div>
          );
        })()}
      </div>
    );
  }

  // ── Lobby View: Quick Match, Friend Challenge & Match Lists ──
  const incomingChallenges = matches.filter((m) => m.status === 'pending' && m.player_2?.id === user?.id);
  const outgoingChallenges = matches.filter((m) => m.status === 'pending' && m.player_1?.id === user?.id);
  const activeOrRecent = matches.filter((m) => m.status === 'active' || m.status === 'completed');

  return (
    <div className="cb-container">
      {inQueue && (
        <div className="cb-queue-banner">
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
            <Zap size={16} />
            <span>
              In Quick Match queue ({qmDifficulty} · {qmTopic} · {qmLanguage}) — waiting for an opponent...
            </span>
          </div>
          <button type="button" className="btn btn-xs btn-danger" disabled={busy} onClick={handleLeaveQueue}>
            Cancel Queue
          </button>
        </div>
      )}

      <div className="cb-lobby-grid">
        {/* Quick Match Card */}
        <div className="card">
          <div className="card-header" style={{ marginBottom: 'var(--space-3)' }}>
            <h3 className="card-title">
              <Zap size={16} style={{ color: 'var(--accent-cyan)' }} /> Quick Match
            </h3>
            <span className="badge badge-cyan">Auto-Matchmaking</span>
          </div>
          <div className="cb-form-grid">
            <div>
              <label className="form-label">Difficulty</label>
              <select className="form-input" value={qmDifficulty} onChange={(e) => setQmDifficulty(e.target.value)}>
                {meta.difficulties.map((d) => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="form-label">Topic</label>
              <select className="form-input" value={qmTopic} onChange={(e) => setQmTopic(e.target.value)}>
                {meta.topics.map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
            </div>
          </div>
          <div style={{ marginTop: 'var(--space-3)' }}>
            <label className="form-label">Preferred Language</label>
            <select className="form-input" value={qmLanguage} onChange={(e) => setQmLanguage(e.target.value)}>
              {meta.languages.map((l) => (
                <option key={l.id} value={l.id}>{l.label}</option>
              ))}
            </select>
          </div>
          <div style={{ marginTop: 'var(--space-4)' }}>
            {inQueue ? (
              <button type="button" className="btn btn-danger" style={{ width: '100%' }} disabled={busy} onClick={handleLeaveQueue}>
                Leave Matchmaking Queue
              </button>
            ) : (
              <button type="button" className="btn btn-primary" style={{ width: '100%' }} disabled={busy} onClick={handleJoinQueue}>
                <Zap size={15} /> Find Quick Match
              </button>
            )}
          </div>
        </div>

        {/* Challenge a Friend Card */}
        <div className="card">
          <div className="card-header" style={{ marginBottom: 'var(--space-3)' }}>
            <h3 className="card-title">
              <Users size={16} style={{ color: 'var(--accent-violet)' }} /> Challenge a Member
            </h3>
            <span className="badge badge-violet">1v1 Duel</span>
          </div>
          {members.length === 0 ? (
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-muted)' }}>
              No other active members available to challenge yet.
            </p>
          ) : (
            <form onSubmit={handleSendChallenge}>
              <div style={{ marginBottom: 'var(--space-3)' }}>
                <label className="form-label">Opponent</label>
                <select className="form-input" value={chOpponentId} onChange={(e) => setChOpponentId(e.target.value)}>
                  {members.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.display_name} (@{m.username})
                    </option>
                  ))}
                </select>
              </div>
              <div className="cb-form-grid">
                <div>
                  <label className="form-label">Difficulty</label>
                  <select className="form-input" value={chDifficulty} onChange={(e) => setChDifficulty(e.target.value)}>
                    {meta.difficulties.map((d) => (
                      <option key={d} value={d}>{d}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="form-label">Topic</label>
                  <select className="form-input" value={chTopic} onChange={(e) => setChTopic(e.target.value)}>
                    {meta.topics.map((t) => (
                      <option key={t} value={t}>{t}</option>
                    ))}
                  </select>
                </div>
              </div>
              <div style={{ marginTop: 'var(--space-3)' }}>
                <label className="form-label">Duration</label>
                <select className="form-input" value={chDuration} onChange={(e) => setChDuration(Number(e.target.value))}>
                  <option value={300}>5 Minutes</option>
                  <option value={600}>10 Minutes</option>
                  <option value={900}>15 Minutes</option>
                  <option value={1800}>30 Minutes</option>
                </select>
              </div>
              <button type="submit" className="btn btn-primary" style={{ width: '100%', marginTop: 'var(--space-4)' }} disabled={busy}>
                <Code2 size={15} /> Send Code Challenge
              </button>
            </form>
          )}
        </div>
      </div>

      {/* Incoming & Outgoing Challenges */}
      {(incomingChallenges.length > 0 || outgoingChallenges.length > 0) && (
        <div className="card">
          <h3 className="card-title" style={{ marginBottom: 'var(--space-3)' }}>Pending Code Challenges</h3>
          <div className="cb-match-list">
            {incomingChallenges.map((m) => (
              <div key={m.id} className="cb-match-item">
                <div>
                  <strong>{m.player_1?.display_name || m.player_1?.username}</strong> challenged you ·{' '}
                  <span className={`badge ${getDifficultyBadgeClass(m.difficulty)}`}>{m.difficulty}</span>{' '}
                  <span className="badge badge-cyan">{m.topic}</span>
                </div>
                <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
                  <button type="button" className="btn btn-xs btn-primary" disabled={busy} onClick={() => handleAccept(m.id)}>
                    <Check size={13} /> Accept
                  </button>
                  <button type="button" className="btn btn-xs btn-danger" disabled={busy} onClick={() => handleDeclineOrForfeit(m.id)}>
                    <X size={13} /> Decline
                  </button>
                </div>
              </div>
            ))}
            {outgoingChallenges.map((m) => (
              <div key={m.id} className="cb-match-item">
                <div>
                  Waiting on <strong>{m.player_2?.display_name || m.player_2?.username}</strong> ·{' '}
                  <span className={`badge ${getDifficultyBadgeClass(m.difficulty)}`}>{m.difficulty}</span>{' '}
                  <span className="badge badge-cyan">{m.topic}</span>
                </div>
                <button type="button" className="btn btn-xs btn-secondary" disabled={busy} onClick={() => handleDeclineOrForfeit(m.id)}>
                  Cancel
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Active & Recent Code Battles */}
      <div className="card">
        <h3 className="card-title" style={{ marginBottom: 'var(--space-3)' }}>Your Code Battles</h3>
        {activeOrRecent.length === 0 ? (
          <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-muted)' }}>
            No Code Battles yet. Start a Quick Match or challenge a member above!
          </p>
        ) : (
          <div className="cb-match-list">
            {activeOrRecent.map((m) => {
              const opp = m.player_1?.id === user?.id ? m.player_2 : m.player_1;
              const isWin = m.status === 'completed' && !m.is_draw && m.winner_id === user?.id;
              return (
                <div key={m.id} className="cb-match-item">
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                      <strong>{m.problem?.title || 'Code Battle'}</strong>
                      <span className={`badge ${getDifficultyBadgeClass(m.difficulty)}`}>{m.difficulty}</span>
                      <span className="badge badge-violet">{m.topic}</span>
                      {m.status === 'active' ? (
                        <span className="badge badge-cyan">Live</span>
                      ) : m.is_draw ? (
                        <span className="badge badge-blue">Draw</span>
                      ) : isWin ? (
                        <span className="badge badge-green">Won</span>
                      ) : (
                        <span className="badge badge-red">Lost</span>
                      )}
                    </div>
                    <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', marginTop: 4 }}>
                      vs {opp?.display_name || opp?.username} {m.win_reason ? `· ${m.win_reason}` : ''}
                    </div>
                  </div>
                  <button
                    type="button"
                    className="btn btn-xs btn-primary"
                    onClick={() => setSelectedMatchId(m.id)}
                  >
                    {m.status === 'active' ? 'Enter Battle' : 'View'}
                  </button>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
