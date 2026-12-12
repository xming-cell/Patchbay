"""HTTP and cache behavior for the read-only package inventory."""

from __future__ import annotations

import time
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.packages import get_packages_service
from app.core.local_auth import RuntimeInfo
from app.main import app
from app.repositories.package_probe import ManagerProbeResult
from app.schemas.packages import PackageManager, PackageManagerState, PackageRow
from app.services import packages as packages_service
from app.services.packages import PackagesService


class FakePackageProbe:
    def __init__(self) -> None:
        self.calls: Counter[PackageManager] = Counter()
        self.errors: set[PackageManager] = set()
        self.delays: dict[PackageManager, float] = {}

    def probe(self, manager: PackageManager, _deadline: float) -> ManagerProbeResult:
        self.calls[manager] += 1
        delay = self.delays.get(manager, 0)
        if delay:
            time.sleep(delay)
        if manager in self.errors:
            return ManagerProbeResult(
                manager=manager,
                state=PackageManagerState.ERROR,
                packages=[],
                message="测试失败,请重试",
            )
        return ManagerProbeResult(
            manager=manager,
            state=PackageManagerState.AVAILABLE,
            packages=[
                PackageRow(
                    name=f"{manager.value}-package",
                    version="1.2.3",
                    manager=manager,
                    install_location=f"/packages/{manager.value}",
                )
            ],
        )


class FakeWslPackages:
    def __init__(self) -> None:
        self.distros = ["Ubuntu-24.04", "Debian"]
        self.error_distros: set[str] = set()

    def list_distros(
        self,
        *,
        force: bool = False,
        deadline: float | None = None,
    ) -> list[str]:
        return list(self.distros)

    def probe(
        self,
        distro: str,
        manager: PackageManager,
        deadline: float,
        *,
        force: bool = False,
    ) -> ManagerProbeResult:
        if distro in self.error_distros:
            return ManagerProbeResult(
                manager=manager,
                state=PackageManagerState.ERROR,
                packages=[],
                message="读取超时,请重试",
            )
        return ManagerProbeResult(
            manager=manager,
            state=PackageManagerState.AVAILABLE,
            packages=[
                PackageRow(
                    name=f"{distro}-{manager.value}-package",
                    version="2.0.0",
                    manager=manager,
                    install_location=f"/wsl/{distro}/{manager.value}",
                )
            ],
        )


@dataclass
class ApiClient:
    client: TestClient
    headers: dict[str, str]
    probe: FakePackageProbe
    service: PackagesService


