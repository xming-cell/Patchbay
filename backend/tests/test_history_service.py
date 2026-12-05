"""History service: snapshot, turn folding, archive filters and read-only mode."""

from __future__ import annotations

from pathlib import Path

import pytest
from support import make_profile

from app.core.errors import AppError
from app.schemas.chat import AssistantDelta, ToolResult, ToolUse, TurnResult
from app.services.history import HistoryService


def _service(tmp_path: Path) -> HistoryService:
    return HistoryService(tmp_path / "history" / "history.db")


async def _conversation(service: HistoryService, tmp_path: Path) -> str:
    profile = make_profile()
    identifier = await service.create_conversation(
        profile,
        cwd=str(tmp_path),
        cli_version="2.1.332",
        model=None,
        effort=None,
    )
    assert identifier is not None
    return identifier


def _turn_events() -> list[object]:
    return [
        AssistantDelta(seq=1, text="hello "),
        ToolUse(seq=2, tool_use_id="t1", name="Read", input={"path": "a.txt"}),
        ToolResult(
            seq=3,
            tool_use_id="t1",
            content=[{"type": "text", "text": "file"}],
            is_error=False,
        ),
        AssistantDelta(seq=4, text="done"),
        TurnResult(
            seq=5,
            subtype="success",
            is_error=False,
            num_turns=1,
            duration_ms=10,
            total_cost_usd=0.02,
            usage={"input_tokens": 3, "output_tokens": 5},
            result_text="done",
            session_id="sess-1",
        ),
    ]


@pytest.mark.anyio
async def test_conversation_uses_snapshot_without_secret(tmp_path: Path) -> None:
    service = _service(tmp_path)
    identifier = await _conversation(service, tmp_path)

    detail = await service.get(identifier)
    assert detail.profile.name == "测试 Profile"
    assert detail.profile.base_url == "https://api.example.com"
    assert detail.profile.model == "claude-test"
    assert detail.resumable is False
    assert "token" not in detail.profile.model_dump()
    assert detail.status == "active"


@pytest.mark.anyio
async def test_user_message_and_turn_are_recorded_in_order(tmp_path: Path) -> None:
    service = _service(tmp_path)
    identifier = await _conversation(service, tmp_path)

    await service.record_user(identifier, 1, "  what is in a.txt?  ")
    await service.record_turn(identifier, 1, _turn_events(), total_cost_usd=0.02)

    detail = await service.get(identifier)
    assert detail.title == "what is in a.txt?"
    assert detail.turn_count == 1
    assert [(item.kind, item.text) for item in detail.messages] == [
        ("user", "  what is in a.txt?  "),
        ("assistant", "hello "),
        ("tool", None),
        ("assistant", "done"),
    ]
    tool = detail.messages[2]
    assert tool.tool_name == "Read"
    assert tool.tool_input == {"path": "a.txt"}
    assert tool.tool_result == "file"
    assert detail.total_cost_usd == pytest.approx(0.02)


@pytest.mark.anyio
async def test_replaying_a_turn_replaces_only_that_turn(tmp_path: Path) -> None:
    service = _service(tmp_path)
    identifier = await _conversation(service, tmp_path)
    await service.record_user(identifier, 1, "one")
    await service.record_turn(identifier, 1, _turn_events(), total_cost_usd=0.02)
    await service.record_user(identifier, 2, "two")
    await service.record_turn(identifier, 2, _turn_events(), total_cost_usd=0.04)

    detail = await service.get(identifier)
    assert detail.turn_count == 2
    assert detail.total_cost_usd == pytest.approx(0.04)
    user_messages = [item.text for item in detail.messages if item.kind == "user"]
    assert user_messages == ["one", "two"]


@pytest.mark.anyio
async def test_archive_moves_between_filters_and_unarchive_restores(tmp_path: Path) -> None:
    service = _service(tmp_path)
    identifier = await _conversation(service, tmp_path)

    page = await service.list(archived=False, limit=20, offset=0)
    assert [item.id for item in page.items] == [identifier]

    archived = await service.archive(identifier, archived=True)
    assert archived.archived is True
    assert (await service.list(archived=False, limit=20, offset=0)).items == []
    archived_page = await service.list(archived=True, limit=20, offset=0)
    assert [item.id for item in archived_page.items] == [identifier]

    restored = await service.archive(identifier, archived=False)
    assert restored.archived is False
    active_page = await service.list(archived=False, limit=20, offset=0)
    assert [item.id for item in active_page.items] == [identifier]


@pytest.mark.anyio
async def test_restart_marks_orphaned_active_conversation_interrupted(tmp_path: Path) -> None:
    service = _service(tmp_path)
    identifier = await _conversation(service, tmp_path)
    await service.record_user(identifier, 1, "still running")

    restarted = _service(tmp_path)
    detail = await restarted.get(identifier)
    assert detail.status == "interrupted"


@pytest.mark.anyio
async def test_corrupt_database_is_read_only_not_rebuilt(tmp_path: Path) -> None:
    database = tmp_path / "history" / "history.db"
    database.parent.mkdir(parents=True)
    database.write_bytes(b"broken")
    before = database.read_bytes()

    service = HistoryService(database)
    assert service.available is False
    with pytest.raises(AppError) as captured:
        await service.list(archived=False, limit=20, offset=0)
    assert captured.value.code == "history_unavailable"
    assert captured.value.status_code == 503
    assert database.read_bytes() == before
