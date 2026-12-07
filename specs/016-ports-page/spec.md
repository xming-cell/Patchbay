# 016 — /ports 端口页：监听端口只读列表 + rail 扩到五项

> 开卡日期：2026-12-07 ｜ 文件地图：`log.md`

## 背景与目标

1. v2 的第一张能力卡：`/ports` 一次拉全量监听端口（TCP/UDP、v4/v6），按端口排序，列出 端口 / 协议 / 地址 / PID / 进程名 / 命令行，只读，不写任何系统状态。
2. 左 rail 从 2 项扩到 5 项（AI / 环境变量 / 端口 / 全局包 / 工具配置），本卡把入口与路由一次补齐；`/packages`、`/tool-config` 由 018 / 019 落地，本卡先给共用占位页，避免 rail 里出现死链。
3. 详情侧栏、父进程、可结束判定与结束进程都在 017；本卡只做到「列表 + 筛选 + 状态四件套」。

## 验收标准（DoD）

做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`Tn`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 `GET /api/ports`（需本地 token）返回 `{supported, platform, generated_at, rows}`；row 字段为 `port / protocol / family / address / pid / process_name / cmdline / restricted`；rows 按 port 升序（同端口按协议、地址）；无 token 返回 401
- [x] T3 采集正确且单行失败不拖垮整页：TCP 只取 LISTEN、UDP 取已绑定（port≠0），v4/v6 都保留；同一端口 v4/v6 各一行不合并；进程信息读不到时该行仍返回（`restricted=true`，process_name/cmdline 留空，接口 200）；探针整体失败返回 503 + `{code:"ports_probe_failed"}`；用真实 socket 自测（bind 127.0.0.1:0 + listen）能在结果中看到该端口且 pid 为本测试进程
- [x] T4 `/ports` 渲染表格六列：端口 / 协议 / 地址 / PID / 进程 / 命令行；IPv6 地址显示为 `[::]` 形式；端口与地址用 mono；页头含「端口」+「只读」徽标 + 一句说明 + 刷新按钮与「上次刷新 HH:MM:SS」；rail 五项按 AI / 环境变量 / 端口 / 全局包 / 工具配置 排列（图标 Bot / Braces / Network / Package / Wrench），点「端口」进入 `/ports`，`/packages` 与 `/tool-config` 打开的是可读占位页而不是重定向回 `/ai`
- [x] T5 状态四件套可读：加载骨架（不是空白）、空态「没有发现监听端口」+ 刷新、错误 banner + 重试、单行受限显示「受限」badge；刷新进行中按钮禁用防重入；401 也走错误 banner，不渲染空表
- [x] T6 筛选在前端完成：搜索匹配端口 / PID / 进程名 / 命令行；协议筛选 全部 / TCP / UDP；切换筛选不清空已加载数据；无匹配显示「没有匹配的端口」并可一键清空搜索（与「本机没有监听端口」区分）
- [x] T7 psutil 进入依赖：`backend/pyproject.toml` 运行时依赖加 `psutil`、开发依赖加 `types-psutil`（理由：Windows 上 `net_connections` 直接带 pid，避免解析 netstat 文本），`uv.lock` 同步；`check.py` 的 win32 与 linux 两套 mypy 均通过
- [x] T8 打开耗时实测：本机（WSL 真实网卡）`PortsService.snapshot()` 连续 3 次均 ≤1s，耗时记入「验收记录」

## 范围

```scope
backend/src/app/schemas/ports.py
backend/src/app/repositories/port_probe.py
backend/src/app/services/ports.py
backend/src/app/api/ports.py
backend/src/app/main.py
backend/tests/test_ports_probe.py
backend/tests/test_ports_api.py
backend/pyproject.toml
backend/uv.lock

frontend/src/api/ports.ts
frontend/src/components/ports/PortsTable.vue
frontend/src/views/PortsView.vue
frontend/src/views/ComingSoonView.vue
frontend/src/router/index.ts
frontend/src/components/shell/NavRail.vue
frontend/src/__tests__/PortsView.spec.ts
frontend/src/__tests__/NavRail.spec.ts
docs/plan/plan2.md

# 用户要求把 WSL 数据源决策写进 plan2（ADR-031）；023 遗留规划文档已被 015 提交，本卡不再列
```

## 边界用例（实现时必须想到）

