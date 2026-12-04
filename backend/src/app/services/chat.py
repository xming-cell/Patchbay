"""One resident Claude SDK client per chat session.

The service owns the session table: open validates the Profile/cwd without
spawning, then connect installs the process guard through the custom transport.
The SDK only emits the CLI `init` frame after the first query, so `open`
returns with `cli_session_id=None` and the first turn captures it. Turns are
serialized by a per-session lock; `send` fails fast with `chat_busy` instead
of queueing.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Callable
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol, cast
from uuid import uuid4

import anyio
from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient, Transport

from app.core.errors import AppError
from app.core.paths import AppPaths
from app.schemas.chat import (
    ChatError,
    ChatEvent,
    ChatSessionInfo,
    SessionClosed,
    SessionState,
)
from app.schemas.profile import Profile
from app.services.chat_events import Normalized, normalize
from app.services.chat_guard import GuardPolicy, build_hook_matcher
from app.services.chat_process import (
    GuardedSubprocessTransport,
    ProcessGuard,
    ProcessGuardError,
    idle_prompt,
)
from app.services.registry import RegistryService
from app.services.resolver import ResolverService

logger = logging.getLogger(__name__)


class ChatClient(Protocol):
    """The subset of `ClaudeSDKClient` the service depends on."""

    async def connect(self) -> None: ...

    async def query(self, prompt: str, session_id: str = "default") -> None: ...

    def receive_response(self) -> AsyncIterator[object]: ...

    async def disconnect(self) -> None: ...


ClientFactory = Callable[[ClaudeAgentOptions, Transport], ChatClient]


def _default_client_factory(options: ClaudeAgentOptions, transport: Transport) -> ChatClient:
    return ClaudeSDKClient(options=options, transport=transport)


def _resolve_cwd(cwd: str) -> Path:
    path = Path(cwd).expanduser()
    if not path.is_dir():
        raise AppError(
            "chat_cwd_invalid",
            f"工作目录不存在或不是目录: {cwd}",
            status_code=400,
        )
    return path.resolve()


@dataclass
class ChatSession:
    """Mutable server-side state for one open session."""

    session_id: str
    profile_id: str
    cwd: Path
    client: ChatClient
    guard: GuardPolicy
    state: SessionState = SessionState.OPEN
    cli_session_id: str | None = None
    total_cost_usd: float = 0.0
    seq: int = 0
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    closed_event: SessionClosed | None = None

    def info(self) -> ChatSessionInfo:
        return ChatSessionInfo(
            session_id=self.session_id,
            profile_id=self.profile_id,
            cwd=str(self.cwd),
            state=self.state,
            cli_session_id=self.cli_session_id,
            total_cost_usd=self.total_cost_usd,
        )


class ChatTurn:
    """One `send` result; iterate it to consume the turn's events."""

    def __init__(self, session: ChatSession) -> None:
        self._session = session

    def __aiter__(self) -> AsyncIterator[ChatEvent]:
        return self._iterate()

    async def _iterate(self) -> AsyncIterator[ChatEvent]:
        session = self._session
        try:
            if session.state is SessionState.CLOSED:
                return
            finished = False
            async for raw in session.client.receive_response():
                if session.state is SessionState.CLOSED:
                    return
                batch = normalize(raw)
                self._validate_session(session, batch)
                for event in batch.events:
                    yield self._stamp(session, event)
                if batch.total_cost_usd is not None:
                    session.total_cost_usd += float(batch.total_cost_usd)
                if batch.turn_finished:
                    finished = True
                    break
            if not finished and session.state is SessionState.OPEN:
                yield self._stamp(
                    session,
                    ChatError(
                        code="chat_result_missing",
                        message="Claude 响应流在 result 之前结束",
                    ),
                )
        finally:
            if session.lock.locked():
                session.lock.release()

    @staticmethod
    def _validate_session(session: ChatSession, batch: Normalized) -> None:
        if batch.turn_finished and batch.session_id is None:
            raise AppError(
                "chat_session_mismatch",
                "Claude result 没有返回 session_id",
                status_code=502,
            )
        if batch.session_id is None:
            return
        if session.cli_session_id is None:
            session.cli_session_id = batch.session_id
            return
        if batch.session_id != session.cli_session_id:
            raise AppError(
                "chat_session_mismatch",
                (
                    f"Claude session_id 不一致: 期望 {session.cli_session_id}, "
                    f"实际 {batch.session_id}"
                ),
                status_code=502,
            )

    @staticmethod
    def _stamp(session: ChatSession, event: ChatEvent) -> ChatEvent:
        session.seq += 1
        return cast(ChatEvent, event.model_copy(update={"seq": session.seq}))


