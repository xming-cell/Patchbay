"""SQLite history repository: schema, backup, corruption and row operations."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from app.core.errors import AppError
from app.repositories.history import SCHEMA_VERSION, HistoryRepository, now
from app.schemas.history import HistoryProfileSnapshot


def _database(tmp_path: Path) -> Path:
    return tmp_path / "history" / "history.db"


def _insert(repository: HistoryRepository, identifier: str = "hist-1") -> None:
    repository.insert_conversation(
        identifier=identifier,
        moment=now(),
        tool_id="claude",
        profile_id="p1",
        snapshot_json=HistoryProfileSnapshot(
            name="测试 Profile", base_url="https://api.example.com", model="claude-test"
        ).model_dump_json(),
        cwd="C:/work",
        cli_version="2.1.332",
    )


def test_initialize_creates_schema_and_backs_up_next_start(tmp_path: Path) -> None:
    database = _database(tmp_path)
    repository = HistoryRepository(database)
    repository.initialize()

    with sqlite3.connect(database) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
    assert {"conversations", "messages"} <= tables

    repository.initialize()
    backup = database.with_name("history.db.bak")
    assert backup.exists()
    assert backup.stat().st_size == database.stat().st_size


def test_corrupt_database_is_refused_and_left_untouched(tmp_path: Path) -> None:
    database = _database(tmp_path)
    database.parent.mkdir(parents=True)
    database.write_bytes(b"this is not sqlite")
    before = database.read_bytes()

    with pytest.raises(RuntimeError):
        HistoryRepository(database).initialize()

    assert database.read_bytes() == before


def test_newer_schema_is_refused_and_left_untouched(tmp_path: Path) -> None:
    database = _database(tmp_path)
    database.parent.mkdir(parents=True)
    with sqlite3.connect(database) as connection:
        connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
    before = database.read_bytes()

    with pytest.raises(RuntimeError, match="版本过新"):
        HistoryRepository(database).initialize()

    assert database.read_bytes() == before


def test_user_title_is_taken_from_the_first_message_only(tmp_path: Path) -> None:
    database = _database(tmp_path)
    repository = HistoryRepository(database)
    repository.initialize()
    _insert(repository)

    repository.insert_user(
        history_id="hist-1",
        turn_index=1,
        text="  first   question ",
        title="first question",
        moment=now(),
    )
    repository.insert_user(
        history_id="hist-1", turn_index=2, text="second", title="second", moment=now()
    )

    row, messages, turn_count = repository.read_detail("hist-1")
    assert row["title"] == "first question"
    assert [item["text"] for item in messages] == ["  first   question ", "second"]
    assert turn_count == 2


def test_missing_conversation_raises_not_found(tmp_path: Path) -> None:
    repository = HistoryRepository(_database(tmp_path))
    repository.initialize()

    with pytest.raises(AppError) as captured:
        repository.insert_user(
            history_id="missing", turn_index=1, text="x", title="x", moment=now()
        )
    assert captured.value.code == "history_not_found"

    with pytest.raises(AppError) as captured:
        repository.set_archived("missing", now())
    assert captured.value.code == "history_not_found"


def test_archive_is_idempotent(tmp_path: Path) -> None:
    repository = HistoryRepository(_database(tmp_path))
    repository.initialize()
    _insert(repository)

    repository.set_archived("hist-1", now())
    repository.set_archived("hist-1", now())
    row, _, _ = repository.read_detail("hist-1")
    assert row["archived_at"] is not None

    repository.set_archived("hist-1", None)
    repository.set_archived("hist-1", None)
    row, _, _ = repository.read_detail("hist-1")
    assert row["archived_at"] is None
