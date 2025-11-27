from __future__ import annotations

from collections import deque
from typing import Deque, Dict

from fastapi import WebSocket

from .schemas import ChatEvent


class ChatManager:
    """Tracks websocket connections, recent history, and broadcasts messages."""

    def __init__(self, history_limit: int = 200) -> None:
        self.active_connections: Dict[WebSocket, str] = {}
        self.history: Deque[ChatEvent] = deque(maxlen=history_limit)

    async def connect(self, websocket: WebSocket, user: str) -> None:
        await websocket.accept()
        self.active_connections[websocket] = user
        await self._announce_system(f"{user} joined the room.")

    async def disconnect(self, websocket: WebSocket) -> None:
        user = self.active_connections.pop(websocket, "Guest")
        await self._announce_system(f"{user} left the room.")

    async def broadcast(self, event: ChatEvent, store: bool = True) -> None:
        if store:
            self.history.append(event)

        for connection in list(self.active_connections.keys()):
            try:
                await connection.send_text(event.model_dump_json())
            except RuntimeError:
                # Connection already closed; drop it silently.
                self.active_connections.pop(connection, None)

    async def _announce_system(self, content: str) -> None:
        event = ChatEvent.system_message(content)
        await self.broadcast(event, store=True)
