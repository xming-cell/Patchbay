"""Single-process launcher shared by the PyInstaller entry and `python -m app.launcher`.

Order matters (T3/T4/T5):

1. logging first - a `--noconsole` build starts with `sys.stdout/stderr` set to None;
2. the single-instance lock, so a second double-click never overwrites runtime.json;
3. the listening socket, bound before uvicorn so a lost race just moves on;
4. runtime.json on disk, and only then the browser.
"""

from __future__ import annotations

import asyncio
import contextlib
import importlib
import io
import logging
import os
import socket
import sys
import time
import urllib.parse
import webbrowser
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import BinaryIO

import uvicorn
from fastapi import FastAPI

from app.core.local_auth import (
    PORT_RANGE_END,
    PORT_RANGE_START,
    RuntimeInfo,
    clear_runtime,
    read_runtime,
    runtime_is_alive,
)
from app.core.paths import AppPaths, resolve_app_paths
from app.main import create_app

LOGGER = logging.getLogger(__name__)

HOST = "127.0.0.1"
READY_TIMEOUT_SECONDS = 15.0
REUSE_TIMEOUT_SECONDS = 5.0
LOG_FILE_NAME = "app.log"
LOG_MAX_BYTES = 2_000_000
LOG_BACKUP_COUNT = 5

_DEVNULL = io.StringIO


class PortError(RuntimeError):
    """A port problem the user can act on; the message is safe to show."""


def port_range() -> range:
    return range(PORT_RANGE_START, PORT_RANGE_END + 1)


def port_range_text() -> str:
    return f"{PORT_RANGE_START}-{PORT_RANGE_END}"


def candidate_ports(explicit: int | None) -> list[int]:
    """An explicit port is the only candidate; otherwise walk the fixed range."""
    if explicit is not None:
        return [explicit]
    return list(port_range())


def parse_port_override(raw: str | None) -> int | None:
    text = (raw or "").strip()
    if not text:
        return None
    try:
        port = int(text)
    except ValueError:
        raise PortError(f"PATCHBAY_PORT 必须是 1-65535 的整数, 收到 {text!r}") from None
    if not 1 <= port <= 65535:
        raise PortError(f"PATCHBAY_PORT 必须是 1-65535 的整数, 收到 {text!r}")
    return port


def bind_listener(port: int) -> socket.socket:
    """Bind and listen now, so a race for the port surfaces before uvicorn starts."""
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if os.name != "nt":
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind((HOST, port))
        listener.listen(128)
    except OSError:
        listener.close()
        raise
    return listener


def open_listener(explicit: int | None) -> tuple[int, socket.socket]:
    for port in candidate_ports(explicit):
        try:
            return port, bind_listener(port)
        except OSError:
            continue
    if explicit is not None:
        raise PortError(f"端口 {explicit} 已被占用; PATCHBAY_PORT 指定端口时不会自动改用其它端口")
    raise PortError(
        f"端口 {port_range_text()} 全部被占用; "
        "请关闭其它 Patchbay 或占用这些端口的程序后重试, 或用 PATCHBAY_PORT 指定其它端口"
    )


