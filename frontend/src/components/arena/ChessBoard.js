import React, { useState } from 'react';

const PIECE_GLYPHS = {
  wK: '♔',
  wQ: '♕',
  wR: '♖',
  wB: '♗',
  wN: '♘',
  wP: '♙',
  bK: '♚',
  bQ: '♛',
  bR: '♜',
  bB: '♝',
  bN: '♞',
  bP: '♟',
};

const FILES = 'abcdefgh';
const RANKS = '87654321';

export default function ChessBoard({ match, myRole, busyAction, onMove }) {
  const gs = match.game_state || {};
  const board = gs.board || [];
  const turnColor = gs.turn_color || 'w';
  const myColor = myRole === 'X' ? 'w' : 'b';
  const isMyTurn = match.status === 'active' && turnColor === myColor;
  const legalMoves = gs.legal_moves || {};
  const lastMove = gs.last_move;

  const [selectedSq, setSelectedSq] = useState(null);
  const [promoMove, setPromoMove] = useState(null);

  const rowOrder = myColor === 'b' ? [7, 6, 5, 4, 3, 2, 1, 0] : [0, 1, 2, 3, 4, 5, 6, 7];
  const colOrder = myColor === 'b' ? [7, 6, 5, 4, 3, 2, 1, 0] : [0, 1, 2, 3, 4, 5, 6, 7];

  const validDests = selectedSq ? new Set(legalMoves[selectedSq] || []) : new Set();

  const handleSquareClick = (r, c) => {
    if (!isMyTurn || busyAction) return;
    const sq = `${FILES[c]}${RANKS[r]}`;
    const piece = board[r]?.[c] || '';

    if (selectedSq && validDests.has(sq)) {
      const selR = RANKS.indexOf(selectedSq[1]);
      const selC = FILES.indexOf(selectedSq[0]);
      const movingPiece = board[selR]?.[selC] || '';
      const isPromo = movingPiece[1] === 'P' && (r === 0 || r === 7);
      if (isPromo) {
        setPromoMove({ from: selectedSq, to: sq });
      } else {
        onMove({ from: selectedSq, to: sq });
        setSelectedSq(null);
      }
      return;
    }

    if (piece && piece[0] === myColor && legalMoves[sq]?.length) {
      setSelectedSq(sq === selectedSq ? null : sq);
    } else {
      setSelectedSq(null);
    }
  };

  const handlePromotion = (promoPiece) => {
    if (!promoMove) return;
    onMove({ from: promoMove.from, to: promoMove.to, promotion: promoPiece });
    setPromoMove(null);
    setSelectedSq(null);
  };

  return (
    <div className="chess-wrapper">
      <div className="chess-meta-bar">
        <span className="badge badge-blue">
          You: {myColor === 'w' ? 'White ♔' : 'Black ♚'}
        </span>
        {gs.in_check && match.status === 'active' && (
          <span className="badge badge-red">CHECK!</span>
        )}
      </div>

      {promoMove && (
        <div className="chess-promo-bar">
          <span>Promote pawn to:</span>
          {['q', 'r', 'b', 'n'].map((p) => (
            <button
              key={p}
              type="button"
              className="btn btn-sm btn-primary"
              onClick={() => handlePromotion(p)}
            >
              {PIECE_GLYPHS[`${myColor}${p.toUpperCase()}`]}
            </button>
          ))}
        </div>
      )}

      <div className="chess-board">
        {rowOrder.map((r) =>
          colOrder.map((c) => {
            const sq = `${FILES[c]}${RANKS[r]}`;
            const piece = board[r]?.[c] || '';
            const isLight = (r + c) % 2 === 0;
            const isSelected = selectedSq === sq;
            const isTarget = validDests.has(sq);
            const isLast = lastMove && (lastMove.from === sq || lastMove.to === sq);

            return (
              <button
                key={sq}
                type="button"
                className={`chess-sq ${isLight ? 'light' : 'dark'} ${isSelected ? 'selected' : ''} ${isTarget ? 'target' : ''} ${isLast ? 'last-move' : ''}`}
                disabled={!isMyTurn && !piece}
                onClick={() => handleSquareClick(r, c)}
                aria-label={sq}
              >
                {piece && (
                  <span className={`chess-piece ${piece[0] === 'w' ? 'white' : 'black'}`}>
                    {PIECE_GLYPHS[piece]}
                  </span>
                )}
                {isTarget && !piece && <span className="chess-dot" />}
              </button>
            );
          })
        )}
      </div>
    </div>
  );
}
