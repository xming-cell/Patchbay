"""App-owned conversation history in SQLite.

The database is the UI source of truth (ADR-017): conversations are created when a
chat session opens, user messages are written before the turn starts, and the turn's
assistant/tool items are written once the turn ends. A damaged or newer database is
reported as unavailable instead of being silently rebuilt.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Sequence
from functools import partial
from pathlib import Path
from typing import Any
from uuid import uuid4

import anyio

from app.core.errors import AppError
from app.repositories.history import HistoryRepository, now
from app.schemas.chat import (
    AssistantDelta,
    ChatEvent,
    ToolResult,
    ToolUse,
    TurnResult,
)
from app.schemas.history import (
    HistoryDetail,
    HistoryListResponse,
    HistoryMessage,
    HistoryProfileSnapshot,
    HistoryStatus,
    HistorySummary,
)
from app.schemas.profile import EffortLevel, Profile

logger = logging.getLogger(__name__)

MAX_TITLE_LENGTH = 80
HISTORY_UNAVAILABLE = "history_unavailable"


def _title_from(text: str) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) > MAX_TITLE_LENGTH:
        return cleaned[: MAX_TITLE_LENGTH - 1] + "…"
    return cleaned


def _snapshot(
    profile: Profile, model: str | None, effort: EffortLevel | None
) -> HistoryProfileSnapshot:
    return HistoryProfileSnapshot(
        name=profile.name,
        base_url=profile.base_url,
        model=model if model is not None else profile.model_map.main,
        effort=effort if effort is not None else profile.effort,
    )


def _text_content(content: str | list[dict[str, Any]] | None) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    parts: list[str] = []
    for item in content:
        text = item.get("text") if isinstance(item, dict) else None
        if isinstance(text, str):
            parts.append(text)
        else:
            try:
                parts.append(json.dumps(item, ensure_ascii=False))
            except (TypeError, ValueError):
                parts.append(str(item))
    return "\n".join(parts)


def _usage_total(events: Sequence[ChatEvent]) -> dict[str, int]:
    total: dict[str, int] = {}
    for event in events:
        if not isinstance(event, TurnResult):
            continue
        for key, value in event.usage.items():
            if isinstance(value, int):
                total[key] = total.get(key, 0) + value
    return total


def _aggregate(events: Sequence[ChatEvent]) -> list[HistoryMessage]:
    """Fold a turn's stream into replayable messages, preserving tool order."""

    messages: list[HistoryMessage] = []
    buffer = ""
    tool_indexes: dict[str, int] = {}

    def flush() -> None:
        nonlocal buffer
        if buffer:
            messages.append(HistoryMessage(kind="assistant", text=buffer))
            buffer = ""

    for event in events:
        if isinstance(event, AssistantDelta):
            buffer += event.text
        elif isinstance(event, ToolUse):
            flush()
            tool_indexes[event.tool_use_id] = len(messages)
            messages.append(
                HistoryMessage(
                    kind="tool",
                    tool_name=event.name,
                    tool_input=event.input,
                    tool_use_id=event.tool_use_id,
                )
            )
        elif isinstance(event, ToolResult):
            text = _text_content(event.content)
            index = tool_indexes.get(event.tool_use_id)
            if index is None:
                messages.append(
                    HistoryMessage(
                        kind="tool",
                        tool_name="tool",
                        tool_result=text,
                        tool_is_error=event.is_error,
                        tool_use_id=event.tool_use_id,
                    )
                )
            else:
                existing = messages[index]
                messages[index] = existing.model_copy(
                    update={"tool_result": text, "tool_is_error": event.is_error}
                )
    flush()
    return messages


