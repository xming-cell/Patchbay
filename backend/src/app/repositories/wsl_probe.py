"""WSL boundary for the ports page (017d, D2-19).

Windows reports a listener that lives in WSL as `wslrelay.exe`; the app inside
the distro is only visible through `wsl.exe`. This module answers "which
distro, which inner pid, which app listens on this port" inside a small time
budget, and stops the inner pid there instead of the Windows relay. Everything is
best-effort: a missing wsl.exe, a timeout or an unreadable `ss` row means
"unknown", never a page error.
"""

from __future__ import annotations

import os
import re
import subprocess
import time
from collections.abc import Callable
from typing import Protocol

from app.schemas.ports import WslApp

LIST_TIMEOUT = 1.5
CACHE_TTL = 30.0

SS_SCRIPT = "ss -ltnp 2>/dev/null"
PID_FIELD = re.compile(r"pid=(\d+)")

INTERPRETERS = frozenset(
    {
        "node",
        "nodejs",
        "python",
        "python3",
        "bun",
        "deno",
        "ruby",
        "java",
        "sh",
        "bash",
        "dash",
        "env",
    }
)

Runner = Callable[[list[str], float], "str | None"]


class WslProbe(Protocol):
    def snapshot(self, ports: set[int], *, force: bool = False) -> dict[int, WslApp]: ...

    def kill(self, distro: str, pid: int) -> bool: ...


def decode_listing(raw: bytes) -> str:
    """`wsl.exe -l -q` prints UTF-16LE, even on an English Windows."""
    return raw.decode("utf-16-le", errors="replace")


def parse_ss(text: str, wanted: set[int]) -> dict[int, int]:
    """Map port -> inner pid from `ss -ltnp`; a listening port without `pid=`
    is deliberately absent, because that is the "unknown" case."""
    found: dict[int, int] = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 4 or parts[0] != "LISTEN":
            continue
        local = parts[3]
        port_text = local.rsplit(":", 1)[-1]
        if not port_text.isdigit():
            continue
        port = int(port_text)
        if port not in wanted:
            continue
        match = PID_FIELD.search(line)
        if match is None:
            continue
        found[port] = int(match.group(1))
    return found


def app_name(comm: str, cmdline: str) -> str:
    """`node /home/dev/bin/dsh` -> `dsh`; fall back to `comm`."""
    for token in cmdline.replace("\x1f", " ").split():
        if token.startswith("-"):
            continue
        base = os.path.basename(token.replace("\\", "/"))
        bare = base.casefold().removesuffix(".exe")
        if bare in INTERPRETERS or bare == "":
            continue
        return base.removesuffix(".exe")
    return comm.strip()


def parse_details(text: str) -> dict[int, WslApp]:
    """Parse the `pid|user|comm|exe|cmdline` lines produced by the shell loop."""
    apps: dict[int, WslApp] = {}
    for line in text.splitlines():
        parts = line.split("|", 4)
        if len(parts) < 5:
            continue
        pid_text, user, comm, exe, cmdline = parts
        pid_text = pid_text.strip()
        if not pid_text.isdigit():
            continue
        pid = int(pid_text)
        cmdline = cmdline.replace("\x1f", " ").strip()
        apps[pid] = WslApp(
            pid=pid,
            name=app_name(comm, cmdline),
            cmdline=cmdline,
            exe=exe.strip(),
            username=user.strip(),
        )
    return apps


def details_script(pids: set[int]) -> str:
    joined = " ".join(str(pid) for pid in sorted(pids))
    return (
        f"for p in {joined}; do "
        '[ -d "/proc/$p" ] || continue; '
        'u=$(stat -c %U "/proc/$p" 2>/dev/null); '
        'c=$(cat "/proc/$p/comm" 2>/dev/null); '
        'e=$(readlink -f "/proc/$p/exe" 2>/dev/null); '
        "cl=$(tr '\\0' '\\037' < \"/proc/$p/cmdline\" 2>/dev/null); "
        'printf \'%s|%s|%s|%s|%s\\n\' "$p" "$u" "$c" "$e" "$cl"; '
        "done"
    )


