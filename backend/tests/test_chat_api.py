"""Chat HTTP surface: SSE turn stream, interrupts, close, resume and validation."""

from __future__ import annotations

import asyncio
import json
import threading
from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from support import (
    FakeClient,
    delta_message,
    init_message,
    result_message,
    scripted_chat,
)

from app.api import chat as chat_api
from app.core.local_auth import RuntimeInfo
from app.main import app
from app.schemas.chat import TurnEnd
from app.schemas.profile import EffortLevel, ModelMap
from app.services.chat import ChatService


@dataclass
class ApiScene:
    client: TestClient
    headers: dict[str, str]
    service: ChatService
    records: list[FakeClient]
    work: Path

    def open(self, **payload: object) -> httpx.Response:
        body: dict[str, object] = {"profile_id": "p1", "cwd": str(self.work)}
        body.update(payload)
        return self.client.post("/api/chat/sessions", json=body, headers=self.headers)

    def session(self, **payload: object) -> str:
        response = self.open(**payload)
        assert response.status_code == 201, response.text
        return str(response.json()["session_id"])

    def turn(self, session_id: str, text: str = "go") -> list[dict[str, object]]:
        with self.client.stream(
            "POST",
            f"/api/chat/sessions/{session_id}/turns",
            json={"text": text},
            headers=self.headers,
        ) as response:
            assert response.status_code == 200, response.text
            return _frames(response)


@dataclass
class Api:
    client: TestClient
    headers: dict[str, str]
    install: Callable[..., ApiScene]


@pytest.fixture()
def api(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Api]:
    monkeypatch.setenv("PATCHBAY_HOME", str(tmp_path))
    app.dependency_overrides.clear()
    with TestClient(app) as client:
        runtime = RuntimeInfo.model_validate_json(
            (tmp_path / "runtime.json").read_text(encoding="utf-8")
        )
        headers = {"Authorization": f"Bearer {runtime.token}"}
        installed: list[ChatService] = []

        def install(
            turns: list[list[object]],
            *,
            client_cls: type[FakeClient] = FakeClient,
            idle_timeout_seconds: float = 600.0,
            model_map: ModelMap | None = None,
            effort: EffortLevel | None = None,
        ) -> ApiScene:
            scene = scripted_chat(
                tmp_path,
                turns=turns,
                client_cls=client_cls,
                idle_timeout_seconds=idle_timeout_seconds,
                model_map=model_map,
                effort=effort,
            )
            client.app.state.chat_service = scene.service
            installed.append(scene.service)
            return ApiScene(
                client=client,
                headers=headers,
                service=scene.service,
                records=scene.records,
                work=scene.work,
            )

        yield Api(client=client, headers=headers, install=install)
        for service in installed:
            with suppress(Exception):
                asyncio.run(service.close_all())
    app.dependency_overrides.clear()


def _frames(response: httpx.Response) -> list[dict[str, object]]:
    frames: list[dict[str, object]] = []
    for line in response.iter_lines():
        if not line:
            continue
        assert line.startswith("data: "), line
        payload = line[len("data: ") :]
        frames.append(json.loads(payload))
    return frames


class _EndingTurn:
    def __aiter__(self) -> AsyncIterator[object]:
        return self._generate()

    async def _generate(self) -> AsyncIterator[object]:
        yield TurnEnd(reason="completed")
        raise asyncio.CancelledError


class _RecordingService:
    def __init__(self) -> None:
        self.closed: list[tuple[str, str]] = []

    async def close(self, session_id: str, *, reason: str = "closed") -> None:
        self.closed.append((session_id, reason))


def test_stream_wrapper_keeps_the_session_when_turn_end_was_sent() -> None:
    async def scenario() -> None:
        service = _RecordingService()
        frames: list[str] = []
        with pytest.raises(asyncio.CancelledError):
            async for frame in chat_api._stream_turn(service, "s1", _EndingTurn()):
                frames.append(frame)
        assert len(frames) == 1
        assert '"turn_end"' in frames[0]
        assert service.closed == []

    asyncio.run(scenario())


def test_open_reports_profile_model_and_effort_defaults(api: Api) -> None:
    scene = api.install(
        [[]],
        model_map=ModelMap(main="main-model", sonnet="sonnet-model"),
        effort=EffortLevel.HIGH,
    )
    response = scene.open()
    assert response.status_code == 201, response.text
    opened = response.json()
    assert opened["model"] == "main-model"
    assert opened["effort"] == "high"

    options = scene.records[0].options
    assert options is not None
    assert options.env is not None
    assert options.env["ANTHROPIC_MODEL"] == "main-model"
    assert options.env["CLAUDE_CODE_EFFORT_LEVEL"] == "high"


