"""Test doubles shared by the environment variable tests."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.repositories.windows_env import RawEnvVar
from app.schemas.env import EnvScopeName


@dataclass
class FakeEnvSource:
    scopes: dict[EnvScopeName, list[RawEnvVar]] = field(default_factory=dict)
    supported: bool = True
    read_error: OSError | None = None
    editor_error: OSError | None = None
    editor_calls: int = 0

    def read(self, scope: EnvScopeName) -> list[RawEnvVar]:
        if self.read_error is not None:
            raise self.read_error
        return list(self.scopes.get(scope, []))

    def open_editor(self) -> None:
        self.editor_calls += 1
        if self.editor_error is not None:
            raise self.editor_error
