"""CC Switch import: preview filtering, auth selection and read-only source DB."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

import pytest

from app.core.errors import AppError
from app.core.paths import AppPaths
from app.repositories.secrets import FileSecretStore
from app.schemas.profile import AuthKind, CcSwitchImportRequest, CcSwitchImportSelection
from app.services.cc_switch import (
    AUTH_KIND_REQUIRED,
    DB_MISSING,
    SCHEMA_UNSUPPORTED,
    SOURCE_NOT_FOUND,
    CcSwitchService,
)
from app.services.registry import RegistryService

PROVIDERS_DDL = (
    "CREATE TABLE providers (id TEXT PRIMARY KEY, name TEXT, settings_config TEXT, app_type TEXT)"
)


def _settings(payload: dict[str, object]) -> str:
    return json.dumps(payload)


def _write_db(path: Path, rows: list[tuple[str, str, str, str]]) -> Path:
    connection = sqlite3.connect(path)
    try:
        connection.execute(PROVIDERS_DDL)
        connection.executemany(
            "INSERT INTO providers (id, name, settings_config, app_type) VALUES (?, ?, ?, ?)",
            rows,
        )
        connection.commit()
    finally:
        connection.close()
    return path


def _sample_rows() -> list[tuple[str, str, str, str]]:
    token_provider = _settings(
        {
            "env": {
                "ANTHROPIC_BASE_URL": "https://token.example.com",
                "ANTHROPIC_AUTH_TOKEN": "token-secret",
                "ANTHROPIC_MODEL": "claude-sonnet-4-20250514",
                "ANTHROPIC_DEFAULT_OPUS_MODEL": "claude-opus-4-20250514",
                "CLAUDE_CODE_EFFORT_LEVEL": "high",
                "ANTHROPIC_MODEL_NAME": "展示名",
                "FOO": "bar",
            },
            "modelSettings": {"claude-sonnet-4-20250514": {"effortLevel": "high"}},
        }
    )
    api_key_provider = _settings(
        {"env": {"ANTHROPIC_BASE_URL": "https://key.example.com", "ANTHROPIC_API_KEY": "sk-secret"}}
    )
    dual_provider = _settings(
        {
            "env": {
                "ANTHROPIC_AUTH_TOKEN": "token-2",
                "ANTHROPIC_API_KEY": "sk-2",
            }
        }
    )
    return [
        ("p-token", "Token 供应商", token_provider, "claude"),
        ("p-key", "API Key 供应商", api_key_provider, "claude"),
        ("p-dual", "双凭据供应商", dual_provider, "claude"),
        ("p-codex", "Codex 供应商", _settings({"env": {}}), "codex"),
        ("p-broken", "坏供应商", "not-json", "claude"),
        (
            "p-empty",
            "空配置供应商",
            _settings({"env": {"ANTHROPIC_API_KEY": "sk-3"}}),
            "claude",
        ),
        ("p-gone", "缺配置供应商", "", "claude"),
    ]


def _service(tmp_path: Path, db: Path | None) -> tuple[CcSwitchService, RegistryService, Path]:
    paths = AppPaths(tmp_path / "patchbay")
    registry = RegistryService(paths, secrets=FileSecretStore(paths))
    service = CcSwitchService(registry, db_path=db)
    return service, registry, paths


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_missing_database_is_reported(tmp_path: Path) -> None:
    service, _, _ = _service(tmp_path, tmp_path / "missing.db")
    with pytest.raises(AppError) as captured:
        service.preview()
    assert captured.value.code == DB_MISSING


def test_preview_lists_only_claude_providers(tmp_path: Path) -> None:
    db = _write_db(tmp_path / "cc-switch.db", _sample_rows())
    service, _, _ = _service(tmp_path, db)
    preview = service.preview()
    assert preview.db_path == str(db)
    ids = [candidate.source_id for candidate in preview.candidates]
    assert "p-codex" not in ids
    assert "p-broken" not in ids
    assert ids == sorted(ids)


def test_preview_maps_settings_and_ignores_display_names(tmp_path: Path) -> None:
    db = _write_db(tmp_path / "cc-switch.db", _sample_rows())
    service, _, _ = _service(tmp_path, db)
    preview = service.preview()
    token = next(candidate for candidate in preview.candidates if candidate.source_id == "p-token")
    assert token.auth_kinds == [AuthKind.AUTH_TOKEN]
    assert token.base_url == "https://token.example.com"
    assert token.model_map.main == "claude-sonnet-4-20250514"
    assert token.model_map.opus == "claude-opus-4-20250514"
    assert token.effort is not None
    assert token.effort.value == "high"
    assert "ANTHROPIC_MODEL_NAME" not in token.extra_env
    assert token.extra_env == {"FOO": "bar"}
    api_key = next(candidate for candidate in preview.candidates if candidate.source_id == "p-key")
    assert api_key.auth_kinds == [AuthKind.API_KEY]


def test_preview_warns_about_dual_credentials(tmp_path: Path) -> None:
    db = _write_db(tmp_path / "cc-switch.db", _sample_rows())
    service, _, _ = _service(tmp_path, db)
    preview = service.preview()
    assert any("二选一" in warning for warning in preview.warnings)
    assert any("p-broken" in warning for warning in preview.warnings)


def test_import_creates_profile_with_secret_but_not_in_config(tmp_path: Path) -> None:
    db = _write_db(tmp_path / "cc-switch.db", _sample_rows())
    service, registry, paths = _service(tmp_path, db)
    before_hash = _sha256(db)
    request = CcSwitchImportRequest(
        selections=[
            CcSwitchImportSelection(source_id="p-key"),
            CcSwitchImportSelection(source_id="p-token"),
        ]
    )
    result = service.import_selected(request)
    assert len(result.created) == 2
    assert result.skipped == []
    assert result.errors == []
    assert all(profile.has_secret for profile in result.created)
    config_text = (paths.config_file).read_text(encoding="utf-8")
    assert "sk-secret" not in config_text
    assert "token-secret" not in config_text
    assert _sha256(db) == before_hash
    assert len(registry.list_profiles()) == 2


def test_import_is_idempotent_via_source_id(tmp_path: Path) -> None:
    db = _write_db(tmp_path / "cc-switch.db", _sample_rows())
    service, _registry, _ = _service(tmp_path, db)
    request = CcSwitchImportRequest(selections=[CcSwitchImportSelection(source_id="p-key")])
    assert len(service.import_selected(request).created) == 1
    preview = service.preview()
    imported = next(c for c in preview.candidates if c.source_id == "p-key")
    assert imported.already_imported is True
    second = service.import_selected(request)
    assert second.created == []
    assert second.skipped == ["p-key"]


def test_import_dual_credentials_requires_explicit_auth_kind(tmp_path: Path) -> None:
    db = _write_db(tmp_path / "cc-switch.db", _sample_rows())
    service, _, _ = _service(tmp_path, db)
    request = CcSwitchImportRequest(selections=[CcSwitchImportSelection(source_id="p-dual")])
    result = service.import_selected(request)
    assert result.created == []
    assert result.errors[0].code == AUTH_KIND_REQUIRED


def test_import_dual_credentials_with_selection_succeeds(tmp_path: Path) -> None:
    db = _write_db(tmp_path / "cc-switch.db", _sample_rows())
    service, registry, _ = _service(tmp_path, db)
    request = CcSwitchImportRequest(
        selections=[
            CcSwitchImportSelection(
                source_id="p-dual", auth_kind=AuthKind.API_KEY, name="选好的名字"
            )
        ]
    )
    result = service.import_selected(request)
    assert len(result.created) == 1
    assert result.created[0].auth_kind is AuthKind.API_KEY
    assert result.created[0].name == "选好的名字"
    assert len(registry.list_profiles()) == 1


def test_import_reports_unknown_source(tmp_path: Path) -> None:
    db = _write_db(tmp_path / "cc-switch.db", _sample_rows())
    service, _, _ = _service(tmp_path, db)
    result = service.import_selected(
        CcSwitchImportRequest(selections=[CcSwitchImportSelection(source_id="nope")])
    )
    assert result.errors[0].code == SOURCE_NOT_FOUND


def test_schema_without_required_columns_is_rejected(tmp_path: Path) -> None:
    db = tmp_path / "drifted.db"
    connection = sqlite3.connect(db)
    try:
        connection.execute("CREATE TABLE providers (id TEXT PRIMARY KEY, app_type TEXT)")
        connection.commit()
    finally:
        connection.close()
    service, _, _ = _service(tmp_path, db)
    with pytest.raises(AppError) as captured:
        service.preview()
    assert captured.value.code == SCHEMA_UNSUPPORTED
