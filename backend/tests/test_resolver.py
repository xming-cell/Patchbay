"""Resolver: exactly one credential variable, inherited env stripped."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.core.errors import AppError
from app.core.paths import AppPaths
from app.repositories.secrets import FileSecretStore
from app.schemas.profile import AuthKind, EffortLevel, ModelMap, Profile
from app.services.resolver import NO_CREDENTIALS, ResolverService


def _profile(
    profile_id: str = "p1",
    *,
    auth_kind: AuthKind = AuthKind.API_KEY,
    base_url: str | None = "https://api.example.com",
    model_map: ModelMap | None = None,
    effort: EffortLevel | None = EffortLevel.HIGH,
    extra_env: dict[str, str] | None = None,
) -> Profile:
    now = datetime.now(UTC)
    return Profile(
        id=profile_id,
        name="测试 Profile",
        base_url=base_url,
        auth_kind=auth_kind,
        model_map=model_map if model_map is not None else ModelMap(main="claude-sonnet-4"),
        effort=effort,
        extra_env=extra_env if extra_env is not None else {},
        created_at=now,
        updated_at=now,
    )


def _resolver(tmp_path: Path) -> tuple[ResolverService, FileSecretStore, AppPaths]:
    paths = AppPaths(tmp_path / "patchbay")
    secrets = FileSecretStore(paths)
    return ResolverService(paths, secrets), secrets, paths


def test_api_key_profile_injects_only_api_key(tmp_path: Path) -> None:
    resolver, secrets, _ = _resolver(tmp_path)
    profile = _profile()
    secrets.set(profile.id, "sk-test")
    config = resolver.resolve(profile)
    assert config.env["ANTHROPIC_API_KEY"] == "sk-test"
    assert "ANTHROPIC_AUTH_TOKEN" not in config.env


def test_auth_token_profile_injects_only_auth_token(tmp_path: Path) -> None:
    resolver, secrets, _ = _resolver(tmp_path)
    profile = _profile(auth_kind=AuthKind.AUTH_TOKEN)
    secrets.set(profile.id, "token-test")
    config = resolver.resolve(profile)
    assert config.env["ANTHROPIC_AUTH_TOKEN"] == "token-test"
    assert "ANTHROPIC_API_KEY" not in config.env


def test_auth_kind_none_injects_no_credential(tmp_path: Path) -> None:
    resolver, _, _ = _resolver(tmp_path)
    config = resolver.resolve(_profile(auth_kind=AuthKind.NONE))
    assert "ANTHROPIC_API_KEY" not in config.env
    assert "ANTHROPIC_AUTH_TOKEN" not in config.env
    assert any("auth_kind=none" in warning for warning in config.warnings)


def test_missing_secret_is_reported(tmp_path: Path) -> None:
    resolver, _, _ = _resolver(tmp_path)
    with pytest.raises(AppError) as captured:
        resolver.resolve(_profile())
    assert captured.value.code == NO_CREDENTIALS


def test_model_slots_map_to_claude_code_variables(tmp_path: Path) -> None:
    resolver, secrets, _ = _resolver(tmp_path)
    model_map = ModelMap(
        main="main-model",
        opus="opus-model",
        sonnet="sonnet-model",
        haiku="haiku-model",
        fable="fable-model",
        small_fast="small-model",
        subagent="subagent-model",
    )
    profile = _profile(model_map=model_map)
    secrets.set(profile.id, "sk-test")
    config = resolver.resolve(profile)
    assert config.env["ANTHROPIC_MODEL"] == "main-model"
    assert config.env["ANTHROPIC_DEFAULT_OPUS_MODEL"] == "opus-model"
    assert config.env["ANTHROPIC_DEFAULT_SONNET_MODEL"] == "sonnet-model"
    assert config.env["ANTHROPIC_DEFAULT_HAIKU_MODEL"] == "haiku-model"
    assert config.env["ANTHROPIC_DEFAULT_FABLE_MODEL"] == "fable-model"
    assert config.env["ANTHROPIC_SMALL_FAST_MODEL"] == "small-model"
    assert config.env["CLAUDE_CODE_SUBAGENT_MODEL"] == "subagent-model"
    assert config.env["CLAUDE_CODE_EFFORT_LEVEL"] == "high"


def test_session_model_and_effort_override_profile_values(tmp_path: Path) -> None:
    resolver, secrets, _ = _resolver(tmp_path)
    profile = _profile(
        model_map=ModelMap(main="main-model", sonnet="sonnet-model"),
        effort=EffortLevel.HIGH,
        extra_env={"PATCHBAY_MODE": "test"},
    )
    secrets.set(profile.id, "sk-test")
    config = resolver.resolve(profile, model="sonnet-model", effort=EffortLevel.LOW)

    assert config.model == "sonnet-model"
    assert config.effort is EffortLevel.LOW
    assert config.env["ANTHROPIC_MODEL"] == "sonnet-model"
    assert config.env["CLAUDE_CODE_EFFORT_LEVEL"] == "low"


def test_build_environment_accepts_session_overrides(tmp_path: Path) -> None:
    resolver, secrets, _ = _resolver(tmp_path)
    profile = _profile(model_map=ModelMap(main="main-model"), effort=EffortLevel.HIGH)
    secrets.set(profile.id, "sk-test")
    inherited = {
        "ANTHROPIC_MODEL": "inherited-model",
        "CLAUDE_CODE_EFFORT_LEVEL": "max",
    }

    environment = resolver.build_environment(
        profile, inherited, model="session-model", effort=EffortLevel.MEDIUM
    )
    assert environment["ANTHROPIC_MODEL"] == "session-model"
    assert environment["CLAUDE_CODE_EFFORT_LEVEL"] == "medium"


def test_config_dir_and_base_url_are_injected(tmp_path: Path) -> None:
    resolver, secrets, paths = _resolver(tmp_path)
    profile = _profile()
    secrets.set(profile.id, "sk-test")
    config = resolver.resolve(profile)
    assert config.config_dir == str(paths.claude_dir)
    assert config.env["CLAUDE_CONFIG_DIR"] == str(paths.claude_dir)
    assert config.env["ANTHROPIC_BASE_URL"] == "https://api.example.com"


def test_missing_base_url_adds_warning(tmp_path: Path) -> None:
    resolver, secrets, _ = _resolver(tmp_path)
    profile = _profile(base_url=None)
    secrets.set(profile.id, "sk-test")
    config = resolver.resolve(profile)
    assert "ANTHROPIC_BASE_URL" not in config.env
    assert any("base_url" in warning for warning in config.warnings)


def test_extra_env_is_applied(tmp_path: Path) -> None:
    resolver, secrets, _ = _resolver(tmp_path)
    profile = _profile(extra_env={"PATCHBAY_MODE": "test", "PATH": "/profile/bin"})
    secrets.set(profile.id, "sk-test")
    config = resolver.resolve(profile)
    assert config.env["PATCHBAY_MODE"] == "test"
    environment = resolver.build_environment(profile, {"PATH": "/usr/bin"})
    assert environment["PATH"] == "/profile/bin"


def test_build_environment_strips_inherited_variables(tmp_path: Path) -> None:
    resolver, secrets, _ = _resolver(tmp_path)
    profile = _profile()
    secrets.set(profile.id, "sk-test")
    inherited = {
        "PATH": "/usr/bin",
        "ANTHROPIC_API_KEY": "inherited-key",
        "ANTHROPIC_AUTH_TOKEN": "inherited-token",
        "ANTHROPIC_BASE_URL": "https://inherited.example.com",
        "CLAUDE_CONFIG_DIR": "/tmp/inherited",
        "CLAUDE_CODE_EFFORT_LEVEL": "max",
        "AWS_SECRET_ACCESS_KEY": "inherited-secret",
        "UNRELATED": "keep",
    }
    environment = resolver.build_environment(profile, inherited)
    assert environment["PATH"] == "/usr/bin"
    assert environment["UNRELATED"] == ""
    assert environment["AWS_SECRET_ACCESS_KEY"] == ""
    assert environment["ANTHROPIC_AUTH_TOKEN"] == ""
    assert environment["ANTHROPIC_API_KEY"] == "sk-test"
    assert environment["ANTHROPIC_BASE_URL"] == "https://api.example.com"
    assert environment["CLAUDE_CONFIG_DIR"] != "/tmp/inherited"
    assert environment["CLAUDE_CODE_EFFORT_LEVEL"] == "high"


def test_build_environment_keeps_os_and_network_whitelist(tmp_path: Path) -> None:
    resolver, secrets, _ = _resolver(tmp_path)
    profile = _profile()
    secrets.set(profile.id, "sk-test")
    inherited = {
        "PATH": "/usr/bin",
        "SystemRoot": "C:\\Windows",
        "TEMP": "/tmp",
        "HTTPS_PROXY": "http://proxy.example.com:8080",
        "SSL_CERT_FILE": "/etc/ssl/certs/ca.pem",
        "NODE_EXTRA_CA_CERTS": "/etc/ssl/certs/node.pem",
        "LANG": "zh_CN.UTF-8",
        "AWS_SECRET_ACCESS_KEY": "inherited-secret",
        "UNRELATED": "keep",
    }
    environment = resolver.build_environment(profile, inherited)
    assert environment["SystemRoot"] == "C:\\Windows"
    assert environment["TEMP"] == "/tmp"
    assert environment["HTTPS_PROXY"] == "http://proxy.example.com:8080"
    assert environment["SSL_CERT_FILE"] == "/etc/ssl/certs/ca.pem"
    assert environment["NODE_EXTRA_CA_CERTS"] == "/etc/ssl/certs/node.pem"
    assert environment["LANG"] == "zh_CN.UTF-8"
    assert environment["AWS_SECRET_ACCESS_KEY"] == ""
    assert environment["UNRELATED"] == ""
