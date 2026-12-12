"""HTTP contract for the ports endpoints, using a fake probe and a fake control."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.ports import get_ports_service
from app.core.local_auth import RuntimeInfo
from app.main import app
from app.repositories.process_control import ProcessDenied, ProcessFacts
from app.schemas.ports import AddressFamily, PortProtocol, PortRow, WslApp
from app.services.port_risk import current_user
from app.services.ports import PortsService

CURRENT = current_user()
OWNER_PID = 900_000
OWNER_PORT = 17420


class FakePortProbe:
    def __init__(self, rows: list[PortRow] | None = None, error: Exception | None = None) -> None:
        self.rows = list(rows or [])
        self.error = error

    def list_ports(self) -> list[PortRow]:
        if self.error is not None:
            raise self.error
        return list(self.rows)


class FakeWsl:
    def __init__(self) -> None:
        self.apps: dict[int, WslApp] = {}
        self.killed: list[tuple[str, int]] = []
        self.calls: list[tuple[set[int], bool]] = []
        self.distros: list[str] = []
        self.rows: dict[str, list[PortRow]] = {}
        self.error_distros: set[str] = set()

    def list_distros(
        self,
        *,
        force: bool = False,
        deadline: float | None = None,
    ) -> list[str]:
        return list(self.distros)

    def list_ports(
        self,
        distro: str,
        *,
        force: bool = False,
        deadline: float | None = None,
    ) -> list[PortRow]:
        if distro in self.error_distros:
            raise OSError("wsl timeout")
        return list(self.rows.get(distro, []))

    def snapshot(self, ports: set[int], *, force: bool = False) -> dict[int, WslApp]:
        self.calls.append((set(ports), force))
        return {port: app for port, app in self.apps.items() if port in ports}

    def kill(self, distro: str, pid: int) -> bool:
        self.killed.append((distro, pid))
        return True


class FakeProcessControl:
    def __init__(self) -> None:
        self.facts: dict[int, ProcessFacts | None] = {}
        self.terminated: list[int] = []
        self.denied = False

    def inspect(self, pid: int) -> ProcessFacts | None:
        return self.facts.get(pid)

    def terminate(self, pid: int) -> None:
        if self.denied:
            raise ProcessDenied
        self.terminated.append(pid)


def facts(
    *,
    pid: int = 5001,
    name: str = "node",
    username: str = CURRENT,
    ppid: int | None = 1,
    create_time: float = 100.0,
    restricted: bool = False,
) -> ProcessFacts:
    return ProcessFacts(
        pid=pid,
        name=name,
        cmdline="node server.js",
        exe="/home/dev/projects/project4/server.js",
        username=username,
        ppid=ppid,
        parent_name="bash",
        create_time=create_time,
        restricted=restricted,
    )


@dataclass
class ApiClient:
    client: TestClient
    headers: dict[str, str]
    probe: FakePortProbe
    control: FakeProcessControl
    wsl: FakeWsl


def make_row(
    port: int,
    protocol: PortProtocol,
    *,
    pid: int | None = 4321,
    process_name: str = "node",
    cmdline: str = "node server.js",
    exe: str = "/home/dev/projects/project4/server.js",
    username: str = CURRENT,
    create_time: float = 100.0,
    restricted: bool = False,
    family: AddressFamily = AddressFamily.IPV4,
    address: str = "127.0.0.1",
    source: str = "windows",
    distro: str = "",
) -> PortRow:
    return PortRow(
        port=port,
        protocol=protocol,
        family=family,
        address=address,
        pid=pid,
        process_name=process_name,
        cmdline=cmdline,
        exe=exe,
        username=username,
        create_time=create_time,
        restricted=restricted,
        source=source,
        distro=distro,
    )


@pytest.fixture()
def api(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[ApiClient]:
    monkeypatch.setenv("PATCHBAY_HOME", str(tmp_path))
    app.dependency_overrides.clear()
    probe = FakePortProbe()
    control = FakeProcessControl()
    wsl = FakeWsl()
    app.dependency_overrides[get_ports_service] = lambda: PortsService(
        probe, control, owner_pid=OWNER_PID, owner_port=OWNER_PORT, wsl=wsl
    )
    with TestClient(app) as client:
        runtime = RuntimeInfo.model_validate_json(
            (tmp_path / "runtime.json").read_text(encoding="utf-8")
        )
        headers = {"Authorization": f"Bearer {runtime.token}"}
        yield ApiClient(client=client, headers=headers, probe=probe, control=control, wsl=wsl)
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


def test_rows_carry_identity_fields_and_a_server_side_verdict(api: ApiClient) -> None:
    api.probe.rows = [
        make_row(3000, PortProtocol.TCP),
        make_row(80, PortProtocol.TCP),
        make_row(
            8443,
            PortProtocol.TCP,
            pid=7,
            process_name="svchost.exe",
            exe="C:/Windows/system32/svchost.exe",
        ),
        make_row(
            445,
            PortProtocol.TCP,
            pid=None,
            process_name="",
            cmdline="",
            username="",
            restricted=True,
        ),
    ]

    response = api.client.get("/api/ports", headers=api.headers)

    assert response.status_code == 200
    rows = {row["port"]: row for row in response.json()["rows"]}
    assert rows[3000]["risk_level"] == "safe"
    assert rows[3000]["username"] == CURRENT
    assert rows[3000]["create_time"] == 100.0
    assert rows[3000]["exe"] == "/home/dev/projects/project4/server.js"
    assert rows[80]["risk_level"] == "caution"
    assert rows[8443]["risk_level"] == "blocked"
    assert rows[445]["risk_level"] == "blocked"
    assert rows[445]["risk_reason"]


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


def test_kill_terminates_the_listed_process(api: ApiClient) -> None:
    api.control.facts[5001] = facts(pid=5001, create_time=100.0)

    response = api.client.post(
        "/api/ports/kill",
        json={"pid": 5001, "create_time": 100.0},
        headers=api.headers,
    )

    assert response.status_code == 200
    assert response.json() == {"pid": 5001, "killed": True}
    assert api.control.terminated == [5001]


def test_kill_is_idempotent_when_the_process_is_already_gone(api: ApiClient) -> None:
    response = api.client.post(
        "/api/ports/kill",
        json={"pid": 5001, "create_time": 100.0},
        headers=api.headers,
    )

    assert response.status_code == 200
    assert response.json() == {"pid": 5001, "killed": False}
    assert api.control.terminated == []


def test_kill_rejects_a_reused_pid(api: ApiClient) -> None:
    api.control.facts[5001] = facts(pid=5001, create_time=200.0)

    response = api.client.post(
        "/api/ports/kill",
        json={"pid": 5001, "create_time": 100.0},
        headers=api.headers,
    )

    assert response.status_code == 409
    assert response.json()["code"] == "port_process_changed"
    assert api.control.terminated == []


def test_kill_refuses_a_system_process(api: ApiClient) -> None:
    api.control.facts[4] = facts(pid=4, create_time=100.0)

    response = api.client.post(
        "/api/ports/kill",
        json={"pid": 4, "create_time": 100.0},
        headers=api.headers,
    )

    assert response.status_code == 403
    assert response.json()["code"] == "port_process_blocked"
    assert "系统关键进程" in response.json()["message"]
    assert api.control.terminated == []


def test_kill_refuses_a_patchbay_child(api: ApiClient) -> None:
    api.control.facts[5001] = facts(pid=5001, ppid=OWNER_PID)

    response = api.client.post(
        "/api/ports/kill",
        json={"pid": 5001, "create_time": 100.0},
        headers=api.headers,
    )

    assert response.status_code == 403
    assert response.json()["code"] == "port_process_blocked"
    assert api.control.terminated == []


def test_kill_reports_a_denied_terminate(api: ApiClient) -> None:
    api.control.facts[5001] = facts(pid=5001)
    api.control.denied = True

    response = api.client.post(
        "/api/ports/kill",
        json={"pid": 5001, "create_time": 100.0},
        headers=api.headers,
    )

    assert response.status_code == 403
    assert response.json()["code"] == "port_kill_denied"


def test_kill_requires_the_instance_create_time(api: ApiClient) -> None:
    response = api.client.post(
        "/api/ports/kill",
        json={"pid": 5001},
        headers=api.headers,
    )

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"


def test_kill_rejects_an_unknown_field(api: ApiClient) -> None:
    api.control.facts[5001] = facts(pid=5001)

    response = api.client.post(
        "/api/ports/kill",
        json={"pid": 5001, "create_time": 100.0, "force": True},
        headers=api.headers,
    )

    assert response.status_code == 422


def test_kill_without_token_is_rejected(api: ApiClient) -> None:
    response = api.client.post("/api/ports/kill", json={"pid": 5001, "create_time": 100.0})

    assert response.status_code == 401


def relay_row(port: int) -> PortRow:
    return make_row(
        port,
        PortProtocol.TCP,
        pid=5150,
        process_name="wslrelay.exe",
        exe="C:/Windows/System32/wslrelay.exe",
        username=CURRENT,
        restricted=True,
    )


def wsl_app(*, pid: int = 1070, username: str = CURRENT) -> WslApp:
    return WslApp(
        distro="Ubuntu-24.04",
        pid=pid,
        name="dsh",
        cmdline="node /home/dev/.npm-global/bin/dsh --profile web --port 3080",
        exe="/usr/local/bin/node",
        username=username,
    )


def test_self_port_row_points_to_exit(api: ApiClient) -> None:
    api.probe.rows = [make_row(OWNER_PORT, PortProtocol.TCP)]

    response = api.client.get("/api/ports", headers=api.headers)

    row = response.json()["rows"][0]
    assert row["is_self"] is True
    assert row["risk_level"] == "blocked"
    assert "退出并释放" in row["risk_reason"]


def test_kill_own_pid_is_rejected_with_self_exit(api: ApiClient) -> None:
    api.control.facts[OWNER_PID] = facts(pid=OWNER_PID)

    response = api.client.post(
        "/api/ports/kill",
        json={"pid": OWNER_PID, "create_time": 100.0},
        headers=api.headers,
    )

    assert response.status_code == 403
    assert response.json()["code"] == "port_self_exit"
    assert api.control.terminated == []


def test_kill_allows_a_restricted_current_user_process(api: ApiClient) -> None:
    api.control.facts[5001] = facts(pid=5001, restricted=True, create_time=0.0)

    response = api.client.post(
        "/api/ports/kill",
        json={"pid": 5001, "create_time": 0.0},
        headers=api.headers,
    )

    assert response.status_code == 200
    assert response.json() == {"pid": 5001, "killed": True}
    assert api.control.terminated == [5001]


def test_kill_skips_the_time_check_when_create_time_is_unknown(api: ApiClient) -> None:
    api.control.facts[5001] = facts(pid=5001, restricted=True, create_time=0.0)

    response = api.client.post(
        "/api/ports/kill",
        json={"pid": 5001, "create_time": 100.0},
        headers=api.headers,
    )

    assert response.status_code == 200
    assert response.json()["killed"] is True


def test_kill_denied_message_says_administrator(api: ApiClient) -> None:
    api.control.facts[5001] = facts(pid=5001)
    api.control.denied = True

    response = api.client.post(
        "/api/ports/kill",
        json={"pid": 5001, "create_time": 100.0},
        headers=api.headers,
    )

    assert response.status_code == 403
    assert "需要管理员权限" in response.json()["message"]


def test_snapshot_adds_separate_wsl_rows_and_preserves_windows_rows(api: ApiClient) -> None:
    api.probe.rows = [make_row(3000, PortProtocol.TCP, pid=4321)]
    api.wsl.distros = ["Ubuntu-24.04", "Debian"]
    api.wsl.rows = {
        "Ubuntu-24.04": [
            make_row(
                3000,
                PortProtocol.TCP,
                pid=1070,
                process_name="node",
                source="wsl",
                distro="Ubuntu-24.04",
            ),
        ],
        "Debian": [
            make_row(
                3000,
                PortProtocol.TCP,
                pid=2088,
                process_name="python",
                source="wsl",
                distro="Debian",
            ),
        ],
    }

    response = api.client.get("/api/ports", headers=api.headers)

    assert response.status_code == 200
    rows = response.json()["rows"]
    assert [(row["source"], row["distro"], row["pid"]) for row in rows] == [
        ("windows", "", 4321),
        ("wsl", "Ubuntu-24.04", 1070),
        ("wsl", "Debian", 2088),
    ]


def test_snapshot_keeps_windows_rows_when_one_wsl_distro_fails(api: ApiClient) -> None:
    api.probe.rows = [make_row(3000, PortProtocol.TCP, pid=4321)]
    api.wsl.distros = ["Ubuntu-24.04", "Debian"]
    api.wsl.error_distros = {"Debian"}
    api.wsl.rows = {
        "Ubuntu-24.04": [
            make_row(
                3000,
                PortProtocol.TCP,
                pid=1070,
                process_name="node",
                source="wsl",
                distro="Ubuntu-24.04",
            ),
        ],
    }

    response = api.client.get("/api/ports", headers=api.headers)

    assert response.status_code == 200
    body = response.json()
    assert [row["source"] for row in body["rows"]] == ["windows", "wsl"]
    assert any("Debian" in warning for warning in body["warnings"])


def test_relay_row_reports_the_inner_wsl_app(api: ApiClient) -> None:
    api.probe.rows = [relay_row(3080)]
    api.wsl.apps[3080] = wsl_app()

    response = api.client.get("/api/ports", headers=api.headers)

    row = response.json()["rows"][0]
    assert row["is_wsl_relay"] is True
    assert row["wsl"]["distro"] == "Ubuntu-24.04"
    assert row["wsl"]["name"] == "dsh"
    assert row["risk_level"] == "safe"


def test_relay_row_without_a_mapping_is_caution(api: ApiClient) -> None:
    api.probe.rows = [relay_row(3080)]

    response = api.client.get("/api/ports", headers=api.headers)

    row = response.json()["rows"][0]
    assert row["wsl"] is None
    assert row["risk_level"] == "caution"
    assert "未识别" in row["risk_reason"]


def test_wsl_kill_rechecks_the_port_then_stops_the_inner_pid(api: ApiClient) -> None:
    api.wsl.apps[3080] = wsl_app()

    response = api.client.post(
        "/api/ports/wsl-kill",
        json={"distro": "Ubuntu-24.04", "pid": 1070, "port": 3080},
        headers=api.headers,
    )

    assert response.status_code == 200
    assert response.json() == {"distro": "Ubuntu-24.04", "pid": 1070, "killed": True}
    assert api.wsl.killed == [("Ubuntu-24.04", 1070)]
    assert api.wsl.calls[-1] == ({3080}, True)


def test_wsl_kill_rejects_a_changed_pid(api: ApiClient) -> None:
    api.wsl.apps[3080] = wsl_app(pid=1071)

    response = api.client.post(
        "/api/ports/wsl-kill",
        json={"distro": "Ubuntu-24.04", "pid": 1070, "port": 3080},
        headers=api.headers,
    )

    assert response.status_code == 409
    assert response.json()["code"] == "port_process_changed"


def test_wsl_kill_rejects_an_unknown_port(api: ApiClient) -> None:
    response = api.client.post(
        "/api/ports/wsl-kill",
        json={"distro": "Ubuntu-24.04", "pid": 1070, "port": 3080},
        headers=api.headers,
    )

    assert response.status_code == 409


def test_wsl_kill_without_a_probe_returns_503(api: ApiClient) -> None:
    app.dependency_overrides[get_ports_service] = lambda: PortsService(
        api.probe, api.control, owner_pid=OWNER_PID
    )

    response = api.client.post(
        "/api/ports/wsl-kill",
        json={"distro": "Ubuntu-24.04", "pid": 1070, "port": 3080},
        headers=api.headers,
    )

    assert response.status_code == 503
    assert response.json()["code"] == "port_wsl_unavailable"


def test_wsl_kill_without_token_is_rejected(api: ApiClient) -> None:
    response = api.client.post(
        "/api/ports/wsl-kill",
        json={"distro": "Ubuntu-24.04", "pid": 1070, "port": 3080},
    )

    assert response.status_code == 401
