"""Single source of truth for the product version and run mode.

`pyproject.toml`, `/api/app/version` and the packaging script all read this
module, so a release bumps one string (ADR-030).
"""

from __future__ import annotations

import sys

PRODUCT_NAME = "Patchbay"
__version__ = "0.1.0"


def is_frozen() -> bool:
    """True inside a PyInstaller bundle (`--onedir` sets `sys.frozen`)."""
    return bool(getattr(sys, "frozen", False))


def bundled_root() -> str | None:
    """Directory PyInstaller unpacked the bundle into; None in development."""
    root = getattr(sys, "_MEIPASS", None)
    return str(root) if root else None