def test_open_applies_requested_model_and_effort(api: Api) -> None:
    scene = api.install(
        [[]],
        model_map=ModelMap(main="main-model", sonnet="sonnet-model"),
        effort=EffortLevel.HIGH,
    )
    response = scene.open(model="sonnet-model", effort="low")
    assert response.status_code == 201, response.text
    opened = response.json()
    assert opened["model"] == "sonnet-model"
    assert opened["effort"] == "low"

    options = scene.records[0].options
    assert options is not None
    assert options.env is not None
    assert options.env["ANTHROPIC_MODEL"] == "sonnet-model"
    assert options.env["CLAUDE_CODE_EFFORT_LEVEL"] == "low"
    fetched = api.client.get(f"/api/chat/sessions/{opened['session_id']}", headers=api.headers)
    assert fetched.status_code == 200
    assert fetched.json()["model"] == "sonnet-model"
    assert fetched.json()["effort"] == "low"


def test_open_rejects_model_outside_the_profile(api: Api) -> None:
    scene = api.install([[]], model_map=ModelMap(main="main-model"))
    response = scene.open(model="not-in-profile")
    assert response.status_code == 400
    assert response.json()["code"] == "chat_model_invalid"
    assert scene.records == []


def test_every_chat_endpoint_requires_token(api: Api) -> None:
    endpoints = [
        ("GET", "/api/chat/sessions"),
        ("POST", "/api/chat/sessions"),
        ("GET", "/api/chat/sessions/unknown"),
        ("DELETE", "/api/chat/sessions/unknown"),
        ("POST", "/api/chat/sessions/unknown/turns"),
        ("POST", "/api/chat/sessions/unknown/interrupt"),
    ]
    for method, path in endpoints:
        response = api.client.request(method, path)
        assert response.status_code == 401, (method, path)
        assert response.json()["code"] == "unauthorized"


def test_open_list_and_fetch_session(api: Api) -> None:
    scene = api.install([[]])
    response = scene.open()
    assert response.status_code == 201
    opened = response.json()
    assert opened["state"] == "open"
    assert opened["cwd"] == str(scene.work)
    assert opened["cli_session_id"] is None

    listed = api.client.get("/api/chat/sessions", headers=api.headers)
    assert listed.status_code == 200
    assert [item["session_id"] for item in listed.json()] == [opened["session_id"]]

    fetched = api.client.get(f"/api/chat/sessions/{opened['session_id']}", headers=api.headers)
    assert fetched.status_code == 200
    assert fetched.json() == opened

    missing = api.client.get("/api/chat/sessions/chat-unknown", headers=api.headers)
    assert missing.status_code == 404
    assert missing.json()["code"] == "chat_session_not_found"


@pytest.mark.parametrize(
    "payload",
    [
        {"profile_id": "", "cwd": "{work}"},
        {"profile_id": "p1", "cwd": ""},
        {"profile_id": "p1", "cwd": "   "},
        {"profile_id": "p1"},
        {"profile_id": "p1", "cwd": "{work}", "cli_session_id": ""},
        {"profile_id": "p1", "cwd": "{work}", "model": ""},
        {"profile_id": "p1", "cwd": "{work}", "model": "   "},
        {"profile_id": "p1", "cwd": "{work}", "effort": "turbo"},
    ],
)
def test_open_rejects_invalid_payloads(api: Api, payload: dict[str, str]) -> None:
    scene = api.install([])
    body = {key: value.replace("{work}", str(scene.work)) for key, value in payload.items()}
    response = api.client.post("/api/chat/sessions", json=body, headers=api.headers)
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert scene.records == []


@pytest.mark.parametrize("text", ["", "   ", "x" * 100_001])
def test_turn_rejects_invalid_text(api: Api, text: str) -> None:
    scene = api.install([])
    session_id = scene.session()
    response = api.client.post(
        f"/api/chat/sessions/{session_id}/turns",
        json={"text": text},
        headers=api.headers,
    )
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert scene.records[0].queries == []


def test_turn_stream_is_sse_with_ordered_frames(api: Api) -> None:
    scene = api.install([[init_message(), delta_message("hi"), result_message()]])
    session_id = scene.session()

    with scene.client.stream(
        "POST",
        f"/api/chat/sessions/{session_id}/turns",
        json={"text": "go"},
        headers=scene.headers,
    ) as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        assert response.headers["cache-control"] == "no-cache"
        assert response.headers["x-accel-buffering"] == "no"
        frames = _frames(response)

    assert [frame["type"] for frame in frames] == [
        "session_started",
        "assistant_delta",
        "result",
        "turn_end",
    ]
    assert frames[-1]["reason"] == "completed"


def test_unicode_deltas_survive_the_wire(api: Api) -> None:
    scene = api.install(
        [[init_message(), delta_message("你好"), delta_message(" 🚀"), result_message()]]
    )
    session_id = scene.session()
    frames = scene.turn(session_id)

    deltas = [str(frame["text"]) for frame in frames if frame["type"] == "assistant_delta"]
    assert "".join(deltas) == "你好 🚀"


