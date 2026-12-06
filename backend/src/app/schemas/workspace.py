"""Directory browsing models for the workspace picker."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class WorkspaceEntry(BaseModel):
    """One child directory or file of the browsed path."""

    model_config = ConfigDict(extra="forbid")

    name: str
    path: str
    kind: Literal["dir", "file"] = "dir"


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
