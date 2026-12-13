"""OS boundary for environment variables and the native Windows editor.

The registry is read-only. Nothing in this module writes a value, calls setx or
requests elevation (ADR-010); the native dialog is the only mutation path and it
runs in a separate Windows process.
"""

from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass
from typing import Protocol

from app.schemas.env import EnvScopeName

USER_ENVIRONMENT_KEY = "Environment"
MACHINE_ENVIRONMENT_KEY = r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"
EDITOR_ARGV = ("rundll32.exe", "sysdm.cpl,EditEnvironmentVariables")


@dataclass(frozen=True, slots=True)
class RawEnvVar:
    name: str
    value: str
    registry_type: str | None = None


class EnvSource(Protocol):
    """Injectable boundary so tests never touch a real registry."""

    supported: bool

    def read(self, scope: EnvScopeName) -> list[RawEnvVar]: ...

    def open_editor(self) -> None: ...

    def open_path(self, path: str) -> None: ...


class UnsupportedEnvSource:
    """Non-Windows fallback: the page renders a tutorial instead of a table."""

    supported = False

    def read(self, scope: EnvScopeName) -> list[RawEnvVar]:
        return []

    def open_editor(self) -> None:
        raise OSError("当前系统不是 Windows")

    def open_path(self, path: str) -> None:
        del path
        raise OSError("当前系统不是 Windows")


class WindowsEnvSource:
    supported = True

    def read(self, scope: EnvScopeName) -> list[RawEnvVar]:
        if sys.platform != "win32":
            raise OSError("当前系统不是 Windows")
        import winreg

        if scope is EnvScopeName.MACHINE:
            root, path = winreg.HKEY_LOCAL_MACHINE, MACHINE_ENVIRONMENT_KEY
        else:
            root, path = winreg.HKEY_CURRENT_USER, USER_ENVIRONMENT_KEY

        try:
            key = winreg.OpenKey(root, path, 0, winreg.KEY_READ)
        except FileNotFoundError:
            return []

        with key:
            values: list[RawEnvVar] = []
            type_names = {
                getattr(winreg, attribute): attribute
                for attribute in dir(winreg)
                if attribute.startswith("REG_") and isinstance(getattr(winreg, attribute), int)
            }
            index = 0
            while True:
                try:
                    name, value, kind = winreg.EnumValue(key, index)
                except OSError:
                    break
                index += 1
                if isinstance(name, str) and isinstance(value, str):
                    values.append(
                        RawEnvVar(
                            name=name,
                            value=value,
                            registry_type=type_names.get(kind, f"REG_TYPE_{kind}"),
                        )
                    )
            return values

    def open_editor(self) -> None:
        subprocess.Popen(
            list(EDITOR_ARGV),
            shell=False,
            close_fds=True,
        )

    def open_path(self, path: str) -> None:
        subprocess.Popen(
            ["explorer.exe", path],
            shell=False,
            close_fds=True,
        )


def default_env_source() -> EnvSource:
    if sys.platform == "win32":
        return WindowsEnvSource()
    return UnsupportedEnvSource()
