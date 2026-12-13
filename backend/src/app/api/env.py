"""HTTP surface for the read-only environment variable page (005)."""

from __future__ import annotations

import sys
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.local_auth import require_local_token
from app.repositories.windows_env import default_env_source
from app.repositories.wsl_probe import WslCliProbe
from app.schemas.env import (
    EnvExport,
    EnvScopeName,
    EnvSnapshot,
    EnvSourceName,
    OpenEditorResult,
    OpenPathRequest,
    OpenPathResult,
    RevealedEnvVariable,
)
from app.services.env_vars import EnvVarsService

router = APIRouter(
    prefix="/api/env",
    tags=["env"],
    dependencies=[Depends(require_local_token)],
)


def get_env_service() -> EnvVarsService:
    wsl = WslCliProbe() if sys.platform == "win32" else None
    return EnvVarsService(default_env_source(), wsl=wsl)


@router.get("", response_model=EnvSnapshot)
async def read_environment(
    service: Annotated[EnvVarsService, Depends(get_env_service)],
    refresh: Annotated[bool, Query()] = False,
) -> EnvSnapshot:
    return service.snapshot(refresh=refresh)


@router.get("/variable", response_model=RevealedEnvVariable)
async def reveal_environment_variable(
    scope: EnvScopeName,
    name: Annotated[str, Query(min_length=1, max_length=256)],
    service: Annotated[EnvVarsService, Depends(get_env_service)],
    source: EnvSourceName = EnvSourceName.WINDOWS,
    distro: Annotated[str, Query(max_length=128)] = "",
) -> RevealedEnvVariable:
    return service.reveal(scope, name, source=source, distro=distro)


@router.get("/export", response_model=EnvExport)
async def export_environment(
    service: Annotated[EnvVarsService, Depends(get_env_service)],
) -> EnvExport:
    return service.export()


@router.post("/open-editor", response_model=OpenEditorResult)
async def open_native_editor(
    service: Annotated[EnvVarsService, Depends(get_env_service)],
) -> OpenEditorResult:
    return service.open_editor()


@router.post("/open-path", response_model=OpenPathResult)
async def open_environment_path(
    payload: OpenPathRequest,
    service: Annotated[EnvVarsService, Depends(get_env_service)],
) -> OpenPathResult:
    return service.open_path(payload.path, source=payload.source, distro=payload.distro)
