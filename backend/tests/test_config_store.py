"""config.json: atomic writes, corruption detection and the lock file."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from app.core.errors import AppError
from app.core.paths import AppPaths
from app.repositories.config_store import CONFIG_CORRUPT, CONFIG_VERSION, ConfigStore


def _store(tmp_path: Path) -> ConfigStore:
    return ConfigStore(AppPaths(tmp_path / "patchbay"))


def test_missing_file_loads_empty_document(tmp_path: Path) -> None:
    store = _store(tmp_path)
    document = store.load()
    assert document.version == CONFIG_VERSION
    assert document.profiles == []
    assert not store.path.exists()


def test_save_then_load_roundtrip(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.save(store.load())
    assert json.loads(store.path.read_text(encoding="utf-8"))["profiles"] == []
    assert store.load().version == CONFIG_VERSION


def test_save_is_atomic_and_private(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.save(store.load())
    leftovers = [name for name in os.listdir(store.path.parent) if name.endswith(".tmp")]
    assert leftovers == []
    if os.name != "nt":
        assert store.path.stat().st_mode & 0o777 == 0o600


def test_empty_file_is_corrupt_and_preserved(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.path.parent.mkdir(parents=True, exist_ok=True)
    store.path.write_text("   \n", encoding="utf-8")
    with pytest.raises(AppError) as captured:
        store.load()
    assert captured.value.code == CONFIG_CORRUPT
    assert captured.value.status_code == 500
    assert store.path.read_text(encoding="utf-8") == "   \n"


def test_invalid_json_is_corrupt_and_not_overwritten(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.path.parent.mkdir(parents=True, exist_ok=True)
    store.path.write_text("{not json", encoding="utf-8")
    with pytest.raises(AppError) as captured:
        store.load()
    assert captured.value.code == CONFIG_CORRUPT
    assert store.path.read_text(encoding="utf-8") == "{not json"


def test_unknown_fields_are_corrupt(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.path.parent.mkdir(parents=True, exist_ok=True)
    store.path.write_text(json.dumps({"version": 1, "profiles": [], "extra": 1}), encoding="utf-8")
    with pytest.raises(AppError) as captured:
        store.load()
    assert captured.value.code == CONFIG_CORRUPT


def test_readonly_directory_reports_write_failure(tmp_path: Path) -> None:
    if os.name == "nt":
        pytest.skip("Windows 的 chmod 只能改只读位, 不会阻止在目录里新建文件")
    store = _store(tmp_path)
    store.path.parent.mkdir(parents=True, exist_ok=True)
    previous = store.path.parent.stat().st_mode
    os.chmod(store.path.parent, 0o500)
    try:
        with pytest.raises(AppError) as captured:
            store.save(store.load())
        assert captured.value.code == "config_write_failed"
    finally:
        os.chmod(store.path.parent, previous)


def test_unwritable_config_target_reports_write_failure(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.path.parent.write_text("occupied", encoding="utf-8")
    with pytest.raises(AppError) as captured:
        store.save(store.load())
    assert captured.value.code == "config_write_failed"
    assert store.path.parent.read_text(encoding="utf-8") == "occupied"


def test_mutate_applies_and_persists(tmp_path: Path) -> None:
    store = _store(tmp_path)

    def add_profile(document: object) -> str:
        assert isinstance(document, object)
        return "done"

    assert store.mutate(add_profile) == "done"
    assert store.path.exists()


def test_mutate_failure_leaves_file_untouched(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.save(store.load())
    before = store.path.read_text(encoding="utf-8")

    def fail(_document: object) -> None:
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        store.mutate(fail)
    assert store.path.read_text(encoding="utf-8") == before


def test_repeated_writes_never_corrupt_the_document(tmp_path: Path) -> None:
    store = _store(tmp_path)
    for _ in range(10):
        store.mutate(lambda document: document)
    assert store.load().version == CONFIG_VERSION
    assert not list(store.path.parent.glob("*.tmp"))
