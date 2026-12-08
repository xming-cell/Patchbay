"""Supported runtime platform policy."""

from __future__ import annotations

import sys

SUPPORTED_PLATFORMS = ("win32", "linux")


def ensure_supported_platform(platform: str | None = None) -> None:
    current = sys.platform if platform is None else platform
    if current not in SUPPORTED_PLATFORMS:
        name = "macOS" if current == "darwin" else current
        raise RuntimeError(
            f"Patchbay does not support {name}; supported platforms are Windows and Linux."
        )
