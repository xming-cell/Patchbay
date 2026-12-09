"""Package inventory orchestration, partial failures and in-memory caching."""

from __future__ import annotations

import time
from concurrent.futures import Future, ThreadPoolExecutor, wait
from datetime import UTC, datetime
from threading import RLock

from app.core.errors import AppError
from app.repositories.package_probe import ManagerProbeResult, PackageProbe, PackageProbeProtocol
from app.schemas.packages import (
    PackageEcosystem,
    PackageEcosystemSnapshot,
    PackageManager,
    PackageManagerState,
    PackageManagerStatus,
    PackageRow,
    PackagesSnapshot,
)

CACHE_TTL_SECONDS = 60.0
SNAPSHOT_TIMEOUT_SECONDS = 5.0
MANAGERS_BY_ECOSYSTEM: dict[PackageEcosystem, tuple[PackageManager, ...]] = {
    PackageEcosystem.NODE: (PackageManager.NPM, PackageManager.PNPM, PackageManager.YARN),
    PackageEcosystem.PYTHON: (PackageManager.PIP, PackageManager.UV),
    PackageEcosystem.WINDOWS: (PackageManager.WINGET, PackageManager.SCOOP),
    PackageEcosystem.RUST: (PackageManager.CARGO,),
    PackageEcosystem.GO: (PackageManager.GO,),
}


class PackagesService:
    def __init__(self, probe: PackageProbeProtocol | None = None) -> None:
        self._probe = probe if probe is not None else PackageProbe()
        self._executor = ThreadPoolExecutor(
            max_workers=len(PackageManager),
            thread_name_prefix="packages",
        )
        self._lock = RLock()
        self._cached_snapshot: PackagesSnapshot | None = None
        self._cached_at: float | None = None
        self._closed = False

    def snapshot(
        self,
        *,
        refresh: bool = False,
        retry_manager: PackageManager | None = None,
    ) -> PackagesSnapshot:
        with self._lock:
            if self._closed:
                raise RuntimeError("PackagesService is closed")
            now = time.monotonic()
            cached = self._cached_snapshot
            cached_at = self._cached_at
            if (
                not refresh
                and retry_manager is None
                and cached is not None
                and cached_at is not None
                and now - cached_at < CACHE_TTL_SECONDS
            ):
                return cached.model_copy(update={"cached": True})

            if retry_manager is not None:
                if cached is None:
                    raise AppError(
                        "packages_snapshot_missing",
                        "请先加载全局包列表,再重试单个管理器",
                        status_code=409,
                    )
                updated = self._retry_manager(cached, retry_manager)
            else:
                updated = self._collect_all()
            self._cached_snapshot = updated
            self._cached_at = time.monotonic()
            return updated

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
        self._executor.shutdown(wait=True, cancel_futures=True)

    def _collect_all(self) -> PackagesSnapshot:
        deadline = time.monotonic() + SNAPSHOT_TIMEOUT_SECONDS
        futures = {
            manager: self._executor.submit(self._probe.probe, manager, deadline)
            for manager in PackageManager
        }
        results = self._await_results(futures, deadline)
        return self._build_snapshot(results, generated_at=datetime.now(UTC), cached=False)

    def _retry_manager(
        self,
        snapshot: PackagesSnapshot,
        manager: PackageManager,
    ) -> PackagesSnapshot:
        deadline = time.monotonic() + SNAPSHOT_TIMEOUT_SECONDS
        future = self._executor.submit(self._probe.probe, manager, deadline)
        results = self._await_results({manager: future}, deadline)
        result = results[manager]
        ecosystems: list[PackageEcosystemSnapshot] = []
        for ecosystem in snapshot.ecosystems:
            if manager not in MANAGERS_BY_ECOSYSTEM[ecosystem.ecosystem]:
                ecosystems.append(ecosystem)
                continue
            packages = [
                row for row in ecosystem.packages if row.manager is not manager
            ] + result.packages
            statuses = [
                status for status in ecosystem.managers if status.manager is not manager
            ] + [
                PackageManagerStatus(
                    manager=manager,
                    state=result.state,
                    message=result.message,
                )
            ]
            ecosystems.append(self._ecosystem_snapshot(ecosystem.ecosystem, packages, statuses))
        return PackagesSnapshot(
            generated_at=datetime.now(UTC),
            cached=False,
            ecosystems=ecosystems,
        )

    def _await_results(
        self,
        futures: dict[PackageManager, Future[ManagerProbeResult]],
        deadline: float,
    ) -> dict[PackageManager, ManagerProbeResult]:
        done, _pending = wait(futures.values(), timeout=max(0.0, deadline - time.monotonic()))
        results: dict[PackageManager, ManagerProbeResult] = {}
        for manager, future in futures.items():
            if future not in done:
                results[manager] = ManagerProbeResult(
                    manager=manager,
                    state=PackageManagerState.ERROR,
                    packages=[],
                    message="读取超时,请重试",
                )
                continue
            try:
                result = future.result()
            except Exception as exc:
                message = str(exc).strip() or "读取失败,请重试"
                results[manager] = ManagerProbeResult(
                    manager=manager,
                    state=PackageManagerState.ERROR,
                    packages=[],
                    message=message[:240],
                )
            else:
                results[manager] = result
        return results

    @staticmethod
    def _build_snapshot(
        results: dict[PackageManager, ManagerProbeResult],
        *,
        generated_at: datetime,
        cached: bool,
    ) -> PackagesSnapshot:
        ecosystems = [
            PackagesService._ecosystem_snapshot(
                ecosystem,
                [package for manager in managers for package in results[manager].packages],
                [
                    PackageManagerStatus(
                        manager=manager,
                        state=results[manager].state,
                        message=results[manager].message,
                    )
                    for manager in managers
                ],
            )
            for ecosystem, managers in MANAGERS_BY_ECOSYSTEM.items()
        ]
        return PackagesSnapshot(
            generated_at=generated_at,
            cached=cached,
            ecosystems=ecosystems,
        )

    @staticmethod
    def _ecosystem_snapshot(
        ecosystem: PackageEcosystem,
        packages: list[PackageRow],
        managers: list[PackageManagerStatus],
    ) -> PackageEcosystemSnapshot:
        return PackageEcosystemSnapshot(
            ecosystem=ecosystem,
            packages=sorted(packages, key=lambda row: (row.name.casefold(), row.manager.value)),
            managers=sorted(managers, key=lambda status: status.manager.value),
        )
