"""Read-only environment variable rules: masking, PATH splitting, export.

The service owns every business decision so the API stays a thin validation and
forwarding layer (rules/backend.md). It never writes the registry.
"""

from __future__ import annotations

import os
import re
import sys
import time
from collections.abc import Mapping
from datetime import UTC, datetime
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


def split_path(value: str, lookup: Mapping[str, str]) -> tuple[list[PathEntry], int]:
    entries: list[PathEntry] = []
    dropped = 0
    for part in value.split(";"):
        if not part.strip():
            dropped += 1
            continue
        entries.append(PathEntry(raw=part, expanded=expand_windows_variables(part, lookup)))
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
        scopes = [
            self._build_scope(scope, raw_scopes[scope], lookup)
            for scope in (EnvScopeName.USER, EnvScopeName.MACHINE)
        ]
        warnings: list[str] = []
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
                wsl_lookup = dict(lookup)
                wsl_lookup.update({raw.name.upper(): raw.value for raw in raws})
                scopes.append(
                    self._build_scope(
                        EnvScopeName.WSL,
                        raws,
                        wsl_lookup,
                        source=EnvSourceName.WSL,
                        distro=distro,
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
        lookup = {name.upper(): value for name, value in os.environ.items()}
        for raws in raw_scopes.values():
            for raw in raws:
                lookup[raw.name.upper()] = raw.value
        return lookup

    @staticmethod
    def _build_scope(
        scope: EnvScopeName,
        raws: list[RawEnvVar],
        lookup: Mapping[str, str],
        source: EnvSourceName = EnvSourceName.WINDOWS,
        distro: str = "",
    ) -> EnvScope:
        variables: list[EnvVariable] = []
        warnings: list[str] = []
        for raw in sorted(raws, key=lambda item: (item.name.casefold(), item.name)):
            secret = is_secret_name(raw.name)
            entries: list[PathEntry] = []
            if raw.name.upper() == _PATH_NAME:
                entries, dropped = split_path(raw.value, lookup)
                if dropped:
                    warnings.append(f"PATH 中有 {dropped} 个空条目已忽略")
            variables.append(
                EnvVariable(
                    name=raw.name,
                    value=mask_secret(raw.value) if secret else raw.value,
                    is_secret=secret,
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