class ChatService:
    """Open, drive and close resident SDK sessions."""

    def __init__(
        self,
        paths: AppPaths,
        registry: RegistryService,
        resolver: ResolverService,
        client_factory: ClientFactory | None = None,
    ) -> None:
        self._paths = paths
        self._registry = registry
        self._resolver = resolver
        self._client_factory = (
            client_factory if client_factory is not None else _default_client_factory
        )
        self._sessions: dict[str, ChatSession] = {}

    async def open(self, profile_id: str, cwd: str) -> ChatSessionInfo:
        profile = self._registry.get_profile(profile_id)
        cwd_path = await anyio.to_thread.run_sync(_resolve_cwd, cwd)
        environment = self._resolver.build_environment(profile)
        guard = GuardPolicy.from_paths(self._paths, cwd=cwd_path)
        options = self._build_options(profile, cwd_path, environment, guard)
        process_guard = ProcessGuard()
        transport = GuardedSubprocessTransport(idle_prompt(), options, process_guard)
        client = self._client_factory(options, transport)
        session = ChatSession(
            session_id=f"chat-{uuid4().hex}",
            profile_id=profile_id,
            cwd=cwd_path,
            client=client,
            guard=guard,
        )
        try:
            try:
                await client.connect()
            except ProcessGuardError as exc:
                raise AppError(
                    "chat_process_guard_failed",
                    f"进程保护未安装: {exc}",
                    status_code=502,
                ) from exc
            except Exception as exc:
                raise AppError(
                    "chat_open_failed",
                    f"Claude SDK 连接失败: {exc}",
                    status_code=502,
                ) from exc
        except BaseException:
            session.state = SessionState.CLOSED
            with suppress(Exception):
                await client.disconnect()
            with suppress(Exception):
                process_guard.close()
            raise
        self._sessions[session.session_id] = session
        return session.info()

    async def send(self, session_id: str, text: str) -> ChatTurn:
        session = self._require(session_id)
        if session.state is SessionState.CLOSED:
            raise AppError("chat_closed", "会话已关闭,不能继续发送", status_code=409)
        if session.lock.locked():
            raise AppError("chat_busy", "上一轮仍在进行,请等待或中断", status_code=409)
        await session.lock.acquire()
        if session.state is SessionState.CLOSED:
            session.lock.release()
            raise AppError("chat_closed", "会话已关闭,不能继续发送", status_code=409)
        try:
            await session.client.query(text)
        except BaseException:
            session.lock.release()
            raise
        return ChatTurn(session)

    async def close(self, session_id: str, reason: str = "closed") -> SessionClosed:
        session = self._require(session_id)
        if session.closed_event is not None:
            return session.closed_event
        session.state = SessionState.CLOSED
        with suppress(Exception):
            await session.client.disconnect()
        event = ChatTurn._stamp(session, SessionClosed(reason=reason))
        session.closed_event = cast(SessionClosed, event)
        return session.closed_event

    async def close_all(self, reason: str = "shutdown") -> None:
        for session_id in list(self._sessions):
            try:
                await self.close(session_id, reason=reason)
            except Exception:
                logger.exception("关闭会话 %s 失败", session_id)
        self._sessions.clear()

    def session_info(self, session_id: str) -> ChatSessionInfo:
        return self._require(session_id).info()

    def _require(self, session_id: str) -> ChatSession:
        session = self._sessions.get(session_id)
        if session is None:
            raise AppError("chat_session_not_found", f"会话不存在: {session_id}", status_code=404)
        return session

    @staticmethod
    def _build_options(
        profile: Profile,
        cwd: Path,
        environment: dict[str, str],
        guard: GuardPolicy,
    ) -> ClaudeAgentOptions:
        del profile  # the Profile is already resolved into environment
        return ClaudeAgentOptions(
            cwd=str(cwd),
            env=environment,
            hooks={"PreToolUse": [build_hook_matcher(guard)]},
            include_partial_messages=True,
            permission_mode="bypassPermissions",
            setting_sources=["user"],
            strict_mcp_config=True,
            disallowed_tools=list(guard.disallowed_tools),
        )
