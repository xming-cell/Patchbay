"""Guard policy: protected paths, Bash heuristics and hook output."""

import asyncio
from pathlib import Path

from app.core.paths import AppPaths
from app.services.chat_guard import GuardPolicy, build_hook_matcher


def make_policy(tmp_path: Path, *, cc_switch_db: str | None = None) -> GuardPolicy:
    home = tmp_path / "home"
    work = tmp_path / "work"
    work.mkdir(parents=True, exist_ok=True)
    return GuardPolicy.from_paths(
        AppPaths(home / "patchbay"),
        cwd=work,
        cc_switch_db=cc_switch_db,
        home=home,
    )


def test_write_inside_claude_dir_is_denied(tmp_path: Path) -> None:
    policy = make_policy(tmp_path)
    reason = policy.decide(
        "Write", {"file_path": str(tmp_path / "home" / ".claude" / "settings.json")}
    )
    assert reason is not None
    assert "保护路径" in reason


def test_relative_path_cannot_escape_into_protected_dir(tmp_path: Path) -> None:
    policy = make_policy(tmp_path)
    reason = policy.decide("Edit", {"file_path": "../home/.claude/../.claude/app.json"})
    assert reason is not None


def test_entire_app_root_is_protected(tmp_path: Path) -> None:
    policy = make_policy(tmp_path)
    reason = policy.decide(
        "Write", {"file_path": str(tmp_path / "home" / "patchbay" / "config.json")}
    )
    assert reason is not None


def test_claude_json_exact_file_is_protected(tmp_path: Path) -> None:
    policy = make_policy(tmp_path)
    assert policy.decide("Edit", {"file_path": str(tmp_path / "home" / ".claude.json")}) is not None


def test_cc_switch_database_and_sidecars_are_protected(tmp_path: Path) -> None:
    database = tmp_path / "elsewhere" / "cc-switch.db"
    policy = make_policy(tmp_path, cc_switch_db=str(database))
    for suffix in ("", "-wal", "-shm"):
        reason = policy.decide("Edit", {"file_path": f"{database}{suffix}"})
        assert reason is not None, suffix


def test_workdir_file_is_allowed(tmp_path: Path) -> None:
    policy = make_policy(tmp_path)
    assert policy.decide("Write", {"file_path": str(tmp_path / "work" / "notes.md")}) is None
    assert policy.decide("Edit", {"file_path": "notes.md"}) is None


def test_read_tool_is_not_blocked_for_protected_path(tmp_path: Path) -> None:
    policy = make_policy(tmp_path)
    assert policy.decide("Read", {"file_path": str(tmp_path / "home" / ".claude.json")}) is None


def test_notebook_edit_uses_notebook_path(tmp_path: Path) -> None:
    policy = make_policy(tmp_path)
    reason = policy.decide(
        "NotebookEdit",
        {"notebook_path": str(tmp_path / "home" / ".claude" / "n.ipynb")},
    )
    assert reason is not None


def test_missing_file_path_is_allowed(tmp_path: Path) -> None:
    policy = make_policy(tmp_path)
    assert policy.decide("Write", {}) is None
    assert policy.decide("Write", {"file_path": "  "}) is None


def test_bash_setx_and_reg_writes_are_denied(tmp_path: Path) -> None:
    policy = make_policy(tmp_path)
    assert policy.bash_is_denied("setx PATCHBAY_HOME C:\\temp")
    assert policy.bash_is_denied("reg add HKCU\\Environment /v FOO /d bar")
    assert policy.bash_is_denied("reg.exe delete HKCU\\Environment /v FOO")


def test_bash_powershell_environment_writes_are_denied(tmp_path: Path) -> None:
    policy = make_policy(tmp_path)
    assert policy.bash_is_denied("[Environment]::SetEnvironmentVariable('FOO','bar','User')")
    assert policy.bash_is_denied("Set-ItemProperty -Path HKCU:\\Environment -Name FOO -Value bar")
    assert policy.bash_is_denied("New-ItemProperty -Path HKCU:\\Environment -Name FOO -Value bar")
    assert policy.bash_is_denied("Remove-ItemProperty -Path HKCU:\\Environment -Name FOO")


def test_bash_referencing_protected_path_is_denied(tmp_path: Path) -> None:
    policy = make_policy(tmp_path)
    assert policy.bash_is_denied("echo x >> ~/.claude/settings.json")
    assert policy.bash_is_denied("type %USERPROFILE%\\.claude.json")
    assert policy.bash_is_denied("cat $HOME/.claude/settings.json")


def test_bash_ordinary_command_is_allowed(tmp_path: Path) -> None:
    policy = make_policy(tmp_path)
    assert not policy.bash_is_denied("echo hello")
    assert not policy.bash_is_denied("uv run pytest -q")


def test_disallowed_tools_cover_dirs_and_files(tmp_path: Path) -> None:
    policy = make_policy(tmp_path)
    root = (tmp_path / "home" / "patchbay").as_posix()
    claude = (tmp_path / "home" / ".claude").as_posix()
    claude_json = (tmp_path / "home" / ".claude.json").as_posix()
    assert f"Edit({root}/**)" in policy.disallowed_tools
    assert f"Edit({claude}/**)" in policy.disallowed_tools
    assert f"Edit({claude_json})" in policy.disallowed_tools


def test_hook_matcher_denies_protected_write(tmp_path: Path) -> None:
    policy = make_policy(tmp_path)
    matcher = build_hook_matcher(policy)
    assert matcher.matcher is None
    assert matcher.on_failure == "block"
    assert matcher.timeout == 5

    result = asyncio.run(
        matcher.hooks[0](
            {
                "tool_name": "Write",
                "tool_input": {"file_path": str(tmp_path / "home" / ".claude" / "settings.json")},
            },
            "tool-1",
            {},
        )
    )
    assert result["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert "保护路径" in result["hookSpecificOutput"]["permissionDecisionReason"]


def test_hook_matcher_allows_workdir_write(tmp_path: Path) -> None:
    policy = make_policy(tmp_path)
    matcher = build_hook_matcher(policy)
    result = asyncio.run(
        matcher.hooks[0](
            {"tool_name": "Write", "tool_input": {"file_path": str(tmp_path / "work" / "a.txt")}},
            "tool-2",
            {},
        )
    )
    assert result == {}
