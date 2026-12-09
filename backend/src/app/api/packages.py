"""HTTP surface for the read-only global package inventory."""

from __future__ import annotations

import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.core.errors import AppError
from app.core.local_auth import require_local_token
from app.schemas.packages import PackageManager, PackagesSnapshot
from app.services.packages import PackagesService

router = APIRouter(
    prefix="/api/packages",
    tags=["packages"],
    dependencies=[Depends(require_local_token)],
)


def get_packages_service(request: Request) -> PackagesService:
    return request.app.state.packages_service


@router.get("", response_model=PackagesSnapshot)
async def read_packages(
    service: Annotated[PackagesService, Depends(get_packages_service)],
    refresh: Annotated[bool, Query()] = False,
    retry_manager: Annotated[PackageManager | None, Query()] = None,
) -> PackagesSnapshot:
    if refresh and retry_manager is not None:
        raise AppError(
            "validation_error",
            "refresh 与 retry_manager 不能同时使用",
            status_code=422,
        )
    return await asyncio.to_thread(
        service.snapshot,
        refresh=refresh,
        retry_manager=retry_manager,
    )
