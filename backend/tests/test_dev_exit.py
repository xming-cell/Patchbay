"""Dev-only shutdown wake-up (017d, D2-18)."""

from __future__ import annotations

import asyncio
import signal
from types import SimpleNamespace

import pytest

from app import main
from app.core import dev_exit


def test_posix_interrupts_the_process_group() -> None:
    sent: list[tuple[int, int]] = []

    dev_exit.request_process_group_interrupt(
        platform="posix", killer=lambda pid, sig: sent.append((pid, sig))
    )

    assert sent == [(0, signal.SIGINT)]


def test_windows_uses_ctrl_c_event(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(signal, "CTRL_C_EVENT", 1000, raising=False)
    sent: list[tuple[int, int]] = []

    dev_exit.request_process_group_interrupt(
        platform="nt", killer=lambda pid, sig: sent.append((pid, sig))
    )

    assert sent == [(0, 1000)]


def test_is_dev_server_reads_the_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(dev_exit.DEV_ENV, raising=False)
    assert dev_exit.is_dev_server() is False

    monkeypatch.setenv(dev_exit.DEV_ENV, "1")
    assert dev_exit.is_dev_server() is True


def test_watcher_is_not_started_outside_dev(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(dev_exit.DEV_ENV, raising=False)
    app = SimpleNamespace(state=SimpleNamespace(shutdown_event=asyncio.Event()))

    assert main._start_dev_exit_watcher(app) is None


def test_watcher_interrupts_the_group_after_shutdown(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(dev_exit.DEV_ENV, "1")
    monkeypatch.setattr(main, "DEV_EXIT_GRACE_SECONDS", 0)
    calls: list[bool] = []
    monkeypatch.setattr(main, "request_process_group_interrupt", lambda: calls.append(True))
    app = SimpleNamespace(state=SimpleNamespace(shutdown_event=asyncio.Event()))

    async def run() -> None:
        task = main._start_dev_exit_watcher(app)
        assert task is not None
        app.state.shutdown_event.set()
        await task

    asyncio.run(run())

    assert calls == [True]