class InstanceLock:
    """Cross-process lock that dies with its owner, so it is never stale."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._handle: BinaryIO | None = None

    def acquire(self) -> bool:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle = self.path.open("a+b")
        try:
            # Byte 0 is the locked region. Writing to it would fail while another
            # instance holds the lock, and that failure must read as "locked".
            handle.seek(0)
            if os.name == "nt":
                msvcrt = importlib.import_module("msvcrt")

                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                # importlib, not "import fcntl": under a win32 mypy target the typeshed
                # fcntl exists but every name in it is platform-guarded, so a plain
                # import turns flock/LOCK_* into attr-defined errors.
                fcntl = importlib.import_module("fcntl")
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            with contextlib.suppress(OSError):
                handle.close()
            return False
        self._handle = handle
        return True

    def release(self) -> None:
        handle = self._handle
        self._handle = None
        if handle is None:
            return
        try:
            if os.name == "nt":
                msvcrt = importlib.import_module("msvcrt")

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl = importlib.import_module("fcntl")
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        finally:
            with contextlib.suppress(OSError):
                handle.close()


class _LogFileHandler(RotatingFileHandler):
    """Marked handler, so a repeated setup_logging() call does not stack loggers."""

    patchbay_file_log = True


def setup_logging(paths: AppPaths) -> Path:
    """Log to `<data>/logs/app.log`; a missing stdio stream must not crash startup."""
    paths.ensure()
    log_file = paths.logs_dir / LOG_FILE_NAME
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    if not any(getattr(handler, "patchbay_file_log", False) for handler in root.handlers):
        handler = _LogFileHandler(
            log_file,
            maxBytes=LOG_MAX_BYTES,
            backupCount=LOG_BACKUP_COUNT,
            encoding="utf-8",
        )
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        root.addHandler(handler)
    if sys.stdout is None:
        sys.stdout = _DEVNULL()
    if sys.stderr is None:
        sys.stderr = _DEVNULL()
    return log_file


def runtime_url(info: RuntimeInfo) -> str:
    """Token travels in the fragment: never in a query string or access log."""
    return f"http://{HOST}:{info.port}/#token={urllib.parse.quote(info.token, safe='')}"


def open_browser(info: RuntimeInfo) -> bool:
    """Open the shell; a broken default browser must not stop the server."""
    try:
        opened = bool(webbrowser.open(runtime_url(info)))
    except Exception:
        opened = False
    if not opened:
        LOGGER.warning(
            "无法自动打开浏览器; 请手动访问 http://%s:%s/ 并粘贴 runtime.json 里的 token",
            HOST,
            info.port,
        )
    return opened


def _say(message: str) -> None:
    if sys.stderr is not None:
        print(message, file=sys.stderr)


async def _wait_ready(app: FastAPI, serve_task: asyncio.Task[None], seconds: float) -> RuntimeInfo:
    """runtime.json must exist before the browser opens (T4)."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        info = getattr(app.state, "runtime_info", None)
        if isinstance(info, RuntimeInfo):
            return info
        if serve_task.done():
            error = serve_task.exception()
            raise RuntimeError("服务在写出 runtime.json 之前就退出了") from error
        await asyncio.sleep(0.02)
    raise TimeoutError("服务启动超时")


async def _wait_for_shutdown(app: FastAPI, serve_task: asyncio.Task[None]) -> None:
    event = getattr(app.state, "shutdown_event", None)
    if not isinstance(event, asyncio.Event):
        await serve_task
        return
    waiter = asyncio.create_task(event.wait())
    done, _pending = await asyncio.wait({waiter, serve_task}, return_when=asyncio.FIRST_COMPLETED)
    if waiter not in done:
        waiter.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await waiter


async def serve(paths: AppPaths, port: int, listener: socket.socket) -> int:
    app = create_app(port=port)
    config = uvicorn.Config(app, host=HOST, port=port, log_config=None, access_log=True)
    server = uvicorn.Server(config)
    serve_task = asyncio.create_task(server.serve(sockets=[listener]))
    try:
        info = await _wait_ready(app, serve_task, READY_TIMEOUT_SECONDS)
        open_browser(info)
        await _wait_for_shutdown(app, serve_task)
    finally:
        server.should_exit = True
        await asyncio.gather(serve_task, return_exceptions=True)
        current = read_runtime(paths)
        if current is not None and current.port == port:
            clear_runtime(paths)
    return 0


def _reuse_running_instance(paths: AppPaths) -> int:
    """The lock is held: wait briefly for its runtime.json instead of overwriting it."""
    deadline = time.monotonic() + REUSE_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        info = read_runtime(paths)
        if info is not None and runtime_is_alive(info):
            LOGGER.info("另一个实例已在端口 %s 运行, 复用它", info.port)
            open_browser(info)
            return 0
        time.sleep(0.1)
    message = "另一个 Patchbay 正在启动但没有写出 runtime.json; 请稍后重试"
    LOGGER.error("%s", message)
    _say(message)
    return 1


def run() -> int:
    """Start the app and block until shutdown; returns the process exit code."""
    paths = resolve_app_paths()
    setup_logging(paths)
    try:
        explicit = parse_port_override(os.environ.get("PATCHBAY_PORT"))
    except PortError as exc:
        LOGGER.error("%s", exc)
        _say(str(exc))
        return 1

    lock = InstanceLock(paths.lock_file)
    if not lock.acquire():
        return _reuse_running_instance(paths)
    try:
        existing = read_runtime(paths)
        if existing is not None:
            if runtime_is_alive(existing):
                LOGGER.info("已有实例在端口 %s 运行", existing.port)
                open_browser(existing)
                return 0
            clear_runtime(paths)
        try:
            port, listener = open_listener(explicit)
        except PortError as exc:
            LOGGER.error("%s", exc)
            _say(str(exc))
            return 1
        LOGGER.info("listening on http://%s:%s/", HOST, port)
        return asyncio.run(serve(paths, port, listener))
    finally:
        lock.release()


def main() -> int:
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
