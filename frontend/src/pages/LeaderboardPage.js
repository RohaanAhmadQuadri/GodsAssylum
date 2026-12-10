/**
 * GOD'S ASSYLUM — Syndicate Leaderboards
 * Gaming Rankings (All-Time / Weekly / Monthly & Game-Specific)
 * + Separate Platform Uptime Leaderboard (no online/offline indicators).
 */
import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Trophy, Clock, Crown, Award, Swords, Code2, Bug } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { leaderboardAPI, codeGolfAPI, bugHunterAPI } from '../services/api';
import Avatar from '../components/Avatar';
import LoadingSpinner from '../components/LoadingSpinner';
import '../styles/leaderboard.css';

const GAME_FILTERS = [
  { id: 'all', name: 'All Games' },
  { id: 'tic_tac_toe', name: 'Tic-Tac-Toe' },
  { id: 'rock_paper_scissors', name: 'Rock Paper Scissors' },
  { id: 'connect_four', name: 'Connect Four' },
  { id: 'chess', name: 'Chess' },
  { id: 'battleship', name: 'Battleship' },
  { id: 'word_guessing', name: 'Word Guessing' },
  { id: 'reaction_time', name: 'Reaction-Time Challenge' },
  { id: 'trivia', name: 'Multiplayer Trivia' },
  { id: 'quiz_battle', name: 'Quiz Battle' },
  { id: 'general_knowledge', name: 'General Knowledge' },
  { id: 'reaction', name: 'Reaction Competition' },
  { id: 'custom', name: 'Custom Game Room' },
  { id: 'code_battle', name: 'Code Battle' },
];

