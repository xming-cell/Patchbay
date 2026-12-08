"""The release verdict table (017): identity decides, not the port number."""

from __future__ import annotations

from app.repositories.process_control import ProcessFacts
from app.schemas.ports import RiskLevel
from app.services.port_risk import RiskVerdict, current_user, evaluate, evaluate_wsl

CURRENT = current_user()
OWNER_PID = 900_000
PROJECT_EXE = "/home/dev/projects/project4/backend/.venv/bin/python"


def facts(
    *,
    pid: int = 4321,
    name: str = "node",
    cmdline: str = "node server.js",
    exe: str = PROJECT_EXE,
    username: str = CURRENT,
    ppid: int | None = 1,
    parent_name: str = "bash",
    create_time: float = 100.0,
    restricted: bool = False,
) -> ProcessFacts:
    return ProcessFacts(
        pid=pid,
        name=name,
        cmdline=cmdline,
        exe=exe,
        username=username,
        ppid=ppid,
        parent_name=parent_name,
        create_time=create_time,
        restricted=restricted,
    )


def grade(row: ProcessFacts, port: int | None = 3000) -> RiskVerdict:
    return evaluate(row, port=port, owner_pid=OWNER_PID, platform="linux", user=CURRENT)


def test_current_user_process_is_safe() -> None:
    result = grade(facts())
    assert result.level is RiskLevel.SAFE
    assert "普通进程" in result.reason


def test_system_port_only_lowers_to_caution() -> None:
    for port in (22, 53, 80, 445, 3389):
        result = grade(facts(), port=port)
        assert result.level is RiskLevel.CAUTION
        assert str(port) in result.reason


def test_ephemeral_port_stays_safe() -> None:
    assert grade(facts(), port=5173).level is RiskLevel.SAFE


def test_restricted_details_only_caution() -> None:
    result = grade(facts(restricted=True))
    assert result.level is RiskLevel.CAUTION
    assert "受限" in result.reason


def test_restricted_but_readable_other_user_is_blocked() -> None:
    result = grade(facts(restricted=True, username="someone-else"))
    assert result.level is RiskLevel.BLOCKED
    assert "someone-else" in result.reason


def test_restricted_but_readable_current_user_is_caution() -> None:
    assert grade(facts(restricted=True, username="DESKTOP\\" + CURRENT)).level is (
        RiskLevel.CAUTION
    )


def test_wsl_current_user_app_is_safe() -> None:
    verdict = evaluate_wsl(username=CURRENT, port=3080, user=CURRENT)
    assert verdict.level is RiskLevel.SAFE


def test_wsl_other_user_app_is_caution() -> None:
    verdict = evaluate_wsl(username="root", port=3080, user=CURRENT)
    assert verdict.level is RiskLevel.CAUTION
    assert "root" in verdict.reason


def test_wsl_unknown_user_is_caution() -> None:
    assert evaluate_wsl(username="", port=3080, user=CURRENT).level is RiskLevel.CAUTION


def test_wsl_system_port_is_caution() -> None:
    assert evaluate_wsl(username=CURRENT, port=22, user=CURRENT).level is RiskLevel.CAUTION


def test_unreadable_pid_is_blocked() -> None:
    assert grade(facts(pid=0)).level is RiskLevel.BLOCKED


def test_system_critical_pid_is_blocked() -> None:
    for pid in (0, 1, 4):
        assert grade(facts(pid=pid)).level is RiskLevel.BLOCKED


def test_other_users_process_is_blocked() -> None:
    result = grade(facts(username="someone-else"))
    assert result.level is RiskLevel.BLOCKED
    assert "someone-else" in result.reason


def test_domain_prefixed_same_user_is_safe() -> None:
    assert grade(facts(username="DESKTOP\\" + CURRENT)).level is RiskLevel.SAFE


def test_system_directory_executable_is_blocked() -> None:
    result = grade(facts(exe="/usr/sbin/nginx"))
    assert result.level is RiskLevel.BLOCKED
    assert "系统目录" in result.reason


def test_windows_system_root_is_case_insensitive() -> None:
    verdict = evaluate(
        facts(exe="c:\\windows\\system32\\svchost.exe"),
        port=3000,
        owner_pid=OWNER_PID,
        platform="win32",
        system_root="C:\\Windows",
        user=CURRENT,
    )
    assert verdict.level is RiskLevel.BLOCKED


def test_missing_executable_is_not_a_system_dir() -> None:
    assert grade(facts(exe="")).level is RiskLevel.SAFE


def test_service_host_name_is_blocked() -> None:
    for name in ("svchost.exe", "lsass.exe", "systemd"):
        assert grade(facts(name=name, exe="")).level is RiskLevel.BLOCKED


def test_patchbay_itself_is_blocked() -> None:
    result = evaluate(
        facts(pid=OWNER_PID),
        port=3000,
        owner_pid=OWNER_PID,
        platform="linux",
        user=CURRENT,
    )
    assert result.level is RiskLevel.BLOCKED
    assert "Patchbay" in result.reason


def test_patchbay_child_is_blocked() -> None:
    result = evaluate(
        facts(pid=4321, ppid=OWNER_PID),
        port=3000,
        owner_pid=OWNER_PID,
        platform="linux",
        user=CURRENT,
    )
    assert result.level is RiskLevel.BLOCKED
    assert "Patchbay" in result.reason


def test_empty_username_is_blocked() -> None:
    result = grade(facts(username=""))
    assert result.level is RiskLevel.BLOCKED
    assert "所属用户" in result.reason
