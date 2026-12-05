"""Launcher: port selection, single instance, runtime ordering, shutdown (T3/T4/T5)."""

from __future__ import annotations

import asyncio
import logging
import os
import socket
import sys
import threading
import time
import types
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app import launcher
from app.core.local_auth import RuntimeInfo, new_runtime_info, read_runtime
from app.core.paths import AppPaths, resolve_app_paths


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind((launcher.HOST, 0))
        return int(probe.getsockname()[1])


def occupied() -> socket.socket:
    holder = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    holder.bind((launcher.HOST, 0))
    holder.listen(1)
    return holder


def wait_for_runtime(paths: AppPaths, timeout: float = 10.0) -> RuntimeInfo:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        info = read_runtime(paths)
        if info is not None:
            return info
        time.sleep(0.02)
    raise AssertionError("runtime.json 没有在超时前写出")


def wait_for_open_browser(opened: list[RuntimeInfo], timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if opened:
            return True
        time.sleep(0.02)
    return False


def test_candidate_ports_walks_the_fixed_range() -> None:
    assert launcher.candidate_ports(None) == list(range(17420, 17430))
    assert launcher.candidate_ports(18000) == [18000]


def test_parse_port_override_rejects_junk() -> None:
    assert launcher.parse_port_override(None) is None
    assert launcher.parse_port_override("  ") is None
    assert launcher.parse_port_override("18000") == 18000

    for raw in ("abc", "0", "70000", "-1"):
        with pytest.raises(launcher.PortError):
            launcher.parse_port_override(raw)


def test_open_listener_skips_a_taken_port(monkeypatch: pytest.MonkeyPatch) -> None:
    holder = occupied()
    taken_port = int(holder.getsockname()[1])
    spare = free_port()
    monkeypatch.setattr(launcher, "candidate_ports", lambda _explicit: [taken_port, spare])
    try:
        port, listener = launcher.open_listener(None)
    finally:
        holder.close()

    assert port == spare
    listener.close()


def test_explicit_port_failure_is_not_hidden(monkeypatch: pytest.MonkeyPatch) -> None:
    holder = occupied()
    taken_port = int(holder.getsockname()[1])
    try:
        with pytest.raises(launcher.PortError) as captured:
            launcher.open_listener(taken_port)
    finally:
        holder.close()

    message = str(captured.value)
    assert str(taken_port) in message
    assert "PATCHBAY_PORT" in message


def test_all_ports_taken_reports_the_range(monkeypatch: pytest.MonkeyPatch) -> None:
    first = occupied()
    second = occupied()
    ports = [int(first.getsockname()[1]), int(second.getsockname()[1])]
    monkeypatch.setattr(launcher, "candidate_ports", lambda _explicit: ports)
    try:
        with pytest.raises(launcher.PortError) as captured:
            launcher.open_listener(None)
    finally:
        first.close()
        second.close()

    message = str(captured.value)
    assert launcher.port_range_text() in message
    assert "PATCHBAY_PORT" in message


def test_instance_lock_is_exclusive(tmp_path: Path) -> None:
    path = tmp_path / "instance.lock"
    first = launcher.InstanceLock(path)
    assert first.acquire()

    second = launcher.InstanceLock(path)
    assert not second.acquire()

    first.release()
    assert second.acquire()
    second.release()


def test_instance_lock_failure_does_not_raise_when_closing_handle(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Windows refuses writes and closes inside a locked region; acquire just says False."""

    class LockedHandle:
        closed = False

        def seek(self, _offset: int) -> int:
            return 0

        def write(self, _data: bytes) -> int:
            raise PermissionError(13, "locked region")

        def flush(self) -> None:
            raise PermissionError(13, "locked region")

        def fileno(self) -> int:
            return 0

        def close(self) -> None:
            self.closed = True
            raise PermissionError(13, "locked region")

    def locked(*_args: object) -> None:
        raise PermissionError(13, "locked region")

    handle = LockedHandle()
    fake_msvcrt = types.SimpleNamespace(LK_NBLCK=2, locking=locked)
    monkeypatch.setattr(os, "name", "nt")
    monkeypatch.setitem(sys.modules, "msvcrt", fake_msvcrt)
    monkeypatch.setattr(Path, "open", lambda self, *_args, **_kwargs: handle)
    lock = launcher.InstanceLock(tmp_path / "instance.lock")

    assert lock.acquire() is False
    assert handle.closed is True


def test_runtime_url_keeps_the_token_in_the_fragment() -> None:
    info = RuntimeInfo(
        pid=1,
        port=17420,
        token="a+b#c&d?e/f",
        started_at=datetime.now(UTC),
    )

    url = launcher.runtime_url(info)
    parts = urllib.parse.urlsplit(url)

    assert parts.query == ""
    assert url.count("#") == 1
    assert urllib.parse.parse_qs(parts.fragment)["token"] == [info.token]


def test_browser_failure_does_not_raise(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(launcher.webbrowser, "open", lambda _url: False)

    assert launcher.open_browser(new_runtime_info(17420)) is False


def test_runtime_is_alive_is_false_for_a_closed_port() -> None:
    assert launcher.runtime_is_alive(new_runtime_info(free_port()), timeout=0.2) is False


def test_setup_logging_survives_missing_streams(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = logging.getLogger()
    try:
        monkeypatch.setattr(launcher.sys, "stderr", None)
        monkeypatch.setattr(launcher.sys, "stdout", None)

        log_file = launcher.setup_logging(AppPaths(tmp_path / "home"))

        assert launcher.sys.stderr is not None
        logging.getLogger("app.launcher.test").warning("hello 日志")
        for handler in root.handlers:
            handler.flush()
        assert "hello 日志" in log_file.read_text(encoding="utf-8")
    finally:
        remove_file_handlers()


def remove_file_handlers() -> None:
    for handler in list(logging.getLogger().handlers):
        if getattr(handler, "patchbay_file_log", False):
            logging.getLogger().removeHandler(handler)
            handler.close()


def test_runtime_then_browser_then_shutdown(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PATCHBAY_HOME", str(tmp_path / "home"))
    opened: list[RuntimeInfo] = []

    def record(info: RuntimeInfo) -> bool:
        opened.append(info)
        return True

    monkeypatch.setattr(launcher, "open_browser", record)
    paths = resolve_app_paths()
    port = free_port()
    listener = launcher.bind_listener(port)
    outcome: dict[str, object] = {}

    def boot() -> None:
        try:
            outcome["code"] = asyncio.run(launcher.serve(paths, port, listener))
        except BaseException as exc:
            outcome["error"] = exc

    thread = threading.Thread(target=boot, name="patchbay-serve", daemon=True)
    thread.start()
    try:
        info = wait_for_runtime(paths)
        assert info.port == port
        assert wait_for_open_browser(opened), "浏览器必须在 runtime.json 之后才打开"

        monkeypatch.setenv("PATCHBAY_PORT", str(port))
        assert launcher.run() == 0
        assert opened[-1].token == info.token

        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/app/shutdown",
            data=b"",
            method="POST",
            headers={"Authorization": f"Bearer {info.token}"},
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            assert response.status == 200

        thread.join(timeout=10)
        assert not thread.is_alive(), "shutdown 必须在 5 秒内结束进程"
        assert outcome.get("code") == 0, outcome.get("error")
        assert not paths.runtime_file.exists()
    finally:
        remove_file_handlers()
