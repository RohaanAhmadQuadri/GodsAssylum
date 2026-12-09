import React, { useState, useEffect } from 'react';
import { Zap } from 'lucide-react';

export default function ReactionTimeBoard({ match, myRole, busyAction, onMove }) {
  const gs = match.game_state || {};
  const phase = gs.phase || 'waiting_ready';
  const myReady = !!gs.ready?.[myRole];
  const myTap = gs.taps?.[myRole];
  const history = gs.history || [];

  const [isGo, setIsGo] = useState(false);

  useEffect(() => {
    if (phase !== 'armed' || !gs.go_at || !gs.server_now) {
      setIsGo(false);
      return undefined;
    }

    const serverNowMs = new Date(gs.server_now).getTime();
    const goAtMs = new Date(gs.go_at).getTime();
    const remainingMs = Math.max(0, goAtMs - serverNowMs);

    if (remainingMs === 0) {
      setIsGo(true);
      return undefined;
    }

    setIsGo(false);
    const timer = setTimeout(() => {
      setIsGo(true);
    }, remainingMs);
    return () => clearTimeout(timer);
  }, [phase, gs.go_at, gs.server_now]);

  return (
    <div className="rt-container">
      <div className="rps-round-info">
        <span className="badge badge-violet">Round {gs.round || 1} / {gs.max_rounds || 3}</span>
        <span className="rps-target">First to {gs.target_wins || 2} round wins</span>
      </div>

      {match.status === 'active' && phase === 'waiting_ready' && (
        <div className="rt-stage waiting">
          <p className="rt-hint">
            {myReady
              ? 'You are ready. Waiting for opponent to ready up...'
              : 'Click Ready when you are prepared to react.'}
          </p>
          <button
            type="button"
            className="btn btn-primary"
            disabled={myReady || busyAction}
            onClick={() => onMove({ action: 'ready' })}
          >
            <Zap size={16} /> {myReady ? 'Ready Locked' : 'Ready for Round'}
          </button>
        </div>
      )}

      {match.status === 'active' && phase === 'armed' && (
        <button
          type="button"
          className={`rt-tap-pad ${isGo ? 'go' : 'steady'} ${myTap ? 'tapped' : ''}`}
          disabled={!!myTap || busyAction}
          onClick={() => onMove({ action: 'tap' })}
        >
          {myTap ? (
            myTap.false_start ? (
              <span>FALSE START! Waiting for opponent...</span>
            ) : (
              <span>Recorded: {myTap.ms} ms — Waiting for opponent...</span>
            )
          ) : isGo ? (
            <span>TAP NOW! ⚡</span>
          ) : (
            <span>HOLD... Wait for GREEN</span>
          )}
        </button>
      )}

      {history.length > 0 && (
        <div className="rps-history">
          {history.map((h) => {
            const myRes = myRole === 'X' ? h.X : h.O;
            const oppRes = myRole === 'X' ? h.O : h.X;
            const cls =
              h.winner === 'draw' ? 'badge-blue' : h.winner === myRole ? 'badge-green' : 'badge-red';
            const label =
              h.winner === 'draw' ? 'Draw' : h.winner === myRole ? 'Won' : 'Lost';
            return (
              <div key={h.round} className="rps-history-row">
                <span>R{h.round}</span>
                <span>You: <strong>{myRes.false_start ? 'False Start' : `${myRes.ms} ms`}</strong></span>
                <span>Opp: <strong>{oppRes.false_start ? 'False Start' : `${oppRes.ms} ms`}</strong></span>
                <span className={`badge ${cls}`}>{label}</span>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
