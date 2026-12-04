"""Chat service: resident clients, event stream, lifecycle and cost."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

import pytest
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    StreamEvent,
    SystemMessage,
    ToolResultBlock,
    ToolUseBlock,
    Transport,
    UserMessage,
)

from app.core.errors import AppError
from app.core.paths import AppPaths
from app.schemas.chat import (
    AssistantDelta,
    ChatEvent,
    SessionClosed,
    SessionStarted,
    SessionState,
    ToolResult,
    ToolUse,
    TurnResult,
)
from app.schemas.profile import AuthKind, ModelMap, Profile
from app.services.chat import ChatService, ChatTurn
from app.services.registry import RegistryService
from app.services.resolver import NO_CREDENTIALS, ResolverService


def _profile(*, auth_kind: AuthKind = AuthKind.NONE) -> Profile:
    now = datetime.now(UTC)
    return Profile(
        id="p1",
        name="测试 Profile",
        base_url="https://api.example.com",
        auth_kind=auth_kind,
        model_map=ModelMap(main="claude-test"),
        effort=None,
        extra_env={},
        created_at=now,
        updated_at=now,
    )


class _Registry:
    def __init__(self, profile: Profile) -> None:
        self.profile = profile

    def get_profile(self, profile_id: str) -> Profile:
        assert profile_id == self.profile.id
        return self.profile


class FakeClient:
    def __init__(self, turns: list[list[object]]) -> None:
        self.turns = [list(turn) for turn in turns]
        self.connect_calls = 0
        self.disconnect_calls = 0
        self.queries: list[str] = []
        self.options: ClaudeAgentOptions | None = None

    async def connect(self) -> None:
        self.connect_calls += 1

    async def query(self, prompt: str, session_id: str = "default") -> None:
        del session_id
        self.queries.append(prompt)

    async def receive_response(self) -> object:
        messages = self.turns.pop(0)
        for message in messages:
            yield message

    async def disconnect(self) -> None:
        self.disconnect_calls += 1


class BlockingClient(FakeClient):
    def __init__(self, turns: list[list[object]]) -> None:
        super().__init__(turns)
        self.entered = asyncio.Event()
        self.release = asyncio.Event()

    async def receive_response(self) -> object:
        self.entered.set()
        await self.release.wait()
        messages = self.turns.pop(0)
        for message in messages:
            yield message


def _init(session_id: str = "sess-1") -> SystemMessage:
    return SystemMessage(
        subtype="init",
        data={
            "session_id": session_id,
            "model": "claude-test",
            "cwd": "C:/work",
            "tools": ["Read", "Write"],
            "permissionMode": "bypassPermissions",
        },
    )


def _delta(text: str) -> StreamEvent:
    return StreamEvent(
        uuid="u1",
        session_id="sess-1",
        event={
            "type": "content_block_delta",
            "index": 0,
            "delta": {"type": "text_delta", "text": text},
        },
    )


def _result(
    *,
    session_id: str | None = "sess-1",
    cost: float | None = 0.02,
    num_turns: int = 1,
    usage: dict[str, object] | None = None,
) -> ResultMessage:
    return ResultMessage(
        subtype="success",
        duration_ms=120,
        duration_api_ms=90,
        is_error=False,
        num_turns=num_turns,
        session_id=session_id,
        total_cost_usd=cost,
        usage=usage if usage is not None else {"input_tokens": 3, "output_tokens": 5},
        result="done",
    )


def _scripted(
    tmp_path: Path,
    *,
    turns: list[list[object]],
    auth_kind: AuthKind = AuthKind.NONE,
    client_cls: type[FakeClient] = FakeClient,
) -> tuple[ChatService, list[FakeClient], Path, AppPaths, Profile]:
    work = tmp_path / "work"
    work.mkdir(exist_ok=True)
    paths = AppPaths(tmp_path / "patchbay")
    profile = _profile(auth_kind=auth_kind)
    records: list[FakeClient] = []

    def factory(options: ClaudeAgentOptions, transport: Transport) -> FakeClient:
        del transport
        client = client_cls(turns)
        client.options = options
        records.append(client)
        return client

    service = ChatService(
        paths,
        cast(RegistryService, _Registry(profile)),
        ResolverService(paths),
        factory,
    )
    return service, records, work, paths, profile


async def _drain(turn: ChatTurn) -> list[ChatEvent]:
    return [event async for event in turn]


def test_open_returns_before_first_turn_has_no_init(tmp_path: Path) -> None:
    async def scenario() -> None:
        service, records, work, _, _ = _scripted(tmp_path, turns=[])
        info = await service.open("p1", str(work))
        assert info.state is SessionState.OPEN
        assert info.cli_session_id is None
        assert records[0].connect_calls == 1
        await service.close_all()

    asyncio.run(scenario())


def test_one_client_per_session_and_private_options(tmp_path: Path) -> None:
    async def scenario() -> None:
        service, records, work, paths, _ = _scripted(
            tmp_path,
            turns=[[_result()], [_result()]],
        )
        first = await service.open("p1", str(work))
        assert first.state is SessionState.OPEN
        assert first.cwd == str(work.resolve())
        await _drain(await service.send(first.session_id, "one"))
        await _drain(await service.send(first.session_id, "two"))

        second = await service.open("p1", str(work))
        assert second.session_id != first.session_id
        assert len(records) == 2
        assert records[0] is not records[1]

        first_client = records[0]
        assert first_client.connect_calls == 1
        assert first_client.queries == ["one", "two"]
        assert records[1].connect_calls == 1

        options = records[0].options
        assert options is not None
        assert options.cwd == str(work.resolve())
        assert options.permission_mode == "bypassPermissions"
        assert options.setting_sources == ["user"]
        assert options.strict_mcp_config is True
        assert options.include_partial_messages is True
        assert options.env["CLAUDE_CONFIG_DIR"] == str(paths.claude_dir)
        assert options.max_budget_usd is None
        assert options.hooks is not None
        assert options.disallowed_tools

        await service.close_all()

    asyncio.run(scenario())


def test_turn_events_are_normalized_and_sequenced(tmp_path: Path) -> None:
    async def scenario() -> None:
        service, _, work, _, _ = _scripted(
            tmp_path,
            turns=[
                [
                    _init(),
                    _delta("你"),
                    _delta("好"),
                    AssistantMessage(
                        content=[ToolUseBlock(id="tool-1", name="Write", input={"path": "a.txt"})],
                        model="claude-test",
                    ),
                    UserMessage(
                        content=[
                            ToolResultBlock(tool_use_id="tool-1", content="ok", is_error=False)
                        ]
                    ),
                    _result(),
                ]
            ],
        )
        info = await service.open("p1", str(work))
        events = await _drain(await service.send(info.session_id, "go"))
        assert [type(event) for event in events] == [
            SessionStarted,
            AssistantDelta,
            AssistantDelta,
            ToolUse,
            ToolResult,
            TurnResult,
        ]
        assert [event.seq for event in events] == [1, 2, 3, 4, 5, 6]
        assert events[1].text == "你"
        assert events[2].text == "好"
        assert events[3].name == "Write"
        assert events[4].is_error is False
        assert events[5].subtype == "success"
        assert service.session_info(info.session_id).cli_session_id == "sess-1"
        assert all(not isinstance(event, (SystemMessage, StreamEvent)) for event in events)
        await service.close_all()

    asyncio.run(scenario())


def test_session_id_is_captured_and_checked(tmp_path: Path) -> None:
    async def mismatch_scenario() -> None:
        service, _, work, _, _ = _scripted(
            tmp_path,
            turns=[[_init(), _result(session_id="sess-2")]],
        )
        info = await service.open("p1", str(work))
        with pytest.raises(AppError) as captured:
            await _drain(await service.send(info.session_id, "go"))
        assert captured.value.code == "chat_session_mismatch"
        await service.close_all()

    async def missing_scenario() -> None:
        service, _, work, _, _ = _scripted(
            tmp_path,
            turns=[[_init(), _result(session_id=None)]],
        )
        info = await service.open("p1", str(work))
        with pytest.raises(AppError) as captured:
            await _drain(await service.send(info.session_id, "go"))
        assert captured.value.code == "chat_session_mismatch"
        await service.close_all()

    asyncio.run(mismatch_scenario())
    asyncio.run(missing_scenario())


def test_close_is_idempotent_and_blocks_further_sends(tmp_path: Path) -> None:
    async def scenario() -> None:
        service, records, work, _, _ = _scripted(tmp_path, turns=[[_init(), _result()]])
        info = await service.open("p1", str(work))
        await _drain(await service.send(info.session_id, "go"))
        assert service.session_info(info.session_id).cli_session_id == "sess-1"

        closed = await service.close(info.session_id)
        assert isinstance(closed, SessionClosed)
        assert closed.reason == "closed"
        assert service.session_info(info.session_id).state is SessionState.CLOSED
        again = await service.close(info.session_id)
        assert again is closed
        assert again.seq == closed.seq
        assert records[0].disconnect_calls == 1

        with pytest.raises(AppError) as captured:
            await service.send(info.session_id, "after close")
        assert captured.value.code == "chat_closed"
        await service.close_all()

    asyncio.run(scenario())


def test_busy_send_and_close_all_release_clients(tmp_path: Path) -> None:
    async def scenario() -> None:
        service, records, work, _, _ = _scripted(
            tmp_path,
            turns=[[_result()]],
            client_cls=BlockingClient,
        )
        first = await service.open("p1", str(work))
        second = await service.open("p1", str(work))
        blocking = cast(BlockingClient, records[0])

        turn = await service.send(first.session_id, "slow")
        drain_task = asyncio.create_task(_drain(turn))
        await blocking.entered.wait()
        with pytest.raises(AppError) as captured:
            await service.send(first.session_id, "second")
        assert captured.value.code == "chat_busy"

        blocking.release.set()
        events = await drain_task
        assert isinstance(events[-1], TurnResult)
        assert service.session_info(first.session_id).state is SessionState.OPEN

        await service.close_all()
        assert records[0].disconnect_calls == 1
        assert records[1].disconnect_calls == 1
        for session_id in (first.session_id, second.session_id):
            with pytest.raises(AppError) as captured:
                service.session_info(session_id)
            assert captured.value.code == "chat_session_not_found"
        await asyncio.sleep(0)
        pending = [task for task in asyncio.all_tasks() if task is not asyncio.current_task()]
        assert not [task for task in pending if not task.done()]

    asyncio.run(scenario())


def test_result_exposes_cost_usage_and_session_total(tmp_path: Path) -> None:
    async def scenario() -> None:
        service, _, work, _, _ = _scripted(
            tmp_path,
            turns=[
                [_result(cost=0.02, num_turns=2, usage={"input_tokens": 10})],
                [_result(cost=0.03, num_turns=1, usage={"output_tokens": 7})],
            ],
        )
        info = await service.open("p1", str(work))

        first = await _drain(await service.send(info.session_id, "one"))
        assert isinstance(first[-1], TurnResult)
        assert first[-1].total_cost_usd == 0.02
        assert first[-1].num_turns == 2
        assert first[-1].usage == {"input_tokens": 10}
        assert service.session_info(info.session_id).total_cost_usd == pytest.approx(0.02)

        second = await _drain(await service.send(info.session_id, "two"))
        assert isinstance(second[-1], TurnResult)
        assert second[-1].total_cost_usd == 0.03
        assert second[-1].usage == {"output_tokens": 7}
        assert service.session_info(info.session_id).total_cost_usd == pytest.approx(0.05)
        await service.close_all()

    asyncio.run(scenario())


def test_open_validates_without_spawning(tmp_path: Path) -> None:
    async def scenario() -> None:
        service, records, work, _, _ = _scripted(tmp_path, turns=[])
        with pytest.raises(AppError) as captured:
            await service.open("p1", str(tmp_path / "missing"))
        assert captured.value.code == "chat_cwd_invalid"
        assert records == []

        no_secret, no_secret_records, _, _, _ = _scripted(
            tmp_path,
            turns=[],
            auth_kind=AuthKind.API_KEY,
        )
        with pytest.raises(AppError) as captured:
            await no_secret.open("p1", str(work))
        assert captured.value.code == NO_CREDENTIALS
        assert no_secret_records == []

    asyncio.run(scenario())
