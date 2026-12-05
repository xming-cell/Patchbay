"""SQLite persistence for app-owned conversation history."""

from __future__ import annotations

import json
import shutil
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.errors import AppError

SCHEMA_VERSION = 1
HISTORY_NOT_FOUND = "history_not_found"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    title TEXT NOT NULL DEFAULT '',
    tool_id TEXT NOT NULL,
    profile_id TEXT NOT NULL,
    profile_snapshot_json TEXT NOT NULL,
    cwd TEXT NOT NULL,
    cli_session_id TEXT,
    cli_version TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active',
    archived_at TEXT,
    total_cost_usd REAL NOT NULL DEFAULT 0,
    usage_json TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_conversations_archived_updated
    ON conversations (archived_at, updated_at DESC);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    turn_index INTEGER NOT NULL,
    position INTEGER NOT NULL,
    kind TEXT NOT NULL,
    text TEXT,
    tool_name TEXT,
    tool_input_json TEXT,
    tool_result TEXT,
    tool_is_error INTEGER NOT NULL DEFAULT 0,
    tool_use_id TEXT
);
CREATE INDEX IF NOT EXISTS idx_messages_conversation
    ON messages (conversation_id, turn_index, position);
"""


def now() -> str:
    return datetime.now(UTC).isoformat()


class HistoryRepository:
    """One short-lived SQLite connection per operation."""

    def __init__(self, database: Path) -> None:
        self._database = database

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._database, timeout=5.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        return connection

    def initialize(self) -> None:
        self._database.parent.mkdir(parents=True, exist_ok=True)
        if self._database.exists():
            backup = self._database.with_name(self._database.name + ".bak")
            shutil.copy2(self._database, backup)
        connection = sqlite3.connect(self._database, timeout=5.0)
        try:
            check = connection.execute("PRAGMA integrity_check").fetchone()
            if check is None or str(check[0]).lower() != "ok":
                raise RuntimeError(f"integrity_check 未通过: {check[0] if check else 'unknown'}")
            version = int(connection.execute("PRAGMA user_version").fetchone()[0])
            if version > SCHEMA_VERSION:
                raise RuntimeError(f"history.db 版本过新: {version} > {SCHEMA_VERSION}")
            if version == 0:
                with connection:
                    connection.executescript(_SCHEMA)
                    connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
            elif version < SCHEMA_VERSION:
                raise RuntimeError(f"history.db 版本过旧且没有迁移路径: {version}")
            connection.execute("PRAGMA journal_mode = WAL")
            with connection:
                connection.execute(
                    "UPDATE conversations SET status = 'interrupted' WHERE status = 'active'"
                )
        except sqlite3.DatabaseError as exc:
            raise RuntimeError(f"history.db 无法读取: {exc}") from exc
        finally:
            connection.close()

    def insert_conversation(
        self,
        *,
        identifier: str,
        moment: str,
        tool_id: str,
        profile_id: str,
        snapshot_json: str,
        cwd: str,
        cli_version: str,
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO conversations (
                    id, created_at, updated_at, title, tool_id, profile_id,
                    profile_snapshot_json, cwd, cli_version, status
                ) VALUES (?, ?, ?, '', ?, ?, ?, ?, ?, 'active')
                """,
                (
                    identifier,
                    moment,
                    moment,
                    tool_id,
                    profile_id,
                    snapshot_json,
                    cwd,
                    cli_version,
                ),
            )

    def insert_user(
        self,
        *,
        history_id: str,
        turn_index: int,
        text: str,
        title: str,
        moment: str,
    ) -> None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT title FROM conversations WHERE id = ?", (history_id,)
            ).fetchone()
            if row is None:
                raise AppError(HISTORY_NOT_FOUND, f"历史对话不存在: {history_id}", 404)
            effective_title = row["title"] or title
            connection.execute(
                """
                INSERT INTO messages (conversation_id, turn_index, position, kind, text)
                VALUES (?, ?, 0, 'user', ?)
                """,
                (history_id, turn_index, text),
            )
            connection.execute(
                """
                UPDATE conversations
                SET title = ?, updated_at = ?, status = 'active'
                WHERE id = ?
                """,
                (effective_title, moment, history_id),
            )

    def usage_json(self, history_id: str) -> str:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT usage_json FROM conversations WHERE id = ?", (history_id,)
            ).fetchone()
            if row is None:
                raise AppError(HISTORY_NOT_FOUND, f"历史对话不存在: {history_id}", 404)
            return str(row["usage_json"] or "{}")

    def replace_turn(
        self,
        *,
        history_id: str,
        turn_index: int,
        messages: list[dict[str, Any]],
        total_cost_usd: float,
        usage_json: str,
        moment: str,
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                "DELETE FROM messages "
                "WHERE conversation_id = ? AND turn_index = ? AND kind != 'user'",
                (history_id, turn_index),
            )
            for position, message in enumerate(messages, start=1):
                connection.execute(
                    """
                    INSERT INTO messages (
                        conversation_id, turn_index, position, kind, text,
                        tool_name, tool_input_json, tool_result, tool_is_error, tool_use_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        history_id,
                        turn_index,
                        position,
                        message["kind"],
                        message["text"],
                        message["tool_name"],
                        message["tool_input_json"],
                        message["tool_result"],
                        1 if message["tool_is_error"] else 0,
                        message["tool_use_id"],
                    ),
                )
            connection.execute(
                """
                UPDATE conversations
                SET updated_at = ?, total_cost_usd = ?, usage_json = ?, status = 'active'
                WHERE id = ?
                """,
                (moment, total_cost_usd, usage_json, history_id),
            )

    def set_cli_session_id(self, history_id: str, cli_session_id: str) -> None:
        with self._connect() as connection:
            connection.execute(
                "UPDATE conversations SET cli_session_id = ? WHERE id = ?",
                (cli_session_id, history_id),
            )

    def set_status(self, history_id: str, status: str, moment: str) -> None:
        with self._connect() as connection:
            connection.execute(
                "UPDATE conversations SET status = ?, updated_at = ? WHERE id = ?",
                (status, moment, history_id),
            )

    def read_detail(self, history_id: str) -> tuple[sqlite3.Row, list[sqlite3.Row], int]:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM conversations WHERE id = ?", (history_id,)
            ).fetchone()
            if row is None:
                raise AppError(HISTORY_NOT_FOUND, f"历史对话不存在: {history_id}", 404)
            messages = connection.execute(
                """
                SELECT * FROM messages WHERE conversation_id = ?
                ORDER BY turn_index, position
                """,
                (history_id,),
            ).fetchall()
            turn_count = int(
                connection.execute(
                    "SELECT COALESCE(MAX(turn_index), 0) FROM messages WHERE conversation_id = ?",
                    (history_id,),
                ).fetchone()[0]
            )
            return row, messages, turn_count

    def list_rows(
        self, *, archived: bool, limit: int, offset: int
    ) -> tuple[list[sqlite3.Row], int]:
        clause = "archived_at IS NOT NULL" if archived else "archived_at IS NULL"
        with self._connect() as connection:
            rows = connection.execute(
                f"""
                SELECT c.*, (
                    SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id
                ) AS message_count
                FROM conversations c
                WHERE {clause}
                ORDER BY c.updated_at DESC, c.id DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()
            total = int(
                connection.execute(f"SELECT COUNT(*) FROM conversations WHERE {clause}").fetchone()[
                    0
                ]
            )
            return rows, total

    def set_archived(self, history_id: str, archived_at: str | None) -> None:
        with self._connect() as connection:
            cursor = connection.execute(
                "UPDATE conversations SET archived_at = ? WHERE id = ?",
                (archived_at, history_id),
            )
            if cursor.rowcount == 0:
                raise AppError(HISTORY_NOT_FOUND, f"历史对话不存在: {history_id}", 404)

    @staticmethod
    def dump_tool_input(tool_input: dict[str, Any] | None) -> str | None:
        if tool_input is None:
            return None
        return json.dumps(tool_input, ensure_ascii=False)