@pytest.fixture()
def api(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[ApiClient]:
    monkeypatch.setenv("PATCHBAY_HOME", str(tmp_path))
    app.dependency_overrides.clear()
    probe = FakePackageProbe()
    service = PackagesService(probe)
    app.dependency_overrides[get_packages_service] = lambda: service
    with TestClient(app) as client:
        runtime = RuntimeInfo.model_validate_json(
            (tmp_path / "runtime.json").read_text(encoding="utf-8")
        )
        yield ApiClient(
            client=client,
            headers={"Authorization": f"Bearer {runtime.token}"},
            probe=probe,
            service=service,
        )
    service.close()
    app.dependency_overrides.clear()


def test_snapshot_has_five_ecosystems_and_manager_rows(api: ApiClient) -> None:
    response = api.client.get("/api/packages", headers=api.headers)

    assert response.status_code == 200
    body = response.json()
    assert body["cached"] is False
    assert body["generated_at"]
    assert [item["ecosystem"] for item in body["ecosystems"]] == [
        "node",
        "python",
        "windows",
        "rust",
        "go",
    ]
    assert len(body["ecosystems"]) == 5
    row = body["ecosystems"][0]["packages"][0]
    assert row == {
        "name": "npm-package",
        "version": "1.2.3",
        "manager": "npm",
        "install_location": "/packages/npm",
        "source": "windows",
        "distro": "",
    }


def test_wsl_package_snapshots_remain_separate_and_windows_is_preserved(
    api: ApiClient,
) -> None:
    wsl = FakeWslPackages()
    wsl.error_distros = {"Debian"}
    service = PackagesService(api.probe, wsl=wsl)
    app.dependency_overrides[get_packages_service] = lambda: service

    response = api.client.get("/api/packages", headers=api.headers)

    assert response.status_code == 200
    body = response.json()
    ubuntu_ecosystems = [
        item
        for item in body["ecosystems"]
        if item["source"] == "wsl" and item["distro"] == "Ubuntu-24.04"
    ]
    debian_ecosystems = [
        item
        for item in body["ecosystems"]
        if item["source"] == "wsl" and item["distro"] == "Debian"
    ]
    assert len(ubuntu_ecosystems) == 5
    assert debian_ecosystems == []
    ubuntu_node = next(item for item in ubuntu_ecosystems if item["ecosystem"] == "node")
    assert ubuntu_node["packages"][0]["name"].startswith("Ubuntu-24.04-npm-package")
    assert ubuntu_node["packages"][0]["source"] == "wsl"
    assert ubuntu_node["packages"][0]["distro"] == "Ubuntu-24.04"
    assert any("Debian" in warning for warning in body["warnings"])
    windows = [item for item in body["ecosystems"] if item["source"] == "windows"]
    assert len(windows) == 5


def test_manager_failure_is_local_and_retry_preserves_other_results(api: ApiClient) -> None:
    api.probe.errors.add(PackageManager.PNPM)
    first = api.client.get("/api/packages", headers=api.headers)
    assert first.status_code == 200
    body = first.json()
    node = next(item for item in body["ecosystems"] if item["ecosystem"] == "node")
    assert len(node["packages"]) == 2
    failed = next(status for status in node["managers"] if status["manager"] == "pnpm")
    assert failed["state"] == "error"
    assert "重试" in failed["message"]
    previous_npm_calls = api.probe.calls[PackageManager.NPM]
    previous_yarn_calls = api.probe.calls[PackageManager.YARN]

    api.probe.errors.clear()
    retry = api.client.get(
        "/api/packages",
        params={"retry_manager": "pnpm"},
        headers=api.headers,
    )

    assert retry.status_code == 200
    node_after = next(item for item in retry.json()["ecosystems"] if item["ecosystem"] == "node")
    assert len(node_after["packages"]) == 3
    assert api.probe.calls[PackageManager.PNPM] == 2
    assert api.probe.calls[PackageManager.NPM] == previous_npm_calls
    assert api.probe.calls[PackageManager.YARN] == previous_yarn_calls
    assert all(
        api.probe.calls[manager] == 1
        for manager in PackageManager
        if manager not in {PackageManager.PNPM, PackageManager.NPM, PackageManager.YARN}
    )


def test_cache_reuses_snapshot_and_refresh_reprobes_all_managers(api: ApiClient) -> None:
    first = api.client.get("/api/packages", headers=api.headers)
    calls_after_first = api.probe.calls.copy()

    cached = api.client.get("/api/packages", headers=api.headers)

    assert cached.status_code == 200
    assert cached.json()["cached"] is True
    assert api.probe.calls == calls_after_first

    refreshed = api.client.get(
        "/api/packages",
        params={"refresh": "true"},
        headers=api.headers,
    )

    assert first.status_code == 200
    assert refreshed.status_code == 200
    assert refreshed.json()["cached"] is False
    assert all(api.probe.calls[manager] == 2 for manager in PackageManager)


def test_cache_expires_and_retry_without_snapshot_does_not_probe_every_manager(
    api: ApiClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(packages_service, "CACHE_TTL_SECONDS", 0)
    first = api.client.get("/api/packages", headers=api.headers)
    expired = api.client.get("/api/packages", headers=api.headers)

    assert first.status_code == expired.status_code == 200
    assert expired.json()["cached"] is False
    assert all(api.probe.calls[manager] == 2 for manager in PackageManager)

    fresh_service = PackagesService(FakePackageProbe())
    app.dependency_overrides[get_packages_service] = lambda: fresh_service
    missing_snapshot = api.client.get(
        "/api/packages",
        params={"retry_manager": "npm"},
        headers=api.headers,
    )
    fresh_service.close()
    app.dependency_overrides[get_packages_service] = lambda: api.service

    assert missing_snapshot.status_code == 409
    assert missing_snapshot.json()["code"] == "packages_snapshot_missing"


def test_slow_manager_times_out_locally_before_page_deadline(
    api: ApiClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(packages_service, "SNAPSHOT_TIMEOUT_SECONDS", 0.08)
    api.probe.delays[PackageManager.NPM] = 0.4
    started = time.monotonic()

    response = api.client.get("/api/packages", headers=api.headers)

    elapsed = time.monotonic() - started
    assert response.status_code == 200
    assert elapsed < 0.3
    body = response.json()
    node = next(item for item in body["ecosystems"] if item["ecosystem"] == "node")
    statuses = {item["manager"]: item for item in node["managers"]}
    assert statuses["npm"]["state"] == "error"
    assert "超时" in statuses["npm"]["message"]
    assert statuses["pnpm"]["state"] == "available"
    assert len(node["packages"]) == 2


def test_missing_token_and_invalid_retry_parameters_are_rejected(api: ApiClient) -> None:
    unauthorized = api.client.get("/api/packages")
    invalid_manager = api.client.get(
        "/api/packages",
        params={"retry_manager": "not-a-manager"},
        headers=api.headers,
    )
    conflicting = api.client.get(
        "/api/packages",
        params={"refresh": "true", "retry_manager": "npm"},
        headers=api.headers,
    )

    assert unauthorized.status_code == 401
    assert unauthorized.json()["code"] == "unauthorized"
    assert invalid_manager.status_code == 422
    assert conflicting.status_code == 422
    assert conflicting.json()["code"] == "validation_error"
