# 017d — 端口释放边界收窄、退出入口与 WSL 应用识别

> 开卡日期：2026-12-08 ｜ 文件地图：`log.md` ｜ 依赖：017（017c 已收卡）

## 背景与目标

1. 017 的释放判定把「字段读不到」当成「身份不明」：`restricted=True` 一票 BLOCKED，
   导致 cc-switch(15721)、vite/node(5173)、DSH(3080，Windows 侧 `wslrelay.exe`) 全部点不动。
   改为**按进程身份判危险**，受限只降为 caution，真正结束失败时再给「需要管理员权限」（D2-17、P-10）。
2. 打包版退出藏在设置抽屉里，开发版根本没有退出；`/api/app/shutdown` 只被 launcher 消费，
   `uv run python -m app.dev` 下没人消费，端口也不释放。rail 底部加退出，打包/dev 同一入口；
   `/ports` 里 Patchbay 自身那一行给「退出并释放」（D2-18、P-11）。
3. WSL 里跑的 DSH 在 Windows 侧只看得见 `wslrelay.exe`（系统目录 + 受限），看不出是什么应用。
   对 relay 行即时调 `wsl.exe` 解析内层 PID/命令行，显示「WSL: 发行版 · 应用名」，
   结束在 WSL 内做，不结束 Windows relay（D2-19）。

## 验收标准（DoD）

做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`Tn`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 `restricted` 行的 verdict 变为 `caution`（reason 含「受限」）；PID≤4、其它用户、系统关键进程/系统目录、Patchbay 自身仍是 `blocked`
- [x] T3 受限但身份可判为本用户的行可以结束：`POST /api/ports/kill` 返回 `{killed: true}` 且 control 收到 pid；进程已退出返回 `killed: false`
- [x] T4 结束被系统拒绝时返回 403 `port_kill_denied`，message 含「需要管理员权限」
- [x] T5 自身端口行 `is_self=true` 且 `risk_level=blocked`，reason 指向「退出并释放」；对自身 PID / 本进程父 PID 调 `/api/ports/kill` 返回 403 `port_self_exit`
- [x] T6 rail 底部「退出」在 packaged 与 dev 都渲染；确认框提示进行中的对话会中断；确认后 POST `/api/app/shutdown`；dev（`PATCHBAY_DEV=1`）下 uvicorn reload 父进程一起退出、端口释放（手动记录命令与结果；Windows 打包实机待复跑）
- [x] T7 WSL relay 行（`wslrelay.exe` / `wslhost.exe`）带 `is_wsl_relay=true`；假 `wsl.exe` 输出下 3080 解析出 `distro=Ubuntu-24.04`、内层 PID、应用名 `dsh`，风险不再是 blocked，表格显示「WSL: Ubuntu-24.04 · dsh」（假 wsl 单测；3080 只读展示待 Windows 实机复跑）
- [x] T8 `POST /api/ports/wsl-kill` 校验「端口仍归该 PID」后调用 `wsl.exe -d <distro> -e kill -TERM <pid>`；PID 已变返回 409 `port_process_changed`；wsl.exe 缺失/超时返回 503 `port_wsl_unavailable`（单测用假 wsl；实机不点 3080）
- [x] T9 WSL 未识别（无 ss、root/其它用户进程、多发行版同端口）时该行仍返回，`wsl=null`、caution、前端禁用结束并显示「WSL 内应用未识别」；探测总预算 ≤1.5s，30s 内命中缓存不重复起 `wsl.exe`
- [x] T10 前端：受限行黄点 + 「受限」徽标（不再是 fail）；自身行抽屉主按钮「退出并释放」；WSL 行抽屉显示发行版/内层 PID/用户/命令行，结束按钮打开带「DSH 会话会断开」警告的确认框
- [x] T11 测试更新：`PortsView.spec.ts` 状态点/受限徽标断言、`SettingsDrawer.spec.ts` 退出按钮移除，理由写进 `PROGRESS.md`；后端、前端全绿

### T6 手动记录（2026-12-08，本机 WSL2）

```text
$ cd backend
$ PATCHBAY_HOME=/tmp/patchbay-t6 PATCHBAY_PORT=17654 setsid uv run python -m app.dev
$ curl -H "Authorization: Bearer <runtime token>" http://127.0.0.1:17654/api/app/version  -> 200
$ curl -X POST .../api/app/shutdown -> {"status":"shutting_down"}
# reload 父进程 18924 与 server 进程 18926 均退出；ss 确认 17654 已释放
INFO:     Shutting down
INFO:     Finished server process [18926]
INFO:     Stopping reloader process [18924]
```

## 实现要点（实现期照抄这一节，不用回读 DoD）

### 后端