class HistoryService:
    """Map the repository's rows to schemas; one SQLite connection per operation."""

    def __init__(self, database: Path) -> None:
        self.available = True
        self.error: str | None = None
        self._repository = HistoryRepository(database)
        try:
            self._repository.initialize()
        except Exception as exc:
            self.available = False
            self.error = str(exc)
            logger.exception("历史数据库初始化失败")

    def _ensure_available(self) -> None:
        if not self.available:
            raise AppError(
                HISTORY_UNAVAILABLE,
                f"历史数据库不可用,只能查看当前对话: {self.error or '未知错误'}",
                status_code=503,
            )

    async def _run(self, function: Any) -> Any:
        return await anyio.to_thread.run_sync(function)

    @staticmethod
    def _row_summary(row: Any, message_count: int) -> HistorySummary:
        return HistorySummary(
            id=row["id"],
            title=row["title"] or "未命名对话",
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            tool_id=row["tool_id"],
            profile_id=row["profile_id"],
            profile=HistoryProfileSnapshot.model_validate_json(row["profile_snapshot_json"]),
            cwd=row["cwd"],
            status=row["status"],
            archived=row["archived_at"] is not None,
            cli_version=row["cli_version"],
            total_cost_usd=float(row["total_cost_usd"]),
            message_count=message_count,
            resumable=row["cli_session_id"] is not None,
        )

    async def create_conversation(
        self,
        profile: Profile,
        *,
        cwd: str,
        cli_version: str,
        model: str | None,
        effort: EffortLevel | None,
    ) -> str | None:
        if not self.available:
            return None
        identifier = f"hist-{uuid4().hex}"
        snapshot = _snapshot(profile, model, effort)
        try:
            await self._run(
                partial(
                    self._repository.insert_conversation,
                    identifier=identifier,
                    moment=now(),
                    tool_id=profile.tool_id,
                    profile_id=profile.id,
                    snapshot_json=snapshot.model_dump_json(),
                    cwd=cwd,
                    cli_version=cli_version,
                )
            )
        except Exception:
            logger.exception("创建历史对话失败")
            return None
        return identifier

    async def record_user(self, history_id: str, turn_index: int, text: str) -> None:
        self._ensure_available()
        await self._run(
            partial(
                self._repository.insert_user,
                history_id=history_id,
                turn_index=turn_index,
                text=text,
                title=_title_from(text),
                moment=now(),
            )
        )

    async def record_turn(
        self,
        history_id: str,
        turn_index: int,
        events: Sequence[ChatEvent],
        *,
        total_cost_usd: float,
    ) -> None:
        if not self.available:
            return
        messages = _aggregate(events)
        usage = _usage_total(events)
        try:
            raw = await self._run(partial(self._repository.usage_json, history_id))
            existing = json.loads(raw)
            merged = dict(existing) if isinstance(existing, dict) else {}
            for key, value in usage.items():
                previous = merged.get(key)
                merged[key] = (previous if isinstance(previous, int) else 0) + value
            rows = [
                {
                    "kind": message.kind,
                    "text": message.text,
                    "tool_name": message.tool_name,
                    "tool_input_json": (
                        json.dumps(message.tool_input, ensure_ascii=False)
                        if message.tool_input is not None
                        else None
                    ),
                    "tool_result": message.tool_result,
                    "tool_is_error": message.tool_is_error,
                    "tool_use_id": message.tool_use_id,
                }
                for message in messages
            ]
            await self._run(
                partial(
                    self._repository.replace_turn,
                    history_id=history_id,
                    turn_index=turn_index,
                    messages=rows,
                    total_cost_usd=total_cost_usd,
                    usage_json=json.dumps(merged),
                    moment=now(),
                )
            )
        except AppError:
            raise
        except Exception:
            logger.exception("写入历史轮次失败")

    async def set_cli_session_id(self, history_id: str, cli_session_id: str) -> None:
        if not self.available:
            return
        try:
            await self._run(
                partial(self._repository.set_cli_session_id, history_id, cli_session_id)
            )
        except Exception:
            logger.exception("写入 Claude session_id 失败")

    async def mark_active(self, history_id: str) -> None:
        if not self.available:
            return
        await self._run(partial(self._repository.set_status, history_id, "active", now()))

    async def finish(self, history_id: str, status: HistoryStatus) -> None:
        if not self.available:
            return
        try:
            await self._run(partial(self._repository.set_status, history_id, status, now()))
        except Exception:
            logger.exception("更新历史状态失败")

    async def get(self, history_id: str) -> HistoryDetail:
        self._ensure_available()
        row, rows, turn_count = await self._run(partial(self._repository.read_detail, history_id))
        summary = self._row_summary(row, len(rows))
        messages = [
            HistoryMessage(
                kind=item["kind"],
                text=item["text"],
                tool_name=item["tool_name"],
                tool_input=json.loads(item["tool_input_json"]) if item["tool_input_json"] else None,
                tool_result=item["tool_result"],
                tool_is_error=bool(item["tool_is_error"]),
                tool_use_id=item["tool_use_id"],
            )
            for item in rows
        ]
        return HistoryDetail(
            **summary.model_dump(),
            cli_session_id=row["cli_session_id"],
            messages=messages,
            turn_count=turn_count,
        )

    async def list(self, *, archived: bool, limit: int, offset: int) -> HistoryListResponse:
        self._ensure_available()
        rows, total = await self._run(
            partial(
                self._repository.list_rows,
                archived=archived,
                limit=limit,
                offset=offset,
            )
        )
        items = [self._row_summary(row, int(row["message_count"])) for row in rows]
        return HistoryListResponse(items=items, total=total, limit=limit, offset=offset)

    async def archive(self, history_id: str, *, archived: bool) -> HistorySummary:
        self._ensure_available()
        await self._run(
            partial(
                self._repository.set_archived,
                history_id,
                now() if archived else None,
            )
        )
        detail = await self.get(history_id)
        payload = detail.model_dump(exclude={"messages", "turn_count", "cli_session_id"})
        return HistorySummary(**payload)
