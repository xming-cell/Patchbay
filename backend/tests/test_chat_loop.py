"""Event-loop capability check and the dev loop factory (013)."""

from __future__ import annotations

import asyncio

import pytest

from app.core.errors import AppError
from app.dev import proactor_loop_factory
from app.services.chat_process import ensure_subprocess_capable_loop


def _new_loop() -> asyncio.AbstractEventLoop:
    return asyncio.new_event_loop()


def test_windows_selector_loop_is_rejected() -> None:
    loop = _new_loop()
    try:
        with pytest.raises(AppError) as info:
            ensure_subprocess_capable_loop(loop, platform="win32")
    finally:
        loop.close()
    assert info.value.code == "chat_loop_unsupported"
    assert "--reload" in info.value.message
    assert "python -m app.dev" in info.value.message


def test_posix_selector_loop_is_allowed() -> None:
    loop = _new_loop()
    try:
        ensure_subprocess_capable_loop(loop, platform="linux")
        ensure_subprocess_capable_loop(loop, platform="darwin")
    finally:
        loop.close()


def test_windows_non_selector_loop_is_allowed() -> None:
    # Proactor 只在 Windows 上存在; 这里用「不是 Selector」代表放行那一支.
    ensure_subprocess_capable_loop(object(), platform="win32")


def test_factory_returns_an_event_loop() -> None:
    loop = proactor_loop_factory()
    try:
        assert isinstance(loop, asyncio.AbstractEventLoop)
        assert not loop.is_closed()
    finally:
        loop.close()
