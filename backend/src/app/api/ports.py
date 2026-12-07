"""HTTP surface for the read-only listening-ports page (016)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.local_auth import require_local_token
from app.repositories.port_probe import PsutilPortProbe
from app.schemas.ports import PortsSnapshot
from app.services.ports import PortsService

router = APIRouter(
    prefix="/api/ports",
    tags=["ports"],
    dependencies=[Depends(require_local_token)],
)


def get_ports_service() -> PortsService:
    return PortsService(PsutilPortProbe())


@router.get("", response_model=PortsSnapshot)
async def read_ports(
    service: Annotated[PortsService, Depends(get_ports_service)],
) -> PortsSnapshot:
    return service.snapshot()
