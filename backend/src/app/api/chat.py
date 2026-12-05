"""SSE HTTP surface for chat sessions (008).

The route layer only validates and forwards: request bodies are Pydantic models,
the service owns state and event sequencing, and every turn is pushed as
`data: <json>\n\n` frames until `turn_end`. A turn stream is only opened after
`send` accepts the prompt, so `chat_closed`/`chat_busy` still cross the boundary
as ordinary 409 responses instead of a half-open event stream.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from typing import Annotated, cast

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import StreamingResponse

from app.core.local_auth import require_local_token
from app.schemas.chat import (
    ChatSessionInfo,
    ChatTurnRequest,
    InterruptResponse,
    OpenChatSessionRequest,
    SessionClosed,
    TurnEnd,
)
from app.services.chat import ChatService, ChatTurn

logger = logging.getLogger(__name__)

SSE_HEADERS = {"cache-control": "no-cache", "x-accel-buffering": "no"}

router = APIRouter(
    prefix="/api/chat",
    tags=["chat"],
    dependencies=[Depends(require_local_token)],
)


def get_chat_service(request: Request) -> ChatService:
    service = getattr(request.app.state, "chat_service", None)
    if service is None:
        raise RuntimeError("chat service 尚未初始化")
    return cast(ChatService, service)


ServiceDep = Annotated[ChatService, Depends(get_chat_service)]


@router.get("/sessions", response_model=list[ChatSessionInfo])
async def list_sessions(service: ServiceDep) -> list[ChatSessionInfo]:
    return service.list_sessions()


@router.post(
    "/sessions",
    response_model=ChatSessionInfo,
    status_code=status.HTTP_201_CREATED,
)
async def open_session(
    payload: OpenChatSessionRequest,
    service: ServiceDep,
) -> ChatSessionInfo:
    if payload.history_id is not None:
        return await service.open_history(payload.history_id)
    if payload.profile_id is None or payload.cwd is None:
        # The request model already enforces this pair; this keeps the service
        # signature honest for type checkers.
        raise ValueError("新建会话缺少 profile_id 或 cwd")
    return await service.open(
        payload.profile_id,
        payload.cwd,
        payload.cli_session_id,
        model=payload.model,
        effort=payload.effort,
    )


@router.get("/sessions/{session_id}", response_model=ChatSessionInfo)
async def get_session(session_id: str, service: ServiceDep) -> ChatSessionInfo:
    return service.session_info(session_id)


@router.delete("/sessions/{session_id}", response_model=SessionClosed)
async def close_session(session_id: str, service: ServiceDep) -> SessionClosed:
    return await service.close(session_id, reason="closed")


@router.post("/sessions/{session_id}/turns", response_model=None)
async def create_turn(
    session_id: str,
    payload: ChatTurnRequest,
    service: ServiceDep,
) -> StreamingResponse:
    turn = await service.send(session_id, payload.text)
    return StreamingResponse(
        _stream_turn(service, session_id, turn),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )


async def _stream_turn(
    service: ChatService,
    session_id: str,
    turn: ChatTurn,
) -> AsyncIterator[str]:
    ended = False
    try:
        async for event in turn:
            if isinstance(event, TurnEnd):
                ended = True
            yield f"data: {event.model_dump_json()}\n\n"
    except asyncio.CancelledError:
        # A consumer that leaves after the terminal frame has already received
        # the whole turn; the session stays open for the next turn.
        if not ended:
            try:
                await asyncio.shield(service.close(session_id, reason="disconnected"))
            except BaseException:
                logger.warning("SSE 消费端断开后关闭会话失败: %s", session_id)
        raise


@router.post(
    "/sessions/{session_id}/interrupt",
    response_model=InterruptResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def interrupt_turn(session_id: str, service: ServiceDep) -> InterruptResponse:
    interrupted = await service.interrupt(session_id)
    return InterruptResponse(interrupted=interrupted)
