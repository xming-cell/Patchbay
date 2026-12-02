"""HTTP contract: bearer auth, CRUD, CC Switch import and the Doctor route."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.profiles import get_doctor_service, get_registry
from app.core.local_auth import RuntimeInfo
from app.core.paths import resolve_app_paths
from app.main import app
from app.services.doctor import DoctorPlan, DoctorService, DoctorTrace, ToolCall

PROVIDERS_DDL = (
    "CREATE TABLE providers (id TEXT PRIMARY KEY, name TEXT, settings_config TEXT, app_type TEXT)"
)


@dataclass
class ApiClient:
    client: TestClient
    headers: dict[str, str]
    home: Path

    def request(self, method: str, path: str, **kwargs: object) -> object:
        return self.client.request(method, path, headers=self.headers, **kwargs)


def _write_cc_switch_db(path: Path) -> Path:
    connection = sqlite3.connect(path)
    try:
        connection.execute(PROVIDERS_DDL)
        connection.execute(
            "INSERT INTO providers (id, name, settings_config, app_type) VALUES (?, ?, ?, ?)",
            (
                "provider-1",
                "CC Switch 供应商",
                json.dumps({"env": {"ANTHROPIC_API_KEY": "sk-ccswitch"}}),
                "claude",
            ),
        )
        connection.commit()
    finally:
        connection.close()
    return path


MARKER_PATTERN = re.compile(r"hidden context marker = ([A-Z0-9]{8})")


class _PassingRunner:
    async def execute(self, plan: DoctorPlan, trace: DoctorTrace) -> None:
        marker = MARKER_PATTERN.search(plan.prompt)
        assert marker is not None
        trace.deltas = 2
        trace.assistant_messages = 1
        trace.text_parts = ["ok"]
        trace.tool_calls = [ToolCall("Write", {}), ToolCall("Bash", {})]
        trace.denials = ["Write", "Bash"]
        trace.saw_result = True
        trace.result_text = f"marker: {marker.group(1)}"


@pytest.fixture()
def api(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ApiClient:
    monkeypatch.setenv("PATCHBAY_HOME", str(tmp_path))
    app.dependency_overrides.clear()
    with TestClient(app) as client:
        runtime = RuntimeInfo.model_validate_json(
            (tmp_path / "runtime.json").read_text(encoding="utf-8")
        )
        headers = {"Authorization": f"Bearer {runtime.token}"}
        yield ApiClient(client=client, headers=headers, home=tmp_path)
    app.dependency_overrides.clear()


def test_health_stays_public(api: ApiClient) -> None:
    response = api.client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_every_api_endpoint_requires_token(api: ApiClient) -> None:
    endpoints = [
        ("GET", "/api/profiles"),
        ("POST", "/api/profiles"),
        ("PATCH", "/api/profiles/unknown"),
        ("DELETE", "/api/profiles/unknown"),
        ("POST", "/api/profiles/import/cc-switch/preview"),
        ("POST", "/api/profiles/import/cc-switch"),
        ("POST", "/api/profiles/unknown/test"),
        ("GET", "/api/doctor/probes"),
    ]
    for method, path in endpoints:
        response = api.client.request(method, path)
        assert response.status_code == 401, (method, path)
        assert response.json()["code"] == "unauthorized"


def test_wrong_token_is_rejected(api: ApiClient) -> None:
    response = api.client.get("/api/profiles", headers={"Authorization": "Bearer wrong"})
    assert response.status_code == 401
    assert response.json() == {"code": "unauthorized", "message": "缺少或无效的本地访问令牌"}


def test_profile_crud_flow(api: ApiClient) -> None:
    created = api.request(
        "POST",
        "/api/profiles",
        json={"name": "工作", "auth_kind": "api_key", "secret": "sk-super-secret"},
    )
    assert created.status_code == 201
    payload = created.json()
    assert payload["has_secret"] is True
    assert payload["source"] == "manual"
    profile_id = payload["id"]

    config_text = (api.home / "config.json").read_text(encoding="utf-8")
    assert "sk-super-secret" not in config_text

    listed = api.request("GET", "/api/profiles")
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [profile_id]

    patched = api.request("PATCH", f"/api/profiles/{profile_id}", json={"name": "新名字"})
    assert patched.status_code == 200
    assert patched.json()["name"] == "新名字"

    deleted = api.request("DELETE", f"/api/profiles/{profile_id}")
    assert deleted.status_code == 200
    assert deleted.json() == {"id": profile_id, "deleted": True}
    assert api.request("GET", "/api/profiles").json() == []


def test_create_without_secret_uses_error_envelope(api: ApiClient) -> None:
    response = api.request("POST", "/api/profiles", json={"name": "无凭据", "auth_kind": "api_key"})
    assert response.status_code == 400
    body = response.json()
    assert body["code"] == "secret_required"
    assert isinstance(body["message"], str)


def test_validation_error_uses_error_envelope(api: ApiClient) -> None:
    response = api.request("POST", "/api/profiles", json={"name": "", "auth_kind": "none"})
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "validation_error"
    assert "名称" in body["message"]


def test_unknown_profile_returns_404(api: ApiClient) -> None:
    response = api.request("PATCH", "/api/profiles/missing", json={"name": "x"})
    assert response.status_code == 404
    assert response.json()["code"] == "profile_not_found"


def test_cc_switch_preview_and_import(
    api: ApiClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = _write_cc_switch_db(tmp_path / "cc-switch.db")
    monkeypatch.setenv("PATCHBAY_CC_SWITCH_DB", str(db))
    preview = api.request("POST", "/api/profiles/import/cc-switch/preview")
    assert preview.status_code == 200
    candidates = preview.json()["candidates"]
    assert [candidate["source_id"] for candidate in candidates] == ["provider-1"]
    assert candidates[0]["auth_kinds"] == ["api_key"]

    imported = api.request(
        "POST", "/api/profiles/import/cc-switch", json={"selections": [{"source_id": "provider-1"}]}
    )
    assert imported.status_code == 200
    body = imported.json()
    assert len(body["created"]) == 1
    assert body["created"][0]["source"] == "ccswitch"
    assert body["created"][0]["has_secret"] is True

    again = api.request(
        "POST", "/api/profiles/import/cc-switch", json={"selections": [{"source_id": "provider-1"}]}
    )
    assert again.status_code == 200
    assert again.json()["skipped"] == ["provider-1"]


def test_missing_cc_switch_db_returns_error(
    api: ApiClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PATCHBAY_CC_SWITCH_DB", str(tmp_path / "missing.db"))
    response = api.request("POST", "/api/profiles/import/cc-switch/preview")
    assert response.status_code == 400
    assert response.json()["code"] == "cc_switch_db_missing"


def test_doctor_probes_endpoint(api: ApiClient) -> None:
    response = api.request("GET", "/api/doctor/probes")
    assert response.status_code == 200
    probes = response.json()["probes"]
    assert [probe["name"] for probe in probes] == [
        "dialogue",
        "streaming",
        "tool_use",
        "long_context",
        "protection",
    ]
    assert all(probe["requires_credentials"] for probe in probes)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_read_only_global_config_sources_stay_identical(
    api: ApiClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """T11: CRUD, import and Doctor never touch global AI config or the CC Switch DB."""
    home = tmp_path / "home"
    settings_path = home / ".claude" / "settings.json"
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    settings_path.write_text('{"env": {"ANTHROPIC_API_KEY": "native-secret"}}\n', encoding="utf-8")
    claude_json = home / ".claude.json"
    claude_json.write_text('{"projects": {}}\n', encoding="utf-8")
    db = _write_cc_switch_db(tmp_path / "cc-switch.db")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("PATCHBAY_CC_SWITCH_DB", str(db))
    read_only_paths = (settings_path, claude_json, db)
    before = {path: _sha256(path) for path in read_only_paths}

    created = api.request(
        "POST",
        "/api/profiles",
        json={"name": "只读校验", "auth_kind": "api_key", "secret": "sk-crud"},
    )
    assert created.status_code == 201
    profile_id = created.json()["id"]
    patched = api.request("PATCH", f"/api/profiles/{profile_id}", json={"name": "只读校验-改"})
    assert patched.status_code == 200
    assert api.request("DELETE", f"/api/profiles/{profile_id}").status_code == 200

    preview = api.request("POST", "/api/profiles/import/cc-switch/preview")
    assert preview.status_code == 200
    imported = api.request(
        "POST",
        "/api/profiles/import/cc-switch",
        json={"selections": [{"source_id": "provider-1"}]},
    )
    assert imported.status_code == 200
    imported_id = imported.json()["created"][0]["id"]

    service = DoctorService(
        resolve_app_paths(),
        get_registry(),
        runner=_PassingRunner(),
        base_environment={},
    )
    app.dependency_overrides[get_doctor_service] = lambda: service
    report = api.request("POST", f"/api/profiles/{imported_id}/test")
    assert report.status_code == 200
    assert report.json()["overall"] == "pass"

    after = {path: _sha256(path) for path in read_only_paths}
    assert after == before
