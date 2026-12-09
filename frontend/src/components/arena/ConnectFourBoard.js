import React from 'react';

export default function ConnectFourBoard({ match, myRole, busyAction, onMove }) {
  const gs = match.game_state || {};
  const rows = gs.rows || 6;
  const cols = gs.cols || 7;
  const grid = gs.grid || Array.from({ length: rows }, () => Array(cols).fill(''));
  const winSet = new Set((gs.winning_cells || []).map(([r, c]) => `${r}-${c}`));
  const isMyTurn = match.status === 'active' && gs.turn === myRole;

  return (
    <div className="c4-wrapper">
      <div className="c4-col-buttons" style={{ gridTemplateColumns: `repeat(${cols}, 1fr)` }}>
        {Array.from({ length: cols }, (_, colIdx) => {
          const colFull = grid[0]?.[colIdx] !== '';
          return (
            <button
              key={colIdx}
              type="button"
              className="c4-drop-btn"
              disabled={!isMyTurn || colFull || busyAction}
              onClick={() => onMove({ column: colIdx })}
              title={`Drop in column ${colIdx + 1}`}
            >
              ▼
            </button>
          );
        })}
      </div>

      <div className="c4-board" style={{ gridTemplateColumns: `repeat(${cols}, 1fr)` }}>
        {grid.map((rowArr, r) =>
          rowArr.map((cell, c) => {
            const isWin = winSet.has(`${r}-${c}`);
            const isLast = gs.last_move && gs.last_move[0] === r && gs.last_move[1] === c;
            return (
              <button
                key={`${r}-${c}`}
                type="button"
                className={`c4-cell ${cell ? `disc-${cell}` : ''} ${isWin ? 'winning' : ''} ${isLast ? 'last-move' : ''}`}
                disabled={!isMyTurn || grid[0]?.[c] !== '' || busyAction}
                onClick={() => onMove({ column: c })}
                aria-label={`Row ${r + 1} Column ${c + 1}`}
              />
            );
          })
        )}
      </div>
    </div>
  );
}
