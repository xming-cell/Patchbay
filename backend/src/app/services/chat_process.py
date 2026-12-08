"""Process containment for one Claude CLI session.

The CLI is not trusted to reap everything it starts: an agent can launch a
detached grandchild through PowerShell, and killing only the parent leaves that
tree running (003 spike). On Windows the reliable fix is a Job Object with
`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`; on POSIX we snapshot descendants and
terminate them recursively. The transport attaches the guard immediately after
the SDK spawns the process and before `initialize` is sent.
"""

from __future__ import annotations

import asyncio
import ctypes
import logging
import os
import signal
import subprocess
import sys
import threading
import time
from collections.abc import AsyncIterable, AsyncIterator
from contextlib import suppress
from pathlib import Path
from typing import Any, cast

import anyio
from claude_agent_sdk import ClaudeAgentOptions
from claude_agent_sdk._internal.transport.subprocess_cli import SubprocessCLITransport

from app.core.errors import AppError

logger = logging.getLogger(__name__)

_JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
_JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
_PROCESS_SET_QUOTA = 0x0100
_PROCESS_TERMINATE = 0x0001
_TERMINATE_GRACE_SECONDS = 3.0
# Windows 的类型签名里没有 SIGKILL; 本常量只在 POSIX 分支使用, 回退值不会被执行到。
_SIGKILL: int = getattr(signal, "SIGKILL", signal.SIGTERM)


class ProcessGuardError(RuntimeError):
    """The platform process-containment primitive could not be installed."""


class _LargeInteger(ctypes.Union):
    _fields_ = [("QuadPart", ctypes.c_int64)]


class _JobBasicLimits(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", _LargeInteger),
        ("PerJobUserTimeLimit", _LargeInteger),
        ("LimitFlags", ctypes.c_uint32),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", ctypes.c_uint32),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", ctypes.c_uint32),
        ("SchedulingClass", ctypes.c_uint32),
    ]


class _IoCounters(ctypes.Structure):
    _fields_ = [
        ("ReadOperationCount", ctypes.c_ulonglong),
        ("WriteOperationCount", ctypes.c_ulonglong),
        ("OtherOperationCount", ctypes.c_ulonglong),
        ("ReadTransferCount", ctypes.c_ulonglong),
        ("WriteTransferCount", ctypes.c_ulonglong),
        ("OtherTransferCount", ctypes.c_ulonglong),
    ]


