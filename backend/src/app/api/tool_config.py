"""HTTP surface for the read-only tool-configuration viewer (card 019)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.core.local_auth import require_local_token
from app.schemas.tool_config import ToolConfigSnapshot
from app.services.tool_config import ToolConfigService

router = APIRouter(
    prefix="/api/tool-config",
    tags=["tool-config"],
    dependencies=[Depends(require_local_token)],
)


def get_tool_config_service(request: Request) -> ToolConfigService:
    return ToolConfigService(
        chat_service=request.app.state.chat_service,
        history_service=request.app.state.history_service,
    )


@router.get("", response_model=ToolConfigSnapshot)
async def read_tool_config(
    service: Annotated[ToolConfigService, Depends(get_tool_config_service)],
) -> ToolConfigSnapshot:
    return await service.snapshot()
