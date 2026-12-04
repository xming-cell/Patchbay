"""Process containment: POSIX recursive kill and Windows Job Object."""

from __future__ import annotations

import os
import shlex
import subprocess
import time
from pathlib import Path

import pytest

from app.services.chat_process import ProcessGuard, ProcessGuardError


def _pid_alive(pid: int) -> bool:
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


def _wait_dead(pid: int, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not _pid_alive(pid):
            return True
        time.sleep(0.05)
    return not _pid_alive(pid)


def _wait_file(path: Path, timeout: float = 5.0) -> int:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if path.exists():
            text = path.read_text(encoding="utf-8").strip()
            if text:
                return int(text)
        time.sleep(0.05)
    raise AssertionError(f"pid 文件未生成: {path}")


def _windows_pid_alive(pid: int) -> bool:
    result = subprocess.run(
        ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
        capture_output=True,
        check=False,
        text=True,
        timeout=10,
    )
    return str(pid) in result.stdout


def _wait_windows_dead(pid: int, timeout: float = 10.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not _windows_pid_alive(pid):
            return True
        time.sleep(0.1)
    return not _windows_pid_alive(pid)


def test_process_guard_rejects_invalid_pid() -> None:
    guard = ProcessGuard()
    with pytest.raises(ProcessGuardError):
        guard.attach(0)
    guard.close()


def test_posix_guard_kills_parent_and_grandchild(tmp_path: Path) -> None:
    if os.name == "nt":
        return
    child_file = tmp_path / "child.pid"
    script = f"sleep 30 & echo $! > {shlex.quote(str(child_file))}; wait"
    process = subprocess.Popen(["sh", "-c", script])
    guard = ProcessGuard()
    try:
        child_pid = _wait_file(child_file)
        guard.attach(process.pid)
        guard.close()
        guard.close()
        process.wait(timeout=5)
        assert _wait_dead(child_pid)
        assert not _pid_alive(process.pid)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)
        if child_file.exists():
            child_pid = int(child_file.read_text(encoding="utf-8").strip())
            if _pid_alive(child_pid):
                os.kill(child_pid, 9)


def test_windows_job_object_kills_grandchild(tmp_path: Path) -> None:
    if os.name != "nt":
        return
    child_file = tmp_path / "child.pid"
    command = (
        "$ErrorActionPreference='Stop';"
        "$p=Start-Process -FilePath cmd.exe "
        "-ArgumentList '/c','ping','-t','127.0.0.1' -PassThru;"
        f"$p.Id | Out-File -LiteralPath '{child_file}' -Encoding ascii;"
        "Wait-Process -Id $p.Id"
    )
    process = subprocess.Popen(["powershell", "-NoProfile", "-NonInteractive", "-Command", command])
    guard = ProcessGuard()
    try:
        child_pid = _wait_file(child_file)
        guard.attach(process.pid)
        assert _windows_pid_alive(child_pid)
        guard.close()
        process.wait(timeout=10)
        assert _wait_windows_dead(child_pid)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=10)
        if child_file.exists():
            child_pid = int(child_file.read_text(encoding="utf-8").strip())
            if _windows_pid_alive(child_pid):
                subprocess.run(
                    ["taskkill", "/PID", str(child_pid), "/T", "/F"],
                    capture_output=True,
                    check=False,
                )
