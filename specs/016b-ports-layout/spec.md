# 016b — 端口页布局修正（宽度 / 列宽 / 状态点）

> 开卡日期：2026-12-07 ｜ 文件地图：`log.md`

## 背景与目标

用户在真实浏览器里看到 016 端口页三个布局问题：表格比窗口窄（`max-inline-size: 72rem`）、进程列被"受限"徽章挤成半截、命令行被截断。本卡只修布局与可读性，把 016 的表格改到撑满内容区、列宽固定可预期、受限行改用行首状态点；详情抽屉、结束进程、风险三档判定留给 017。

## 验收标准（DoD）

做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`Tn`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 移除 `PortsView` 根容器的 `max-inline-size: 72rem`，页面与表格都占满 `shell-main` 可用宽度；窄视口下由 `.table-wrap` 横向滚动，不挤压列
- [x] T3 六列宽度固定为：端口 5rem / 协议 5rem / 地址 12rem / PID 5rem / 进程 14rem / 命令行自适应；进程名有独立省略容器，不再被状态点或徽章挤到只剩半截
- [x] T4 进程列的"受限"文字徽章改为行首状态点：正常 `data-state="pass"`（绿），受限 `data-state="warn"`（黄），`title` 分别说明"进程信息可读 / 不可读"；红色留给 017 的不可结束判定
- [x] T5 命令行保持单行省略，但 `title` 与单元格文本都是完整内容；进程名同样保留完整 `title`
- [x] T6 016 已有行为不回退：搜索 / 协议筛选 / 空态 / 无匹配 / 错误 banner + 重试 / 刷新防重入 / 上次刷新时刻，单测全部通过并同步更新断言

## 范围

```scope
# 优先写具体文件路径；确实整个目录才写 glob。改这里之外的文件 guard 会拦。
frontend/src/views/PortsView.vue
frontend/src/components/ports/PortsTable.vue
frontend/src/__tests__/PortsView.spec.ts
```

## 边界用例（实现时必须想到）

1. 进程名超长（>30 字符）或为空：单元格只显示省略号 + `—`，`title` 里仍是全文；不能撑破 14rem 列。
2. 受限行（`restricted=true`、无 PID）：行首黄点 + 进程格 `—`，进程格不因缺少徽章而错位。
3. 命令行极长（>2000 字符，含空格与引号）：仍单行省略，`title` 保留完整字符串，不出现横向撑破。
4. 视口宽度 1024 / 1440 / 2560：1024 时表格横向滚动且表头随滚动保持粘性；其余两档表格占满、命令行吃掉剩余宽度。

## 不做（明确划界）

- 右侧详情抽屉、父进程链、端口连接数（017）
- 结束进程 / 释放端口与后端判定接口（017）
- 风险三档（safe / caution / blocked）与红色危险点（017）
- 端口历史采样、"曾经监听"记录（不做）
- 后端 `api/ports`、schema、探针的任何改动

## 验收记录

命令：`uv run python scripts/check.py`

```text
=== guard spec ===

=== guard: spec ===
[ok] specs/016b-ports-layout: spec.md + log.md, 9 file row(s)
[ok] PROGRESS.md 23/30 lines
[ok] TROUBLESHOOTING.md 15 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/016b-ports-layout (3 path rules)
[ok] 9 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 382 row(s) from 18 card(s)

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
287 passed, 1 skipped in 17.62s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 67ms on 80 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/MarkdownBody.spec.ts (1 test) 271ms
 ✓ src/__tests__/WorkspacePicker.spec.ts (1 test) 395ms
     ✓ browses from the home directory and chooses a folder  387ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 496ms
     ✓ documents tokens, controls, and status dots  469ms
 ✓ src/__tests__/SettingsDrawer.spec.ts (3 tests) 639ms
     ✓ asks the server to shut down with the bearer token  314ms
 ✓ src/__tests__/FilePicker.spec.ts (2 tests) 1000ms
     ✓ lists directories and files and emits the path relative to the workspace root  479ms
     ✓ descends into a directory and filters the current listing  517ms
 ✓ src/__tests__/NavRail.spec.ts (2 tests) 739ms
     ✓ starts collapsed, expands, and exposes navigation links  548ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 657ms
     ✓ renders the config view inside a config-sized dialog  389ms
 ✓ src/__tests__/OnboardingWizard.spec.ts (5 tests) 1732ms
     ✓ creates a default profile from the manual form and refuses invalid input  630ms
     ✓ imports CC Switch candidates, makes one default and asks for the missing credential  331ms
     ✓ keeps manual creation available when CC Switch has no candidates  377ms
 ✓ src/__tests__/PortsView.spec.ts (7 tests) 1769ms
     ✓ shows a skeleton first, then the six-column table with IPv6 in brackets  433ms
     ✓ filters by search and protocol without dropping loaded data  493ms
 ✓ src/__tests__/ComposerBar.spec.ts (4 tests) 1988ms
     ✓ sends on Enter but not on Shift+Enter or during IME composition  324ms
     ✓ opens the file picker and inserts the picked path at the caret  1322ms
 ✓ src/__tests__/ConfigView.spec.ts (7 tests) 2556ms
     ✓ creates a profile, sends the token once and never renders it  683ms
     ✓ follows the auth kind with the credential label and hides it for none  538ms
     ✓ edits a profile without resending the stored token  390ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 2322ms
     ✓ loads both scopes with the user scope active and hides secret plaintext  392ms
     ✓ reveals a secret only after asking the local API, then hides it again  330ms
 ✓ src/__tests__/HistoryView.spec.ts (3 tests) 1268ms
     ✓ shows an empty state when there is no history  341ms
     ✓ renders the selected conversation as a read-only replay  532ms
     ✓ continues a conversation and navigates back to the chat  382ms
 ✓ src/__tests__/App.spec.ts (2 tests) 878ms
     ✓ renders the AI workspace at /ai  849ms
 ✓ src/__tests__/TokenBootstrap.spec.ts (5 tests) 127ms
 ✓ src/__tests__/Timeline.spec.ts (6 tests) 34ms
 ✓ src/__tests__/ChatStream.spec.ts (3 tests) 97ms
 ✓ src/__tests__/ChatStore.spec.ts (10 tests) 337ms
 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 191ms
 ✓ src/__tests__/HistoryStore.spec.ts (4 tests) 99ms
 ✓ src/__tests__/AiView.spec.ts (7 tests) 3326ms
     ✓ shows the first-run wizard and disables the composer when unconfigured  872ms
     ✓ keeps the topbar inside the chat column  390ms
     ✓ hides the wizard for this session when skipped, without persisting a flag  590ms
     ✓ shows the default profile model and effort when configured  432ms
     ✓ clears the composer immediately and restores it when opening fails  442ms
     ✓ restores a resumed conversation and shows the original profile snapshot  306ms

 Test Files  21 passed (21)
      Tests  89 passed (89)
   Start at  21:00:19
   Duration  15.64s (transform 36.48s, setup 0ms, import 64.02s, tests 20.92s, environment 89.56s)


All checks passed.
```
