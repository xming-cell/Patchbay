"""Chat service behaviour: turn contract, interrupts, resume, idle recycling, capacity."""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncGenerator, AsyncIterator, Awaitable, Callable
from contextlib import suppress
from pathlib import Path
from typing import cast

import pytest
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ToolResultBlock,
    ToolUseBlock,
    Transport,
    UserMessage,
)
from support import (
    BlockingClient,
    FakeClient,
    FakeRegistry,
    delta_message,
    init_message,
    make_profile,
    result_message,
    scripted_chat,
)

from app.core.errors import AppError
from app.core.paths import AppPaths
from app.schemas.chat import (
    AssistantDelta,
    ChatError,
    ChatEvent,
    ChatSessionInfo,
    SessionClosed,
    SessionStarted,
    SessionState,
    ToolResult,
    ToolUse,
    TurnEnd,
    TurnResult,
)
from app.schemas.profile import EffortLevel, ModelMap
from app.services.chat import ChatClient, ChatService, ChatTurn
from app.services.registry import RegistryService
from app.services.resolver import ResolverService


async def _drain(turn: ChatTurn) -> list[ChatEvent]:
    return [event async for event in turn]


async def _wait_for(predicate: Callable[[], bool], wait_seconds: float = 2.0) -> None:
    loop = asyncio.get_running_loop()
    deadline = loop.time() + wait_seconds
    while not predicate():
        if loop.time() > deadline:
            raise AssertionError("条件未在超时前满足")
        await asyncio.sleep(0.01)


def _run(scenario: Callable[[], Awaitable[None]]) -> None:
    asyncio.run(scenario())


def _assert_turn_end(events: list[ChatEvent], reason: str) -> TurnEnd:
    ends = [event for event in events if isinstance(event, TurnEnd)]
    assert len(ends) == 1, f"turn_end 必须恰好一条: {events!r}"
    assert isinstance(events[-1], TurnEnd), f"turn_end 必须是最后一条: {events!r}"
    assert ends[0].reason == reason
    seqs = [event.seq for event in events]
    assert seqs == sorted(seqs), f"seq 必须递增: {seqs!r}"
    assert len(set(seqs)) == len(seqs), f"seq 不能重复: {seqs!r}"
    return ends[0]


def test_turn_events_are_normalized_and_sequenced(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[
                [
                    init_message(),
                    delta_message("你"),
                    delta_message("好"),
                    AssistantMessage(
                        content=[ToolUseBlock(id="tool-1", name="Write", input={"path": "a.txt"})],
                        model="claude-test",
                    ),
                    UserMessage(
                        content=[
                            ToolResultBlock(tool_use_id="tool-1", content="ok", is_error=False)
                        ]
                    ),
                    result_message(),
                ]
            ],
        )
        info = await scene.service.open("p1", str(scene.work))
        events = await _drain(await scene.service.send(info.session_id, "go"))

        assert [type(event) for event in events] == [
            SessionStarted,
            AssistantDelta,
            AssistantDelta,
            ToolUse,
            ToolResult,
            TurnResult,
            TurnEnd,
        ]
        deltas = [event for event in events if isinstance(event, AssistantDelta)]
        assert "".join(delta.text for delta in deltas) == "你好"
        _assert_turn_end(events, "completed")
        assert scene.records[0].queries == ["go"]
        session = scene.service.session_info(info.session_id)
        assert session.cli_session_id == "sess-1"
        assert session.total_cost_usd == pytest.approx(0.02)

    _run(scenario)


def test_completed_turn_ends_with_completed(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[[init_message(), delta_message("done"), result_message()]],
        )
        info = await scene.service.open("p1", str(scene.work))
        events = await _drain(await scene.service.send(info.session_id, "go"))
        _assert_turn_end(events, "completed")

    _run(scenario)


def test_failed_result_ends_with_failed(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[
                [
                    init_message(),
                    delta_message("boom"),
                    result_message(is_error=True, subtype="error_during_execution"),
                ]
            ],
        )
        info = await scene.service.open("p1", str(scene.work))
        events = await _drain(await scene.service.send(info.session_id, "go"))
        _assert_turn_end(events, "failed")
        result = [event for event in events if isinstance(event, TurnResult)]
        assert len(result) == 1
        assert result[0].is_error is True

    _run(scenario)


