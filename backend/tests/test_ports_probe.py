"""Integration checks: the psutil probe sees sockets this process really opened."""

from __future__ import annotations

import os
import socket

from app.repositories.port_probe import PsutilPortProbe
from app.schemas.ports import PortProtocol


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


def test_udp_bound_socket_is_reported_with_this_pid() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as server:
        server.bind(("127.0.0.1", 0))
        port = server.getsockname()[1]
        rows = PsutilPortProbe().list_ports()

    udp = [row for row in rows if row.port == port and row.protocol is PortProtocol.UDP]
    assert udp
    assert udp[0].pid == os.getpid()
    assert udp[0].restricted is False


def test_non_listening_tcp_socket_is_ignored() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client:
        client.bind(("127.0.0.1", 0))
        port = client.getsockname()[1]
        rows = PsutilPortProbe().list_ports()

    assert [row for row in rows if row.port == port and row.protocol is PortProtocol.TCP] == []
