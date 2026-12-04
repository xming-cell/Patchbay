"""Typed events emitted by a chat session.

The service layer never leaks raw SDK objects to callers; 008 can serialize these
models straight onto SSE/WebSocket. Every event carries a monotonically increasing
`seq` assigned by `ChatService`, and `type` is the discriminator.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class _ChatEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    seq: int = Field(default=0, ge=0)


class SessionStarted(_ChatEvent):
    type: Literal["session_started"] = "session_started"
    session_id: str
    model: str | None = None
    cwd: str
    tools: list[str] = Field(default_factory=list)
    permission_mode: str | None = None


class AssistantDelta(_ChatEvent):
    type: Literal["assistant_delta"] = "assistant_delta"
    text: str


class ToolUse(_ChatEvent):
    type: Literal["tool_use"] = "tool_use"
    tool_use_id: str
    name: str
    input: dict[str, Any] = Field(default_factory=dict)


class ToolResult(_ChatEvent):
    type: Literal["tool_result"] = "tool_result"
    tool_use_id: str
    content: str | list[dict[str, Any]] | None = None
    is_error: bool = False


class TurnResult(_ChatEvent):
    type: Literal["result"] = "result"
    subtype: str
    is_error: bool
    num_turns: int
    duration_ms: int
    total_cost_usd: float | None = None
    usage: dict[str, Any] = Field(default_factory=dict)
    result_text: str | None = None
    session_id: str | None = None


class ChatError(_ChatEvent):
    type: Literal["error"] = "error"
    code: str
    message: str


class SessionClosed(_ChatEvent):
    type: Literal["closed"] = "closed"
    reason: str


ChatEvent = Annotated[
    SessionStarted | AssistantDelta | ToolUse | ToolResult | TurnResult | ChatError | SessionClosed,
    Field(discriminator="type"),
]


class SessionState(StrEnum):
    """Lifecycle of one chat session owned by ChatService."""

    OPEN = "open"
    CLOSED = "closed"


class ChatSessionInfo(BaseModel):
    """Read-only session snapshot exposed to the API layer."""

    model_config = ConfigDict(extra="forbid")

    session_id: str
    profile_id: str
    cwd: str
    state: SessionState
    cli_session_id: str | None = None
    total_cost_usd: float = 0.0
