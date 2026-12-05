"""Filesystem layout for Patchbay user data.

The product target is Windows (`%LOCALAPPDATA%\\patchbay`), but the repository is
also exercised on POSIX in CI and by contributors. `PATCHBAY_HOME` is the supported
override (spec T2); `PATCHBAY_DATA_DIR` is accepted as a compatibility alias for
ADR-017 and tests.
"""

import contextlib
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

APP_DIR_NAME = "patchbay"
HOME_ENV = "PATCHBAY_HOME"
LEGACY_DATA_DIR_ENV = "PATCHBAY_DATA_DIR"


@dataclass(frozen=True)
class AppPaths:
    """All app-owned paths derive from a single writable root."""

    root: Path

    @property
    def config_file(self) -> Path:
        return self.root / "config.json"

    @property
    def runtime_file(self) -> Path:
        return self.root / "runtime.json"

    @property
    def lock_file(self) -> Path:
        """Single-instance lock; the OS releases it when the process dies."""
        return self.root / "instance.lock"

    @property
    def claude_dir(self) -> Path:
        return self.root / "claude"

    @property
    def sessions_dir(self) -> Path:
        return self.root / "sessions"

    @property
    def secrets_dir(self) -> Path:
        return self.root / "secrets"

    @property
    def logs_dir(self) -> Path:
        return self.root / "logs"

    @property
    def doctor_dir(self) -> Path:
        return self.root / "doctor"

    @property
    def history_dir(self) -> Path:
        return self.root / "history"

    @property
    def history_db_file(self) -> Path:
        return self.history_dir / "history.db"

    def ensure(self) -> None:
        for directory in (
            self.root,
            self.claude_dir,
            self.sessions_dir,
            self.secrets_dir,
            self.logs_dir,
            self.doctor_dir,
            self.history_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)


def default_root() -> Path:
    """Resolve the writable data root without touching the filesystem."""
    override = os.environ.get(HOME_ENV) or os.environ.get(LEGACY_DATA_DIR_ENV)
    if override:
        return Path(override).expanduser()
    if os.name == "nt":
        local_app_data = os.environ.get("LOCALAPPDATA")
        base = Path(local_app_data) if local_app_data else Path.home() / "AppData" / "Local"
        return base / APP_DIR_NAME
    xdg_data_home = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg_data_home) if xdg_data_home else Path.home() / ".local" / "share"
    return base / APP_DIR_NAME


def resolve_app_paths() -> AppPaths:
    """Paths for the current process; call per app creation, not at import time."""
    return AppPaths(default_root())


def write_text_atomic(path: Path, text: str, *, mode: int = 0o600) -> None:
    """Write UTF-8 text through a sibling temp file plus `os.replace`."""
    path.parent.mkdir(parents=True, exist_ok=True)
    file_descriptor, temp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=path.parent,
    )
    try:
        with os.fdopen(file_descriptor, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        with contextlib.suppress(OSError):
            # Windows only honours a subset of chmod bits; the file is still
            # created inside the user-private app data directory.
            os.chmod(temp_name, mode)
        os.replace(temp_name, path)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(temp_name)
        raise
