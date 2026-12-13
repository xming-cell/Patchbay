# `/env` Redesign

## Intent
Make the Windows/WSL environment-variable page readable at a glance and safer for inspecting/copying secrets, without changing its read-only contract.

## Goals and non-goals
- Present scope counts, search/filter, a compact sticky table, one expanded detail row, and a collapsed PATH summary with entry details.
- Supply typed registry, expanded-value, duplicate, and existence metadata from the existing API.
- Gate secret copying behind reveal; clear plaintext on scope changes/refresh and hide it after 60 seconds.
- Keep export masked and all environment/registry data read-only. No edit, repair, dependency, or unrelated page changes.

## Approaches
- **Chosen — extend existing API and page:** add only the metadata and open-directory route needed by the redesign; keep `PageHeader`, `PageState`, the API/service/repository layering, and current view/component boundaries. This supports real registry types and path status without duplicating business rules in Vue.
- **Rejected — frontend-only redesign:** it cannot reliably know registry value types or directory existence and would have to infer backend facts.
- **Rejected — replace the whole environment page/API:** would duplicate already working auth, masked export, reveal, WSL grouping, and tutorial behavior, increasing regression risk.

## Design calls
- Windows PATH uses `;`, WSL PATH uses `:`. Duplicate detection compares normalized expanded entries case-insensitively.
- An unknown registry type is represented as a readable type name; WSL registry type is `null`.
- Local PATH existence is `true`/`false` only when checked within one 500ms total budget; unresolved, WSL, and UNC paths remain `null` to avoid a remote stat blocking the snapshot.
- `POST /api/env/open-path` uses a validated request and a fixed explorer executable with `shell=False`, returning `{opened, message}`. WSL absolute paths become `\\wsl.localhost\<distro>\...`; the UI never constructs a command line.
- Secret values and expanded values stay masked in snapshots and exports; plaintext is held only after explicit reveal and cleared on scope change, refresh, or 60-second timeout.

## Constraints
- Keep the existing Windows/WSL source model, local token authentication, and `{code, message}` API error shape.
- Preserve `PageHeader`/`PageState` and keyboard-accessible native controls.
- Meet the measurable targets in `specs/025-env-redesign/spec.md`.
