# 017c — Windows 可测性：快速失败、数据根回落、token 粘贴框

> 开卡日期：2026-12-07 ｜ 文件地图：`log.md`

## 背景与目标
在 Windows 镜像（D:）实测发现三处红，且用户拿不到 token：
1. 后端卡在 `Waiting for application startup.` 且 CPU 100% —— `write_text_atomic` 的 `tempfile.mkstemp` 在本机对数据目录拿到 `PermissionError`，Python 3.12 对 `PermissionError` 是重试而非抛出，于是空转 3 万次；`runtime.json` 永不落盘。
2. 前端没有任何粘贴 token 的入口，手动起 vite 的人只能靠 URL。
3. Windows 默认数据根 `%LOCALAPPDATA%\patchbay` 不可写时没有兜底，也没有可读的报错。

做完之后：数据目录不可写时**秒失败并给中文提示**；Windows 上默认根不可写自动回落到仓库内 `.patchbay-data`；401 时前端弹出粘贴框；Windows 侧单测全绿。

## 验收标准（DoD）
- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 数据目录不可写时快速失败：`paths.ensure()` 与 `paths.write_text_atomic()` 抛 `DataRootError`，消息含目录路径与 `PATCHBAY_HOME` 提示；不再进 `tempfile.mkstemp` 重试环（`DataRootError` 继承 `OSError`，上层既有 `except OSError` 仍翻译成 `config_write_failed`）
- [x] T3 Windows 默认根不可写时回落到 `<仓库根>/.patchbay-data`；`PATCHBAY_HOME` 显式指定时一律优先、不回落（`choose_windows_root` 三个单测）
- [x] T4 `app/dev.py` 在未设 `PATCHBAY_PORT` 时把监听端口注入环境，`runtime.json` 里的 port 与实际监听一致
- [x] T5 任一 API 返回 401 → 清掉内存与 sessionStorage 的 token → 主区显示粘贴框；粘对 token 后当前路由重新挂载并重新取数（`RouterView :key="epoch"`）
- [x] T6 `test_ports_probe` 的用户名断言跨平台（用 `bare_user` 归一），Windows 上不再因 `DOMAIN\user` 失败
- [x] T7 vitest 提供 localStorage 垫片，Node 26 下 `AiView.spec.ts` 原断言保持不变并通过
- [x] T8 `.gitignore` 收编 `.patchbay-data/`、`artifacts/`、`fix_win.sh`、`fix_wsl.sh`
- [x] T9 `TROUBLESHOOTING.md` 增加「Windows 停在 Waiting for application startup」条；`docs/guides/windows-runbook.md` 写清 WSL→Windows 同步与起服务全流程

## 实现要点（实现期照抄这一节，不用回读 DoD）

- `backend/src/app/core/paths.py`：
  - `class DataRootError(OSError)`（继承 `OSError` 让上层 `except OSError` 继续把它翻成 `AppError`）；`FALLBACK_DIR_NAME = ".patchbay-data"`
  - `_probe_writable(directory: Path) -> bool`：`mkdir` + `os.open(O_CREAT|O_EXCL)` 探针后删掉，任何 `OSError` 返回 False（**不要**用 tempfile）
  - `choose_windows_root(local_app_data: Path, checkout: Path | None, *, writable=_probe_writable) -> Path`
  - `_checkout_root() -> Path | None`：从 `Path(__file__).resolve().parents` 找含 `pyproject.toml` 的目录
  - `write_text_atomic(path, text, mode=0o600)` 用 `os.open(path.parent / f".{path.name}.{uuid4().hex}.tmp", O_CREAT|O_EXCL|O_WRONLY, 0o600)`，失败抛 `DataRootError`；保留 fsync + `os.replace`
  - `AppPaths.ensure()` 捕获 `OSError` 抛 `DataRootError`
- `backend/src/app/dev.py`：`main()` 里 `os.environ["PATCHBAY_PORT"] = str(port)`（uvicorn 之前，端口取 `_dev_port()`）
- 前端：`frontend/src/api/session.ts`（`markUnauthorized/clearUnauthorized/isUnauthorized/onUnauthorizedChange`）；`client.ts` 401 时动态 `import('./profiles')` 清 token 再 `markUnauthorized()`（静态 import 会成环）；`TokenGate.vue`（`data-testid="token-gate"`、`#token-input`、按钮「保存并继续」、空值提示「请粘贴后端 runtime.json 里的 token」）；`AppShell.vue` 用 `v-if`/`v-else` 切换 TokenGate 与 `RouterView`，解锁后 `epoch++`
- 测试：`backend/tests/test_paths.py`（7 例）、`frontend/src/__tests__/TokenGate.spec.ts`（3 例）；`frontend/src/test/setup.ts` 垫片挂在 `vitest.config.ts` 的 `setupFiles`

## 范围

```scope
.gitignore
TROUBLESHOOTING.md
backend/src/app/core/paths.py
backend/src/app/dev.py
backend/tests/test_paths.py
backend/tests/test_ports_probe.py
docs/guides/windows-runbook.md
frontend/src/api/client.ts
frontend/src/api/session.ts
frontend/src/components/shell/AppShell.vue
frontend/src/components/shell/TokenGate.vue
frontend/src/test/setup.ts
frontend/src/__tests__/TokenGate.spec.ts
frontend/vitest.config.ts
# 2026-12-07/08 计划文档（025 /env、017d 端口退出，见 PROGRESS；不动产品代码）
docs/plan/plan2.md
docs/plan/frontend-plan2.md
```

