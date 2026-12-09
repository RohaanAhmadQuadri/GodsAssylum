import React from 'react';
import RockPaperScissorsBoard from './RockPaperScissorsBoard';
import ConnectFourBoard from './ConnectFourBoard';
import ChessBoard from './ChessBoard';
import BattleshipBoard from './BattleshipBoard';
import WordGuessingBoard from './WordGuessingBoard';
import ReactionTimeBoard from './ReactionTimeBoard';

export const ARENA_GAMES = [
  { id: 'tic_tac_toe', name: 'Tic-Tac-Toe', desc: 'Classic 3×3 tactical grid' },
  { id: 'rock_paper_scissors', name: 'Rock Paper Scissors', desc: 'Best-of-3 simultaneous duel' },
  { id: 'connect_four', name: 'Connect Four', desc: '7×6 gravity line-up battle' },
  { id: 'chess', name: 'Chess', desc: 'Full rules with check & castling' },
  { id: 'battleship', name: 'Battleship', desc: '8×8 naval fleet warfare' },
  { id: 'word_guessing', name: 'Word Guessing', desc: '5-letter secret word race' },
  { id: 'reaction_time', name: 'Reaction-Time Challenge', desc: 'Best-of-3 reflex showdown' },
];

export function getGameLabel(gameType) {
  return ARENA_GAMES.find((g) => g.id === gameType)?.name || 'Arena Duel';
}

export default function ArenaGameBoard({ match, currentUserId, busyAction, onMove }) {
  const myRole = match.player_x_id === currentUserId ? 'X' : 'O';
  const gameType = match.game_type || 'tic_tac_toe';

  if (gameType === 'rock_paper_scissors') {
    return (
      <RockPaperScissorsBoard
        match={match}
        myRole={myRole}
        busyAction={busyAction}
        onMove={onMove}
      />
    );
  }
  if (gameType === 'connect_four') {
    return (
      <ConnectFourBoard
        match={match}
        myRole={myRole}
        busyAction={busyAction}
        onMove={onMove}
      />
    );
  }
  if (gameType === 'chess') {
    return (
      <ChessBoard
        match={match}
        myRole={myRole}
        busyAction={busyAction}
        onMove={onMove}
      />
    );
  }
  if (gameType === 'battleship') {
    return (
      <BattleshipBoard
        match={match}
        myRole={myRole}
        busyAction={busyAction}
        onMove={onMove}
      />
    );
  }
  if (gameType === 'word_guessing') {
    return (
      <WordGuessingBoard
        match={match}
        myRole={myRole}
        busyAction={busyAction}
        onMove={onMove}
      />
    );
  }
  if (gameType === 'reaction_time') {
    return (
      <ReactionTimeBoard
        match={match}
        myRole={myRole}
        busyAction={busyAction}
        onMove={onMove}
      />
    );
  }

  // Default: Tic-Tac-Toe
  return (
    <div className="ttt-grid">
      {match.board.map((cell, idx) => {
        const isWinCell = match.winning_line?.includes(idx);
        const canClick =
          match.status === 'active' &&
          match.current_turn === myRole &&
          cell === '' &&
          !busyAction;

        return (
          <button
            key={idx}
            type="button"
            className={`ttt-cell ${cell ? `mark-${cell}` : ''} ${isWinCell ? 'winning' : ''}`}
            disabled={!canClick}
            onClick={() => onMove(idx)}
          >
            {cell}
          </button>
        );
      })}
    </div>
  );
}
