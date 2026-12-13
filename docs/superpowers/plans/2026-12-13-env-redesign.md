# Environment Page Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Redesign `/env` as a compact, searchable, keyboard-accessible environment-variable page with safe PATH and secret handling.

**Architecture:** Extend the typed environment API/service/repository models, retaining the current local-auth and read-only design. Rework the existing Vue view and row components around shared page components; add one focused PATH details component.

**Tech Stack:** Python 3.12, FastAPI, Pydantic, pytest; Vue 3, TypeScript, Vitest.

**Spec:** `specs/025-env-redesign/spec.md`; design: `docs/superpowers/specs/2026-12-13-env-redesign-design.md`

## Global Constraints

- The page remains read-only; “open directory” only opens a folder and never mutates environment variables.
- Windows PATH is semicolon-delimited; WSL PATH is colon-delimited.
- Existence checks share a 500ms monotonic-time budget; unresolved entries use `null`.
- Snapshot/export secrets and expanded values remain masked; explicit reveal expires after 60 seconds.
- No new runtime dependencies; API errors remain `{code, message}`.

## Review Focus

- A PATH snapshot must not leak a secret value through `expanded_value` or entries; covered by service/export and API serialization tests.
- WSL PATH delimiters and paths must not be interpreted as Windows local paths; covered by service source-specific tests.
- Slow path probes must not block later page data indefinitely; covered by a blocked-probe test that verifies the snapshot returns within its budget.
- Shell metacharacters in a path must remain a single argument; covered by API/repository argv test.
- Scope switches and refreshes must immediately discard old revealed text; covered by frontend interaction tests.

---

### Task 1: Type and generate environment metadata

**Files:**
- Modify: `backend/src/app/schemas/env.py`
- Modify: `backend/src/app/repositories/windows_env.py`
- Modify: `backend/src/app/services/env_vars.py`
- Test: `backend/tests/test_env_vars.py`
- Test: `backend/tests/test_env_api.py`

**Interfaces:**
- `PathEntry(raw: str, expanded: str, duplicate: bool, exists: bool | None)`
- `EnvVariable` adds `expanded_value: str` and `registry_type: str | None`.
- `RawEnvVar` adds `registry_type: str | None = None`.
- `split_path(value, lookup, source, deadline) -> tuple[list[PathEntry], int]`.

- [x] Add failing tests for registry-type propagation, secret expanded-value masking, platform-specific PATH separators, duplicate detection, and exhausted existence budget.
- [x] Run `cd backend; uv run pytest tests/test_env_vars.py -q` and verify the new assertions fail on the missing metadata/behavior.
- [x] Implement the schema/source/service interfaces; use `ntpath.normcase/normpath` for duplicate keys and one monotonic 500ms budget for directory checks.
- [x] Run the focused backend tests and verify all metadata and existing masking behavior pass.

### Task 2: Add safe open-directory API

**Files:**
- Modify: `backend/src/app/schemas/env.py`
- Modify: `backend/src/app/repositories/windows_env.py`
- Modify: `backend/src/app/services/env_vars.py`
- Modify: `backend/tests/support.py`
- Modify: `backend/src/app/api/env.py`
- Test: `backend/tests/test_env_api.py`

**Interfaces:**
- `OpenPathRequest(path: str, source: EnvSourceName, distro: str = "")`.
- `POST /api/env/open-path` returns `OpenPathResult(opened: bool, message: str)`.
- `EnvVarsService.open_path(path, source, distro) -> OpenPathResult`.

- [x] Add failing API tests for a Windows path with spaces/shell metacharacters, WSL POSIX-to-UNC conversion, unsupported hosts, and invalid path inputs.
- [x] Run `cd backend; uv run pytest tests/test_env_api.py -q` and verify the route/behavior failures.
- [x] Implement absolute-directory validation and fixed explorer argv with `shell=False`; convert only absolute WSL paths to the distro UNC root.
- [x] Run the focused API tests and verify no shell invocation occurs and failures use the standard API error shape.

### Task 3: Redesign the page and PATH details

**Files:**
- Modify: `frontend/src/api/env.ts`
- Modify: `frontend/src/views/EnvView.vue`
- Modify: `frontend/src/components/env/EnvScopePanel.vue`
- Modify: `frontend/src/components/env/EnvVarRow.vue`
- Create: `frontend/src/components/env/EnvPathEntries.vue`
- Create: `frontend/src/components/env/EnvVariableDetails.vue`
- Test: `frontend/src/__tests__/EnvView.spec.ts`

**Interfaces:**
- API `EnvVariable`/`PathEntry` types match the new backend schema; `openEnvPath(path, source, distro)` calls the authenticated API.
- `EnvPathEntries` receives typed entries and emits copy/open actions.
- The view owns scope, search, filters, reveal values/timers, refresh and result count; the panel owns at-most-one expanded row.

- [x] Add failing user-visible tests for count/search across name/raw/expanded value, secret/path/override filters, one detail row, collapsed PATH summary, status labels and copy/open controls.
- [x] Run `cd frontend; pnpm vitest run src/__tests__/EnvView.spec.ts` and confirm failures are behavioral.
- [x] Implement the 44px table, 240px name column, 88px action column, sticky header, responsive wrapping, and scoped PATH details while retaining existing header/state/tutorial flows.
- [x] Run the focused frontend tests and verify the new interactions and keyboard-operable controls.

### Task 4: Secure reveal lifecycle and complete verification

**Files:**
- Modify: `frontend/src/views/EnvView.vue`
- Modify: `frontend/src/components/env/EnvVarRow.vue`
- Test: `frontend/src/__tests__/EnvView.spec.ts`
- Modify: `specs/025-env-redesign/spec.md`
- Modify: `specs/025-env-redesign/log.md`
- Modify: `specs/CURRENT`
- Modify: `docs/plan/file-map.md`
- Modify: `PROGRESS.md`

- [x] Add failing tests that secret copy is disabled until reveal, revealed secrets auto-hide after 60 seconds, and scope switching/refresh clears plaintext.
- [x] Run the focused frontend test and verify these assertions fail before implementation.
- [x] Implement a single reveal-expiry timer and clear reveal state before scope changes and refresh; disable secret copy until revealed.
- [x] Run the focused frontend test and verify the secret lifecycle.
- [x] Run `uv run python scripts/check.py`; update the DoD, actual file map, progress snapshot and complete output in the spec only after the command exits 0.
