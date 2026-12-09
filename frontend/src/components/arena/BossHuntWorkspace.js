import React, { useState, useEffect, useMemo } from 'react';
import Editor from '@monaco-editor/react';
import { Award, Clock, Lightbulb, Play, RotateCcw, Send, ShieldAlert, Trophy } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { bugHunterAPI } from '../../services/api';

const MONACO_LANG = { python: 'python', javascript: 'javascript', java: 'java', cpp: 'cpp' };

function fmt(secs) {
  const s = Math.max(0, Number(secs) || 0);
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
}

export default function BossHuntWorkspace({ match, onUpdate, onExit }) {
  const { user } = useAuth();
  const { success, error: showError, info } = useToast();
  const [countdown, setCountdown] = useState(0);
  const [codeBuffers, setCodeBuffers] = useState({});
  const [runResult, setRunResult] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [running, setRunning] = useState(false);
  const [unlockedAchievements, setUnlockedAchievements] = useState([]);

  const ch = match.challenge;
  const lang = match.language;
  const bKey = `${match.id}_${lang}`;
  const isCompleted = match.status === 'completed';
  const isP1 = match.player_1?.id === user?.id;
  const myHints = isP1 ? match.p1_hints : match.p2_hints;
  const hintsRem = (ch?.total_hints || 0) - myHints;
  const oppUser = isP1 ? match.player_2 : match.player_1;

  const currentCode = useMemo(() => {
    if (Object.prototype.hasOwnProperty.call(codeBuffers, bKey)) return codeBuffers[bKey];
    return ch?.broken_code?.[lang] || '';
  }, [ch, bKey, codeBuffers, lang]);

  useEffect(() => {
    if (match.status !== 'active') {
      setCountdown(0);
      return;
    }
    const calc = () =>
      match.expires_at
        ? Math.max(0, Math.floor((new Date(match.expires_at).getTime() - Date.now()) / 1000))
        : Math.max(0, Number(match.remaining_seconds || 0));
    setCountdown(calc());
    const id = setInterval(() => {
      const rem = calc();
      setCountdown(rem);
      if (rem <= 0) {
        clearInterval(id);
        bugHunterAPI.bossGet(match.id).then(onUpdate).catch(() => {});
      }
    }, 1000);
    return () => clearInterval(id);
  }, [match, onUpdate]);

  return (
    <div className="bh-container">
      <div className="bh-card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem', flexWrap: 'wrap' }}>
          <button className="btn btn-secondary btn-sm" onClick={onExit}>Back to Bug Hunter</button>
          <strong style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <ShieldAlert size={17} style={{ color: '#f87171' }} /> {ch?.title}
          </strong>
          <span className="badge badge-red">{ch?.difficulty}</span>
          <span className="badge badge-purple">Multi-Bug Boss ({match.mode})</span>
          {match.mode === 'multiplayer' && oppUser && (
            <span className="badge badge-blue">vs @{oppUser.username}</span>
          )}
        </div>
        {!isCompleted && (
          <span className="badge badge-blue" style={{ fontVariantNumeric: 'tabular-nums' }}>
            <Clock size={13} style={{ marginRight: 4 }} /> {fmt(countdown)}
          </span>
        )}
      </div>

      {isCompleted && (
        <div className="bh-solved-banner">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
            <Trophy size={24} style={{ color: '#fbbf24' }} />
            <div>
              <h3 style={{ margin: 0 }}>
                {match.is_draw ? 'Boss Hunt Timed Out' : match.win_reason || 'Boss Defeated!'}
              </h3>
              {unlockedAchievements.length > 0 && (
                <div style={{ display: 'flex', gap: '0.45rem', flexWrap: 'wrap', marginTop: '0.35rem' }}>
                  {unlockedAchievements.map((a) => (
                    <span key={a} className="badge badge-amber"><Award size={12} style={{ marginRight: 3 }} /> {a}</span>
                  ))}
                </div>
              )}
            </div>
          </div>
          <div className="bh-result-box">
            <strong>Bug Breakdown &amp; Fix:</strong>
            <p style={{ margin: '0.35rem 0', color: 'var(--text-muted)' }}>
              {ch?.bug_explanation} {ch?.fix_explanation}
            </p>
            {ch?.reference_solution?.[lang] && (
              <pre className="bh-code-block">{ch.reference_solution[lang]}</pre>
            )}
          </div>
        </div>
      )}

      <div className="bh-split-grid">
        <div className="bh-problem-panel">
          <h3 style={{ margin: 0 }}>{ch?.title}</h3>
          <p style={{ margin: 0, lineHeight: 1.6 }}>{ch?.description}</p>
          <div>
            <strong style={{ fontSize: '0.85rem', color: '#67e8f9' }}>Expected Behavior</strong>
            <p style={{ margin: '0.25rem 0 0', fontSize: '0.9rem', color: 'var(--text-muted)' }}>{ch?.expected_behavior}</p>
          </div>
          <div>
            <strong style={{ fontSize: '0.85rem', color: '#67e8f9' }}>
              Sample Tests ({ch?.sample_test_cases?.length || 0} public · {ch?.total_test_cases || 0} total)
            </strong>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem', marginTop: '0.35rem' }}>
              {ch?.sample_test_cases?.map((tc, i) => (
                <div key={i} className="bh-result-box" style={{ padding: '0.5rem 0.7rem' }}>
                  <div><strong>Input:</strong> <code>{JSON.stringify(tc.input)}</code></div>
                  <div><strong>Expected:</strong> <code>{JSON.stringify(tc.expected)}</code></div>
                </div>
              ))}
            </div>
          </div>
          {ch?.unlocked_hints?.length > 0 && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
              <strong style={{ fontSize: '0.85rem', color: '#fbbf24' }}>Unlocked Hints</strong>
              {ch.unlocked_hints.map((h, i) => (
                <div key={i} className="bh-hint-box"><strong>Hint {i + 1}:</strong> {h}</div>
              ))}
            </div>
          )}
          {!isCompleted && hintsRem > 0 && (
            <button
              className="btn btn-secondary btn-sm"
              onClick={() => {
                bugHunterAPI.bossHint(match.id).then((u) => { onUpdate(u); info('Hint unlocked (-10 pts).'); }).catch((e) => showError(e.message));
              }}
              style={{ alignSelf: 'flex-start' }}
            >
              <Lightbulb size={14} /> Request Hint (-10 pts) · {hintsRem} left
            </button>
          )}
        </div>

        <div className="bh-editor-panel">
          <div className="bh-toolbar">
            <span className="badge badge-red">Boss Hunt · {lang}</span>
            <button
              className="btn btn-secondary btn-sm"
              onClick={() => setCodeBuffers((p) => ({ ...p, [bKey]: ch?.broken_code?.[lang] || '' }))}
              disabled={isCompleted}
            >
              <RotateCcw size={14} /> Reset Code
            </button>
          </div>
          <div style={{ height: '420px', width: '100%' }}>
            <Editor
              height="420px"
              language={MONACO_LANG[lang] || 'python'}
              theme="vs-dark"
              value={currentCode}
              onChange={(val) => setCodeBuffers((p) => ({ ...p, [bKey]: val ?? '' }))}
              options={{ minimap: { enabled: false }, fontSize: 14, automaticLayout: true, readOnly: isCompleted }}
            />
          </div>
          <div className="bh-footer">
            <div style={{ display: 'flex', gap: '0.55rem' }}>
              <button
                className="btn btn-secondary"
                onClick={async () => {
                  setRunning(true);
                  try {
                    setRunResult(await bugHunterAPI.bossRun(match.id, { language: lang, code: currentCode }));
                  } catch (e) {
                    showError(e.message || 'Run failed.');
                  } finally {
                    setRunning(false);
                  }
                }}
                disabled={running || submitting || isCompleted}
              >
                <Play size={15} /> {running ? 'Running...' : 'Run Code'}
              </button>
              <button
                className="btn btn-primary"
                onClick={async () => {
                  setSubmitting(true);
                  try {
                    const res = await bugHunterAPI.bossSubmit(match.id, { language: lang, code: currentCode });
                    if (res.match) onUpdate(res.match);
                    if (res.unlocked_achievements?.length) setUnlockedAchievements(res.unlocked_achievements);
                    if (res.verdict === 'Accepted') success('Boss Defeated!');
                    else showError(`${res.verdict} (${res.passed_count}/${res.total_count} passed)`);
                  } catch (e) {
                    showError(e.message || 'Submit failed.');
                  } finally {
                    setSubmitting(false);
                  }
                }}
                disabled={submitting || running || isCompleted}
              >
                <Send size={15} /> {submitting ? 'Validating...' : 'Submit Boss Fix'}
              </button>
            </div>
          </div>
          {runResult && (
            <div style={{ padding: '0.75rem 1rem', borderTop: '1px solid rgba(148,163,184,0.14)' }}>
              <div className="bh-result-box">
                <strong>Sample Run:</strong>{' '}
                <span className={`badge ${runResult.verdict === 'Accepted' ? 'badge-green' : 'badge-red'}`}>{runResult.verdict}</span>{' '}
                ({runResult.passed_count}/{runResult.total_count} passed)
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
