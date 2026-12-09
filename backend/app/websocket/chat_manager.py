from __future__ import annotations

import json
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Any

from fastapi import WebSocket
from fastapi.encoders import jsonable_encoder


@dataclass
class _ConnMeta:
    user_id: str
    session_token_hash: str
    rooms: set[str]


class ChatConnectionManager:
    """
    Authenticated WebSocket room manager for Group & Private Chat.
    - Tracks room subscriptions (`group` or `dm:<conversation_id>`)
    - Tracks user/session links so revoked or suspended sessions disconnect immediately
    - Enforces per-user sliding-window rate limits
    - Does NOT track or broadcast user online/offline presence
    """

    RATE_WINDOW_SECONDS = 10.0
    RATE_MAX_EVENTS = 20

    def __init__(self) -> None:
        self._connections: dict[WebSocket, _ConnMeta] = {}
        self._user_sockets: dict[str, set[WebSocket]] = defaultdict(set)
        self._session_sockets: dict[str, set[WebSocket]] = defaultdict(set)
        self._room_sockets: dict[str, set[WebSocket]] = defaultdict(set)
        self._rate_buckets: dict[str, deque[float]] = defaultdict(deque)

    async def connect(
        self,
        websocket: WebSocket,
        user_id: str,
        session_token_hash: str,
    ) -> None:
        await websocket.accept()
        meta = _ConnMeta(
            user_id=user_id,
            session_token_hash=session_token_hash,
            rooms=set(),
        )
        self._connections[websocket] = meta
        self._user_sockets[user_id].add(websocket)
        self._session_sockets[session_token_hash].add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        meta = self._connections.pop(websocket, None)
        if not meta:
            return
        self._user_sockets[meta.user_id].discard(websocket)
        if not self._user_sockets[meta.user_id]:
            self._user_sockets.pop(meta.user_id, None)

        self._session_sockets[meta.session_token_hash].discard(websocket)
        if not self._session_sockets[meta.session_token_hash]:
            self._session_sockets.pop(meta.session_token_hash, None)

        for room in meta.rooms:
            self._room_sockets[room].discard(websocket)
            if not self._room_sockets[room]:
                self._room_sockets.pop(room, None)

    def subscribe(self, websocket: WebSocket, room: str) -> None:
        meta = self._connections.get(websocket)
        if not meta:
            return
        meta.rooms.add(room)
        self._room_sockets[room].add(websocket)

    def unsubscribe(self, websocket: WebSocket, room: str) -> None:
        meta = self._connections.get(websocket)
        if not meta:
            return
        meta.rooms.discard(room)
        self._room_sockets[room].discard(websocket)
        if not self._room_sockets[room]:
            self._room_sockets.pop(room, None)

    def check_rate_limit(self, user_id: str) -> bool:
        """Return True if within rate limit, False if exceeded."""
        now = time.monotonic()
        bucket = self._rate_buckets[user_id]
        cutoff = now - self.RATE_WINDOW_SECONDS
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self.RATE_MAX_EVENTS:
            return False
        bucket.append(now)
        return True

    async def send_personal(self, websocket: WebSocket, payload: dict[str, Any]) -> None:
        try:
            await websocket.send_text(json.dumps(jsonable_encoder(payload)))
        except Exception:
            self.disconnect(websocket)

    async def broadcast_to_room(self, room: str, payload: dict[str, Any]) -> None:
        encoded = json.dumps(jsonable_encoder(payload))
        targets = list(self._room_sockets.get(room, ()))
        for ws in targets:
            try:
                await ws.send_text(encoded)
            except Exception:
                self.disconnect(ws)

    async def broadcast_to_user(self, user_id: str, payload: dict[str, Any]) -> None:
        """Deliver an event to all open sockets of a specific user (e.g. DM notification)."""
        encoded = json.dumps(jsonable_encoder(payload))
        targets = list(self._user_sockets.get(user_id, ()))
        for ws in targets:
            try:
                await ws.send_text(encoded)
            except Exception:
                self.disconnect(ws)

    async def disconnect_user(self, user_id: str, code: int = 4001, reason: str = "Session terminated.") -> None:
        targets = list(self._user_sockets.get(user_id, ()))
        for ws in targets:
            self.disconnect(ws)
            try:
                await ws.close(code=code, reason=reason)
            except Exception:
                pass

    async def disconnect_session(self, session_token_hash: str, code: int = 4001, reason: str = "Session revoked.") -> None:
        targets = list(self._session_sockets.get(session_token_hash, ()))
        for ws in targets:
            self.disconnect(ws)
            try:
                await ws.close(code=code, reason=reason)
            except Exception:
                pass


chat_ws_manager = ChatConnectionManager()
