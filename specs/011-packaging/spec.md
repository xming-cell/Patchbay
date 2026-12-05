# 011 — Windows 便携包、运行时加固与手动 E2E

> 开卡日期：2026-12-05 ｜ 文件地图：`log.md`

## 背景与目标
- 003 已验证 PyInstaller onedir + `--collect-all claude_agent_sdk` 能带上 SDK 自带的 `claude.exe`（约 403 MB），frozen 下可执行；但至今只有开发模式（Vite + uvicorn）能跑，朋友拿不到可双击的产物。
- 010 之后功能闭环，本卡把「开发模式能跑」变成「一台干净 Windows 双击能跑」：同源静态托管、端口避让与单实例、浏览器带 token、无黑框与页面退出、构建脚本、5 分钟剧本和体积记录。
- v1 交付形态按 ADR-030：便携 onedir zip，不做安装器、代码签名、自动更新；首跑向导另开 012。

## 验收标准（DoD）
做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`Tn`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 后端同源托管前端：存在 `frontend/dist` 时，`/`、`/ai`、`/history`、`/env`、`/styleguide` 都返回 `index.html`（200、`text/html`），`/assets/<hash>.js` 返回构建产物；`/api/health` 仍是 JSON、`/api/profiles` 无 Bearer 仍 401、`/api/nope` 返回 JSON 404 而不是 `index.html`；`index.html` 带 `no-cache`，哈希资源可长缓存；缺 `dist` 时 `create_app` 不抛异常，`/` 返回 404、`/api/health` 正常；`..` 路径穿越被拒。
- [x] T3 启动器只绑 `127.0.0.1`；端口按 `17420–17429` 顺序避让；显式 `PATCHBAY_PORT` 优先，被占或非法时明确失败而不是静默换端口；10 个端口全占时报错含范围与处理办法；同一用户第二次启动不覆盖 `runtime.json`，检测到存活实例后用已有 token 打开浏览器并退出 0；陈旧 `runtime.json` 不阻塞新实例。
- [x] T4 `runtime.json` 落盘后才打开浏览器；URL 用 `#token=<urlencoded>`，token 不进查询串、不进 `app.log` / 访问日志；前端在路由初始化前把 fragment token 收进内存（刷新仍可用）；`GET /api/app/version` 需 Bearer，返回 `0.1.0` 与 `packaged` 布尔值。
- [x] T5 打包产物用 `--noconsole` 构建；日志写 `%LOCALAPPDATA%\patchbay\logs\app.log`（轮转、UTF-8，`sys.stderr` 为 `None` 也不崩）；`POST /api/app/shutdown` 需 Bearer，返回后服务在 5s 内优雅退出、`runtime.json` 被清理、进程退出码 0；设置抽屉只在 `packaged=true` 时显示版本号与「退出 Patchbay」。
- [x] T6 `scripts/build_win.py` 只在 Windows 运行（其它平台退出码 2 且说明原因）；依次执行前端 `pnpm build` 与 PyInstaller `--onedir --noconsole --collect-all claude_agent_sdk`，把 `frontend/dist` 作为 `frontend_dist` 打入；校验 `claude.exe` 存在且 > 300 MB、`frontend_dist/index.html` 存在，产出 `dist/Patchbay/Patchbay.exe` 与 `dist/Patchbay-0.1.0-win64.zip`；任一步失败退出非 0 并保留日志。
- [x] T7（2026-12-05 Windows 11 实机，非干净机器）按 `docs/release/manual-e2e.md` 跑通第 1–3、7–8 步：解压→双击→浏览器带 `#token=` 打开→设置抽屉显示版本与「退出 Patchbay」→退出后进程消失、`runtime.json` 删除。第 4–6 步用 API 补测：发消息 SSE 正常（`session_started→assistant_delta→result→turn_end`，result_text=`ok`）、历史列表已落库（7 条）、Doctor 返回报告但 `overall=fail`（`protection` 无拒绝记录 + `doctor_budget_exceeded 5 > 4`；Windows dev 模式同样复现，非打包引入，属 009 诊断逻辑）。记录在第 4 节。
- [x] T8 三项体积已实测并写进 `docs/release/manual-e2e.md`：onedir 461,409,981 B（约 440 MiB）、zip 211,937,051 B（约 202 MiB，288 条目）、其中 `claude.exe` 403,083,424 B（约 384 MiB）。不设体积上限。
- [x] T9 README 去掉「只有 001 骨架」等过期描述，新增「Windows 便携版」：解压/双击、数据与日志目录、未签名 SmartScreen 提示、手动替换更新、卸载=删目录（数据另删）、5 分钟剧本链接；`TROUBLESHOOTING.md` 补三条打包版排查（无窗口/端口占用/浏览器没打开）。
- [x] T10 `docs/plan/plan.md` 的 011 行改为便携打包、补 012 首跑向导行并更新合计；`docs/plan/decision-log.md` 新增 ADR-030（并给 ADR-024 第 5 条加延后注）；`PROGRESS.md` 当前状态与下一步和本卡一致。

