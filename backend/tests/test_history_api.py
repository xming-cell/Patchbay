"""History HTTP surface: auth, list/detail, archive lifecycle and resume entry."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable, Iterator
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from support import delta_message, init_message, result_message, scripted_chat

from app.core.local_auth import RuntimeInfo
from app.main import app
from app.services.chat import ChatService


@dataclass
class Api:
    client: TestClient
    headers: dict[str, str]
    install: Callable[..., ChatService]


@pytest.fixture()
def api(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Api]:
    root = tmp_path / "patchbay"
    monkeypatch.setenv("PATCHBAY_HOME", str(root))
    app.dependency_overrides.clear()
    with TestClient(app) as client:
        runtime = RuntimeInfo.model_validate_json(
            (root / "runtime.json").read_text(encoding="utf-8")
        )
        headers = {"Authorization": f"Bearer {runtime.token}"}
        installed: list[ChatService] = []

        def install() -> ChatService:
            scene = scripted_chat(
                tmp_path,
                turns=[[init_message(), delta_message("answer"), result_message()]],
                with_history=True,
            )
            assert scene.history is not None
            client.app.state.chat_service = scene.service
            installed.append(scene.service)
            return scene.service

        yield Api(client=client, headers=headers, install=install)
        for service in installed:
            with suppress(Exception):
                asyncio.run(service.close_all())
    app.dependency_overrides.clear()


def _open(client: TestClient, headers: dict[str, str], work: Path) -> dict[str, object]:
    response = client.post(
        "/api/chat/sessions",
        json={"profile_id": "p1", "cwd": str(work)},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return dict(response.json())


def _turn(client: TestClient, headers: dict[str, str], session_id: str) -> None:
    with client.stream(
        "POST",
        f"/api/chat/sessions/{session_id}/turns",
        json={"text": "第一问"},
        headers=headers,
    ) as response:
        assert response.status_code == 200, response.text
        frames = [
            json.loads(line[len("data: ") :])
            for line in response.iter_lines()
            if line.startswith("data: ")
        ]
    assert any(frame["type"] == "turn_end" for frame in frames), frames


def test_history_requires_bearer_and_reports_missing(tmp_path: Path, api: Api) -> None:
    api.install()
    assert api.client.get("/api/history").status_code == 401

    missing = api.client.get("/api/history/hist-missing", headers=api.headers)
    assert missing.status_code == 404
    assert missing.json()["code"] == "history_not_found"


def test_open_archive_conflicts_until_the_session_is_closed(tmp_path: Path, api: Api) -> None:
    api.install()
    work = tmp_path / "work"
    work.mkdir(exist_ok=True)
    session = _open(api.client, api.headers, work)
    history_id = str(session["history_id"])

    conflict = api.client.post(f"/api/history/{history_id}/archive", headers=api.headers)
    assert conflict.status_code == 409
    assert conflict.json()["code"] == "history_active"

    closed = api.client.delete(f"/api/chat/sessions/{session['session_id']}", headers=api.headers)
    assert closed.status_code == 200

    archived = api.client.post(f"/api/history/{history_id}/archive", headers=api.headers)
    assert archived.status_code == 200
    assert archived.json()["archived"] is True

    active_page = api.client.get("/api/history", headers=api.headers).json()
    assert active_page["items"] == []
    archived_page = api.client.get("/api/history?archived=true", headers=api.headers).json()
    assert [item["id"] for item in archived_page["items"]] == [history_id]

    detail = api.client.get(f"/api/history/{history_id}", headers=api.headers)
    assert detail.status_code == 200
    assert detail.json()["archived"] is True

    restored = api.client.post(f"/api/history/{history_id}/unarchive", headers=api.headers)
    assert restored.status_code == 200
    assert restored.json()["archived"] is False


def test_chat_turn_lands_in_history_and_can_be_listed(tmp_path: Path, api: Api) -> None:
    api.install()
    work = tmp_path / "work"
    work.mkdir(exist_ok=True)
    session = _open(api.client, api.headers, work)
    _turn(api.client, api.headers, str(session["session_id"]))
    history_id = str(session["history_id"])

    page = api.client.get("/api/history", headers=api.headers).json()
    assert page["total"] == 1
    item = page["items"][0]
    assert item["id"] == history_id
    assert item["title"] == "第一问"
    assert item["status"] == "active"
    assert item["message_count"] == 2
    assert item["resumable"] is True
    assert "token" not in item["profile"]

    detail = api.client.get(f"/api/history/{history_id}", headers=api.headers).json()
    assert [message["kind"] for message in detail["messages"]] == ["user", "assistant"]


def test_resume_by_history_id_returns_the_snapshot(tmp_path: Path, api: Api) -> None:
    api.install()
    work = tmp_path / "work"
    work.mkdir(exist_ok=True)
    session = _open(api.client, api.headers, work)
    _turn(api.client, api.headers, str(session["session_id"]))
    history_id = str(session["history_id"])
    api.client.delete(f"/api/chat/sessions/{session['session_id']}", headers=api.headers)

    resumed = api.client.post(
        "/api/chat/sessions", json={"history_id": history_id}, headers=api.headers
    )
    assert resumed.status_code == 201, resumed.text
    body = resumed.json()
    assert body["history_id"] == history_id
    assert body["resumed"] is True
    assert body["profile_name"] == "测试 Profile"
    assert body["profile_snapshot"]["model"] == "claude-test"


def test_invalid_open_payload_is_rejected(api: Api) -> None:
    api.install()
    response = api.client.post("/api/chat/sessions", json={}, headers=api.headers)
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"


def test_corrupt_history_database_is_unavailable_not_rebuilt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PATCHBAY_HOME", str(tmp_path))
    database = tmp_path / "history" / "history.db"
    database.parent.mkdir(parents=True)
    database.write_bytes(b"not sqlite")
    before = database.read_bytes()

    with TestClient(app) as client:
        runtime = RuntimeInfo.model_validate_json(
            (tmp_path / "runtime.json").read_text(encoding="utf-8")
        )
        response = client.get("/api/history", headers={"Authorization": f"Bearer {runtime.token}"})
    assert response.status_code == 503
    assert response.json()["code"] == "history_unavailable"
    assert database.read_bytes() == before
