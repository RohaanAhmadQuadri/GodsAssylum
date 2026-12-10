# God's Assylum

**Not Everyone Belongs Here.**

God's Assylum is a private, invitation-only social platform and real-time multiplayer gaming hub built for a close circle of friends. It combines a real-time group chat, member profiles and photo galleries, admin-approved invite onboarding, and live multiplayer & solo games in one place.

## Features

- **Invitation-Only Access**: Cryptographic single-use invite links with expiration, revocation, and admin approval before new accounts become active.
- **Real-Time Group Chat**: WebSocket-powered messaging with replies, emoji support, image uploads, message deletion, and history pagination.
- **Multiplayer & Arena Games**:
  - **1v1 & Party Games**: Tic-Tac-Toe, Chess, Connect Four, Battleship, Rock Paper Scissors, Word Guessing, Reaction Time, and Multiplayer Trivia/Quiz Rooms.
  - **Code Battle**: Competitive 1v1 coding duels with Monaco Editor, Quick Match queue, and sandboxed test-case judging.
  - **Code Golf**: 1v1 multiplayer and solo practice where the shortest valid solution wins, with live character counting and a dedicated Code Golf leaderboard.
  - **Bug Hunter**: Full 4-mode debugging suite featuring **Solo Hunt**, **1v1 Bug Duel** (real-time WebSocket duels + matchmaking queue), **Bug Blitz** (timed multi-round sprints with streak multipliers), **Boss Hunt** (multi-bug system fixes), **Daily Bug Challenge** (shared daily problem + streaks), **Achievements**, and a dedicated **Bug Hunter Leaderboard** (Daily / Weekly / Monthly / All-Time).
  - **Leaderboards & Stats**: Match history, win/loss tracking, points, separate game-specific leaderboards (Gaming, Code Golf, Bug Hunter, Platform Uptime), and profile statistics.
- **Member Profiles & Gallery**: Customizable avatars, bios, personal stats, and a shared photo gallery.
- **Security & Admin Controls**: Argon2id password hashing, HTTP-only cookie sessions, 2FA/TOTP support, rate limiting, and an admin panel for user/invite management.

## Tech Stack

- **Frontend**: React, React Router, Framer Motion, Recharts, Lucide Icons, Monaco Editor, WebSockets
- **Backend**: Python, FastAPI, SQLAlchemy, Alembic, WebSockets, Argon2id, Pydantic

## Local Setup

### Prerequisites
- Python 3.10+
- Node.js 18+

### Quick Start (Windows)

1. **Backend setup**:
   ```bash
   cd backend
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   copy .env.example .env
   alembic upgrade head
   ```

2. **Frontend setup**:
   ```bash
   cd frontend
   npm install
   ```

3. **Run the app**:
   From the project root, run:
   ```bash
   run.bat
   ```
   Or start the backend (`uvicorn main:app --reload` inside `backend/`) and frontend (`npm start` inside `frontend/`) separately.

   - Frontend: `http://localhost:3000`
   - Backend API: `http://localhost:8000`

### Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for production setup instructions.
