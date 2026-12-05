"""Entry point for the PyInstaller bundle and for `python patchbay_entry.py`.

The bundle is started by this file; a checkout can use it too, which keeps the
frozen and development code paths identical (T5/T6).
"""

from __future__ import annotations

import sys
from pathlib import Path


def _ensure_source_root() -> None:
    """Let `python patchbay_entry.py` work from a checkout without installing."""
    source = Path(__file__).resolve().parent / "src"
    if source.is_dir() and str(source) not in sys.path:
        sys.path.insert(0, str(source))


def main() -> int:
    _ensure_source_root()
    from app.launcher import run

    return run()


if __name__ == "__main__":
    raise SystemExit(main())