## 范围

```scope
backend/src/app/main.py
backend/src/app/core/version.py
backend/src/app/core/local_auth.py
backend/src/app/core/paths.py
backend/src/app/static.py
backend/src/app/launcher.py
backend/src/app/api/system.py
backend/patchbay_entry.py
backend/tests/test_static.py
backend/tests/test_app_api.py
backend/tests/test_launcher.py
backend/tests/test_build_win.py
frontend/src/api/app.ts
frontend/src/api/profiles.ts
frontend/src/main.ts
frontend/src/components/settings/SettingsDrawer.vue
frontend/src/__tests__/SettingsDrawer.spec.ts
frontend/src/__tests__/TokenBootstrap.spec.ts
scripts/build_win.py
README.md
docs/release/manual-e2e.md
docs/plan/plan.md
docs/plan/decision-log.md
PROGRESS.md
TROUBLESHOOTING.md
```

反例（等于没写范围，会被后续卡沿用而失控）：`backend/**`

## 边界用例（实现时必须想到）
1. 缺 `frontend/dist` 或 `index.html`：后端仍能起、API 正常、`/` 返回 404；构建脚本必须直接失败，不能产出半成品 zip。
2. 端口：显式 `PATCHBAY_PORT` 被占/非法 → 明确报错不换端口；未显式时 10 个端口全占 → 报错含 `17420–17429` 与释放办法；扫描到一半被别的进程抢走 → 继续下一个，不崩。
3. 单实例竞态：第二个进程在第一个还没写 `runtime.json` 时启动 → 短暂等待后复用，不覆盖；`runtime.json` 指向已退出进程 → 当陈旧文件，正常启动新实例。
4. 鉴权与泄漏：`/api/app/version`、`/api/app/shutdown` 无 token → 401；token 含 `+#&?` 等字符 → URL 编码后仍能读回；`runtime.json` 权限 0600；日志与访问日志不出现 token 明文。
5. 静态路径：`/assets/../runtime.json`、`/..%2Fruntime.json`、`/api/..` → 404，不能读到数据目录；`/api/nope` 返回 JSON 404，不能回 `index.html`。
6. 退出：连续两次 `POST /api/app/shutdown` → 第二次也安全（返回或 401/404，不崩）；退出时正在流式的一轮不能把 `runtime.json` 留成半截。
7. 路径含空格/中文：解压到 `C:\Users\张三\Desktop\Patchbay 测试`，PyInstaller 启动、数据目录、日志、`claude.exe` 都能找到；`--noconsole` 下 `sys.stdout/stderr` 为 `None` 时日志初始化不抛异常。
8. 浏览器打不开（默认浏览器被改坏/无默认浏览器）：服务继续跑，日志给出可手动打开的地址（不带 token），不直接退出。
9. 旧数据：从开发模式切到打包版仍读同一个 `%LOCALAPPDATA%\patchbay`，配置/历史/CLI 会话不迁移、不丢；卸载只删程序目录。
10. 前端 token：启动 URL 是 `/#token=...`，Vue Router 首次导航把 hash 去掉后，后续 API 仍带 token；刷新页面 token 仍从新 hash 读回。

## 不做（明确划界）
- 不做安装器（Inno Setup / MSI / MSIX）、开始菜单/桌面快捷方式、系统卸载登记；v1 只发 zip。
- 不做代码签名、SmartScreen 白名单、自动更新/增量更新/更新源；升级=手动换目录（ADR-030）。
- 不做首跑向导（012）：无 Profile / 无 key 的引导不在本卡。
- 不做 onefile、托盘、Windows 服务、开机自启、文件关联、单实例以外的多开。
- 不改数据目录、不迁移/清理用户数据、不删 `%LOCALAPPDATA%\patchbay`。
- 不改 chat / history / registry / doctor 的业务语义与历史表结构；只加打包运行时需要的壳。
- 不做远程访问、`0.0.0.0` 绑定、局域网共享、多用户并发。
- 不做 macOS / Linux 产物；CI 仍只在开发环境跑测试。

