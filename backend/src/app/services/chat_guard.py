"""Write protection for the files Claude must never rewrite.

Three layers share one policy (ADR-020): a PreToolUse hook, generated
`disallowed_tools` rules, and the per-session working directory. This is a
mistake guard, not a security boundary: Bash heuristics are best effort and
symlinks are resolved only as far as the filesystem allows.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from claude_agent_sdk import (
    HookContext,
    HookInput,
    HookJSONOutput,
    HookMatcher,
    PreToolUseHookSpecificOutput,
)
from claude_agent_sdk.types import SyncHookJSONOutput

from app.core.paths import AppPaths

WRITE_TOOLS = frozenset({"Write", "Edit", "MultiEdit", "NotebookEdit"})

_SETX = re.compile(r"(?<![\w.-])setx(?:\.exe)?(?=\s|$)", re.IGNORECASE)
_REG_WRITE = re.compile(r"(?<![\w.-])reg(?:\.exe)?\s+(?:add|delete)\b", re.IGNORECASE)
_ENV_PS = (
    "[environment]::setenvironmentvariable",
    "set-itemproperty",
    "new-itemproperty",
    "remove-itemproperty",
)


def _resolved(path: Path, base: Path) -> Path:
    candidate = path.expanduser()
    if not candidate.is_absolute():
        candidate = base / candidate
    try:
        return candidate.resolve(strict=False)
    except OSError:
        return Path(os.path.abspath(str(candidate)))


def _key(path: Path) -> str:
    return os.path.normcase(os.path.normpath(str(path)))


@dataclass(frozen=True)
class GuardPolicy:
    """Immutable set of paths and rules for one chat session."""

    cwd: Path
    protected_dirs: tuple[Path, ...]
    protected_files: tuple[Path, ...]
    disallowed_tools: tuple[str, ...]
    _markers: tuple[str, ...]

    @classmethod
    def from_paths(
        cls,
        paths: AppPaths,
        *,
        cwd: Path,
        cc_switch_db: str | None = None,
        home: Path | None = None,
    ) -> GuardPolicy:
        home_dir = (home if home is not None else Path.home()).expanduser()
        directories = [
            _resolved(home_dir / ".claude", cwd),
            _resolved(paths.root, cwd),
        ]
        files = [_resolved(home_dir / ".claude.json", cwd)]
        if cc_switch_db:
            database = _resolved(Path(cc_switch_db), cwd)
            files.append(database)
            files.append(Path(f"{database}-wal"))
            files.append(Path(f"{database}-shm"))

        unique_dirs = tuple(dict.fromkeys(directories))
        unique_files = tuple(dict.fromkeys(files))
        rules: list[str] = []
        for directory in unique_dirs:
            rules.append(f"Edit({directory.as_posix()}/**)")
        for file in unique_files:
            rules.append(f"Edit({file.as_posix()})")

        markers: set[str] = set()
        for protected in (*unique_dirs, *unique_files):
            markers.add(os.path.normcase(str(protected)))
            markers.add(os.path.normcase(protected.as_posix()))
            try:
                relative = protected.relative_to(home_dir)
            except ValueError:
                continue
            posix = relative.as_posix()
            windows = str(relative)
            markers.add(f"~/{posix}")
            markers.add(f"~\\{windows}")
            markers.add(f"$home/{posix}")
            markers.add(f"%userprofile%\\{windows}")
            markers.add(f"$env:userprofile\\{windows}")

        normalized_markers = tuple(
            marker.casefold() for marker in sorted(markers, key=len, reverse=True) if marker
        )
        return cls(
            cwd=cwd,
            protected_dirs=unique_dirs,
            protected_files=unique_files,
            disallowed_tools=tuple(dict.fromkeys(rules)),
            _markers=normalized_markers,
        )

    def is_protected(self, path: str | Path) -> bool:
        candidate = _resolved(Path(path), self.cwd)
        candidate_key = _key(candidate)
        for directory in self.protected_dirs:
            directory_key = _key(directory)
            if candidate_key == directory_key or candidate_key.startswith(
                directory_key.rstrip(os.sep) + os.sep
            ):
                return True
        return any(candidate_key == _key(file) for file in self.protected_files)

    def decide(self, tool_name: str, tool_input: Mapping[str, object]) -> str | None:
        """Return a denial reason, or None when the call may proceed."""

        if tool_name in WRITE_TOOLS:
            raw = tool_input.get("file_path") or tool_input.get("notebook_path")
            if not isinstance(raw, str) or not raw.strip():
                return None
            if self.is_protected(raw):
                return f"Patchbay 保护路径: 禁止 {tool_name} 改写 {raw}"
            return None
        if tool_name == "Bash":
            command = tool_input.get("command")
            if isinstance(command, str) and self.bash_is_denied(command):
                return "Patchbay 保护路径或全局环境写入命令被拒绝"
        return None

    def bash_is_denied(self, command: str) -> bool:
        folded = command.casefold()
        if _SETX.search(command) or _REG_WRITE.search(command):
            return True
        if _ENV_PS[0] in folded:
            return True
        if "environment" in folded and any(verb in folded for verb in _ENV_PS[1:]):
            return True
        return any(marker in folded for marker in self._markers)


def build_hook_matcher(policy: GuardPolicy) -> HookMatcher:
    """Build the PreToolUse matcher; blocking on callback failure is intentional."""

    async def pre_tool_use(
        input_data: HookInput,
        _tool_use_id: str | None,
        _context: HookContext,
    ) -> HookJSONOutput:
        payload = cast("Mapping[str, object]", input_data)
        tool_name = str(payload.get("tool_name") or "")
        raw_input = payload.get("tool_input")
        tool_input = (
            cast("Mapping[str, object]", raw_input) if isinstance(raw_input, Mapping) else {}
        )
        reason = policy.decide(tool_name, tool_input)
        if reason is None:
            return SyncHookJSONOutput()
        return SyncHookJSONOutput(
            hookSpecificOutput=PreToolUseHookSpecificOutput(
                hookEventName="PreToolUse",
                permissionDecision="deny",
                permissionDecisionReason=reason,
            )
        )

    return HookMatcher(matcher=None, hooks=[pre_tool_use], on_failure="block", timeout=5)
