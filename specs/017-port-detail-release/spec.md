# 017 — 端口详情抽屉与结束进程：风险三档 + 后端复核

> 开卡日期：2026-12-07 ｜ 文件地图：`log.md` ｜ 决策依据：ADR-032（`docs/plan/decision-log.md`）

## 背景与目标

1. 016 / 016b 只做到「只读列表 + 布局」；本卡按 ADR-032 补上「定位 + 释放」：点行开右侧抽屉，显示端口 / 协议 / 地址族、PID、进程名、可执行路径、用户、父进程、启动时间、完整命令行、连接数、风险等级与原因；抽屉内可结束进程。
2. 风险三档 `safe / caution / blocked` 由后端按「进程身份」判定并随列表返回；列表行首状态点在 016b 两态基础上升级为三态（绿 = 可结束 / 黄 = 有风险但可结束 / 红 = 禁止结束），颜色语义从此承载「可结束性」，不再只表示「受限 / 可读」。
3. 结束进程只允许当前用户的普通进程：系统 / 其他用户 / Patchbay 自身或其子进程 / 信息不可读一律拒绝（前端禁用 + 后端复核）；结束后关闭抽屉、刷新列表、提示端口已释放。

## 验收标准（DoD）

做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`Tn`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 `GET /api/ports` 每行新增 `exe / username / ppid / parent_name / create_time / connections / is_patchbay / risk_level / risk_reason`；016 既有字段与「按端口升序、同端口按协议、地址」排序不变；无 token 仍 401；某行进程详情读不到时该行照常返回（`restricted=true`、`risk_level="blocked"`），接口 200
- [x] T3 风险判定逐条可验（`backend/src/app/services/port_risk.py`，单测逐条覆盖）：
  - blocked：`restricted` / pid 缺失；`pid ≤ 4`；进程用户 ≠ 当前用户；Patchbay 自身或其子进程；可执行文件位于系统目录（Windows `%SystemRoot%`，POSIX `/sbin`、`/usr/sbin`）；进程名属于系统服务宿主名单（svchost / services / lsass / csrss / wininit / winlogon / smss / spoolsv / System / Registry / systemd / init）
  - caution：身份是当前用户的普通进程，但端口命中系统常用端口提示表（22 / 53 / 80 / 135 / 137–139 / 443 / 445 / 631 / 3389 / 5357）；只提示，不阻止结束
  - safe：其余（例：用户在项目目录起的 node / python）
  - 端口提示表不单独定罪：命中只降为 caution，不升为 blocked
- [x] T4 `POST /api/ports/kill`（body `{pid, create_time}`，需本地 token）：
  - 进程已不存在 → 200 `{pid, killed: false}`；重复调用仍 200（幂等）
  - `create_time` 与当前进程不符（PID 被复用）→ 409 `port_process_changed`
  - 判定 blocked → 403 `port_process_blocked`（message 带原因），进程不受影响
  - 结束时 OS 报 AccessDenied → 403 `port_kill_denied`
  - 成功 → 200 `{pid, killed: true}`；动作为 terminate，2s 内未退出再 kill（Windows 上 terminate 即强制结束）
  - 无 token → 401
- [x] T5 抽屉：点表格行打开右侧抽屉（宽度取 `--port-drawer-w`，窄屏铺满），字段齐全、命令行自动换行不撑宽；Esc / 关闭按钮收起并清除选中；blocked 行「结束进程」禁用并给出原因，caution 行按钮可用但确认框标黄；选中行有可见高亮
- [x] T6 确认框：点「结束进程」弹出中心确认框，展示进程名 + PID + 完整命令行 + 可执行路径 + 风险原因；取消不发请求；确认才发 POST；请求进行中按钮禁用防重复提交
- [x] T7 结果与刷新：成功或「已不存在」→ 关闭确认框与抽屉、清空选中、重新拉列表（端口消失）、页头一行「已结束 PID x，端口 y 已释放」；失败 → 关闭确认框、保留抽屉、错误 banner 显示后端 message 并可重试
- [x] T8 016 / 016b 不回退：六列、搜索、协议筛选、空态、无匹配、错误 banner + 重试、刷新防重入、上次刷新、完整 `title` 全部保留；状态点断言改为三态（pass / warn / fail）
- [x] T9 字段口径：连接数 = 该端口已建立的 TCP 连接数（UDP 行显示「—」）；启动时间按本地时区显示；exe / 用户 / 父进程 / 命令行缺失显示「—」，不出现 null / undefined