- `port_risk.py`：`evaluate` 顺序改为 pid≤0 → pid≤4 → Patchbay → **restricted（可判他人则 blocked，否则 caution「进程信息受限，结束前请确认」）** → username 空/他人 → 系统目录 → 系统服务名 → 系统端口 caution → safe。
- `port_risk.py` 新增 `evaluate_wsl(*, username: str, port: int, user: str) -> RiskVerdict`：他人 → caution（「WSL 内属于 <user>，结束可能需要该用户权限」）；系统端口 → caution；否则 safe。
- `schemas/ports.py`：`WslApp(distro, pid, name, cmdline, exe, username)`；`PortRow` 增 `is_self: bool = False`、`is_wsl_relay: bool = False`、`wsl: WslApp | None = None`；`WslKillRequest(distro, pid, port)`、`WslKillResult(distro, pid, killed)`。
- `repositories/wsl_probe.py`（新建）：
  - `WslProbe` Protocol：`snapshot(ports: set[int], *, force: bool = False) -> dict[int, WslApp]`、`kill(distro: str, pid: int) -> bool`。
  - `WslCliProbe(wsl_exe=None, runner=None, timeout=1.5, cache_ttl=30.0)`；`runner(args, timeout) -> str | None` 可注入（测试不跑真 wsl.exe）。
  - 枚举：`wsl.exe -l -q` 按 UTF-16LE 解码；逐发行版 `wsl.exe -d <d> -e sh -c "ss -ltnp"`，正则取 `:port` 与 `pid=(d+)`；只解析 relay 行需要的端口。
  - 详情：一次 shell 循环输出 `pid|user|comm|exe|cmdline`（cmdline 用 \x1f 分隔）；应用名取 cmdline 首个非解释器 token 的 basename（node/python/python3/bun/deno/ruby/java 跳过），comm 兜底。
  - Windows 上 `subprocess` 加 `CREATE_NO_WINDOW`；异常/超时一律返回空映射。
- `services/ports.py`：`PortsService(probe, control=None, owner_pid=None, owner_port=None, wsl=None)`；
  - `snapshot()` 先取 rows，relay 行批量 `wsl.snapshot({port})`；relay 行用 `evaluate_wsl`，未识别 → caution「WSL 内应用未识别，请在 WSL 内手动结束」；`is_self` 判定 `port == owner_port and protocol == tcp`（dev 下 socket 由 reload 父进程持有，不能只比 pid）。
  - `kill`：去掉 `facts.restricted` 硬拒；`create_time <= 0` 或对侧 ≤0 时跳过时间比对；own pid / os.getppid() → 403 `port_self_exit`『这是 Patchbay 自身端口，请用「退出并释放」』；ProcessDenied → `port_kill_denied`「需要管理员权限才能结束该进程」。
  - `kill_wsl(distro, pid, port)`：wsl 不可用 → 503；`force=True` 重探该端口，PID/发行版不一致 → 409；否则 `wsl.kill`。
- `api/ports.py`：`get_ports_service()` 注入 `owns_port=_owner_port()` 与 `WslCliProbe() if sys.platform == "win32" else None`；新增 `POST /wsl-kill`。
- `core/dev_exit.py`（新建）：`DEV_ENV = "PATCHBAY_DEV"`、`request_process_group_interrupt()`（POSIX `os.kill(0, SIGINT)`；Windows `os.kill(0, CTRL_C_EVENT)`）。
- `main.py`：lifespan 里 `PATCHBAY_DEV == "1"` 时起 watcher task：等 `shutdown_event` → `sleep(0.2)` → `request_process_group_interrupt()`；finally 取消。打包路径不变。
- `dev.py`：`os.environ[DEV_ENV] = "1"` 后再 `uvicorn.run`。

### 前端

- `api/ports.ts`：补 `WslApp`、三个 PortRow 字段、`killWslProcess(distro, pid, port)`。
- `components/shell/QuitDialog.vue`（新建）：props `open/busy/port?`，emits `cancel/confirm`；文案含「进行中的对话会中断」；有 port 时标题「退出并释放端口 N？」。
- `NavRail.vue`：rail-bottom 加「退出」（`LogOut` 图标），点击开 QuitDialog，确认 → `requestShutdown()`；失败文案「退出失败，请查看日志或直接关闭窗口」。
- `SettingsDrawer.vue`：删掉退出按钮，保留 packaged 的版本展示。
- `PortDrawer.vue`：`is_self` → 主按钮「退出并释放」；`is_wsl_relay` → 主按钮「在 WSL 内结束」（`wsl=null` 时禁用 + 「WSL 内应用未识别」）；补 WSL 事实块（发行版/内层 PID/用户/命令行）。
- `KillConfirmDialog.vue`：`row.wsl` 时标题改「在 WSL 内结束进程？」，warning 明示发行版与「DSH 会话会断开」。
- `PortsView.vue`：`requestKill` 分流（is_self → QuitDialog、wsl → wsl kill、否则原流程）；`confirmWslKill` 调 `killWslProcess`；成功 notice「已在 WSL（d）内结束 PID x，端口 p 已释放」。
- `PortsTable.vue`：restricted 行加「受限」徽标；relay 行进程列显示 `WSL: <distro> · <name>`（未识别 `WSL · 未识别`）。

