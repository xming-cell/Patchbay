"""Data-root resolution and the atomic writer's failure mode (017c)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from app.core.paths import (
    FALLBACK_DIR_NAME,
    AppPaths,
    DataRootError,
    choose_windows_root,
    default_root,
    write_text_atomic,
)


def test_write_text_atomic_replaces_file_in_place(tmp_path: Path) -> None:
    target = tmp_path / "nested" / "config.json"
    write_text_atomic(target, '{"a": 1}')
    write_text_atomic(target, '{"a": 2}')

    assert target.read_text(encoding="utf-8") == '{"a": 2}'
    assert os.path.isfile(target)


def test_write_text_atomic_reports_unwritable_directory(tmp_path: Path) -> None:
    blocker = tmp_path / "blocker"
    blocker.write_text("not a directory", encoding="utf-8")

    with pytest.raises(DataRootError) as captured:
        write_text_atomic(blocker / "runtime.json", "{}")

    assert str(blocker) in str(captured.value)
    assert "PATCHBAY_HOME" in str(captured.value)


def test_ensure_reports_unwritable_root(tmp_path: Path) -> None:
    blocker = tmp_path / "root-is-a-file"
    blocker.write_text("nope", encoding="utf-8")

    with pytest.raises(DataRootError) as captured:
        AppPaths(blocker).ensure()

    assert "PATCHBAY_HOME" in str(captured.value)


def test_explicit_home_override_wins(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATCHBAY_HOME", str(tmp_path / "chosen"))
    monkeypatch.setenv("PATCHBAY_DATA_DIR", str(tmp_path / "legacy"))

    assert default_root() == tmp_path / "chosen"


def test_choose_windows_root_prefers_writable_local_app_data() -> None:
    chosen = choose_windows_root(Path("/data"), Path("/repo"), writable=lambda _path: True)

    assert chosen == Path("/data") / "patchbay"


def test_choose_windows_root_falls_back_to_checkout() -> None:
    chosen = choose_windows_root(Path("/data"), Path("/repo"), writable=lambda _path: False)

    assert chosen == Path("/repo") / FALLBACK_DIR_NAME


def test_choose_windows_root_keeps_primary_without_checkout() -> None:
    chosen = choose_windows_root(Path("/data"), None, writable=lambda _path: False)

    assert chosen == Path("/data") / "patchbay"
