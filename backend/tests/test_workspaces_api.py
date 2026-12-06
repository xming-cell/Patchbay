"""Workspace browser API: listing, traversal, validation and permissions."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.local_auth import RuntimeInfo
from app.main import app
from app.services.workspace_browser import WorkspaceBrowser


@dataclass
class WorkspaceApi:
    client: TestClient
    headers: dict[str, str]
    home: Path

    def listing(self, path: str | None = None, *, include_files: bool = False) -> httpx.Response:
        params: dict[str, str | bool] = {} if path is None else {"path": path}
        if include_files:
            params["include_files"] = "true"
        return self.client.get("/api/workspaces", params=params, headers=self.headers)


@pytest.fixture()
def workspace_api(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[WorkspaceApi]:
    monkeypatch.setenv("PATCHBAY_HOME", str(tmp_path))
    home = tmp_path / "home"
    home.mkdir()
    app.dependency_overrides.clear()
    with TestClient(app) as client:
        runtime = RuntimeInfo.model_validate_json(
            (tmp_path / "runtime.json").read_text(encoding="utf-8")
        )
        client.app.state.workspace_browser = WorkspaceBrowser(home=home)
        yield WorkspaceApi(
            client=client,
            headers={"Authorization": f"Bearer {runtime.token}"},
            home=home,
        )
    app.dependency_overrides.clear()


def _names(response: httpx.Response) -> list[str]:
    return [entry["name"] for entry in response.json()["entries"]]


def test_workspace_requires_local_token(workspace_api: WorkspaceApi) -> None:
    response = workspace_api.client.get("/api/workspaces")
    assert response.status_code == 401
    assert response.json()["code"] == "unauthorized"


def test_default_listing_uses_home_and_only_lists_directories(
    workspace_api: WorkspaceApi,
) -> None:
    home = workspace_api.home
    (home / "Beta").mkdir()
    (home / "alpha").mkdir()
    (home / "中文 目录").mkdir()
    (home / "notes.txt").write_text("not a directory", encoding="utf-8")

    response = workspace_api.listing()
    assert response.status_code == 200
    body = response.json()
    assert body["path"] == str(home.resolve())
    assert body["parent"] == str(home.resolve().parent)
    assert _names(response) == ["alpha", "Beta", "中文 目录"]
    assert all(entry["path"].startswith(str(home.resolve())) for entry in body["entries"])

    shortcuts = {shortcut["path"] for shortcut in body["shortcuts"]}
    assert str(home.resolve()) in shortcuts
    assert any(shortcut["path"] == str(Path(home.anchor)) for shortcut in body["shortcuts"])


def test_include_files_appends_files_after_directories(workspace_api: WorkspaceApi) -> None:
    home = workspace_api.home
    (home / "alpha").mkdir()
    (home / "zeta").mkdir()
    (home / "notes.txt").write_text("not a directory", encoding="utf-8")
    (home / "README.md").write_text("readme", encoding="utf-8")

    response = workspace_api.listing(include_files=True)
    assert response.status_code == 200
    entries = [(entry["name"], entry["kind"]) for entry in response.json()["entries"]]
    assert entries == [
        ("alpha", "dir"),
        ("zeta", "dir"),
        ("notes.txt", "file"),
        ("README.md", "file"),
    ]
    paths = [entry["path"] for entry in response.json()["entries"]]
    assert all(path.startswith(str(home.resolve())) for path in paths)


def test_files_stay_hidden_without_include_files(workspace_api: WorkspaceApi) -> None:
    home = workspace_api.home
    (home / "alpha").mkdir()
    (home / "notes.txt").write_text("not a directory", encoding="utf-8")

    body = workspace_api.listing().json()
    assert [(entry["name"], entry["kind"]) for entry in body["entries"]] == [("alpha", "dir")]


def test_nested_directory_reports_its_parent(workspace_api: WorkspaceApi) -> None:
    nested = workspace_api.home / "alpha" / "deep"
    nested.mkdir(parents=True)

    response = workspace_api.listing(str(nested))
    assert response.status_code == 200
    body = response.json()
    assert body["path"] == str(nested.resolve())
    assert body["parent"] == str(nested.resolve().parent)
    assert body["entries"] == []


def test_tilde_paths_resolve_against_the_injected_home(workspace_api: WorkspaceApi) -> None:
    child = workspace_api.home / "alpha"
    child.mkdir()

    root = workspace_api.listing("~")
    assert root.status_code == 200
    assert root.json()["path"] == str(workspace_api.home.resolve())

    nested = workspace_api.listing("~/alpha")
    assert nested.status_code == 200
    assert nested.json()["path"] == str(child.resolve())


def test_file_system_root_has_no_parent(workspace_api: WorkspaceApi) -> None:
    root = Path(workspace_api.home.anchor)
    response = workspace_api.listing(str(root))
    assert response.status_code == 200
    assert response.json()["path"] == str(root.resolve())
    assert response.json()["parent"] is None


@pytest.mark.parametrize("path", ["relative/path", "./also-relative", "{home}/notes.txt"])
def test_invalid_paths_are_rejected(workspace_api: WorkspaceApi, path: str) -> None:
    (workspace_api.home / "notes.txt").write_text("file", encoding="utf-8")
    response = workspace_api.listing(path.replace("{home}", str(workspace_api.home)))
    assert response.status_code == 400
    assert response.json()["code"] == "workspace_path_invalid"


def test_missing_path_is_rejected(workspace_api: WorkspaceApi) -> None:
    response = workspace_api.listing(str(workspace_api.home / "missing"))
    assert response.status_code == 400
    assert response.json()["code"] == "workspace_path_invalid"


def test_unreadable_directory_returns_403(
    workspace_api: WorkspaceApi, monkeypatch: pytest.MonkeyPatch
) -> None:
    blocked = workspace_api.home / "blocked"
    blocked.mkdir()
    original = Path.iterdir

    def deny(self: Path) -> Iterator[Path]:
        if self == blocked:
            raise PermissionError("denied")
        return original(self)

    monkeypatch.setattr(Path, "iterdir", deny)
    response = workspace_api.listing(str(blocked))
    assert response.status_code == 403
    assert response.json()["code"] == "workspace_access_denied"
