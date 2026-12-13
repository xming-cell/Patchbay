"""Test doubles shared by the environment, chat service and chat API tests."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from claude_agent_sdk import (
    ClaudeAgentOptions,
    ResultMessage,
    StreamEvent,
    SystemMessage,
    Transport,
)

from app.core.errors import AppError
from app.core.paths import AppPaths
from app.repositories.windows_env import RawEnvVar
from app.schemas.env import EnvScopeName
from app.schemas.profile import AuthKind, EffortLevel, ModelMap, Profile
from app.services.chat import ChatClient, ChatService
from app.services.history import HistoryService
from app.services.registry import RegistryService
from app.services.resolver import ResolverService


@dataclass
class FakeEnvSource:
    scopes: dict[EnvScopeName, list[RawEnvVar]] = field(default_factory=dict)
    supported: bool = True
    read_error: OSError | None = None
    editor_error: OSError | None = None
    open_path_error: OSError | None = None
    editor_calls: int = 0
    opened_paths: list[str] = field(default_factory=list)

    def read(self, scope: EnvScopeName) -> list[RawEnvVar]:
        if self.read_error is not None:
            raise self.read_error
        return list(self.scopes.get(scope, []))

    def open_editor(self) -> None:
        self.editor_calls += 1
        if self.editor_error is not None:
            raise self.editor_error

    def open_path(self, path: str) -> None:
        self.opened_paths.append(path)
        if self.open_path_error is not None:
            raise self.open_path_error


def make_profile(
    profile_id: str = "p1",
    *,
    auth_kind: AuthKind = AuthKind.NONE,
    model_map: ModelMap | None = None,
    effort: EffortLevel | None = None,
) -> Profile:
    now = datetime.now(UTC)
    return Profile(
        id=profile_id,
        name="测试 Profile",
        base_url="https://api.example.com",
        auth_kind=auth_kind,
        model_map=model_map if model_map is not None else ModelMap(main="claude-test"),
        effort=effort,
        extra_env={},
        created_at=now,
        updated_at=now,
    )


class FakeRegistry:
    """Only the read path ChatService uses."""

    def __init__(self, profile: Profile) -> None:
        self.profile = profile

    def get_profile(self, profile_id: str) -> Profile:
        if profile_id != self.profile.id:
            raise AppError("profile_not_found", f"Profile 不存在: {profile_id}", status_code=404)
        return self.profile


class FakeClient:
    """Scripted SDK client: one list of messages per turn."""

    def __init__(self, turns: list[list[object]]) -> None:
        self.turns = [list(turn) for turn in turns]
        self.connect_calls = 0
        self.disconnect_calls = 0
        self.interrupt_calls = 0
        self.queries: list[str] = []
        self.options: ClaudeAgentOptions | None = None

    async def connect(self) -> None:
        self.connect_calls += 1

    async def query(self, prompt: str, session_id: str = "default") -> None:
        del session_id
        self.queries.append(prompt)

    async def receive_response(self) -> AsyncIterator[object]:
        messages = self.turns.pop(0)
        for message in messages:
            yield message

    async def interrupt(self) -> None:
        self.interrupt_calls += 1

    async def disconnect(self) -> None:
        self.disconnect_calls += 1


class BlockingClient(FakeClient):
    """First turn blocks until it is interrupted, disconnected or released."""

    def __init__(self, turns: list[list[object]]) -> None:
        super().__init__(turns)
        self.entered = asyncio.Event()
        self.release = asyncio.Event()

    async def receive_response(self) -> AsyncIterator[object]:
        self.entered.set()
        await self.release.wait()
        messages = self.turns.pop(0)
        for message in messages:
            yield message

    async def interrupt(self) -> None:
        self.interrupt_calls += 1
        self.release.set()

    async def disconnect(self) -> None:
        self.disconnect_calls += 1
        self.release.set()


@dataclass
class ChatScene:
    service: ChatService
    records: list[FakeClient]
    work: Path
    paths: AppPaths
    profile: Profile
    history: HistoryService | None = None


def scripted_chat(
    tmp_path: Path,
    *,
    turns: list[list[object]],
    auth_kind: AuthKind = AuthKind.NONE,
    model_map: ModelMap | None = None,
    effort: EffortLevel | None = None,
    client_cls: type[FakeClient] = FakeClient,
    max_open_sessions: int = 3,
    idle_timeout_seconds: float = 600.0,
    sweep_interval_seconds: float = 30.0,
    with_history: bool = False,
) -> ChatScene:
    work = tmp_path / "work"
    work.mkdir(exist_ok=True)
    paths = AppPaths(tmp_path / "patchbay")
    profile = make_profile(auth_kind=auth_kind, model_map=model_map, effort=effort)
    records: list[FakeClient] = []

    def factory(options: ClaudeAgentOptions, transport: Transport) -> ChatClient:
        del transport
        client = client_cls(turns)
        client.options = options
        records.append(client)
        return client

    history = HistoryService(paths.history_db_file) if with_history else None
    service = ChatService(
        paths,
        cast(RegistryService, FakeRegistry(profile)),
        ResolverService(paths),
        factory,
        history=history,
        max_open_sessions=max_open_sessions,
        idle_timeout_seconds=idle_timeout_seconds,
        sweep_interval_seconds=sweep_interval_seconds,
    )
    return ChatScene(
        service=service,
        records=records,
        work=work,
        paths=paths,
        profile=profile,
        history=history,
    )


def init_message(session_id: str = "sess-1") -> SystemMessage:
    return SystemMessage(
        subtype="init",
        data={
            "session_id": session_id,
            "model": "claude-test",
            "cwd": "C:/work",
            "tools": ["Read", "Write"],
            "permissionMode": "bypassPermissions",
        },
    )


def delta_message(text: str, session_id: str = "sess-1") -> StreamEvent:
    return StreamEvent(
        uuid="u1",
        session_id=session_id,
        event={
            "type": "content_block_delta",
            "index": 0,
            "delta": {"type": "text_delta", "text": text},
        },
    )


def result_message(
    *,
    session_id: str | None = "sess-1",
    cost: float | None = 0.02,
    num_turns: int = 1,
    usage: dict[str, object] | None = None,
    is_error: bool = False,
    subtype: str = "success",
) -> ResultMessage:
    return ResultMessage(
        subtype=subtype,
        duration_ms=120,
        duration_api_ms=90,
        is_error=is_error,
        num_turns=num_turns,
        session_id=session_id,
        total_cost_usd=cost,
        usage=usage if usage is not None else {"input_tokens": 3, "output_tokens": 5},
        result="done",
    )
