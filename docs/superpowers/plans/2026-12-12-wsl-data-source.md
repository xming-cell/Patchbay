# WSL Data Source Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Work task-by-task in this session; preserve the existing Windows behavior and use TDD for every behavior.

**Goal:** Add Windows/WSL source grouping to ports, environment variables, and global package snapshots without making WSL failures break Windows data.

**Architecture:** Keep WSL process execution behind `WslCliProbe`, extend existing Pydantic snapshots with `source` and `distro`, and merge WSL results in services while preserving Windows results and current caches. Frontend pages add source badges and warning banners.

**Tech Stack:** FastAPI, Pydantic, psutil, Vue 3, TypeScript, Vitest, pytest.

**Spec:** `specs/024-wsl-data-source/spec.md`

## Global Constraints
- WSL execution uses `wsl.exe -d <distro> -e` with fixed argv and `shell=False`; no shell interpolation.
- Per-panel WSL collection has a 3-second overall budget and 30-second snapshot cache.
- WSL partial failure is a warning, never a page-level replacement for Windows data.
- Port, env, and package rows keep `source: "windows" | "wsl"` and WSL rows keep `distro: str`.
- No writes to environment variables, package managers, WSL files, or the Windows registry; package/port changes stay read-only except existing WSL process termination.

## Review Focus
- WSL unavailable: `source: "windows"` rows remain and a warning is visible. Test at API and view level.
- Multiple distros: same port/package/variable remains in separate distro groups rather than deduplicating by name or port. Test parsers and snapshots.
- Mixed success/failure: one distro error does not remove another distro or Windows data. Test service merging.
- Timeout: no WSL call exceeds 3 seconds and no timeout becomes a successful empty list. Test probe and service.
- Secret env: WSL ordinary snapshot is masked and reveal is never added to export JSON. Test env API.
- Fixed argv: all WSL subprocess calls use an argv list and no shell. Test runner arguments.

---

### Task 1: WSL probe and port source

**Files:**
- Modify: `backend/src/app/repositories/wsl_probe.py`
- Modify: `backend/src/app/schemas/ports.py`
- Modify: `backend/src/app/services/ports.py`
- Modify: `backend/tests/test_wsl_probe.py`
- Modify: `backend/tests/test_ports_api.py`

**Interfaces:**
- `WslCliProbe.list_distros(force: bool = False) -> list[str]`
- `WslCliProbe.list_ports(distro: str) -> list[PortRow]`
- `PortRow.source: Literal["windows", "wsl"] = "windows"`
- `PortRow.distro: str = ""`
- `PortsSnapshot.warnings: list[str] = []`

- [ ] Add backend tests for parsing `ss -ltnp/-lunp` listener rows, distro name decoding, and 30-second cache.
- [ ] Run `cd backend && uv run pytest tests/test_wsl_probe.py tests/test_ports_api.py -q`; verify the new source tests fail because fields/probe methods do not exist.
- [ ] Implement `WslCliProbe.list_distros`, `WslCliProbe.list_ports`, fixed argv execution, and 30-second cache in `wsl_probe.py`.
- [ ] Add `source`, `distro`, and `warnings` to port schemas; mark probe rows Windows and append WSL rows in `PortsService.snapshot()`.
- [ ] Run the targeted backend tests; verify both files pass.

### Task 2: Environment variable WSL source

**Files:**
- Modify: `backend/src/app/repositories/wsl_probe.py`
- Modify: `backend/src/app/schemas/env.py`
- Modify: `backend/src/app/services/env_vars.py`
- Modify: `backend/src/app/api/env.py`
- Modify: `backend/tests/test_env_api.py`

**Interfaces:**
- `WslCliProbe.read_env(distro: str) -> dict[str, str]`
- `EnvScope.source: Literal["windows", "wsl"] = "windows"`
- `EnvScope.distro: str = ""`
- `EnvSnapshot.warnings: list[str] = []`

