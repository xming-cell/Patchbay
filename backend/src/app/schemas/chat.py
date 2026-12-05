"""Typed events emitted by a chat session.

The service layer never leaks raw SDK objects to callers; the API serializes these
models onto SSE frames. Every event carries a monotonically increasing `seq`
assigned by `ChatService`, and `type` is the discriminator. Every turn ends with
exactly one `turn_end` event, which is always the last frame of that turn.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.history import HistoryProfileSnapshot
from app.schemas.profile import EffortLevel

TurnEndReason = Literal["completed", "interrupted", "failed"]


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


class ThinkingDelta(_ChatEvent):
    type: Literal["thinking_delta"] = "thinking_delta"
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


class TurnEnd(_ChatEvent):
    """The last event of a turn; the reason is derived from the result."""

    type: Literal["turn_end"] = "turn_end"
    reason: TurnEndReason


ChatEvent = Annotated[
    SessionStarted
    | AssistantDelta
    | ThinkingDelta
    | ToolUse
    | ToolResult
    | TurnResult
    | ChatError
    | SessionClosed
    | TurnEnd,
    Field(discriminator="type"),
]


class SessionState(StrEnum):
    """Lifecycle of one chat session owned by ChatService.

    `idle` sessions keep their record and `cli_session_id` but have no live client;
    the next `send` resumes the CLI session and returns the state to `open`.
    """

    OPEN = "open"
    IDLE = "idle"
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
    model: str | None = None
    effort: EffortLevel | None = None
    history_id: str | None = None
    resumed: bool = False
    profile_name: str | None = None
    profile_snapshot: HistoryProfileSnapshot | None = None


class OpenChatSessionRequest(BaseModel):
    """Body of `POST /api/chat/sessions`.

    A new conversation sends `profile_id` + `cwd`; resuming an old one sends
    `history_id` and ignores those two because the stored snapshot is authoritative.
    """

    model_config = ConfigDict(extra="forbid")

    profile_id: str | None = Field(default=None, min_length=1)
    cwd: str | None = Field(default=None, min_length=1)
    history_id: str | None = Field(default=None, min_length=1)
    cli_session_id: str | None = Field(default=None, min_length=1)
    model: str | None = Field(default=None, min_length=1)
    effort: EffortLevel | None = None

    @field_validator("profile_id", "cwd", "history_id")
    @classmethod
    def _require_content(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("不能为空")
        return value

    @field_validator("cli_session_id", "model")
    @classmethod
    def _require_optional_content(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("不能为空")
        return value

    @model_validator(mode="after")
    def _require_target(self) -> OpenChatSessionRequest:
        if self.history_id is None and (self.profile_id is None or self.cwd is None):
            raise ValueError("新建会话需要 profile_id 和 cwd,恢复会话需要 history_id")
        return self


class ChatTurnRequest(BaseModel):
    """Body of `POST /api/chat/sessions/{id}/turns`."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=100_000)

    @field_validator("text")
    @classmethod
    def _require_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("不能为空")
        return value


class InterruptResponse(BaseModel):
    """Answer of `POST /api/chat/sessions/{id}/interrupt`."""

    model_config = ConfigDict(extra="forbid")

    interrupted: bool
