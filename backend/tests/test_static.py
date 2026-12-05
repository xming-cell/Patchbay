"""Same-origin hosting: SPA fallback, cache headers, API precedence, traversal (T2)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import static as static_site
from app.main import create_app


def build_dist(root: Path) -> Path:
    dist = root / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>Patchbay</title>", encoding="utf-8")
    (dist / "assets" / "app-abc123.js").write_text("console.log('hi')", encoding="utf-8")
    (dist / "favicon.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'/>", encoding="utf-8")
    return dist


@pytest.fixture
def hosted(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[tuple[TestClient, Path]]:
    dist = build_dist(tmp_path)
    secret = tmp_path / "secret.txt"
    secret.write_text("do-not-serve", encoding="utf-8")
    monkeypatch.setattr(static_site, "resolve_dist_dir", lambda: dist)
    monkeypatch.setenv("PATCHBAY_HOME", str(tmp_path / "home"))
    with TestClient(create_app()) as client:
        yield client, dist


@pytest.mark.parametrize("path", ["/", "/ai", "/history", "/env", "/styleguide"])
def test_client_routes_serve_the_shell(hosted: tuple[TestClient, Path], path: str) -> None:
    response = hosted[0].get(path)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "Patchbay" in response.text
    assert response.headers["cache-control"] == "no-cache"


def test_hashed_assets_are_cached_forever(hosted: tuple[TestClient, Path]) -> None:
    response = hosted[0].get("/assets/app-abc123.js")

    assert response.status_code == 200
    assert "console.log" in response.text
    assert "immutable" in response.headers["cache-control"]
    assert "javascript" in response.headers["content-type"]


def test_root_files_are_served(hosted: tuple[TestClient, Path]) -> None:
    response = hosted[0].get("/favicon.svg")

    assert response.status_code == 200
    assert "svg" in response.headers["content-type"]


def test_api_routes_win_over_the_shell(hosted: tuple[TestClient, Path]) -> None:
    client, _dist = hosted

    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/api/profiles").status_code == 401

    missing = client.get("/api/nope")
    assert missing.status_code == 404
    assert missing.headers["content-type"].startswith("application/json")
    assert missing.json()["code"] == "not_found"
    assert "Patchbay" not in missing.text


def test_missing_asset_is_not_replaced_by_the_shell(hosted: tuple[TestClient, Path]) -> None:
    response = hosted[0].get("/assets/missing.js")

    assert response.status_code == 404
    assert "Patchbay" not in response.text


@pytest.mark.parametrize(
    "path",
    ["/assets/%2e%2e/secret.txt", "/%2e%2e/secret.txt", "/api/%2e%2e/secret.txt"],
)
def test_traversal_never_leaves_the_dist(hosted: tuple[TestClient, Path], path: str) -> None:
    response = hosted[0].get(path)

    assert response.status_code == 404
    assert "do-not-serve" not in response.text


def test_safe_file_refuses_to_escape(tmp_path: Path) -> None:
    dist = build_dist(tmp_path)
    (tmp_path / "secret.txt").write_text("do-not-serve", encoding="utf-8")

    assert static_site._safe_file(dist, "../secret.txt") is None
    assert static_site._safe_file(dist, "assets/../secret.txt") is None


def test_missing_dist_still_serves_the_api(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(static_site, "resolve_dist_dir", lambda: None)
    monkeypatch.setenv("PATCHBAY_HOME", str(tmp_path / "home"))

    with TestClient(create_app()) as client:
        assert client.get("/api/health").json() == {"status": "ok"}
        assert client.get("/").status_code == 404
        assert client.get("/ai").status_code == 404
        assert client.get("/api/nope").json()["code"] == "not_found"
