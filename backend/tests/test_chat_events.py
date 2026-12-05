"""Contract tests for the SDK-to-ChatEvent normalizer."""

from __future__ import annotations

import json

from claude_agent_sdk import (
    AssistantMessage,
    ResultMessage,
    StreamEvent,
    SystemMessage,
    TextBlock,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
)

from app.schemas.chat import (
    AssistantDelta,
    ChatError,
    SessionStarted,
    ThinkingDelta,
    ToolResult,
    ToolUse,
    TurnResult,
)
from app.services.chat_events import normalize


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


def _result(*, session_id: str = "sess-1", cost: float | None = 0.02) -> ResultMessage:
    return ResultMessage(
        subtype="success",
        duration_ms=120,
        duration_api_ms=90,
        is_error=False,
        num_turns=1,
        session_id=session_id,
        total_cost_usd=cost,
        usage={"input_tokens": 3, "output_tokens": 5},
        result="done",
    )


def test_normalizes_a_full_turn() -> None:
    messages = [
        _init(),
        _delta("你"),
        _delta("好"),
        AssistantMessage(
            content=[
                TextBlock(text="你好"),
                ToolUseBlock(id="tool-1", name="Write", input={"file_path": "a.txt"}),
            ],
            model="claude-test",
        ),
        UserMessage(content=[ToolResultBlock(tool_use_id="tool-1", content="ok", is_error=False)]),
        _result(),
    ]
    batches = [normalize(message) for message in messages]
    events = [event for batch in batches for event in batch.events]

    assert [type(event) for event in events] == [
        SessionStarted,
        AssistantDelta,
        AssistantDelta,
        ToolUse,
        ToolResult,
        TurnResult,
    ]
    assert events[1].text == "你"
    assert events[2].text == "好"
    assert events[3].name == "Write"
    assert events[3].input == {"file_path": "a.txt"}
    assert events[4].is_error is False
    assert events[5].num_turns == 1
    assert events[5].usage == {"input_tokens": 3, "output_tokens": 5}
    assert batches[0].session_id == "sess-1"
    assert batches[-1].session_id == "sess-1"
    assert batches[-1].total_cost_usd == 0.02
    assert batches[-1].turn_finished is True


def test_session_started_carries_init_metadata() -> None:
    batch = normalize(_init("abc"))
    assert batch.session_id == "abc"
    event = batch.events[0]
    assert isinstance(event, SessionStarted)
    assert event.model == "claude-test"
    assert event.cwd == "C:/work"
    assert event.tools == ["Read", "Write"]
    assert event.permission_mode == "bypassPermissions"


def test_emoji_deltas_are_preserved_verbatim() -> None:
    one = normalize(_delta("🙂"))
    two = normalize(_delta("中"))
    assert isinstance(one.events[0], AssistantDelta)
    assert one.events[0].text == "🙂"
    assert isinstance(two.events[0], AssistantDelta)
    assert two.events[0].text == "中"


def test_empty_text_delta_is_ignored() -> None:
    empty = StreamEvent(
        uuid="u",
        session_id="s",
        event={"type": "content_block_delta", "delta": {"type": "text_delta", "text": ""}},
    )
    assert normalize(empty).events == []


def test_thinking_deltas_are_forwarded() -> None:
    thinking = StreamEvent(
        uuid="u",
        session_id="s",
        event={
            "type": "content_block_delta",
            "delta": {"type": "thinking_delta", "thinking": "hmm"},
        },
    )
    event = normalize(thinking).events[0]
    assert isinstance(event, ThinkingDelta)
    assert event.text == "hmm"


def test_empty_thinking_delta_is_ignored() -> None:
    thinking = StreamEvent(
        uuid="u",
        session_id="s",
        event={"type": "content_block_delta", "delta": {"type": "thinking_delta", "thinking": ""}},
    )
    assert normalize(thinking).events == []


def test_tool_result_list_content_is_passed_through() -> None:
    batch = normalize(
        UserMessage(
            content=[
                ToolResultBlock(
                    tool_use_id="tool-2",
                    content=[{"type": "text", "text": "line"}],
                    is_error=True,
                )
            ]
        )
    )
    event = batch.events[0]
    assert isinstance(event, ToolResult)
    assert event.content == [{"type": "text", "text": "line"}]
    assert event.is_error is True


def test_missing_session_id_is_reported_as_error() -> None:
    batch = normalize(SystemMessage(subtype="init", data={"model": "m"}))
    assert batch.turn_finished is True
    event = batch.events[0]
    assert isinstance(event, ChatError)
    assert event.code == "chat_session_missing"


def test_non_init_system_messages_are_ignored() -> None:
    assert normalize(SystemMessage(subtype="status", data={"status": "compacting"})).events == []


def test_unknown_message_is_ignored() -> None:
    assert normalize(object()).events == []


def test_event_payload_is_json_serializable() -> None:
    batch = normalize(_result())
    payload = batch.events[0].model_dump(mode="json")
    assert json.dumps(payload, ensure_ascii=False)
    assert payload["type"] == "result"
