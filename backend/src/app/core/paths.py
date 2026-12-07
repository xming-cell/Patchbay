"""Filesystem layout for Patchbay user data.

The product target is Windows (`%LOCALAPPDATA%\\patchbay`), but the repository is
also exercised on POSIX in CI and by contributors. `PATCHBAY_HOME` is the supported
override (spec T2); `PATCHBAY_DATA_DIR` is accepted as a compatibility alias for
ADR-017 and tests.

A locked-down Windows machine may deny `python.exe` write access to the user profile
(controlled-folder protection and similar). Writing there used to spin inside
`tempfile.mkstemp` through thousands of retries before failing, so startup looked
hung. `write_text_atomic` now reports a `DataRootError` on the first failed open,
and the default root falls back to the checkout-local `.patchbay-data` directory
when the user profile is not writable.
"""

import contextlib
import os
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

APP_DIR_NAME = "patchbay"
HOME_ENV = "PATCHBAY_HOME"
LEGACY_DATA_DIR_ENV = "PATCHBAY_DATA_DIR"
FALLBACK_DIR_NAME = ".patchbay-data"


class DataRootError(OSError):
    """The data root cannot be created or written to.

    Subclasses `OSError` so the existing `except OSError` translation in the
    repositories keeps wrapping it into a proper `AppError`, while startup paths
    that do not catch anything still get the readable Chinese message.
    """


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
            try:
                directory.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                raise DataRootError(_unwritable_message(self.root)) from exc


def _unwritable_message(directory: Path) -> str:
    return f"数据目录不可写: {directory}; 请把环境变量 {HOME_ENV} 指向一个可写目录后重启 Patchbay."


def _probe_writable(directory: Path) -> bool:
    """Create and remove one probe file; never use tempfile (it retries silently)."""
    try:
        directory.mkdir(parents=True, exist_ok=True)
        probe = directory / f".write-probe-{uuid.uuid4().hex}"
        file_descriptor = os.open(probe, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except OSError:
        return False
    try:
        os.close(file_descriptor)
    except OSError:
        return False
    finally:
        with contextlib.suppress(OSError):
            os.unlink(probe)
    return True


def _checkout_root() -> Path | None:
    """The repository root when running from a source checkout, else None."""
    for candidate in Path(__file__).resolve().parents:
        if (candidate / "pyproject.toml").is_file():
            return candidate
    return None


def choose_windows_root(
    local_app_data: Path,
    checkout: Path | None,
    *,
    writable: Callable[[Path], bool] = _probe_writable,
) -> Path:
    """Prefer `%LOCALAPPDATA%\\patchbay`; fall back to the checkout-local data dir."""
    primary = local_app_data / APP_DIR_NAME
    if writable(primary):
        return primary
    if checkout is not None:
        return checkout / FALLBACK_DIR_NAME
    return primary


def default_root() -> Path:
    """Resolve the data root, probing writability on Windows."""
    override = os.environ.get(HOME_ENV) or os.environ.get(LEGACY_DATA_DIR_ENV)
    if override:
        return Path(override).expanduser()
    if os.name == "nt":
        local_app_data = os.environ.get("LOCALAPPDATA")
        base = Path(local_app_data) if local_app_data else Path.home() / "AppData" / "Local"
        return choose_windows_root(base, _checkout_root())
    xdg_data_home = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg_data_home) if xdg_data_home else Path.home() / ".local" / "share"
    return base / APP_DIR_NAME


def resolve_app_paths() -> AppPaths:
    """Paths for the current process; call per app creation, not at import time."""
    return AppPaths(default_root())


def write_text_atomic(path: Path, text: str, *, mode: int = 0o600) -> None:
    """Write UTF-8 text through a sibling temp file plus `os.replace`."""
    directory = path.parent
    try:
        directory.mkdir(parents=True, exist_ok=True)
        temp_name = directory / f".{path.name}.{uuid.uuid4().hex}.tmp"
        file_descriptor = os.open(temp_name, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except OSError as exc:
        raise DataRootError(_unwritable_message(directory)) from exc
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