def test_sequence_numbers_keep_increasing_across_turns(api: Api) -> None:
    scene = api.install(
        [
            [init_message(), delta_message("a"), result_message()],
            [delta_message("b"), result_message()],
        ]
    )
    session_id = scene.session()
    first = scene.turn(session_id, "one")
    second = scene.turn(session_id, "two")

    assert int(second[0]["seq"]) == int(first[-1]["seq"]) + 1
    assert second[-1]["type"] == "turn_end"


def test_close_is_idempotent_and_blocks_further_turns(api: Api) -> None:
    scene = api.install([[init_message(), result_message()]])
    session_id = scene.session()
    scene.turn(session_id)

    first = scene.client.delete(f"/api/chat/sessions/{session_id}", headers=scene.headers)
    second = scene.client.delete(f"/api/chat/sessions/{session_id}", headers=scene.headers)
    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json() == first.json()
    assert first.json()["type"] == "closed"
    assert scene.records[0].disconnect_calls == 1
    assert scene.service.session_info(session_id).state.value == "closed"

    rejected = scene.client.post(
        f"/api/chat/sessions/{session_id}/turns",
        json={"text": "again"},
        headers=scene.headers,
    )
    assert rejected.status_code == 409
    assert rejected.json()["code"] == "chat_closed"


def test_interrupt_is_false_when_idle_and_409_when_closed(api: Api) -> None:
    scene = api.install([[init_message(), result_message()]])
    session_id = scene.session()
    scene.turn(session_id)

    idle = scene.client.post(f"/api/chat/sessions/{session_id}/interrupt", headers=scene.headers)
    assert idle.status_code == 202
    assert idle.json() == {"interrupted": False}

    scene.client.delete(f"/api/chat/sessions/{session_id}", headers=scene.headers)
    closed = scene.client.post(f"/api/chat/sessions/{session_id}/interrupt", headers=scene.headers)
    assert closed.status_code == 409
    assert closed.json()["code"] == "chat_closed"


class SlowClient(FakeClient):
    """Keeps the first turn open long enough for a concurrent interrupt."""

    def __init__(self, turns: list[list[object]]) -> None:
        super().__init__(turns)
        self.entered = threading.Event()

    async def receive_response(self) -> AsyncIterator[object]:
        self.entered.set()
        await asyncio.sleep(0.5)
        for message in self.turns.pop(0):
            yield message


def test_interrupt_during_turn_ends_it_as_interrupted(api: Api) -> None:
    scene = api.install(
        [
            [
                init_message(),
                delta_message("hi"),
                result_message(is_error=True, subtype="error_during_execution"),
            ]
        ],
        client_cls=SlowClient,
    )
    session_id = scene.session()
    frames: list[dict[str, object]] = []

    def consume() -> None:
        with scene.client.stream(
            "POST",
            f"/api/chat/sessions/{session_id}/turns",
            json={"text": "go"},
            headers=scene.headers,
        ) as response:
            frames.extend(_frames(response))

    worker = threading.Thread(target=consume)
    worker.start()
    slow = scene.records[0]
    assert isinstance(slow, SlowClient)
    assert slow.entered.wait(2.0), "轮没有开始"

    interrupted = scene.client.post(
        f"/api/chat/sessions/{session_id}/interrupt", headers=scene.headers
    )
    assert interrupted.status_code == 202
    assert interrupted.json() == {"interrupted": True}
    worker.join(5.0)
    assert not worker.is_alive()

    assert frames[-1]["type"] == "turn_end"
    assert frames[-1]["reason"] == "interrupted"
    assert scene.service.session_info(session_id).state.value == "open"


def test_explicit_resume_id_is_accepted(api: Api) -> None:
    scene = api.install([[init_message("sess-old"), result_message(session_id="sess-old")]])
    response = scene.open(cli_session_id="sess-old")
    assert response.status_code == 201
    assert response.json()["cli_session_id"] == "sess-old"
    options = scene.records[0].options
    assert options is not None
    assert options.resume == "sess-old"


def test_capacity_returns_429_for_the_fourth_session(api: Api) -> None:
    scene = api.install([[]])
    for _ in range(3):
        assert scene.open().status_code == 201

    rejected = scene.open()
    assert rejected.status_code == 429
    assert rejected.json()["code"] == "chat_capacity"

    first = scene.service.list_sessions()[0].session_id
    scene.client.delete(f"/api/chat/sessions/{first}", headers=scene.headers)
    assert scene.open().status_code == 201


def test_lifespan_starts_and_owns_the_idle_reaper(api: Api) -> None:
    service = api.client.app.state.chat_service
    assert isinstance(service, ChatService)
    assert service.reaper_running is True
