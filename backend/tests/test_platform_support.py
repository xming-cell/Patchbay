from __future__ import annotations

import asyncio

import pytest
from fastapi import FastAPI

from app import main
from app.core import platform_support
from app.core.platform_support import ensure_supported_platform


@pytest.mark.parametrize("platform", ["win32", "linux"])
def test_supported_platforms_are_allowed(platform: str) -> None:
    ensure_supported_platform(platform)


@pytest.mark.parametrize(
    ("platform", "name"),
    [("darwin", "macOS"), ("freebsd", "freebsd")],
)
def test_unsupported_platforms_are_rejected(platform: str, name: str) -> None:
    with pytest.raises(RuntimeError, match=f"does not support {name}"):
        ensure_supported_platform(platform)


def test_application_lifespan_rejects_macos(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(platform_support.sys, "platform", "darwin")

    async def start() -> None:
        async with main.lifespan(FastAPI()):
            pass

    with pytest.raises(RuntimeError, match="does not support macOS"):
        asyncio.run(start())
