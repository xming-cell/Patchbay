"""Secret storage: targets, file fallback and platform selection."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

from app.core.errors import AppError
from app.core.paths import AppPaths
from app.repositories.secrets import (
    SECRET_STORE_CORRUPT,
    FileSecretStore,
    WindowsCredentialStore,
    create_secret_store,
    secret_target,
)


def _paths(tmp_path: Path) -> AppPaths:
    return AppPaths(tmp_path / "patchbay")


def test_secret_target_shape() -> None:
    assert secret_target("abc") == "patchbay:profile:abc"


def test_file_store_roundtrip(tmp_path: Path) -> None:
    store = FileSecretStore(_paths(tmp_path))
    assert store.get("p1") is None
    store.set("p1", "sk-ant-test")
    assert store.get("p1") == "sk-ant-test"
    store.delete("p1")
    assert store.get("p1") is None
    store.delete("p1")


def test_file_store_is_private_and_json(tmp_path: Path) -> None:
    store = FileSecretStore(_paths(tmp_path))
    store.set("p1", "sk-ant-test")
    assert json.loads(store.path.read_text(encoding="utf-8")) == {"p1": "sk-ant-test"}
    if os.name != "nt":
        assert store.path.stat().st_mode & 0o777 == 0o600


def test_file_store_rejects_corrupt_document(tmp_path: Path) -> None:
    store = FileSecretStore(_paths(tmp_path))
    store.path.parent.mkdir(parents=True, exist_ok=True)
    store.path.write_text("{oops", encoding="utf-8")
    with pytest.raises(AppError) as captured:
        store.get("p1")
    assert captured.value.code == SECRET_STORE_CORRUPT


def test_file_store_rejects_non_object_document(tmp_path: Path) -> None:
    store = FileSecretStore(_paths(tmp_path))
    store.path.parent.mkdir(parents=True, exist_ok=True)
    store.path.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(AppError) as captured:
        store.get("p1")
    assert captured.value.code == SECRET_STORE_CORRUPT


def test_create_secret_store_matches_platform(tmp_path: Path) -> None:
    store = create_secret_store(_paths(tmp_path))
    if sys.platform == "win32":
        assert isinstance(store, WindowsCredentialStore)
    else:
        assert isinstance(store, FileSecretStore)


def test_windows_store_requires_windows() -> None:
    if sys.platform == "win32":
        pytest.skip("当前平台就是 Windows,无法验证拒绝构造的行为")
    with pytest.raises(RuntimeError):
        WindowsCredentialStore()
