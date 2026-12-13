"""HTTP contract for the environment endpoints, using a fake registry source."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from support import FakeEnvSource

from app.api.env import get_env_service
from app.core.local_auth import RuntimeInfo
from app.main import app
from app.repositories.windows_env import RawEnvVar
from app.schemas.env import EnvScopeName
from app.services.env_vars import EnvVarsService


class FakeWslEnv:
    def __init__(self) -> None:
        self.distros = ["Ubuntu-24.04", "Debian"]
        self.error_distros: set[str] = set()

    def list_distros(
        self,
        *,
        force: bool = False,
        deadline: float | None = None,
    ) -> list[str]:
        return list(self.distros)

    def read_env(
        self,
        distro: str,
        *,
        force: bool = False,
        deadline: float | None = None,
    ) -> dict[str, str]:
        if distro in self.error_distros:
            raise OSError("wsl timeout")
        if distro == "Debian":
            return {"EDITOR": "nano"}
        return {"EDITOR": "vim", "API_KEY": "wsl-live-1234567890"}


@dataclass
class ApiClient:
    client: TestClient
    headers: dict[str, str]
    source: FakeEnvSource


def _default_source() -> FakeEnvSource:
    return FakeEnvSource(
        scopes={
            EnvScopeName.USER: [
                RawEnvVar("API_KEY", "sk-live-1234567890"),
                RawEnvVar("EDITOR", "vim"),
                RawEnvVar("PATH", r"C:\Windows;%SystemRoot%\System32;;"),
            ],
            EnvScopeName.MACHINE: [
                RawEnvVar("SystemRoot", r"C:\Windows"),
                RawEnvVar("MACHINE_TOKEN", "abcdef1234567890"),
            ],
        }
    )


@pytest.fixture()
def api(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ApiClient:
    monkeypatch.setenv("PATCHBAY_HOME", str(tmp_path))
    app.dependency_overrides.clear()
    source = _default_source()
    app.dependency_overrides[get_env_service] = lambda: EnvVarsService(source)
    with TestClient(app) as client:
        runtime = RuntimeInfo.model_validate_json(
            (tmp_path / "runtime.json").read_text(encoding="utf-8")
        )
        headers = {"Authorization": f"Bearer {runtime.token}"}
        yield ApiClient(client=client, headers=headers, source=source)
    app.dependency_overrides.clear()


def test_snapshot_returns_both_scopes_and_masks_secrets(api: ApiClient) -> None:
    response = api.client.get("/api/env", headers=api.headers)

    assert response.status_code == 200
    body = response.json()
    assert body["supported"] is True
    assert [scope["scope"] for scope in body["scopes"]] == ["user", "machine"]
    user = {item["name"]: item for item in body["scopes"][0]["variables"]}
    assert user["API_KEY"]["is_secret"] is True
    assert user["API_KEY"]["value"] == "sk-l••••7890"
    assert user["PATH"]["entries"][0]["raw"] == r"C:\Windows"
    assert body["scopes"][0]["warnings"] == ["PATH 中有 2 个空条目已忽略"]
    assert "sk-live-1234567890" not in response.text


def test_snapshot_does_not_leak_secrets_referenced_by_path(api: ApiClient) -> None:
    api.source.scopes[EnvScopeName.USER] = [
        raw for raw in api.source.scopes[EnvScopeName.USER] if raw.name != "PATH"
    ] + [RawEnvVar("PATH", r"%API_KEY%\bin")]

    response = api.client.get("/api/env", headers=api.headers)

    assert response.status_code == 200
    assert "sk-live-1234567890" not in response.text
    body = response.json()
    user = {item["name"]: item for item in body["scopes"][0]["variables"]}
    assert user["PATH"]["expanded_value"] == "••••••••\\bin"
    assert user["PATH"]["entries"][0]["expanded"] == "••••••••\\bin"


def test_snapshot_adds_separate_wsl_scope_and_masks_wsl_secret(api: ApiClient) -> None:
    wsl = FakeWslEnv()
    wsl.distros = ["Ubuntu-24.04", "Debian"]
    app.dependency_overrides[get_env_service] = lambda: EnvVarsService(api.source, wsl=wsl)

    response = api.client.get("/api/env", headers=api.headers)

    assert response.status_code == 200
    body = response.json()
    wsl_scopes = [scope for scope in body["scopes"] if scope["source"] == "wsl"]
    assert [scope["distro"] for scope in wsl_scopes] == ["Ubuntu-24.04", "Debian"]
    ubuntu = {item["name"]: item for item in wsl_scopes[0]["variables"]}
    assert ubuntu["API_KEY"]["is_secret"] is True
    assert ubuntu["API_KEY"]["value"] == "wsl-••••7890"
    assert "wsl-live-1234567890" not in response.text


def test_snapshot_keeps_windows_scopes_when_one_wsl_distro_fails(api: ApiClient) -> None:
    wsl = FakeWslEnv()
    wsl.error_distros = {"Debian"}
    app.dependency_overrides[get_env_service] = lambda: EnvVarsService(api.source, wsl=wsl)

    response = api.client.get("/api/env", headers=api.headers)

    assert response.status_code == 200
    body = response.json()
    assert [scope["scope"] for scope in body["scopes"]] == ["user", "machine", "wsl"]
    assert any("Debian" in warning for warning in body["warnings"])


def test_export_is_masked_and_marked_not_revealed(api: ApiClient) -> None:
    response = api.client.get("/api/env/export", headers=api.headers)

    assert response.status_code == 200
    body = response.json()
    assert body["values_revealed"] is False
    assert body["supported"] is True
    assert "sk-live-1234567890" not in response.text


def test_reveal_returns_plaintext_for_a_secret(api: ApiClient) -> None:
    response = api.client.get(
        "/api/env/variable",
        params={"scope": "user", "name": "API_KEY"},
        headers=api.headers,
    )

    assert response.status_code == 200
    assert response.json() == {"name": "API_KEY", "value": "sk-live-1234567890"}


def test_reveal_rejects_unknown_and_non_secret_variables(api: ApiClient) -> None:
    missing = api.client.get(
        "/api/env/variable",
        params={"scope": "user", "name": "NOPE"},
        headers=api.headers,
    )
    assert missing.status_code == 404
    assert missing.json()["code"] == "env_var_not_found"

    plain = api.client.get(
        "/api/env/variable",
        params={"scope": "user", "name": "EDITOR"},
        headers=api.headers,
    )
    assert plain.status_code == 400
    assert plain.json()["code"] == "env_not_secret"


def test_invalid_scope_is_a_validation_error(api: ApiClient) -> None:
    response = api.client.get(
        "/api/env/variable",
        params={"scope": "process", "name": "API_KEY"},
        headers=api.headers,
    )

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"


def test_unsupported_platform_returns_no_scopes(api: ApiClient) -> None:
    api.source.supported = False

    response = api.client.get("/api/env", headers=api.headers)

    assert response.status_code == 200
    assert response.json()["supported"] is False
    assert response.json()["scopes"] == []


def test_read_failure_returns_env_read_failed(api: ApiClient) -> None:
    api.source.read_error = OSError("denied")

    response = api.client.get("/api/env", headers=api.headers)

    assert response.status_code == 500
    assert response.json()["code"] == "env_read_failed"
    assert "denied" in response.json()["message"]


def test_open_editor_success(api: ApiClient) -> None:
    response = api.client.post("/api/env/open-editor", headers=api.headers)

    assert response.status_code == 200
    assert response.json()["opened"] is True
    assert response.json()["fallback"] is False
    assert api.source.editor_calls == 1


def test_open_editor_falls_back_when_spawn_fails(api: ApiClient) -> None:
    api.source.editor_error = OSError("spawn failed")

    response = api.client.post("/api/env/open-editor", headers=api.headers)

    assert response.status_code == 200
    body = response.json()
    assert body["opened"] is False
    assert body["fallback"] is True
    assert "spawn failed" in body["message"]


def test_open_editor_falls_back_on_unsupported_platform(api: ApiClient) -> None:
    api.source.supported = False

    response = api.client.post("/api/env/open-editor", headers=api.headers)

    assert response.status_code == 200
    assert response.json()["opened"] is False
    assert response.json()["fallback"] is True


def test_open_path_keeps_windows_path_as_single_value(api: ApiClient) -> None:
    path = r"C:\Program Files\Tools & Scripts"

    response = api.client.post(
        "/api/env/open-path",
        json={"path": path, "source": "windows"},
        headers=api.headers,
    )

    assert response.status_code == 200
    assert response.json() == {"opened": True, "message": "已在资源管理器中打开目录。"}
    assert api.source.opened_paths == [path]


def test_open_path_converts_wsl_absolute_path_to_unc(api: ApiClient) -> None:
    response = api.client.post(
        "/api/env/open-path",
        json={
            "path": "/home/dev/tool & scripts",
            "source": "wsl",
            "distro": "Debian",
        },
        headers=api.headers,
    )

    assert response.status_code == 200
    assert api.source.opened_paths == [r"\\wsl.localhost\Debian\home\dev\tool & scripts"]


def test_open_path_rejects_relative_path(api: ApiClient) -> None:
    response = api.client.post(
        "/api/env/open-path",
        json={"path": "relative/path", "source": "windows"},
        headers=api.headers,
    )

    assert response.status_code == 400
    assert response.json()["code"] == "env_path_invalid"


def test_open_path_rejects_unsupported_environment_source(api: ApiClient) -> None:
    api.source.supported = False

    response = api.client.post(
        "/api/env/open-path",
        json={"path": r"C:\Tools", "source": "windows"},
        headers=api.headers,
    )

    assert response.status_code == 400
    assert response.json()["code"] == "env_unsupported"
    assert api.source.opened_paths == []


def test_every_env_endpoint_requires_token(api: ApiClient) -> None:
    endpoints = [
        ("GET", "/api/env"),
        ("GET", "/api/env/variable?scope=user&name=API_KEY"),
        ("GET", "/api/env/export"),
        ("POST", "/api/env/open-editor"),
        ("POST", "/api/env/open-path"),
    ]
    for method, path in endpoints:
        response = api.client.request(method, path)
        assert response.status_code == 401, (method, path)
        assert response.json()["code"] == "unauthorized"
