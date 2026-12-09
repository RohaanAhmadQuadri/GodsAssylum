/**
 * GOD'S ASSYLUM — Game History & Personal Analytics (Recharts)
 */
import React, { useState, useEffect, useCallback } from 'react';
import { motion } from 'framer-motion';
import { History, Trophy, Target, Star, Swords } from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import { useToast } from '../context/ToastContext';
import { historyAPI } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';
import '../styles/history.css';

const PIE_COLORS = ['#10b981', '#ef4444', '#3b82f6'];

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

function formatDuration(secs) {
  if (!secs) return '—';
  const m = Math.floor(secs / 60);
  const s = secs % 60;
  return m > 0 ? `${m}m ${s}s` : `${s}s`;
}

export default function GameHistoryPage() {
  const { error: showError } = useToast();
  const [gameType, setGameType] = useState('all');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadHistory = useCallback(async () => {
    try {
      setLoading(true);
      const res = await historyAPI.getMyHistory(gameType, 50);
      setData(res);
    } catch (err) {
      showError(err.message || 'Failed to load game history.');
    } finally {
      setLoading(false);
    }
  }, [gameType, showError]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  if (loading) {
    return <LoadingSpinner text="Analyzing combat telemetry..." />;
  }

  const summary = data?.summary || {};
  const charts = data?.charts || {};
  const matches = data?.matches || [];

  return (
    <motion.div
      className="history-page"
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
    >
      {/* Header */}
      <div className="history-header">
        <div>
          <h1 className="history-title">
            <History size={24} style={{ color: 'var(--accent-blue)' }} />
            Game History &amp; Analytics
          </h1>
          <p className="history-subtitle">
            Personal performance telemetry, Recharts trend curves, and persistent match logs.
          </p>
        </div>

        <select
          className="form-input history-filter-select"
          value={gameType}
          onChange={(e) => setGameType(e.target.value)}
        >
          {GAME_FILTERS.map((g) => (
            <option key={g.id} value={g.id}>
              {g.name}
            </option>
          ))}
        </select>
      </div>

      {/* Summary KPIs */}
      <div className="history-kpis">
        <div className="card history-kpi-card">
          <div className="history-kpi-icon" style={{ background: 'rgba(59, 130, 246, 0.15)', color: 'var(--accent-blue)' }}>
            <Swords size={20} />
          </div>
          <div>
            <div className="history-kpi-val">{summary.total_matches || 0}</div>
            <div className="history-kpi-lbl">Total Matches</div>
          </div>
        </div>
        <div className="card history-kpi-card">
          <div className="history-kpi-icon" style={{ background: 'rgba(16, 185, 129, 0.15)', color: 'var(--accent-emerald)' }}>
            <Target size={20} />
          </div>
          <div>
            <div className="history-kpi-val">{summary.win_rate || 0}%</div>
            <div className="history-kpi-lbl">Win Rate ({summary.wins || 0}W / {summary.losses || 0}L)</div>
          </div>
        </div>
        <div className="card history-kpi-card">
          <div className="history-kpi-icon" style={{ background: 'rgba(139, 92, 246, 0.15)', color: 'var(--accent-violet)' }}>
            <Star size={20} />
          </div>
          <div>
            <div className="history-kpi-val">{summary.total_points || 0}</div>
            <div className="history-kpi-lbl">Points Earned</div>
          </div>
        </div>
        <div className="card history-kpi-card">
          <div className="history-kpi-icon" style={{ background: 'rgba(245, 158, 11, 0.15)', color: 'var(--accent-amber)' }}>
            <Trophy size={20} />
          </div>
          <div>
            <div className="history-kpi-val">
              {summary.current_rank ? `#${summary.current_rank}` : '—'}
            </div>
            <div className="history-kpi-lbl">
              Syndicate Rank {summary.total_players ? `of ${summary.total_players}` : ''}
            </div>
          </div>
        </div>
      </div>

      {/* Recharts Analytics Grid */}
      {matches.length > 0 && (
        <div className="history-charts-grid">
          {/* Games Played Over Time */}
          <div className="card history-chart-card">
            <h3 className="card-title" style={{ marginBottom: 'var(--space-3)' }}>
              Games Played Over Time
            </h3>
            <div className="history-chart-wrap">
              <ResponsiveContainer width="100%" height={220}>
                <AreaChart data={charts.games_over_time || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                  <XAxis dataKey="date" stroke="#94a3b8" fontSize={11} />
                  <YAxis stroke="#94a3b8" fontSize={11} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{ background: '#0f172a', border: '1px solid #334155', borderRadius: 8 }}
                  />
                  <Area type="monotone" dataKey="matches" stroke="#3b82f6" fill="rgba(59,130,246,0.25)" name="Matches" />
                  <Area type="monotone" dataKey="wins" stroke="#10b981" fill="rgba(16,185,129,0.2)" name="Wins" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Win / Loss / Draw Ratio */}
          <div className="card history-chart-card">
            <h3 className="card-title" style={{ marginBottom: 'var(--space-3)' }}>
              Win / Loss Ratio
            </h3>
            <div className="history-chart-wrap">
              <ResponsiveContainer width="100%" height={220}>
                <PieChart>
                  <Pie
                    data={charts.win_loss_breakdown || []}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={52}
                    outerRadius={82}
                    paddingAngle={4}
                  >
                    {(charts.win_loss_breakdown || []).map((entry, idx) => (
                      <Cell key={entry.name} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{ background: '#0f172a', border: '1px solid #334155', borderRadius: 8 }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Most Played Games */}
          <div className="card history-chart-card">
            <h3 className="card-title" style={{ marginBottom: 'var(--space-3)' }}>
              Most Played Games
            </h3>
            <div className="history-chart-wrap">
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={charts.most_played_games || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                  <XAxis dataKey="game" stroke="#94a3b8" fontSize={11} />
                  <YAxis stroke="#94a3b8" fontSize={11} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{ background: '#0f172a', border: '1px solid #334155', borderRadius: 8 }}
                  />
                  <Bar dataKey="count" fill="#8b5cf6" radius={[6, 6, 0, 0]} name="Played" />
                  <Bar dataKey="wins" fill="#10b981" radius={[6, 6, 0, 0]} name="Wins" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Performance & Ranking Progress */}
          <div className="card history-chart-card">
            <h3 className="card-title" style={{ marginBottom: 'var(--space-3)' }}>
              Performance &amp; Ranking Progress
            </h3>
            <div className="history-chart-wrap">
              <ResponsiveContainer width="100%" height={220}>
                <LineChart data={charts.performance_trend || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                  <XAxis dataKey="match_num" stroke="#94a3b8" fontSize={11} />
                  <YAxis stroke="#94a3b8" fontSize={11} />
                  <Tooltip
                    contentStyle={{ background: '#0f172a', border: '1px solid #334155', borderRadius: 8 }}
                  />
                  <Line type="monotone" dataKey="cumulative_points" stroke="#06b6d4" strokeWidth={2} name="Total Points" />
                  <Line type="monotone" dataKey="win_rate" stroke="#f59e0b" strokeWidth={2} name="Win Rate %" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {/* Match History Table */}
      <div className="card lb-table-card">
        <div style={{ padding: 'var(--space-4)', borderBottom: '1px solid var(--border-secondary)' }}>
          <h3 className="card-title">Completed Matches</h3>
        </div>
        {matches.length === 0 ? (
          <div className="empty-state" style={{ padding: 'var(--space-10)' }}>
            <Swords size={32} />
            <h3>No Completed Matches</h3>
            <p>Play in the 1v1 Gaming Arena or Multiplayer Zone to populate your history and charts.</p>
          </div>
        ) : (
          <div className="lb-table-scroll">
            <table className="lb-table">
              <thead>
                <tr>
                  <th>Game</th>
                  <th>Mode</th>
                  <th>Opponent / Room</th>
                  <th>Date</th>
                  <th>Duration</th>
                  <th>Score</th>
                  <th>Result</th>
                </tr>
              </thead>
              <tbody>
                {matches.map((m) => {
                  const badgeCls =
                    m.result === 'win'
                      ? 'badge-green'
                      : m.result === 'draw'
                      ? 'badge-blue'
                      : 'badge-red';
                  return (
                    <tr key={`${m.mode}-${m.id}`}>
                      <td style={{ fontWeight: 600 }}>{m.game_label}</td>
                      <td>
                        <span className="badge badge-violet">{m.mode}</span>
                      </td>
                      <td>{m.opponent_or_room}</td>
                      <td style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
                        {new Date(m.played_at).toLocaleString()}
                      </td>
                      <td>{formatDuration(m.duration_seconds)}</td>
                      <td style={{ fontFamily: 'var(--font-mono)' }}>{m.score}</td>
                      <td>
                        <span className={`badge ${badgeCls}`}>{m.result}</span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </motion.div>
  );
}