class WslCliProbe:
    """Asks `wsl.exe` for the distros' listeners, with a TTL cache."""

    def __init__(
        self,
        wsl_exe: str | None = None,
        runner: Runner | None = None,
        timeout: float = LIST_TIMEOUT,
        cache_ttl: float = CACHE_TTL,
    ) -> None:
        self._wsl_exe = wsl_exe or "wsl.exe"
        self._runner: Runner = runner if runner is not None else self._run
        self._timeout = timeout
        self._cache_ttl = cache_ttl
        self._cache: dict[int, tuple[float, WslApp | None]] = {}

    def snapshot(self, ports: set[int], *, force: bool = False) -> dict[int, WslApp]:
        now = time.monotonic()
        wanted = {
            port
            for port in ports
            if force or port not in self._cache or self._cache[port][0] <= now
        }
        if wanted:
            found = self._probe(wanted)
            expires = now + self._cache_ttl
            for port in wanted:
                self._cache[port] = (expires, found.get(port))
        result: dict[int, WslApp] = {}
        for port in ports:
            entry = self._cache.get(port)
            if entry is not None and entry[1] is not None:
                result[port] = entry[1]
        return result

    def kill(self, distro: str, pid: int) -> bool:
        return self._call(["-d", distro, "-e", "kill", "-TERM", str(pid)]) is not None

    def _probe(self, wanted: set[int]) -> dict[int, WslApp]:
        deadline = time.monotonic() + self._timeout
        listing = self._call(["-l", "-q"], deadline)
        if listing is None:
            return {}
        distros = [line.strip() for line in listing.splitlines() if line.strip()]
        singles: dict[int, tuple[str, int]] = {}
        for distro in distros:
            if deadline - time.monotonic() <= 0:
                break
            text = self._call(["-d", distro, "-e", "sh", "-c", SS_SCRIPT], deadline)
            if text is None:
                continue
            for port, pid in parse_ss(text, wanted).items():
                if port in singles:
                    # The same port in two distros is ambiguous: report unknown.
                    singles[port] = ("", 0)
                else:
                    singles[port] = (distro, pid)
        apps: dict[int, WslApp] = {}
        by_distro: dict[str, set[int]] = {}
        for distro, pid in singles.values():
            if distro and pid > 0:
                by_distro.setdefault(distro, set()).add(pid)
        for distro, pids in by_distro.items():
            if deadline - time.monotonic() <= 0:
                break
            text = self._call(["-d", distro, "-e", "sh", "-c", details_script(pids)], deadline)
            if text is None:
                continue
            details = parse_details(text)
            for port, (owner, pid) in singles.items():
                if owner != distro:
                    continue
                app = details.get(pid)
                if app is not None:
                    apps[port] = app.model_copy(update={"distro": distro})
        return apps

    def _call(self, args: list[str], deadline: float | None = None) -> str | None:
        limit = self._timeout
        if deadline is not None:
            limit = min(limit, deadline - time.monotonic())
        if limit <= 0.05:
            return None
        try:
            return self._runner(args, limit)
        except (OSError, subprocess.SubprocessError):
            return None

    def _run(self, args: list[str], timeout: float) -> str | None:
        creationflags = int(getattr(subprocess, "CREATE_NO_WINDOW", 0)) if os.name == "nt" else 0
        completed = subprocess.run(
            [self._wsl_exe, *args],
            capture_output=True,
            timeout=timeout,
            creationflags=creationflags,
        )
        if completed.returncode != 0:
            return None
        raw = completed.stdout
        if args[:2] == ["-l", "-q"]:
            return decode_listing(raw)
        return raw.decode("utf-8", errors="replace")
