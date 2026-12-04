"""Resident Claude SDK sessions behind one chat service.

The service owns the session table: `open` validates the Profile/cwd without
spawning, then connect installs the process guard through the custom transport.
The SDK only emits the CLI `init` frame after the first query, so a fresh
session starts with `cli_session_id=None` and the first turn captures it; an
explicit `cli_session_id` is known up front and handed to the SDK as `resume`.

008 adds the turn contract used by SSE clients: every turn ends with exactly one
`turn_end`; interrupts are cooperative and finalize as `interrupted`; idle
sessions drop their client but keep their record so the next send resumes the
CLI session; at most `MAX_OPEN_SESSIONS` sessions may be open at once.
"""

from __future__ import annotations

import asyncio
import logging
import time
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
    TurnEnd,
    TurnResult,
)
from app.schemas.profile import EffortLevel, Profile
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

MAX_OPEN_SESSIONS = 3
DEFAULT_IDLE_TIMEOUT_SECONDS = 600.0
DEFAULT_SWEEP_INTERVAL_SECONDS = 30.0


class ChatClient(Protocol):
    """The subset of `ClaudeSDKClient` the service depends on."""

    async def connect(self) -> None: ...

    async def query(self, prompt: str, session_id: str = "default") -> None: ...

    def receive_response(self) -> AsyncIterator[object]: ...

    async def interrupt(self) -> None: ...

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
    """Mutable server-side state for one chat session."""

    session_id: str
    profile_id: str
    cwd: Path
    client: ChatClient
    guard: GuardPolicy
    state: SessionState = SessionState.OPEN
    cli_session_id: str | None = None
    total_cost_usd: float = 0.0
    model: str | None = None
    effort: EffortLevel | None = None
    seq: int = 0
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    closed_event: SessionClosed | None = None
    interrupted: bool = False
    connected: bool = True
    last_activity: float = field(default_factory=time.monotonic)

    def info(self) -> ChatSessionInfo:
        return ChatSessionInfo(
            session_id=self.session_id,
            profile_id=self.profile_id,
            cwd=str(self.cwd),
            state=self.state,
            cli_session_id=self.cli_session_id,
            total_cost_usd=self.total_cost_usd,
            model=self.model,
            effort=self.effort,
        )


