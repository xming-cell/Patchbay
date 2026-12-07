"""Wire models for the read-only listening-ports page (016)."""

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


class PortRow(BaseModel):
    """One listening socket. `restricted` means the process details were unreadable."""

    model_config = ConfigDict(extra="forbid")

    port: int = Field(ge=1, le=65535)
    protocol: PortProtocol
    family: AddressFamily
    address: str
    pid: int | None = None
    process_name: str = ""
    cmdline: str = ""
    restricted: bool = False


class PortsSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    supported: bool = True
    platform: str
    generated_at: datetime
    rows: list[PortRow] = Field(default_factory=list)
