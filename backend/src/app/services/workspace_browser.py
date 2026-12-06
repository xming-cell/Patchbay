"""Safe directory browsing for the chat workspace picker.

The browser never accepts a relative path: the caller must first land on a
shortcut/home directory, then descend by absolute paths returned by this
service. Only directories are listed, and a permission failure is reported as
403 instead of leaking the underlying OS error.
"""

from __future__ import annotations

import os
import stat
from collections.abc import Callable
from pathlib import Path
from typing import cast

from app.core.errors import AppError
from app.schemas.workspace import WorkspaceEntry, WorkspaceListing, WorkspaceShortcut


def _is_directory(path: Path) -> bool:
    try:
        info = path.stat()
    except PermissionError:
        raise AppError(
            "workspace_access_denied",
            f"没有权限读取目录: {path}",
            status_code=403,
        ) from None
    except OSError:
        return False
    return stat.S_ISDIR(info.st_mode)


class WorkspaceBrowser:
    """List directories below an injected home, with root/drive shortcuts."""

    def __init__(self, home: Path | None = None) -> None:
        self._home = (home if home is not None else Path.home()).expanduser().resolve()

    @property
    def home(self) -> Path:
        return self._home

    def list_directory(
        self, path: str | None = None, *, include_files: bool = False
    ) -> WorkspaceListing:
        target = self._resolve(path)
        if not _is_directory(target):
            raise AppError(
                "workspace_path_invalid",
                f"工作区路径不存在或不是目录: {target}",
                status_code=400,
            )
        try:
            children = list(target.iterdir())
        except PermissionError:
            raise AppError(
                "workspace_access_denied",
                f"没有权限读取目录: {target}",
                status_code=403,
            ) from None
        except OSError as exc:
            raise AppError(
                "workspace_path_invalid",
                f"无法读取目录: {target} ({exc})",
                status_code=400,
            ) from exc

        entries: list[WorkspaceEntry] = []
        for child in children:
            try:
                is_dir = child.is_dir()
                is_file = child.is_file()
            except OSError:
                continue
            if is_dir:
                entries.append(WorkspaceEntry(name=child.name, path=str(child), kind="dir"))
            elif include_files and is_file:
                entries.append(WorkspaceEntry(name=child.name, path=str(child), kind="file"))
        entries.sort(key=lambda entry: (entry.kind != "dir", entry.name.casefold()))

        return WorkspaceListing(
            path=str(target),
            parent=None if target.parent == target else str(target.parent),
            entries=entries,
            shortcuts=self._shortcuts(),
        )

    def _resolve(self, raw: str | None) -> Path:
        value = (raw or "").strip()
        if value in {"", "~"}:
            return self._home
        if value.startswith("~/") or value.startswith("~\\"):
            suffix = value[2:]
            return (self._home / suffix).resolve()
        if value.startswith("~"):
            raise AppError(
                "workspace_path_invalid",
                f"不支持的工作区路径: {raw}",
                status_code=400,
            )
        candidate = Path(value)
        if not candidate.is_absolute():
            raise AppError(
                "workspace_path_invalid",
                f"工作区路径必须是绝对路径: {raw}",
                status_code=400,
            )
        try:
            return candidate.resolve()
        except OSError as exc:
            raise AppError(
                "workspace_path_invalid",
                f"无法解析工作区路径: {raw} ({exc})",
                status_code=400,
            ) from exc

    def _shortcuts(self) -> list[WorkspaceShortcut]:
        items: list[WorkspaceShortcut] = [WorkspaceShortcut(name="主目录", path=str(self._home))]
        seen = {str(self._home).casefold()}
        roots: list[tuple[str, Path]] = []
        if os.name == "nt":
            listdrives = getattr(os, "listdrives", None)
            if callable(listdrives):
                drives = cast(Callable[[], list[str]], listdrives)()
                roots.extend((drive, Path(drive)) for drive in drives)
        if not roots:
            roots.append(("根目录", Path(self._home.anchor or os.sep)))
        for name, path in roots:
            key = str(path).casefold()
            if key in seen:
                continue
            seen.add(key)
            items.append(WorkspaceShortcut(name=name, path=str(path)))
        return items
