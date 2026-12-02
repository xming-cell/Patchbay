"""Registry invariants: secrets never reach config.json, names unique, one default."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.core.errors import AppError
from app.core.paths import AppPaths
from app.repositories.secrets import FileSecretStore
from app.schemas.profile import AuthKind, ProfileCreate, ProfileSource, ProfileUpdate
from app.services.registry import (
    PROFILE_NAME_CONFLICT,
    PROFILE_NOT_FOUND,
    PROFILE_SOURCE_CONFLICT,
    SECRET_REQUIRED,
    RegistryService,
)


def _registry(tmp_path: Path) -> RegistryService:
    paths = AppPaths(tmp_path / "patchbay")
    return RegistryService(paths, secrets=FileSecretStore(paths))


def _create(
    registry: RegistryService,
    name: str = "工作",
    *,
    auth_kind: AuthKind = AuthKind.API_KEY,
    secret: str | None = "sk-ant-test",
    is_default: bool = False,
    source: ProfileSource = ProfileSource.MANUAL,
    source_id: str | None = None,
) -> object:
    payload = ProfileCreate(
        name=name,
        auth_kind=auth_kind,
        secret=secret,
        base_url="https://api.example.com",
        is_default=is_default,
    )
    return registry.create_profile(payload, source=source, source_id=source_id)


def test_create_profile_keeps_secret_out_of_config(tmp_path: Path) -> None:
    registry = _registry(tmp_path)
    profile = _create(registry, secret="sk-ant-super-secret")
    config_text = (tmp_path / "patchbay" / "config.json").read_text(encoding="utf-8")
    assert "sk-ant-super-secret" not in config_text
    assert profile.has_secret is True
    assert registry.get_profile(profile.id).has_secret is True


def test_create_profile_without_secret_fails(tmp_path: Path) -> None:
    registry = _registry(tmp_path)
    with pytest.raises(AppError) as captured:
        _create(registry, secret=None)
    assert captured.value.code == SECRET_REQUIRED
    assert registry.list_profiles() == []


def test_create_profile_with_auth_kind_none_needs_no_secret(tmp_path: Path) -> None:
    registry = _registry(tmp_path)
    profile = _create(registry, auth_kind=AuthKind.NONE, secret=None)
    assert profile.auth_kind is AuthKind.NONE
    assert profile.has_secret is False


def test_duplicate_names_are_rejected_case_insensitively(tmp_path: Path) -> None:
    registry = _registry(tmp_path)
    _create(registry, "Work")
    with pytest.raises(AppError) as captured:
        _create(registry, "  work  ")
    assert captured.value.code == PROFILE_NAME_CONFLICT
    assert len(registry.list_profiles()) == 1


def test_duplicate_source_id_is_rejected(tmp_path: Path) -> None:
    registry = _registry(tmp_path)
    _create(registry, "A", source=ProfileSource.CC_SWITCH, source_id="provider-1")
    with pytest.raises(AppError) as captured:
        _create(registry, "B", source=ProfileSource.CC_SWITCH, source_id="provider-1")
    assert captured.value.code == PROFILE_SOURCE_CONFLICT


def test_default_profile_is_unique(tmp_path: Path) -> None:
    registry = _registry(tmp_path)
    first = _create(registry, "A", is_default=True)
    second = _create(registry, "B", is_default=True)
    flags = {profile.id: profile.is_default for profile in registry.list_profiles()}
    assert flags == {first.id: False, second.id: True}


def test_delete_default_profile_does_not_pick_another(tmp_path: Path) -> None:
    registry = _registry(tmp_path)
    first = _create(registry, "A", is_default=True)
    _create(registry, "B")
    registry.delete_profile(first.id)
    profiles = registry.list_profiles()
    assert len(profiles) == 1
    assert profiles[0].is_default is False


def test_delete_profile_removes_secret(tmp_path: Path) -> None:
    registry = _registry(tmp_path)
    profile = _create(registry)
    secrets = FileSecretStore(AppPaths(tmp_path / "patchbay"))
    assert secrets.get(profile.id) == "sk-ant-test"
    registry.delete_profile(profile.id)
    assert secrets.get(profile.id) is None


def test_update_profile_replaces_secret(tmp_path: Path) -> None:
    registry = _registry(tmp_path)
    profile = _create(registry)
    updated = registry.update_profile(profile.id, ProfileUpdate(secret="sk-ant-new", name="新名字"))
    assert updated.name == "新名字"
    assert updated.has_secret is True
    secrets = FileSecretStore(AppPaths(tmp_path / "patchbay"))
    assert secrets.get(profile.id) == "sk-ant-new"


def test_update_clear_secret_requires_auth_kind_none(tmp_path: Path) -> None:
    registry = _registry(tmp_path)
    profile = _create(registry)
    with pytest.raises(AppError) as captured:
        registry.update_profile(profile.id, ProfileUpdate(clear_secret=True))
    assert captured.value.code == SECRET_REQUIRED


def test_update_to_auth_kind_none_clears_secret(tmp_path: Path) -> None:
    registry = _registry(tmp_path)
    profile = _create(registry)
    updated = registry.update_profile(profile.id, ProfileUpdate(auth_kind=AuthKind.NONE))
    assert updated.auth_kind is AuthKind.NONE
    assert updated.has_secret is False
    secrets = FileSecretStore(AppPaths(tmp_path / "patchbay"))
    assert secrets.get(profile.id) is None


def test_update_rename_conflict_is_rejected(tmp_path: Path) -> None:
    registry = _registry(tmp_path)
    _create(registry, "A")
    second = _create(registry, "B")
    with pytest.raises(AppError) as captured:
        registry.update_profile(second.id, ProfileUpdate(name="a"))
    assert captured.value.code == PROFILE_NAME_CONFLICT


def test_missing_profile_returns_404(tmp_path: Path) -> None:
    registry = _registry(tmp_path)
    with pytest.raises(AppError) as captured:
        registry.get_profile("missing")
    assert captured.value.code == PROFILE_NOT_FOUND
    assert captured.value.status_code == 404