## 验收记录

命令：`uv run python scripts/check.py`

> T1 开工基线退出码 0；下面是收卡前最后一次完整输出（2026-12-05 20:56，退出码 0）。

```text

=== guard spec ===

=== guard: spec ===
[ok] specs/011-packaging: spec.md + log.md, 27 file row(s)
[ok] PROGRESS.md 22/30 lines
[ok] TROUBLESHOOTING.md 12 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/011-packaging (25 path rules)
[ok] 29 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 312 row(s) from 13 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
66 files already formatted

=== backend types ===
Success: no issues found in 38 source files

=== backend tests ===
........................................................................ [ 25%]
........................................................................ [ 51%]
...........................s............................................ [ 77%]
.............................................................            [100%]
276 passed, 1 skipped in 13.23s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 62ms on 70 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/MarkdownBody.spec.ts (1 test) 231ms
 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 99ms
 ✓ src/__tests__/NavRail.spec.ts (2 tests) 203ms
 ✓ src/__tests__/ComposerBar.spec.ts (3 tests) 572ms
     ✓ inserts @ at the caret  368ms
 ✓ src/__tests__/HistoryStore.spec.ts (4 tests) 100ms
 ✓ src/__tests__/ChatStore.spec.ts (10 tests) 332ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 516ms
     ✓ documents tokens, controls, and status dots  507ms
 ✓ src/__tests__/ConfigView.spec.ts (6 tests) 1007ms
 ✓ src/__tests__/SettingsDrawer.spec.ts (3 tests) 546ms
 ✓ src/__tests__/WorkspacePicker.spec.ts (1 test) 532ms
     ✓ browses from the home directory and chooses a folder  522ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 640ms
     ✓ renders the config view inside a config-sized dialog  371ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 1238ms
     ✓ loads both scopes with the user scope active and hides secret plaintext  320ms
 ✓ src/__tests__/ChatStream.spec.ts (3 tests) 60ms
 ✓ src/__tests__/App.spec.ts (2 tests) 360ms
     ✓ renders the AI workspace at /ai  352ms
 ✓ src/__tests__/HistoryView.spec.ts (3 tests) 680ms
 ✓ src/__tests__/Timeline.spec.ts (6 tests) 16ms
 ✓ src/__tests__/TokenBootstrap.spec.ts (5 tests) 53ms
 ✓ src/__tests__/AiView.spec.ts (7 tests) 1025ms
     ✓ shows the unconfigured empty state and disables the composer  324ms

 Test Files  18 passed (18)
      Tests  73 passed (73)
   Start at  20:55:47
   Duration  9.59s (transform 20.64s, setup 0ms, import 36.98s, tests 8.21s, environment 63.77s)


All checks passed.
```

### 手动 E2E 记录

2026-12-05 在 Windows 11 家庭中文版（26200）实机跑过：解压 onedir、双击 `Patchbay.exe`、浏览器用
`http://127.0.0.1:17420/#token=...` 打开、设置抽屉显示「版本 0.1.0」与「退出 Patchbay」、点退出后
进程消失且 `runtime.json` 被删。实机还复现并修掉一个单实例 bug：第二个进程在锁文件已锁住的字节上
`write/flush` 触发 `PermissionError`，`handle.close()` 再抛一次，打包版弹「Unhandled exception in script」
对话框而不退出；修法是锁之前不再写该字节、失败路径吞掉 close 异常（`backend/src/app/launcher.py`），
并补了 `test_instance_lock_failure_does_not_raise_when_closing_handle`。

| 项 | 值 |
|---|---|
| 日期 / 机器 | 2026-12-05 / Windows 11 家庭中文版 26200，非干净机器（已装 uv/Node） |
| 产物路径 | `D:\MyFiles\projects\project4\dist\Patchbay\Patchbay.exe` |
| onedir / zip / claude.exe | 440 MiB / 202 MiB / 384 MiB（字节数见 `manual-e2e.md` 第 5 节） |
| 5 分钟剧本 | 1–3、7–8 通过；4–6 用 API 补测（见 `manual-e2e.md` 第 4 节） |
| 第二次启动 / 退出 | 实机验证：第二次双击 1.4 s 内复用并退出 0，不覆盖 `runtime.json`；退出按钮 8 s 内退出 0 |

### 实机修复后复跑（2026-12-05 21:16，退出码 0，贴入后 21:17 再复跑仍为 0）

