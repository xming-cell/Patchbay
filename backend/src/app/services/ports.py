"""Ports page service (016/017): grading, ordering, release with a server re-check."""

from __future__ import annotations

import os
import sys
from datetime import UTC, datetime

from app.core.errors import AppError
from app.repositories.port_probe import PortProbe
from app.repositories.process_control import (
    ProcessControl,
    ProcessDenied,
    ProcessFacts,
    ProcessGone,
    PsutilProcessControl,
)
from app.schemas.ports import KillResult, PortRow, PortsSnapshot, RiskLevel
from app.services.port_risk import evaluate, is_patchbay_process

CREATE_TIME_TOLERANCE = 1.0


class PortsService:
    def __init__(
        self,
        probe: PortProbe,
        control: ProcessControl | None = None,
        owner_pid: int | None = None,
    ) -> None:
        self._probe = probe
        self._control: ProcessControl = control if control is not None else PsutilProcessControl()
        self._owner_pid = os.getpid() if owner_pid is None else owner_pid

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
        graded = [self._grade(row) for row in rows]
        graded.sort(key=lambda row: (row.port, row.protocol.value, row.address))
        return PortsSnapshot(
            platform=sys.platform,
            generated_at=datetime.now(UTC),
            rows=graded,
        )

    def kill(self, pid: int, create_time: float) -> KillResult:
        """Stop `pid` only if it is still the instance the list showed."""
        facts = self._control.inspect(pid)
        if facts is None:
            return KillResult(pid=pid, killed=False)
        if facts.restricted:
            raise AppError("port_process_blocked", "进程信息不可读,无法确认身份", status_code=403)
        if abs(facts.create_time - create_time) > CREATE_TIME_TOLERANCE:
            raise AppError("port_process_changed", "进程已变化,请刷新后重试", status_code=409)
        verdict = evaluate(facts, owner_pid=self._owner_pid)
        if verdict.level is RiskLevel.BLOCKED:
            raise AppError(
                "port_process_blocked",
                f"该进程不可结束:{verdict.reason}",
                status_code=403,
            )
        try:
            self._control.terminate(pid)
        except ProcessGone:
            return KillResult(pid=pid, killed=False)
        except ProcessDenied as exc:
            raise AppError("port_kill_denied", "没有权限结束该进程", status_code=403) from exc
        return KillResult(pid=pid, killed=True)

    def _grade(self, row: PortRow) -> PortRow:
        facts = _facts_of(row)
        verdict = evaluate(facts, port=row.port, owner_pid=self._owner_pid)
        return row.model_copy(
            update={
                "is_patchbay": is_patchbay_process(facts, self._owner_pid),
                "risk_level": verdict.level,
                "risk_reason": verdict.reason,
            }
        )


def _facts_of(row: PortRow) -> ProcessFacts:
    return ProcessFacts(
        pid=row.pid or 0,
        name=row.process_name,
        cmdline=row.cmdline,
        exe=row.exe,
        username=row.username,
        ppid=row.ppid,
        parent_name=row.parent_name,
        create_time=row.create_time,
        restricted=row.restricted,
    )
