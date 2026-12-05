"""Serve the built frontend from the same origin as the API (ADR-030).

The packaging script drops `frontend/dist` next to the executable as
`frontend_dist`; development reads the repository copy. When the directory is
missing the API still starts, only the SPA routes return 404.

Rules that matter (T2):

* every non-API path falls back to `index.html` with `no-cache`;
* files under `assets/` are content-hashed and may be cached forever;
* `/api/*` is never answered with the SPA shell - an unknown API path must stay
  a JSON 404;
* `..`, encoded separators and absolute paths never escape the dist directory.
"""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from starlette.responses import Response

from app.core.errors import error_body
from app.core.version import bundled_root

LOGGER = logging.getLogger(__name__)

INDEX_FILE = "index.html"
BUNDLED_DIST_NAME = "frontend_dist"
ASSET_PREFIX = "assets/"
NO_CACHE = "no-cache"
IMMUTABLE = "public, max-age=31536000, immutable"
SHORT_CACHE = "public, max-age=3600"

# Client-side routes that must render the shell even though no file matches.
SPA_ROUTES = frozenset({"ai", "history", "env", "styleguide"})


def bundled_dist_dir() -> Path | None:
    root = bundled_root()
    if root is None:
        return None
    candidate = Path(root) / BUNDLED_DIST_NAME
    return candidate if (candidate / INDEX_FILE).is_file() else None


def development_dist_dir() -> Path:
    repo_root = Path(__file__).resolve().parents[3]
    return repo_root / "frontend" / "dist"


def resolve_dist_dir() -> Path | None:
    """Bundled dist first (packaged), then the repository build (development)."""
    for candidate in (bundled_dist_dir(), development_dist_dir()):
        if candidate is not None and (candidate / INDEX_FILE).is_file():
            return candidate
    return None


def _not_found(code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=404, content=error_body(code, message))


def _is_api_path(relative: str) -> bool:
    return relative == "api" or relative.startswith("api/")


def _has_traversal(relative: str) -> bool:
    return "\\" in relative or "\x00" in relative or ".." in relative.split("/")


def _safe_file(dist: Path, relative: str) -> Path | None:
    """Resolve a request path inside `dist`; None when it escapes or is absent."""
    if _has_traversal(relative):
        return None
    root = dist.resolve()
    try:
        candidate = (root / relative).resolve()
        candidate.relative_to(root)
    except (OSError, ValueError):
        return None
    return candidate if candidate.is_file() else None


def _spa_response(dist: Path | None, relative: str) -> Response:
    if _is_api_path(relative):
        return _not_found("not_found", "接口不存在")
    if _has_traversal(relative):
        return _not_found("not_found", "路径不合法")
    if dist is None:
        return _not_found("frontend_missing", "前端构建产物缺失, 请先执行前端构建")
    if relative.startswith(ASSET_PREFIX):
        target = _safe_file(dist, relative)
        if target is None:
            return _not_found("not_found", "静态资源不存在")
        return FileResponse(target, headers={"Cache-Control": IMMUTABLE})
    if relative and relative not in SPA_ROUTES:
        target = _safe_file(dist, relative)
        if target is not None:
            return FileResponse(target, headers={"Cache-Control": SHORT_CACHE})
    return FileResponse(
        dist / INDEX_FILE,
        media_type="text/html",
        headers={"Cache-Control": NO_CACHE},
    )


def install_spa(app: FastAPI, dist: Path | None) -> None:
    """Register the catch-all SPA route; must run after every API router."""
    if dist is None:
        LOGGER.info("frontend dist not found; serving the API only")
    else:
        LOGGER.info("serving frontend from %s", dist)

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa(full_path: str) -> Response:
        return _spa_response(dist, full_path.strip("/"))
