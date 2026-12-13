"""Typed models for the read-only environment variable page (005).

Secrets are masked inside the service before they ever reach these models, so a
list/export response never carries a plaintext credential. The dedicated reveal
endpoint returns one plaintext value and is the only exception.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class EnvScopeName(StrEnum):
    USER = "user"
    MACHINE = "machine"
    WSL = "wsl"


class EnvSourceName(StrEnum):
    WINDOWS = "windows"
    WSL = "wsl"


class PathEntry(BaseModel):
    """One PATH entry, kept raw for copying and expanded for reading."""

    model_config = ConfigDict(extra="forbid")

    raw: str
    expanded: str
    duplicate: bool
    exists: bool | None


class EnvVariable(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    value: str
    expanded_value: str
    is_secret: bool
    registry_type: str | None
    entries: list[PathEntry] = Field(default_factory=list)


class EnvScope(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scope: EnvScopeName
    variables: list[EnvVariable]
    warnings: list[str] = Field(default_factory=list)
    source: EnvSourceName = EnvSourceName.WINDOWS
    distro: str = ""


class EnvSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    supported: bool
    platform: str
    scopes: list[EnvScope]
    generated_at: datetime
    warnings: list[str] = Field(default_factory=list)


class EnvExport(BaseModel):
    """Downloaded JSON. v1 deliberately has no plaintext-export switch."""

    model_config = ConfigDict(extra="forbid")

    supported: bool
    exported_at: datetime
    values_revealed: bool
    platform: str
    scopes: list[EnvScope]


class RevealedEnvVariable(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    value: str


class OpenEditorResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    opened: bool
    fallback: bool
    message: str


class OpenPathRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str = Field(min_length=1, max_length=32767)
    source: EnvSourceName
    distro: str = Field(default="", max_length=128)


class OpenPathResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    opened: bool
    message: str
