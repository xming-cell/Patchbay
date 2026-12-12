"""Wire models for the ports page: listener rows (016) and process release (017)."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class PortProtocol(StrEnum):
    TCP = "tcp"
    UDP = "udp"


class AddressFamily(StrEnum):
    IPV4 = "ipv4"
    IPV6 = "ipv6"


class PortSource(StrEnum):
    WINDOWS = "windows"
    WSL = "wsl"


class RiskLevel(StrEnum):
    """Whether the owner process may be stopped (ADR-032: identity, not the port)."""

    SAFE = "safe"
    CAUTION = "caution"
    BLOCKED = "blocked"


class WslApp(BaseModel):
    """The app inside a WSL distro that owns a relayed port (017d)."""

    model_config = ConfigDict(extra="forbid")

    distro: str = ""
    pid: int = 0
    name: str = ""
    cmdline: str = ""
    exe: str = ""
    username: str = ""


class PortRow(BaseModel):
    """One listening socket plus what the OS would tell us about its owner.

    `restricted` means the process details were unreadable; `risk_level` is the
    server-side verdict so the UI never has to guess.
    """

    model_config = ConfigDict(extra="forbid")

    port: int = Field(ge=1, le=65535)
    protocol: PortProtocol
    family: AddressFamily
    address: str
    pid: int | None = None
    process_name: str = ""
    cmdline: str = ""
    exe: str = ""
    username: str = ""
    ppid: int | None = None
    parent_name: str = ""
    create_time: float = 0.0
    connections: int | None = None
    is_patchbay: bool = False
    is_self: bool = False
    is_wsl_relay: bool = False
    wsl: WslApp | None = None
    restricted: bool = False
    risk_level: RiskLevel = RiskLevel.CAUTION
    risk_reason: str = ""
    source: PortSource = PortSource.WINDOWS
    distro: str = ""


class PortsSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    supported: bool = True
    platform: str
    generated_at: datetime
    rows: list[PortRow] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class KillRequest(BaseModel):
    """Which process to stop, pinned to the instance seen in the list."""

    model_config = ConfigDict(extra="forbid")

    pid: int = Field(ge=1)
    create_time: float = Field(ge=0)


class KillResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pid: int
    killed: bool


class WslKillRequest(BaseModel):
    """Stop one app inside a named distro, pinned to the port it was seen on."""

    model_config = ConfigDict(extra="forbid")

    distro: str = Field(min_length=1)
    pid: int = Field(ge=1)
    port: int = Field(ge=1, le=65535)


class WslKillResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    distro: str
    pid: int
    killed: bool
