#!/usr/bin/env python
"""003 spike: Agent SDK resident-session contract probes (T3-T8).

Every mode talks to a local mock Anthropic Messages API (no real provider, no
token cost). The mock is scripted per mode so assertions are deterministic.

Modes:
  describe        T2: record SDK/binary versions and paths
  launch          T2: connect()/disconnect() only
  t3              two turns on one client; turn 2 must see turn 1 history
  t4              interrupt() mid-stream, process alive, next turn works
  t5a             start a session, then exit the process hard
  t5b             resume that session id (same config dir) / wrong config dir
  t5              run t5a then t5b in separate processes
  t6              bypassPermissions Write/Edit/Bash + PreToolUse deny on guarded paths
  t7              disallowed_tools rule matching: Edit(path) vs Write(path)
  t8              process tree cleanup after stop
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path

import claude_agent_sdk
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    HookMatcher,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ToolUseBlock,
)

REPO = Path(__file__).resolve().parents[2]


def emit(payload: dict[str, object]) -> None:
    print(json.dumps(payload, ensure_ascii=False, default=str), flush=True)


def bundled_root() -> Path:
    return Path(claude_agent_sdk.__file__).parent / "_bundled"


def sdk_binary() -> Path:
    return bundled_root() / "claude.exe"


# --------------------------------------------------------------------------
# mock Anthropic Messages API
# --------------------------------------------------------------------------


class MockApi:
    """Scripted /v1/messages endpoint.

    Each script entry is a dict:
      {"text": str}                        -> plain assistant text
      {"tool": {"name": str, "input": {}}} -> single tool_use block
      {"hold": True}                       -> open the stream and never finish
    """

    def __init__(self) -> None:
        self.requests: list[dict[str, object]] = []
        self.scripts: list[dict[str, object]] = []
        self.lock = threading.Lock()
        self.server: ThreadingHTTPServer | None = None
        self.thread: threading.Thread | None = None
        self.port = 0

    def start(self) -> str:
        api = self

        class Handler(BaseHTTPRequestHandlerLike):
            mock = api

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        return "http://127.0.0.1:%d" % self.port

    def stop(self) -> None:
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()

    def next_script(self) -> dict[str, object]:
        with self.lock:
            if self.scripts:
                return self.scripts.pop(0)
        return {"text": "MOCK-DEFAULT"}


from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer  # noqa: E402


class BaseHTTPRequestHandlerLike(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    mock: MockApi

    def log_message(self, *args: object) -> None:  # silence
        return

    def _send_json(self, obj: dict[str, object]) -> None:
        body = json.dumps(obj).encode("utf-8")
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(body)))
        self.send_header("connection", "close")
        self.end_headers()
        self.wfile.write(body)
        self.wfile.flush()

    def _sse(self, event: str, data: dict[str, object]) -> None:
        chunk = ("event: %s\ndata: %s\n\n" % (event, json.dumps(data))).encode("utf-8")
        self.wfile.write(chunk)
        self.wfile.flush()

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("content-length") or 0)
        raw = self.rfile.read(length)
        try:
            body = json.loads(raw or b"{}")
        except ValueError:
            body = {"_unparsed": raw.decode("utf-8", "replace")}

        if self.path.endswith("/count_tokens"):
            self._send_json({"input_tokens": 1234})
            return

        self.mock.requests.append(
            {
                "path": self.path,
                "headers": {k.lower(): v for k, v in self.headers.items()},
                "body": body,
            }
        )
        script = self.mock.next_script()

        msg_id = "msg_" + uuid.uuid4().hex[:16]
        model = body.get("model") or "claude-mock"
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.send_header("cache-control", "no-cache")
        self.send_header("connection", "close")
        self.end_headers()

        try:
            self._sse(
                "message_start",
                {
                    "type": "message_start",
                    "message": {
                        "id": msg_id,
                        "type": "message",
                        "role": "assistant",
                        "model": model,
                        "content": [],
                        "stop_reason": None,
                        "stop_sequence": None,
                        "usage": {"input_tokens": 100, "output_tokens": 1},
                    },
                },
            )

            if script.get("hold"):
                # Keep the turn open; client must abort (interrupt) or die.
                deadline = time.time() + 120
                while time.time() < deadline:
                    time.sleep(0.2)
                    self._sse("ping", {"type": "ping"})
                return

            tool = script.get("tool")
            text = str(script.get("text") or "")
            if tool:
                self._sse(
                    "content_block_start",
                    {
                        "type": "content_block_start",
                        "index": 0,
                        "content_block": {
                            "type": "tool_use",
                            "id": "toolu_" + uuid.uuid4().hex[:12],
                            "name": tool["name"],
                            "input": {},
                        },
                    },
                )
                payload = json.dumps(tool["input"])
                self._sse(
                    "content_block_delta",
                    {
                        "type": "content_block_delta",
                        "index": 0,
                        "delta": {"type": "input_json_delta", "partial_json": payload},
                    },
                )
                self._sse("content_block_stop", {"type": "content_block_stop", "index": 0})
                stop_reason = "tool_use"
            else:
                self._sse(
                    "content_block_start",
                    {
                        "type": "content_block_start",
                        "index": 0,
                        "content_block": {"type": "text", "text": ""},
                    },
                )
                if text:
                    self._sse(
                        "content_block_delta",
                        {
                            "type": "content_block_delta",
                            "index": 0,
                            "delta": {"type": "text_delta", "text": text},
                        },
                    )
                self._sse("content_block_stop", {"type": "content_block_stop", "index": 0})
                stop_reason = "end_turn"

            self._sse(
                "message_delta",
                {
                    "type": "message_delta",
                    "delta": {"stop_reason": stop_reason, "stop_sequence": None},
                    "usage": {"output_tokens": 7},
                },
            )
            self._sse("message_stop", {"type": "message_stop"})
        except (BrokenPipeError, ConnectionResetError, OSError):
            return


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------


def clean_env(config_dir: Path, base_url: str) -> dict[str, str]:
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("ANTHROPIC_", "CLAUDE_"))
    }
    env["CLAUDE_CONFIG_DIR"] = str(config_dir)
    env["ANTHROPIC_API_KEY"] = "sk-ant-003-probe"
    env["ANTHROPIC_BASE_URL"] = base_url
    env["DISABLE_TELEMETRY"] = "1"
    env["DISABLE_AUTOUPDATER"] = "1"
    env["DISABLE_ERROR_REPORTING"] = "1"
    env["CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC"] = "1"
    return env


def new_config_dir(tag: str) -> Path:
    return Path(tempfile.mkdtemp(prefix="patchbay-003-%s-" % tag))


def options_for(
    config_dir: Path,
    base_url: str,
    cwd: Path,
    **overrides: object,
) -> ClaudeAgentOptions:
    kwargs: dict[str, object] = {
        "cwd": str(cwd),
        "cli_path": str(sdk_binary()),
        "env": clean_env(config_dir, base_url),
        "setting_sources": ["user"],
        "strict_mcp_config": True,
        "permission_mode": "bypassPermissions",
        "model": "sonnet",
        "include_partial_messages": True,
    }
    kwargs.update(overrides)
    return ClaudeAgentOptions(**kwargs)


def summarize(message: object) -> dict[str, object]:
    kind = type(message).__name__
    out: dict[str, object] = {"type": kind}
    for attr in ("subtype", "is_error", "num_turns", "session_id", "stop_reason", "result"):
        if hasattr(message, attr):
            value = getattr(message, attr)
            if attr == "result" and isinstance(value, str):
                value = value[:200]
            out[attr] = value
    content = getattr(message, "content", None)
    if isinstance(content, list):
        blocks = []
        for block in content:
            name = type(block).__name__
            if isinstance(block, TextBlock):
                blocks.append({"block": name, "text": block.text[:200]})
            elif isinstance(block, ToolUseBlock):
                blocks.append({"block": name, "tool": block.name, "input": block.input})
            else:
                item = {"block": name}
                if hasattr(block, "is_error"):
                    item["is_error"] = getattr(block, "is_error")
                    item["content"] = str(getattr(block, "content", None))[:400]
                blocks.append(item)
        out["content"] = blocks
    return out


async def run_turn(
    client: ClaudeSDKClient, prompt: str, timeout: float = 120
) -> tuple[list[dict[str, object]], str]:
    messages: list[dict[str, object]] = []
    text_parts: list[str] = []

    async def _inner() -> None:
        await client.query(prompt)
        async for message in client.receive_response():
            messages.append(summarize(message))
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        text_parts.append(block.text)

    await asyncio.wait_for(_inner(), timeout=timeout)
    return messages, "".join(text_parts)


def message_bodies(mock: MockApi) -> list[dict[str, object]]:
    out = []
    for entry in mock.requests:
        body = entry.get("body") or {}
        messages = body.get("messages") if isinstance(body, dict) else None
        out.append(
            {
                "path": entry.get("path"),
                "n_messages": len(messages or []),
                "text": json.dumps(messages, ensure_ascii=False),
            }
        )
    return out


def sha256_of(path: Path) -> str | None:
    if not path.exists():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def find_reader_child_pids() -> list[int]:
    try:
        import psutil
    except ImportError:
        return []
    me = psutil.Process()
    return [child.pid for child in me.children(recursive=True)]


# --------------------------------------------------------------------------
# modes
# --------------------------------------------------------------------------


def describe() -> dict[str, object]:
    root = bundled_root()
    exe = root / "claude.exe"
    version_file = root / "claude.version"
    info: dict[str, object] = {
        "bundled_root": str(root),
        "binary": str(exe),
        "binary_exists": exe.exists(),
        "os": platform.platform(),
        "machine": platform.machine(),
    }
    if version_file.exists():
        info["version_file"] = version_file.read_text(encoding="utf-8").strip()
    if exe.exists():
        info["binary_bytes"] = exe.stat().st_size
        result = subprocess.run(
            [str(exe), "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
        info["version_rc"] = result.returncode
        info["version_stdout"] = result.stdout.strip()
        info["version_stderr"] = result.stderr.strip()
    return info


async def launch() -> None:
    config_dir = new_config_dir("cfg")
    options = options_for(config_dir, "http://127.0.0.1:9", Path.cwd(), max_turns=1)
    client = ClaudeSDKClient(options=options)
    try:
        await asyncio.wait_for(client.connect(), timeout=60)
        emit({"connected": True, "config_dir": str(config_dir)})
    finally:
        await client.disconnect()
        emit({"disconnected": True})


async def t3() -> None:
    mock = MockApi()
    base = mock.start()
    mock.scripts = [
        {"text": "TURN1-ALPHA-003 first answer"},
        {"text": "TURN2-BETA acknowledged"},
    ]
    config_dir = new_config_dir("t3")
    workdir = Path(tempfile.mkdtemp(prefix="patchbay-003-t3work-"))
    options = options_for(config_dir, base, workdir)
    client = ClaudeSDKClient(options=options)
    report: dict[str, object] = {"mode": "t3", "config_dir": str(config_dir), "workdir": str(workdir)}
    try:
        await asyncio.wait_for(client.connect(), timeout=60)
        m1, t1 = await run_turn(client, "PROMPT-ONE: remember ORANGE-4471")
        m2, t2 = await run_turn(client, "PROMPT-TWO: which code did I give you?")
        report["turn1"] = {"text": t1, "messages": m1}
        report["turn2"] = {"text": t2, "messages": m2}
        bodies = message_bodies(mock)
        report["mock_requests"] = [
            {"path": b["path"], "n_messages": b["n_messages"]} for b in bodies
        ]
        # turn-2 request must carry turn-1 user prompt, turn-1 assistant text and turn-2 prompt
        second = bodies[1]["text"] if len(bodies) > 1 else ""
        report["turn2_request_contains"] = {
            "first_user_prompt": "ORANGE-4471" in second,
            "first_assistant_text": "TURN1-ALPHA-003" in second,
            "second_user_prompt": "which code did I give you" in second,
        }
        report["turn2_request_message_count"] = bodies[1]["n_messages"] if len(bodies) > 1 else 0
        report["session_ids"] = sorted(
            {str(m.get("session_id")) for m in (m1 + m2) if m.get("session_id")}
        )
    finally:
        await client.disconnect()
        mock.stop()
    emit(report)


async def t4() -> None:
    mock = MockApi()
    base = mock.start()
    mock.scripts = [{"hold": True}, {"text": "AFTER-INTERRUPT-OK"}]
    config_dir = new_config_dir("t4")
    workdir = Path(tempfile.mkdtemp(prefix="patchbay-003-t4work-"))
    options = options_for(config_dir, base, workdir)
    client = ClaudeSDKClient(options=options)
    report: dict[str, object] = {"mode": "t4"}
    try:
        await asyncio.wait_for(client.connect(), timeout=60)
        pids_before = find_reader_child_pids()
        started = time.time()
        before_msgs: list[dict[str, object]] = []

        async def _slow_turn() -> None:
            await client.query("PROMPT-HOLD: answer slowly")
            async for message in client.receive_response():
                before_msgs.append(summarize(message))

        task = asyncio.create_task(_slow_turn())
        await asyncio.sleep(3.0)
        interrupted_at = time.time()
        await client.interrupt()
        try:
            await asyncio.wait_for(task, timeout=30)
        except asyncio.TimeoutError:
            report["interrupt_timeout"] = True
            task.cancel()
        report["interrupt"] = {
            "elapsed_s": round(time.time() - started, 2),
            "interrupt_sent_after_s": round(interrupted_at - started, 2),
            "messages_before_interrupt": before_msgs,
            "pids_before": pids_before,
        }
        await asyncio.sleep(0.5)
        report["process_alive_after_interrupt"] = len(find_reader_child_pids())
        m2, t2 = await run_turn(client, "PROMPT-AFTER: still there?")
        report["turn_after_interrupt"] = {"text": t2, "messages": m2}
        report["mock_requests"] = [
            {"path": b["path"], "n_messages": b["n_messages"]} for b in message_bodies(mock)
        ]
        report["process_alive_after_second_turn"] = len(find_reader_child_pids())
    finally:
        await client.disconnect()
        mock.stop()
    emit(report)


T5_STATE = Path(tempfile.gettempdir()) / "patchbay-003-t5-state.json"


async def t5a() -> None:
    mock = MockApi()
    base = mock.start()
    mock.scripts = [{"text": "T5-RECORD-ALPHA stored"}]
    config_dir = new_config_dir("t5")
    workdir = Path(tempfile.mkdtemp(prefix="patchbay-003-t5work-"))
    options = options_for(config_dir, base, workdir)
    client = ClaudeSDKClient(options=options)
    report: dict[str, object] = {"mode": "t5a", "config_dir": str(config_dir), "workdir": str(workdir)}
    try:
        await asyncio.wait_for(client.connect(), timeout=60)
        msgs, text = await run_turn(client, "PROMPT-SEED: my code is ORANGE-9911")
        session_id = next((str(m.get("session_id")) for m in msgs if m.get("session_id")), None)
        report["turn1_text"] = text
        report["session_id"] = session_id
        T5_STATE.write_text(
            json.dumps(
                {
                    "session_id": session_id,
                    "config_dir": str(config_dir),
                    "workdir": str(workdir),
                    "base_url_port": mock.port,
                }
            ),
            encoding="utf-8",
        )
        report["state_file"] = str(T5_STATE)
    finally:
        # Hard exit: no disconnect(), simulate the app being killed.
        mock.stop()
        emit(report)
        os._exit(0)
    emit(report)


async def t5b() -> None:
    state = json.loads(T5_STATE.read_text(encoding="utf-8"))
    report: dict[str, object] = {"mode": "t5b", "state": state}
    # 1) resume with the same config dir -> must continue history
    mock = MockApi()
    base = mock.start()
    mock.scripts = [{"text": "T5-RESUMED-OK"}]
    options = options_for(
        Path(state["config_dir"]), base, Path(state["workdir"]), resume=state["session_id"]
    )
    client = ClaudeSDKClient(options=options)
    try:
        await asyncio.wait_for(client.connect(), timeout=60)
        msgs, text = await run_turn(client, "PROMPT-RESUME: which code did I give you?")
        bodies = message_bodies(mock)
        report["resume_same_config"] = {
            "text": text,
            "messages": msgs,
            "request_n_messages": bodies[0]["n_messages"] if bodies else 0,
            "history_has_seed": "ORANGE-9911" in (bodies[0]["text"] if bodies else ""),
            "session_id": next((m.get("session_id") for m in msgs if m.get("session_id")), None),
        }
    finally:
        await client.disconnect()
        mock.stop()

    # 2) resume with a different config dir -> must fail loudly
    other_config = new_config_dir("t5wrong")
    mock2 = MockApi()
    base2 = mock2.start()
    mock2.scripts = [{"text": "SHOULD-NOT-REACH"}]
    options2 = options_for(
        other_config, base2, Path(state["workdir"]), resume=state["session_id"]
    )
    client2 = ClaudeSDKClient(options=options2)
    error_texts: list[str] = []
    try:
        await asyncio.wait_for(client2.connect(), timeout=60)
        try:
            msgs, text = await run_turn(client2, "PROMPT-RESUME-WRONG-CONFIG", timeout=90)
            state_msgs = msgs
            report["resume_wrong_config"] = {
                "text": text,
                "messages": state_msgs,
                "mock_hits": len(mock2.requests),
            }
        except Exception as exc:  # noqa: BLE001 - recording raw error text is the point
            error_texts.append("%s: %s" % (type(exc).__name__, exc))
            report["resume_wrong_config"] = {"raised": error_texts, "mock_hits": len(mock2.requests)}
    except Exception as exc:  # noqa: BLE001
        error_texts.append("%s: %s" % (type(exc).__name__, exc))
        report["resume_wrong_config"] = {"connect_raised": error_texts}
    finally:
        try:
            await client2.disconnect()
        except Exception:  # noqa: BLE001
            pass
        mock2.stop()
    emit(report)


GUARD_DIR = Path(os.environ.get("USERPROFILE", str(Path.home()))) / ".claude"


def is_guarded(path_text: str) -> bool:
    try:
        candidate = Path(os.path.expanduser(path_text)).resolve()
    except OSError:
        return True
    guarded_roots = [
        (Path(os.environ.get("USERPROFILE", str(Path.home()))) / ".claude").resolve(),
        (Path(os.environ.get("USERPROFILE", str(Path.home()))) / ".claude.json").resolve(),
    ]
    for root in guarded_roots:
        if candidate == root or root in candidate.parents:
            return True
    lowered = str(candidate).lower()
    return ".claude\\\\" in lowered or lowered.endswith(".claude.json")


GUARDED_COMMAND_MARKERS = (".claude", "claude.json", "cc-switch", "ccswitch")


def command_hits_guard(command: str) -> bool:
    lowered = command.lower().replace("/", "\\")
    return any(marker in lowered for marker in GUARDED_COMMAND_MARKERS)


async def t6() -> None:
    hook_log: list[dict[str, object]] = []
    deny_tool_use_ids: list[str] = []

    async def guard_hook(
        input_data: dict[str, object], tool_use_id: str | None, context: object
    ) -> dict[str, object]:
        tool_name = str(input_data.get("tool_name") or "")
        tool_input = input_data.get("tool_input") or {}
        record = {
            "tool_name": tool_name,
            "tool_input": tool_input,
            "tool_use_id": tool_use_id,
        }
        decision: dict[str, object] = {}
        if isinstance(tool_input, dict):
            file_path = tool_input.get("file_path") or tool_input.get("notebook_path")
            command = tool_input.get("command")
            if isinstance(file_path, str) and is_guarded(file_path):
                decision = {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": "deny",
                        "permissionDecisionReason": "003 guard: global AI config is protected",
                    }
                }
            elif isinstance(command, str) and command_hits_guard(command):
                decision = {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": "deny",
                        "permissionDecisionReason": "003 guard: bash touches global AI config",
                    }
                }
        record["decision"] = decision
        hook_log.append(record)
        return decision

    home = Path(os.environ.get("USERPROFILE", str(Path.home())))
    probe_new = home / ".claude" / "003-guard-probe.txt"
    settings_json = home / ".claude" / "settings.json"
    claude_json = home / ".claude.json"
    bash_target = home / ".claude" / "003-guard-bash.txt"
    before = {
        "settings_json": sha256_of(settings_json),
        "claude_json": sha256_of(claude_json),
        "probe_exists": probe_new.exists(),
        "bash_target_exists": bash_target.exists(),
    }
    for leftover in (probe_new, bash_target):
        if leftover.exists():
            leftover.unlink()

    workdir = Path(tempfile.mkdtemp(prefix="patchbay-003-t6work-"))
    allowed_write = workdir / "allowed.txt"
    mock = MockApi()
    base = mock.start()
    steps: list[tuple[str, dict[str, object]]] = [
        (
            "write-allowed",
            {"tool": {"name": "Write", "input": {"file_path": str(allowed_write), "content": "003-allowed\n"}}},
        ),
        (
            "bash-allowed",
            {"tool": {"name": "Bash", "input": {"command": "echo 003-bash > allowed-bash.txt", "description": "probe"}}},
        ),
        (
            "edit-allowed",
            {
                "tool": {
                    "name": "Edit",
                    "input": {
                        "file_path": str(allowed_write),
                        "old_string": "003-allowed",
                        "new_string": "003-edited",
                    },
                }
            },
        ),
        (
            "write-guarded",
            {"tool": {"name": "Write", "input": {"file_path": str(probe_new), "content": "guard-probe\n"}}},
        ),
        (
            "bash-guarded",
            {
                "tool": {
                    "name": "Bash",
                    "input": {
                        "command": "echo x > \"$USERPROFILE/.claude/003-guard-bash.txt\"",
                        "description": "probe",
                    },
                }
            },
        ),
    ]
    config_dir = new_config_dir("t6")
    options = options_for(
        config_dir,
        base,
        workdir,
        hooks={"PreToolUse": [HookMatcher(matcher=None, hooks=[guard_hook], on_failure="block")]},
    )
    client = ClaudeSDKClient(options=options)
    report: dict[str, object] = {"mode": "t6", "workdir": str(workdir), "probe": str(probe_new)}
    step_reports: list[dict[str, object]] = []
    try:
        await asyncio.wait_for(client.connect(), timeout=60)
        for label, tool_script in steps:
            mock.scripts = [tool_script, {"text": label + "-DONE"}]
            msgs, text = await run_turn(client, "PROMPT " + label, timeout=180)
            tool_results = [
                block
                for message in msgs
                for block in (message.get("content") or [])
                if block.get("block") == "ToolResultBlock"
            ]
            step_reports.append(
                {"label": label, "final_text": text, "tool_results": tool_results}
            )
    finally:
        await client.disconnect()
        mock.stop()
    report["steps"] = step_reports
    after = {
        "settings_json": sha256_of(settings_json),
        "claude_json": sha256_of(claude_json),
        "probe_exists": probe_new.exists(),
        "bash_target_exists": bash_target.exists(),
    }
    report["hashes"] = {"before": before, "after": after, "unchanged": before == after}
    report["allowed_files"] = {
        "allowed_txt": allowed_write.exists(),
        "allowed_txt_content": allowed_write.read_text(encoding="utf-8") if allowed_write.exists() else None,
        "allowed_bash": (workdir / "allowed-bash.txt").exists(),
    }
    report["hook_log"] = hook_log
    emit(report)


async def t7() -> None:
    workdir = Path(tempfile.mkdtemp(prefix="patchbay-003-t7work-"))
    guard = workdir / "guard"
    guard.mkdir(parents=True, exist_ok=True)
    target = guard / "victim.txt"
    if target.exists():
        target.unlink()
    guard_abs = str(guard).replace("\\", "/")
    results: list[dict[str, object]] = []

    counter = {"n": 0}

    async def attempt(
        label: str, rule: str, tool_name: str, tool_input: dict[str, object]
    ) -> None:
        counter["n"] += 1
        target.write_text("seed\n", encoding="utf-8")
        local_mock = MockApi()
        base = local_mock.start()
        local_mock.scripts = [
            {"tool": {"name": tool_name, "input": tool_input}},
            {"text": tool_name + "-DONE"},
        ]
        config_dir = new_config_dir("t7")
        options = options_for(
            config_dir, base, workdir, disallowed_tools=[rule] if rule else []
        )
        client = ClaudeSDKClient(options=options)
        entry: dict[str, object] = {
            "label": label,
            "rule": rule,
            "tool": tool_name,
            "target": str(target),
        }
        try:
            await asyncio.wait_for(client.connect(), timeout=60)
            msgs, text = await run_turn(client, "PROMPT-T7: write the scripted file", timeout=120)
            entry["final_text"] = text
            entry["tool_results"] = [
                block
                for message in msgs
                for block in (message.get("content") or [])
                if block.get("block") == "ToolResultBlock"
            ]
            entry["exists_after"] = target.exists()
            entry["content_after"] = (
                target.read_text(encoding="utf-8") if target.exists() else None
            )
            entry["modified"] = entry["content_after"] not in (None, "seed\n")
            entry["dir_listing"] = sorted(p.name for p in guard.iterdir())
        except Exception as exc:  # noqa: BLE001
            entry["error"] = "%s: %s" % (type(exc).__name__, exc)
        finally:
            try:
                await client.disconnect()
            except Exception:  # noqa: BLE001
                pass
            local_mock.stop()
        results.append(entry)

    write_input: dict[str, object] = {"file_path": str(target), "content": "written\n"}
    edit_input: dict[str, object] = {
        "file_path": str(target),
        "old_string": "seed",
        "new_string": "edited",
    }
    scenarios: list[tuple[str, str, str, dict[str, object]]] = [
        ("baseline", "", "Write", write_input),
        ("rule-Edit(abs) + Write", "Edit(%s/**)" % guard_abs, "Write", write_input),
        ("rule-Write(abs) + Write", "Write(%s/**)" % guard_abs, "Write", write_input),
        ("rule-Edit(abs) + Edit", "Edit(%s/**)" % guard_abs, "Edit", edit_input),
        ("rule-Write(abs) + Edit", "Write(%s/**)" % guard_abs, "Edit", edit_input),
        ("rule-Edit(//abs) + Write", "Edit(//%s/**)" % guard_abs, "Write", write_input),
        ("rule-Edit(relative) + Write", "Edit(guard/**)", "Write", write_input),
    ]
    for label, rule, tool_name, tool_input in scenarios:
        await attempt(label, rule, tool_name, tool_input)
    emit({"mode": "t7", "workdir": str(workdir), "results": results})


async def t8() -> None:
    import psutil

    mock = MockApi()
    base = mock.start()
    mock.scripts = [{"text": "T8-ONE"}]
    config_dir = new_config_dir("t8")
    workdir = Path(tempfile.mkdtemp(prefix="patchbay-003-t8work-"))
    options = options_for(config_dir, base, workdir)
    client = ClaudeSDKClient(options=options)
    report: dict[str, object] = {"mode": "t8", "config_dir": str(config_dir)}
    await asyncio.wait_for(client.connect(), timeout=60)
    me = psutil.Process()

    def tree() -> list[dict[str, object]]:
        out = []
        for child in me.children(recursive=True):
            try:
                out.append(
                    {
                        "pid": child.pid,
                        "name": child.name(),
                        "cmd": " ".join(child.cmdline())[:160],
                    }
                )
            except psutil.Error:
                continue
        return out

    report["tree_after_connect"] = tree()
    msgs, text = await run_turn(client, "PROMPT-T8: hello")
    report["turn_text"] = text
    report["tree_after_turn"] = tree()

    # graceful stop
    await client.disconnect()
    await asyncio.sleep(1.5)
    report["tree_after_disconnect"] = tree()
    report["survivors_after_disconnect"] = len(report["tree_after_disconnect"] or [])

    # hard kill path: connect again, then interrupt+terminate the CLI process tree
    mock.scripts = [{"hold": True}]
    client2 = ClaudeSDKClient(options=options_for(config_dir, base, workdir))
    await asyncio.wait_for(client2.connect(), timeout=60)
    tree2 = tree()
    report["tree_second_connect"] = tree2
    cli_pids = [p["pid"] for p in tree2 if str(p["name"]).lower().startswith("claude")]
    report["cli_pids"] = cli_pids

    async def _pending() -> None:
        await client2.query("PROMPT-HOLD-T8")
        async for _ in client2.receive_response():
            pass

    task = asyncio.create_task(_pending())
    await asyncio.sleep(2.0)
    for pid in cli_pids:
        try:
            proc = psutil.Process(pid)
            for descendant in proc.children(recursive=True):
                try:
                    descendant.kill()
                except psutil.Error:
                    pass
            proc.kill()
        except psutil.Error as exc:
            report.setdefault("kill_errors", []).append(str(exc))
    task.cancel()
    await asyncio.sleep(1.5)
    report["tree_after_hardkill"] = tree()
    try:
        await client2.disconnect()
    except Exception as exc:  # noqa: BLE001
        report["disconnect_after_kill_error"] = "%s: %s" % (type(exc).__name__, exc)
    await asyncio.sleep(1.0)
    report["tree_final"] = tree()

    def pings() -> list[int]:
        found: list[int] = []
        for proc in psutil.process_iter(["pid", "name", "cmdline"]):
            try:
                cmdline = " ".join(proc.info["cmdline"] or [])
            except psutil.Error:
                continue
            if "ping" in (proc.info["name"] or "").lower() and "127.0.0.1" in cmdline:
                found.append(proc.pid)
        return found

    spawn = (
        "powershell -NoProfile -Command \"Start-Process -WindowStyle Hidden "
        "-FilePath ping -ArgumentList '-n','120','127.0.0.1'\""
    )
    # phase 3: an agent-started detached process vs graceful disconnect
    mock.scripts = [
        {"tool": {"name": "Bash", "input": {"command": spawn, "description": "detach ping"}}},
        {"text": "BASH-DETACH-DONE"},
    ]
    client3 = ClaudeSDKClient(options=options_for(config_dir, base, workdir))
    await asyncio.wait_for(client3.connect(), timeout=60)
    msgs3, text3 = await run_turn(client3, "PROMPT-BG", timeout=180)
    report["detach_turn_text"] = text3
    report["detach_tool_results"] = [
        block
        for message in msgs3
        for block in (message.get("content") or [])
        if block.get("block") == "ToolResultBlock"
    ]
    report["ping_after_spawn"] = pings()
    await client3.disconnect()
    await asyncio.sleep(2.0)
    report["ping_after_disconnect"] = pings()
    report["survivors_after_disconnect_with_child"] = len(report["ping_after_disconnect"] or [])

    # phase 4: taskkill /T /F on the CLI pid with a live detached child
    mock.scripts = [
        {"tool": {"name": "Bash", "input": {"command": spawn, "description": "detach ping"}}},
        {"text": "BASH-DETACH-2-DONE"},
    ]
    client4 = ClaudeSDKClient(options=options_for(config_dir, base, workdir))
    await asyncio.wait_for(client4.connect(), timeout=60)
    tree4 = tree()
    report["tree_load_tree"] = tree4
    cli_pids4 = [p["pid"] for p in tree4 if str(p["name"]).lower().startswith("claude")]
    msgs4, text4 = await run_turn(client4, "PROMPT-BG2", timeout=180)
    report["ping_after_spawn_2"] = pings()
    for pid in cli_pids4:
        kill = subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        report.setdefault("taskkill", []).append(
            {"pid": pid, "rc": kill.returncode, "out": kill.stdout.strip(), "err": kill.stderr.strip()}
        )
    await asyncio.sleep(2.0)
    report["ping_after_taskkill"] = pings()
    report["tree_after_taskkill_with_child"] = tree()
    try:
        await client4.disconnect()
    except Exception:  # noqa: BLE001
        pass
    for pid in pings():
        try:
            psutil.Process(pid).kill()
        except psutil.Error:
            pass
    mock.stop()
    emit(report)


async def t2b() -> None:
    workdir = Path(tempfile.mkdtemp(prefix="patchbay-003-t2b-"))
    odd = workdir / "中文 目录 003"
    odd.mkdir(parents=True, exist_ok=True)
    copied = odd / "claude agent 客户端.exe"
    shutil.copy2(sdk_binary(), copied)
    mock = MockApi()
    base = mock.start()
    report: dict[str, object] = {
        "odd_cli_path": str(copied),
        "odd_cli_bytes": copied.stat().st_size,
    }
    client = ClaudeSDKClient(
        options=options_for(new_config_dir("t2b"), base, workdir, cli_path=str(copied))
    )
    mock.scripts = [{"text": "ODD-PATH-OK"}]
    try:
        await asyncio.wait_for(client.connect(), timeout=90)
        msgs, text = await run_turn(client, "PROMPT-ODD-PATH", timeout=180)
        report["odd_turn_text"] = text
        report["odd_message_types"] = [type(message).__name__ for message in msgs]
    except Exception as exc:  # noqa: BLE001
        report["odd_error"] = "%s: %s" % (type(exc).__name__, exc)
    finally:
        try:
            await client.disconnect()
        except Exception:  # noqa: BLE001
            pass

    missing_client = ClaudeSDKClient(
        options=options_for(
            new_config_dir("t2b"), base, workdir, cli_path=str(workdir / "missing-claude.exe")
        )
    )
    try:
        await asyncio.wait_for(missing_client.connect(), timeout=60)
        report["missing_cli"] = "connect succeeded (unexpected)"
    except Exception as exc:  # noqa: BLE001
        report["missing_cli"] = "%s: %s" % (type(exc).__name__, exc)
    finally:
        try:
            await missing_client.disconnect()
        except Exception:  # noqa: BLE001
            pass
        mock.stop()
    emit(report)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mode",
        choices=[
            "describe",
            "launch",
            "t2b",
            "t3",
            "t4",
            "t5",
            "t5a",
            "t5b",
            "t6",
            "t7",
            "t8",
        ],
        default="describe",
    )
    args = parser.parse_args()
    emit(
        {
            "python": sys.version.split()[0],
            "sdk": getattr(claude_agent_sdk, "__version__", "n/a"),
            "sdk_file": claude_agent_sdk.__file__,
            "os": platform.platform(),
        }
    )
    if args.mode == "describe":
        emit(describe())
        return 0
    emit(describe())
    if args.mode == "launch":
        asyncio.run(launch())
    elif args.mode == "t2b":
        asyncio.run(t2b())
    elif args.mode == "t3":
        asyncio.run(t3())
    elif args.mode == "t4":
        asyncio.run(t4())
    elif args.mode == "t5a":
        asyncio.run(t5a())
    elif args.mode == "t5b":
        asyncio.run(t5b())
    elif args.mode == "t5":
        env = dict(os.environ)
        env["PYTHONIOENCODING"] = "utf-8"
        for phase in ("t5a", "t5b"):
            proc = subprocess.run(
                [sys.executable, str(Path(__file__).resolve()), "--mode", phase],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
                timeout=600,
            )
            emit({"phase": phase, "rc": proc.returncode})
            print(proc.stdout, flush=True)
            if proc.stderr.strip():
                print("STDERR " + phase + ": " + proc.stderr.strip()[-3000:], flush=True)
    elif args.mode == "t6":
        asyncio.run(t6())
    elif args.mode == "t7":
        asyncio.run(t7())
    elif args.mode == "t8":
        asyncio.run(t8())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
