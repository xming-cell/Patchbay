"""Typed shapes for the app-owned conversation history."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.profile import EffortLevel

HistoryStatus = Literal["active", "closed", "interrupted"]
MessageKind = Literal["user", "assistant", "tool"]


class HistoryProfileSnapshot(BaseModel):
    """The Profile facts a resumed conversation must keep using (ADR-016 #5)."""

    model_config = ConfigDict(extra="forbid")

    name: str
    base_url: str | None = None
    model: str | None = None
    effort: EffortLevel | None = None


class HistoryMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: MessageKind
    text: str | None = None
    tool_name: str | None = None
    tool_input: dict[str, Any] | None = None
    tool_result: str | None = None
    tool_is_error: bool = False
    tool_use_id: str | None = None


class HistorySummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    created_at: str
    updated_at: str
    tool_id: str
    profile_id: str
    profile: HistoryProfileSnapshot
    cwd: str
    status: HistoryStatus
    archived: bool
    cli_version: str
    total_cost_usd: float
    message_count: int
    resumable: bool


class HistoryDetail(HistorySummary):
    cli_session_id: str | None = None
    messages: list[HistoryMessage]
    turn_count: int


class HistoryListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[HistorySummary]
    total: int
    limit: int
    offset: int


class HistoryArchiveResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    archived: bool
