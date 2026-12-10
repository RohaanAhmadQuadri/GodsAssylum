/**
 * GOD'S ASSYLUM — 1v1 Gaming Arena (Tic-Tac-Toe)
 * Real-time server-validated 1v1 matches + Unranked Solo Practice mode.
 */
import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useSearchParams } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Swords,
  Trophy,
  RotateCcw,
  Flag,
  Check,
  X,
  Bot,
  Users,
  Radio,
  Sparkles,
  Clock,
  Code2,
  Bug,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { useNotifications } from '../context/NotificationContext';
import { arenaAPI, chatAPI } from '../services/api';
import useChatSocket from '../hooks/useChatSocket';
import Avatar from '../components/Avatar';
import LoadingSpinner from '../components/LoadingSpinner';
import ArenaGameBoard, { ARENA_GAMES, getGameLabel } from '../components/arena/ArenaGameBoard';
import CodeBattleArena from '../components/arena/CodeBattleArena';
import CodeGolfArena from '../components/arena/CodeGolfArena';
import BugHunterArena from '../components/arena/BugHunterArena';
import '../styles/arena.css';

const WIN_LINES = [
  [0, 1, 2],
  [3, 4, 5],
  [6, 7, 8],
  [0, 3, 6],
  [1, 4, 7],
  [2, 5, 8],
  [0, 4, 8],
  [2, 4, 6],
];

function evaluateBoard(board) {
  for (const [a, b, c] of WIN_LINES) {
    if (board[a] && board[a] === board[b] && board[a] === board[c]) {
      return { winner: board[a], line: [a, b, c], isDraw: false };
    }
  }
  if (board.every((cell) => cell !== '')) {
    return { winner: null, line: null, isDraw: true };
  }
  return { winner: null, line: null, isDraw: false };
}

function chooseBotMove(board, difficulty) {
  const empty = board.map((v, i) => (v === '' ? i : -1)).filter((i) => i !== -1);
  if (empty.length === 0) return -1;

  if (difficulty === 'casual' && Math.random() < 0.45) {
    return empty[Math.floor(Math.random() * empty.length)];
  }

  // Minimax for Tactical mode (bot plays 'O', human plays 'X')
  const minimax = (b, isMax) => {
    const res = evaluateBoard(b);
    if (res.winner === 'O') return 10;
    if (res.winner === 'X') return -10;
    if (res.isDraw) return 0;

    let best = isMax ? -Infinity : Infinity;
    for (let i = 0; i < 9; i += 1) {
      if (b[i] !== '') continue;
      b[i] = isMax ? 'O' : 'X';
      const score = minimax(b, !isMax);
      b[i] = '';
      best = isMax ? Math.max(best, score) : Math.min(best, score);
    }
    return best;
  };

  let bestScore = -Infinity;
  let bestMove = empty[0];
  for (const idx of empty) {
    const copy = [...board];
    copy[idx] = 'O';
    const score = minimax(copy, false);
    if (score > bestScore) {
      bestScore = score;
      bestMove = idx;
    }
  }
  return bestMove;
}

