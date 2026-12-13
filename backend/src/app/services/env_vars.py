"""Read-only environment variable rules: masking, PATH splitting, export.

The service owns every business decision so the API stays a thin validation and
forwarding layer (rules/backend.md). It never writes the registry.
"""

from __future__ import annotations

import ntpath
import os
import posixpath
import re
import sys
import threading
import time
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import PurePosixPath, PureWindowsPath
from typing import Protocol

from app.core.errors import AppError
from app.repositories.windows_env import EnvSource, RawEnvVar
from app.schemas.env import (
    EnvExport,
    EnvScope,
    EnvScopeName,
    EnvSnapshot,
    EnvSourceName,
    EnvVariable,
    OpenEditorResult,
    OpenPathResult,
    PathEntry,
    RevealedEnvVariable,
)

# Only whole underscore-separated segments count. KEYBOARD_LAYOUT is not a
# secret just because it starts with KEY.
_SECRET_SEGMENT = re.compile(
    r"(?:^|_)(?:KEYS?|TOKENS?|SECRETS?|PASSWORDS?|PASSWD|CREDENTIALS?|AUTH)(?:_|$)",
    re.IGNORECASE,
)
_WINDOWS_VARIABLE = re.compile(r"%([^%]+)%")
_PATH_NAME = "PATH"
_MASK = "••••"
_FULL_MASK = _MASK * 2
_PATH_PROBE_LOCK = threading.Lock()


def wsl_unc_path(distro: str, path: str) -> str:
    return str(
        PureWindowsPath(r"\\wsl.localhost") / distro / PurePosixPath(path).as_posix().lstrip("/")
    )


def is_secret_name(name: str) -> bool:
    return _SECRET_SEGMENT.search(name) is not None


def mask_secret(value: str) -> str:
    """Keep four leading and trailing characters only when that hides enough."""

    if len(value) < 12:
        return _FULL_MASK
    return f"{value[:4]}{_MASK}{value[-4:]}"


def expand_windows_variables(value: str, lookup: Mapping[str, str]) -> str:
    """Expand %NAME% using the registry scopes plus the current process env."""

    def replace(match: re.Match[str]) -> str:
        return lookup.get(match.group(1).upper(), match.group(0))

    expanded = value
    for _ in range(5):
        next_value = _WINDOWS_VARIABLE.sub(replace, expanded)
        if next_value == expanded:
            break
        expanded = next_value
    return expanded


def _bounded_isdir(path: str, deadline: float) -> bool | None:
    if time.monotonic() >= deadline or not _PATH_PROBE_LOCK.acquire(blocking=False):
        return None

    completed = threading.Event()
    result: list[bool] = []
    errors: list[Exception] = []

    def probe() -> None:
        try:
            result.append(os.path.isdir(path))
        except Exception as exc:
            errors.append(exc)
        finally:
            _PATH_PROBE_LOCK.release()
            completed.set()

    worker = threading.Thread(target=probe, daemon=True)
    try:
        worker.start()
    except Exception:
        _PATH_PROBE_LOCK.release()
        raise
    if not completed.wait(timeout=max(0.0, deadline - time.monotonic())):
        return None
    if errors:
        raise errors[0]
    if not result:
        raise RuntimeError("PATH existence probe completed without a result")
    if time.monotonic() >= deadline:
        return None
    return result[0]


def split_path(
    value: str,
    lookup: Mapping[str, str],
    source: EnvSourceName = EnvSourceName.WINDOWS,
    deadline: float | None = None,
    distro: str = "",
) -> tuple[list[PathEntry], int]:
    entries: list[PathEntry] = []
    dropped = 0
    separator = ":" if source is EnvSourceName.WSL else ";"
    seen: set[str] = set()
    for part in value.split(separator):
        if not part.strip():
            dropped += 1
            continue
        expanded = part if source is EnvSourceName.WSL else expand_windows_variables(part, lookup)
        normalize = posixpath.normpath if source is EnvSourceName.WSL else ntpath.normpath
        normalized = normalize(expanded).casefold()
        duplicate = normalized in seen
        seen.add(normalized)
        exists: bool | None = None
        if deadline is not None and time.monotonic() < deadline:
            # Avoid remote UNC/WSL stats: a blocked network mount would outlive the snapshot budget.
            remote_path = source is EnvSourceName.WSL or expanded.startswith(("\\\\", "//"))
            check_path = "" if remote_path else expanded
            if check_path:
                exists = _bounded_isdir(check_path, deadline)
        entries.append(
            PathEntry(
                raw=part,
                expanded=expanded,
                duplicate=duplicate,
                exists=exists,
            )
        )
    return entries, dropped


