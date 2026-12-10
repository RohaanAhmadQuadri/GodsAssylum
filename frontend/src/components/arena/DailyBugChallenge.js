import React, { useState, useEffect, useMemo } from 'react';
import Editor from '@monaco-editor/react';
import { Calendar, CheckCircle2, Flame, RotateCcw, Send, Trophy } from 'lucide-react';
import { useToast } from '../../context/ToastContext';
import { bugHunterAPI } from '../../services/api';

const MONACO_LANG = { python: 'python', javascript: 'javascript', java: 'java', cpp: 'cpp' };

export default function DailyBugChallenge({ languages = [], onExit, onSolved }) {
  const { success, error: showError } = useToast();
  const [daily, setDaily] = useState(null);
  const [language, setLanguage] = useState('python');
  const [code, setCode] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [startedAt] = useState(Date.now());
  const [lastResult, setLastResult] = useState(null);

  useEffect(() => {
    bugHunterAPI
      .getDaily()
      .then((res) => {
        setDaily(res);
        setCode(res?.challenge?.broken_code?.[language] || '');
      })
      .catch((e) => showError(e.message || 'Failed to load Daily Challenge.'));
  }, [language, showError]);

  const ch = daily?.challenge;
  const completed = Boolean(daily?.completed_today);

  const initialBroken = useMemo(() => ch?.broken_code?.[language] || '', [ch, language]);

  if (!daily) return null;

  return (
    <div className="bh-container">
      <div className="bh-card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem', flexWrap: 'wrap' }}>
          <button className="btn btn-secondary btn-sm" onClick={onExit}>Back to Bug Hunter</button>
          <strong style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <Calendar size={17} style={{ color: '#38bdf8' }} /> Daily Bug Challenge ({daily.date})
          </strong>
          <span className="badge badge-amber"><Flame size={12} style={{ marginRight: 3 }} /> Streak: {daily.daily_streak}</span>
          {completed && <span className="badge badge-green"><CheckCircle2 size={12} style={{ marginRight: 3 }} /> Completed Today</span>}
        </div>

        <select
          className="bh-select"
          style={{ width: 'auto', minWidth: 140 }}
          value={language}
          onChange={(e) => setLanguage(e.target.value)}
          disabled={completed}
        >
          {languages.map((l) => (
            <option key={l.id} value={l.id} disabled={!l.available}>
              {l.label}{l.available ? '' : ' (Unavailable)'}
            </option>
          ))}
        </select>
      </div>

      <div className="bh-split-grid">
        <div className="bh-problem-panel">
          <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', flexWrap: 'wrap' }}>
            <h3 style={{ margin: 0 }}>{ch?.title}</h3>
            <span className="badge badge-blue">{ch?.difficulty}</span>
            <span className="badge badge-purple">{ch?.category}</span>
          </div>
          <p style={{ margin: 0, lineHeight: 1.6 }}>{ch?.description}</p>
          <div>
            <strong style={{ fontSize: '0.85rem', color: '#67e8f9' }}>Expected Behavior</strong>
            <p style={{ margin: '0.25rem 0 0', fontSize: '0.9rem', color: 'var(--text-muted)' }}>{ch?.expected_behavior}</p>
          </div>

          {daily.daily_leaderboard?.length > 0 && (
            <div>
              <strong style={{ fontSize: '0.85rem', color: '#fbbf24', display: 'flex', alignItems: 'center', gap: 5 }}>
                <Trophy size={14} /> Today&apos;s Daily Leaderboard
              </strong>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem', marginTop: '0.35rem' }}>
                {daily.daily_leaderboard.map((row) => (
                  <div key={row.user_id} className="bh-result-box" style={{ padding: '0.45rem 0.7rem', display: 'flex', justifyContent: 'space-between' }}>
                    <span>#{row.rank} @{row.username}</span>
                    <strong>{row.score} pts ({row.completion_seconds}s)</strong>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="bh-editor-panel">
          <div className="bh-toolbar">
            <span className="badge badge-blue">Daily Challenge · {language}</span>
            <button
              className="btn btn-secondary btn-sm"
              onClick={() => setCode(initialBroken)}
              disabled={completed}
            >
              <RotateCcw size={14} /> Reset
            </button>
          </div>
          <div style={{ height: '400px', width: '100%' }}>
            <Editor
              height="400px"
              language={MONACO_LANG[language] || 'python'}
              theme="vs-dark"
              value={code}
              onChange={(val) => setCode(val ?? '')}
              options={{ minimap: { enabled: false }, fontSize: 14, automaticLayout: true, readOnly: completed }}
            />
          </div>
          <div className="bh-footer">
            <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
              {completed && daily.my_entry
                ? `Solved today for ${daily.my_entry.score} pts!`
                : lastResult && lastResult.verdict !== 'Accepted'
                ? `${lastResult.verdict} (${lastResult.passed_count}/${lastResult.total_count})`
                : 'One shared challenge per day — solve to build your streak!'}
            </div>
            <button
              className="btn btn-primary"
              onClick={async () => {
                setSubmitting(true);
                try {
                  const elapsed = Math.max(1, Math.floor((Date.now() - startedAt) / 1000));
                  const res = await bugHunterAPI.submitDaily({
                    language,
                    code,
                    elapsedSeconds: elapsed,
                  });
                  setLastResult(res);
                  if (res.daily) setDaily(res.daily);
                  if (res.verdict === 'Accepted') {
                    success(`Daily Challenge Solved! +${res.score} pts`);
                    if (onSolved) onSolved();
                  } else {
                    showError(`${res.verdict} (${res.passed_count}/${res.total_count})`);
                  }
                } catch (e) {
                  showError(e.message || 'Daily submit failed.');
                } finally {
                  setSubmitting(false);
                }
              }}
              disabled={submitting || completed}
            >
              <Send size={15} /> {completed ? 'Completed' : submitting ? 'Judging...' : 'Submit Daily Fix'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
