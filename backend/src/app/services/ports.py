"""Read-only ordering and error normalisation for the ports page (016)."""

from __future__ import annotations

import sys
from datetime import UTC, datetime

from app.core.errors import AppError
from app.repositories.port_probe import PortProbe
from app.schemas.ports import PortsSnapshot


class PortsService:
    def __init__(self, probe: PortProbe) -> None:
        self._probe = probe

    def snapshot(self) -> PortsSnapshot:
        try:
            rows = self._probe.list_ports()
        except Exception as exc:
            # The OS boundary is all-or-nothing: one page-level error beats a partial table.
            raise AppError(
                "ports_probe_failed",
                f"读取监听端口失败 ({exc})",
                status_code=503,
            ) from exc
        rows = sorted(rows, key=lambda row: (row.port, row.protocol.value, row.address))
        return PortsSnapshot(
            platform=sys.platform,
            generated_at=datetime.now(UTC),
            rows=rows,
        )
