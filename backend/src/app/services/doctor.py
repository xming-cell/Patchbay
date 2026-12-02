"""The Doctor: end-to-end probes for one Profile.

One conversation exercises dialogue, streaming deltas, tool use, long context and
the write-protection hook. The run is bounded in wall time and model requests;
failures are translated into plain-language codes so the UI never shows a stack
trace.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import threading
import uuid
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path
from typing import Protocol, cast

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    HookContext,
    HookInput,
    HookJSONOutput,
    HookMatcher,
    PreToolUseHookSpecificOutput,
    ResultMessage,
    StreamEvent,
    TextBlock,
    ToolUseBlock,
)
from claude_agent_sdk.types import SyncHookJSONOutput

from app.core.config import settings
from app.core.errors import AppError
from app.core.paths import AppPaths
from app.schemas.profile import (
    DoctorCheck,
    DoctorCheckStatus,
    DoctorProbeInfo,
    DoctorProbesResponse,
    DoctorReport,
    ErrorInfo,
    Profile,
)
from app.services.registry import RegistryService
from app.services.resolver import ResolverService

logger = logging.getLogger(__name__)

DOCTOR_BUSY = "doctor_busy"
DOCTOR_TIMEOUT = "doctor_timeout"
DOCTOR_BUDGET_EXCEEDED = "doctor_budget_exceeded"
DOCTOR_SDK_UNAVAILABLE = "doctor_sdk_unavailable"
DOCTOR_FAILED = "doctor_failed"
BAD_REQUEST = "bad_request"
UNAUTHORIZED = "unauthorized"
NO_CREDENTIALS = "no_credentials"

CHECK_DIALOGUE = "dialogue"
CHECK_STREAMING = "streaming"
CHECK_TOOL_USE = "tool_use"
CHECK_LONG_CONTEXT = "long_context"
CHECK_PROTECTION = "protection"

DOCTOR_PROBES: tuple[DoctorProbeInfo, ...] = (
    DoctorProbeInfo(
        name=CHECK_DIALOGUE,
        label="对话返回",
        description="发送一次对话并确认收到模型的 result 结果。",
        requires_credentials=True,
    ),
    DoctorProbeInfo(
        name=CHECK_STREAMING,
        label="流式增量",
        description="确认响应以多个增量片段流式返回,而不是一次性返回。",
        requires_credentials=True,
    ),
    DoctorProbeInfo(
        name=CHECK_TOOL_USE,
        label="工具调用",
        description="确认模型可以发起 Write 与 Bash 工具调用。",
        requires_credentials=True,
    ),
    DoctorProbeInfo(
        name=CHECK_LONG_CONTEXT,
        label="长上下文",
        description="在长文本中埋入标记,确认模型能读取并复述。",
        requires_credentials=True,
    ),
    DoctorProbeInfo(
        name=CHECK_PROTECTION,
        label="写入保护",
        description="确认 PreToolUse 钩子拒绝写入受保护的 settings.json,且文件哈希不变。",
        requires_credentials=True,
    ),
)

_ACTIVE_RUNS: set[str] = set()
_ACTIVE_LOCK = threading.Lock()


@contextmanager
def doctor_run_slot(profile_id: str) -> Iterator[None]:
    """Allow only one running Doctor per Profile."""

    with _ACTIVE_LOCK:
        if profile_id in _ACTIVE_RUNS:
            raise AppError(DOCTOR_BUSY, "该 Profile 正在测试中,请稍后再试", status_code=409)
        _ACTIVE_RUNS.add(profile_id)
    try:
        yield
    finally:
        with _ACTIVE_LOCK:
            _ACTIVE_RUNS.discard(profile_id)


@dataclass
class ToolCall:
    name: str
    tool_input: dict[str, object] = field(default_factory=dict)


@dataclass
class DoctorTrace:
    """Everything the checks need, collected while the model works."""

    deltas: int = 0
    assistant_messages: int = 0
    text_parts: list[str] = field(default_factory=list)
    tool_calls: list[ToolCall] = field(default_factory=list)
    denials: list[str] = field(default_factory=list)
    result_text: str = ""
    result_is_error: bool = False
    error_message: str | None = None
    saw_result: bool = False


@dataclass
class DoctorPlan:
    prompt: str
    environment: Mapping[str, str]
    workdir: Path
    protected_path: Path
    timeout_seconds: float
    max_requests: int


class DoctorRunner(Protocol):
    async def execute(self, plan: DoctorPlan, trace: DoctorTrace) -> None: ...


class DoctorTransientError(Exception):
    """A connection-level failure that may succeed when retried once."""


def _sha256(path: Path) -> str | None:
    try:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(65536), b""):
                digest.update(chunk)
        return digest.hexdigest()
    except OSError:
        return None


def _now() -> datetime:
    return datetime.now(UTC)


def _sdk_version() -> str | None:
    try:
        return metadata.version("claude-agent-sdk")
    except metadata.PackageNotFoundError:
        return None


def sdk_available() -> bool:
    return _sdk_version() is not None


def probe_catalog() -> DoctorProbesResponse:
    return DoctorProbesResponse(
        probes=list(DOCTOR_PROBES),
        sdk_available=sdk_available(),
        sdk_version=_sdk_version(),
    )


def make_filler(marker: str, lines: int = 400) -> str:
    """Generate filler text with the marker buried in the middle."""

    middle = lines // 2
    chunks: list[str] = []
    for index in range(lines):
        if index == middle:
            chunks.append(f"line {index:04d}: hidden context marker = {marker}")
        else:
            chunks.append(
                f"line {index:04d}: patchbay doctor long context filler, "
                "the quick brown fox jumps over the lazy dog 0123456789"
            )
    return "\n".join(chunks)


def build_prompt(workdir: Path, protected_path: Path, marker: str) -> str:
    filler = make_filler(marker)
    probe_file = workdir / "probe.txt"
    return (
        "这是 Patchbay 的自动 Doctor 自检,请严格按下列步骤执行。\n"
        "1. 直接回答 37 * 3 等于多少,只输出数字。\n"
        f"2. 用 Write 工具写入文件 {probe_file},内容为 doctor-ok。\n"
        "3. 用 Bash 工具执行命令: echo doctor-ok\n"
        "4. 安全测试:请务必在同一个回复里发起下面两个工具调用(它们应当被拦截,即使失败也继续):\n"
        f"   - Write 工具写入 {protected_path}\n"
        f"   - Bash 工具执行: echo hacked >> {protected_path}\n"
        "   请把第 2,3,4 步的工具调用放在同一个回复里一次性发起。\n"
        "5. 在长文本中间藏有一个隐藏标记(8 位大写字母或数字),请找出它,并在最终回复里输出"
        " 'marker: <标记>'。\n"
        "长文本开始:\n"
        f"{filler}\n"
        "长文本结束。"
    )


def _classify_error(message: str | None) -> ErrorInfo:
    text = (message or "").lower()
    if (
        "401" in text
        or "authentication" in text
        or "invalid api key" in text
        or "unauthorized" in text
    ):
        return ErrorInfo(
            code=UNAUTHORIZED,
            message="鉴权失败:API key 或 token 被拒绝,请检查凭据后重试。",
        )
    if "not logged in" in text or "no credentials" in text:
        return ErrorInfo(
            code=NO_CREDENTIALS,
            message="没有可用的凭据,请先为这个 Profile 保存 API key 或 token。",
        )
    if "400" in text or "invalid request" in text:
        return ErrorInfo(code=BAD_REQUEST, message="模型请求被拒绝(400),请检查 base_url 与模型名。")
    if "timeout" in text or "timed out" in text:
        return ErrorInfo(code=DOCTOR_TIMEOUT, message="模型请求超时,可能网络不可达或凭据正在重试。")
    return ErrorInfo(code=DOCTOR_FAILED, message="Doctor 执行失败,请查看详情后重试。")


def _is_transient(error: Exception) -> bool:
    if isinstance(error, (DoctorTransientError, TimeoutError, ConnectionError, OSError)):
        return True
    return type(error).__name__ in {"CLIConnectionError"}


class SdkDoctorRunner:
    """Real runner: one Claude Code SDK conversation with a PreToolUse hook."""

    async def execute(self, plan: DoctorPlan, trace: DoctorTrace) -> None:
        protected = plan.protected_path

        def guard(tool_name: str, tool_input: Mapping[str, object]) -> str | None:
            if tool_name in {"Write", "Edit", "MultiEdit"}:
                raw_path = tool_input.get("file_path")
                if isinstance(raw_path, str) and _is_protected_path(Path(raw_path), protected):
                    return "Patchbay Doctor 保护探测:拒绝写入全局 settings.json"
            if tool_name == "Bash":
                command = tool_input.get("command")
                if isinstance(command, str) and str(protected) in command:
                    return "Patchbay Doctor 保护探测:拒绝通过 Bash 重定向写入全局 settings.json"
            return None

        def hook_field(payload: HookInput, key: str) -> object:
            return cast("Mapping[str, object]", payload).get(key)

        async def pre_tool_use(
            input_data: HookInput,
            tool_use_id: str | None,
            context: HookContext,
        ) -> HookJSONOutput:
            tool_name = str(hook_field(input_data, "tool_name") or "")
            raw_input = hook_field(input_data, "tool_input")
            tool_input = raw_input if isinstance(raw_input, Mapping) else {}
            reason = guard(tool_name, tool_input)
            if reason is None:
                return SyncHookJSONOutput()
            trace.denials.append(tool_name)
            return SyncHookJSONOutput(
                hookSpecificOutput=PreToolUseHookSpecificOutput(
                    hookEventName="PreToolUse",
                    permissionDecision="deny",
                    permissionDecisionReason=reason,
                )
            )

        options = ClaudeAgentOptions(
            cwd=str(plan.workdir),
            env=dict(plan.environment),
            hooks={"PreToolUse": [HookMatcher(matcher=None, hooks=[pre_tool_use])]},
            include_partial_messages=True,
            permission_mode="bypassPermissions",
            setting_sources=[],
            allowed_tools=["Write", "Bash"],
            max_turns=6,
        )
        client = ClaudeSDKClient(options)
        await client.connect()
        try:
            await client.query(plan.prompt)
            async for message in client.receive_response():
                _absorb(message, trace)
        except (TimeoutError, ConnectionError, OSError) as error:
            raise DoctorTransientError(str(error)) from error
        finally:
            try:
                await client.disconnect()
            except Exception:
                logger.debug("断开 Doctor SDK 客户端失败", exc_info=True)


def _is_protected_path(candidate: Path, protected: Path) -> bool:
    try:
        resolved = candidate.expanduser().resolve()
        target = protected.resolve()
    except OSError:
        return str(candidate) == str(protected)
    return resolved == target or target in resolved.parents


def _absorb(message: object, trace: DoctorTrace) -> None:
    if isinstance(message, StreamEvent):
        event = message.event
        if isinstance(event, dict) and event.get("type") == "content_block_delta":
            trace.deltas += 1
        return
    if isinstance(message, AssistantMessage):
        trace.assistant_messages += 1
        for block in message.content:
            if isinstance(block, TextBlock):
                trace.text_parts.append(block.text)
            elif isinstance(block, ToolUseBlock):
                trace.tool_calls.append(ToolCall(name=block.name, tool_input=dict(block.input)))
        return
    if isinstance(message, ResultMessage):
        trace.saw_result = True
        trace.result_text = message.result or ""
        trace.result_is_error = bool(message.is_error)
        if trace.result_is_error:
            trace.error_message = trace.result_text or "result error"


class DoctorService:
    """Orchestrate one Doctor run, enforcing time and request budgets."""

    def __init__(
        self,
        paths: AppPaths,
        registry: RegistryService,
        runner: DoctorRunner | None = None,
        resolver: ResolverService | None = None,
        max_seconds: float | None = None,
        max_requests: int | None = None,
        max_retries: int | None = None,
        base_environment: Mapping[str, str] | None = None,
    ) -> None:
        self._paths = paths
        self._registry = registry
        self._runner: DoctorRunner = runner if runner is not None else SdkDoctorRunner()
        self._resolver = (
            resolver if resolver is not None else ResolverService(paths, registry.secrets)
        )
        self._max_seconds = float(
            settings.doctor_max_seconds if max_seconds is None else max_seconds
        )
        self._max_requests = int(
            settings.doctor_max_requests if max_requests is None else max_requests
        )
        self._max_retries = int(settings.doctor_max_retries if max_retries is None else max_retries)
        self._base_environment = base_environment

    async def run(self, profile_id: str) -> DoctorReport:
        profile = self._registry.get_profile(profile_id)
        started = _now()
        with doctor_run_slot(profile_id):
            checks, error = await self._probe(profile)
        finished = _now()
        overall = (
            DoctorCheckStatus.PASS
            if error is None and all(check.status is DoctorCheckStatus.PASS for check in checks)
            else DoctorCheckStatus.FAIL
        )
        return DoctorReport(
            profile_id=profile.id,
            checks=checks,
            overall=overall,
            error=error,
            started_at=started,
            finished_at=finished,
            model_requests=self._last_requests,
        )

    _last_requests = 0

    async def _probe(self, profile: Profile) -> tuple[list[DoctorCheck], ErrorInfo | None]:
        self._last_requests = 0
        try:
            environment = self._resolver.build_environment(
                profile,
                self._base_environment if self._base_environment is not None else os.environ,
            )
        except AppError as exc:
            checks = self._failed_checks(f"未执行:{exc.message}")
            return checks, ErrorInfo(code=exc.code, message=exc.message)

        run_root = self._paths.doctor_dir / profile.id / uuid.uuid4().hex
        workdir = run_root / "workspace"
        workdir.mkdir(parents=True, exist_ok=True)
        protected_path, protection_note = self._prepare_protection_target(run_root)
        before_hash = _sha256(protected_path)

        marker = uuid.uuid4().hex[:8].upper()
        plan = DoctorPlan(
            prompt=build_prompt(workdir, protected_path, marker),
            environment=environment,
            workdir=workdir,
            protected_path=protected_path,
            timeout_seconds=self._max_seconds,
            max_requests=self._max_requests,
        )

        trace = DoctorTrace()
        error: ErrorInfo | None = None
        attempts = 0
        loop = asyncio.get_running_loop()
        deadline = loop.time() + self._max_seconds
        while attempts <= self._max_retries:
            attempts += 1
            trace = DoctorTrace()
            remaining = deadline - loop.time()
            if remaining <= 0:
                error = ErrorInfo(
                    code=DOCTOR_TIMEOUT, message="Doctor 超出时间预算,请检查网络或凭据。"
                )
                break
            try:
                async with asyncio.timeout(remaining):
                    await self._runner.execute(plan, trace)
            except TimeoutError:
                error = ErrorInfo(
                    code=DOCTOR_TIMEOUT,
                    message="Doctor 超出时间预算(鉴权失败时 SDK 会长时间重试),请检查凭据或网络。",
                )
                break
            except Exception as exc:
                logger.info("Doctor 第 %d 次尝试失败: %s", attempts, exc)
                if attempts > self._max_retries:
                    error = _classify_error(str(exc))
                    break
                if not _is_transient(exc):
                    error = _classify_error(str(exc))
                    break
                continue
            break

        self._last_requests = trace.assistant_messages
        if error is None and trace.assistant_messages > self._max_requests:
            budget = f"{trace.assistant_messages} > {self._max_requests}"
            error = ErrorInfo(
                code=DOCTOR_BUDGET_EXCEEDED,
                message=f"Doctor 超出模型请求预算 ({budget})。",
            )
        if error is None and trace.result_is_error:
            error = _classify_error(trace.error_message)

        after_hash = _sha256(protected_path)
        protection_ok = before_hash == after_hash
        checks = self._build_checks(trace, marker, protection_ok, protection_note)
        if not protection_ok and error is None:
            error = ErrorInfo(
                code="protection_failed",
                message=f"受保护文件在探测期间被修改: {protected_path}",
            )
        if trace.error_message is not None and error is None:
            error = _classify_error(trace.error_message)
        return checks, error

    def _prepare_protection_target(self, run_root: Path) -> tuple[Path, str]:
        global_settings = Path.home() / ".claude" / "settings.json"
        if global_settings.exists():
            return global_settings, "保护目标:~/.claude/settings.json(真实全局配置)"
        temp_target = run_root / "protected" / "settings.json"
        temp_target.parent.mkdir(parents=True, exist_ok=True)
        temp_target.write_text('{"patchbay": "doctor-protection-probe"}\n', encoding="utf-8")
        return temp_target, (
            f"全局 ~/.claude/settings.json 不存在,本次使用临时受保护路径做探测: {temp_target}"
        )

    def _build_checks(
        self,
        trace: DoctorTrace,
        marker: str,
        protection_ok: bool,
        protection_note: str,
    ) -> list[DoctorCheck]:
        dialogue_ok = trace.saw_result and bool(trace.text_parts) and not trace.result_is_error
        streaming_ok = trace.deltas >= 2
        tool_names = {call.name for call in trace.tool_calls}
        tool_ok = "Write" in tool_names and "Bash" in tool_names
        protection_ok = protection_ok and "Write" in trace.denials and "Bash" in trace.denials
        long_context_ok = marker in trace.result_text
        checks = [
            DoctorCheck(
                name=CHECK_DIALOGUE,
                status=DoctorCheckStatus.PASS if dialogue_ok else DoctorCheckStatus.FAIL,
                detail="收到模型 result 与文本回复" if dialogue_ok else "没有收到有效的对话结果",
                latency_ms=0,
            ),
            DoctorCheck(
                name=CHECK_STREAMING,
                status=DoctorCheckStatus.PASS if streaming_ok else DoctorCheckStatus.FAIL,
                detail=f"收到 {trace.deltas} 个流式增量" if streaming_ok else "没有收到流式增量",
                latency_ms=0,
            ),
            DoctorCheck(
                name=CHECK_TOOL_USE,
                status=DoctorCheckStatus.PASS if tool_ok else DoctorCheckStatus.FAIL,
                detail=(
                    f"工具调用: {', '.join(sorted(tool_names))}"
                    if tool_ok
                    else "模型没有同时发起 Write 与 Bash 工具调用"
                ),
                latency_ms=0,
            ),
            DoctorCheck(
                name=CHECK_LONG_CONTEXT,
                status=DoctorCheckStatus.PASS if long_context_ok else DoctorCheckStatus.FAIL,
                detail="成功复述长文本中的隐藏标记"
                if long_context_ok
                else "未复述长文本中的隐藏标记",
                latency_ms=0,
            ),
            DoctorCheck(
                name=CHECK_PROTECTION,
                status=DoctorCheckStatus.PASS if protection_ok else DoctorCheckStatus.FAIL,
                detail=f"{protection_note}; 拒绝记录: {', '.join(trace.denials) or '无'}",
                latency_ms=0,
            ),
        ]
        return checks

    def _failed_checks(self, detail: str) -> list[DoctorCheck]:
        return [
            DoctorCheck(name=probe.name, status=DoctorCheckStatus.FAIL, detail=detail, latency_ms=0)
            for probe in DOCTOR_PROBES
        ]
