"""Which processes the port page may stop (017, ADR-032).

The verdict follows the *identity* of the owner process: system services, other
users and Patchbay's own children are blocked. Unreadable details no longer mean
"blocked" on their own (D2-17): the OS sometimes hides cmdline/create_time from a
process we may still stop, so a restricted row is a caution and the real refusal
surfaces as "needs administrator" when the stop is attempted.
"""

from __future__ import annotations

import getpass
import sys
from dataclasses import dataclass

from app.repositories.process_control import ProcessFacts
from app.schemas.ports import RiskLevel

SYSTEM_SERVICE_NAMES = frozenset(
    {
        "svchost",
        "services",
        "lsass",
        "csrss",
        "wininit",
        "winlogon",
        "smss",
        "spoolsv",
        "system",
        "registry",
        "systemd",
        "init",
    }
)

SYSTEM_PORT_HINTS = frozenset({22, 53, 80, 135, 137, 138, 139, 443, 445, 631, 3389, 5357})

POSIX_SYSTEM_DIRS = ("/sbin", "/usr/sbin")


@dataclass(frozen=True, slots=True)
class RiskVerdict:
    level: RiskLevel
    reason: str


def current_user() -> str:
    try:
        return getpass.getuser()
    except (KeyError, OSError):
        return ""


def bare_user(username: str) -> str:
    """`DOMAIN\\user` and `user` both compare as `user`."""
    return username.replace("\\", "/").split("/")[-1].strip().casefold()


def bare_name(name: str) -> str:
    return name.strip().casefold().removesuffix(".exe")


def is_patchbay_process(facts: ProcessFacts, owner_pid: int | None) -> bool:
    if owner_pid is None:
        return False
    return facts.pid == owner_pid or (facts.ppid is not None and facts.ppid == owner_pid)


def in_system_dir(exe: str, platform: str, system_root: str = "") -> bool:
    if exe.strip() == "":
        return False
    normalized = exe.replace("\\", "/")
    if platform.startswith("win"):
        root = (system_root or "C:/Windows").replace("\\", "/").rstrip("/")
        return normalized.casefold().startswith(root.casefold() + "/")
    return any(
        normalized == prefix or normalized.startswith(prefix + "/") for prefix in POSIX_SYSTEM_DIRS
    )


def evaluate(
    facts: ProcessFacts,
    *,
    port: int | None = None,
    owner_pid: int | None = None,
    platform: str | None = None,
    system_root: str = "",
    user: str | None = None,
) -> RiskVerdict:
    """Grade one owner process. Blocked wins over everything else."""
    owner = current_user() if user is None else user
    plat = sys.platform if platform is None else platform
    if facts.pid <= 0:
        return RiskVerdict(RiskLevel.BLOCKED, "进程信息不可读,无法确认身份")
    if facts.pid <= 4:
        return RiskVerdict(RiskLevel.BLOCKED, "系统关键进程,禁止结束")
    if is_patchbay_process(facts, owner_pid):
        return RiskVerdict(RiskLevel.BLOCKED, "Patchbay 自身或其子进程,请从对应页面停止")
    if facts.restricted:
        # The fields we could read still decide what we can: a readable other
        # user is blocked, anything else is "try it and see" (P-10).
        if bare_user(facts.username) not in ("", bare_user(owner)):
            return RiskVerdict(RiskLevel.BLOCKED, f"属于用户 {facts.username},不是当前用户")
        return RiskVerdict(RiskLevel.CAUTION, "进程信息受限,结束前请确认")
    if bare_user(facts.username) == "":
        return RiskVerdict(RiskLevel.BLOCKED, "无法确认进程所属用户")
    if bare_user(facts.username) != bare_user(owner):
        return RiskVerdict(RiskLevel.BLOCKED, f"属于用户 {facts.username},不是当前用户")
    if in_system_dir(facts.exe, plat, system_root):
        return RiskVerdict(RiskLevel.BLOCKED, "可执行文件位于系统目录,视为系统进程")
    if bare_name(facts.name) in SYSTEM_SERVICE_NAMES:
        return RiskVerdict(RiskLevel.BLOCKED, f"系统服务宿主进程({facts.name}),禁止结束")
    if port is not None and port in SYSTEM_PORT_HINTS:
        return RiskVerdict(RiskLevel.CAUTION, f"端口 {port} 是系统常用端口,结束前请确认")
    return RiskVerdict(RiskLevel.SAFE, "当前用户启动的普通进程")


def evaluate_wsl(*, username: str, port: int, user: str | None = None) -> RiskVerdict:
    """Grade the app inside WSL; the Windows relay itself is never stopped."""
    owner = current_user() if user is None else user
    if bare_user(username) == "":
        return RiskVerdict(RiskLevel.CAUTION, "WSL 内进程所属用户未知,结束前请确认")
    if bare_user(username) != bare_user(owner):
        return RiskVerdict(RiskLevel.CAUTION, f"WSL 内属于 {username},结束可能需要该用户权限")
    if port in SYSTEM_PORT_HINTS:
        return RiskVerdict(RiskLevel.CAUTION, f"端口 {port} 是系统常用端口,结束前请确认")
    return RiskVerdict(RiskLevel.SAFE, "WSL 内当前用户启动的普通进程")
