import React, { useState, useEffect, useMemo } from 'react';
import Editor from '@monaco-editor/react';
import { Clock, Flame, RotateCcw, Send, Trophy, Zap } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { bugHunterAPI } from '../../services/api';

const MONACO_LANG = { python: 'python', javascript: 'javascript', java: 'java', cpp: 'cpp' };

function fmt(secs) {
  const s = Math.max(0, Number(secs) || 0);
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
}

export default function BugBlitzWorkspace({ session, onUpdate, onExit }) {
  const { user } = useAuth();
  const { success, error: showError } = useToast();
  const [countdown, setCountdown] = useState(0);
  const [codeBuffers, setCodeBuffers] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [lastFeedback, setLastFeedback] = useState(null);

  const isP1 = session.player_1?.id === user?.id;
  const myIndex = isP1 ? session.p1_index : session.p2_index;
  const myScore = isP1 ? session.p1_score : session.p2_score;
  const myStreak = isP1 ? session.p1_streak : session.p2_streak;
  const mySolved = isP1 ? session.p1_solved : session.p2_solved;
  const oppUser = isP1 ? session.player_2 : session.player_1;
  const oppScore = isP1 ? session.p2_score : session.p1_score;
  const oppSolved = isP1 ? session.p2_solved : session.p1_solved;

  useEffect(() => {
    if (session.status !== 'active') {
      setCountdown(0);
      return;
    }
    const calc = () =>
      session.expires_at
        ? Math.max(0, Math.floor((new Date(session.expires_at).getTime() - Date.now()) / 1000))
        : Math.max(0, Number(session.remaining_seconds || 0));
    setCountdown(calc());
    const id = setInterval(() => {
      const rem = calc();
      setCountdown(rem);
      if (rem <= 0) {
        clearInterval(id);
        bugHunterAPI.blitzGet(session.id).then(onUpdate).catch(() => {});
      }
    }, 1000);
    return () => clearInterval(id);
  }, [session, onUpdate]);

  const ch = session.current_challenge;
  const lang = session.language;
  const bKey = ch ? `${session.id}_${ch.id}_${lang}` : '';
  const currentCode = useMemo(() => {
    if (!ch) return '';
    if (Object.prototype.hasOwnProperty.call(codeBuffers, bKey)) return codeBuffers[bKey];
    return ch.broken_code?.[lang] || '';
  }, [ch, bKey, codeBuffers, lang]);

  const handleSubmitRound = async () => {
    if (!ch || !currentCode.trim()) return;
    setSubmitting(true);
    setLastFeedback(null);
    try {
      const res = await bugHunterAPI.blitzSubmit(session.id, { language: lang, code: currentCode });
      if (res.session) onUpdate(res.session);
      setLastFeedback(res);
      if (res.verdict === 'Accepted') {
        success(`Fixed! +${res.awarded_points} pts`);
      } else {
        showError(`${res.verdict} (${res.passed_count}/${res.total_count}) — Streak reset`);
      }
    } catch (e) {
      showError(e.message || 'Blitz submit failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="bh-container">
      <div className="bh-card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem', flexWrap: 'wrap' }}>
          <button className="btn btn-secondary btn-sm" onClick={onExit}>Back to Bug Hunter</button>
          <strong style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <Zap size={17} style={{ color: '#fbbf24' }} /> Bug Blitz ({session.mode})
          </strong>
          <span className="badge badge-blue">Round {Math.min(myIndex + 1, session.total_rounds)} / {session.total_rounds}</span>
          <span className="badge badge-green">Score: {myScore} pts</span>
          <span className="badge badge-amber"><Flame size={12} style={{ marginRight: 3 }} /> Streak: {myStreak} ({session.my_multiplier}x)</span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem', flexWrap: 'wrap' }}>
          {session.mode === 'multiplayer' && oppUser && (
            <span className="badge badge-purple">
              @{oppUser.username}: {oppScore} pts ({oppSolved} fixed)
            </span>
          )}
          {session.status === 'active' && (
            <>
              <span className="badge badge-blue" style={{ fontVariantNumeric: 'tabular-nums' }}>
                <Clock size={13} style={{ marginRight: 4 }} /> {fmt(countdown)}
              </span>
              <button
                className="btn btn-secondary btn-sm"
                onClick={() => bugHunterAPI.blitzFinish(session.id).then(onUpdate).catch(() => {})}
              >
                Finish Early
              </button>
            </>
          )}
        </div>
      </div>

      {session.status === 'completed' ? (
        <div className="bh-solved-banner">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
            <Trophy size={24} style={{ color: '#fbbf24' }} />
            <div>
              <h3 style={{ margin: 0 }}>
                {session.mode === 'multiplayer'
                  ? session.is_draw
                    ? 'Bug Blitz Draw!'
                    : session.winner_id === user?.id
                    ? 'You Won Bug Blitz!'
                    : `@${oppUser?.username} Won Bug Blitz`
                  : `Bug Blitz Complete!`}
              </h3>
              <p style={{ margin: 0, color: 'var(--text-muted)' }}>
                Your Score: <strong>{myScore} pts</strong> ({mySolved} bugs fixed)
                {session.mode === 'multiplayer' && oppUser ? ` · @${oppUser.username}: ${oppScore} pts (${oppSolved} fixed)` : ''}
              </p>
            </div>
          </div>
        </div>
      ) : ch ? (
        <div className="bh-split-grid">
          <div className="bh-problem-panel">
            <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', flexWrap: 'wrap' }}>
              <h3 style={{ margin: 0 }}>{ch.title}</h3>
              <span className="badge badge-amber">{ch.difficulty}</span>
              <span className="badge badge-purple">{ch.category}</span>
            </div>
            <p style={{ margin: 0, lineHeight: 1.6 }}>{ch.description}</p>
            <div>
              <strong style={{ fontSize: '0.85rem', color: '#67e8f9' }}>Expected Behavior</strong>
              <p style={{ margin: '0.25rem 0 0', fontSize: '0.9rem', color: 'var(--text-muted)' }}>{ch.expected_behavior}</p>
            </div>
            <div>
              <strong style={{ fontSize: '0.85rem', color: '#67e8f9' }}>Sample Cases</strong>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem', marginTop: '0.35rem' }}>
                {ch.sample_test_cases?.map((tc, i) => (
                  <div key={i} className="bh-result-box" style={{ padding: '0.5rem 0.7rem' }}>
                    <div><strong>Input:</strong> <code>{JSON.stringify(tc.input)}</code></div>
                    <div><strong>Expected:</strong> <code>{JSON.stringify(tc.expected)}</code></div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="bh-editor-panel">
            <div className="bh-toolbar">
              <span className="badge badge-green">Blitz Round · {lang}</span>
              <button
                className="btn btn-secondary btn-sm"
                onClick={() => setCodeBuffers((p) => ({ ...p, [bKey]: ch.broken_code?.[lang] || '' }))}
              >
                <RotateCcw size={14} /> Reset
              </button>
            </div>
            <div style={{ height: '400px', width: '100%' }}>
              <Editor
                height="400px"
                language={MONACO_LANG[lang] || 'python'}
                theme="vs-dark"
                value={currentCode}
                onChange={(val) => setCodeBuffers((p) => ({ ...p, [bKey]: val ?? '' }))}
                options={{ minimap: { enabled: false }, fontSize: 14, automaticLayout: true }}
              />
            </div>
            <div className="bh-footer">
              <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                {lastFeedback && lastFeedback.verdict !== 'Accepted'
                  ? `Last attempt: ${lastFeedback.verdict} (${lastFeedback.passed_count}/${lastFeedback.total_count})`
                  : 'Fix the bug and submit to advance!'}
              </div>
              <button className="btn btn-primary" onClick={handleSubmitRound} disabled={submitting}>
                <Send size={15} /> {submitting ? 'Checking...' : 'Submit & Next'}
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