class WslEnvProbe(Protocol):
    def list_distros(
        self,
        *,
        force: bool = False,
        deadline: float | None = None,
    ) -> list[str]: ...

    def read_env(
        self,
        distro: str,
        *,
        force: bool = False,
        deadline: float | None = None,
    ) -> dict[str, str]: ...


class EnvVarsService:
    def __init__(self, source: EnvSource, wsl: WslEnvProbe | None = None) -> None:
        self._source = source
        self._wsl = wsl

    def snapshot(self, *, refresh: bool = False) -> EnvSnapshot:
        now = datetime.now(UTC)
        if not self._source.supported:
            return EnvSnapshot(
                supported=False,
                platform=sys.platform,
                scopes=[],
                generated_at=now,
                warnings=[],
            )

        raw_scopes = {
            scope: self._read(scope) for scope in (EnvScopeName.USER, EnvScopeName.MACHINE)
        }
        lookup = self._lookup(raw_scopes)
        warnings: list[str] = []
        wsl_scopes: list[tuple[str, list[RawEnvVar]]] = []
        deadline = time.monotonic() + 3.0
        if self._wsl is not None:
            try:
                distros = self._wsl.list_distros(
                    force=refresh,
                    deadline=deadline,
                )
            except Exception:
                distros = []
                warnings.append("无法读取 WSL 发行版,已继续显示 Windows 环境变量")
            for distro in distros:
                try:
                    values = self._wsl.read_env(
                        distro,
                        force=refresh,
                        deadline=deadline,
                    )
                except Exception as exc:
                    warnings.append(f"读取 WSL {distro} 环境变量失败: {exc}")
                    continue
                raws = [RawEnvVar(name=name, value=value) for name, value in values.items()]
                wsl_scopes.append((distro, raws))
        path_deadline = time.monotonic() + 0.5
        scopes = [
            self._build_scope(scope, raw_scopes[scope], lookup, path_deadline=path_deadline)
            for scope in (EnvScopeName.USER, EnvScopeName.MACHINE)
        ]
        for distro, raws in wsl_scopes:
            wsl_lookup = dict(lookup)
            wsl_lookup.update(
                {
                    raw.name.upper(): _FULL_MASK if is_secret_name(raw.name) else raw.value
                    for raw in raws
                }
            )
            scopes.append(
                self._build_scope(
                    EnvScopeName.WSL,
                    raws,
                    wsl_lookup,
                    source=EnvSourceName.WSL,
                    distro=distro,
                    path_deadline=path_deadline,
                )
            )
        return EnvSnapshot(
            supported=True,
            platform=sys.platform,
            scopes=scopes,
            generated_at=now,
            warnings=warnings,
        )

    def export(self) -> EnvExport:
        snapshot = self.snapshot()
        return EnvExport(
            supported=snapshot.supported,
            exported_at=snapshot.generated_at,
            values_revealed=False,
            platform=snapshot.platform,
            scopes=snapshot.scopes,
        )

    def reveal(
        self,
        scope: EnvScopeName,
        name: str,
        source: EnvSourceName = EnvSourceName.WINDOWS,
        distro: str = "",
    ) -> RevealedEnvVariable:
        if source is EnvSourceName.WSL:
            if self._wsl is None:
                raise AppError(
                    "env_unsupported",
                    "当前系统不支持读取 WSL 环境变量",
                    status_code=400,
                )
            if not distro:
                raise AppError(
                    "env_var_not_found",
                    "缺少 WSL 发行版",
                    status_code=404,
                )
            wanted = name.casefold()
            values = self._wsl.read_env(distro)
            for raw_name, raw_value in values.items():
                if raw_name.casefold() != wanted:
                    continue
                if not is_secret_name(raw_name):
                    raise AppError(
                        "env_not_secret",
                        "该变量不是密钥, 列表中已显示明文",
                        status_code=400,
                    )
                return RevealedEnvVariable(name=raw_name, value=raw_value)
            raise AppError("env_var_not_found", "环境变量不存在", status_code=404)

        if not self._source.supported:
            raise AppError(
                "env_unsupported",
                "当前系统不支持读取 Windows 环境变量",
                status_code=400,
            )
        wanted = name.casefold()
        for raw in self._read(scope):
            if raw.name.casefold() != wanted:
                continue
            if not is_secret_name(raw.name):
                raise AppError(
                    "env_not_secret",
                    "该变量不是密钥, 列表中已显示明文",
                    status_code=400,
                )
            return RevealedEnvVariable(name=raw.name, value=raw.value)
        raise AppError("env_var_not_found", "环境变量不存在", status_code=404)

    def open_editor(self) -> OpenEditorResult:
        if not self._source.supported:
            return OpenEditorResult(
                opened=False,
                fallback=True,
                message="当前系统不是 Windows, 无法打开系统环境变量对话框。请按教程手动修改。",
            )
        try:
            self._source.open_editor()
        except OSError as exc:
            return OpenEditorResult(
                opened=False,
                fallback=True,
                message=f"打开系统环境变量对话框失败: {exc}。请按教程手动修改。",
            )
        return OpenEditorResult(
            opened=True,
            fallback=False,
            message="已打开 Windows 环境变量对话框; 修改后新启动的程序才会生效。",
        )

    def open_path(
        self,
        path: str,
        source: EnvSourceName = EnvSourceName.WINDOWS,
        distro: str = "",
    ) -> OpenPathResult:
        if not self._source.supported:
            raise AppError(
                "env_unsupported",
                "当前系统不支持打开环境变量目录",
                status_code=400,
            )
        if "\0" in path:
            raise AppError("env_path_invalid", "目录路径无效", status_code=400)
        if source is EnvSourceName.WSL:
            if (
                not distro
                or "/" in distro
                or "\\" in distro
                or not PurePosixPath(path).is_absolute()
            ):
                raise AppError("env_path_invalid", "WSL 目录路径无效", status_code=400)
            path = wsl_unc_path(distro, path)
        elif not PureWindowsPath(path).is_absolute():
            raise AppError("env_path_invalid", "目录路径必须是绝对路径", status_code=400)
        try:
            self._source.open_path(path)
        except OSError as exc:
            raise AppError(
                "env_path_open_failed",
                f"打开环境变量目录失败: {exc}",
                status_code=500,
            ) from exc
        return OpenPathResult(opened=True, message="已在资源管理器中打开目录。")

    def _read(self, scope: EnvScopeName) -> list[RawEnvVar]:
        try:
            return self._source.read(scope)
        except OSError as exc:
            label = "用户" if scope is EnvScopeName.USER else "系统"
            raise AppError(
                "env_read_failed",
                f"读取{label}环境变量失败: {exc}",
                status_code=500,
            ) from exc

    @staticmethod
    def _lookup(raw_scopes: Mapping[EnvScopeName, list[RawEnvVar]]) -> dict[str, str]:
        lookup = {
            name.upper(): _FULL_MASK if is_secret_name(name) else value
            for name, value in os.environ.items()
        }
        for raws in raw_scopes.values():
            for raw in raws:
                lookup[raw.name.upper()] = _FULL_MASK if is_secret_name(raw.name) else raw.value
        return lookup

    @staticmethod
    def _build_scope(
        scope: EnvScopeName,
        raws: list[RawEnvVar],
        lookup: Mapping[str, str],
        source: EnvSourceName = EnvSourceName.WINDOWS,
        distro: str = "",
        path_deadline: float | None = None,
    ) -> EnvScope:
        variables: list[EnvVariable] = []
        warnings: list[str] = []
        for raw in sorted(raws, key=lambda item: (item.name.casefold(), item.name)):
            secret = is_secret_name(raw.name)
            entries: list[PathEntry] = []
            expanded_value = (
                raw.value
                if source is EnvSourceName.WSL
                else expand_windows_variables(raw.value, lookup)
            )
            if raw.name.upper() == _PATH_NAME:
                entries, dropped = split_path(
                    raw.value,
                    lookup,
                    source=source,
                    deadline=path_deadline,
                    distro=distro,
                )
                if dropped:
                    warnings.append(f"PATH 中有 {dropped} 个空条目已忽略")
            variables.append(
                EnvVariable(
                    name=raw.name,
                    value=mask_secret(raw.value) if secret else raw.value,
                    expanded_value=mask_secret(expanded_value) if secret else expanded_value,
                    is_secret=secret,
                    registry_type=raw.registry_type,
                    entries=entries,
                )
            )
        return EnvScope(
            scope=scope,
            variables=variables,
            warnings=warnings,
            source=source,
            distro=distro,
        )
