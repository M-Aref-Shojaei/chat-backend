from __future__ import annotations

import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError

from .chat_manager import ChatManager
from .schemas import ChatEvent, IncomingMessage

app = FastAPI(title="Realtime Chat API", version="1.0.0")

# Allow the frontend to call the API and websocket from any origin in dev.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

manager = ChatManager(history_limit=200)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/history", response_model=list[ChatEvent])
def history() -> list[ChatEvent]:
    # Return newest last so the UI can append directly.
    return list(manager.history)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, username: str = "Guest") -> None:
    await manager.connect(websocket, username or "Guest")
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                payload = IncomingMessage.model_validate_json(raw)
            except (json.JSONDecodeError, ValidationError):
                await websocket.send_text(
                    ChatEvent.system_message("Messages must be valid JSON with { user, content }.").model_dump_json()
                )
                continue

            content = payload.content.strip()
            if not content:
                continue

            user = (payload.user or username).strip() or "Guest"
            event = ChatEvent.user_message(user=user, content=content)
            await manager.broadcast(event, store=True)
    except WebSocketDisconnect:
        await manager.disconnect(websocket)
    except Exception:
        await manager.disconnect(websocket)
        raise


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
