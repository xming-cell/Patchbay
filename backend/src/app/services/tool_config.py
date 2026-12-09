"""Tool-configuration adapters and the read-only snapshot service (card 019).

Each tool contributes one adapter; adding Codex later means adding an adapter and
registering it in DEFAULT_ADAPTERS — the API and the page stay unchanged.
Nothing in this module writes to a config file or to the CC Switch database.
"""

from __future__ import annotations

import asyncio
import json
import re
import sqlite3
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Literal, Protocol, runtime_checkable

from pydantic import JsonValue

from app.core.errors import AppError
from app.repositories.tool_config_probe import count_providers, read_json_file
from app.schemas.chat import SessionState
from app.schemas.tool_config import (
    ToolConfigSnapshot,
    ToolConfigSource,
    ToolConfigSourceKind,
    ToolConfigSourceState,
    ToolConfigTool,
)
from app.services.cc_switch import resolve_cc_switch_db

if TYPE_CHECKING:
    from app.schemas.history import HistoryListResponse
    from app.services.chat import ChatService
    from app.services.history import HistoryService

MAX_PREVIEW_BYTES = 256 * 1024
MASK_PLACEHOLDER = "••••"
CwdSource = Literal["current", "recent", "none"]

SENSITIVE_KEY = re.compile(
    r"(token|secret|password|passwd|api[_-]?key|auth[_-]?token|access[_-]?key"
    r"|private[_-]?key|credential|machineid|userid)",
    re.IGNORECASE,
)


def _json_bytes(value: JsonValue) -> int:
    """Serialized size in bytes; the viewer pays for what it ships."""

    return len(json.dumps(value, ensure_ascii=False).encode("utf-8"))


def _display_path(path: Path, home: Path) -> str:
    """Abbreviate the home directory so the path column stays short."""

    try:
        relative = path.relative_to(home)
    except ValueError:
        return str(path)
    return str(Path("~") / relative)


def _mask_node(node: JsonValue) -> tuple[JsonValue, bool]:
    """Replace values under secret-looking keys; report whether anything changed."""

    if isinstance(node, dict):
        masked: dict[str, JsonValue] = {}
        changed = False
        for key, value in node.items():
            if SENSITIVE_KEY.search(key):
                masked[key] = MASK_PLACEHOLDER
                changed = True
            else:
                child, child_changed = _mask_node(value)
                masked[key] = child
                changed = changed or child_changed
        return masked, changed
    if isinstance(node, list):
        items: list[JsonValue] = []
        changed = False
        for item in node:
            child, child_changed = _mask_node(item)
            items.append(child)
            changed = changed or child_changed
        return items, changed
    return node, False


def _trim_preview(
    node: JsonValue,
    *,
    budget: int = MAX_PREVIEW_BYTES,
) -> tuple[JsonValue, bool]:
    """Shrink a preview by eliding the biggest top-level values first."""

    if isinstance(node, dict):
        total = _json_bytes(node)
        if total <= budget:
            return node, False
        trimmed = dict(node)
        sizes = sorted(
            ((key, _json_bytes(value)) for key, value in trimmed.items()),
            key=lambda item: item[1],
            reverse=True,
        )
        for key, size in sizes:
            if total <= budget:
                break
            trimmed[key] = f"<已省略 {size} 字节>"
            total = _json_bytes(trimmed)
        return trimmed, True
    total = _json_bytes(node)
    if total <= budget:
        return node, False
    return f"<已省略 {total} 字节>", True


def _fields_count(content: JsonValue) -> int | None:
    if isinstance(content, (dict, list)):
        return len(content)
    return None


@runtime_checkable
class ToolConfigAdapter(Protocol):
    """One tool's set of read-only config sources."""

    tool_id: str
    tool_name: str

    def sources(
        self,
        cwd: Path | None,
        cwd_source: CwdSource,
    ) -> list[ToolConfigSource]: ...


