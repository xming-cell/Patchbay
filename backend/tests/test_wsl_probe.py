"""WSL probe parsing and budget (017d, D2-19)."""

from __future__ import annotations

import subprocess

from app.repositories.wsl_probe import (
    SS_SCRIPT,
    WslCliProbe,
    app_name,
    decode_listing,
    details_script,
    parse_details,
    parse_ss,
)
from app.schemas.ports import WslApp

SS_TEXT = """State  Recv-Q Send-Q Local Address:Port Peer Address:Port Process
LISTEN 0      4096   0.0.0.0:3080       0.0.0.0:*    users:(("node",pid=1070,fd=17))
LISTEN 0      128    127.0.0.1:5173     0.0.0.0:*    users:(("vite",pid=2088,fd=12))
LISTEN 0      128    127.0.0.1:9999     0.0.0.0:*
"""

DETAILS_TEXT = (
    "1070|dev|MainThread|/usr/local/bin/node|node /home/dev/.npm-global/bin/dsh --port 3080\n"
)


class FakeRunner:
    def __init__(
        self,
        *,
        distros: str = "Ubuntu-24.04\n",
        listings: dict[str, str] | None = None,
        details: str = DETAILS_TEXT,
    ) -> None:
        self.calls: list[tuple[list[str], float]] = []
        self._distros = distros
        self._listings = listings or {"Ubuntu-24.04": SS_TEXT}
        self._details = details

    def __call__(self, args: list[str], timeout: float) -> str | None:
        self.calls.append((list(args), timeout))
        if args == ["-l", "-q"]:
            return self._distros
        if args[-1] == SS_SCRIPT:
            return self._listings.get(args[1])
        if "for p in" in args[-1]:
            return self._details
        if "kill" in args:
            return ""
        return None


def test_listing_decodes_utf16() -> None:
    assert decode_listing("Ubuntu-24.04\n".encode("utf-16-le")) == "Ubuntu-24.04\n"


def test_list_distros_reuses_30_second_cache_and_can_force_refresh() -> None:
    runner = FakeRunner(distros="Ubuntu-24.04\nDebian\n")
    probe = WslCliProbe(runner=runner)

    assert probe.list_distros() == ["Ubuntu-24.04", "Debian"]
    calls_after_first = len(runner.calls)
    assert probe.list_distros() == ["Ubuntu-24.04", "Debian"]
    assert len(runner.calls) == calls_after_first

    assert probe.list_distros(force=True) == ["Ubuntu-24.04", "Debian"]
    assert len(runner.calls) > calls_after_first


def test_list_ports_returns_distinct_source_rows_for_one_distro() -> None:
    runner = FakeRunner()
    probe = WslCliProbe(runner=runner)

    rows = probe.list_ports("Ubuntu-24.04")

    assert [(row.port, row.protocol.value, row.source, row.distro) for row in rows] == [
        (3080, "tcp", "wsl", "Ubuntu-24.04"),
        (5173, "tcp", "wsl", "Ubuntu-24.04"),
        (9999, "tcp", "wsl", "Ubuntu-24.04"),
    ]


def test_parse_ss_keeps_only_listening_ports_with_a_pid() -> None:
    found = parse_ss(SS_TEXT, {3080, 9999, 4000})

    assert found == {3080: 1070}


def test_app_name_prefers_the_script_over_the_interpreter() -> None:
    assert app_name("node", "node /home/dev/.npm-global/bin/dsh --port 3080") == "dsh"
    assert app_name("python3", "python3 -m http.server") == "http.server"
    assert app_name("postgres", "") == "postgres"


def test_parse_details_reads_user_and_app() -> None:
    apps = parse_details(DETAILS_TEXT)

    assert apps[1070].username == "dev"
    assert apps[1070].name == "dsh"
    assert apps[1070].exe == "/usr/local/bin/node"


def test_snapshot_resolves_distro_pid_and_app() -> None:
    runner = FakeRunner()
    probe = WslCliProbe(runner=runner)

    apps = probe.snapshot({3080})

    assert apps[3080] == WslApp(
        distro="Ubuntu-24.04",
        pid=1070,
        name="dsh",
        cmdline="node /home/dev/.npm-global/bin/dsh --port 3080",
        exe="/usr/local/bin/node",
        username="dev",
    )
    assert [call[0][0] for call in runner.calls] == ["-l", "-d", "-d"]


def test_snapshot_reuses_the_cache_until_forced() -> None:
    runner = FakeRunner()
    probe = WslCliProbe(runner=runner)
    probe.snapshot({3080})
    calls_after_first = len(runner.calls)

    assert probe.snapshot({3080})[3080].pid == 1070
    assert len(runner.calls) == calls_after_first

    probe.snapshot({3080}, force=True)
    assert len(runner.calls) > calls_after_first


def test_failed_distro_listing_is_not_cached_as_an_empty_result() -> None:
    probe = WslCliProbe(runner=lambda _args, _timeout: None)

    for _ in range(2):
        try:
            probe.list_distros()
        except OSError:
            pass
        else:
            raise AssertionError("failed listing should raise")


def test_snapshot_reports_unknown_when_the_listing_fails() -> None:
    probe = WslCliProbe(runner=lambda _args, _timeout: None)

    assert probe.snapshot({3080}) == {}


def test_a_port_in_two_distros_is_unknown() -> None:
    listings = {"Ubuntu-24.04": SS_TEXT, "Debian": SS_TEXT}
    runner = FakeRunner(distros="Ubuntu-24.04\nDebian\n", listings=listings)
    probe = WslCliProbe(runner=runner)

    assert probe.snapshot({3080}) == {}


def test_runner_errors_become_unknown() -> None:
    def explode(_args: list[str], _timeout: float) -> str | None:
        raise subprocess.TimeoutExpired(cmd="wsl.exe", timeout=1.0)

    probe = WslCliProbe(runner=explode)

    assert probe.snapshot({3080}) == {}


def test_kill_uses_the_distro_and_inner_pid() -> None:
    runner = FakeRunner()
    probe = WslCliProbe(runner=runner)

    assert probe.kill("Ubuntu-24.04", 1070) is True
    assert runner.calls[-1][0] == ["-d", "Ubuntu-24.04", "-e", "kill", "-TERM", "1070"]


def test_kill_reports_failure_when_wsl_fails() -> None:
    probe = WslCliProbe(runner=lambda _args, _timeout: None)

    assert probe.kill("Ubuntu-24.04", 1070) is False


def test_details_script_lists_every_pid() -> None:
    script = details_script({1070, 2088})

    assert "for p in 1070 2088; do" in script
    assert "/proc/$p/cmdline" in script
