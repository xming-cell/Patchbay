"""Lifecycle endpoints the packaged app needs: version and shutdown (T4, T5)."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from app.core.local_auth import require_local_token
from app.core.version import __version__, is_frozen

LOGGER = logging.getLogger(__name__)

router = APIRouter(prefix="/api/app", tags=["app"])


class AppVersion(BaseModel):
    version: str
    packaged: bool


class ShutdownResult(BaseModel):
    status: str


@router.get("/version")
async def app_version(_token: None = Depends(require_local_token)) -> AppVersion:
    return AppVersion(version=__version__, packaged=is_frozen())


@router.post("/shutdown")
async def shutdown(
    request: Request,
    _token: None = Depends(require_local_token),
) -> ShutdownResult:
    """Ask the launcher to stop; safe to call twice."""
    event = getattr(request.app.state, "shutdown_event", None)
    if event is not None:
        event.set()
        LOGGER.info("shutdown requested through the API")
    return ShutdownResult(status="shutting_down")
