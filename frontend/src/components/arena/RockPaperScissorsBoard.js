import React from 'react';

const CHOICES = [
  { id: 'rock', label: 'Rock', emoji: '✊' },
  { id: 'paper', label: 'Paper', emoji: '✋' },
  { id: 'scissors', label: 'Scissors', emoji: '✌️' },
];

export default function RockPaperScissorsBoard({ match, myRole, busyAction, onMove }) {
  const gs = match.game_state || {};
  const myChoice = gs.my_choice;
  const oppSubmitted = gs.opponent_submitted;
  const history = gs.history || [];
  const isActive = match.status === 'active';

  return (
    <div className="rps-container">
      <div className="rps-round-info">
        <span className="badge badge-violet">Round {gs.round || 1}</span>
        <span className="rps-target">First to {gs.target_wins || 2} wins (Best of {gs.max_rounds || 5})</span>
      </div>

      {isActive && (
        <div className="rps-choices-row">
          {CHOICES.map((c) => {
            const selected = myChoice === c.id;
            return (
              <button
                key={c.id}
                type="button"
                className={`rps-choice-btn ${selected ? 'selected' : ''}`}
                disabled={busyAction || !!myChoice}
                onClick={() => onMove({ choice: c.id })}
              >
                <span className="rps-emoji">{c.emoji}</span>
                <span className="rps-label">{c.label}</span>
              </button>
            );
          })}
        </div>
      )}

      <div className="rps-status-row">
        {isActive && myChoice && (
          <span className="badge badge-blue">
            You locked: {myChoice.toUpperCase()} {oppSubmitted ? '· Resolving...' : '· Waiting for opponent'}
          </span>
        )}
        {isActive && !myChoice && (
          <span className="badge badge-amber">
            {oppSubmitted ? 'Opponent locked in — make your choice!' : 'Pick Rock, Paper, or Scissors'}
          </span>
        )}
      </div>

      {history.length > 0 && (
        <div className="rps-history">
          {history.map((h) => {
            const myPick = myRole === 'X' ? h.X : h.O;
            const oppPick = myRole === 'X' ? h.O : h.X;
            const res =
              h.winner === 'draw' ? 'Draw' : h.winner === myRole ? 'Won' : 'Lost';
            const cls =
              h.winner === 'draw' ? 'badge-blue' : h.winner === myRole ? 'badge-green' : 'badge-red';
            return (
              <div key={h.round} className="rps-history-row">
                <span>R{h.round}</span>
                <span>You: <strong>{myPick}</strong></span>
                <span>Opp: <strong>{oppPick}</strong></span>
                <span className={`badge ${cls}`}>{res}</span>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
