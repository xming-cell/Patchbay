"""Service rules: masking, PATH splitting, export, reveal and open-editor."""

from __future__ import annotations

import sys

import pytest
from support import FakeEnvSource

from app.core.errors import AppError
from app.repositories.windows_env import (
    EDITOR_ARGV,
    RawEnvVar,
    UnsupportedEnvSource,
    WindowsEnvSource,
)
from app.schemas.env import EnvScopeName
from app.services.env_vars import (
    EnvVarsService,
    expand_windows_variables,
    is_secret_name,
    mask_secret,
)


def _source(
    user: list[RawEnvVar] | None = None,
    machine: list[RawEnvVar] | None = None,
    **kwargs: object,
) -> FakeEnvSource:
    return FakeEnvSource(
        scopes={
            EnvScopeName.USER: user or [],
            EnvScopeName.MACHINE: machine or [],
        },
        **kwargs,
    )


def test_mask_keeps_edges_only_when_enough_characters_are_hidden() -> None:
    assert mask_secret("sk-live-1234567890") == "sk-l••••7890"
    assert mask_secret("short") == "••••••••"
    assert mask_secret("") == "••••••••"


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("API_KEY", True),
        ("ANTHROPIC_AUTH_TOKEN", True),
        ("PASSWORD_HASH", True),
        ("CREDENTIALS", True),
        ("KEYBOARD_LAYOUT", False),
        ("MONKEY", False),
        ("EDITOR", False),
    ],
)
def test_secret_name_requires_a_whole_underscore_segment(name: str, expected: bool) -> None:
    assert is_secret_name(name) is expected


def test_snapshot_masks_secret_values_in_both_scopes() -> None:
    service = EnvVarsService(
        _source(
            user=[
                RawEnvVar("API_KEY", "sk-live-1234567890"),
                RawEnvVar("EDITOR", "vim"),
            ],
            machine=[
                RawEnvVar("MACHINE_TOKEN", "abcdef1234567890"),
            ],
        )
    )

    snapshot = service.snapshot()

    assert [scope.scope for scope in snapshot.scopes] == [
        EnvScopeName.USER,
        EnvScopeName.MACHINE,
    ]
    user_values = {item.name: item for item in snapshot.scopes[0].variables}
    machine_values = {item.name: item for item in snapshot.scopes[1].variables}
    assert user_values["API_KEY"].is_secret is True
    assert user_values["API_KEY"].value == "sk-l••••7890"
    assert user_values["EDITOR"].is_secret is False
    assert user_values["EDITOR"].value == "vim"
    assert machine_values["MACHINE_TOKEN"].value == "abcd••••7890"
    assert "sk-live-1234567890" not in snapshot.model_dump_json()
    assert "abcdef1234567890" not in snapshot.model_dump_json()


def test_snapshot_sorts_variables_by_name() -> None:
    service = EnvVarsService(
        _source(
            user=[
                RawEnvVar("ZED", "1"),
                RawEnvVar("alpha", "2"),
                RawEnvVar("Beta", "3"),
            ]
        )
    )

    names = [item.name for item in service.snapshot().scopes[0].variables]

    assert names == ["alpha", "Beta", "ZED"]


def test_path_is_split_into_entries_and_empty_parts_warn() -> None:
    raw_path = r"C:\Windows;%SystemRoot%\System32;;D:\Tools;"
    service = EnvVarsService(
        _source(
            user=[RawEnvVar("PATH", raw_path)],
            machine=[RawEnvVar("SystemRoot", r"C:\Windows")],
        )
    )

    scope = service.snapshot().scopes[0]
    path = next(item for item in scope.variables if item.name == "PATH")

    assert [entry.raw for entry in path.entries] == [
        r"C:\Windows",
        r"%SystemRoot%\System32",
        r"D:\Tools",
    ]
    assert path.entries[1].expanded == r"C:\Windows\System32"
    assert scope.warnings == ["PATH 中有 2 个空条目已忽略"]
    assert path.value == raw_path


def test_path_name_is_case_insensitive() -> None:
    service = EnvVarsService(_source(user=[RawEnvVar("Path", r"C:\One;D:\Two")]))

    path = service.snapshot().scopes[0].variables[0]

    assert [entry.raw for entry in path.entries] == [r"C:\One", r"D:\Two"]


