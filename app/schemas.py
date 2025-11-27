from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field


class IncomingMessage(BaseModel):
    user: Optional[str] = Field(default=None, max_length=50)
    content: str = Field(..., max_length=500, min_length=1)


class ChatEvent(BaseModel):
    type: Literal["message", "system"]
    content: str
    timestamp: datetime
    user: Optional[str] = None

    @classmethod
    def user_message(cls, user: str, content: str) -> "ChatEvent":
        return cls(
            type="message",
            user=user,
            content=content,
            timestamp=datetime.now(timezone.utc),
        )

    @classmethod
    def system_message(cls, content: str) -> "ChatEvent":
        return cls(
            type="system",
            content=content,
            timestamp=datetime.now(timezone.utc),
        )
