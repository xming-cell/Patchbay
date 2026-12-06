"""HTTP surface for the workspace picker (009)."""

from __future__ import annotations

from typing import Annotated, cast

from fastapi import APIRouter, Depends, Query, Request

from app.core.local_auth import require_local_token
from app.schemas.workspace import WorkspaceListing
from app.services.workspace_browser import WorkspaceBrowser

router = APIRouter(
    prefix="/api/workspaces",
    tags=["workspaces"],
    dependencies=[Depends(require_local_token)],
)


def get_workspace_browser(request: Request) -> WorkspaceBrowser:
    browser = getattr(request.app.state, "workspace_browser", None)
    if browser is None:
        raise RuntimeError("workspace browser 尚未初始化")
    return cast(WorkspaceBrowser, browser)


BrowserDep = Annotated[WorkspaceBrowser, Depends(get_workspace_browser)]


@router.get("", response_model=WorkspaceListing)
def list_workspace(
    browser: BrowserDep,
    path: str | None = Query(default=None),
    include_files: bool = Query(default=False),
) -> WorkspaceListing:
    return browser.list_directory(path, include_files=include_files)
