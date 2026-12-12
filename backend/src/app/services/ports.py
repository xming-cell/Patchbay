"""Ports page service (016/017): grading, ordering, release with a server re-check."""

from __future__ import annotations

import os
import sys
import time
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
from app.repositories.wsl_probe import WslProbe
from app.schemas.ports import (
    KillResult,
    PortProtocol,
    PortRow,
    PortSource,
    PortsSnapshot,
    RiskLevel,
    WslApp,
    WslKillResult,
)
from app.services.port_risk import RiskVerdict, evaluate, evaluate_wsl, is_patchbay_process

CREATE_TIME_TOLERANCE = 1.0
WSL_RELAY_NAMES = frozenset({"wslrelay", "wslhost"})


class PortsService:
    def __init__(
        self,
        probe: PortProbe,
        control: ProcessControl | None = None,
        owner_pid: int | None = None,
        owner_port: int | None = None,
        wsl: WslProbe | None = None,
    ) -> None:
        self._probe = probe
        self._control: ProcessControl = control if control is not None else PsutilProcessControl()
        self._owner_pid = os.getpid() if owner_pid is None else owner_pid
        self._owner_port = owner_port
        self._wsl = wsl

    def snapshot(self, *, refresh: bool = False) -> PortsSnapshot:
        try:
            rows = self._probe.list_ports()
        except Exception as exc:
            # The OS boundary is all-or-nothing: one page-level error beats a partial table.
            raise AppError(
                "ports_probe_failed",
                f"读取监听端口失败 ({exc})",
                status_code=503,
            ) from exc
        rows = [row.model_copy(update={"source": PortSource.WINDOWS, "distro": ""}) for row in rows]
        wsl_apps = self._wsl_apps(rows)
        graded = [self._grade(row, wsl_apps.get(row.port)) for row in rows]
        warnings: list[str] = []
        deadline = time.monotonic() + 3.0
        if self._wsl is not None:
            try:
                distros = self._wsl.list_distros(
                    force=refresh,
                    deadline=deadline,
                )
            except Exception:
                distros = []
                warnings.append("无法读取 WSL 发行版,已继续显示 Windows 行")
            for distro in distros:
                try:
                    wsl_rows = self._wsl.list_ports(
                        distro,
                        force=refresh,
                        deadline=deadline,
                    )
                except Exception as exc:
                    warnings.append(f"读取 WSL {distro} 端口失败: {exc}")
                    continue
                for row in wsl_rows:
                    graded.append(
                        row.model_copy(
                            update={
                                "source": PortSource.WSL,
                                "distro": distro,
                            }
                        )
                    )
        graded.sort(key=lambda row: (row.port, row.protocol.value, row.address))
        return PortsSnapshot(
            platform=sys.platform,
            generated_at=datetime.now(UTC),
            rows=graded,
            warnings=warnings,
        )

    def kill(self, pid: int, create_time: float) -> KillResult:
        """Stop `pid` only if it is still the instance the list showed."""
        if pid in self._self_pids():
            raise AppError(
                "port_self_exit",
                "这是 Patchbay 自身端口,请用「退出并释放」",
                status_code=403,
            )
        facts = self._control.inspect(pid)
        if facts is None:
            return KillResult(pid=pid, killed=False)
        if _times_differ(facts.create_time, create_time):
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
            raise AppError(
                "port_kill_denied",
                "需要管理员权限才能结束该进程",
                status_code=403,
            ) from exc
        return KillResult(pid=pid, killed=True)

    def kill_wsl(self, distro: str, pid: int, port: int) -> WslKillResult:
        """Stop the app inside WSL after re-checking that the port still maps to it."""
        if self._wsl is None:
            raise AppError("port_wsl_unavailable", "WSL 不可用,无法结束该进程", status_code=503)
        try:
            apps = self._wsl.snapshot({port}, force=True)
        except Exception as exc:
            raise AppError(
                "port_wsl_unavailable",
                f"WSL 探测失败 ({exc})",
                status_code=503,
            ) from exc
        app = apps.get(port)
        if app is None or app.pid != pid or app.distro != distro:
            raise AppError("port_process_changed", "WSL 内进程已变化,请刷新后重试", status_code=409)
        try:
            killed = self._wsl.kill(distro, pid)
        except Exception as exc:
            raise AppError(
                "port_wsl_unavailable",
                f"WSL 结束失败 ({exc})",
                status_code=503,
            ) from exc
        if not killed:
            raise AppError(
                "port_kill_denied",
                "WSL 内结束失败,可能需要该用户权限",
                status_code=403,
            )
        return WslKillResult(distro=distro, pid=pid, killed=True)

    def _wsl_apps(self, rows: list[PortRow]) -> dict[int, WslApp]:
        relay_ports = {row.port for row in rows if _is_relay_row(row)}
        if self._wsl is None or not relay_ports:
            return {}
        try:
            return self._wsl.snapshot(relay_ports)
        except Exception:
            # A broken relay mapping must never take the whole ports page down.
            return {}

    def _grade(self, row: PortRow, app: WslApp | None) -> PortRow:
        facts = _facts_of(row)
        is_self = (
            self._owner_port is not None
            and row.port == self._owner_port
            and row.protocol is PortProtocol.TCP
        )
        is_relay = _is_relay_row(row)
        verdict = self._verdict(row, facts, is_self, is_relay, app)
        return row.model_copy(
            update={
                "is_patchbay": is_self or is_patchbay_process(facts, self._owner_pid),
                "is_self": is_self,
                "is_wsl_relay": is_relay,
                "wsl": app,
                "risk_level": verdict.level,
                "risk_reason": verdict.reason,
            }
        )

    def _verdict(
        self,
        row: PortRow,
        facts: ProcessFacts,
        is_self: bool,
        is_relay: bool,
        app: WslApp | None,
    ) -> RiskVerdict:
        if is_self:
            return RiskVerdict(RiskLevel.BLOCKED, "Patchbay 自身端口,请用「退出并释放」")
        if is_relay:
            if app is None:
                return RiskVerdict(
                    RiskLevel.CAUTION,
                    "WSL 内应用未识别,请在 WSL 内手动结束",
                )
            return evaluate_wsl(username=app.username, port=row.port)
        return evaluate(facts, port=row.port, owner_pid=self._owner_pid)

    def _self_pids(self) -> set[int]:
        pids = {os.getpid(), os.getppid()}
        if self._owner_pid > 0:
            pids.add(self._owner_pid)
        return pids


def _is_relay_row(row: PortRow) -> bool:
    return row.process_name.strip().casefold().removesuffix(".exe") in WSL_RELAY_NAMES


def _times_differ(left: float, right: float) -> bool:
    """A restricted process often reports `create_time == 0`; only compare real times."""
    if left <= 0 or right <= 0:
        return False
    return abs(left - right) > CREATE_TIME_TOLERANCE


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
