"""App lifecycle endpoints: version and shutdown (T4/T5)."""

from __future__ import annotations

import tomllib
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.local_auth import read_runtime
from app.core.paths import AppPaths, resolve_app_paths
from app.core.version import __version__
from app.main import create_app


def project_version() -> str:
    pyproject = Path(__file__).resolve().parents[1] / "pyproject.toml"
    with pyproject.open("rb") as handle:
        data = tomllib.load(handle)
    return str(data["project"]["version"])


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def running(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[TestClient, AppPaths]]:
    monkeypatch.setenv("PATCHBAY_HOME", str(tmp_path / "home"))
    paths = resolve_app_paths()
    with TestClient(create_app()) as client:
        yield client, paths


def runtime_token(paths: AppPaths) -> str:
    info = read_runtime(paths)
    assert info is not None
    return info.token


def test_release_version_is_single_sourced() -> None:
    assert project_version() == __version__


def test_version_requires_the_local_token(running: tuple[TestClient, AppPaths]) -> None:
    client, _paths = running

    assert client.get("/api/app/version").status_code == 401
    assert client.get("/api/app/version", headers=bearer("wrong")).status_code == 401


def test_version_reports_the_build_shape(running: tuple[TestClient, AppPaths]) -> None:
    client, paths = running

    response = client.get("/api/app/version", headers=bearer(runtime_token(paths)))

    assert response.status_code == 200
    assert response.json() == {"version": project_version(), "packaged": False}


def test_shutdown_requires_the_local_token(running: tuple[TestClient, AppPaths]) -> None:
    client, _paths = running

    assert client.post("/api/app/shutdown").status_code == 401


def test_shutdown_is_idempotent(running: tuple[TestClient, AppPaths]) -> None:
    client, paths = running

    first = client.post("/api/app/shutdown", headers=bearer(runtime_token(paths)))
    second = client.post("/api/app/shutdown", headers=bearer(runtime_token(paths)))

    assert first.status_code == 200
    assert first.json() == {"status": "shutting_down"}
    assert second.status_code == 200
    assert client.app.state.shutdown_event.is_set()


def test_clean_exit_removes_runtime_json(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATCHBAY_HOME", str(tmp_path / "home"))
    paths = resolve_app_paths()

    with TestClient(create_app()) as client:
        assert paths.runtime_file.is_file()
        client.post("/api/app/shutdown", headers=bearer(runtime_token(paths)))

    assert not paths.runtime_file.exists()
