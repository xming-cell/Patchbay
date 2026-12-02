"""runtime.json lifecycle and bearer-token enforcement."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.core.errors import AppError, install_error_handlers
from app.core.local_auth import (
    RuntimeInfo,
    check_bearer,
    clear_runtime,
    extract_bearer,
    new_runtime_info,
    read_runtime,
    require_local_token,
    write_runtime,
)
from app.core.paths import AppPaths, resolve_app_paths


def _paths(tmp_path: Path) -> AppPaths:
    return AppPaths(tmp_path / "patchbay")


def test_extract_bearer_accepts_well_formed_headers() -> None:
    assert extract_bearer("Bearer abc") == "abc"
    assert extract_bearer("bearer   abc") == "abc"


def test_extract_bearer_rejects_malformed_headers() -> None:
    assert extract_bearer(None) is None
    assert extract_bearer("") is None
    assert extract_bearer("abc") is None
    assert extract_bearer("Bearer") is None
    assert extract_bearer("Bearer a b") is None
    assert extract_bearer("Basic abc") is None


def test_check_bearer_accepts_matching_token() -> None:
    check_bearer("Bearer abc", "abc")


def test_check_bearer_rejects_missing_wrong_or_unknown_token() -> None:
    for header, expected in (
        (None, "abc"),
        ("Bearer", "abc"),
        ("Bearer nope", "abc"),
        ("Bearer abc", None),
    ):
        with pytest.raises(AppError) as captured:
            check_bearer(header, expected)
        assert captured.value.code == "unauthorized"
        assert captured.value.status_code == 401


def test_runtime_roundtrip_and_clear(tmp_path: Path) -> None:
    paths = _paths(tmp_path)
    info = new_runtime_info(17420)
    assert info.pid == os.getpid()
    assert info.token
    write_runtime(paths, info)
    loaded = read_runtime(paths)
    assert loaded is not None
    assert loaded.token == info.token
    assert loaded.port == 17420
    if os.name != "nt":
        assert paths.runtime_file.stat().st_mode & 0o777 == 0o600
    clear_runtime(paths)
    assert read_runtime(paths) is None
    clear_runtime(paths)


def test_runtime_read_is_tolerant(tmp_path: Path) -> None:
    paths = _paths(tmp_path)
    paths.ensure()
    assert read_runtime(paths) is None
    paths.runtime_file.write_text("", encoding="utf-8")
    assert read_runtime(paths) is None
    paths.runtime_file.write_text("{broken", encoding="utf-8")
    assert read_runtime(paths) is None
    paths.runtime_file.write_text(json.dumps({"pid": 0}), encoding="utf-8")
    assert read_runtime(paths) is None


def test_runtime_info_requires_timezone() -> None:
    with pytest.raises(ValueError):
        RuntimeInfo.model_validate(
            {"pid": 1, "port": 17420, "token": "x", "started_at": "2026-01-01T00:00:00"}
        )


def test_require_local_token_dependency(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATCHBAY_HOME", str(tmp_path))
    app = FastAPI()
    install_error_handlers(app)

    @app.get("/api/protected")
    async def protected(_token: None = Depends(require_local_token)) -> dict[str, bool]:
        return {"ok": True}

    client = TestClient(app)
    response = client.get("/api/protected")
    assert response.status_code == 401
    assert response.json() == {"code": "unauthorized", "message": "缺少或无效的本地访问令牌"}

    paths = resolve_app_paths()
    info = new_runtime_info(17420)
    write_runtime(paths, info)
    try:
        assert client.get("/api/protected").status_code == 401
        assert (
            client.get("/api/protected", headers={"Authorization": "Bearer wrong"}).status_code
            == 401
        )
        authorized = client.get("/api/protected", headers={"Authorization": f"Bearer {info.token}"})
        assert authorized.status_code == 200
        assert authorized.json() == {"ok": True}
    finally:
        clear_runtime(paths)
