/**
 * GOD'S ASSYLUM — Multiplayer Game Zone
 * Room creation, room-code joining, host controls, countdown timers,
 * real-time WebSocket scores, 6 server-validated multiplayer modes, & history.
 */
import React, { useState, useEffect, useCallback } from 'react';
import { motion } from 'framer-motion';
import {
  Users,
  Plus,
  LogIn,
  Play,
  SkipForward,
  RotateCcw,
  LogOut,
  Copy,
  Trophy,
  Clock,
  Crown,
  Radio,
  Zap,
  Sparkles,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { multiplayerAPI } from '../services/api';
import useChatSocket from '../hooks/useChatSocket';
import Avatar from '../components/Avatar';
import LoadingSpinner from '../components/LoadingSpinner';
import '../styles/multiplayer.css';

const MP_GAMES = [
  { id: 'trivia', name: 'Multiplayer Trivia' },
  { id: 'quiz_battle', name: 'Quiz Battle' },
  { id: 'word_guessing', name: 'Word Guessing' },
  { id: 'reaction', name: 'Reaction Competition' },
  { id: 'general_knowledge', name: 'General Knowledge' },
  { id: 'custom', name: 'Custom Game Room' },
];

function getMpGameLabel(id) {
  return MP_GAMES.find((g) => g.id === id)?.name || id;
}

export default function MultiplayerZonePage() {
  const { user, refreshUser } = useAuth();
  const { success, error: showError } = useToast();

  const [rooms, setRooms] = useState([]);
  const [history, setHistory] = useState([]);
  const [activeRoomId, setActiveRoomId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  // Create Room Form
  const [title, setTitle] = useState('');
  const [gameType, setGameType] = useState('trivia');
  const [maxPlayers, setMaxPlayers] = useState(6);
  const [totalRounds, setTotalRounds] = useState(5);
  const [roundDuration, setRoundDuration] = useState(20);
  const [joinCode, setJoinCode] = useState('');

  // Custom question builder (for custom rooms)
  const [customPrompt, setCustomPrompt] = useState('');
  const [customOptions, setCustomOptions] = useState(['', '', '', '']);
  const [customCorrect, setCustomCorrect] = useState(0);
  const [customQuestions, setCustomQuestions] = useState([]);

  // Round Inputs & Timers
  const [wordGuess, setWordGuess] = useState('');
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [reactionGo, setReactionGo] = useState(false);

  const loadData = useCallback(async () => {
    try {
      setLoading(true);
      const [roomList, histList] = await Promise.all([
        multiplayerAPI.listRooms(),
        multiplayerAPI.listHistory(),
      ]);
      setRooms(roomList || []);
      setHistory(histList || []);
      const joined = (roomList || []).find((r) =>
        r.players.some((p) => p.user_id === user?.id)
      );
      if (joined) {
        setActiveRoomId((prev) => prev || joined.id);
      }
    } catch (err) {
      showError(err.message || 'Failed to load Multiplayer Zone.');
    } finally {
      setLoading(false);
    }
  }, [showError, user?.id]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const upsertRoom = useCallback(
    (incoming) => {
      if (incoming.status === 'completed') {
        setHistory((prev) => [incoming, ...prev.filter((r) => r.id !== incoming.id)]);
        refreshUser();
      }
      setRooms((prev) => {
        if (incoming.status === 'cancelled') {
          return prev.filter((r) => r.id !== incoming.id);
        }
        const idx = prev.findIndex((r) => r.id === incoming.id);
        if (idx !== -1) {
          const next = [...prev];
          next[idx] = incoming;
          return next;
        }
        return [incoming, ...prev];
      });
      if (incoming.players?.some((p) => p.user_id === user?.id)) {
        setActiveRoomId(incoming.id);
      }
    },
    [refreshUser, user?.id]
  );

  const handleSocketEvent = useCallback(
    (event) => {
      if (event.type === 'mp_room_update' && event.room) {
        upsertRoom(event.room);
      }
    },
    [upsertRoom]
  );

  const activeRoom =
    rooms.find((r) => r.id === activeRoomId) ||
    history.find((r) => r.id === activeRoomId) ||
    null;

  const { connectionState } = useChatSocket({
    room: activeRoom ? `mp:${activeRoom.id}` : null,
    onEvent: handleSocketEvent,
    enabled: !!user,
  });

  // Countdown Timer synced to server_now / round_deadline
  useEffect(() => {
    const gs = activeRoom?.game_state;
    if (!activeRoom || activeRoom.status !== 'active' || gs?.round_phase !== 'open' || !gs?.round_deadline) {
      setSecondsLeft(0);
      return undefined;
    }
    const offset = gs.server_now ? new Date(gs.server_now).getTime() - Date.now() : 0;
    const deadlineMs = new Date(gs.round_deadline).getTime();

    const tick = () => {
      const nowServer = Date.now() + offset;
      setSecondsLeft(Math.max(0, Math.ceil((deadlineMs - nowServer) / 1000)));
    };
    tick();
    const timer = setInterval(tick, 500);
    return () => clearInterval(timer);
  }, [activeRoom]);

  // Reaction competition GO timer
  useEffect(() => {
    const gs = activeRoom?.game_state;
    if (
      !activeRoom ||
      activeRoom.game_type !== 'reaction' ||
      activeRoom.status !== 'active' ||
      gs?.round_phase !== 'open' ||
      !gs?.go_at ||
      !gs?.server_now
    ) {
      setReactionGo(false);
      return undefined;
    }
    const remaining = Math.max(
      0,
      new Date(gs.go_at).getTime() - new Date(gs.server_now).getTime()
    );
    if (remaining === 0) {
      setReactionGo(true);
      return undefined;
    }
    setReactionGo(false);
    const t = setTimeout(() => setReactionGo(true), remaining);
    return () => clearTimeout(t);
  }, [activeRoom]);

  const handleAddCustomQuestion = () => {
    const cleanPrompt = customPrompt.trim();
    const cleanOpts = customOptions.map((o) => o.trim()).filter(Boolean);
    if (cleanPrompt.length < 3 || cleanOpts.length < 2) {
      showError('Enter a question prompt and at least 2 options.');
      return;
    }
    const safeCorrect = Math.min(customCorrect, cleanOpts.length - 1);
    setCustomQuestions((prev) => [
      ...prev,
      { prompt: cleanPrompt, options: cleanOpts, correct_index: safeCorrect },
    ]);
    setCustomPrompt('');
    setCustomOptions(['', '', '', '']);
    setCustomCorrect(0);
  };

  const handleCreateRoom = async (e) => {
    e.preventDefault();
    if (!title.trim() || busy) return;
    try {
      setBusy(true);
      const created = await multiplayerAPI.createRoom({
        title: title.trim(),
        game_type: gameType,
        max_players: Number(maxPlayers),
        total_rounds: Number(totalRounds),
        round_duration_seconds: Number(roundDuration),
        custom_questions: gameType === 'custom' && customQuestions.length > 0 ? customQuestions : null,
      });
      upsertRoom(created);
      setActiveRoomId(created.id);
      setTitle('');
      setCustomQuestions([]);
      success(`Room ${created.room_code} created!`);
    } catch (err) {
      showError(err.message || 'Could not create room.');
    } finally {
      setBusy(false);
    }
  };

  const handleJoinByCode = async (e) => {
    e.preventDefault();
    if (!joinCode.trim() || busy) return;
    try {
      setBusy(true);
      const joined = await multiplayerAPI.joinByCode(joinCode.trim());
      upsertRoom(joined);
      setActiveRoomId(joined.id);
      setJoinCode('');
      success(`Joined room ${joined.room_code}!`);
    } catch (err) {
      showError(err.message || 'Could not join room.');
    } finally {
      setBusy(false);
    }
  };

  const handleLeave = async (roomId) => {
    try {
      setBusy(true);
      await multiplayerAPI.leaveRoom(roomId);
      setActiveRoomId(null);
      await loadData();
      success('Left room.');
    } catch (err) {
      showError(err.message || 'Could not leave room.');
    } finally {
      setBusy(false);
    }
  };

  const handleStart = async (roomId) => {
    try {
      setBusy(true);
      const updated = await multiplayerAPI.startRoom(roomId);
      upsertRoom(updated);
      success('Match started!');
    } catch (err) {
      showError(err.message || 'Could not start match.');
    } finally {
      setBusy(false);
    }
  };

  const handleSubmit = async (roomId, payload) => {
    try {
      setBusy(true);
      const updated = await multiplayerAPI.submitAction(roomId, payload);
      upsertRoom(updated);
    } catch (err) {
      showError(err.message || 'Submission failed.');
    } finally {
      setBusy(false);
    }
  };

  const handleNextRound = async (roomId) => {
    try {
      setBusy(true);
      const updated = await multiplayerAPI.nextRound(roomId);
      upsertRoom(updated);
    } catch (err) {
      showError(err.message || 'Could not advance round.');
    } finally {
      setBusy(false);
    }
  };

  const handleRematch = async (roomId) => {
    try {
      setBusy(true);
      const created = await multiplayerAPI.rematch(roomId);
      upsertRoom(created);
      setActiveRoomId(created.id);
      success(`Rematch room ${created.room_code} created!`);
    } catch (err) {
      showError(err.message || 'Could not start rematch.');
    } finally {
      setBusy(false);
    }
  };

  if (loading) {
    return <LoadingSpinner text="Loading Multiplayer Game Zone..." />;
  }

  const isMember = activeRoom?.players?.some((p) => p.user_id === user?.id);
  const isHost = activeRoom?.host_id === user?.id;
  const gs = activeRoom?.game_state || {};

  return (
    <motion.div
      className="mp-page"
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
    >
      {/* Header */}
      <div className="mp-header">
        <div>
          <h1 className="mp-title">
            <Users size={24} style={{ color: 'var(--accent-cyan)' }} />
            Multiplayer Game Zone
          </h1>
          <p className="mp-subtitle">
            Create rooms, join by room code, compete live with server-validated rounds &amp; scoreboards.
          </p>
        </div>

        <span className={`chat-link-status state-${connectionState}`}>
          <Radio size={12} />
          {connectionState === 'connected' ? 'Live Sync' : 'Syncing'}
        </span>
      </div>

      {/* Main Grid */}
      <div className="mp-grid-layout">
        {/* Left Sidebar: Create / Join / Rooms */}
        <div className="mp-sidebar-col">
          {/* Join by Code */}
          <div className="card">
            <h3 className="card-title" style={{ marginBottom: 'var(--space-3)' }}>
              Join by Room Code
            </h3>
            <form onSubmit={handleJoinByCode} className="mp-join-form">
              <input
                type="text"
                className="form-input mp-code-input"
                placeholder="e.g. A7K9X2"
                maxLength={12}
                value={joinCode}
                onChange={(e) => setJoinCode(e.target.value.toUpperCase())}
              />
              <button type="submit" className="btn btn-primary" disabled={busy || !joinCode.trim()}>
                <LogIn size={15} /> Join
              </button>
            </form>
          </div>

          {/* Create Room */}
          <div className="card">
            <h3 className="card-title" style={{ marginBottom: 'var(--space-3)' }}>
              Create Game Room
            </h3>
            <form onSubmit={handleCreateRoom} className="mp-create-form">
              <div className="form-group">
                <label className="form-label">Room Name</label>
                <input
                  type="text"
                  className="form-input"
                  placeholder="Midnight Trivia Showdown"
                  maxLength={80}
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Game Mode</label>
                <select
                  className="form-input"
                  value={gameType}
                  onChange={(e) => setGameType(e.target.value)}
                >
                  {MP_GAMES.map((g) => (
                    <option key={g.id} value={g.id}>
                      {g.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="mp-form-row">
                <div className="form-group">
                  <label className="form-label">Max Players</label>
                  <input
                    type="number"
                    className="form-input"
                    min={2}
                    max={12}
                    value={maxPlayers}
                    onChange={(e) => setMaxPlayers(e.target.value)}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Rounds</label>
                  <input
                    type="number"
                    className="form-input"
                    min={1}
                    max={10}
                    value={totalRounds}
                    onChange={(e) => setTotalRounds(e.target.value)}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Timer (s)</label>
                  <input
                    type="number"
                    className="form-input"
                    min={10}
                    max={60}
                    value={roundDuration}
                    onChange={(e) => setRoundDuration(e.target.value)}
                  />
                </div>
              </div>

              {gameType === 'custom' && (
                <div className="mp-custom-box">
                  <div className="mp-custom-title">
                    Custom Questions ({customQuestions.length} added)
                  </div>
                  <input
                    type="text"
                    className="form-input"
                    placeholder="Question prompt..."
                    value={customPrompt}
                    onChange={(e) => setCustomPrompt(e.target.value)}
                  />
                  <div className="mp-custom-opts">
                    {customOptions.map((opt, idx) => (
                      <div key={idx} className="mp-custom-opt-row">
                        <input
                          type="radio"
                          name="customCorrect"
                          checked={customCorrect === idx}
                          onChange={() => setCustomCorrect(idx)}
                          title="Mark as correct option"
                        />
                        <input
                          type="text"
                          className="form-input"
                          placeholder={`Option ${idx + 1}`}
                          value={opt}
                          onChange={(e) => {
                            const copy = [...customOptions];
                            copy[idx] = e.target.value;
                            setCustomOptions(copy);
                          }}
                        />
                      </div>
                    ))}
                  </div>
                  <button
                    type="button"
                    className="btn btn-sm btn-secondary"
                    onClick={handleAddCustomQuestion}
                  >
                    + Add Question
                  </button>
                </div>
              )}

              <button type="submit" className="btn btn-primary" disabled={busy || !title.trim()}>
                <Plus size={15} /> Create Room
              </button>
            </form>
          </div>

          {/* Open Rooms List */}
          {rooms.length > 0 && (
            <div className="card">
              <h3 className="card-title" style={{ marginBottom: 'var(--space-3)' }}>
                Active &amp; Open Rooms ({rooms.length})
              </h3>
              <div className="mp-room-list">
                {rooms.map((r) => (
                  <button
                    key={r.id}
                    type="button"
                    className={`mp-room-row ${activeRoom?.id === r.id ? 'selected' : ''}`}
                    onClick={() => setActiveRoomId(r.id)}
                  >
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div className="mp-room-row-title">{r.title}</div>
                      <div className="mp-room-row-sub">
                        {getMpGameLabel(r.game_type)} · {r.players.length}/{r.max_players} players
                      </div>
                    </div>
                    <span className="badge badge-blue">{r.room_code}</span>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right Main Column: Active Room + Match History */}
        <div className="mp-main-col">
          {activeRoom ? (
            <div className="card mp-arena-card">
              <div className="mp-room-header">
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', flexWrap: 'wrap' }}>
                    <h2 className="card-title">{activeRoom.title}</h2>
                    <span className="badge badge-violet">{getMpGameLabel(activeRoom.game_type)}</span>
                    <span className={`badge ${activeRoom.status === 'active' ? 'badge-green' : activeRoom.status === 'completed' ? 'badge-blue' : 'badge-amber'}`}>
                      {activeRoom.status}
                    </span>
                  </div>
                  <div className="mp-room-meta">
                    <span>
                      Room Code: <strong className="mp-code-chip">{activeRoom.room_code}</strong>
                    </span>
                    <button
                      type="button"
                      className="btn btn-sm btn-ghost"
                      onClick={() => {
                        navigator.clipboard.writeText(activeRoom.room_code);
                        success('Room code copied!');
                      }}
                    >
                      <Copy size={13} /> Copy
                    </button>
                    {activeRoom.status !== 'waiting' && (
                      <span>
                        Round {activeRoom.current_round} / {activeRoom.total_rounds}
                      </span>
                    )}
                  </div>
                </div>

                <div className="mp-host-controls">
                  {activeRoom.status === 'active' && gs.round_phase === 'open' && (
                    <span className={`mp-countdown ${secondsLeft <= 5 ? 'urgent' : ''}`}>
                      <Clock size={14} /> {secondsLeft}s
                    </span>
                  )}

                  {activeRoom.status === 'waiting' && !isMember && (
                    <button
                      type="button"
                      className="btn btn-sm btn-primary"
                      disabled={busy}
                      onClick={() =>
                        multiplayerAPI
                          .joinByCode(activeRoom.room_code)
                          .then(upsertRoom)
                          .catch((e) => showError(e.message))
                      }
                    >
                      <LogIn size={14} /> Join Room
                    </button>
                  )}

                  {activeRoom.status === 'waiting' && isMember && (
                    <button
                      type="button"
                      className="btn btn-sm btn-ghost"
                      disabled={busy}
                      onClick={() => handleLeave(activeRoom.id)}
                    >
                      <LogOut size={14} /> Leave
                    </button>
                  )}

                  {activeRoom.status === 'waiting' && isHost && (
                    <button
                      type="button"
                      className="btn btn-sm btn-primary"
                      disabled={busy || activeRoom.players.length < 2}
                      onClick={() => handleStart(activeRoom.id)}
                    >
                      <Play size={14} /> Start Match
                    </button>
                  )}

                  {activeRoom.status === 'active' && isHost && (
                    <button
                      type="button"
                      className="btn btn-sm btn-secondary"
                      disabled={busy}
                      onClick={() => handleNextRound(activeRoom.id)}
                    >
                      <SkipForward size={14} />{' '}
                      {gs.round_phase === 'open'
                        ? 'Reveal / End Round'
                        : activeRoom.current_round >= activeRoom.total_rounds
                        ? 'Finish Match'
                        : 'Next Round'}
                    </button>
                  )}

                  {activeRoom.status === 'completed' && isHost && (
                    <button
                      type="button"
                      className="btn btn-sm btn-primary"
                      disabled={busy}
                      onClick={() => handleRematch(activeRoom.id)}
                    >
                      <RotateCcw size={14} /> Rematch
                    </button>
                  )}
                </div>
              </div>

              {/* Winner Announcement */}
              {activeRoom.status === 'completed' && (
                <div className="mp-winner-banner">
                  <Sparkles size={18} />
                  {activeRoom.winner ? (
                    <span>
                      Winner: <strong>{activeRoom.winner.display_name}</strong> (@{activeRoom.winner.username})!
                    </span>
                  ) : (
                    <span>Match Complete — Tied Score!</span>
                  )}
                </div>
              )}

              {/* Active Round Gameplay */}
              {activeRoom.status === 'active' && (
                <div className="mp-stage">
                  {/* Quiz / Trivia / GK / Custom */}
                  {['trivia', 'quiz_battle', 'general_knowledge', 'custom'].includes(activeRoom.game_type) && gs.question && (
                    <div className="mp-quiz-box">
                      <h3 className="mp-question-prompt">{gs.question.prompt}</h3>
                      <div className="mp-options-grid">
                        {gs.question.options.map((opt, idx) => {
                          const revealed = gs.round_phase !== 'open';
                          const isCorrect = revealed && gs.question.correct_index === idx;
                          const isPicked = gs.my_submission?.answer_index === idx;
                          const isWrongPicked = revealed && isPicked && !isCorrect;
                          return (
                            <button
                              key={idx}
                              type="button"
                              className={`mp-option-btn ${isPicked ? 'picked' : ''} ${isCorrect ? 'correct' : ''} ${isWrongPicked ? 'wrong' : ''}`}
                              disabled={busy || gs.my_submitted || revealed || !isMember}
                              onClick={() => handleSubmit(activeRoom.id, { answer_index: idx })}
                            >
                              <span className="mp-opt-letter">{String.fromCharCode(65 + idx)}</span>
                              <span>{opt}</span>
                            </button>
                          );
                        })}
                      </div>
                      {gs.my_submitted && gs.round_phase === 'open' && (
                        <div className="mp-wait-note">
                          Answer locked ({gs.submitted_user_ids?.length || 0}/{activeRoom.players.length} submitted).
                        </div>
                      )}
                    </div>
                  )}

                  {/* Word Guessing */}
                  {activeRoom.game_type === 'word_guessing' && (
                    <div className="mp-wg-box">
                      <div className="wg-grid">
                        {Array.from({ length: gs.max_attempts || 6 }, (_, r) => {
                          const row = (gs.my_guesses || [])[r];
                          return (
                            <div key={r} className="wg-row">
                              {Array.from({ length: gs.word_length || 5 }, (__, c) => {
                                const ch = row ? row.word[c] : '';
                                const fb = row ? row.feedback[c] : 'empty';
                                return (
                                  <div key={c} className={`wg-tile status-${fb}`}>
                                    {ch}
                                  </div>
                                );
                              })}
                            </div>
                          );
                        })}
                      </div>

                      {gs.secret_word && (
                        <div className="wg-reveal">
                          Secret Word: <strong>{gs.secret_word}</strong>
                        </div>
                      )}

                      {gs.round_phase === 'open' && !gs.my_submitted && isMember && (
                        <form
                          className="wg-form"
                          onSubmit={(e) => {
                            e.preventDefault();
                            if (wordGuess.length === (gs.word_length || 5)) {
                              handleSubmit(activeRoom.id, { guess: wordGuess });
                              setWordGuess('');
                            }
                          }}
                        >
                          <input
                            type="text"
                            className="form-input wg-input"
                            maxLength={gs.word_length || 5}
                            placeholder="5-letter word..."
                            value={wordGuess}
                            onChange={(e) =>
                              setWordGuess(e.target.value.replace(/[^a-zA-Z]/g, '').toUpperCase())
                            }
                          />
                          <button
                            type="submit"
                            className="btn btn-primary"
                            disabled={busy || wordGuess.length !== (gs.word_length || 5)}
                          >
                            Guess
                          </button>
                        </form>
                      )}
                    </div>
                  )}

                  {/* Reaction Competition */}
                  {activeRoom.game_type === 'reaction' && (
                    <div className="mp-reaction-box">
                      {gs.round_phase === 'open' ? (
                        <button
                          type="button"
                          className={`rt-tap-pad ${reactionGo ? 'go' : 'steady'} ${gs.my_submitted ? 'tapped' : ''}`}
                          disabled={busy || gs.my_submitted || !isMember}
                          onClick={() => handleSubmit(activeRoom.id, { action: 'tap' })}
                        >
                          {gs.my_submitted ? (
                            gs.taps?.[user?.id]?.false_start ? (
                              <span>FALSE START! (0 pts)</span>
                            ) : (
                              <span>{gs.taps?.[user?.id]?.ms} ms — Waiting for others...</span>
                            )
                          ) : reactionGo ? (
                            <span><Zap size={20} /> TAP NOW!</span>
                          ) : (
                            <span>HOLD... Wait for GREEN</span>
                          )}
                        </button>
                      ) : (
                        <div className="mp-wait-note">
                          Round {activeRoom.current_round} complete — Host can start next round!
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}

              {/* Live Scoreboard */}
              <div>
                <h4 className="mp-scoreboard-title">Live Scoreboard</h4>
                <div className="mp-scoreboard">
                  {activeRoom.players.map((p, idx) => (
                    <div key={p.user_id} className="mp-player-row">
                      <span className="mp-rank">#{idx + 1}</span>
                      <Avatar user={p.user} size="sm" />
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <div className="mp-player-name">
                          {p.user.display_name}
                          {p.user_id === activeRoom.host_id && (
                            <Crown size={13} style={{ color: 'var(--accent-amber)', marginLeft: 6 }} />
                          )}
                        </div>
                        <div className="mp-player-handle">@{p.user.username}</div>
                      </div>
                      {activeRoom.status === 'active' && gs.submitted_user_ids?.includes(p.user_id) && (
                        <span className="badge badge-green">Locked</span>
                      )}
                      <span className="mp-score-pill">{p.score} pts</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div className="card">
              <div className="empty-state" style={{ padding: 'var(--space-12)' }}>
                <Users size={40} />
                <h3>No Multiplayer Room Selected</h3>
                <p>
                  Create a new room on the left, or enter a 6-character room code to join friends.
                </p>
              </div>
            </div>
          )}

          {/* Match History */}
          <div className="card">
            <div className="card-header">
              <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                <Trophy size={18} style={{ color: 'var(--accent-amber)' }} />
                Multiplayer Match History
              </h3>
            </div>
            {history.length === 0 ? (
              <div className="empty-state" style={{ padding: 'var(--space-6)' }}>
                <Clock size={28} />
                <p>Completed multiplayer rooms will appear here.</p>
              </div>
            ) : (
              <div className="mp-room-list">
                {history.slice(0, 10).map((r) => (
                  <div
                    key={r.id}
                    className="mp-room-row"
                    onClick={() => setActiveRoomId(r.id)}
                  >
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div className="mp-room-row-title">{r.title}</div>
                      <div className="mp-room-row-sub">
                        {getMpGameLabel(r.game_type)} · {r.players.length} players ·{' '}
                        {r.ended_at ? new Date(r.ended_at).toLocaleString() : ''}
                      </div>
                    </div>
                    <span className="badge badge-green">
                      {r.winner ? `🏆 ${r.winner.display_name}` : 'Tie'}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </motion.div>
  );
}