上面的输出早于实机修复；下面是收卡用的最后一次完整输出。

```

=== guard spec ===

=== guard: spec ===
[ok] specs/011-packaging: spec.md + log.md, 27 file row(s)
[ok] PROGRESS.md 22/30 lines
[ok] TROUBLESHOOTING.md 14 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/011-packaging (25 path rules)
[ok] 7 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 312 row(s) from 13 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
66 files already formatted

=== backend types ===
Success: no issues found in 38 source files

=== backend tests ===
........................................................................ [ 25%]
........................................................................ [ 51%]
...........................s............................................ [ 77%]
..............................................................           [100%]
277 passed, 1 skipped in 6.18s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 52ms on 70 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 106ms
 ✓ src/__tests__/MarkdownBody.spec.ts (1 test) 188ms
 ✓ src/__tests__/NavRail.spec.ts (2 tests) 136ms
 ✓ src/__tests__/HistoryStore.spec.ts (4 tests) 43ms
 ✓ src/__tests__/ComposerBar.spec.ts (3 tests) 319ms
 ✓ src/__tests__/ChatStore.spec.ts (10 tests) 133ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 157ms
 ✓ src/__tests__/WorkspacePicker.spec.ts (1 test) 161ms
 ✓ src/__tests__/SettingsDrawer.spec.ts (3 tests) 156ms
 ✓ src/__tests__/ConfigView.spec.ts (6 tests) 374ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 166ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 407ms
 ✓ src/__tests__/App.spec.ts (2 tests) 179ms
 ✓ src/__tests__/HistoryView.spec.ts (3 tests) 391ms
 ✓ src/__tests__/AiView.spec.ts (7 tests) 536ms
 ✓ src/__tests__/TokenBootstrap.spec.ts (5 tests) 17ms
 ✓ src/__tests__/ChatStream.spec.ts (3 tests) 11ms
 ✓ src/__tests__/Timeline.spec.ts (6 tests) 5ms

 Test Files  18 passed (18)
      Tests  73 passed (73)
   Start at  21:16:45
   Duration  4.88s (transform 11.61s, setup 0ms, import 19.16s, tests 3.48s, environment 34.10s)


All checks passed.
```

### 补测 T7 第 4–6 步后复跑（2026-12-05 21:24，退出码 0）

第 4–6 步用 API 补测（发消息 / Doctor / 历史列表）之后的完整输出。

```

=== guard spec ===

=== guard: spec ===
[ok] specs/011-packaging: spec.md + log.md, 27 file row(s)
[ok] PROGRESS.md 23/30 lines
[ok] TROUBLESHOOTING.md 14 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/011-packaging (25 path rules)
[ok] 3 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 312 row(s) from 13 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
66 files already formatted

=== backend types ===
Success: no issues found in 38 source files

=== backend tests ===
........................................................................ [ 25%]
........................................................................ [ 51%]
...........................s............................................ [ 77%]
..............................................................           [100%]
277 passed, 1 skipped in 6.18s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 48ms on 70 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 67ms
 ✓ src/__tests__/MarkdownBody.spec.ts (1 test) 143ms
 ✓ src/__tests__/NavRail.spec.ts (2 tests) 167ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 187ms
 ✓ src/__tests__/ComposerBar.spec.ts (3 tests) 327ms
 ✓ src/__tests__/WorkspacePicker.spec.ts (1 test) 192ms
 ✓ src/__tests__/HistoryStore.spec.ts (4 tests) 114ms
 ✓ src/__tests__/ChatStore.spec.ts (10 tests) 211ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 239ms
 ✓ src/__tests__/SettingsDrawer.spec.ts (3 tests) 272ms
 ✓ src/__tests__/ConfigView.spec.ts (6 tests) 536ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 469ms
 ✓ src/__tests__/App.spec.ts (2 tests) 165ms
 ✓ src/__tests__/HistoryView.spec.ts (3 tests) 312ms
 ✓ src/__tests__/AiView.spec.ts (7 tests) 510ms
 ✓ src/__tests__/TokenBootstrap.spec.ts (5 tests) 26ms
 ✓ src/__tests__/ChatStream.spec.ts (3 tests) 14ms
 ✓ src/__tests__/Timeline.spec.ts (6 tests) 5ms

 Test Files  18 passed (18)
      Tests  73 passed (73)
   Start at  21:21:32
   Duration  5.07s (transform 11.26s, setup 0ms, import 20.29s, tests 3.96s, environment 34.10s)


All checks passed.
```