## 边界用例（实现时必须想到）
1. `PATCHBAY_HOME` 指向不可写目录 → 直接报错，**不**回落到仓库（用户显式指定优先）
2. 数据根路径其实是文件（`NotADirectoryError`）→ 抛 `DataRootError`，不是裸 `OSError`（已测）
3. 401 后清 token → 粘贴新 token → sessionStorage 只有新值，旧值不残留（已测）
4. 空 token 提交 → 输入行内报错，不发请求、不清已有 token（已测）
5. Windows 上 `.patchbay-data` 在仓库内 → 已被 gitignore，`guard scope` 不报

## 不做（明确划界）
- 不改 PyInstaller 打包与 launcher 启动器（另卡）
- 不做路由守卫/全局登录态重构，只做「401 → 粘贴框」最小闭环
- 不动 024 的 WSL 数据源聚合
- 不把默认数据目录整体搬到仓库（只在 Windows 默认根不可写时回落）

### 断言变更记录（从 PROGRESS 移入，2026-12-08）

- `test_ports_probe` 用户名断言由 `== getpass.getuser()` 改为 `bare_user` 归一（跨平台，未放宽）。
- `AiView.spec.ts` 的断言未改，改的是 vitest setup 的 localStorage 垫片。

## 验收记录

命令：`uv run python scripts/check.py`

```text

=== guard spec ===

=== guard: spec ===
[ok] specs/017c-windows-runtime: spec.md + log.md, 14 file row(s)
[ok] PROGRESS.md 27/30 lines
[ok] TROUBLESHOOTING.md 17 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/017c-windows-runtime (14 path rules)
[ok] 19 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 426 row(s) from 21 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
76 files already formatted

=== backend types ===
Success: no issues found in 44 source files

=== backend types (win32) ===
Success: no issues found in 44 source files

=== backend tests ===
........................................................................ [ 22%]
........................................................................ [ 44%]
...........................s............................................ [ 67%]
........................................................................ [ 89%]
..................................                                       [100%]
321 passed, 1 skipped in 7.73s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 35ms on 86 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/MarkdownBody.spec.ts (1 test) 265ms
 ✓ src/__tests__/NavRail.spec.ts (2 tests) 371ms
     ✓ starts collapsed, expands, and exposes navigation links  332ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 366ms
     ✓ documents tokens, controls, and status dots  360ms
 ✓ src/__tests__/SettingsDrawer.spec.ts (3 tests) 387ms
 ✓ src/__tests__/WorkspacePicker.spec.ts (1 test) 422ms
     ✓ browses from the home directory and chooses a folder  418ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 373ms
 ✓ src/__tests__/ChatStore.spec.ts (10 tests) 374ms
 ✓ src/__tests__/FilePicker.spec.ts (2 tests) 454ms
 ✓ src/__tests__/ComposerBar.spec.ts (4 tests) 960ms
     ✓ opens the file picker and inserts the picked path at the caret  545ms
 ✓ src/__tests__/ConfigView.spec.ts (7 tests) 1554ms
     ✓ edits a profile without resending the stored token  334ms
 ✓ src/__tests__/OnboardingWizard.spec.ts (5 tests) 1599ms
     ✓ creates a default profile from the manual form and refuses invalid input  397ms
     ✓ shows doctor results without gating the finish action  551ms
     ✓ keeps manual creation available when CC Switch has no candidates  365ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 2176ms
     ✓ loads both scopes with the user scope active and hides secret plaintext  438ms
 ✓ src/__tests__/HistoryView.spec.ts (3 tests) 1118ms
     ✓ shows an empty state when there is no history  329ms
     ✓ renders the selected conversation as a read-only replay  423ms
     ✓ continues a conversation and navigates back to the chat  358ms
 ✓ src/__tests__/TokenBootstrap.spec.ts (5 tests) 216ms
 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 217ms
 ✓ src/__tests__/PortsView.spec.ts (15 tests) 2689ms
     ✓ shows a skeleton first, then the six-column table with IPv6 in brackets  603ms
 ✓ src/__tests__/ChatStream.spec.ts (3 tests) 52ms
 ✓ src/__tests__/HistoryStore.spec.ts (4 tests) 56ms
 ✓ src/__tests__/Timeline.spec.ts (6 tests) 12ms
 ✓ src/__tests__/AiView.spec.ts (7 tests) 2224ms
     ✓ shows the first-run wizard and disables the composer when unconfigured  629ms
     ✓ hides the wizard for this session when skipped, without persisting a flag  475ms
 ✓ src/__tests__/TokenGate.spec.ts (3 tests) 155ms
 ✓ src/__tests__/App.spec.ts (2 tests) 309ms
     ✓ renders the AI workspace at /ai  305ms

 Test Files  22 passed (22)
      Tests  100 passed (100)
   Start at  22:36:11
   Duration  13.48s (transform 34.38s, setup 1.89s, import 60.80s, tests 16.35s, environment 68.17s)


All checks passed.
```
