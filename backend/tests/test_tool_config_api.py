"""HTTP contract for the read-only tool-config viewer (card 019)."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.api.tool_config import get_tool_config_service
from app.core.errors import AppError
from app.core.local_auth import RuntimeInfo
from app.main import app
from app.schemas.chat import ChatSessionInfo, SessionState
from app.services.tool_config import ClaudeCodeAdapter, ToolConfigService

SOURCE_IDS = [
    "machine-settings",
    "machine-config",
    "project-settings",
    "cc-switch",
]

PROVIDERS_DDL = (
    "CREATE TABLE providers (id TEXT PRIMARY KEY, name TEXT, settings_config TEXT, app_type TEXT)"
)


@dataclass
class ApiClient:
    client: TestClient
    headers: dict[str, str]
    home: Path
    db_path: Path


class FakeChat:
    def __init__(self, sessions: list[ChatSessionInfo]) -> None:
        self._sessions = sessions

    def list_sessions(self) -> list[ChatSessionInfo]:
        return list(self._sessions)


class FakeHistory:
    def __init__(
        self,
        cwds: list[Path] | None = None,
        error: AppError | None = None,
    ) -> None:
        self._cwds = cwds or []
        self._error = error

    async def list(self, *, archived: bool, limit: int, offset: int) -> object:
        assert archived is False
        if self._error is not None:
            raise self._error
        items = [SimpleNamespace(cwd=str(cwd)) for cwd in self._cwds[:limit]]
        return SimpleNamespace(items=items, total=len(items))


def session(cwd: Path, state: SessionState = SessionState.OPEN) -> ChatSessionInfo:
    return ChatSessionInfo(
        session_id=f"session-{cwd.name}",
        profile_id="profile-1",
        cwd=str(cwd),
        state=state,
    )


def install_service(
    home: Path,
    *,
    chat: FakeChat | None = None,
    history: FakeHistory | None = None,
) -> None:
    service = ToolConfigService(
        chat_service=chat,
        history_service=history,
        adapters=[ClaudeCodeAdapter(home=home)],
    )
    app.dependency_overrides[get_tool_config_service] = lambda: service


@pytest.fixture()
def api(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[ApiClient]:
    monkeypatch.setenv("PATCHBAY_HOME", str(tmp_path))
    db_path = tmp_path / "cc-switch.db"
    monkeypatch.setenv("PATCHBAY_CC_SWITCH_DB", str(db_path))
    home = tmp_path / "home"
    home.mkdir()
    app.dependency_overrides.clear()
    install_service(home)
    with TestClient(app) as client:
        runtime = RuntimeInfo.model_validate_json(
            (tmp_path / "runtime.json").read_text(encoding="utf-8")
        )
        yield ApiClient(
            client=client,
            headers={"Authorization": f"Bearer {runtime.token}"},
            home=home,
            db_path=db_path,
        )
    app.dependency_overrides.clear()


def write_db(path: Path, rows: list[tuple[str, str, str, str]]) -> None:
    connection = sqlite3.connect(path)
    try:
        connection.execute(PROVIDERS_DDL)
        connection.executemany(
            "INSERT INTO providers (id, name, settings_config, app_type) VALUES (?, ?, ?, ?)",
            rows,
        )
        connection.commit()
    finally:
        connection.close()


def sources_of(body: dict[str, object]) -> list[dict[str, object]]:
    tools = body["tools"]
    assert isinstance(tools, list)
    assert len(tools) == 1
    sources = tools[0]["sources"]
    assert isinstance(sources, list)
    return sources


def by_id(body: dict[str, object]) -> dict[str, dict[str, object]]:
    return {str(source["id"]): source for source in sources_of(body)}


def test_requires_local_token(api: ApiClient) -> None:
    response = api.client.get("/api/tool-config")

    assert response.status_code == 401


def test_default_snapshot_has_four_missing_rows(api: ApiClient) -> None:
    response = api.client.get("/api/tool-config", headers=api.headers)

    assert response.status_code == 200
    body = response.json()
    assert body["generated_at"]
    assert body["cwd"] is None
    assert body["cwd_source"] == "none"
    sources = sources_of(body)
    assert [source["id"] for source in sources] == SOURCE_IDS
    assert [source["kind"] for source in sources] == [
        "machine",
        "machine",
        "project",
        "ccswitch",
    ]
    assert [source["state"] for source in sources] == ["missing"] * 4
    assert [source["readonly"] for source in sources] == [False, False, False, True]
    project = sources[2]
    assert project["path"] == ""
    assert project["note"] == "没有可用的工作目录: 先打开一个对话, 或打开一条历史会话"


def test_machine_file_is_parsed_and_masked(api: ApiClient) -> None:
    settings = api.home / ".claude" / "settings.json"
    settings.parent.mkdir(parents=True)
    settings.write_text(
        json.dumps(
            {
                "env": {"ANTHROPIC_AUTH_TOKEN": "token-secret", "FOO": "bar"},
                "machineID": "machine-1",
                "theme": "dark",
            }
        ),
        encoding="utf-8",
    )

    body = api.client.get("/api/tool-config", headers=api.headers).json()
    row = by_id(body)["machine-settings"]

    assert row["state"] == "parsed"
    assert row["fields_count"] == 3
    assert row["display_path"] == str(Path("~") / ".claude" / "settings.json")
    assert row["masked"] is True
    assert row["content"]["env"]["ANTHROPIC_AUTH_TOKEN"] == "••••"
    assert row["content"]["machineID"] == "••••"
    assert row["content"]["theme"] == "dark"
    assert row["content"]["env"]["FOO"] == "bar"
    assert row["raw_content"]["env"]["ANTHROPIC_AUTH_TOKEN"] == "token-secret"


def test_broken_json_only_breaks_its_own_row(api: ApiClient) -> None:
    settings = api.home / ".claude" / "settings.json"
    settings.parent.mkdir(parents=True)
    settings.write_text("{", encoding="utf-8")

    body = api.client.get("/api/tool-config", headers=api.headers).json()
    rows = by_id(body)

    assert rows["machine-settings"]["state"] == "error"
    assert rows["machine-settings"]["error"]
    assert rows["machine-settings"]["content"] is None
    assert rows["machine-config"]["state"] == "missing"
    assert rows["project-settings"]["state"] == "missing"


def test_project_row_follows_last_open_session(
    api: ApiClient,
    tmp_path: Path,
) -> None:
    project = tmp_path / "work"
    settings = project / ".claude" / "settings.json"
    settings.parent.mkdir(parents=True)
    settings.write_text('{"permissions": {"allow": ["Bash"]}}', encoding="utf-8")
    other = tmp_path / "old"
    chat = FakeChat([session(project), session(other, SessionState.IDLE)])
    install_service(api.home, chat=chat)

    body = api.client.get("/api/tool-config", headers=api.headers).json()
    row = by_id(body)["project-settings"]

    assert body["cwd"] == str(project)
    assert body["cwd_source"] == "current"
    assert row["state"] == "parsed"
    assert row["fields_count"] == 1
    assert row["note"] == f"跟随当前对话 cwd: {project}"


def test_project_row_falls_back_to_recent_history(
    api: ApiClient,
    tmp_path: Path,
) -> None:
    project = tmp_path / "recent"
    settings = project / ".claude" / "settings.json"
    settings.parent.mkdir(parents=True)
    settings.write_text("{}", encoding="utf-8")
    install_service(api.home, history=FakeHistory([project]))

    body = api.client.get("/api/tool-config", headers=api.headers).json()
    row = by_id(body)["project-settings"]

    assert body["cwd_source"] == "recent"
    assert body["cwd"] == str(project)
    assert row["state"] == "parsed"
    assert row["fields_count"] == 0
    assert row["content"] == {}
    assert row["note"] == f"最近会话: {project}"


def test_unavailable_history_degrades_to_none(api: ApiClient) -> None:
    install_service(
        api.home,
        history=FakeHistory(error=AppError("history_unavailable", "库坏了")),
    )

    body = api.client.get("/api/tool-config", headers=api.headers).json()

    assert body["cwd_source"] == "none"
    assert body["cwd"] is None
    assert by_id(body)["project-settings"]["state"] == "missing"


def test_cc_switch_row_counts_claude_providers(api: ApiClient) -> None:
    write_db(
        api.db_path,
        [
            ("1", "a", "{}", "claude"),
            ("2", "b", "{}", "claude"),
            ("3", "c", "{}", "codex"),
        ],
    )

    body = api.client.get("/api/tool-config", headers=api.headers).json()
    row = by_id(body)["cc-switch"]

    assert row["state"] == "parsed"
    assert row["readonly"] is True
    assert row["fields_count"] is None
    assert row["content"] is None
    assert row["note"] == "2 个 Claude provider"
    assert row["path"] == str(api.db_path)


def test_cc_switch_unsupported_schema_is_row_error(api: ApiClient) -> None:
    api.db_path.write_bytes(b"")

    response = api.client.get("/api/tool-config", headers=api.headers)

    assert response.status_code == 200
    rows = by_id(response.json())
    assert rows["cc-switch"]["state"] == "error"
    assert rows["cc-switch"]["error"]
    assert rows["machine-settings"]["state"] == "missing"


def test_large_preview_is_trimmed(api: ApiClient) -> None:
    settings = api.home / ".claude" / "settings.json"
    settings.parent.mkdir(parents=True)
    settings.write_text(
        json.dumps({"blob": "x" * 300_000, "theme": "dark"}),
        encoding="utf-8",
    )

    row = by_id(api.client.get("/api/tool-config", headers=api.headers).json())["machine-settings"]

    assert row["state"] == "parsed"
    assert row["truncated"] is True
    assert row["content"]["blob"].startswith("<已省略 ")
    assert row["content"]["theme"] == "dark"
    assert len(json.dumps(row["content"], ensure_ascii=False)) < 300_000


def test_oversized_file_reports_bytes(api: ApiClient) -> None:
    config = api.home / ".claude.json"
    config.write_bytes(b"{}")
    with config.open("r+b") as handle:
        handle.truncate(9 * 1024 * 1024)

    row = by_id(api.client.get("/api/tool-config", headers=api.headers).json())["machine-config"]

    assert row["state"] == "error"
    assert "9437184" in row["error"]
    assert "8 MiB" in row["error"]
    assert row["size_bytes"] == 9 * 1024 * 1024


def test_top_level_array_is_counted(api: ApiClient) -> None:
    config = api.home / ".claude.json"
    config.write_text("[1, 2, 3]", encoding="utf-8")

    row = by_id(api.client.get("/api/tool-config", headers=api.headers).json())["machine-config"]

    assert row["state"] == "parsed"
    assert row["fields_count"] == 3
    assert row["content"] == [1, 2, 3]
    assert row["masked"] is False
    assert row["raw_content"] is None


def test_repeated_calls_keep_source_order(api: ApiClient) -> None:
    first = api.client.get("/api/tool-config", headers=api.headers).json()
    second = api.client.get("/api/tool-config", headers=api.headers).json()

    assert [source["id"] for source in sources_of(first)] == [
        source["id"] for source in sources_of(second)
    ]
    assert [source["state"] for source in sources_of(first)] == [
        source["state"] for source in sources_of(second)
    ]
