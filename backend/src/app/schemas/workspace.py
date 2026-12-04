"""Directory browsing models for the workspace picker."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class WorkspaceEntry(BaseModel):
    """One child directory of the browsed path."""

    model_config = ConfigDict(extra="forbid")

    name: str
    path: str


class WorkspaceShortcut(BaseModel):
    """A jump target shown above the directory list."""

    model_config = ConfigDict(extra="forbid")

    name: str
    path: str


class WorkspaceListing(BaseModel):
    """One directory page returned by GET /api/workspaces."""

    model_config = ConfigDict(extra="forbid")

    path: str
    parent: str | None
    entries: list[WorkspaceEntry]
    shortcuts: list[WorkspaceShortcut]