## 范围

```scope
# 优先写具体文件路径；确实整个目录才写 glob。改这里之外的文件 guard 会拦。
backend/src/app/schemas/ports.py
backend/src/app/repositories/port_probe.py
backend/src/app/repositories/process_control.py
backend/src/app/services/port_risk.py
backend/src/app/services/ports.py
backend/src/app/api/ports.py
backend/tests/test_ports_probe.py
backend/tests/test_ports_api.py
backend/tests/test_port_risk.py

frontend/src/api/ports.ts
frontend/src/views/PortsView.vue
frontend/src/components/ports/PortsTable.vue
frontend/src/components/ports/PortDrawer.vue
frontend/src/components/ports/KillConfirmDialog.vue
frontend/src/components/ui/Dialog.vue
frontend/src/styles/tokens.css
frontend/src/__tests__/PortsView.spec.ts
```

## 边界用例（实现时必须想到）

1. 受限行（pid 为空 / 用户读不到）：抽屉能打开并显示「—」，状态点红，结束按钮禁用，文案说明「进程信息不可读，无法确认身份」。
2. 抽屉开着时点刷新或切换筛选，选中行被过滤掉：抽屉关闭、选中清除，不能对着不可见行操作。
3. 确认框打开后目标进程自己退出：提交返回 `killed:false`，按成功处理并刷新，不报错。
4. 确认框打开后 PID 被复用（create_time 变）：409，不结束任何进程，banner 提示「进程已变化，请刷新」。
5. 权限不足（AccessDenied）：403，banner 显示后端 message，列表已加载数据保留。
6. UDP 行：连接数显示「—」；无命令行时空值显示「—」。
7. Windows 路径：系统目录判定大小写不敏感、兼容反斜杠；exe 为空时不误判为系统目录。
8. 连点确认按钮 / 刷新中再点结束：请求进行中按钮禁用，防重复提交。

## 不做（明确划界）

- WSL 发行版数据（024，ADR-031）；本卡只覆盖运行平台本机
- 端口冲突检测、自动改端口、批量结束、开机自启管理、端口历史采样（「曾经监听」）
- 进程管理器 / 进程树页；结束后的自动重启或端口重绑定
- 结束系统服务或提权（不弹 UAC、不调服务管理器）
- 「先尝试再报错」式结束（ADR-032 明确禁止：系统或其他用户一律先拒）
- PyInstaller 打包实机验证 psutil 新增调用（随下次 Windows 打包确认，不阻塞本卡）

## 已拍板（2026-12-07，用户「都按推荐来」）

- Q1 结束动作：terminate → 2s 未退出再 kill（Windows 上 terminate 即强制；POSIX 给进程收尾机会）。
- Q2 风险表：按 T3 档位（系统目录 / 服务宿主 / 其他用户 / PID≤4 / 信息不可读 / Patchbay 自身或子进程 = 红；系统常用端口 = 黄；其余 = 绿）。
- Q3 详情数据来源：随 `GET /api/ports` 一次返回（点开零延迟，抽屉显示当次快照，结束前后端再复核）。
- Q4 结束后反馈：关闭确认框与抽屉 → 刷新列表 → 页头一行「已结束 PID x，端口 y 已释放」。

### 断言变更记录（从 PROGRESS 移入，2026-12-08）

- `PortsView.spec.ts` 状态点 `title` 改 `risk_reason`、受限行 `data-state` 由 `warn` 改 `fail`（017 T5/T8 语义变更）。
- 015/023 的记录见各自 spec。

## 验收记录

命令：`uv run python scripts/check.py`

