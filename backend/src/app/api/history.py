"""HTTP surface for app-owned conversation history (010)."""

from __future__ import annotations

from typing import Annotated, cast

from fastapi import APIRouter, Depends, Query, Request

from app.api.chat import get_chat_service
from app.core.errors import AppError
from app.core.local_auth import require_local_token
from app.schemas.history import (
    HistoryArchiveResponse,
    HistoryDetail,
    HistoryListResponse,
    HistorySummary,
)
from app.services.chat import ChatService
from app.services.history import HistoryService

router = APIRouter(
    prefix="/api/history",
    tags=["history"],
    dependencies=[Depends(require_local_token)],
)


def get_history_service(request: Request) -> HistoryService:
    service = getattr(request.app.state, "history_service", None)
    if service is None:
        raise RuntimeError("history service 尚未初始化")
    return cast(HistoryService, service)


HistoryDep = Annotated[HistoryService, Depends(get_history_service)]
ChatDep = Annotated[ChatService, Depends(get_chat_service)]


@router.get("", response_model=HistoryListResponse)
async def list_history(
    service: HistoryDep,
    archived: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> HistoryListResponse:
    return await service.list(archived=archived, limit=limit, offset=offset)


@router.get("/{history_id}", response_model=HistoryDetail)
async def get_history(history_id: str, service: HistoryDep) -> HistoryDetail:
    return await service.get(history_id)


@router.post("/{history_id}/archive", response_model=HistoryArchiveResponse)
async def archive_history(
    history_id: str, service: HistoryDep, chat: ChatDep
) -> HistoryArchiveResponse:
    if chat.history_is_active(history_id):
        raise AppError(
            "history_active",
            "这个对话仍在打开状态,请先在 /ai 新建对话或关闭它,再归档",
            status_code=409,
        )
    summary: HistorySummary = await service.archive(history_id, archived=True)
    return HistoryArchiveResponse(id=summary.id, archived=True)


@router.post("/{history_id}/unarchive", response_model=HistoryArchiveResponse)
async def unarchive_history(history_id: str, service: HistoryDep) -> HistoryArchiveResponse:
    summary: HistorySummary = await service.archive(history_id, archived=False)
    return HistoryArchiveResponse(id=summary.id, archived=False)