- [ ] Add a backend API test that receives one Windows user scope and one WSL distro scope for a same-named variable; verify the WSL value is returned masked when secret.
- [ ] Run `cd backend && uv run pytest tests/test_env_api.py -q`; verify it fails because WSL groups do not exist.
- [ ] Implement fixed `env -0` reading and merge WSL scopes in `EnvVarsService.snapshot()`, without exposing plaintext in export or ordinary snapshots.
- [ ] Run the targeted env tests; verify they pass.

### Task 3: Package WSL source

**Files:**
- Modify: `backend/src/app/repositories/wsl_probe.py`
- Modify: `backend/src/app/repositories/package_probe.py`
- Modify: `backend/src/app/schemas/packages.py`
- Modify: `backend/src/app/services/packages.py`
- Modify: `backend/src/app/api/packages.py`
- Modify: `backend/tests/test_packages_api.py`
- Modify: `backend/tests/test_packages_probe.py`

**Interfaces:**
- `WslCliProbe.run(distro: str, argv: list[str], deadline: float) -> str | None`
- `PackageRow.source: Literal["windows", "wsl"] = "windows"`
- `PackageRow.distro: str = ""`
- `PackageEcosystemSnapshot.source: Literal["windows", "wsl"] = "windows"`
- `PackageEcosystemSnapshot.distro: str = ""`
- `PackagesSnapshot.warnings: list[str] = []`

- [ ] Add package tests for fixed WSL argv, npm JSON parsing, one-distro failure isolation, and repeated-name preservation across distros.
- [ ] Run `cd backend && uv run pytest tests/test_packages_probe.py tests/test_packages_api.py -q`; verify the new tests fail because package source merging is absent.
- [ ] Implement WSL package collection for the existing nine managers and merge each distro ecosystem without deduplicating names across sources.
- [ ] Preserve the existing 60-second package cache and 5-second page timeout; apply a 3-second WSL per-distro budget and 30-second WSL cache.
- [ ] Run targeted package tests; verify they pass.

### Task 4: Frontend source presentation

**Files:**
- Modify: `frontend/src/api/ports.ts`
- Modify: `frontend/src/api/env.ts`
- Modify: `frontend/src/api/packages.ts`
- Modify: `frontend/src/views/PortsView.vue`
- Modify: `frontend/src/views/EnvView.vue`
- Modify: `frontend/src/views/PackagesView.vue`
- Modify: `frontend/src/components/ports/PortsTable.vue`
- Modify: `frontend/src/components/env/EnvScopePanel.vue`
- Modify: `frontend/src/components/packages/PackagesTable.vue`
- Modify: `frontend/src/__tests__/PortsView.spec.ts`
- Modify: `frontend/src/__tests__/EnvView.spec.ts`
- Modify: `frontend/src/__tests__/PackagesView.spec.ts`

**Interfaces:**
- API types include `source: "windows" | "wsl"` and `distro: string | null`.
- Snapshots include `warnings: string[]`.
- Source badge text is exactly `Windows` or `WSL: <distro>`.

- [ ] Add view tests for WSL badge rendering, warning display when WSL is unavailable, and multiple-distro package/port/env data remaining visible.
- [ ] Run `cd frontend && pnpm vitest run src/__tests__/PortsView.spec.ts src/__tests__/EnvView.spec.ts src/__tests__/PackagesView.spec.ts`; verify the source assertions fail.
- [ ] Update API types and page/table rendering with source badges and warning banners without changing existing Windows filters or actions.
- [ ] Run targeted frontend tests; verify they pass.

### Task 5: Acceptance, file map, and card closure

**Files:**
- Modify: `specs/024-wsl-data-source/spec.md`
- Modify: `specs/024-wsl-data-source/log.md`
- Modify: `PROGRESS.md`
- Modify: `docs/plan/file-map.md`

- [ ] Run `uv run python scripts/check.py`; verify all guards, backend tests, and frontend tests pass.
- [ ] Record the complete check output in `specs/024-wsl-data-source/spec.md`.
- [ ] Replace the predicted file map entries in `specs/024-wsl-data-source/log.md` with `git diff --name-only` actual entries.
- [ ] Update `PROGRESS.md` to the final 024 status, unresolved issues, and next step.
- [ ] Commit the complete 024 card with the repository commit format and Co-authored-by trailer.
