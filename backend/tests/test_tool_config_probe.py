"""Read-only probes behind the tool-config viewer (card 019)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from app.repositories.tool_config_probe import count_providers, read_json_file
from app.schemas.tool_config import ToolConfigSourceState


def test_missing_file_is_missing_state(tmp_path: Path) -> None:
    read = read_json_file(tmp_path / "absent.json")

    assert read.state is ToolConfigSourceState.MISSING
    assert read.content is None
    assert read.error is None
    assert read.size_bytes is None


def test_parsed_file_keeps_content_and_size(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text('{"theme": "dark"}', encoding="utf-8")

    read = read_json_file(path)

    assert read.state is ToolConfigSourceState.PARSED
    assert read.content == {"theme": "dark"}
    assert read.size_bytes == path.stat().st_size
    assert read.error is None


def test_utf8_bom_is_accepted(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_bytes(b"\xef\xbb\xbf" + b'{"a": 1}')

    read = read_json_file(path)

    assert read.state is ToolConfigSourceState.PARSED
    assert read.content == {"a": 1}


def test_invalid_json_reports_position(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text('{"a": }', encoding="utf-8")

    read = read_json_file(path)

    assert read.state is ToolConfigSourceState.ERROR
    assert read.error is not None
    assert "第 1 行" in read.error
    assert read.content is None


def test_directory_is_an_error(tmp_path: Path) -> None:
    read = read_json_file(tmp_path)

    assert read.state is ToolConfigSourceState.ERROR
    assert read.error == "不是文件"


def test_file_over_limit_is_rejected_with_size(tmp_path: Path) -> None:
    path = tmp_path / "huge.json"
    path.write_text("{}", encoding="utf-8")
    with path.open("r+b") as handle:
        handle.truncate(4096)

    read = read_json_file(path, max_bytes=1024)

    assert read.state is ToolConfigSourceState.ERROR
    assert read.error is not None
    assert "4096" in read.error
    assert "读取上限" in read.error


def test_count_providers_filters_by_app_type(tmp_path: Path) -> None:
    path = tmp_path / "cc-switch.db"
    connection = sqlite3.connect(path)
    try:
        connection.execute(
            "CREATE TABLE providers (id TEXT PRIMARY KEY, name TEXT, "
            "settings_config TEXT, app_type TEXT)"
        )
        connection.executemany(
            "INSERT INTO providers (id, name, settings_config, app_type) VALUES (?, ?, ?, ?)",
            [
                ("1", "a", "{}", "claude"),
                ("2", "b", "{}", "claude"),
                ("3", "c", "{}", "codex"),
            ],
        )
        connection.commit()
    finally:
        connection.close()

    assert count_providers(path) == 2


def test_count_providers_missing_db_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        count_providers(tmp_path / "absent.db")


def test_count_providers_unsupported_schema_raises(tmp_path: Path) -> None:
    path = tmp_path / "cc-switch.db"
    path.write_bytes(b"")

    with pytest.raises(sqlite3.Error):
        count_providers(path)