1. 本机没有任何监听端口：返回 `rows: []`，页面显示空态 + 刷新，不显示只有表头的空表格。
2. 同一端口同时有 v4 与 v6 监听（如 `0.0.0.0:3000` 与 `[::]:3000`）：两行都保留，不按端口去重。
3. 进程信息读不到（受保护进程 / pid 为空）：行照常显示，进程名与命令行显示「—」，带「受限」badge；接口不 500。
4. 命令行超长或含空格：表格里单行截断（`title` 给出完整值），不撑破列宽、不出现横向滚动。
5. 刷新过程中再点刷新：按钮禁用；请求失败保留旧数据并显示错误 banner（不清空已加载列表）。
6. 未授权（没带 token / token 过期）：错误 banner 显示后端 message 与重试，不伪装成「没有监听端口」。
7. 端口 0 的占位 socket 与已关闭的连接不进入列表；协议只允许 tcp / udp。

## 不做（明确划界）

- 不做行选中、右侧详情、可执行路径、父进程、是否 Patchbay 子进程（017）。
- 不做「仅本用户」筛选、进程归属判定、结束进程与确认框（017）。
- 不做端口冲突检测、自动改端口、批量结束、开机自启、自动轮询刷新。
- 不做搜索高亮、列排序切换（排序固定按端口）、分页/虚拟滚动（本机监听端口量级足够小）。
- 不做 `/system` 聚合页；不改 `/env`、`/ai`、历史页的布局。
- 不做 PyInstaller 打包实机验证：psutil 由 PyInstaller 自带 hook 收集，留到下一次 Windows 打包时确认（不阻塞本卡）。
- 不做 WSL 发行版内的端口聚合与「来源」badge：本卡只采集运行平台本机；Windows 主机 + WSL 各发行版统一由 024 做（ADR-031、plan2 F2-06 / D2-14）。

## 验收记录

命令：`uv run python scripts/check.py`

T8 本机（WSL 真实网卡）连续 3 次 `PortsService.snapshot()`：10 ms / 5 ms / 5 ms，均 28 行，均 ≤1s。

```text
=== guard spec ===

=== guard: spec ===
[ok] specs/016-ports-page: spec.md + log.md, 24 file row(s)
[ok] PROGRESS.md 24/30 lines
[ok] TROUBLESHOOTING.md 15 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/016-ports-page (18 path rules)
[ok] 23 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 373 row(s) from 17 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
72 files already formatted

=== backend types ===
Success: no issues found in 42 source files

=== backend types (win32) ===
Success: no issues found in 42 source files

=== backend tests ===
........................................................................ [ 25%]
........................................................................ [ 50%]
...........................s............................................ [ 75%]
........................................................................ [100%]
287 passed, 1 skipped in 7.11s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 46ms on 80 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/MarkdownBody.spec.ts (1 test) 141ms
 ✓ src/__tests__/ChatStore.spec.ts (10 tests) 219ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 268ms
 ✓ src/__tests__/WorkspacePicker.spec.ts (1 test) 249ms
 ✓ src/__tests__/SettingsDrawer.spec.ts (3 tests) 340ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 430ms
 ✓ src/__tests__/FilePicker.spec.ts (2 tests) 488ms
 ✓ src/__tests__/ConfigView.spec.ts (7 tests) 687ms
 ✓ src/__tests__/OnboardingWizard.spec.ts (5 tests) 886ms
     ✓ shows doctor results without gating the finish action  319ms
 ✓ src/__tests__/PortsView.spec.ts (6 tests) 769ms
 ✓ src/__tests__/ComposerBar.spec.ts (4 tests) 909ms
     ✓ opens the file picker and inserts the picked path at the caret  681ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 1193ms
 ✓ src/__tests__/HistoryView.spec.ts (3 tests) 814ms
     ✓ shows an empty state when there is no history  300ms
 ✓ src/__tests__/App.spec.ts (2 tests) 413ms
     ✓ renders the AI workspace at /ai  405ms
 ✓ src/__tests__/TokenBootstrap.spec.ts (5 tests) 27ms
 ✓ src/__tests__/ChatStream.spec.ts (3 tests) 21ms
 ✓ src/__tests__/Timeline.spec.ts (6 tests) 6ms
 ✓ src/__tests__/AiView.spec.ts (7 tests) 1123ms
     ✓ shows the first-run wizard and disables the composer when unconfigured  373ms
 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 33ms
 ✓ src/__tests__/NavRail.spec.ts (2 tests) 82ms
 ✓ src/__tests__/HistoryStore.spec.ts (4 tests) 18ms

 Test Files  21 passed (21)
      Tests  88 passed (88)
   Start at  16:43:30
   Duration  7.55s (transform 15.75s, setup 0ms, import 29.05s, tests 9.12s, environment 49.62s)


All checks passed.
```