```text

=== guard spec ===

=== guard: spec ===
[ok] specs/017-port-detail-release: spec.md + log.md, 22 file row(s)
[ok] PROGRESS.md 25/30 lines
[ok] TROUBLESHOOTING.md 15 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/017-port-detail-release (17 path rules)
[ok] 22 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 404 row(s) from 19 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
75 files already formatted

=== backend types ===
Success: no issues found in 44 source files

=== backend types (win32) ===
Success: no issues found in 44 source files

=== backend tests ===
........................................................................ [ 22%]
........................................................................ [ 45%]
...........................s............................................ [ 68%]
........................................................................ [ 91%]
...........................                                              [100%]
314 passed, 1 skipped in 17.67s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 69ms on 82 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/NavRail.spec.ts (2 tests) 600ms
     ✓ starts collapsed, expands, and exposes navigation links  453ms
 ✓ src/__tests__/ChatStore.spec.ts (10 tests) 323ms
 ✓ src/__tests__/WorkspacePicker.spec.ts (1 test) 447ms
     ✓ browses from the home directory and chooses a folder  441ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 467ms
     ✓ documents tokens, controls, and status dots  461ms
 ✓ src/__tests__/OnboardingWizard.spec.ts (5 tests) 1298ms
     ✓ creates a default profile from the manual form and refuses invalid input  593ms
 ✓ src/__tests__/FilePicker.spec.ts (2 tests) 708ms
     ✓ lists directories and files and emits the path relative to the workspace root  453ms
 ✓ src/__tests__/SettingsDrawer.spec.ts (3 tests) 447ms
 ✓ src/__tests__/ConfigView.spec.ts (7 tests) 1586ms
     ✓ lists profiles with default radio, source badge and doctor state  380ms
     ✓ creates a profile, sends the token once and never renders it  366ms
     ✓ follows the auth kind with the credential label and hides it for none  314ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 702ms
     ✓ renders the config view inside a config-sized dialog  355ms
     ✓ emits close from the dialog close button  335ms
 ✓ src/__tests__/ComposerBar.spec.ts (4 tests) 1395ms
     ✓ opens the file picker and inserts the picked path at the caret  931ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 2550ms
     ✓ loads both scopes with the user scope active and hides secret plaintext  517ms
     ✓ copies the masked value, then the revealed value  315ms
 ✓ src/__tests__/App.spec.ts (2 tests) 855ms
     ✓ renders the AI workspace at /ai  803ms
 ✓ src/__tests__/HistoryView.spec.ts (3 tests) 1502ms
     ✓ shows an empty state when there is no history  367ms
     ✓ renders the selected conversation as a read-only replay  741ms
     ✓ continues a conversation and navigates back to the chat  387ms
 ✓ src/__tests__/PortsView.spec.ts (15 tests) 3508ms
     ✓ shows a skeleton first, then the six-column table with IPv6 in brackets  666ms
     ✓ maps the three risk levels onto pass, warn and fail dots  349ms
     ✓ filters by search and protocol without dropping loaded data  307ms
 ✓ src/__tests__/Timeline.spec.ts (6 tests) 31ms
 ✓ src/__tests__/MarkdownBody.spec.ts (1 test) 303ms
 ✓ src/__tests__/TokenBootstrap.spec.ts (5 tests) 104ms
 ✓ src/__tests__/ChatStream.spec.ts (3 tests) 76ms
 ✓ src/__tests__/HistoryStore.spec.ts (4 tests) 50ms
 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 108ms
 ✓ src/__tests__/AiView.spec.ts (7 tests) 2604ms
     ✓ shows the first-run wizard and disables the composer when unconfigured  789ms
     ✓ keeps the topbar inside the chat column  387ms
     ✓ hides the wizard for this session when skipped, without persisting a flag  433ms
     ✓ clears the composer immediately and restores it when opening fails  312ms

 Test Files  21 passed (21)
      Tests  97 passed (97)
   Start at  21:33:43
   Duration  15.11s (transform 39.76s, setup 0ms, import 66.41s, tests 19.66s, environment 86.75s)


All checks passed.
```
