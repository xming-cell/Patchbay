"""Read-only manager probe contracts using fake command outputs."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

from app.repositories import package_probe
from app.repositories.package_probe import PackageProbe, WslPackageProbe
from app.schemas.packages import PackageManager, PackageManagerState


def install_runner(
    monkeypatch: pytest.MonkeyPatch,
    runner: Callable[..., subprocess.CompletedProcess[str]],
) -> None:
    monkeypatch.setattr(package_probe.shutil, "which", lambda name: f"/mock/{name}")
    monkeypatch.setattr(package_probe.subprocess, "run", runner)


def completed(
    args: list[str],
    stdout: str,
    *,
    returncode: int = 0,
) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(args, returncode, stdout, "")


def test_npm_probe_returns_global_packages_and_uses_fixed_argv(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[list[str], bool]] = []

    def run(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        shell = kwargs["shell"]
        assert isinstance(shell, bool)
        calls.append((argv, shell))
        if argv[1:3] == ["root", "--global"]:
            return completed(argv, "/home/user/npm/node_modules\n")
        return completed(
            argv,
            json.dumps(
                {"dependencies": {"typescript": {"version": "5.7.2", "path": "/npm/typescript"}}}
            ),
        )

    install_runner(monkeypatch, run)

    result = PackageProbe().probe(PackageManager.NPM, 10**10)

    assert result.state is PackageManagerState.AVAILABLE
    assert [(row.name, row.version, row.install_location) for row in result.packages] == [
        ("typescript", "5.7.2", "/npm/typescript")
    ]
    assert all(shell is False for _argv, shell in calls)
    assert calls[1][0] == ["/mock/npm", "ls", "--global", "--depth=0", "--json"]


def test_pnpm_reads_global_json_and_preserves_package_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def run(argv: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        return completed(
            argv,
            json.dumps([{"dependencies": {"pnpm": {"version": "9.15.0", "path": "/global/pnpm"}}}]),
        )

    install_runner(monkeypatch, run)

    result = PackageProbe().probe(PackageManager.PNPM, 10**10)

    assert result.state is PackageManagerState.AVAILABLE
    assert result.packages[0].name == "pnpm"
    assert result.packages[0].install_location == "/global/pnpm"


def test_yarn_reads_json_tree_and_uses_global_directory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output = json.dumps(
        {
            "type": "tree",
            "data": {"trees": [{"name": "@types/node@22.1.0", "children": []}]},
        }
    )

    def run(argv: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        if argv[1:3] == ["global", "dir"]:
            return completed(argv, "/home/user/.config/yarn/global\n")
        return completed(argv, output)

    install_runner(monkeypatch, run)

    result = PackageProbe().probe(PackageManager.YARN, 10**10)

    assert result.state is PackageManagerState.AVAILABLE
    assert result.packages[0].name == "@types/node"
    assert result.packages[0].version == "22.1.0"
    expected_location = Path("/home/user/.config/yarn/global") / "node_modules" / "@types" / "node"
    assert result.packages[0].install_location == str(expected_location)


def test_pip_lists_distributions_from_external_python(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    python = bin_dir / "python3"
    python.touch()
    monkeypatch.setenv("PATH", str(bin_dir))
    monkeypatch.setattr(package_probe.sys, "prefix", str(tmp_path / "patchbay-venv"))
    monkeypatch.setattr(package_probe.sys, "base_prefix", "/usr")
    seen: list[list[str]] = []

    def run(argv: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        seen.append(argv)
        return completed(
            argv,
            json.dumps(
                [{"name": "requests", "version": "2.32.0", "install_location": "/usr/lib/python"}]
            ),
        )

    install_runner(monkeypatch, run)

    result = PackageProbe().probe(PackageManager.PIP, 10**10)

    assert result.state is PackageManagerState.AVAILABLE
    assert result.packages[0].name == "requests"
    assert result.packages[0].version == "2.32.0"
    assert result.packages[0].install_location == "/usr/lib/python"
    assert seen[0][0] == str(python)


def test_uv_tool_list_parses_tool_version_and_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output = (
        "ruff v0.12.3\n- ruff\n  tool executable: ruff\n  tool environment: /home/user/tools/ruff\n"
    )

    def run(argv: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        return completed(argv, output)

    install_runner(monkeypatch, run)

    result = PackageProbe().probe(PackageManager.UV, 10**10)

    assert result.state is PackageManagerState.AVAILABLE
    assert result.packages[0].name == "ruff"
    assert result.packages[0].version == "0.12.3"
    assert result.packages[0].install_location == "/home/user/tools/ruff"


class FakeWslRunner:
    def __init__(self) -> None:
        self.calls: list[tuple[str, list[str], float]] = []

    def list_distros(self, *, force: bool = False) -> list[str]:
        return ["Ubuntu-24.04"]

    def run(self, distro: str, argv: list[str], deadline: float) -> str | None:
        self.calls.append((distro, list(argv), deadline))
        if argv[:2] == ["npm", "root"]:
            return "/home/dev/.npm-global\n"
        if argv[:2] == ["npm", "ls"]:
            return json.dumps(
                {"dependencies": {"typescript": {"version": "5.7.2", "path": "/npm/typescript"}}}
            )
        return None


def test_wsl_npm_probe_uses_fixed_argv_and_marks_source() -> None:
    runner = FakeWslRunner()
    probe = WslPackageProbe(runner)

    result = probe.probe("Ubuntu-24.04", PackageManager.NPM, 10**10)

    assert result.state is PackageManagerState.AVAILABLE
    assert [(row.name, row.source, row.distro) for row in result.packages] == [
        ("typescript", "wsl", "Ubuntu-24.04")
    ]
    assert runner.calls[0][1] == ["npm", "root", "--global"]
    assert runner.calls[1][1] == ["npm", "ls", "--global", "--depth=0", "--json"]


def test_winget_output_yields_installed_name_and_version(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(package_probe.sys, "platform", "win32")
    output = (
        "Name                 Id             Version     Available    Source\n"
        "---------------------------------------------------------------------\n"
        "7-Zip 24.09 (x64)    7zip.7zip      24.09       24.09        winget\n"
    )

    def run(argv: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        return completed(argv, output)

    install_runner(monkeypatch, run)

    result = PackageProbe().probe(PackageManager.WINGET, 10**10)

    assert result.state is PackageManagerState.AVAILABLE
    assert result.packages[0].name == "7-Zip 24.09 (x64)"
    assert result.packages[0].version == "24.09"
    assert result.packages[0].install_location == "未提供"


def test_scoop_reads_current_manifest_without_running_shell(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "scoop"
    current = root / "apps" / "fzf" / "current"
    current.mkdir(parents=True)
    (current / "manifest.json").write_text('{"version":"0.55.0"}', encoding="utf-8")
    monkeypatch.setattr(package_probe.sys, "platform", "win32")
    monkeypatch.setenv("SCOOP", str(root))
    monkeypatch.setattr(package_probe.shutil, "which", lambda _name: "/mock/scoop")

    result = PackageProbe().probe(PackageManager.SCOOP, 10**10)

    assert result.state is PackageManagerState.AVAILABLE
    assert result.packages[0].name == "fzf"
    assert result.packages[0].version == "0.55.0"
    assert result.packages[0].install_location == str(current.resolve())


def test_cargo_install_list_parses_crate_version(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def run(argv: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        return completed(argv, "cargo-edit v0.13.3:\n  cargo-add\n")

    install_runner(monkeypatch, run)

    result = PackageProbe().probe(PackageManager.CARGO, 10**10)

    assert result.state is PackageManagerState.AVAILABLE
    assert result.packages[0].name == "cargo-edit"
    assert result.packages[0].version == "0.13.3"
    expected_bin = Path.home() / ".cargo" / "bin"
    assert result.packages[0].install_location == str(expected_bin)


def test_go_lists_bin_tool_and_reads_embedded_module_version(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bin_dir = tmp_path / "go" / "bin"
    bin_dir.mkdir(parents=True)
    executable = bin_dir / "gofumpt"
    executable.touch()
    executable.chmod(0o755)
    (bin_dir / "not-executable").touch()

    def run(argv: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        if argv[1:3] == ["env", "GOPATH"]:
            return completed(argv, str(tmp_path / "go"))
        return completed(argv, "gofumpt: go1.23.1\n\tmod mvdan.cc/gofumpt v0.7.0\n")

    install_runner(monkeypatch, run)

    result = PackageProbe().probe(PackageManager.GO, 10**10)

    assert result.state is PackageManagerState.AVAILABLE
    assert result.packages[0].name == "gofumpt"
    assert result.packages[0].version == "v0.7.0"
    assert result.packages[0].install_location == str(executable)


def test_missing_manager_is_reported_as_not_installed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(package_probe.shutil, "which", lambda _name: None)

    result = PackageProbe().probe(PackageManager.PNPM, 10**10)

    assert result.state is PackageManagerState.NOT_INSTALLED
    assert result.message == "未安装"
    assert result.packages == []


def test_timeout_and_malformed_output_are_local_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def timeout(argv: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        raise subprocess.TimeoutExpired(argv, 0.01)

    install_runner(monkeypatch, timeout)
    timed_out = PackageProbe().probe(PackageManager.NPM, 10**10)
    assert timed_out.state is PackageManagerState.ERROR
    assert "超时" in timed_out.message

    def malformed(argv: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        return completed(argv, "not json")

    install_runner(monkeypatch, malformed)
    malformed_output = PackageProbe().probe(PackageManager.PNPM, 10**10)
    assert malformed_output.state is PackageManagerState.ERROR
    assert "JSON" in malformed_output.message
