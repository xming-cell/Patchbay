"""Chat service integration with app-owned history: create, record, resume."""

from __future__ import annotations

import asyncio
import shutil
from collections.abc import Awaitable, Callable
from pathlib import Path

import pytest
from support import delta_message, init_message, result_message, scripted_chat

from app.core.errors import AppError
from app.schemas.chat import ChatEvent
from app.services.chat import ChatTurn


async def _drain(turn: ChatTurn) -> list[ChatEvent]:
    return [event async for event in turn]


def _run(scenario: Callable[[], Awaitable[None]]) -> None:
    asyncio.run(scenario())


def test_open_creates_conversation_and_finished_turn_is_recorded(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[[init_message(), delta_message("第一个回答"), result_message()]],
            with_history=True,
        )
        assert scene.history is not None
        info = await scene.service.open("p1", str(scene.work))
        assert info.history_id is not None
        assert info.resumed is False

        empty = await scene.history.get(info.history_id)
        assert empty.messages == []
        assert empty.status == "active"

        await _drain(await scene.service.send(info.session_id, "第一问"))

        detail = await scene.history.get(info.history_id)
        assert detail.title == "第一问"
        assert [(item.kind, item.text) for item in detail.messages] == [
            ("user", "第一问"),
            ("assistant", "第一个回答"),
        ]
        assert detail.cli_session_id == "sess-1"
        assert detail.total_cost_usd == pytest.approx(0.02)

        await scene.service.close(info.session_id)
        closed = await scene.history.get(info.history_id)
        assert closed.status == "closed"

    _run(scenario)


def test_resume_appends_to_the_same_history_with_the_original_snapshot(tmp_path: Path) -> None:
    async def scenario() -> None:
        first = scripted_chat(
            tmp_path,
            turns=[[init_message(), delta_message("first"), result_message()]],
            with_history=True,
        )
        assert first.history is not None
        info = await first.service.open("p1", str(first.work))
        await _drain(await first.service.send(info.session_id, "one"))
        await first.service.close(info.session_id)
        history_id = info.history_id
        assert history_id is not None

        scene = scripted_chat(
            tmp_path,
            turns=[[init_message(), delta_message("second"), result_message()]],
            with_history=True,
        )
        assert scene.history is not None
        resumed = await scene.service.open_history(history_id)
        assert resumed.resumed is True
        assert resumed.history_id == history_id
        assert resumed.profile_name == "测试 Profile"
        assert resumed.profile_snapshot is not None
        assert resumed.profile_snapshot.model == "claude-test"

        await _drain(await scene.service.send(resumed.session_id, "again"))

        detail = await scene.history.get(history_id)
        assert [item.text for item in detail.messages if item.kind == "user"] == ["one", "again"]
        assert [item.text for item in detail.messages if item.kind == "assistant"] == [
            "first",
            "second",
        ]
        assert len(scene.records) == 1
        options = scene.records[0].options
        assert options is not None
        assert options.resume == "sess-1"

    _run(scenario)


def test_resume_without_cli_session_is_read_only(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[[init_message(), result_message()]],
            with_history=True,
        )
        assert scene.history is not None
        info = await scene.service.open("p1", str(scene.work))
        await scene.service.close(info.session_id)
        assert info.history_id is not None

        with pytest.raises(AppError) as captured:
            await scene.service.open_history(info.history_id)
        assert captured.value.code == "history_readonly"
        assert captured.value.status_code == 409

    _run(scenario)


def test_resuming_an_archived_conversation_unarchives_it(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[
                [init_message(), delta_message("first"), result_message()],
                [init_message(), delta_message("second"), result_message()],
            ],
            with_history=True,
        )
        assert scene.history is not None
        info = await scene.service.open("p1", str(scene.work))
        await _drain(await scene.service.send(info.session_id, "one"))
        await scene.service.close(info.session_id)
        assert info.history_id is not None
        await scene.history.archive(info.history_id, archived=True)

        await scene.service.open_history(info.history_id)

        detail = await scene.history.get(info.history_id)
        assert detail.archived is False

    _run(scenario)


def test_resume_with_missing_cwd_is_read_only(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[[init_message(), delta_message("first"), result_message()]],
            with_history=True,
        )
        assert scene.history is not None
        info = await scene.service.open("p1", str(scene.work))
        await _drain(await scene.service.send(info.session_id, "one"))
        await scene.service.close(info.session_id)
        assert info.history_id is not None
        shutil.rmtree(scene.work)

        with pytest.raises(AppError) as captured:
            await scene.service.open_history(info.history_id)
        assert captured.value.code == "history_readonly"

    _run(scenario)
