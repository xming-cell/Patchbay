"""HTTP surface for the ports page: list (016), release (017), WSL release (017d)."""

from __future__ import annotations

import os
import sys
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.core.local_auth import require_local_token
from app.repositories.port_probe import PsutilPortProbe
from app.repositories.wsl_probe import WslCliProbe
from app.schemas.ports import (
    KillRequest,
    KillResult,
    PortsSnapshot,
    WslKillRequest,
    WslKillResult,
)
from app.services.ports import PortsService

router = APIRouter(
    prefix="/api/ports",
    tags=["ports"],
    dependencies=[Depends(require_local_token)],
)


def _owner_port(request: Request) -> int | None:
    """The port this server listens on: app.state in packaged mode, env in dev."""
    port = getattr(request.app.state, "default_port", None)
    if isinstance(port, int) and 0 < port < 65536:
        return port
    raw = os.environ.get("PATCHBAY_PORT", "")
    try:
        value = int(raw)
    except ValueError:
        return None
    return value if 0 < value < 65536 else None


def get_ports_service(request: Request) -> PortsService:
    wsl = WslCliProbe() if sys.platform == "win32" else None
    return PortsService(PsutilPortProbe(), owner_port=_owner_port(request), wsl=wsl)


@router.get("", response_model=PortsSnapshot)
async def read_ports(
    service: Annotated[PortsService, Depends(get_ports_service)],
    refresh: Annotated[bool, Query()] = False,
) -> PortsSnapshot:
    return service.snapshot(refresh=refresh)


@router.post("/kill", response_model=KillResult)
async def kill_process(
    payload: KillRequest,
    service: Annotated[PortsService, Depends(get_ports_service)],
) -> KillResult:
    return service.kill(payload.pid, payload.create_time)


@router.post("/wsl-kill", response_model=WslKillResult)
async def kill_wsl_process(
    payload: WslKillRequest,
    service: Annotated[PortsService, Depends(get_ports_service)],
) -> WslKillResult:
    return service.kill_wsl(payload.distro, payload.pid, payload.port)
