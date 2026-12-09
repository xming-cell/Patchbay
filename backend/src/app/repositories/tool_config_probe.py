"""Read-only filesystem probes behind the tool-configuration viewer (card 019).

Nothing here writes: JSON files are opened for reading only, and the CC Switch
database is opened through a "mode=ro" URI so a viewer can never lock or
mutate it.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from pydantic import JsonValue

from app.schemas.tool_config import ToolConfigSourceState

MAX_FILE_BYTES = 8 * 1024 * 1024


@dataclass(frozen=True)
class JsonSourceRead:
    """Result of reading one JSON config file."""

    state: ToolConfigSourceState
    content: JsonValue | None = None
    error: str | None = None
    size_bytes: int | None = None


def read_json_file(path: Path, *, max_bytes: int = MAX_FILE_BYTES) -> JsonSourceRead:
    """Read the file at path as JSON without ever writing to it."""

    try:
        stat = path.stat()
    except FileNotFoundError:
        return JsonSourceRead(state=ToolConfigSourceState.MISSING)
    except OSError as error:
        return JsonSourceRead(state=ToolConfigSourceState.ERROR, error=str(error))
    if not path.is_file():
        return JsonSourceRead(
            state=ToolConfigSourceState.ERROR,
            error="不是文件",
            size_bytes=stat.st_size,
        )
    if stat.st_size > max_bytes:
        limit_mib = max_bytes // (1024 * 1024)
        return JsonSourceRead(
            state=ToolConfigSourceState.ERROR,
            error=f"文件 {stat.st_size} 字节, 超过 {limit_mib} MiB 读取上限",
            size_bytes=stat.st_size,
        )
    try:
        raw = path.read_bytes()
    except OSError as error:
        return JsonSourceRead(
            state=ToolConfigSourceState.ERROR,
            error=str(error),
            size_bytes=stat.st_size,
        )
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        return JsonSourceRead(
            state=ToolConfigSourceState.ERROR,
            error=f"不是 UTF-8 文本: {error}",
            size_bytes=stat.st_size,
        )
    try:
        content = json.loads(text)
    except json.JSONDecodeError as error:
        return JsonSourceRead(
            state=ToolConfigSourceState.ERROR,
            error=f"{error.msg} (第 {error.lineno} 行第 {error.colno} 列)",
            size_bytes=stat.st_size,
        )
    return JsonSourceRead(
        state=ToolConfigSourceState.PARSED,
        content=content,
        size_bytes=stat.st_size,
    )


def count_providers(db_path: Path, *, app_type: str = "claude") -> int:
    """Count providers of one app type through a read-only connection."""

    if not db_path.exists():
        raise FileNotFoundError(str(db_path))
    connection = sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True, timeout=5)
    try:
        row = connection.execute(
            "SELECT count(*) FROM providers WHERE app_type = ?",
            (app_type,),
        ).fetchone()
    finally:
        connection.close()
    return int(row[0]) if row is not None else 0
