# 013 — Windows 上带 --reload 启动时 chat 起不了子进程

> 开卡日期：2026-12-05 ｜ 文件地图：`log.md`

## 背景与目标
- Windows 端 `POST /api/chat/sessions` 在 `uvicorn --reload` 下返回 502 `chat_open_failed`，消息是 `Claude SDK 连接失败: Failed to start Claude Code: `（冒号后为空）；去掉 `--reload` 立刻正常。
- 根因：uvicorn ≥0.36 在 Windows 上只要 `--reload` 或 `--workers>1` 就返回 `asyncio.SelectorEventLoop`（`uvicorn/loops/asyncio.py:8-11` + `config.py:384-385` 的 `use_subprocess`）。Windows 的 Selector 循环不支持子进程，`anyio.open_process` 抛消息为空的 `NotImplementedError`，SDK 包成 `Failed to start Claude Code: `，于是错误文本只剩冒号。
- 目标：开发时热重载与 chat 共存；再遇到同类循环时返回可执行的提示，而不是空消息。

## 验收标准（DoD）
- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 Windows 实机：`cd backend; uv run python -m app.dev` 带热重载启动后 `POST /api/chat/sessions` 返回 201
- [x] T3 在不支持子进程的循环上开会话返回 `chat_loop_unsupported`，message 同时含 `--reload` 与 `python -m app.dev`
- [x] T4 新增测试覆盖：win32 + Selector 拒绝、非 win32 放行、win32 + 非 Selector 放行、工厂返回事件循环
- [x] T5 `AGENTS.md` 起服务命令与 `TROUBLESHOOTING.md` 各记一条

## 范围

```scope
backend/src/app/dev.py
backend/src/app/services/chat_process.py
backend/src/app/services/chat.py
backend/tests/test_chat_loop.py
TROUBLESHOOTING.md
```

## 边界用例（实现时必须想到）
1. 非 Windows 跑 `python -m app.dev`：工厂返回普通循环，热重载与 chat 都正常。
2. 循环本来就是 Proactor（桌面版不带 reload）：检查放行，不产生多余错误。
3. 恢复会话（`_reconnect`）也经过 `GuardedSubprocessTransport.connect`，错误不能被包成 `chat_resume_failed`。
4. `PATCHBAY_PORT` 非法或越界：dev 启动器回落到 8000（前端 dev 代理端口）。

## 不做（明确划界）
- 不 monkeypatch `uvicorn.loops.asyncio`：隐式副作用，随 uvicorn 版本易碎。
- 不改 `backend/pyproject.toml` 的 `uvicorn[standard]>=0.32` 版本约束。
- 不动前端：错误已走既有 `{code, message}` 信封展示。

## 验收记录

命令：`uv run python scripts/check.py`（WSL，退出码 0）

Windows 实机（D:\MyFiles\projects\project4，同一 commit 的工作区）：
- `python -m uvicorn app.main:app --reload --port 8105` → `POST /api/chat/sessions` 返回 500 `{"code":"chat_loop_unsupported","message":"当前事件循环不支持子进程: Windows 下 uvicorn 的 --reload/--workers 会选择 SelectorEventLoop. 请用 `uv run python -m app.dev` 启动后端, 或去掉 --reload."}`
- `python -m app.dev` → `/api/health` 返回 `{"status":"ok"}`，同一个 `POST /api/chat/sessions` 返回 201（`state":"open"`）。

```text
=== guard spec ===

=== guard: spec ===
[ok] specs/013-windows-dev-loop: spec.md + log.md, 8 file row(s)
[ok] PROGRESS.md 21/30 lines
[ok] TROUBLESHOOTING.md 9 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/013-windows-dev-loop (5 path rules)
[ok] 1 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 270 row(s) from 11 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
57 files already formatted

=== backend types ===
Success: no issues found in 34 source files

=== backend tests ===
........................................................................ [ 30%]
........................................................................ [ 61%]
...........s............................................................ [ 91%]
....................                                                     [100%]
235 passed, 1 skipped in 9.70s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 57ms on 64 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/ChatStream.spec.ts (3 tests) 36ms
 ✓ src/__tests__/ChatStore.spec.ts (9 tests) 133ms
 ✓ src/__tests__/HistoryStore.spec.ts (4 tests) 52ms
 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 85ms
 ✓ src/__tests__/MarkdownBody.spec.ts (1 test) 185ms
 ✓ src/__tests__/NavRail.spec.ts (2 tests) 200ms
 ✓ src/__tests__/ConfigView.spec.ts (6 tests) 460ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 170ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 313ms
 ✓ src/__tests__/ComposerBar.spec.ts (3 tests) 483ms
     ✓ inserts @ at the caret  351ms
 ✓ src/__tests__/WorkspacePicker.spec.ts (1 test) 195ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 749ms
 ✓ src/__tests__/HistoryView.spec.ts (3 tests) 512ms
 ✓ src/__tests__/App.spec.ts (2 tests) 192ms
 ✓ src/__tests__/AiView.spec.ts (7 tests) 680ms

 Test Files  15 passed (15)
      Tests  58 passed (58)
   Start at  16:02:00
   Duration  7.14s (transform 13.33s, setup 0ms, import 26.44s, tests 4.44s, environment 47.32s)


All checks passed.
```