## 范围

```scope
backend/src/app/services/port_risk.py
backend/src/app/services/ports.py
backend/src/app/schemas/ports.py
backend/src/app/repositories/wsl_probe.py
backend/src/app/api/ports.py
backend/src/app/core/dev_exit.py
backend/src/app/main.py
backend/src/app/dev.py
backend/tests/test_port_risk.py
backend/tests/test_ports_api.py
backend/tests/test_ports_probe.py
backend/tests/test_wsl_probe.py
backend/tests/test_dev_exit.py
frontend/src/api/ports.ts
frontend/src/views/PortsView.vue
frontend/src/components/ports/PortsTable.vue
frontend/src/components/ports/PortDrawer.vue
frontend/src/components/ports/KillConfirmDialog.vue
frontend/src/components/shell/QuitDialog.vue
frontend/src/components/shell/NavRail.vue
frontend/src/components/settings/SettingsDrawer.vue
frontend/src/__tests__/PortsView.spec.ts
frontend/src/__tests__/NavRail.spec.ts
frontend/src/__tests__/SettingsDrawer.spec.ts
specs/017d-exit-wsl/spec.md
specs/017d-exit-wsl/log.md
specs/CURRENT
PROGRESS.md
docs/plan/plan2.md
docs/plan/file-map.md
```

## 边界用例（实现时必须想到）

1. `wsl.exe` 不存在 / 超时 / 输出不是 UTF-16LE：返回空映射，页面不报错，relay 行 caution + 未识别。
2. `ss -ltnp` 对 root/其它用户进程不显示 pid，或同一端口在多个发行版都监听：视为未识别，不给结束按钮。
3. relay 行内层 PID 在打开抽屉与点击结束之间变化：`force` 重探后 PID/发行版不一致 → 409，前端提示端口已变化并刷新。
4. `create_time` 为 0（受限）：跳过时间比对（无法钉住启动时间），只靠 PID + 身份；两侧都 >0 且差 >1s → 409 `port_process_changed`。
5. 自身端口在 dev 下由 reload 父进程持有：`is_self` 用端口匹配而不是 pid；`/kill` 对 `os.getppid()` 同样 403。
6. shutdown 连点：`shutdown_event.set()` 幂等；QuitDialog 按钮 busy 期间禁用。
7. dev watcher 只在 `PATCHBAY_DEV=1` 启动；pytest 里必须 monkeypatch `request_process_group_interrupt`，绝不对测试进程发真信号。
8. WSL 探测缓存：30s 内第二次刷新不再起 `wsl.exe`；用户手动「刷新」后可接受仍走缓存。

## 不做（明确划界）

- 不做多发行版的完整采集/全局包/环境变量（ADR-031，024）；017d 只解析 relay 行需要的端口。
- 不结束 Windows 侧 `wslrelay.exe`/`wslhost.exe`，也不清理残留 relay（刷新后如实显示）。
- 不做 UAC 提权、不弹 sudo 密码；权限不足只提示「需要管理员权限」。
- 不改端口页布局、筛选、表格列（016b）；不动 chat/打包/静态资源。

## 决策记录（m00124，2026-12-08）

- **Q1 已同意**：dev 退出向进程组发一次 SIGINT（Windows `CTRL_C_EVENT`）；启动 dev 的终端会收到一次 Ctrl+C，等价手动按，可接受。
- **Q2 归 024**：017d 不用 `wsl.exe -u root`；非本用户/无 pid 的 relay 行显示「WSL 内应用未识别」且不给结束按钮。root 方案与多发行版完整采集在 024 一起定。
- **Q3 实现但不用 3080 做实验**：按 P-11 提供「在 WSL 内结束」（二次确认 + 明示会断开 DSH 会话），但任何真实结束实验都不得点 3080；受限进程结束用 cc-switch 的 15721 验证。T7 的 3080 只做**只读展示**验收（GET /api/ports），WSL 结束路径用假 `wsl.exe` 单测 + 临时 WSL 监听（非 3080）验证。
- **Q4 已同意删除**：设置抽屉的「退出 Patchbay」删掉（该按钮有时根本不显示），退出只留 rail 底部，打包/开发同一入口。

### 断言与范围记录（从 PROGRESS 移入，2026-12-08）

- `docs/plan/plan2.md` 纳入 scope（记录 F2-08/D2-17–19/里程碑 017d）。
- `PortsView.spec.ts` 受限行状态点由 fail 改 warn、`SettingsDrawer.spec.ts` 删退出按钮，理由均为 017d T5/T10 语义变更（D2-17/D2-18）。