class _JobExtendedLimits(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", _JobBasicLimits),
        ("IoInfo", _IoCounters),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


def _kernel32() -> ctypes.CDLL:
    windll = ctypes.__dict__["WinDLL"]
    return cast(ctypes.CDLL, windll("kernel32", use_last_error=True))


def _win_error() -> tuple[int, str]:
    error = int(ctypes.__dict__["get_last_error"]())
    return error, f"Windows error {error}"


def _proc_children() -> dict[int, list[int]] | None:
    """Read the process tree from /proc; return None when /proc is unavailable."""

    proc = Path("/proc")
    if not proc.is_dir():
        return None
    children: dict[int, list[int]] = {}
    try:
        entries = list(proc.iterdir())
    except OSError:
        return None
    for entry in entries:
        if not entry.name.isdigit():
            continue
        try:
            stat = (entry / "stat").read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        closing = stat.rfind(")")
        fields = stat[closing + 2 :].split() if closing >= 0 else []
        if len(fields) < 2:
            continue
        try:
            ppid = int(fields[1])
        except ValueError:
            continue
        children.setdefault(ppid, []).append(int(entry.name))
    return children


def _ps_children() -> dict[int, list[int]]:
    """Use ps as a Linux fallback when /proc is unavailable."""

    children: dict[int, list[int]] = {}
    try:
        result = subprocess.run(
            ["ps", "-Ao", "pid=,ppid="],
            capture_output=True,
            check=False,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return children
    for line in result.stdout.splitlines():
        fields = line.split()
        if len(fields) != 2:
            continue
        try:
            pid, ppid = int(fields[0]), int(fields[1])
        except ValueError:
            continue
        children.setdefault(ppid, []).append(pid)
    return children


def _descendants(root: int, children: dict[int, list[int]]) -> list[int]:
    found: list[int] = []
    stack = [root]
    seen = {root}
    while stack:
        current = stack.pop()
        for child in children.get(current, []):
            if child in seen:
                continue
            seen.add(child)
            found.append(child)
            stack.append(child)
    return found


def _is_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    stat_path = Path("/proc") / str(pid) / "stat"
    try:
        stat = stat_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return True
    closing = stat.rfind(")")
    fields = stat[closing + 2 :].split() if closing >= 0 else []
    return not fields or fields[0] != "Z"


def _signal(pid: int, sig: int) -> None:
    with suppress(ProcessLookupError, PermissionError):
        os.kill(pid, sig)


def _taskkill_tree(pid: int) -> None:
    """Kill the process tree rooted at pid, including children spawned before attach."""

    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
            timeout=10,
            creationflags=flags,
        )
    except (OSError, subprocess.SubprocessError):
        logger.warning("taskkill 清理进程树失败: pid=%s", pid)


class ProcessGuard:
    """Attach one spawned CLI process to a kill-on-close container."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._pid: int | None = None
        self._job: int | None = None
        self._closed = False

    def attach(self, pid: int) -> None:
        with self._lock:
            if self._closed:
                raise ProcessGuardError("进程保护已关闭,不能再 attach")
            if self._pid is not None:
                if self._pid == pid:
                    return
                raise ProcessGuardError(f"进程保护已绑定 pid {self._pid},不能再绑定 {pid}")
            if pid <= 0:
                raise ProcessGuardError(f"无效的 pid: {pid}")
            self._pid = pid
            if os.name == "nt":
                try:
                    self._attach_windows(pid)
                except BaseException:
                    self._pid = None
                    raise

    def terminate(self) -> None:
        with self._lock:
            if self._closed:
                return
            if os.name == "nt":
                self._terminate_windows()
            else:
                self._terminate_posix()

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
            if os.name == "nt":
                self._terminate_windows()
                self._close_windows()
            else:
                self._terminate_posix()

    def _attach_windows(self, pid: int) -> None:
        kernel32 = _kernel32()
        kernel32.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
        kernel32.CreateJobObjectW.restype = ctypes.c_void_p
        kernel32.SetInformationJobObject.argtypes = [
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_void_p,
            ctypes.c_uint32,
        ]
        kernel32.SetInformationJobObject.restype = ctypes.c_int
        kernel32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
        kernel32.OpenProcess.restype = ctypes.c_void_p
        kernel32.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        kernel32.AssignProcessToJobObject.restype = ctypes.c_int
        kernel32.TerminateJobObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        kernel32.TerminateJobObject.restype = ctypes.c_int
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        kernel32.CloseHandle.restype = ctypes.c_int

        job = kernel32.CreateJobObjectW(None, None)
        if not job:
            error, text = _win_error()
            raise ProcessGuardError(f"创建 Job Object 失败 ({error}): {text}")

        limits = _JobExtendedLimits()
        limits.BasicLimitInformation.LimitFlags = _JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        configured = kernel32.SetInformationJobObject(
            job,
            _JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
            ctypes.byref(limits),
            ctypes.sizeof(limits),
        )
        if not configured:
            error, text = _win_error()
            kernel32.CloseHandle(job)
            raise ProcessGuardError(f"设置 Job Object 失败 ({error}): {text}")

        process = kernel32.OpenProcess(_PROCESS_SET_QUOTA | _PROCESS_TERMINATE, False, pid)
        if not process:
            error, text = _win_error()
            kernel32.CloseHandle(job)
            raise ProcessGuardError(f"打开 CLI 进程失败 ({error}): {text}")

        try:
            assigned = kernel32.AssignProcessToJobObject(job, process)
        finally:
            kernel32.CloseHandle(process)
        if not assigned:
            error, text = _win_error()
            kernel32.CloseHandle(job)
            raise ProcessGuardError(f"把 CLI 进程加入 Job Object 失败 ({error}): {text}")
        self._job = int(job)

    def _terminate_windows(self) -> None:
        if self._pid is not None:
            _taskkill_tree(self._pid)
        if self._job is None:
            return
        kernel32 = _kernel32()
        kernel32.TerminateJobObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        kernel32.TerminateJobObject.restype = ctypes.c_int
        if not kernel32.TerminateJobObject(self._job, 1):
            error, text = _win_error()
            logger.warning("TerminateJobObject 失败 (%s): %s", error, text)

    def _close_windows(self) -> None:
        job = self._job
        self._job = None
        self._pid = None
        if job is None:
            return
        kernel32 = _kernel32()
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        kernel32.CloseHandle.restype = ctypes.c_int
        if not kernel32.CloseHandle(job):
            error, text = _win_error()
            logger.warning("CloseHandle(Job Object) 失败 (%s): %s", error, text)

    def _terminate_posix(self) -> None:
        root = self._pid
        if root is None:
            return
        children = _proc_children()
        if children is None:
            children = _ps_children()
        pids = [root, *_descendants(root, children)]
        for pid in pids:
            _signal(pid, signal.SIGTERM)
        deadline = time.monotonic() + _TERMINATE_GRACE_SECONDS
        while time.monotonic() < deadline and any(_is_alive(pid) for pid in pids):
            time.sleep(0.05)
        for pid in pids:
            if _is_alive(pid):
                _signal(pid, _SIGKILL)
        self._pid = None


def ensure_subprocess_capable_loop(loop: object, *, platform: str | None = None) -> None:
    """Reject event loops that cannot spawn processes.

    Windows' SelectorEventLoop raises a message-less NotImplementedError from
    `anyio.open_process`; uvicorn picks that loop whenever `--reload` or
    `--workers>1` is on, so the failure only shows up in development.
    """
    current_platform = sys.platform if platform is None else platform
    if current_platform != "win32":
        return
    if isinstance(loop, asyncio.SelectorEventLoop):
        raise AppError(
            "chat_loop_unsupported",
            "当前事件循环不支持子进程: Windows 下 uvicorn 的 --reload/--workers 会选择 "
            "SelectorEventLoop. 请用 `uv run python -m app.dev` 启动后端, 或去掉 --reload.",
            status_code=500,
        )


class GuardedSubprocessTransport(SubprocessCLITransport):
    """Subprocess transport that installs the Job/process guard before initialize."""

    def __init__(
        self,
        prompt: str | AsyncIterable[dict[str, Any]],
        options: ClaudeAgentOptions,
        process_guard: ProcessGuard,
    ) -> None:
        super().__init__(prompt, options)
        self._process_guard = process_guard

    async def connect(self) -> None:
        ensure_subprocess_capable_loop(asyncio.get_running_loop())
        await super().connect()
        process = self._process
        if process is None:
            raise ProcessGuardError("Claude CLI 进程未启动")
        try:
            await anyio.to_thread.run_sync(self._process_guard.attach, process.pid)
        except BaseException:
            with suppress(Exception):
                await super().close()
            raise

    async def close(self) -> None:
        try:
            await super().close()
        finally:
            self._process_guard.close()


class _IdlePrompt:
    """Never yields: the session is driven by `query()` string prompts."""

    def __aiter__(self) -> AsyncIterator[dict[str, Any]]:
        return self

    async def __anext__(self) -> dict[str, Any]:
        raise StopAsyncIteration


def idle_prompt() -> AsyncIterable[dict[str, Any]]:
    return _IdlePrompt()
