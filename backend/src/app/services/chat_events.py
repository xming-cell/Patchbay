"""Normalize claude-agent-sdk messages into `ChatEvent` values.

This module is deliberately pure: it does not touch asyncio, the SDK client or the
filesystem, so the event contract can be tested with hand-built SDK dataclasses.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from claude_agent_sdk import (
    AssistantMessage,
    ResultMessage,
    StreamEvent,
    SystemMessage,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
)

from app.schemas.chat import (
    AssistantDelta,
    ChatError,
    ChatEvent,
    SessionStarted,
    ThinkingDelta,
    ToolResult,
    ToolUse,
    TurnResult,
)


@dataclass
class Normalized:
    """Events plus the session-level facts carried by one SDK message."""

    events: list[ChatEvent] = field(default_factory=list)
    session_id: str | None = None
    total_cost_usd: float | None = None
    turn_finished: bool = False


def _system_started(message: SystemMessage) -> Normalized:
    data = message.data
    session_id = data.get("session_id")
    if not isinstance(session_id, str) or not session_id:
        return Normalized(
            events=[
                ChatError(
                    code="chat_session_missing",
                    message="Claude 会话没有返回 session_id",
                )
            ],
            turn_finished=True,
        )
    tools = data.get("tools")
    tool_names = (
        [item for item in tools if isinstance(item, str)] if isinstance(tools, list) else []
    )
    model = data.get("model")
    cwd = data.get("cwd")
    permission_mode = data.get("permissionMode")
    return Normalized(
        events=[
            SessionStarted(
                session_id=session_id,
                model=model if isinstance(model, str) else None,
                cwd=cwd if isinstance(cwd, str) else "",
                tools=tool_names,
                permission_mode=permission_mode if isinstance(permission_mode, str) else None,
            )
        ],
        session_id=session_id,
    )


def _stream_delta(message: StreamEvent) -> Normalized:
    event = message.event
    if event.get("type") != "content_block_delta":
        return Normalized()
    delta = event.get("delta")
    if not isinstance(delta, dict):
        return Normalized()
    if delta.get("type") == "thinking_delta":
        thinking = delta.get("thinking")
        if not isinstance(thinking, str) or not thinking:
            return Normalized()
        return Normalized(events=[ThinkingDelta(text=thinking)])
    if delta.get("type") != "text_delta":
        return Normalized()
    text = delta.get("text")
    if not isinstance(text, str) or not text:
        return Normalized()
    return Normalized(events=[AssistantDelta(text=text)])


def _assistant_blocks(message: AssistantMessage) -> Normalized:
    events: list[ChatEvent] = []
    for block in message.content:
        if isinstance(block, ToolUseBlock):
            events.append(
                ToolUse(
                    tool_use_id=block.id,
                    name=block.name,
                    input=dict(block.input),
                )
            )
    return Normalized(events=events)


def _user_blocks(message: UserMessage) -> Normalized:
    if isinstance(message.content, str):
        return Normalized()
    events: list[ChatEvent] = []
    for block in message.content:
        if isinstance(block, ToolResultBlock):
            events.append(
                ToolResult(
                    tool_use_id=block.tool_use_id,
                    content=block.content,
                    is_error=bool(block.is_error),
                )
            )
    return Normalized(events=events)


def _result(message: ResultMessage) -> Normalized:
    return Normalized(
        events=[
            TurnResult(
                subtype=message.subtype,
                is_error=bool(message.is_error),
                num_turns=message.num_turns,
                duration_ms=message.duration_ms,
                total_cost_usd=message.total_cost_usd,
                usage=dict(message.usage or {}),
                result_text=message.result,
                session_id=message.session_id,
            )
        ],
        session_id=message.session_id,
        total_cost_usd=message.total_cost_usd,
        turn_finished=True,
    )


def normalize(message: object) -> Normalized:
    """Translate one SDK message; unknown messages produce no event."""

    if isinstance(message, SystemMessage):
        if message.subtype == "init":
            return _system_started(message)
        return Normalized()
    if isinstance(message, StreamEvent):
        return _stream_delta(message)
    if isinstance(message, AssistantMessage):
        return _assistant_blocks(message)
    if isinstance(message, UserMessage):
        return _user_blocks(message)
    if isinstance(message, ResultMessage):
        return _result(message)
    return Normalized()