class ChatTurn:
    """One `send` result; iterate it to consume the turn's events.

    The iterator owns the per-session lock and always releases it when it ends,
    including when the consumer cancels or abandons the stream. An abandoned
    consumer closes the session: nobody is left to receive the remaining events.
    """

    def __init__(self, session: ChatSession, service: ChatService) -> None:
        self._session = session
        self._service = service

    def __aiter__(self) -> AsyncIterator[ChatEvent]:
        return self._iterate()

    async def _iterate(self) -> AsyncIterator[ChatEvent]:
        session = self._session
        abandoned = False
        finished = False
        end_sent = False
        saw_result = False
        result_error = False
        try:
            if session.state is SessionState.CLOSED:
                return
            async for raw in session.client.receive_response():
                if session.state is SessionState.CLOSED:
                    break
                batch = normalize(raw)
                self._validate_session(session, batch)
                for event in batch.events:
                    if isinstance(event, TurnResult):
                        saw_result = True
                        result_error = event.is_error
                    yield self._stamp(session, event)
                if batch.total_cost_usd is not None:
                    session.total_cost_usd += float(batch.total_cost_usd)
                if batch.turn_finished:
                    finished = True
                    break
            if finished:
                end_sent = True
                yield self._stamp(
                    session, TurnEnd(reason=self._reason(session, saw_result, result_error))
                )
            elif self._interrupted(session):
                yield self._stamp(session, self._synthetic_result(session))
                end_sent = True
                yield self._stamp(session, TurnEnd(reason="interrupted"))
            else:
                yield self._stamp(
                    session,
                    ChatError(
                        code="chat_result_missing",
                        message="Claude 响应流在 result 之前结束",
                    ),
                )
                end_sent = True
                yield self._stamp(session, TurnEnd(reason="failed"))
        except AppError as exc:
            if self._interrupted(session):
                yield self._stamp(session, self._synthetic_result(session))
                end_sent = True
                yield self._stamp(session, TurnEnd(reason="interrupted"))
            else:
                yield self._stamp(session, ChatError(code=exc.code, message=exc.message))
                end_sent = True
                yield self._stamp(session, TurnEnd(reason="failed"))
        except (asyncio.CancelledError, GeneratorExit):
            abandoned = True
            raise
        except Exception:
            logger.exception("会话 %s 的轮内异常", session.session_id)
            if self._interrupted(session):
                yield self._stamp(session, self._synthetic_result(session))
                end_sent = True
                yield self._stamp(session, TurnEnd(reason="interrupted"))
            else:
                yield self._stamp(
                    session,
                    ChatError(code="chat_internal", message="会话处理失败,请查看后端日志"),
                )
                end_sent = True
                yield self._stamp(session, TurnEnd(reason="failed"))
        finally:
            session.last_activity = time.monotonic()
            session.interrupted = False
            if session.lock.locked():
                session.lock.release()
            if abandoned and not end_sent:
                with suppress(Exception):
                    await asyncio.shield(
                        self._service.close(session.session_id, reason="disconnected")
                    )

    @staticmethod
    def _reason(session: ChatSession, saw_result: bool, result_error: bool) -> str:
        if session.interrupted or session.state is SessionState.CLOSED:
            return "interrupted"
        if saw_result and not result_error:
            return "completed"
        return "failed"

    @staticmethod
    def _interrupted(session: ChatSession) -> bool:
        return session.interrupted or session.state is not SessionState.OPEN

    @staticmethod
    def _synthetic_result(session: ChatSession) -> TurnResult:
        return TurnResult(
            subtype="error_during_execution",
            is_error=True,
            num_turns=0,
            duration_ms=0,
            usage={},
            result_text=None,
            session_id=session.cli_session_id,
        )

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
    """Open, drive, recycle and close resident SDK sessions."""

    def __init__(
        self,
        paths: AppPaths,
        registry: RegistryService,
        resolver: ResolverService,
        client_factory: ClientFactory | None = None,
        *,
        max_open_sessions: int = MAX_OPEN_SESSIONS,
        idle_timeout_seconds: float = DEFAULT_IDLE_TIMEOUT_SECONDS,
        sweep_interval_seconds: float = DEFAULT_SWEEP_INTERVAL_SECONDS,
    ) -> None:
        self._paths = paths
        self._registry = registry
        self._resolver = resolver
        self._client_factory = (
            client_factory if client_factory is not None else _default_client_factory
        )
        self._sessions: dict[str, ChatSession] = {}
        self._pending_opens = 0
        self._max_open_sessions = max_open_sessions
        self._idle_timeout_seconds = idle_timeout_seconds
        self._sweep_interval_seconds = sweep_interval_seconds
        self._reaper_task: asyncio.Task[None] | None = None

    @property
    def reaper_running(self) -> bool:
        task = self._reaper_task
        return task is not None and not task.done()

    async def open(
        self,
        profile_id: str,
        cwd: str,
        cli_session_id: str | None = None,
        *,
        model: str | None = None,
        effort: EffortLevel | None = None,
    ) -> ChatSessionInfo:
        if self._open_count() >= self._max_open_sessions:
            raise AppError(
                "chat_capacity",
                f"同时打开的会话最多 {self._max_open_sessions} 个,请先关闭一个",
                status_code=429,
            )
        self._pending_opens += 1
        try:
            profile = self._registry.get_profile(profile_id)
            if model is not None:
                known_models = {
                    value
                    for value in profile.model_map.model_dump().values()
                    if isinstance(value, str) and value
                }
                if model not in known_models:
                    raise AppError(
                        "chat_model_invalid",
                        f"模型不在 Profile {profile.name} 的模型列表中: {model}",
                        status_code=400,
                    )
            cwd_path = await anyio.to_thread.run_sync(_resolve_cwd, cwd)
            session = await self._spawn(
                profile,
                cwd_path,
                cli_session_id,
                model=model,
                effort=effort,
            )
            self._sessions[session.session_id] = session
            return session.info()
        finally:
            self._pending_opens -= 1

    async def send(self, session_id: str, text: str) -> ChatTurn:
        session = self._require(session_id)
        if session.state is SessionState.CLOSED:
            raise AppError("chat_closed", "会话已关闭,不能继续发送", status_code=409)
        if session.lock.locked():
            raise AppError("chat_busy", "上一轮仍在进行,请等待或中断", status_code=409)
        await session.lock.acquire()
        handed_off = False
        try:
            if session.state is SessionState.CLOSED:
                raise AppError("chat_closed", "会话已关闭,不能继续发送", status_code=409)
            if session.state is SessionState.IDLE:
                await self._reconnect(session)
            session.interrupted = False
            session.last_activity = time.monotonic()
            await session.client.query(text)
            handed_off = True
            return ChatTurn(session, self)
        finally:
            if not handed_off and session.lock.locked():
                session.lock.release()

    async def interrupt(self, session_id: str) -> bool:
        """Ask the running turn to stop; False when the session is not busy."""
        session = self._require(session_id)
        if session.state is SessionState.CLOSED:
            raise AppError("chat_closed", "会话已关闭,不能中断", status_code=409)
        if not session.lock.locked():
            return False
        if session.interrupted:
            return True
        session.interrupted = True
        session.last_activity = time.monotonic()
        try:
            await session.client.interrupt()
        except Exception:
            logger.exception("中断会话 %s 失败", session.session_id)
        return True

    async def close(self, session_id: str, reason: str = "closed") -> SessionClosed:
        session = self._require(session_id)
        if session.closed_event is not None:
            return session.closed_event
        session.state = SessionState.CLOSED
        event = cast(SessionClosed, ChatTurn._stamp(session, SessionClosed(reason=reason)))
        session.closed_event = event
        await self._disconnect(session)
        return event

    async def close_all(self, reason: str = "shutdown") -> None:
        await self._stop_reaper()
        for session_id in list(self._sessions):
            try:
                await self.close(session_id, reason=reason)
            except Exception:
                logger.exception("关闭会话 %s 失败", session_id)
        self._sessions.clear()

    def session_info(self, session_id: str) -> ChatSessionInfo:
        return self._require(session_id).info()

    def list_sessions(self) -> list[ChatSessionInfo]:
        return [session.info() for session in self._sessions.values()]

    def start_reaper(self) -> None:
        """Start the periodic idle sweep; the lifespan owns this task."""
        if self.reaper_running:
            return
        self._reaper_task = asyncio.create_task(
            self._sweep_forever(self._sweep_interval_seconds),
            name="chat-idle-reaper",
        )

    async def sweep_idle(self, now: float | None = None) -> None:
        """Retire idle sessions once; exposed so tests can pin the clock."""
        moment = time.monotonic() if now is None else now
        for session in list(self._sessions.values()):
            if session.state is not SessionState.OPEN or session.lock.locked():
                continue
            if moment - session.last_activity < self._idle_timeout_seconds:
                continue
            if session.cli_session_id is None:
                await self.close(session.session_id, reason="idle")
            else:
                await self._retire(session)

    def _open_count(self) -> int:
        open_sessions = sum(
            1 for session in self._sessions.values() if session.state is SessionState.OPEN
        )
        return self._pending_opens + open_sessions

    async def _sweep_forever(self, interval: float) -> None:
        while True:
            await asyncio.sleep(interval)
            try:
                await self.sweep_idle()
            except Exception:
                logger.exception("空闲会话回收失败")

    async def _stop_reaper(self) -> None:
        task = self._reaper_task
        self._reaper_task = None
        if task is None:
            return
        task.cancel()
        try:
            await task
        except (asyncio.CancelledError, Exception):
            logger.debug("空闲回收任务已结束")

    async def _retire(self, session: ChatSession) -> None:
        session.state = SessionState.IDLE
        await self._disconnect(session)

    async def _reconnect(self, session: ChatSession) -> None:
        if session.cli_session_id is None:
            raise AppError(
                "chat_resume_failed", "会话没有可恢复的 Claude session_id", status_code=409
            )
        try:
            profile = self._registry.get_profile(session.profile_id)
            environment = self._resolver.build_environment(
                profile,
                model=session.model,
                effort=session.effort,
            )
            guard = GuardPolicy.from_paths(self._paths, cwd=session.cwd)
            options = self._build_options(
                profile,
                session.cwd,
                environment,
                guard,
                resume=session.cli_session_id,
            )
            process_guard = ProcessGuard()
            transport = GuardedSubprocessTransport(idle_prompt(), options, process_guard)
            client = self._client_factory(options, transport)
        except Exception as exc:
            raise AppError(
                "chat_resume_failed",
                f"恢复 Claude 会话失败: {exc}",
                status_code=409,
            ) from exc
        try:
            await client.connect()
        except Exception as exc:
            with suppress(Exception):
                await client.disconnect()
            with suppress(Exception):
                process_guard.close()
            raise AppError(
                "chat_resume_failed",
                f"恢复 Claude 会话失败: {exc}",
                status_code=409,
            ) from exc
        session.client = client
        session.guard = guard
        session.connected = True
        session.state = SessionState.OPEN

    async def _spawn(
        self,
        profile: Profile,
        cwd: Path,
        cli_session_id: str | None,
        *,
        model: str | None = None,
        effort: EffortLevel | None = None,
    ) -> ChatSession:
        environment = self._resolver.build_environment(profile, model=model, effort=effort)
        effective_model = model if model is not None else profile.model_map.main
        effective_effort = effort if effort is not None else profile.effort
        guard = GuardPolicy.from_paths(self._paths, cwd=cwd)
        options = self._build_options(profile, cwd, environment, guard, resume=cli_session_id)
        process_guard = ProcessGuard()
        transport = GuardedSubprocessTransport(idle_prompt(), options, process_guard)
        client = self._client_factory(options, transport)
        session = ChatSession(
            session_id=f"chat-{uuid4().hex}",
            profile_id=profile.id,
            cwd=cwd,
            client=client,
            guard=guard,
            cli_session_id=cli_session_id,
            model=effective_model,
            effort=effective_effort,
        )
        try:
            await self._connect(client, resuming=cli_session_id is not None)
        except BaseException:
            session.state = SessionState.CLOSED
            session.connected = False
            with suppress(Exception):
                await client.disconnect()
            with suppress(Exception):
                process_guard.close()
            raise
        return session

    @staticmethod
    async def _connect(client: ChatClient, *, resuming: bool) -> None:
        try:
            await client.connect()
        except ProcessGuardError as exc:
            if resuming:
                raise AppError(
                    "chat_resume_failed",
                    f"恢复 Claude 会话失败: {exc}",
                    status_code=409,
                ) from exc
            raise AppError(
                "chat_process_guard_failed",
                f"进程保护未安装: {exc}",
                status_code=502,
            ) from exc
        except Exception as exc:
            if resuming:
                raise AppError(
                    "chat_resume_failed",
                    f"恢复 Claude 会话失败: {exc}",
                    status_code=409,
                ) from exc
            raise AppError(
                "chat_open_failed",
                f"Claude SDK 连接失败: {exc}",
                status_code=502,
            ) from exc

    @staticmethod
    async def _disconnect(session: ChatSession) -> None:
        if not session.connected:
            return
        session.connected = False
        try:
            await session.client.disconnect()
        except Exception:
            logger.exception("断开会话 %s 的 SDK client 失败", session.session_id)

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
        *,
        resume: str | None = None,
    ) -> ClaudeAgentOptions:
        del profile  # the Profile is already resolved into environment
        return ClaudeAgentOptions(
            cwd=str(cwd),
            env=environment,
            hooks={"PreToolUse": [build_hook_matcher(guard)]},
            include_partial_messages=True,
            permission_mode="bypassPermissions",
            resume=resume,
            setting_sources=["user"],
            strict_mcp_config=True,
            disallowed_tools=list(guard.disallowed_tools),
        )
