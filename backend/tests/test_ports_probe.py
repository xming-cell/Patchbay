"""Integration checks: psutil sees and stops the sockets this machine really opened."""

from __future__ import annotations

import getpass
import os
import socket
import subprocess
import sys
import time

from app.repositories.port_probe import PsutilPortProbe
from app.repositories.process_control import PsutilProcessControl
from app.schemas.ports import PortProtocol, PortRow, RiskLevel
from app.services.port_risk import bare_user
from app.services.ports import PortsService

LISTENER = (
    "import socket, time\n"
    "server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)\n"
    "server.bind(('127.0.0.1', 0))\n"
    "server.listen(1)\n"
    "print(server.getsockname()[1], flush=True)\n"
    "time.sleep(60)\n"
)


def listener_rows(port: int) -> list[PortRow]:
    return [
        row
        for row in PsutilPortProbe().list_ports()
        if row.port == port and row.protocol is PortProtocol.TCP
    ]


def wait_until_released(port: int, attempts: int = 100) -> list[PortRow]:
    rows = listener_rows(port)
    for _ in range(attempts):
        if not rows:
            return rows
        time.sleep(0.05)
        rows = listener_rows(port)
    return rows


def test_tcp_listen_socket_is_reported_with_this_pid() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        port = server.getsockname()[1]
        rows = PsutilPortProbe().list_ports()

    tcp = [row for row in rows if row.port == port and row.protocol is PortProtocol.TCP]
    assert tcp
    assert tcp[0].pid == os.getpid()
    assert tcp[0].process_name
    assert tcp[0].cmdline
    assert tcp[0].restricted is False


def test_row_carries_the_fields_the_drawer_shows() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        port = server.getsockname()[1]
        rows = PsutilPortProbe().list_ports()

    row = next(row for row in rows if row.port == port and row.protocol is PortProtocol.TCP)
    # Windows 的 psutil 用户名是 `DOMAIN\\user`, 与 getpass 的裸名不同 (017c T6).
    assert bare_user(row.username or "") == bare_user(getpass.getuser())
    assert row.exe
    assert row.ppid is not None
    assert row.create_time > 0
    assert row.connections == 0
    assert row.restricted is False
    # Grading is the service's job: the probe leaves the neutral default in place.
    assert row.risk_level is RiskLevel.CAUTION


def test_udp_bound_socket_is_reported_with_this_pid() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as server:
        server.bind(("127.0.0.1", 0))
        port = server.getsockname()[1]
        rows = PsutilPortProbe().list_ports()

    udp = [row for row in rows if row.port == port and row.protocol is PortProtocol.UDP]
    assert udp
    assert udp[0].pid == os.getpid()
    assert udp[0].restricted is False
    # Connection counts only mean something for TCP.
    assert udp[0].connections is None


def test_non_listening_tcp_socket_is_ignored() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client:
        client.bind(("127.0.0.1", 0))
        port = client.getsockname()[1]
        rows = PsutilPortProbe().list_ports()

    assert [row for row in rows if row.port == port and row.protocol is PortProtocol.TCP] == []


def test_kill_stops_a_spawned_listener_and_releases_its_port() -> None:
    child = subprocess.Popen(
        [sys.executable, "-c", LISTENER],
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert child.stdout is not None
        port = int(child.stdout.readline().strip())
        service = PortsService(
            PsutilPortProbe(),
            PsutilProcessControl(graceful_wait=1.0),
            owner_pid=-1,
        )

        row = next(
            row
            for row in service.snapshot().rows
            if row.port == port and row.protocol is PortProtocol.TCP
        )
        assert row.pid is not None
        assert row.risk_level is RiskLevel.SAFE

        result = service.kill(row.pid, row.create_time)

        assert result.killed is True
        child.wait(timeout=10)
        assert wait_until_released(port) == []
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(timeout=10)
