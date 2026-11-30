# 003 — Agent SDK 常驻契约 spike

> 开卡日期：2026-11-30 ｜ 文件地图：`log.md`

## 背景与目标

1. 002 已定 v7 运行时边界：全功能 Write/Edit/Bash、每会话常驻 `ClaudeSDKClient`、只保护全局 AI 配置。但 002 只验证了 CLI 层；003 要验证 Python SDK 能否支撑这套边界，避免 007 写完才发现 SDK 行为对不上。
2. 产出 `docs/spikes/chat-runtime.md` §9：安装/启动、两轮上下文、`interrupt()`、`resume`、私有 config dir、`PreToolUse` 保护、进程树、打包预检；不写产品 UI。
3. 结论回写 ADR-020 / `plan.md`；003 不把 SDK 落成 backend 依赖，用 `uv run --with` 临时环境，007 再锁 `uv.lock`。

## 验收标准（DoD）

做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`T9`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 `claude-agent-sdk==0.2.189` 可在临时环境导入；`ClaudeSDKClient` 能启动自带 binary；记录 Python / OS / SDK / binary 版本与路径
- [x] T3 同一 client 连续两轮对话，第二轮能引用第一轮内容；记录消息类型与 `session_id`
- [x] T4 `interrupt()` 后进程仍活，下一轮正常返回；记录中断前后 `ResultMessage` / 异常
- [x] T5 杀进程/退出后 `resume=session_id` 能接上；不同 config dir 明确失败；记录错误原文
- [x] T6 `permission_mode="bypassPermissions"` 下 Write/Edit/Bash 可用；`PreToolUse` hook 对受保护路径返回 deny，目标文件哈希不变；记录 hook 输入/输出
- [x] T7 `disallowed_tools` 的绝对路径 deny 规则至少一条生效；`Edit(path)` 与 `Write(path)` 的匹配差异有实测
- [x] T8 停止后进程树无残留（`psutil` / `taskkill /T /F`）；PyInstaller onedir + `--collect-all claude_agent_sdk` 或 `cli_path` 打包预检有结论
- [x] T9 结论回写 `docs/spikes/chat-runtime.md` §9 与 ADR-020（如需修订）；不写产品 UI

## 范围

```scope
specs/003-agent-sdk-spike/spec.md
specs/003-agent-sdk-spike/log.md
specs/CURRENT
PROGRESS.md
docs/spikes/chat-runtime.md
docs/plan/plan.md
docs/plan/decision-log.md
docs/plan/file-map.md
scripts/spikes/003_sdk_spike.py
```

## 边界用例（实现时必须想到）

1. SDK binary 路径含空格/中文；`cli_path` 不存在、版本不匹配、`--version` / `--help` 缺能力。
2. `interrupt()` 发生在流式输出中或工具执行中；中断后进程不退出，下一轮能否复用。
3. `resume` 时 config dir 不同、session 文件缺失、cwd 改变、并发 resume 同一 session。
4. `PreToolUse` 的 `tool_input.file_path` 遇到相对路径、`~`、符号链接、大小写差异；Bash 命令里带重定向/脚本时是否仍命中保护路径。
5. 进程树：SDK 子进程 → Claude 子进程 → shell 孙进程；`taskkill /T /F` 后无残留。
6. PyInstaller onedir 后 SDK binary 是否被收集；`collect-all` 失败时 `cli_path` 回退是否可用。

## 不做（明确划界）

- 不写产品 UI、不接 FastAPI/SSE、不做 Profile/Doctor/历史；这些是 004/007/009/010。
- 不在 `backend/pyproject.toml` 加依赖、不改 `uv.lock`；用 `uv run --with` 临时环境，007 再落。
- 不做完整安装器/签名/自动更新；只做最小 onedir 预检，完整打包在 011。
- 不承诺防恶意绕过；hook/deny 只防误改，边界见 ADR-020。
- 不选定国产 provider；用现有兼容端点或最小 mock，provider 选择在 004。

## 验收记录

命令：`uv run python scripts/check.py`

```text

=== guard spec ===

=== guard: spec ===
[ok] specs/003-agent-sdk-spike: spec.md + log.md, 9 file row(s)
[ok] PROGRESS.md 26/60 lines
[ok] TROUBLESHOOTING.md 7 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/003-agent-sdk-spike (9 path rules)
[ok] 0 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 50 row(s) from 3 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
5 files already formatted

=== backend types ===
Success: no issues found in 4 source files

=== backend tests ===
.                                                                                                         [100%]
=============================================== warnings summary ===============================================
.venv\Lib\site-packages\fastapi\testclient.py:1
  D:\MyFiles\projects\project4\backend\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
1 passed, 1 warning in 0.47s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 68ms on 10 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 D:/MyFiles/projects/project4/frontend

 ✓ src/__tests__/App.spec.ts (1 test) 16ms
   ✓ App (1)
     ✓ renders backend status 15ms

 Test Files  1 passed (1)
      Tests  1 passed (1)
   Start at  21:03:36
   Duration  2.01s (transform 156ms, setup 0ms, import 317ms, tests 16ms, environment 1.27s)


All checks passed.
```

### 收卡（T3–T9 完成，2026-11-30）

命令：`uv run python scripts/check.py`（退出码 0）

```text

=== guard spec ===

=== guard: spec ===
[ok] specs/003-agent-sdk-spike: spec.md + log.md, 9 file row(s)
[ok] PROGRESS.md 27/60 lines
[ok] TROUBLESHOOTING.md 7 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/003-agent-sdk-spike (9 path rules)
[ok] 8 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 50 row(s) from 3 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
5 files already formatted

=== backend types ===
Success: no issues found in 4 source files

=== backend tests ===
.                                                                        [100%]
============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  D:\MyFiles\projects\project4\backend\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
1 passed, 1 warning in 0.53s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 17ms on 10 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 D:/MyFiles/projects/project4/frontend

 ✓ src/__tests__/App.spec.ts (1 test) 20ms

 Test Files  1 passed (1)
      Tests  1 passed (1)
   Start at  21:51:54
   Duration  2.05s (transform 169ms, setup 0ms, import 337ms, tests 20ms, environment 1.30s)


All checks passed.
```
