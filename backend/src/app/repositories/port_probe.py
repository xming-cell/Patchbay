"""OS boundary for the ports page: psutil sockets in, Pydantic rows out.

Only TCP sockets in LISTEN and bound UDP sockets are reported. A row whose owner
cannot be read is kept with `restricted=True` instead of failing the whole page;
`risk_level` is the service layer's call, not the probe's.
"""

from __future__ import annotations

import socket
from typing import TYPE_CHECKING, Protocol

import psutil

from app.repositories.process_control import ProcessFacts, read_process_facts
from app.schemas.ports import AddressFamily, PortProtocol, PortRow

if TYPE_CHECKING:
    from psutil._ntuples import sconn


class PortProbe(Protocol):
    def list_ports(self) -> list[PortRow]: ...


class PsutilPortProbe:
    """Snapshots every inet socket the OS reports for this machine."""

    def list_ports(self) -> list[PortRow]:
        connections = psutil.net_connections(kind="inet")
        established = self._established_counts(connections)
        cache: dict[int, ProcessFacts] = {}
        rows: list[PortRow] = []
        for conn in connections:
            row = self._to_row(conn, established, cache)
            if row is not None:
                rows.append(row)
        return rows

    @staticmethod
    def _established_counts(connections: list[sconn]) -> dict[int, int]:
        """Established TCP connections keyed by the local port they belong to."""
        counts: dict[int, int] = {}
        for conn in connections:
            if conn.type != socket.SOCK_STREAM or conn.status != psutil.CONN_ESTABLISHED:
                continue
            port = getattr(conn.laddr, "port", None)
            if isinstance(port, int) and port > 0:
                counts[port] = counts.get(port, 0) + 1
        return counts

    def _to_row(
        self,
        conn: sconn,
        established: dict[int, int],
        cache: dict[int, ProcessFacts],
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
        facts = self._facts(conn.pid, cache)
        is_tcp = conn.type == socket.SOCK_STREAM
        return PortRow(
            port=port,
            protocol=PortProtocol.TCP if is_tcp else PortProtocol.UDP,
            family=AddressFamily.IPV6 if conn.family == socket.AF_INET6 else AddressFamily.IPV4,
            address=address,
            pid=conn.pid,
            process_name=facts.name,
            cmdline=facts.cmdline,
            exe=facts.exe,
            username=facts.username,
            ppid=facts.ppid,
            parent_name=facts.parent_name,
            create_time=facts.create_time,
            connections=established.get(port, 0) if is_tcp else None,
            restricted=facts.restricted or conn.pid is None,
        )

    @staticmethod
    def _facts(pid: int | None, cache: dict[int, ProcessFacts]) -> ProcessFacts:
        if pid is None:
            return ProcessFacts(pid=0, restricted=True)
        cached = cache.get(pid)
        if cached is not None:
            return cached
        facts = read_process_facts(pid)
        cache[pid] = facts
        return facts