def test_non_path_variable_keeps_semicolons() -> None:
    service = EnvVarsService(_source(user=[RawEnvVar("MAVEN_OPTS", "-Xmx1g;-Dfoo=bar")]))

    variable = service.snapshot().scopes[0].variables[0]

    assert variable.value == "-Xmx1g;-Dfoo=bar"
    assert variable.entries == []


def test_expand_windows_variables_keeps_unknown_placeholders() -> None:
    assert (
        expand_windows_variables(r"%Known%\bin;%Unknown%", {"KNOWN": r"C:\Known"})
        == r"C:\Known\bin;%Unknown%"
    )


def test_unsupported_platform_returns_no_scopes() -> None:
    service = EnvVarsService(UnsupportedEnvSource())

    snapshot = service.snapshot()

    assert snapshot.supported is False
    assert snapshot.platform == sys.platform
    assert snapshot.scopes == []


def test_reveal_returns_plaintext_only_for_a_secret() -> None:
    service = EnvVarsService(
        _source(user=[RawEnvVar("API_KEY", "sk-live-1234567890"), RawEnvVar("EDITOR", "vim")])
    )

    revealed = service.reveal(EnvScopeName.USER, "api_key")

    assert revealed.name == "API_KEY"
    assert revealed.value == "sk-live-1234567890"
    with pytest.raises(AppError) as captured:
        service.reveal(EnvScopeName.USER, "EDITOR")
    assert captured.value.code == "env_not_secret"
    with pytest.raises(AppError) as missing:
        service.reveal(EnvScopeName.USER, "NOPE")
    assert missing.value.code == "env_var_not_found"
    assert missing.value.status_code == 404


def test_reveal_rejects_unsupported_platform() -> None:
    with pytest.raises(AppError) as captured:
        EnvVarsService(UnsupportedEnvSource()).reveal(EnvScopeName.USER, "API_KEY")
    assert captured.value.code == "env_unsupported"


def test_export_never_contains_plaintext_secrets() -> None:
    service = EnvVarsService(_source(user=[RawEnvVar("API_KEY", "sk-live-1234567890")]))

    payload = service.export()

    assert payload.values_revealed is False
    assert payload.supported is True
    assert payload.scopes[0].variables[0].value == "sk-l••••7890"
    assert "sk-live-1234567890" not in payload.model_dump_json()


def test_open_editor_returns_success() -> None:
    source = _source()

    result = EnvVarsService(source).open_editor()

    assert result.opened is True
    assert result.fallback is False
    assert source.editor_calls == 1


def test_open_editor_falls_back_when_spawn_fails() -> None:
    source = _source(editor_error=OSError("boom"))

    result = EnvVarsService(source).open_editor()

    assert result.opened is False
    assert result.fallback is True
    assert "boom" in result.message


def test_open_editor_falls_back_on_unsupported_platform() -> None:
    result = EnvVarsService(UnsupportedEnvSource()).open_editor()

    assert result.opened is False
    assert result.fallback is True


def test_read_failure_is_mapped_to_env_read_failed() -> None:
    source = _source(read_error=OSError("denied"))

    with pytest.raises(AppError) as captured:
        EnvVarsService(source).snapshot()

    assert captured.value.code == "env_read_failed"
    assert captured.value.status_code == 500


def test_windows_source_opens_fixed_argv_without_shell(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[list[str], dict[str, object]]] = []

    def fake_popen(argv: list[str], **kwargs: object) -> None:
        calls.append((argv, kwargs))

    monkeypatch.setattr("app.repositories.windows_env.subprocess.Popen", fake_popen)

    WindowsEnvSource().open_editor()

    assert len(calls) == 1
    argv, kwargs = calls[0]
    assert argv == list(EDITOR_ARGV)
    assert kwargs["shell"] is False


def test_windows_registry_reads_the_machine_path() -> None:
    if sys.platform != "win32":
        pytest.skip("真实注册表读取只在 Windows 上验证")
    values = WindowsEnvSource().read(EnvScopeName.MACHINE)
    assert any(item.name.upper() == "PATH" for item in values)
