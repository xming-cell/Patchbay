"""Persistence for the local config document.

Only this repository touches config.json. Writes are atomic and serialized with a
cross-process lock file so a crash or a concurrent request never leaves a
half-written document behind.
"""

from __future__ import annotations

import importlib
import json
import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import IO, TypeVar

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.core.errors import AppError
from app.core.paths import AppPaths, write_text_atomic
from app.schemas.profile import ProfileRecord

T = TypeVar("T")

CONFIG_VERSION = 1
CONFIG_CORRUPT = "config_corrupt"
CONFIG_WRITE_FAILED = "config_write_failed"


class ConfigDocument(BaseModel):
    """The on-disk document; malformed content is rejected instead of repaired."""

    model_config = ConfigDict(extra="forbid")

    version: int = CONFIG_VERSION
    profiles: list[ProfileRecord] = Field(default_factory=list)


def _lock(handle: IO[bytes], *, unlock: bool) -> None:
    if os.name == "nt":
        msvcrt = importlib.import_module("msvcrt")
        constants = msvcrt.__dict__
        handle.seek(0)
        constants["locking"](handle.fileno(), constants["LK_UNLCK" if unlock else "LK_LOCK"], 1)
    else:
        fcntl = importlib.import_module("fcntl")
        constants = fcntl.__dict__
        constants["flock"](handle.fileno(), constants["LOCK_UN" if unlock else "LOCK_EX"])


@contextmanager
def exclusive_lock(lock_path: Path) -> Iterator[None]:
    """Hold an OS level exclusive lock for the duration of the block."""

    lock_path.parent.mkdir(parents=True, exist_ok=True)
    handle = lock_path.open("a+b")
    try:
        _lock(handle, unlock=False)
        try:
            yield
        finally:
            _lock(handle, unlock=True)
    finally:
        handle.close()


class ConfigStore:
    """Load, replace and atomically update config.json."""

    def __init__(self, paths: AppPaths) -> None:
        self._paths = paths

    @property
    def path(self) -> Path:
        return self._paths.config_file

    def load(self) -> ConfigDocument:
        path = self.path
        if not path.exists():
            return ConfigDocument()
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError as error:
            raise AppError(
                CONFIG_CORRUPT,
                f"无法读取配置文件 {path}: {error.strerror or error}",
                status_code=500,
            ) from error
        if not raw.strip():
            raise AppError(CONFIG_CORRUPT, f"配置文件为空: {path}", status_code=500)
        try:
            payload = json.loads(raw)
            return ConfigDocument.model_validate(payload)
        except (json.JSONDecodeError, ValidationError) as error:
            raise AppError(
                CONFIG_CORRUPT,
                f"配置文件损坏,未做任何修改: {path}: {error}",
                status_code=500,
            ) from error

    def save(self, document: ConfigDocument) -> None:
        text = document.model_dump_json(indent=2) + "\n"
        try:
            write_text_atomic(self.path, text, mode=0o600)
        except OSError as error:
            raise AppError(
                CONFIG_WRITE_FAILED,
                f"无法写入配置文件 {self.path}: {error.strerror or error}",
                status_code=500,
            ) from error

    def mutate(self, apply: Callable[[ConfigDocument], T]) -> T:
        """Run a read-modify-write cycle under the file lock."""

        self._paths.ensure()
        lock_path = self.path.with_name(self.path.name + ".lock")
        with exclusive_lock(lock_path):
            document = self.load()
            result = apply(document)
            self.save(document)
        return result
