# 024 — WSL 数据源

> 开卡日期：2026-12-12 ｜ 文件地图：`log.md`

## 背景与目标
1. 为 `/ports`、`/env`、`/packages` 补齐 WSL 发行版数据源，Windows 行不因 WSL 缺失、冷启动或超时而失效。
2. 每个结果行都能区分来源为 Windows 本机或指定 WSL 发行版；同名端口、变量和包不得跨发行版合并。
3. 继续保持只读边界：WSL 端口只按现有确认流程结束进程，环境变量和包不提供写操作。

## 验收标准（DoD）
做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`Tn`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 `GET /api/ports` 在 Windows 下同时返回 Windows 本机行与逐发行版的 WSL 行；每行含 `source: "windows" | "wsl"`，WSL 行含 `distro`；同一端口在多个发行版监听时保留各发行版行，不合并；WSL 缺失 / 超时只降级，不影响 Windows 行。
- [x] T3 `GET /api/env` 同时返回 Windows 本机变量与每个可用 WSL 发行版变量；每组含 `source` 与 `distro`，名称相同的变量按来源分组保留；WSL 变量沿用密钥遮罩与只读边界，密钥不能出现在普通快照中。
- [x] T4 `GET /api/packages` 同时返回 Windows 本机包与每个可用 WSL 发行版的九类管理器结果；包行与生态快照含 `source` 与 `distro`；同名包不跨来源去重；单发行版失败或超时只影响该发行版。
- [x] T5 WSL 采集固定逐发行版执行 `wsl.exe -d <distro> -e ...`，不拼接用户可控字符串，不使用 shell；每次可用发行版数据采集整体上限 3 秒；列表与快照缓存 30 秒，明确刷新绕过缓存。
- [x] T6 `/ports`、`/env`、`/packages` 在对应行或分组中显示来源 badge（`Windows` / `WSL: <发行版>`）；WSL 不可用时页面显示整块降级提示，不出现空白或整页错误。
- [x] T7 后端覆盖发行版枚举、逐发行版超时、来源隔离、端口解析、环境变量解析、包解析与缓存；前端覆盖来源 badge、Windows/WSL 分组、局部降级提示和旧快照保留。
- [x] T8 添加或更新聚焦测试，真实 Windows 实机可选验 30 秒缓存与三面板 3 秒截止；不存在 Windows/WSL 时，Linux/macOS 测试继续通过。

## 实现要点（实现期照抄这一节，不用回读 DoD）

- 新模型：通用来源字段 `source: Literal["windows", "wsl"]`，WSL 行附加 `distro: str | null`；禁止新增不受控的枚举外值。
- 端口：`WslCliProbe.list_distros(force: bool = False) -> list[str]`、`WslCliProbe.list_ports(distro: str) -> list[WslPortRow]`；发行版行最多等 3 秒，缓存 30 秒。
- 环境变量：在 `EnvVarsService` 增加按来源合并快照的入口；Windows 本机保持现有 `user/machine` 两 scope，WSL 每发行版放入独立 scope，字段名使用 `source`、`distro`。
- 包：在 `PackagesService` 增加 Windows 快照与每发行版快照合并；沿用现有 `retry_manager` 与缓存语义；WSL 每发行版失败不得替换或清空已有 Windows 行。
- WSL 命令：端口使用固定 `sh -c` / `ss` 参数读取监听表；环境变量读取固定 `env -0`；包复用固定管理器 argv，并在 `wsl.exe -d <distro> -e` 后追加固定参数。
- 错误码：新发出页面级错误时沿用现有探针错误码；WSL 单源降级不作为整页失败，不新增成功伪装为空的兼容码。

## 范围

```scope
# 优先写具体文件路径；确实整个目录才写 glob。改这里之外的文件 guard 会拦。
backend/src/app/repositories/wsl_probe.py
backend/src/app/repositories/windows_env.py
backend/src/app/repositories/package_probe.py
backend/src/app/schemas/env.py
backend/src/app/schemas/ports.py
backend/src/app/schemas/packages.py
backend/src/app/services/env_vars.py
backend/src/app/services/ports.py
backend/src/app/services/packages.py
backend/src/app/api/env.py
backend/src/app/api/ports.py
backend/src/app/api/packages.py
backend/src/app/main.py
backend/tests/test_wsl_probe.py
backend/tests/test_env_api.py
backend/tests/test_ports_api.py
backend/tests/test_packages_api.py
backend/tests/test_packages_probe.py
frontend/src/api/env.ts
frontend/src/api/ports.ts
frontend/src/api/packages.ts
frontend/src/views/EnvView.vue
frontend/src/views/PortsView.vue
frontend/src/views/PackagesView.vue
frontend/src/components/env/EnvScopePanel.vue
frontend/src/components/ports/PortsTable.vue
frontend/src/components/packages/PackagesTable.vue
frontend/src/__tests__/EnvView.spec.ts
frontend/src/__tests__/PortsView.spec.ts
frontend/src/__tests__/PackagesView.spec.ts
specs/CURRENT
specs/024-wsl-data-source/spec.md
specs/024-wsl-data-source/log.md
docs/plan/file-map.md
docs/superpowers/plans/2026-12-12-wsl-data-source.md
```

反例（等于没写范围，会被后续卡沿用而失控）：`backend/**`

## 边界用例（实现时必须想到）
1. `wsl.exe` 未安装、发行版列表为空或探针超时：三面板仍返回 Windows 数据，并在页面显示只读降级提示。
2. 同一端口被两个发行版监听：端口表保留两行，来源均为 `wsl`但 `distro` 不同；不按端口去重。
3. 多发行版中一个失败：只丢失该发行版的分组；其它发行版与 Windows 快照不受影响。
4. WSL 变量或包名含空格、中文、非 UTF-8 字节：展示解码文本，不拼接 shell 命令，不泄漏密钥明文。
5. 刷新或重试进行中再次操作：复用禁用 / 防重入规则；缓存数据或旧快照保留到新快照成功，失败只显示局部错误。
6. 来源 / 发行版字段缺失或非法：后端拒绝或降级为已知来源，不向前端伪造来源。

## 不做（明确划界）
- 不安装或启动发行版，不在本卡新增发行版管理。
- 不修改环境变量、包、系统注册表或 WSL 文件。
- 不在本卡实现跨发行版合并同名变量 / 包或端口冲突自动处置。
- 不改 `/env` 的独立 025 视觉重做范围；本卡只接通数据来源与来源展示。
- 不新增全局包管理器，不新增第三方运行时依赖。

## 验收记录

命令：`uv run python scripts/check.py`

```text
=== guard spec ===

=== guard: spec ===
[ok] specs/024-wsl-data-source: spec.md + log.md, 35 file row(s)
[ok] PROGRESS.md 16/30 lines
[ok] TROUBLESHOOTING.md 17 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/024-wsl-data-source (35 path rules)
[ok] 32 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 579 row(s) from 29 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
94 files already formatted

=== backend types ===
Success: no issues found in 55 source files

=== backend types (win32) ===
Success: no issues found in 55 source files

=== backend tests ===
409 passed, 1 skipped in 9.31s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

Test Files 24 passed (24)
Tests 130 passed (130)

All checks passed.
```
