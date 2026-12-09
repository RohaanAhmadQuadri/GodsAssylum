import React from 'react';
import { Crosshair, Shuffle } from 'lucide-react';

export default function BattleshipBoard({ match, myRole, busyAction, onMove }) {
  const gs = match.game_state || {};
  const size = gs.grid_size || 8;
  const phase = gs.phase || 'placement';
  const myShips = gs.my_ships || [];
  const myShots = gs.my_shots || [];
  const shotsAgainstMe = gs.shots_against_me || [];
  const oppSunkShips = gs.opponent_sunk_ships || [];
  const myReady = !!gs.ready?.[myRole];
  const isMyTurn = match.status === 'active' && phase === 'battle' && gs.turn === myRole;

  const myShipCells = new Set(
    myShips.flatMap((s) => s.cells.map(([r, c]) => `${r}-${c}`))
  );
  const oppShotMap = new Map(
    shotsAgainstMe.map((s) => [`${s.row}-${s.col}`, s.hit ? 'hit' : 'miss'])
  );
  const myShotMap = new Map(
    myShots.map((s) => [`${s.row}-${s.col}`, s.hit ? 'hit' : 'miss'])
  );
  const oppSunkCells = new Set(
    oppSunkShips.flatMap((s) => s.cells.map(([r, c]) => `${r}-${c}`))
  );

  return (
    <div className="bs-container">
      {phase === 'placement' && match.status === 'active' && (
        <div className="bs-placement-bar">
          {!myReady ? (
            <>
              <span className="bs-hint">Deploy your 4-ship fleet (Carrier 4, Cruiser 3, Destroyer 2, Patrol 2)</span>
              <button
                type="button"
                className="btn btn-sm btn-primary"
                disabled={busyAction}
                onClick={() => onMove({ action: 'auto_place' })}
              >
                <Shuffle size={14} /> Deploy Random Fleet
              </button>
            </>
          ) : (
            <span className="badge badge-blue">Fleet Deployed — Waiting for opponent...</span>
          )}
        </div>
      )}

      <div className="bs-grids">
        {/* Own Fleet Grid */}
        <div className="bs-grid-wrap">
          <div className="bs-grid-title">Your Fleet</div>
          <div className="bs-grid" style={{ gridTemplateColumns: `repeat(${size}, 1fr)` }}>
            {Array.from({ length: size }, (_, r) =>
              Array.from({ length: size }, (__, c) => {
                const key = `${r}-${c}`;
                const hasShip = myShipCells.has(key);
                const shot = oppShotMap.get(key);
                return (
                  <div
                    key={key}
                    className={`bs-cell ${hasShip ? 'ship' : ''} ${shot ? `shot-${shot}` : ''}`}
                  >
                    {shot === 'hit' ? '💥' : shot === 'miss' ? '•' : ''}
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Enemy Waters Grid */}
        <div className="bs-grid-wrap">
          <div className="bs-grid-title">
            <Crosshair size={13} /> Enemy Waters ({oppSunkShips.length}/4 sunk)
          </div>
          <div className="bs-grid" style={{ gridTemplateColumns: `repeat(${size}, 1fr)` }}>
            {Array.from({ length: size }, (_, r) =>
              Array.from({ length: size }, (__, c) => {
                const key = `${r}-${c}`;
                const shot = myShotMap.get(key);
                const isSunk = oppSunkCells.has(key);
                const canFire = isMyTurn && !shot && !busyAction;
                return (
                  <button
                    key={key}
                    type="button"
                    className={`bs-cell target ${shot ? `shot-${shot}` : ''} ${isSunk ? 'sunk' : ''}`}
                    disabled={!canFire}
                    onClick={() => onMove({ action: 'fire', row: r, col: c })}
                    aria-label={`Fire at ${r + 1},${c + 1}`}
                  >
                    {shot === 'hit' ? '🔥' : shot === 'miss' ? '•' : ''}
                  </button>
                );
              })
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