export default function LeaderboardPage() {
  const { user } = useAuth();
  const { error: showError } = useToast();
  const navigate = useNavigate();

  const [section, setSection] = useState('gaming'); // 'gaming' | 'code_golf' | 'bug_hunter' | 'activity'
  const [period, setPeriod] = useState('all'); // 'all' | 'daily' | 'weekly' | 'monthly'
  const [gameType, setGameType] = useState('all');
  const [gamingRows, setGamingRows] = useState([]);
  const [golfRows, setGolfRows] = useState([]);
  const [bugHunterRows, setBugHunterRows] = useState([]);
  const [activityRows, setActivityRows] = useState([]);
  const [loading, setLoading] = useState(true);

  const loadLeaderboard = useCallback(async () => {
    try {
      setLoading(true);
      if (section === 'gaming') {
        const res = await leaderboardAPI.getGaming(period === 'daily' ? 'all' : period, gameType);
        setGamingRows(res?.rankings || []);
      } else if (section === 'code_golf') {
        const res = await codeGolfAPI.getLeaderboard();
        const mapped = (res?.rankings || []).map((r) => ({
          ...r,
          user: {
            id: r.user_id,
            username: r.username,
            display_name: r.display_name,
            avatar_url: r.avatar_url,
          },
        }));
        setGolfRows(mapped);
      } else if (section === 'bug_hunter') {
        const res = await bugHunterAPI.getLeaderboard(period);
        const mapped = (res?.rankings || []).map((r) => ({
          ...r,
          user: {
            id: r.user_id,
            username: r.username,
            display_name: r.display_name,
            avatar_url: r.avatar_url,
          },
        }));
        setBugHunterRows(mapped);
      } else {
        const res = await leaderboardAPI.getActivity();
        setActivityRows(res?.rankings || []);
      }
    } catch (err) {
      showError(err.message || 'Failed to load leaderboard.');
    } finally {
      setLoading(false);
    }
  }, [section, period, gameType, showError]);

  useEffect(() => {
    loadLeaderboard();
  }, [loadLeaderboard]);

  const activeRows =
    section === 'gaming'
      ? gamingRows
      : section === 'code_golf'
      ? golfRows
      : section === 'bug_hunter'
      ? bugHunterRows
      : activityRows;
  const topThree = activeRows.slice(0, 3);

  return (
    <motion.div
      className="lb-page"
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
    >
      {/* Header */}
      <div className="lb-header">
        <div>
          <h1 className="lb-title">
            <Trophy size={24} style={{ color: 'var(--accent-amber)' }} />
            Syndicate Leaderboards
          </h1>
          <p className="lb-subtitle">
            Competitive Arena &amp; Multiplayer standings alongside separate authenticated platform uptime rankings.
          </p>
        </div>

        <div className="arena-mode-switch">
          <button
            type="button"
            className={`arena-mode-btn ${section === 'gaming' ? 'active' : ''}`}
            onClick={() => setSection('gaming')}
          >
            <Swords size={15} /> Gaming Rankings
          </button>
          <button
            type="button"
            className={`arena-mode-btn ${section === 'code_golf' ? 'active' : ''}`}
            onClick={() => setSection('code_golf')}
          >
            <Code2 size={15} /> Code Golf
          </button>
          <button
            type="button"
            className={`arena-mode-btn ${section === 'bug_hunter' ? 'active' : ''}`}
            onClick={() => setSection('bug_hunter')}
          >
            <Bug size={15} /> Bug Hunter
          </button>
          <button
            type="button"
            className={`arena-mode-btn ${section === 'activity' ? 'active' : ''}`}
            onClick={() => setSection('activity')}
          >
            <Clock size={15} /> Platform Uptime
          </button>
        </div>
      </div>

      {/* Filters for Gaming & Bug Hunter */}
      {(section === 'gaming' || section === 'bug_hunter') && (
        <div className="lb-filters card">
          <div className="lb-period-tabs">
            {(section === 'bug_hunter'
              ? [
                  { id: 'all', label: 'All-Time' },
                  { id: 'daily', label: 'Daily' },
                  { id: 'weekly', label: 'Weekly' },
                  { id: 'monthly', label: 'Monthly' },
                ]
              : [
                  { id: 'all', label: 'All-Time' },
                  { id: 'weekly', label: 'Weekly' },
                  { id: 'monthly', label: 'Monthly' },
                ]
            ).map((p) => (
              <button
                key={p.id}
                type="button"
                className={`btn btn-sm ${period === p.id ? 'btn-primary' : 'btn-secondary'}`}
                onClick={() => setPeriod(p.id)}
              >
                {p.label}
              </button>
            ))}
          </div>

          {section === 'gaming' && (
            <select
              className="form-input lb-game-select"
              value={gameType}
              onChange={(e) => setGameType(e.target.value)}
            >
              {GAME_FILTERS.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.name}
                </option>
              ))}
            </select>
          )}
        </div>
      )}

      {loading ? (
        <LoadingSpinner text="Calculating syndicate rankings..." />
      ) : activeRows.length === 0 ? (
        <div className="card">
          <div className="empty-state" style={{ padding: 'var(--space-12)' }}>
            <Trophy size={36} />
            <h3>No Rankings Recorded Yet</h3>
            <p>Complete matches in the Gaming Arena or Multiplayer Zone to appear on the board.</p>
          </div>
        </div>
      ) : (
        <>
          {/* Top-Three Podium Cards */}
          <div className="lb-podium">
            {topThree.map((row) => {
              const tierClass =
                row.rank === 1 ? 'gold' : row.rank === 2 ? 'silver' : 'bronze';
              return (
                <div
                  key={row.user.id}
                  className={`card lb-podium-card ${tierClass}`}
                  onClick={() => navigate(`/profile/${row.user.username}`)}
                >
                  <div className="lb-podium-rank">
                    {row.rank === 1 ? <Crown size={18} /> : <Award size={16} />}
                    <span>#{row.rank}</span>
                  </div>
                  <Avatar user={row.user} size="lg" />
                  <div className="lb-podium-name">{row.user.display_name}</div>
                  <div className="lb-podium-handle">@{row.user.username}</div>
                  {section === 'gaming' ? (
                    <div className="lb-podium-stats">
                      <span className="lb-podium-pts">
                        {gameType === 'code_battle' ? `${row.coding_rating || 1200} ELO` : `${row.points} pts`}
                      </span>
                      <span className="lb-podium-sub">
                        {row.wins}W / {row.losses}L · {row.win_rate}% WR
                      </span>
                    </div>
                  ) : section === 'code_golf' ? (
                    <div className="lb-podium-stats">
                      <span className="lb-podium-pts">
                        {row.shortest_accepted_chars !== null
                          ? `${row.shortest_accepted_chars} chars`
                          : `${row.wins} wins`}
                      </span>
                      <span className="lb-podium-sub">
                        {row.wins}W / {row.losses}L · {row.win_rate}% WR
                      </span>
                    </div>
                  ) : section === 'bug_hunter' ? (
                    <div className="lb-podium-stats">
                      <span className="lb-podium-pts">{row.total_points} pts</span>
                      <span className="lb-podium-sub">
                        {row.challenges_solved} solved · {row.multiplayer_wins} duel W · {row.accuracy}% acc
                      </span>
                    </div>
                  ) : (
                    <div className="lb-podium-stats">
                      <span className="lb-podium-pts">{row.formatted_time}</span>
                      <span className="lb-podium-sub">Authenticated Uptime</span>
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {/* Full Standings Table */}
          <div className="card lb-table-card">
            <div className="lb-table-scroll">
              <table className="lb-table">
                <thead>
                  {section === 'gaming' ? (
                    <tr>
                      <th>Rank</th>
                      <th>Member</th>
                      <th>Games</th>
                      <th>Wins</th>
                      <th>Losses</th>
                      <th>Win %</th>
                      {gameType === 'code_battle' && <th>Coding Rating</th>}
                      <th>Points</th>
                    </tr>
                  ) : section === 'code_golf' ? (
                    <tr>
                      <th>Rank</th>
                      <th>Member</th>
                      <th>Matches</th>
                      <th>Wins</th>
                      <th>Losses</th>
                      <th>Win %</th>
                      <th>Shortest Code</th>
                      <th>Avg Length</th>
                    </tr>
                  ) : section === 'bug_hunter' ? (
                    <tr>
                      <th>Rank</th>
                      <th>Member</th>
                      <th>Points</th>
                      <th>Solved</th>
                      <th>Duel Wins</th>
                      <th>Blitz Best</th>
                      <th>Boss Clears</th>
                      <th>Avg Time</th>
                      <th>Accuracy</th>
                    </tr>
                  ) : (
                    <tr>
                      <th>Rank</th>
                      <th>Member</th>
                      <th>Authenticated Time</th>
                    </tr>
                  )}
                </thead>
                <tbody>
                  {activeRows.map((row) => {
                    const isMe = row.user.id === user?.id;
                    return (
                      <tr
                        key={row.user.id}
                        className={isMe ? 'lb-row-me' : ''}
                        onClick={() => navigate(`/profile/${row.user.username}`)}
                      >
                        <td className="lb-rank-cell">#{row.rank}</td>
                        <td>
                          <div className="lb-member-cell">
                            <Avatar user={row.user} size="sm" />
                            <div>
                              <div className="lb-member-name">
                                {row.user.display_name}
                                {isMe && <span className="badge badge-blue" style={{ marginLeft: 6 }}>You</span>}
                              </div>
                              <div className="lb-member-handle">@{row.user.username}</div>
                            </div>
                          </div>
                        </td>
                        {section === 'gaming' ? (
                          <>
                            <td>{row.games_played}</td>
                            <td className="lb-win">{row.wins}</td>
                            <td className="lb-loss">{row.losses}</td>
                            <td>{row.win_rate}%</td>
                            <td className="lb-pts">{row.points}</td>
                          </>
                        ) : section === 'code_golf' ? (
                          <>
                            <td>{row.total_matches}</td>
                            <td className="lb-win">{row.wins}</td>
                            <td className="lb-loss">{row.losses}</td>
                            <td>{row.win_rate}%</td>
                            <td className="lb-pts">
                              {row.shortest_accepted_chars !== null
                                ? `${row.shortest_accepted_chars} chars`
                                : '—'}
                            </td>
                            <td>
                              {row.avg_code_length !== null ? `${row.avg_code_length} chars` : '—'}
                            </td>
                          </>
                        ) : section === 'bug_hunter' ? (
                          <>
                            <td className="lb-pts">{row.total_points}</td>
                            <td>{row.challenges_solved}</td>
                            <td className="lb-win">{row.multiplayer_wins}</td>
                            <td>{row.blitz_best_score}</td>
                            <td>{row.boss_completions}</td>
                            <td>{row.avg_completion_seconds !== null ? `${row.avg_completion_seconds}s` : '—'}</td>
                            <td>{row.accuracy}%</td>
                          </>
                        ) : (
                          <td className="lb-pts">{row.formatted_time}</td>
                        )}
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </motion.div>
  );
}
