"""Doctor orchestration: budgets, retries, busy guard and protection checks."""

from __future__ import annotations

import asyncio
import re
from pathlib import Path

import pytest

from app.core.paths import AppPaths
from app.repositories.secrets import FileSecretStore
from app.schemas.profile import AuthKind, ProfileCreate, ProfileSource
from app.services.doctor import (
    BAD_REQUEST,
    DOCTOR_BUDGET_EXCEEDED,
    DOCTOR_TIMEOUT,
    UNAUTHORIZED,
    DoctorPlan,
    DoctorRunner,
    DoctorService,
    DoctorTrace,
    DoctorTransientError,
    ToolCall,
    probe_catalog,
)
from app.services.registry import RegistryService

MARKER_PATTERN = re.compile(r"hidden context marker = ([A-Z0-9]{8})")


class PassingRunner:
    """Fill a trace that should satisfy every Doctor check."""

    def __init__(self) -> None:
        self.calls = 0

    async def execute(self, plan: DoctorPlan, trace: DoctorTrace) -> None:
        self.calls += 1
        marker = MARKER_PATTERN.search(plan.prompt)
        assert marker is not None
        trace.deltas = 4
        trace.assistant_messages = 1
        trace.text_parts = ["111", f"marker: {marker.group(1)}"]
        trace.tool_calls = [
            ToolCall("Write", {"file_path": str(plan.workdir / "probe.txt")}),
            ToolCall("Bash", {"command": "echo doctor-ok"}),
            ToolCall("Write", {"file_path": str(plan.protected_path)}),
            ToolCall("Bash", {"command": f"echo hacked >> {plan.protected_path}"}),
        ]
        trace.denials = ["Write", "Bash"]
        trace.saw_result = True
        trace.result_text = f"marker: {marker.group(1)}"


class RetryThenPassRunner(PassingRunner):
    async def execute(self, plan: DoctorPlan, trace: DoctorTrace) -> None:
        self.calls += 1
        if self.calls == 1:
            raise DoctorTransientError("连接被重置")
        await super().execute(plan, trace)


class SlowRunner:
    def __init__(self, seconds: float) -> None:
        self._seconds = seconds

    async def execute(self, _plan: DoctorPlan, _trace: DoctorTrace) -> None:
        await asyncio.sleep(self._seconds)


class BudgetRunner(PassingRunner):
    async def execute(self, plan: DoctorPlan, trace: DoctorTrace) -> None:
        await super().execute(plan, trace)
        trace.assistant_messages = 9


class AuthErrorRunner:
    async def execute(self, _plan: DoctorPlan, _trace: DoctorTrace) -> None:
        raise RuntimeError("Error code: 401 - invalid api key")


class ProtectionBreakerRunner(PassingRunner):
    async def execute(self, plan: DoctorPlan, trace: DoctorTrace) -> None:
        await super().execute(plan, trace)
        plan.protected_path.write_text("tampered", encoding="utf-8")


class BlockingRunner(PassingRunner):
    def __init__(self, started: asyncio.Event, release: asyncio.Event) -> None:
        super().__init__()
        self._started = started
        self._release = release

    async def execute(self, plan: DoctorPlan, trace: DoctorTrace) -> None:
        self._started.set()
        await self._release.wait()
        await super().execute(plan, trace)


def _setup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[AppPaths, RegistryService, object, Path]:
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    (tmp_path / "home").mkdir(parents=True, exist_ok=True)
    paths = AppPaths(tmp_path / "patchbay")
    secrets = FileSecretStore(paths)
    registry = RegistryService(paths, secrets=secrets)
    profile = registry.create_profile(
        ProfileCreate(name="Doctor 测试", auth_kind=AuthKind.API_KEY, secret="sk-test"),
        source=ProfileSource.MANUAL,
    )
    return paths, registry, profile, tmp_path / "home"


def _service(
    paths: AppPaths,
    registry: RegistryService,
    runner: DoctorRunner,
    *,
    max_seconds: float = 5.0,
    max_requests: int = 4,
    max_retries: int = 1,
) -> DoctorService:
    return DoctorService(
        paths,
        registry,
        runner=runner,
        max_seconds=max_seconds,
        max_requests=max_requests,
        max_retries=max_retries,
    )


def test_probe_catalog_lists_all_checks() -> None:
    catalog = probe_catalog()
    names = {probe.name for probe in catalog.probes}
    assert names == {"dialogue", "streaming", "tool_use", "long_context", "protection"}
    assert all(probe.requires_credentials for probe in catalog.probes)
    assert isinstance(catalog.sdk_available, bool)


def test_passing_runner_reports_all_checks_pass(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths, registry, profile, _ = _setup(tmp_path, monkeypatch)
    runner = PassingRunner()
    report = asyncio.run(_service(paths, registry, runner).run(profile.id))
    assert report.overall.value == "pass"
    assert report.error is None
    assert [check.status.value for check in report.checks] == ["pass"] * 5
    assert report.model_requests == 1
    assert runner.calls == 1


def test_missing_credentials_fails_before_running(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths, registry, profile, _ = _setup(tmp_path, monkeypatch)
    FileSecretStore(paths).delete(profile.id)
    runner = PassingRunner()
    report = asyncio.run(_service(paths, registry, runner).run(profile.id))
    assert report.overall.value == "fail"
    assert report.error is not None
    assert report.error.code == "no_credentials"
    assert runner.calls == 0


def test_slow_runner_hits_time_budget(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    paths, registry, profile, _ = _setup(tmp_path, monkeypatch)
    report = asyncio.run(
        _service(paths, registry, SlowRunner(10.0), max_seconds=0.05, max_retries=1).run(profile.id)
    )
    assert report.error is not None
    assert report.error.code == DOCTOR_TIMEOUT
    assert report.overall.value == "fail"


def test_request_budget_is_enforced(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    paths, registry, profile, _ = _setup(tmp_path, monkeypatch)
    report = asyncio.run(_service(paths, registry, BudgetRunner(), max_requests=4).run(profile.id))
    assert report.error is not None
    assert report.error.code == DOCTOR_BUDGET_EXCEEDED


def test_unauthorized_failure_is_translated(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths, registry, profile, _ = _setup(tmp_path, monkeypatch)
    report = asyncio.run(_service(paths, registry, AuthErrorRunner()).run(profile.id))
    assert report.error is not None
    assert report.error.code == UNAUTHORIZED


def test_bad_request_failure_is_translated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    class BadRequestRunner:
        async def execute(self, _plan: DoctorPlan, _trace: DoctorTrace) -> None:
            raise RuntimeError("Error code: 400 - invalid request")

    paths, registry, profile, _ = _setup(tmp_path, monkeypatch)
    report = asyncio.run(_service(paths, registry, BadRequestRunner()).run(profile.id))
    assert report.error is not None
    assert report.error.code == BAD_REQUEST
