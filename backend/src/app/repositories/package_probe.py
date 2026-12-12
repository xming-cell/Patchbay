"""Read-only probes for installed global packages and developer tools."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from app.repositories.wsl_probe import WslCliProbe
from app.schemas.packages import PackageManager, PackageManagerState, PackageRow

_PYTHON_LIST_SCRIPT = (
    "import importlib.metadata as m,json;"
    "print(json.dumps([{'name':d.metadata.get('Name') or d.name,"
    "'version':d.version,'install_location':str(d.locate_file(''))}"
    " for d in m.distributions()],ensure_ascii=False))"
)


@dataclass(frozen=True)
class ManagerProbeResult:
    manager: PackageManager
    state: PackageManagerState
    packages: list[PackageRow]
    message: str = ""


class WslPackageRunner(Protocol):
    def list_distros(
        self,
        *,
        force: bool = False,
        deadline: float | None = None,
    ) -> list[str]: ...

    def run(self, distro: str, argv: list[str], deadline: float) -> str | None: ...


class WslPackageProbe:
    CACHE_TTL_SECONDS = 30.0

    def __init__(self, runner: WslPackageRunner | None = None) -> None:
        self._runner = runner if runner is not None else WslCliProbe()
        self._cache: dict[tuple[str, PackageManager], tuple[float, ManagerProbeResult]] = {}

    def list_distros(
        self,
        *,
        force: bool = False,
        deadline: float | None = None,
    ) -> list[str]:
        return self._runner.list_distros(force=force, deadline=deadline)

    def probe(
        self,
        distro: str,
        manager: PackageManager,
        deadline: float,
        *,
        force: bool = False,
    ) -> ManagerProbeResult:
        key = (distro, manager)
        now = time.monotonic()
        cached = self._cache.get(key)
        if not force and cached is not None and cached[0] > now:
            return cached[1]
        if manager in {PackageManager.WINGET, PackageManager.SCOOP}:
            result = ManagerProbeResult(
                manager,
                PackageManagerState.NOT_INSTALLED,
                [],
                "未安装",
            )
            if result.state is not PackageManagerState.ERROR:
                self._cache[key] = (now + self.CACHE_TTL_SECONDS, result)
            return result
        try:
            packages = self._probe_manager(distro, manager, deadline)
        except subprocess.TimeoutExpired:
            result = ManagerProbeResult(manager, PackageManagerState.ERROR, [], "读取超时,请重试")
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            detail = str(exc).strip()
            result = ManagerProbeResult(
                manager,
                PackageManagerState.ERROR,
                [],
                detail[:240] or "读取失败,请重试",
            )
        else:
            result = ManagerProbeResult(manager, PackageManagerState.AVAILABLE, packages)
        result = ManagerProbeResult(
            manager=result.manager,
            state=result.state,
            packages=[
                package.model_copy(
                    update={
                        "source": "wsl",
                        "distro": distro,
                    }
                )
                for package in result.packages
            ],
            message=result.message,
        )
        self._cache[key] = (now + self.CACHE_TTL_SECONDS, result)
        return result

    def _probe_manager(
        self,
        distro: str,
        manager: PackageManager,
        deadline: float,
    ) -> list[PackageRow]:
        if manager in {PackageManager.WINGET, PackageManager.SCOOP}:
            return []
        if manager is PackageManager.NPM:
            return self._npm(distro, deadline)
        if manager is PackageManager.PNPM:
            return self._pnpm(distro, deadline)
        if manager is PackageManager.YARN:
            return self._yarn(distro, deadline)
        if manager is PackageManager.PIP:
            return self._pip(distro, deadline)
        if manager is PackageManager.UV:
            return self._uv(distro, deadline)
        if manager is PackageManager.CARGO:
            return self._cargo(distro, deadline)
        return self._go(distro, deadline)

    def _run(self, distro: str, argv: list[str], deadline: float) -> str:
        output = self._runner.run(distro, argv, deadline)
        if output is None:
            raise subprocess.TimeoutExpired(argv, max(0.05, deadline - time.monotonic()))
        return output

    def _npm(self, distro: str, deadline: float) -> list[PackageRow]:
        root = self._run(distro, ["npm", "root", "--global"], deadline).strip()
        listed = self._run(
            distro,
            ["npm", "ls", "--global", "--depth=0", "--json"],
            deadline,
        )
        payload = json.loads(listed)
        dependencies = payload.get("dependencies", {}) if isinstance(payload, dict) else {}
        if not isinstance(dependencies, dict):
            raise ValueError("npm 返回的依赖列表格式不正确")
        return [
            PackageRow(
                name=name,
                version=str(metadata.get("version", "")),
                manager=PackageManager.NPM,
                install_location=str(metadata.get("path") or f"{root}/{name}"),
            )
            for name, metadata in dependencies.items()
            if isinstance(name, str) and isinstance(metadata, dict)
        ]

    def _pnpm(self, distro: str, deadline: float) -> list[PackageRow]:
        listed = self._run(
            distro,
            ["pnpm", "list", "--global", "--depth=0", "--json"],
            deadline,
        )
        payload = json.loads(listed)
        entries = payload if isinstance(payload, list) else [payload]
        rows: list[PackageRow] = []
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            dependencies = entry.get("dependencies", {})
            if isinstance(dependencies, dict):
                for name, metadata in dependencies.items():
                    if isinstance(name, str) and isinstance(metadata, dict):
                        rows.append(
                            PackageRow(
                                name=name,
                                version=str(metadata.get("version", "")),
                                manager=PackageManager.PNPM,
                                install_location=str(metadata.get("path") or ""),
                            )
                        )
        return rows

    def _yarn(self, distro: str, deadline: float) -> list[PackageRow]:
        output = self._run(distro, ["yarn", "global", "list", "--json"], deadline)
        rows: list[PackageRow] = []
        for line in output.splitlines():
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(payload, dict) or payload.get("type") != "tree":
                continue
            data = payload.get("data")
            if not isinstance(data, dict):
                continue
            trees = data.get("trees", [])
            if not isinstance(trees, list):
                continue
            for tree in trees:
                if not isinstance(tree, dict):
                    continue
                name_version = str(tree.get("name", ""))
                name, separator, version = name_version.rpartition("@")
                if not separator:
                    name, version = name_version, ""
                rows.append(
                    PackageRow(
                        name=name,
                        version=version,
                        manager=PackageManager.YARN,
                        install_location="",
                    )
                )
        return rows

    def _pip(self, distro: str, deadline: float) -> list[PackageRow]:
        script = _PYTHON_LIST_SCRIPT
        output = self._run(distro, ["python3", "-c", script], deadline)
        payload = json.loads(output)
        if not isinstance(payload, list):
            raise ValueError("Python 返回的包列表格式不正确")
        return [
            PackageRow(
                name=str(item["name"]),
                version=str(item["version"]),
                manager=PackageManager.PIP,
                install_location=str(item["install_location"]),
            )
            for item in payload
            if isinstance(item, dict)
            and isinstance(item.get("name"), str)
            and isinstance(item.get("version"), str)
        ]

    def _uv(self, distro: str, deadline: float) -> list[PackageRow]:
        output = self._run(distro, ["uv", "tool", "list", "--show-paths"], deadline)
        rows: list[PackageRow] = []
        current_name = ""
        current_version = ""
        location = ""
        for line in output.splitlines():
            if re.match(r"^[^\s].*\s+v[^ ]+$", line):
                match = re.match(r"^([^ ]+)\s+v([^ ]+)", line)
                if match:
                    current_name, current_version = match.group(1), match.group(2)
            match = re.search(r"tool environment:\s*(.+)$", line)
            if match:
                location = match.group(1).strip()
            if current_name and location:
                rows.append(
                    PackageRow(
                        name=current_name,
                        version=current_version,
                        manager=PackageManager.UV,
                        install_location=location,
                    )
                )
                current_name = ""
                current_version = ""
                location = ""
        return rows

    def _cargo(self, distro: str, deadline: float) -> list[PackageRow]:
        output = self._run(distro, ["cargo", "install", "--list"], deadline)
        rows: list[PackageRow] = []
        for line in output.splitlines():
            match = re.match(r"^([^\s]+)\s+v([^:]+):", line)
            if match:
                rows.append(
                    PackageRow(
                        name=match.group(1),
                        version=match.group(2),
                        manager=PackageManager.CARGO,
                        install_location="",
                    )
                )
        return rows

    def _go(self, distro: str, deadline: float) -> list[PackageRow]:
        gopath = self._run(distro, ["go", "env", "GOPATH"], deadline).strip()
        if not gopath:
            return []
        output = self._run(distro, ["ls", "-1", f"{gopath}/bin"], deadline)
        return [
            PackageRow(
                name=name,
                version="",
                manager=PackageManager.GO,
                install_location=f"{gopath}/bin/{name}",
            )
            for name in (line.strip() for line in output.splitlines())
            if name
        ]


class PackageProbeProtocol(Protocol):
    def probe(self, manager: PackageManager, deadline: float) -> ManagerProbeResult: ...


class _ManagerNotInstalled(Exception):
    pass


class PackageProbe:
    """Runs fixed read-only manager commands and normalizes their output."""

    def probe(self, manager: PackageManager, deadline: float) -> ManagerProbeResult:
        try:
            packages = self._probe_manager(manager, deadline)
        except _ManagerNotInstalled:
            return ManagerProbeResult(
                manager=manager,
                state=PackageManagerState.NOT_INSTALLED,
                packages=[],
                message="未安装",
            )
        except subprocess.TimeoutExpired:
            return self._error(manager, "读取超时,请重试")
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            detail = str(exc).strip()
            return self._error(manager, detail[:240] or "读取失败,请重试")
        return ManagerProbeResult(
            manager=manager,
            state=PackageManagerState.AVAILABLE,
            packages=packages,
        )

    def _probe_manager(self, manager: PackageManager, deadline: float) -> list[PackageRow]:
        if manager is PackageManager.NPM:
            return self._npm(deadline)
        if manager is PackageManager.PNPM:
            return self._pnpm(deadline)
        if manager is PackageManager.YARN:
            return self._yarn(deadline)
        if manager is PackageManager.PIP:
            return self._pip(deadline)
        if manager is PackageManager.UV:
            return self._uv(deadline)
        if manager is PackageManager.WINGET:
            return self._winget(deadline)
        if manager is PackageManager.SCOOP:
            return self._scoop()
        if manager is PackageManager.CARGO:
            return self._cargo(deadline)
        return self._go(deadline)

    def _npm(self, deadline: float) -> list[PackageRow]:
        executable = self._which("npm")
        root_result = self._run([executable, "root", "--global"], deadline)
        root = root_result.stdout.strip()
        if root_result.returncode != 0 or root == "":
            raise ValueError(self._command_message(root_result, "无法读取 npm 全局目录"))
        listed = self._run([executable, "ls", "--global", "--depth=0", "--json"], deadline)
        payload = self._json(listed.stdout)
        if not isinstance(payload, dict):
            raise ValueError("npm 返回的依赖列表格式不正确")
        dependencies = payload.get("dependencies", {})
        if not isinstance(dependencies, dict):
            raise ValueError("npm 返回的依赖列表格式不正确")
        rows = [
            self._row(
                PackageManager.NPM,
                name,
                metadata.get("version"),
                metadata.get("path") or str(Path(root) / name),
            )
            for name, metadata in dependencies.items()
            if isinstance(name, str) and isinstance(metadata, dict)
        ]
        if listed.returncode != 0:
            raise ValueError(self._command_message(listed, "npm 返回失败"))
        return rows

    def _pnpm(self, deadline: float) -> list[PackageRow]:
        executable = self._which("pnpm")
        completed = self._run([executable, "list", "--global", "--depth=0", "--json"], deadline)
        payload = self._json(completed.stdout)
        entries = payload if isinstance(payload, list) else [payload]
        rows: list[PackageRow] = []
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            dependencies = entry.get("dependencies", {})
            if not isinstance(dependencies, dict):
                continue
            for name, metadata in dependencies.items():
                if isinstance(name, str) and isinstance(metadata, dict):
                    rows.append(
                        self._row(
                            PackageManager.PNPM,
                            name,
                            metadata.get("version"),
                            metadata.get("path"),
                        )
                    )
        if completed.returncode != 0:
            raise ValueError(self._command_message(completed, "pnpm 返回失败"))
        return rows

    def _yarn(self, deadline: float) -> list[PackageRow]:
        executable = self._which("yarn")
        global_dir = self._run([executable, "global", "dir"], deadline)
        if global_dir.returncode != 0 or global_dir.stdout.strip() == "":
            raise ValueError(self._command_message(global_dir, "无法读取 Yarn 全局目录"))
        listed = self._run([executable, "global", "list", "--json"], deadline)
        rows = self._parse_yarn(listed.stdout, Path(global_dir.stdout.strip()))
        if listed.returncode != 0:
            raise ValueError(self._command_message(listed, "Yarn 返回失败"))
        return rows

    def _pip(self, deadline: float) -> list[PackageRow]:
        python = self._python_outside_patchbay_environment()
        completed = self._run([python, "-c", _PYTHON_LIST_SCRIPT], deadline)
        payload = self._json(completed.stdout)
        if not isinstance(payload, list):
            raise ValueError("Python 返回的包列表格式不正确")
        rows = [
            self._row(
                PackageManager.PIP,
                item.get("name"),
                item.get("version"),
                item.get("install_location"),
            )
            for item in payload
            if isinstance(item, dict)
        ]
        if completed.returncode != 0:
            raise ValueError(self._command_message(completed, "Python 包列表读取失败"))
        return rows

    def _uv(self, deadline: float) -> list[PackageRow]:
        executable = self._which("uv")
        completed = self._run([executable, "tool", "list", "--show-paths"], deadline)
        if completed.returncode != 0:
            raise ValueError(self._command_message(completed, "uv tool list 返回失败"))
        return self._parse_uv(completed.stdout)

    def _winget(self, deadline: float) -> list[PackageRow]:
        if sys.platform != "win32":
            raise _ManagerNotInstalled
        executable = self._which("winget")
        completed = self._run(
            [
                executable,
                "list",
                "--locale",
                "en-US",
                "--accept-source-agreements",
                "--disable-interactivity",
            ],
            deadline,
        )
        if completed.returncode != 0 and "no installed package" not in completed.stdout.casefold():
            raise ValueError(self._command_message(completed, "winget list 返回失败"))
        return self._parse_winget(completed.stdout)

    def _scoop(self) -> list[PackageRow]:
        if sys.platform != "win32":
            raise _ManagerNotInstalled
        roots = self._scoop_roots()
        apps_root = next((root / "apps" for root in roots if (root / "apps").is_dir()), None)
        if apps_root is None:
            if shutil.which("scoop") is None:
                raise _ManagerNotInstalled
            raise ValueError("找不到 Scoop apps 目录")
        rows: list[PackageRow] = []
        for app in sorted(apps_root.iterdir(), key=lambda item: item.name.casefold()):
            current = app / "current"
            if not current.is_dir():
                continue
            resolved = current.resolve()
            manifest = resolved / "manifest.json"
            version = resolved.name
            if manifest.is_file():
                try:
                    data = json.loads(manifest.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    data = {}
                if isinstance(data, dict) and isinstance(data.get("version"), str):
                    version = data["version"]
            rows.append(self._row(PackageManager.SCOOP, app.name, version, str(resolved)))
        return rows

    def _cargo(self, deadline: float) -> list[PackageRow]:
        executable = self._which("cargo")
        completed = self._run([executable, "install", "--list"], deadline)
        if completed.returncode != 0:
            raise ValueError(self._command_message(completed, "cargo install --list 返回失败"))
        root = Path(os.environ.get("CARGO_HOME", Path.home() / ".cargo")) / "bin"
        return self._parse_cargo(completed.stdout, root)

    def _go(self, deadline: float) -> list[PackageRow]:
        executable = self._which("go")
        completed = self._run([executable, "env", "GOPATH"], deadline)
        if completed.returncode != 0:
            raise ValueError(self._command_message(completed, "go env GOPATH 返回失败"))
        roots = [
            Path(value) for value in completed.stdout.strip().split(os.pathsep) if value.strip()
        ]
        binaries: list[Path] = []
        for root in roots:
            bin_dir = root / "bin"
            if bin_dir.is_dir():
                binaries.extend(
                    path
                    for path in bin_dir.iterdir()
                    if path.is_file() and (os.name == "nt" or os.access(path, os.X_OK))
                )
        binaries.sort(key=lambda item: item.name.casefold())

        rows: list[PackageRow] = []
        metadata_deadline = min(deadline, time.monotonic() + 1.5)
        for binary in binaries:
            version = "未知"
            remaining = metadata_deadline - time.monotonic()
            if remaining > 0.05:
                try:
                    metadata = self._run(
                        [executable, "version", "-m", str(binary)],
                        metadata_deadline,
                    )
                    if metadata.returncode == 0:
                        version = self._go_module_version(metadata.stdout) or version
                except subprocess.TimeoutExpired:
                    pass
            rows.append(
                self._row(
                    PackageManager.GO,
                    binary.stem if binary.suffix.casefold() == ".exe" else binary.name,
                    version,
                    str(binary),
                )
            )
        return rows

    @staticmethod
    def _parse_yarn(output: str, global_dir: Path) -> list[PackageRow]:
        rows: list[PackageRow] = []
        for line in output.splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(event, dict) or event.get("type") != "tree":
                continue
            data = event.get("data")
            trees = data.get("trees") if isinstance(data, dict) else None
            if not isinstance(trees, list):
                continue
            for tree in trees:
                if not isinstance(tree, dict):
                    continue
                raw_name = tree.get("name")
                if not isinstance(raw_name, str):
                    continue
                name, separator, version = raw_name.rpartition("@")
                if not separator or name == "":
                    continue
                rows.append(
                    PackageProbe._row(
                        PackageManager.YARN,
                        name,
                        tree.get("version") or version,
                        str(global_dir / "node_modules" / name),
                    )
                )
        return rows

    @staticmethod
    def _parse_uv(output: str) -> list[PackageRow]:
        rows: list[PackageRow] = []
        current_name = ""
        current_version = ""
        current_path = ""
        for line in [*output.splitlines(), ""]:
            stripped = line.strip()
            match = re.fullmatch(r"(.+?)\s+v([^\s]+)", stripped)
            if match:
                if current_name:
                    rows.append(
                        PackageProbe._row(
                            PackageManager.UV, current_name, current_version, current_path
                        )
                    )
                current_name, current_version = match.groups()
                current_path = ""
            elif stripped.startswith("tool environment:"):
                current_path = stripped.partition(":")[2].strip()
            elif stripped == "" and current_name:
                rows.append(
                    PackageProbe._row(
                        PackageManager.UV, current_name, current_version, current_path
                    )
                )
                current_name = ""
                current_version = ""
                current_path = ""
        if not rows and output.strip() not in ("", "No tools installed"):
            raise ValueError("uv tool list 输出格式不正确")
        return rows

    @staticmethod
    def _parse_winget(output: str) -> list[PackageRow]:
        lines = output.splitlines()
        header_index = next(
            (
                index
                for index, line in enumerate(lines)
                if re.search(r"\bName\b", line) and re.search(r"\bId\b", line)
            ),
            None,
        )
        if header_index is None:
            if any("no installed package" in line.casefold() for line in lines):
                return []
            raise ValueError("winget list 输出格式不正确")
        headers = re.split(r"\s{2,}", lines[header_index].strip())
        rows: list[PackageRow] = []
        for line in lines[header_index + 1 :]:
            if not line.strip() or set(line.strip()) <= {"-", " "}:
                continue
            columns = re.split(r"\s{2,}", line.strip())
            values = dict(zip(headers, columns, strict=False))
            name = values.get("Name") or values.get("Id")
            if not name or name in {"Name", "Id"}:
                continue
            rows.append(
                PackageProbe._row(
                    PackageManager.WINGET,
                    name,
                    values.get("Version") or "未知",
                    values.get("Location") or "未提供",
                )
            )
        return rows

    @staticmethod
    def _parse_cargo(output: str, bin_dir: Path) -> list[PackageRow]:
        rows: list[PackageRow] = []
        for line in output.splitlines():
            if line[:1].isspace():
                continue
            match = re.fullmatch(r"(.+?)\s+v([^\s:]+):", line.strip())
            if match:
                name, version = match.groups()
                rows.append(
                    PackageProbe._row(
                        PackageManager.CARGO,
                        name,
                        version,
                        str(bin_dir),
                    )
                )
        if output.strip() and not rows:
            raise ValueError("cargo install --list 输出格式不正确")
        return rows

    @staticmethod
    def _go_module_version(output: str) -> str | None:
        for line in output.splitlines():
            parts = line.strip().split()
            if len(parts) >= 3 and parts[0] == "mod":
                return parts[2]
        return None

    def _which(self, name: str) -> str:
        executable = shutil.which(name)
        if executable is None:
            raise _ManagerNotInstalled
        return executable

    def _python_outside_patchbay_environment(self) -> str:
        current_prefix = Path(sys.prefix).resolve()
        in_venv = sys.prefix != sys.base_prefix
        names = (
            ("python.exe", "python3.exe", "python", "python3")
            if os.name == "nt"
            else (
                "python3",
                "python",
            )
        )
        seen: set[Path] = set()
        for directory in os.environ.get("PATH", "").split(os.pathsep):
            if directory == "":
                continue
            for name in names:
                candidate = Path(directory) / name
                if not candidate.is_file():
                    continue
                resolved = candidate.resolve()
                if resolved in seen:
                    continue
                seen.add(resolved)
                if in_venv and resolved.is_relative_to(current_prefix):
                    continue
                return str(candidate)
        raise _ManagerNotInstalled

    def _run(
        self,
        argv: Sequence[str],
        deadline: float,
    ) -> subprocess.CompletedProcess[str]:
        timeout = deadline - time.monotonic()
        if timeout <= 0:
            raise subprocess.TimeoutExpired(argv, 0)
        return subprocess.run(
            list(argv),
            capture_output=True,
            check=False,
            encoding="utf-8",
            errors="replace",
            shell=False,
            text=True,
            timeout=timeout,
        )

    @staticmethod
    def _json(output: str) -> object:
        try:
            return json.loads(output)
        except json.JSONDecodeError as exc:
            raise ValueError("包管理器返回的 JSON 格式不正确") from exc

    @staticmethod
    def _row(
        manager: PackageManager,
        name: object,
        version: object,
        location: object,
    ) -> PackageRow:
        safe_name = name.strip() if isinstance(name, str) else ""
        safe_version = version.strip() if isinstance(version, str) else ""
        safe_location = location.strip() if isinstance(location, str) else ""
        return PackageRow(
            name=safe_name or "未知",
            version=safe_version or "未知",
            manager=manager,
            install_location=safe_location or "未提供",
        )

    @staticmethod
    def _command_message(
        completed: subprocess.CompletedProcess[str],
        fallback: str,
    ) -> str:
        detail = (completed.stderr or completed.stdout).strip()
        return detail[:240] if detail else fallback

    @staticmethod
    def _scoop_roots() -> list[Path]:
        roots: list[Path] = []
        configured = os.environ.get("SCOOP")
        if configured:
            roots.append(Path(configured))
        roots.extend(
            [
                Path.home() / "scoop",
                Path(os.environ.get("LOCALAPPDATA", Path.home())) / "scoop",
            ]
        )
        return list(dict.fromkeys(roots))

    @staticmethod
    def _error(manager: PackageManager, message: str) -> ManagerProbeResult:
        return ManagerProbeResult(
            manager=manager,
            state=PackageManagerState.ERROR,
            packages=[],
            message=message,
        )
