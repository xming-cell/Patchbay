"""build_win.py 的离线测试: 平台门禁、命令拼装、产物校验、zip 结构 (T6)。"""

from __future__ import annotations

import importlib.util
import zipfile
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "build_win.py"


def load_build_win() -> ModuleType:
    spec = importlib.util.spec_from_file_location("build_win", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build_win = load_build_win()


def test_refuses_non_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(build_win.os, "name", "posix")

    assert build_win.main() == 2
    assert build_win.build() == 2


def test_frontend_build_uses_cmd_on_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(build_win.os, "name", "nt")

    assert build_win.frontend_build_command() == ["cmd", "/c", "pnpm", "build"]


def test_pyinstaller_command_carries_the_required_flags() -> None:
    command = build_win.pyinstaller_command()

    assert "--onedir" in command
    assert "--noconsole" in command
    assert "--collect-all" in command
    assert command[command.index("--collect-all") + 1] == "claude_agent_sdk"

    add_data = command[command.index("--add-data") + 1]
    source, destination = add_data.split(build_win.os.pathsep)
    assert Path(source) == build_win.FRONTEND_DIST
    assert destination == "frontend_dist"

    assert command[command.index("--name") + 1] == build_win.APP_NAME
    assert command[-1] == str(build_win.ENTRY)


def test_read_version_comes_from_pyproject() -> None:
    assert build_win.read_version() == "0.1.0"


def make_bundle(root: Path, *, claude_bytes: int = 64, with_index: bool = True) -> Path:
    bundle = root / "Patchbay"
    bundle.mkdir()
    (bundle / "Patchbay.exe").write_bytes(b"exe")
    internal = bundle / "_internal" / "frontend_dist"
    internal.mkdir(parents=True)
    if with_index:
        (internal / "index.html").write_text("<html></html>", encoding="utf-8")
    bundled = bundle / "_internal" / "claude_agent_sdk" / "_bundled"
    bundled.mkdir(parents=True)
    (bundled / "claude.exe").write_bytes(b"x" * claude_bytes)
    return bundle


def test_verify_bundle_accepts_a_complete_layout(tmp_path: Path) -> None:
    bundle = make_bundle(tmp_path)

    build_win.verify_bundle(bundle, min_claude_bytes=32)


def test_verify_bundle_rejects_missing_index(tmp_path: Path) -> None:
    bundle = make_bundle(tmp_path, with_index=False)

    with pytest.raises(build_win.BuildError):
        build_win.verify_bundle(bundle, min_claude_bytes=32)


def test_verify_bundle_rejects_a_small_claude_exe(tmp_path: Path) -> None:
    bundle = make_bundle(tmp_path, claude_bytes=8)

    with pytest.raises(build_win.BuildError) as captured:
        build_win.verify_bundle(bundle, min_claude_bytes=32)

    assert "claude.exe" in str(captured.value)


def test_zip_bundle_keeps_the_Patchbay_folder(tmp_path: Path) -> None:
    bundle = make_bundle(tmp_path)
    archive = tmp_path / "Patchbay-0.1.0-win64.zip"

    result = build_win.zip_bundle(bundle, archive)

    assert result == archive
    with zipfile.ZipFile(archive) as zf:
        names = zf.namelist()
    assert "Patchbay/Patchbay.exe" in names
    assert "Patchbay/_internal/frontend_dist/index.html" in names
