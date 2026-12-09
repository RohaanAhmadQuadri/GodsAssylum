import React, { useState } from 'react';

export default function WordGuessingBoard({ match, myRole, busyAction, onMove }) {
  const [guess, setGuess] = useState('');
  const gs = match.game_state || {};
  const wordLength = gs.word_length || 5;
  const maxAttempts = gs.max_attempts || 6;
  const myGuesses = gs.my_guesses || [];
  const oppGuesses = gs.opponent_guesses || [];
  const mySolved = gs.solved_in?.[myRole] != null;
  const canGuess =
    match.status === 'active' && !mySolved && myGuesses.length < maxAttempts && !busyAction;

  const handleSubmit = (e) => {
    e.preventDefault();
    const clean = guess.trim().toUpperCase();
    if (clean.length !== wordLength || !/^[A-Z]+$/.test(clean)) return;
    onMove({ guess: clean });
    setGuess('');
  };

  return (
    <div className="wg-layout">
      <div className="wg-boards">
        {/* My Board */}
        <div className="wg-column">
          <div className="wg-col-title">Your Guesses ({myGuesses.length}/{maxAttempts})</div>
          <div className="wg-grid">
            {Array.from({ length: maxAttempts }, (_, r) => {
              const row = myGuesses[r];
              return (
                <div key={r} className="wg-row">
                  {Array.from({ length: wordLength }, (__, c) => {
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
        </div>

        {/* Opponent Board */}
        <div className="wg-column">
          <div className="wg-col-title">Opponent ({oppGuesses.length}/{maxAttempts})</div>
          <div className="wg-grid">
            {Array.from({ length: maxAttempts }, (_, r) => {
              const row = oppGuesses[r];
              return (
                <div key={r} className="wg-row">
                  {Array.from({ length: wordLength }, (__, c) => {
                    const ch = row && row.word !== '?????' ? row.word[c] : '';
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
        </div>
      </div>

      {gs.secret_word && (
        <div className="wg-reveal">
          Secret Word: <strong>{gs.secret_word}</strong>
        </div>
      )}

      {match.status === 'active' && (
        <form onSubmit={handleSubmit} className="wg-form">
          <input
            type="text"
            className="form-input wg-input"
            placeholder={`Enter ${wordLength}-letter word...`}
            maxLength={wordLength}
            value={guess}
            onChange={(e) => setGuess(e.target.value.replace(/[^a-zA-Z]/g, '').toUpperCase())}
            disabled={!canGuess}
          />
          <button
            type="submit"
            className="btn btn-primary"
            disabled={!canGuess || guess.length !== wordLength}
          >
            Submit Guess
          </button>
        </form>
      )}
    </div>
  );
}