def test_stream_without_result_reports_missing_result(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(tmp_path, turns=[[init_message(), delta_message("half")]])
        info = await scene.service.open("p1", str(scene.work))
        events = await _drain(await scene.service.send(info.session_id, "go"))

        _assert_turn_end(events, "failed")
        errors = [event for event in events if isinstance(event, ChatError)]
        assert [error.code for error in errors] == ["chat_result_missing"]

    _run(scenario)


def test_session_id_mismatch_is_an_event_not_an_http_error(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[[init_message(), result_message(session_id="sess-2")]],
        )
        info = await scene.service.open("p1", str(scene.work))
        events = await _drain(await scene.service.send(info.session_id, "go"))

        _assert_turn_end(events, "failed")
        errors = [event for event in events if isinstance(event, ChatError)]
        assert errors[0].code == "chat_session_mismatch"
        assert scene.service.session_info(info.session_id).cli_session_id == "sess-1"

    _run(scenario)


def test_result_without_session_id_is_rejected(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[[init_message(), result_message(session_id=None)]],
        )
        info = await scene.service.open("p1", str(scene.work))
        events = await _drain(await scene.service.send(info.session_id, "go"))

        _assert_turn_end(events, "failed")
        errors = [event for event in events if isinstance(event, ChatError)]
        assert errors[0].code == "chat_session_mismatch"

    _run(scenario)


def test_unknown_exception_becomes_chat_internal(tmp_path: Path) -> None:
    class ExplodingClient(FakeClient):
        async def receive_response(self) -> AsyncIterator[object]:
            raise RuntimeError("secret traceback detail")
            yield  # pragma: no cover - keeps this an async generator

    async def scenario() -> None:
        scene = scripted_chat(tmp_path, turns=[[]], client_cls=ExplodingClient)
        info = await scene.service.open("p1", str(scene.work))
        events = await _drain(await scene.service.send(info.session_id, "go"))

        _assert_turn_end(events, "failed")
        errors = [event for event in events if isinstance(event, ChatError)]
        assert errors[0].code == "chat_internal"
        assert "secret traceback detail" not in errors[0].message

    _run(scenario)


def test_interrupt_ends_the_turn_as_interrupted(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[
                [
                    init_message(),
                    delta_message("hi"),
                    result_message(is_error=True, subtype="error_during_execution"),
                ]
            ],
            client_cls=BlockingClient,
        )
        info = await scene.service.open("p1", str(scene.work))
        turn = await scene.service.send(info.session_id, "go")
        task = asyncio.create_task(_drain(turn))
        await scene.records[0].entered.wait()

        assert await scene.service.interrupt(info.session_id) is True
        assert await scene.service.interrupt(info.session_id) is True
        assert scene.records[0].interrupt_calls == 1

        events = await task
        _assert_turn_end(events, "interrupted")
        session = scene.service.session_info(info.session_id)
        assert session.state is SessionState.OPEN

    _run(scenario)


def test_interrupt_ids_idle_session_returns_false(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[[init_message(), result_message()]],
        )
        info = await scene.service.open("p1", str(scene.work))
        await _drain(await scene.service.send(info.session_id, "go"))

        assert await scene.service.interrupt(info.session_id) is False
        await scene.service.close(info.session_id)
        with pytest.raises(AppError) as captured:
            await scene.service.interrupt(info.session_id)
        assert captured.value.code == "chat_closed"
        assert captured.value.status_code == 409

    _run(scenario)


def test_explicit_resume_is_handed_to_the_sdk(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[[init_message("sess-old"), result_message(session_id="sess-old")]],
        )
        info = await scene.service.open("p1", str(scene.work), "sess-old")

        assert info.cli_session_id == "sess-old"
        options = scene.records[0].options
        assert options is not None
        assert options.resume == "sess-old"

        events = await _drain(await scene.service.send(info.session_id, "go"))
        _assert_turn_end(events, "completed")

    _run(scenario)


def test_resume_failure_does_not_register_a_session(tmp_path: Path) -> None:
    class FailingConnectClient(FakeClient):
        async def connect(self) -> None:
            raise RuntimeError("No conversation found with session ID: sess-missing")

    async def scenario() -> None:
        scene = scripted_chat(tmp_path, turns=[], client_cls=FailingConnectClient)
        with pytest.raises(AppError) as captured:
            await scene.service.open("p1", str(scene.work), "sess-missing")

        assert captured.value.code == "chat_resume_failed"
        assert captured.value.status_code == 409
        assert "No conversation found with session ID" in captured.value.message
        assert len(scene.records) == 1
        assert scene.service.list_sessions() == []

    _run(scenario)


def test_close_is_idempotent_and_blocks_send(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[[init_message(), result_message()]],
        )
        info = await scene.service.open("p1", str(scene.work))
        await _drain(await scene.service.send(info.session_id, "go"))

        first = await scene.service.close(info.session_id)
        second = await scene.service.close(info.session_id)
        assert isinstance(first, SessionClosed)
        assert second == first
        assert scene.records[0].disconnect_calls == 1
        assert scene.service.session_info(info.session_id).state is SessionState.CLOSED

        with pytest.raises(AppError) as captured:
            await scene.service.send(info.session_id, "again")
        assert captured.value.code == "chat_closed"

    _run(scenario)


def test_idle_close_does_not_disconnect_twice(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[[init_message(), result_message()]],
        )
        info = await scene.service.open("p1", str(scene.work))
        await _drain(await scene.service.send(info.session_id, "go"))

        await scene.service.sweep_idle(now=time.monotonic() + 601.0)
        assert scene.service.session_info(info.session_id).state is SessionState.IDLE
        assert scene.records[0].disconnect_calls == 1

        await scene.service.close(info.session_id)
        assert scene.records[0].disconnect_calls == 1

    _run(scenario)


def test_close_during_turn_finishes_the_stream_as_interrupted(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(tmp_path, turns=[[]], client_cls=BlockingClient)
        info = await scene.service.open("p1", str(scene.work))
        turn = await scene.service.send(info.session_id, "go")
        task = asyncio.create_task(_drain(turn))
        await scene.records[0].entered.wait()

        await scene.service.close(info.session_id)
        events = await task

        _assert_turn_end(events, "interrupted")
        assert scene.service.session_info(info.session_id).state is SessionState.CLOSED
        assert scene.records[0].disconnect_calls == 1

    _run(scenario)


def test_abandoned_stream_closes_the_session_once(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(tmp_path, turns=[[]], client_cls=BlockingClient)
        info = await scene.service.open("p1", str(scene.work))
        turn = await scene.service.send(info.session_id, "go")
        task = asyncio.create_task(_drain(turn))
        await scene.records[0].entered.wait()

        task.cancel()
        with suppress(asyncio.CancelledError):
            await task

        session = scene.service._sessions[info.session_id]
        assert session.state is SessionState.CLOSED
        assert session.lock.locked() is False
        assert scene.records[0].disconnect_calls == 1

    _run(scenario)


def test_consumer_closing_after_turn_end_keeps_the_session_open(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[
                [init_message(), delta_message("一"), result_message()],
                [init_message(), delta_message("二"), result_message()],
            ],
        )
        info = await scene.service.open("p1", str(scene.work))
        turn = await scene.service.send(info.session_id, "go")
        iterator: AsyncIterator[ChatEvent] = turn.__aiter__()
        events: list[ChatEvent] = []
        async for event in iterator:
            events.append(event)
            if isinstance(event, TurnEnd):
                break
        _assert_turn_end(events, "completed")
        await cast(AsyncGenerator[ChatEvent, None], iterator).aclose()

        assert scene.service.session_info(info.session_id).state is SessionState.OPEN
        assert scene.records[0].disconnect_calls == 0

        events = await _drain(await scene.service.send(info.session_id, "again"))
        _assert_turn_end(events, "completed")
        assert scene.records[0].queries == ["go", "again"]

    _run(scenario)


def test_busy_send_is_rejected_and_close_all_releases_clients(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(tmp_path, turns=[[]], client_cls=BlockingClient)
        info = await scene.service.open("p1", str(scene.work))
        turn = await scene.service.send(info.session_id, "go")
        task = asyncio.create_task(_drain(turn))
        await scene.records[0].entered.wait()

        with pytest.raises(AppError) as captured:
            await scene.service.send(info.session_id, "again")
        assert captured.value.code == "chat_busy"

        await scene.service.interrupt(info.session_id)
        events = await task
        _assert_turn_end(events, "interrupted")

        await scene.service.close_all()
        assert scene.records[0].disconnect_calls == 1
        assert scene.service.list_sessions() == []
        assert scene.service.reaper_running is False

    _run(scenario)


def test_cost_is_accumulated_across_turns(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[
                [init_message(), result_message(cost=0.5)],
                [delta_message("again"), result_message(cost=0.25)],
            ],
        )
        info = await scene.service.open("p1", str(scene.work))
        await _drain(await scene.service.send(info.session_id, "one"))
        await _drain(await scene.service.send(info.session_id, "two"))

        assert scene.service.session_info(info.session_id).total_cost_usd == pytest.approx(0.75)

    _run(scenario)


def test_open_rejects_unknown_profile_and_missing_cwd(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(tmp_path, turns=[])
        with pytest.raises(AppError) as captured:
            await scene.service.open("missing", str(scene.work))
        assert captured.value.code == "profile_not_found"

        with pytest.raises(AppError) as captured:
            await scene.service.open("p1", str(tmp_path / "nope"))
        assert captured.value.code == "chat_cwd_invalid"
        assert scene.records == []

    _run(scenario)


def test_capacity_rejects_the_fourth_open_and_recovers_after_close(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(tmp_path, turns=[[]])
        sessions = [await scene.service.open("p1", str(scene.work)) for _ in range(3)]
        assert len(scene.service.list_sessions()) == 3

        with pytest.raises(AppError) as captured:
            await scene.service.open("p1", str(scene.work))
        assert captured.value.code == "chat_capacity"
        assert captured.value.status_code == 429

        await scene.service.close(sessions[0].session_id)
        fourth = await scene.service.open("p1", str(scene.work))
        assert fourth.state is SessionState.OPEN

    _run(scenario)


def test_concurrent_opens_do_not_oversell_capacity(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(tmp_path, turns=[[]])
        results = await asyncio.gather(
            *(scene.service.open("p1", str(scene.work)) for _ in range(4)),
            return_exceptions=True,
        )
        opened = [result for result in results if isinstance(result, ChatSessionInfo)]
        rejected = [result for result in results if isinstance(result, AppError)]
        assert len(opened) == 3
        assert len(rejected) == 1
        assert rejected[0].code == "chat_capacity"
        assert len(scene.service.list_sessions()) == 3

    _run(scenario)


def test_idle_sessions_free_their_capacity_slot(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[[init_message(), result_message()]],
        )
        first = await scene.service.open("p1", str(scene.work))
        await _drain(await scene.service.send(first.session_id, "go"))
        await scene.service.sweep_idle(now=time.monotonic() + 601.0)
        assert scene.service.session_info(first.session_id).state is SessionState.IDLE

        for _ in range(3):
            await scene.service.open("p1", str(scene.work))
        with pytest.raises(AppError) as captured:
            await scene.service.open("p1", str(scene.work))
        assert captured.value.code == "chat_capacity"

    _run(scenario)


def test_idle_session_resumes_on_the_next_send(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[
                [init_message(), result_message()],
                [delta_message("resumed"), result_message()],
            ],
        )
        info = await scene.service.open("p1", str(scene.work))
        await _drain(await scene.service.send(info.session_id, "one"))

        await scene.service.sweep_idle(now=time.monotonic() + 601.0)
        assert scene.service.session_info(info.session_id).state is SessionState.IDLE
        assert scene.records[0].disconnect_calls == 1

        events = await _drain(await scene.service.send(info.session_id, "two"))
        _assert_turn_end(events, "completed")
        assert len(scene.records) == 2
        options = scene.records[1].options
        assert options is not None
        assert options.resume == "sess-1"
        resumed = scene.service.session_info(info.session_id)
        assert resumed.state is SessionState.OPEN
        assert scene.records[1].connect_calls == 1

    _run(scenario)


def test_idle_session_without_cli_history_is_closed(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(tmp_path, turns=[[]])
        info = await scene.service.open("p1", str(scene.work))

        await scene.service.sweep_idle(now=time.monotonic() + 601.0)
        closed = scene.service.session_info(info.session_id)
        assert closed.state is SessionState.CLOSED
        assert scene.records[0].disconnect_calls == 1

    _run(scenario)


def test_failed_idle_resume_keeps_the_session_idle(tmp_path: Path) -> None:
    class FailingConnectClient(FakeClient):
        async def connect(self) -> None:
            raise RuntimeError("No conversation found with session ID: sess-1")

    async def scenario() -> None:
        work = tmp_path / "work"
        work.mkdir()
        paths = AppPaths(tmp_path / "patchbay")
        profile = make_profile()
        attempts = 0

        def factory(options: ClaudeAgentOptions, transport: Transport) -> ChatClient:
            nonlocal attempts
            del transport
            client: FakeClient = (
                FakeClient([[init_message(), result_message()]])
                if attempts == 0
                else FailingConnectClient([])
            )
            attempts += 1
            client.options = options
            return client

        service = ChatService(
            paths,
            cast(RegistryService, FakeRegistry(profile)),
            ResolverService(paths),
            factory,
        )
        info = await service.open("p1", str(work), None)
        await _drain(await service.send(info.session_id, "one"))
        await service.sweep_idle(now=time.monotonic() + 601.0)
        assert service.session_info(info.session_id).state is SessionState.IDLE

        with pytest.raises(AppError) as captured:
            await service.send(info.session_id, "two")
        assert captured.value.code == "chat_resume_failed"
        assert "No conversation found" in captured.value.message
        assert service.session_info(info.session_id).state is SessionState.IDLE

    _run(scenario)


def test_background_reaper_retires_idle_sessions(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[[]],
            idle_timeout_seconds=0.0,
            sweep_interval_seconds=0.01,
        )
        info = await scene.service.open("p1", str(scene.work))
        scene.service.start_reaper()
        scene.service.start_reaper()
        assert scene.service.reaper_running is True

        await _wait_for(
            lambda: scene.service.session_info(info.session_id).state is SessionState.CLOSED
        )

        await scene.service.close_all()
        assert scene.service.reaper_running is False
        assert scene.service.list_sessions() == []

    _run(scenario)


def test_open_uses_profile_model_and_effort_defaults(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[[]],
            model_map=ModelMap(main="main-model", sonnet="sonnet-model"),
            effort=EffortLevel.HIGH,
        )
        info = await scene.service.open("p1", str(scene.work))

        assert info.model == "main-model"
        assert info.effort is EffortLevel.HIGH
        options = scene.records[0].options
        assert options is not None
        assert options.env is not None
        assert options.env["ANTHROPIC_MODEL"] == "main-model"
        assert options.env["CLAUDE_CODE_EFFORT_LEVEL"] == "high"

    _run(scenario)


def test_open_applies_explicit_model_and_effort(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[[]],
            model_map=ModelMap(main="main-model", sonnet="sonnet-model"),
            effort=EffortLevel.HIGH,
        )
        info = await scene.service.open(
            "p1",
            str(scene.work),
            model="sonnet-model",
            effort=EffortLevel.LOW,
        )

        assert info.model == "sonnet-model"
        assert info.effort is EffortLevel.LOW
        options = scene.records[0].options
        assert options is not None
        assert options.env is not None
        assert options.env["ANTHROPIC_MODEL"] == "sonnet-model"
        assert options.env["CLAUDE_CODE_EFFORT_LEVEL"] == "low"

    _run(scenario)


def test_open_rejects_unknown_model_without_spawning(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[],
            model_map=ModelMap(main="main-model"),
        )
        with pytest.raises(AppError) as captured:
            await scene.service.open("p1", str(scene.work), model="not-in-profile")

        assert captured.value.code == "chat_model_invalid"
        assert captured.value.status_code == 400
        assert scene.records == []
        assert scene.service.list_sessions() == []

    _run(scenario)


def test_idle_resume_keeps_model_and_effort_overrides(tmp_path: Path) -> None:
    async def scenario() -> None:
        scene = scripted_chat(
            tmp_path,
            turns=[
                [init_message(), result_message()],
                [delta_message("resumed"), result_message()],
            ],
            model_map=ModelMap(main="main-model", sonnet="sonnet-model"),
            effort=EffortLevel.HIGH,
        )
        info = await scene.service.open(
            "p1",
            str(scene.work),
            model="sonnet-model",
            effort=EffortLevel.LOW,
        )
        await _drain(await scene.service.send(info.session_id, "one"))
        await scene.service.sweep_idle(now=time.monotonic() + 601.0)

        events = await _drain(await scene.service.send(info.session_id, "two"))
        _assert_turn_end(events, "completed")
        assert len(scene.records) == 2
        options = scene.records[1].options
        assert options is not None
        assert options.env is not None
        assert options.env["ANTHROPIC_MODEL"] == "sonnet-model"
        assert options.env["CLAUDE_CODE_EFFORT_LEVEL"] == "low"
        resumed = scene.service.session_info(info.session_id)
        assert resumed.model == "sonnet-model"
        assert resumed.effort is EffortLevel.LOW

    _run(scenario)

    _run(scenario)