class ClaudeCodeAdapter:
    """Claude Code reads two machine files, one project file and the CC Switch DB."""

    tool_id = "claude-code"
    tool_name = "Claude Code"

    def __init__(self, *, home: Path | None = None) -> None:
        self._home = home if home is not None else Path.home()

    def sources(
        self,
        cwd: Path | None,
        cwd_source: CwdSource,
    ) -> list[ToolConfigSource]:
        home = self._home
        return [
            self._file_source(
                source_id="machine-settings",
                kind=ToolConfigSourceKind.MACHINE,
                path=home / ".claude" / "settings.json",
            ),
            self._file_source(
                source_id="machine-config",
                kind=ToolConfigSourceKind.MACHINE,
                path=home / ".claude.json",
            ),
            self._project_source(cwd, cwd_source),
            self._cc_switch_source(),
        ]

    def _file_source(
        self,
        *,
        source_id: str,
        kind: ToolConfigSourceKind,
        path: Path,
        note: str | None = None,
    ) -> ToolConfigSource:
        read = read_json_file(path)
        content = read.content
        masked_content: JsonValue | None = None
        raw_content: JsonValue | None = None
        masked = False
        truncated = False
        if content is not None and read.state is ToolConfigSourceState.PARSED:
            masked_content, masked = _mask_node(content)
            masked_content, truncated = _trim_preview(masked_content)
            if masked:
                raw_content, raw_truncated = _trim_preview(content)
                truncated = truncated or raw_truncated
        return ToolConfigSource(
            id=source_id,
            kind=kind,
            file_name=path.name,
            path=str(path),
            display_path=_display_path(path, self._home),
            state=read.state,
            fields_count=_fields_count(content) if content is not None else None,
            content=masked_content,
            raw_content=raw_content,
            masked=masked,
            truncated=truncated,
            size_bytes=read.size_bytes,
            error=read.error,
            note=note,
        )

    def _project_source(
        self,
        cwd: Path | None,
        cwd_source: CwdSource,
    ) -> ToolConfigSource:
        if cwd is None:
            return ToolConfigSource(
                id="project-settings",
                kind=ToolConfigSourceKind.PROJECT,
                file_name="settings.json",
                path="",
                display_path="",
                state=ToolConfigSourceState.MISSING,
                note="没有可用的工作目录: 先打开一个对话, 或打开一条历史会话",
            )
        note = f"跟随当前对话 cwd: {cwd}" if cwd_source == "current" else f"最近会话: {cwd}"
        return self._file_source(
            source_id="project-settings",
            kind=ToolConfigSourceKind.PROJECT,
            path=cwd / ".claude" / "settings.json",
            note=note,
        )

    def _cc_switch_source(self) -> ToolConfigSource:
        db_path = resolve_cc_switch_db()
        base = ToolConfigSource(
            id="cc-switch",
            kind=ToolConfigSourceKind.CCSWITCH,
            file_name=db_path.name,
            path=str(db_path),
            display_path=_display_path(db_path, self._home),
            state=ToolConfigSourceState.MISSING,
            readonly=True,
        )
        try:
            providers = count_providers(db_path)
        except FileNotFoundError:
            return base
        except (OSError, sqlite3.Error) as error:
            return base.model_copy(
                update={
                    "state": ToolConfigSourceState.ERROR,
                    "error": f"无法只读读取 CC Switch 数据库: {error}",
                }
            )
        return base.model_copy(
            update={
                "state": ToolConfigSourceState.PARSED,
                "note": f"{providers} 个 Claude provider",
            }
        )


DEFAULT_ADAPTERS: tuple[ToolConfigAdapter, ...] = (ClaudeCodeAdapter(),)


class ToolConfigService:
    """Build the read-only snapshot; cwd resolution lives here, not in the API."""

    def __init__(
        self,
        *,
        chat_service: ChatService | None = None,
        history_service: HistoryService | None = None,
        adapters: Sequence[ToolConfigAdapter] | None = None,
    ) -> None:
        self._chat_service = chat_service
        self._history_service = history_service
        self._adapters: tuple[ToolConfigAdapter, ...] = (
            tuple(adapters) if adapters is not None else DEFAULT_ADAPTERS
        )

    async def snapshot(self) -> ToolConfigSnapshot:
        cwd, cwd_source = await self._resolve_cwd()
        tools = await asyncio.to_thread(self._collect, cwd, cwd_source)
        return ToolConfigSnapshot(
            generated_at=datetime.now(UTC),
            cwd=str(cwd) if cwd is not None else None,
            cwd_source=cwd_source,
            tools=tools,
        )

    def _collect(
        self,
        cwd: Path | None,
        cwd_source: CwdSource,
    ) -> list[ToolConfigTool]:
        return [
            ToolConfigTool(
                id=adapter.tool_id,
                name=adapter.tool_name,
                sources=adapter.sources(cwd, cwd_source),
            )
            for adapter in self._adapters
        ]

    async def _resolve_cwd(self) -> tuple[Path | None, CwdSource]:
        """Active conversation first, then the newest open history item."""

        if self._chat_service is not None:
            for info in reversed(self._chat_service.list_sessions()):
                if info.state is SessionState.OPEN and info.cwd:
                    return Path(info.cwd), "current"
        if self._history_service is not None:
            page: HistoryListResponse | None
            try:
                page = await self._history_service.list(
                    archived=False,
                    limit=1,
                    offset=0,
                )
            except AppError:
                page = None
            if page is not None and page.items and page.items[0].cwd:
                return Path(page.items[0].cwd), "recent"
        return None, "none"
