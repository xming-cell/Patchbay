"""Wire models for the read-only tool-configuration view (card 019)."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue


class ToolConfigSourceKind(StrEnum):
    MACHINE = "machine"
    PROJECT = "project"
    CCSWITCH = "ccswitch"


class ToolConfigSourceState(StrEnum):
    PARSED = "parsed"
    MISSING = "missing"
    ERROR = "error"


class ToolConfigSource(BaseModel):
    """One row of the viewer: a single config source for a tool."""

    model_config = ConfigDict(extra="forbid")

    id: str
    kind: ToolConfigSourceKind
    file_name: str
    path: str
    display_path: str
    state: ToolConfigSourceState
    readonly: bool = False
    fields_count: int | None = None
    content: JsonValue | None = None
    raw_content: JsonValue | None = None
    masked: bool = False
    truncated: bool = False
    size_bytes: int | None = None
    error: str | None = None
    note: str | None = None


class ToolConfigTool(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    sources: list[ToolConfigSource] = Field(default_factory=list)


class ToolConfigSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    generated_at: datetime
    cwd: str | None = None
    cwd_source: Literal["current", "recent", "none"] = "none"
    tools: list[ToolConfigTool] = Field(default_factory=list)
