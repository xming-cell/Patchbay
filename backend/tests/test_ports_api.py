"""HTTP contract for the ports endpoint, using a fake probe."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.ports import get_ports_service
from app.core.local_auth import RuntimeInfo
from app.main import app
from app.schemas.ports import AddressFamily, PortProtocol, PortRow
from app.services.ports import PortsService


class FakePortProbe:
    def __init__(self, rows: list[PortRow] | None = None, error: Exception | None = None) -> None:
        self.rows = list(rows or [])
        self.error = error

    def list_ports(self) -> list[PortRow]:
        if self.error is not None:
            raise self.error
        return list(self.rows)


@dataclass
class ApiClient:
    client: TestClient
    headers: dict[str, str]
    probe: FakePortProbe


def make_row(
    port: int,
    protocol: PortProtocol,
    *,
    pid: int | None = 4321,
    process_name: str = "node",
    cmdline: str = "node server.js",
    restricted: bool = False,
    family: AddressFamily = AddressFamily.IPV4,
    address: str = "127.0.0.1",
) -> PortRow:
    return PortRow(
        port=port,
        protocol=protocol,
        family=family,
        address=address,
        pid=pid,
        process_name=process_name,
        cmdline=cmdline,
        restricted=restricted,
    )


@pytest.fixture()
def api(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[ApiClient]:
    monkeypatch.setenv("PATCHBAY_HOME", str(tmp_path))
    app.dependency_overrides.clear()
    probe = FakePortProbe()
    app.dependency_overrides[get_ports_service] = lambda: PortsService(probe)
    with TestClient(app) as client:
        runtime = RuntimeInfo.model_validate_json(
            (tmp_path / "runtime.json").read_text(encoding="utf-8")
        )
        headers = {"Authorization": f"Bearer {runtime.token}"}
        yield ApiClient(client=client, headers=headers, probe=probe)
    app.dependency_overrides.clear()


def test_snapshot_sorts_by_port_and_keeps_v4_v6_rows(api: ApiClient) -> None:
    api.probe.rows = [
        make_row(3000, PortProtocol.TCP, family=AddressFamily.IPV6, address="::"),
        make_row(5432, PortProtocol.TCP, process_name="postgres", cmdline="postgres -D data"),
        make_row(3000, PortProtocol.TCP, family=AddressFamily.IPV4, address="0.0.0.0"),
    ]

    response = api.client.get("/api/ports", headers=api.headers)

    assert response.status_code == 200
    body = response.json()
    assert body["supported"] is True
    assert body["platform"]
    assert body["generated_at"]
    assert [row["port"] for row in body["rows"]] == [3000, 3000, 5432]
    assert [row["address"] for row in body["rows"][:2]] == ["0.0.0.0", "::"]
    assert body["rows"][2]["process_name"] == "postgres"


def test_restricted_row_is_kept_when_the_process_cannot_be_read(api: ApiClient) -> None:
    api.probe.rows = [
        make_row(445, PortProtocol.TCP, pid=None, process_name="", cmdline="", restricted=True),
    ]

    response = api.client.get("/api/ports", headers=api.headers)

    assert response.status_code == 200
    row = response.json()["rows"][0]
    assert row["pid"] is None
    assert row["process_name"] == ""
    assert row["restricted"] is True


def test_empty_probe_returns_empty_rows(api: ApiClient) -> None:
    response = api.client.get("/api/ports", headers=api.headers)

    assert response.status_code == 200
    assert response.json()["rows"] == []


def test_probe_failure_returns_503(api: ApiClient) -> None:
    api.probe.error = OSError("permission denied")

    response = api.client.get("/api/ports", headers=api.headers)

    assert response.status_code == 503
    assert response.json()["code"] == "ports_probe_failed"
    assert "permission denied" in response.json()["message"]


def test_missing_token_is_rejected(api: ApiClient) -> None:
    response = api.client.get("/api/ports")

    assert response.status_code == 401
