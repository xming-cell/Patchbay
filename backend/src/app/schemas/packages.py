"""Wire models for the read-only global package inventory."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class PackageEcosystem(StrEnum):
    NODE = "node"
    PYTHON = "python"
    WINDOWS = "windows"
    RUST = "rust"
    GO = "go"


class PackageManager(StrEnum):
    NPM = "npm"
    PNPM = "pnpm"
    YARN = "yarn"
    PIP = "pip"
    UV = "uv"
    WINGET = "winget"
    SCOOP = "scoop"
    CARGO = "cargo"
    GO = "go"


class PackageManagerState(StrEnum):
    AVAILABLE = "available"
    NOT_INSTALLED = "not_installed"
    ERROR = "error"


class PackageRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    version: str
    manager: PackageManager
    install_location: str


class PackageManagerStatus(BaseModel):
    model_config = ConfigDict(extra="forbid")

    manager: PackageManager
    state: PackageManagerState
    message: str = ""


class PackageEcosystemSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ecosystem: PackageEcosystem
    packages: list[PackageRow] = Field(default_factory=list)
    managers: list[PackageManagerStatus] = Field(default_factory=list)


class PackagesSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    generated_at: datetime
    cached: bool
    ecosystems: list[PackageEcosystemSnapshot] = Field(default_factory=list)
