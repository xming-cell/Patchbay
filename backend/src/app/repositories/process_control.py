"""OS boundary for stopping a process (017).

`terminate` asks politely first and only escalates to `kill` after
`graceful_wait` seconds; on Windows both are a hard stop, so the escalation is
harmless there. psutil errors never leak past this module: callers see
`ProcessGone` / `ProcessDenied` instead.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import psutil


@dataclass(frozen=True, slots=True)
class ProcessFacts:
    """What the OS tells us about one pid; empty fields mean "unavailable"."""

    pid: int
    name: str = ""
    cmdline: str = ""
    exe: str = ""
    username: str = ""
    ppid: int | None = None
    parent_name: str = ""
    create_time: float = 0.0
    restricted: bool = False


class ProcessGone(Exception):
    """The pid vanished before or while we acted on it."""


class ProcessDenied(Exception):
    """The OS refused the operation (AccessDenied)."""


class ProcessControl(Protocol):
    def inspect(self, pid: int) -> ProcessFacts | None: ...

    def terminate(self, pid: int) -> None: ...


def read_process_facts(pid: int) -> ProcessFacts:
    """Read every field the details drawer shows for `pid`."""
    try:
        process = psutil.Process(pid)
        name = process.name()
    except (psutil.Error, OSError):
        return ProcessFacts(pid=pid, restricted=True)

    restricted = False
    cmdline = ""
    try:
        cmdline = " ".join(process.cmdline())
    except (psutil.Error, OSError):
        restricted = True
    exe = ""
    try:
        exe = process.exe()
    except (psutil.Error, OSError):
        exe = ""
    username = ""
    try:
        username = process.username()
    except (psutil.Error, OSError):
        restricted = True
    create_time = 0.0
    ppid: int | None = None
    try:
        create_time = process.create_time()
        ppid = process.ppid()
    except (psutil.Error, OSError):
        restricted = True
    parent_name = ""
    if ppid:
        try:
            parent_name = psutil.Process(ppid).name()
        except (psutil.Error, OSError):
            parent_name = ""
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


class PsutilProcessControl:
    """Terminates a pid: terminate, wait, then kill if it is still there."""

    def __init__(self, graceful_wait: float = 2.0) -> None:
        self._graceful_wait = graceful_wait

    def inspect(self, pid: int) -> ProcessFacts | None:
        try:
            if not psutil.pid_exists(pid):
                return None
        except psutil.Error:
            return None
        return read_process_facts(pid)

    def terminate(self, pid: int) -> None:
        try:
            process = psutil.Process(pid)
            process.terminate()
        except psutil.NoSuchProcess as exc:
            raise ProcessGone from exc
        except psutil.AccessDenied as exc:
            raise ProcessDenied from exc
        try:
            process.wait(timeout=self._graceful_wait)
            return
        except psutil.TimeoutExpired:
            pass
        except psutil.NoSuchProcess as exc:
            raise ProcessGone from exc
        try:
            process.kill()
            process.wait(timeout=self._graceful_wait)
        except psutil.NoSuchProcess as exc:
            raise ProcessGone from exc
        except psutil.AccessDenied as exc:
            raise ProcessDenied from exc
        except psutil.TimeoutExpired:
            # Still dying; the refreshed list tells the truth, so do not claim failure.
            return