export default function ArenaPage() {
  const { user, refreshUser } = useAuth();
  const { success, error: showError } = useToast();
  const { syncArenaChallenges } = useNotifications();
  const [searchParams] = useSearchParams();
  const requestedMatchId = searchParams.get('match');
  const requestedMode = searchParams.get('mode');
  const requestedCodeMatchId = searchParams.get('cb');
  const requestedGolfMatchId = searchParams.get('cg');
  const requestedBhAttemptId = searchParams.get('bh');

  const [mode, setMode] = useState(
    requestedMode === 'code_battle' ||
    requestedMode === 'code_golf' ||
    requestedMode === 'bug_hunter' ||
    requestedMode === 'practice'
      ? requestedMode
      : 'duel'
  ); // 'duel' | 'practice' | 'code_battle' | 'code_golf' | 'bug_hunter'

  useEffect(() => {
    if (
      requestedMode === 'code_battle' ||
      requestedMode === 'code_golf' ||
      requestedMode === 'bug_hunter' ||
      requestedMode === 'practice' ||
      requestedMode === 'duel'
    ) {
      setMode(requestedMode);
    }
  }, [requestedMode]);

  // ── 1v1 Ranked Arena State ──
  const [matches, setMatches] = useState([]);
  const [members, setMembers] = useState([]);
  const [selectedOpponentId, setSelectedOpponentId] = useState('');
  const [selectedGameType, setSelectedGameType] = useState('tic_tac_toe');
  const [activeMatchId, setActiveMatchId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busyAction, setBusyAction] = useState(false);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);

  // ── Solo Practice State (unranked, local only) ──
  const [practiceBoard, setPracticeBoard] = useState(Array(9).fill(''));
  const [practiceTurn, setPracticeTurn] = useState('X');
  const [practiceDifficulty, setPracticeDifficulty] = useState('tactical');
  const [practiceScore, setPracticeScore] = useState({ wins: 0, losses: 0, draws: 0 });
  const practiceTimerRef = useRef(null);

  useEffect(() => {
    return () => {
      if (practiceTimerRef.current) {
        clearTimeout(practiceTimerRef.current);
      }
    };
  }, []);

  useEffect(() => {
    syncArenaChallenges(matches);
  }, [matches, syncArenaChallenges]);

  const loadArenaData = useCallback(async () => {
    try {
      setLoading(true);
      const [matchList, memberList] = await Promise.all([
        arenaAPI.listMatches(),
        chatAPI.listMembers(),
      ]);
      setMatches(matchList || []);
      setMembers(memberList || []);
      if (memberList?.length) {
        setSelectedOpponentId((prev) =>
          prev && memberList.some((m) => m.id === prev) ? prev : memberList[0].id
        );
      }
      const firstActive = (matchList || []).find((m) => m.status === 'active');
      if (requestedMatchId && (matchList || []).some((m) => m.id === requestedMatchId)) {
        setActiveMatchId(requestedMatchId);
      } else if (firstActive) {
        setActiveMatchId((prev) => prev || firstActive.id);
      }
    } catch (err) {
      showError(err.message || 'Failed to load Gaming Arena.');
    } finally {
      setLoading(false);
    }
  }, [showError, requestedMatchId]);

  useEffect(() => {
    loadArenaData();
  }, [loadArenaData]);

  const upsertMatch = useCallback(
    (incoming) => {
      setMatches((prev) => {
        const idx = prev.findIndex((m) => m.id === incoming.id);
        if (idx !== -1) {
          const next = [...prev];
          next[idx] = incoming;
          return next;
        }
        return [incoming, ...prev];
      });
      if (incoming.status === 'active') {
        setActiveMatchId(incoming.id);
      }
      if (incoming.status === 'completed') {
        refreshUser();
      }
    },
    [refreshUser]
  );

  const handleSocketEvent = useCallback(
    (event) => {
      if (event.type === 'arena_update' && event.match) {
        upsertMatch(event.match);
      }
    },
    [upsertMatch]
  );

  const { connectionState } = useChatSocket({
    room: null,
    onEvent: handleSocketEvent,
    enabled: !!user,
  });

  // ── 1v1 Ranked Actions ──
  const handleSendChallenge = async (e) => {
    e.preventDefault();
    if (!selectedOpponentId || busyAction) return;
    try {
      setBusyAction(true);
      const created = await arenaAPI.createChallenge(selectedOpponentId, selectedGameType);
      upsertMatch(created);
      success(`1v1 ${getGameLabel(selectedGameType)} challenge sent.`);
    } catch (err) {
      showError(err.message || 'Could not send challenge.');
    } finally {
      setBusyAction(false);
    }
  };

  const handleRespond = async (matchId, action) => {
    try {
      setBusyAction(true);
      let updated;
      if (action === 'accept') updated = await arenaAPI.acceptMatch(matchId);
      else if (action === 'decline') updated = await arenaAPI.declineMatch(matchId);
      else updated = await arenaAPI.cancelMatch(matchId);
      upsertMatch(updated);
      if (action === 'accept') {
        setActiveMatchId(updated.id);
        success('Match started!');
      }
    } catch (err) {
      showError(err.message || 'Action failed.');
    } finally {
      setBusyAction(false);
    }
  };

  const handleMakeMove = async (match, payload) => {
    if (busyAction || match.status !== 'active') return;
    try {
      setBusyAction(true);
      const updated = await arenaAPI.makeMove(match.id, payload);
      upsertMatch(updated);
    } catch (err) {
      showError(err.message || 'Invalid move.');
    } finally {
      setBusyAction(false);
    }
  };

  const handleForfeit = async (matchId) => {
    if (busyAction) return;
    try {
      setBusyAction(true);
      const updated = await arenaAPI.forfeitMatch(matchId);
      upsertMatch(updated);
      showError('Match forfeited.');
    } catch (err) {
      showError(err.message || 'Could not forfeit match.');
    } finally {
      setBusyAction(false);
    }
  };

  const handleRematch = async (matchId) => {
    if (busyAction) return;
    try {
      setBusyAction(true);
      const created = await arenaAPI.rematch(matchId);
      upsertMatch(created);
      success('Rematch challenge transmitted.');
    } catch (err) {
      showError(err.message || 'Could not create rematch.');
    } finally {
      setBusyAction(false);
    }
  };

  // ── Solo Practice Logic ──
  const practiceResult = evaluateBoard(practiceBoard);

  const resetPractice = () => {
    if (practiceTimerRef.current) {
      clearTimeout(practiceTimerRef.current);
      practiceTimerRef.current = null;
    }
    setPracticeBoard(Array(9).fill(''));
    setPracticeTurn('X');
  };

  const handlePracticeCellClick = (idx) => {
    if (practiceBoard[idx] !== '' || practiceResult.winner || practiceResult.isDraw || practiceTurn !== 'X') {
      return;
    }

    const afterPlayer = [...practiceBoard];
    afterPlayer[idx] = 'X';
    const checkPlayer = evaluateBoard(afterPlayer);
    setPracticeBoard(afterPlayer);

    if (checkPlayer.winner === 'X') {
      setPracticeScore((s) => ({ ...s, wins: s.wins + 1 }));
      return;
    }
    if (checkPlayer.isDraw) {
      setPracticeScore((s) => ({ ...s, draws: s.draws + 1 }));
      return;
    }

    setPracticeTurn('O');
    if (practiceTimerRef.current) {
      clearTimeout(practiceTimerRef.current);
    }
    practiceTimerRef.current = setTimeout(() => {
      practiceTimerRef.current = null;
      const botIdx = chooseBotMove(afterPlayer, practiceDifficulty);
      if (botIdx === -1) return;
      const afterBot = [...afterPlayer];
      afterBot[botIdx] = 'O';
      const checkBot = evaluateBoard(afterBot);
      setPracticeBoard(afterBot);
      setPracticeTurn('X');

      if (checkBot.winner === 'O') {
        setPracticeScore((s) => ({ ...s, losses: s.losses + 1 }));
      } else if (checkBot.isDraw) {
        setPracticeScore((s) => ({ ...s, draws: s.draws + 1 }));
      }
    }, 260);
  };

  const incomingChallenges = matches.filter(
    (m) => m.status === 'pending' && m.opponent_id === user?.id
  );
  const outgoingChallenges = matches.filter(
    (m) => m.status === 'pending' && m.challenger_id === user?.id
  );
  const activeMatches = matches.filter((m) => m.status === 'active');
  const completedMatches = matches.filter((m) => m.status === 'completed');

  const focusedMatch =
    matches.find((m) => m.id === activeMatchId) ||
    activeMatches[0] ||
    completedMatches[0] ||
    null;

  // Live match timer
  useEffect(() => {
    if (!focusedMatch?.started_at) {
      setElapsedSeconds(0);
      return undefined;
    }
    const startMs = new Date(focusedMatch.started_at).getTime();
    if (focusedMatch.status === 'completed' && focusedMatch.ended_at) {
      const endMs = new Date(focusedMatch.ended_at).getTime();
      setElapsedSeconds(Math.max(0, Math.floor((endMs - startMs) / 1000)));
      return undefined;
    }
    if (focusedMatch.status !== 'active') {
      setElapsedSeconds(0);
      return undefined;
    }
    const tick = () => {
      setElapsedSeconds(Math.max(0, Math.floor((Date.now() - startMs) / 1000)));
    };
    tick();
    const timer = setInterval(tick, 1000);
    return () => clearInterval(timer);
  }, [focusedMatch?.id, focusedMatch?.status, focusedMatch?.started_at, focusedMatch?.ended_at]);

  const formatDuration = (secs) => {
    const m = Math.floor(secs / 60);
    const s = secs % 60;
    return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
  };

  if (loading) {
    return <LoadingSpinner text="Initializing Gaming Arena..." />;
  }

  return (
    <motion.div
      className="arena-page"
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
    >
      {/* Header */}
      <div className="arena-header">
        <div>
          <h1 className="arena-title">
            <Swords size={24} style={{ color: 'var(--accent-violet)' }} />
            1v1 Gaming Arena
          </h1>
          <p className="arena-subtitle">
            7 server-validated 1v1 disciplines — live WebSocket sync, timers &amp; persistent records.
          </p>
        </div>

        <div className="arena-mode-switch">
          <button
            type="button"
            className={`arena-mode-btn ${mode === 'duel' ? 'active' : ''}`}
            onClick={() => setMode('duel')}
          >
            <Users size={15} /> 1v1 Ranked Duel
          </button>
          <button
            type="button"
            className={`arena-mode-btn ${mode === 'practice' ? 'active' : ''}`}
            onClick={() => setMode('practice')}
          >
            <Bot size={15} /> Solo Practice
          </button>
          <button
            type="button"
            className={`arena-mode-btn ${mode === 'code_battle' ? 'active' : ''}`}
            onClick={() => setMode('code_battle')}
          >
            <Code2 size={15} /> Code Battle
          </button>
          <button
            type="button"
            className={`arena-mode-btn ${mode === 'code_golf' ? 'active' : ''}`}
            onClick={() => setMode('code_golf')}
          >
            <Sparkles size={15} /> Code Golf
          </button>
          <button
            type="button"
            className={`arena-mode-btn ${mode === 'bug_hunter' ? 'active' : ''}`}
            onClick={() => setMode('bug_hunter')}
          >
            <Bug size={15} /> Bug Hunter
          </button>
        </div>
      </div>

      {mode === 'code_battle' ? (
        <CodeBattleArena
          members={members}
          connectionState={connectionState}
          initialMatchId={requestedCodeMatchId}
        />
      ) : mode === 'code_golf' ? (
        <CodeGolfArena
          members={members}
          initialMatchId={requestedGolfMatchId}
          onReturnToArena={() => setMode('duel')}
        />
      ) : mode === 'bug_hunter' ? (
        <BugHunterArena
          members={members}
          initialAttemptId={requestedBhAttemptId}
          onReturnToArena={() => setMode('duel')}
        />
      ) : mode === 'practice' ? (
        /* ── Solo Unranked Practice ── */
        <div className="arena-practice-layout">
          <div className="card arena-board-card">
            <div className="arena-card-top">
              <div>
                <h2 className="card-title">Tic-Tac-Toe — Solo Practice</h2>
                <p className="card-subtitle">
                  Unranked training vs Citadel Bot (does not alter profile stats or points).
                </p>
              </div>
              <div className="arena-difficulty-switch">
                <button
                  type="button"
                  className={`btn btn-sm ${practiceDifficulty === 'casual' ? 'btn-primary' : 'btn-secondary'}`}
                  onClick={() => {
                    setPracticeDifficulty('casual');
                    resetPractice();
                  }}
                >
                  Casual
                </button>
                <button
                  type="button"
                  className={`btn btn-sm ${practiceDifficulty === 'tactical' ? 'btn-primary' : 'btn-secondary'}`}
                  onClick={() => {
                    setPracticeDifficulty('tactical');
                    resetPractice();
                  }}
                >
                  Tactical
                </button>
              </div>
            </div>

            <div className="arena-status-banner">
              {practiceResult.winner === 'X' ? (
                <span className="status-win">Victory! You outmaneuvered the Citadel Bot.</span>
              ) : practiceResult.winner === 'O' ? (
                <span className="status-loss">Defeat — Citadel Bot claimed the grid.</span>
              ) : practiceResult.isDraw ? (
                <span className="status-draw">Stalemate — Draw.</span>
              ) : practiceTurn === 'X' ? (
                <span className="status-turn">Your Turn (X)</span>
              ) : (
                <span className="status-wait">Citadel Bot thinking (O)...</span>
              )}
            </div>

            <div className="ttt-grid">
              {practiceBoard.map((cell, idx) => {
                const isWinCell = practiceResult.line?.includes(idx);
                return (
                  <button
                    key={idx}
                    type="button"
                    className={`ttt-cell ${cell ? `mark-${cell}` : ''} ${isWinCell ? 'winning' : ''}`}
                    disabled={
                      cell !== '' ||
                      !!practiceResult.winner ||
                      practiceResult.isDraw ||
                      practiceTurn !== 'X'
                    }
                    onClick={() => handlePracticeCellClick(idx)}
                  >
                    {cell}
                  </button>
                );
              })}
            </div>

            <div className="arena-board-footer">
              <div className="practice-tally">
                <span className="badge badge-green">Wins: {practiceScore.wins}</span>
                <span className="badge badge-blue">Draws: {practiceScore.draws}</span>
                <span className="badge badge-red">Losses: {practiceScore.losses}</span>
              </div>
              <button type="button" className="btn btn-secondary" onClick={resetPractice}>
                <RotateCcw size={14} /> New Round
              </button>
            </div>
          </div>
        </div>
      ) : (
        /* ── 1v1 Ranked Arena ── */
        <div className="arena-grid-layout">
          {/* Left Column: Challenge & Match Queue */}
          <div className="arena-sidebar-col">
            {/* Challenge Form */}
            <div className="card">
              <div className="card-header" style={{ marginBottom: 'var(--space-3)' }}>
                <h3 className="card-title">Issue 1v1 Challenge</h3>
                <span className={`chat-link-status state-${connectionState}`}>
                  <Radio size={11} />
                  {connectionState === 'connected' ? 'Live' : 'Syncing'}
                </span>
              </div>

              {members.length === 0 ? (
                <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-muted)' }}>
                  No other active members yet. Invite a friend via the Admin Panel or use Solo Practice!
                </p>
              ) : (
                <form onSubmit={handleSendChallenge} className="arena-challenge-form">
                  <select
                    className="form-input"
                    value={selectedGameType}
                    onChange={(e) => setSelectedGameType(e.target.value)}
                  >
                    {ARENA_GAMES.map((g) => (
                      <option key={g.id} value={g.id}>
                        {g.name}
                      </option>
                    ))}
                  </select>
                  <select
                    className="form-input"
                    value={selectedOpponentId}
                    onChange={(e) => setSelectedOpponentId(e.target.value)}
                  >
                    {members.map((m) => (
                      <option key={m.id} value={m.id}>
                        {m.display_name} (@{m.username})
                      </option>
                    ))}
                  </select>
                  <button
                    type="submit"
                    className="btn btn-primary"
                    disabled={busyAction || !selectedOpponentId}
                  >
                    <Swords size={15} /> Challenge to {getGameLabel(selectedGameType)}
                  </button>
                </form>
              )}
            </div>

            {/* Incoming Challenges */}
            {incomingChallenges.length > 0 && (
              <div className="card">
                <h3 className="card-title" style={{ marginBottom: 'var(--space-3)' }}>
                  Incoming Challenges ({incomingChallenges.length})
                </h3>
                <div className="arena-list">
                  {incomingChallenges.map((m) => (
                    <div key={m.id} className="arena-challenge-row">
                      <Avatar user={m.challenger} size="sm" />
                      <div className="arena-challenge-meta">
                        <div className="arena-challenge-name">{m.challenger.display_name}</div>
                        <div className="arena-challenge-sub">@{m.challenger.username} · {getGameLabel(m.game_type)}</div>
                      </div>
                      <div className="arena-challenge-btns">
                        <button
                          type="button"
                          className="btn btn-sm btn-primary"
                          disabled={busyAction}
                          onClick={() => handleRespond(m.id, 'accept')}
                        >
                          <Check size={14} /> Accept
                        </button>
                        <button
                          type="button"
                          className="btn btn-sm btn-secondary"
                          disabled={busyAction}
                          onClick={() => handleRespond(m.id, 'decline')}
                        >
                          <X size={14} />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Outgoing Challenges */}
            {outgoingChallenges.length > 0 && (
              <div className="card">
                <h3 className="card-title" style={{ marginBottom: 'var(--space-3)' }}>
                  Sent Challenges ({outgoingChallenges.length})
                </h3>
                <div className="arena-list">
                  {outgoingChallenges.map((m) => (
                    <div key={m.id} className="arena-challenge-row">
                      <Avatar user={m.opponent} size="sm" />
                      <div className="arena-challenge-meta">
                        <div className="arena-challenge-name">{m.opponent.display_name}</div>
                        <div className="arena-challenge-sub">Awaiting response...</div>
                      </div>
                      <button
                        type="button"
                        className="btn btn-sm btn-ghost"
                        disabled={busyAction}
                        onClick={() => handleRespond(m.id, 'cancel')}
                      >
                        Cancel
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Active Matches Selector */}
            {activeMatches.length > 0 && (
              <div className="card">
                <h3 className="card-title" style={{ marginBottom: 'var(--space-3)' }}>
                  Active Duels ({activeMatches.length})
                </h3>
                <div className="arena-list">
                  {activeMatches.map((m) => {
                    const opp = m.player_x_id === user?.id ? m.player_o : m.player_x;
                    const myMark = m.player_x_id === user?.id ? 'X' : 'O';
                    const isMyTurn = m.current_turn === myMark;
                    return (
                      <button
                        key={m.id}
                        type="button"
                        className={`arena-match-selector ${focusedMatch?.id === m.id ? 'selected' : ''}`}
                        onClick={() => setActiveMatchId(m.id)}
                      >
                        <Avatar user={opp} size="sm" />
                        <div className="arena-challenge-meta">
                          <div className="arena-challenge-name">
                            {getGameLabel(m.game_type)} · vs {opp.display_name}
                          </div>
                          <div className="arena-challenge-sub">
                            {['rock_paper_scissors', 'word_guessing', 'reaction_time'].includes(m.game_type)
                              ? `Score ${m.score_x}-${m.score_o} · Move ${m.moves_count}`
                              : `${isMyTurn ? 'Your turn' : "Opponent's turn"} · Move ${m.moves_count}`}
                          </div>
                        </div>
                        <span className={`badge ${isMyTurn ? 'badge-green' : 'badge-amber'}`}>
                          {myMark}
                        </span>
                      </button>
                    );
                  })}
                </div>
              </div>
            )}
          </div>

          {/* Right Column: Active Board & Match History */}
          <div className="arena-main-col">
            {focusedMatch ? (
              <div className="card arena-board-card">
                <div className="arena-match-topbar">
                  <span className="badge badge-violet">{getGameLabel(focusedMatch.game_type)}</span>
                  <span className="arena-timer-pill">
                    <Clock size={13} /> {formatDuration(elapsedSeconds)}
                  </span>
                </div>

                <div className="arena-players-bar">
                  <div className={`arena-player-pill ${focusedMatch.current_turn === 'X' && focusedMatch.status === 'active' ? 'turn' : ''}`}>
                    <Avatar user={focusedMatch.player_x} size="sm" />
                    <div>
                      <div className="arena-player-name">{focusedMatch.player_x.display_name}</div>
                      <div className="arena-player-role">
                        Player 1 · Score: {focusedMatch.score_x ?? 0}
                      </div>
                    </div>
                  </div>

                  <span className="arena-vs">VS</span>

                  <div className={`arena-player-pill ${focusedMatch.current_turn === 'O' && focusedMatch.status === 'active' ? 'turn' : ''}`}>
                    <Avatar user={focusedMatch.player_o} size="sm" />
                    <div>
                      <div className="arena-player-name">{focusedMatch.player_o.display_name}</div>
                      <div className="arena-player-role">
                        Player 2 · Score: {focusedMatch.score_o ?? 0}
                      </div>
                    </div>
                  </div>
                </div>

                {/* Match Status Banner */}
                <div className="arena-status-banner">
                  {focusedMatch.status === 'active' ? (
                    ['rock_paper_scissors', 'word_guessing', 'reaction_time'].includes(focusedMatch.game_type) ||
                    (focusedMatch.game_type === 'battleship' && focusedMatch.game_state?.phase === 'placement') ? (
                      <span className="status-turn">Match Active — Both Players Live</span>
                    ) : (focusedMatch.player_x_id === user?.id && focusedMatch.current_turn === 'X') ||
                      (focusedMatch.player_o_id === user?.id && focusedMatch.current_turn === 'O') ? (
                      <span className="status-turn">Your Turn — Make your move</span>
                    ) : (
                      <span className="status-wait">Waiting for opponent&apos;s move...</span>
                    )
                  ) : focusedMatch.status === 'completed' ? (
                    focusedMatch.is_draw ? (
                      <span className="status-draw">Draw! (+5 pts each)</span>
                    ) : focusedMatch.winner_id === user?.id ? (
                      <span className="status-win">
                        <Sparkles size={15} /> Victory! (+25 points awarded)
                      </span>
                    ) : (
                      <span className="status-loss">Defeat — Better luck next round.</span>
                    )
                  ) : (
                    <span className="status-wait">Match {focusedMatch.status}</span>
                  )}
                </div>

                {/* Active Game Board */}
                <ArenaGameBoard
                  match={focusedMatch}
                  currentUserId={user?.id}
                  busyAction={busyAction}
                  onMove={(payload) => handleMakeMove(focusedMatch, payload)}
                />

                <div className="arena-board-footer">
                  <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
                    Match ID: {focusedMatch.id.slice(0, 8)} · Moves: {focusedMatch.moves_count}
                  </span>

                  <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
                    {focusedMatch.status === 'active' && (
                      <button
                        type="button"
                        className="btn btn-sm btn-danger"
                        disabled={busyAction}
                        onClick={() => handleForfeit(focusedMatch.id)}
                      >
                        <Flag size={14} /> Forfeit
                      </button>
                    )}
                    {focusedMatch.status === 'completed' && (
                      <button
                        type="button"
                        className="btn btn-sm btn-primary"
                        disabled={busyAction}
                        onClick={() => handleRematch(focusedMatch.id)}
                      >
                        <RotateCcw size={14} /> Rematch
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ) : (
              <div className="card">
                <div className="empty-state" style={{ padding: 'var(--space-12)' }}>
                  <Swords size={40} />
                  <h3>No Active Duel Selected</h3>
                  <p>
                    Challenge a member from the panel on the left, accept an incoming challenge, or try Solo Practice above.
                  </p>
                </div>
              </div>
            )}

            {/* Persistent Match History */}
            <div className="card">
              <div className="card-header">
                <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <Trophy size={18} style={{ color: 'var(--accent-amber)' }} />
                  Recent Ranked Matches
                </h3>
              </div>

              {completedMatches.length === 0 ? (
                <div className="empty-state" style={{ padding: 'var(--space-6)' }}>
                  <Clock size={28} />
                  <p>Completed 1v1 duels will be recorded here permanently.</p>
                </div>
              ) : (
                <div className="arena-history-list">
                  {completedMatches.slice(0, 10).map((m) => {
                    const opp = m.player_x_id === user?.id ? m.player_o : m.player_x;
                    const outcome = m.is_draw
                      ? 'Draw'
                      : m.winner_id === user?.id
                      ? 'Victory'
                      : 'Defeat';
                    const badgeClass = m.is_draw
                      ? 'badge-blue'
                      : m.winner_id === user?.id
                      ? 'badge-green'
                      : 'badge-red';

                    return (
                      <div
                        key={m.id}
                        className="arena-history-row"
                        onClick={() => setActiveMatchId(m.id)}
                      >
                        <Avatar user={opp} size="sm" />
                        <div style={{ flex: 1, minWidth: 0 }}>
                          <div style={{ fontWeight: 600, fontSize: 'var(--text-sm)' }}>
                            {getGameLabel(m.game_type)} vs {opp.display_name}
                          </div>
                          <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
                            {m.ended_at ? new Date(m.ended_at).toLocaleString() : ''} · {m.moves_count} moves
                          </div>
                        </div>
                        <span className={`badge ${badgeClass}`}>{outcome}</span>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </motion.div>
  );
}
