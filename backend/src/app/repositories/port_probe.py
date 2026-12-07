"""OS boundary for the ports page: psutil sockets in, Pydantic rows out.

Only TCP sockets in LISTEN and bound UDP sockets are reported. A row whose owner
cannot be read is kept with `restricted=True` instead of failing the whole page.
"""

from __future__ import annotations

import socket
from typing import TYPE_CHECKING, Protocol

import psutil

from app.schemas.ports import AddressFamily, PortProtocol, PortRow

if TYPE_CHECKING:
    from psutil._ntuples import sconn


class PortProbe(Protocol):
    def list_ports(self) -> list[PortRow]: ...


class PsutilPortProbe:
    """Snapshots every inet socket the OS reports for this machine."""

    def list_ports(self) -> list[PortRow]:
        processes: dict[int, tuple[str, str, bool]] = {}
        return [
            row
            for conn in psutil.net_connections(kind="inet")
            if (row := self._to_row(conn, processes)) is not None
        ]

    def _to_row(
        self,
        conn: sconn,
        cache: dict[int, tuple[str, str, bool]],
    ) -> PortRow | None:
        if conn.type not in (socket.SOCK_STREAM, socket.SOCK_DGRAM):
            return None
        if conn.type == socket.SOCK_STREAM and conn.status != psutil.CONN_LISTEN:
            return None
        port = getattr(conn.laddr, "port", None)
        address = getattr(conn.laddr, "ip", None)
        if not isinstance(port, int) or not isinstance(address, str) or not address:
            return None
        if not 0 < port <= 65535:
            return None
        name, cmdline, restricted = self._process_details(conn.pid, cache)
        return PortRow(
            port=port,
            protocol=PortProtocol.TCP if conn.type == socket.SOCK_STREAM else PortProtocol.UDP,
            family=AddressFamily.IPV6 if conn.family == socket.AF_INET6 else AddressFamily.IPV4,
            address=address,
            pid=conn.pid,
            process_name=name,
            cmdline=cmdline,
            restricted=restricted,
        )

    def _process_details(
        self,
        pid: int | None,
        cache: dict[int, tuple[str, str, bool]],
    ) -> tuple[str, str, bool]:
        if pid is None:
            return "", "", True
        cached = cache.get(pid)
        if cached is not None:
            return cached
        details = self._read_process(pid)
        cache[pid] = details
        return details

    @staticmethod
    def _read_process(pid: int) -> tuple[str, str, bool]:
        try:
            process = psutil.Process(pid)
            name = process.name()
        except (psutil.Error, OSError):
            return "", "", True
        try:
            cmdline = " ".join(process.cmdline())
        except (psutil.Error, OSError):
            return name, "", True
        return name, cmdline, False
