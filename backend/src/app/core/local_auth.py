"""Local-only authentication primitives.

The desktop app writes a random token into runtime.json (mode 0600) on startup;
every /api route except health requires it as a Bearer token. Static assets are
served without authentication because the server binds 127.0.0.1 only.
"""

from __future__ import annotations

import contextlib
import logging
import os
import secrets
import urllib.error
import urllib.request
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Header
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.errors import AppError
from app.core.paths import AppPaths, resolve_app_paths, write_text_atomic

LOGGER = logging.getLogger(__name__)

UNAUTHORIZED = "unauthorized"
DEFAULT_PORT = 17420
PORT_RANGE_START = 17420
PORT_RANGE_END = 17429


class RuntimeInfo(BaseModel):
    """The runtime.json document handed to the local frontend."""

    model_config = ConfigDict(extra="forbid")

    pid: int = Field(ge=1)
    port: int = Field(ge=1, le=65535)
    token: str = Field(min_length=1)
    started_at: datetime

    @field_validator("started_at")
    @classmethod
    def _check_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.tzinfo.utcoffset(value) is None:
            raise ValueError("started_at 必须带时区")
        return value


def new_runtime_info(port: int) -> RuntimeInfo:
    return RuntimeInfo(
        pid=os.getpid(),
        port=port,
        token=secrets.token_urlsafe(32),
        started_at=datetime.now(UTC),
    )


def write_runtime(paths: AppPaths, info: RuntimeInfo) -> None:
    paths.ensure()
    write_text_atomic(paths.runtime_file, info.model_dump_json(indent=2) + "\n", mode=0o600)


def read_runtime(paths: AppPaths) -> RuntimeInfo | None:
    """Tolerant read: a missing or unreadable runtime file simply yields None."""

    path = paths.runtime_file
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError:
        return None
    if not raw.strip():
        return None
    try:
        return RuntimeInfo.model_validate_json(raw)
    except ValueError:
        return None


def runtime_is_alive(info: RuntimeInfo, *, timeout: float = 0.5) -> bool:
    """True only when runtime.json's own port answers `/api/app/version`.

    A stale file (the process died) fails the connection; a different program
    that happens to hold the port fails the token check. Both read as "not ours".
    """

    request = urllib.request.Request(
        f"http://127.0.0.1:{info.port}/api/app/version",
        headers={"Authorization": f"Bearer {info.token}"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status == 200
    except (urllib.error.URLError, OSError, ValueError):
        return False


def clear_runtime(paths: AppPaths) -> None:
    with contextlib.suppress(OSError):
        paths.runtime_file.unlink(missing_ok=True)


def extract_bearer(header: str | None) -> str | None:
    if not header:
        return None
    parts = header.split()
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1]:
        return None
    return parts[1]


def check_bearer(header: str | None, expected: str | None) -> None:
    candidate = extract_bearer(header)
    if not expected or candidate is None or not secrets.compare_digest(candidate, expected):
        raise AppError(UNAUTHORIZED, "缺少或无效的本地访问令牌", status_code=401)


def require_local_token(authorization: Annotated[str | None, Header()] = None) -> None:
    info = read_runtime(resolve_app_paths())
    check_bearer(authorization, info.token if info is not None else None)