## 验收记录

命令：`uv run python scripts/check.py`

```text

=== guard spec ===

=== guard: spec ===
[ok] specs/017d-exit-wsl: spec.md + log.md, 30 file row(s)
[ok] PROGRESS.md 25/30 lines
[ok] TROUBLESHOOTING.md 17 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/017d-exit-wsl (30 path rules)
[ok] 30 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 456 row(s) from 22 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
80 files already formatted

=== backend types ===
Success: no issues found in 46 source files

=== backend types (win32) ===
Success: no issues found in 46 source files

=== backend tests ===
........................................................................ [ 20%]
........................................................................ [ 40%]
................................s....................................... [ 60%]
........................................................................ [ 80%]
.....................................................................    [100%]
356 passed, 1 skipped in 22.02s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 81ms on 87 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/TokenGate.spec.ts (3 tests) 466ms
 ✓ src/__tests__/ChatStore.spec.ts (10 tests) 351ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 462ms
     ✓ documents tokens, controls, and status dots  447ms
 ✓ src/__tests__/WorkspacePicker.spec.ts (1 test) 437ms
     ✓ browses from the home directory and chooses a folder  428ms
 ✓ src/__tests__/FilePicker.spec.ts (2 tests) 912ms
     ✓ lists directories and files and emits the path relative to the workspace root  418ms
     ✓ descends into a directory and filters the current listing  479ms
 ✓ src/__tests__/OnboardingWizard.spec.ts (5 tests) 1647ms
     ✓ creates a default profile from the manual form and refuses invalid input  619ms
     ✓ shows doctor results without gating the finish action  492ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 1114ms
     ✓ renders the config view inside a config-sized dialog  745ms
     ✓ emits close from the dialog close button  361ms
 ✓ src/__tests__/ConfigView.spec.ts (7 tests) 2486ms
     ✓ lists profiles with default radio, source badge and doctor state  422ms
     ✓ creates a profile, sends the token once and never renders it  502ms
     ✓ follows the auth kind with the credential label and hides it for none  599ms
     ✓ edits a profile without resending the stored token  497ms
 ✓ src/__tests__/ComposerBar.spec.ts (4 tests) 1839ms
     ✓ opens the file picker and inserts the picked path at the caret  1262ms
 ✓ src/__tests__/NavRail.spec.ts (3 tests) 1856ms
     ✓ starts collapsed, expands, and exposes navigation links  1085ms
     ✓ asks for confirmation from the rail and posts shutdown  563ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 2179ms
     ✓ loads both scopes with the user scope active and hides secret plaintext  369ms
 ✓ src/__tests__/App.spec.ts (2 tests) 870ms
     ✓ renders the AI workspace at /ai  836ms
 ✓ src/__tests__/HistoryView.spec.ts (3 tests) 1853ms
     ✓ shows an empty state when there is no history  365ms
     ✓ renders the selected conversation as a read-only replay  700ms
     ✓ continues a conversation and navigates back to the chat  770ms
 ✓ src/__tests__/ChatStream.spec.ts (3 tests) 251ms
 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 152ms
 ✓ src/__tests__/MarkdownBody.spec.ts (1 test) 430ms
     ✓ renders markdown, strips scripts and hardens links  421ms
 ✓ src/__tests__/TokenBootstrap.spec.ts (5 tests) 141ms
 ✓ src/__tests__/PortsView.spec.ts (18 tests) 5071ms
     ✓ shows a skeleton first, then the six-column table with IPv6 in brackets  656ms
     ✓ maps the three risk levels onto pass, warn and fail dots  381ms
     ✓ routes a self row to the quit dialog and posts shutdown  882ms
     ✓ shows the WSL app in the table and kills the inner pid  786ms
     ✓ disables WSL killing when the inner app is unknown  343ms
 ✓ src/__tests__/Timeline.spec.ts (6 tests) 30ms
 ✓ src/__tests__/AiView.spec.ts (7 tests) 3153ms
     ✓ shows the first-run wizard and disables the composer when unconfigured  817ms
     ✓ keeps the topbar inside the chat column  577ms
     ✓ hides the wizard for this session when skipped, without persisting a flag  643ms
     ✓ clears the composer immediately and restores it when opening fails  319ms
     ✓ restores a resumed conversation and shows the original profile snapshot  329ms
 ✓ src/__tests__/SettingsDrawer.spec.ts (2 tests) 225ms
 ✓ src/__tests__/HistoryStore.spec.ts (4 tests) 114ms

 Test Files  22 passed (22)
      Tests  103 passed (103)
   Start at  20:03:42
   Duration  18.25s (transform 45.95s, setup 2.33s, import 79.51s, tests 26.04s, environment 108.47s)


All checks passed.
```
