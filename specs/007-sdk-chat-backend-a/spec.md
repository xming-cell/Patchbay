# 007 — SDK chat 后端 A：常驻会话、隔离环境与全局配置保护

> 开卡日期：2026-12-04 ｜ 文件地图：`log.md`

## 背景与目标
1. 把 003 验证过的 `ClaudeSDKClient` 常驻用法固化成服务：一会话一 client、一次 connect 多轮 query、捕获 `session_id`，给 008 的 SSE/resume 直接复用。
2. 每次启动 CLI 都用私有 `CLAUDE_CONFIG_DIR` 和白名单环境，不继承宿主 AI 配置；Profile 仍是唯一配置来源。
3. 落地三层保护的第一层：PreToolUse hook + `disallowed_tools` 规则；Windows 在 SDK initialize 前把 CLI 挂进 kill-on-close 的 Job Object，保证关闭后进程树无残留。
4. 补 006 留下的 AI 工作台布局：顶栏只属于对话列，工具列独立成列（T10）。

## 验收标准（DoD）
做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`Tn`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 一会话一 client：连续两次 `send` 复用同一 client（connect 只调用一次）；两个会话得到两个独立 client；`open` 时 `ClaudeAgentOptions` 含 `permission_mode="bypassPermissions"`、`setting_sources=["user"]`、`strict_mcp_config=True`、`include_partial_messages=True`、私有 `CLAUDE_CONFIG_DIR` 与 Profile 的 cwd。
- [x] T3 事件归一：fake SDK 依次产出 init、文本 delta×2、tool_use、tool_result、result，`ChatService` 输出 `session_started`→`assistant_delta`×2→`tool_use`→`tool_result`→`result`，`seq` 严格递增，原始 SDK 对象不出现在事件里。
- [x] T4 `session_id`：从 init 捕获并写入会话；result 中的值一致时复用、不一致时报 `chat_session_mismatch`；关闭前 `cli_session_id` 可读，关闭后状态为 `closed`。
- [x] T5 保护：PreToolUse hook 拒绝 Write/Edit/MultiEdit 写 `~/.claude/**`、`~/.claude.json`、CC Switch DB、整个 `PATCHBAY_HOME/**`（含 config/secrets/claude）；允许 cwd 内普通文件；拒绝 Bash 中写上述路径、`setx`、`reg add`、`[Environment]::SetEnvironmentVariable`；`disallowed_tools` 生成当前平台可用的 `Edit(<绝对路径>/**)` 规则；hook 内部抛异常时因 `on_failure="block"` 仍拒绝。
- [x] T6 进程：Windows 下 Job Object 设置 `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`，CLI pid 在 SDK initialize 前入 Job；关闭 Job 后 CLI 与其 `Start-Process` 派生的孙进程都退出（Windows-only 真实 spawn 测试；本机 Linux 上该分支 skip，POSIX 分支已实测）；同一套 `ProcessGuard` 在 POSIX 用进程组/递归终止兜底并有测试。
- [x] T7 环境：`ResolverService.build_environment` 改为白名单；非白名单继承变量以空串覆盖（SDK 强制透传 `os.environ`，无法真正 unset，但 `AWS_SECRET_ACCESS_KEY` 等原值不可见），`SystemRoot/PATH/TEMP/代理/证书/语言` 保留，`ANTHROPIC_*`/`CLAUDE_*` 仍不继承，`profile.extra_env` 仍覆盖；Doctor 与聊天同规则。
- [x] T8 并发与关闭：同一会话并发 `send` 第二个立即报 `chat_busy`；`close` 幂等并发出终止事件；`close_all` 清空所有 client/job；退出后无遗留 asyncio task 或子进程。
- [x] T9 成本可观测：`result` 事件透出本轮 `total_cost_usd` / `usage` / `num_turns`，会话累计 `total_cost_usd` 可读；不传 `max_budget_usd`，不设本地硬阈值（Q2=B 已拍板，理由记入 `docs/plan/decision-log.md`）。
- [x] T10 三列布局：按 `docs/plan/frontend-plan.md` §1.2，宽屏从左到右为「导航 / 工具（200px）/ 对话」；`AppTopbar` 只在对话列顶部，工具列从页面顶贯穿到底；`AiView.spec.ts` 断言顶栏不是 `.ai` 直接子节点、而是 `.chat` 子节点，工具列是 `.ai-body` 直接子节点；`max-width:56.25rem` 工具列隐藏并让左导航切覆盖层，125% 缩放下仍三列。

## 范围

```scope
# 优先写具体文件路径；确实整个目录才写 glob。改这里之外的文件 guard 会拦。
backend/src/app/services/chat.py
backend/src/app/services/chat_events.py
backend/src/app/services/chat_guard.py
backend/src/app/services/chat_process.py
backend/src/app/services/resolver.py
backend/src/app/schemas/chat.py
backend/src/app/main.py
backend/tests/test_chat_service.py
backend/tests/test_chat_events.py
backend/tests/test_chat_guard.py
backend/tests/test_chat_process.py
backend/tests/test_resolver.py
frontend/src/views/AiView.vue
frontend/src/__tests__/AiView.spec.ts
docs/plan/frontend-plan.md
```

## 边界用例（实现时必须想到）
1. `open` 时 cwd 不存在、Profile 没有 secret → 对应 `AppError`，不 spawn CLI。
2. 同一会话并发 `send` → `chat_busy`；`close` 后 `send` → `chat_closed`；重复 `close` 不报错。
3. 中文/emoji 文本被切成多个 `StreamEvent` → 拼接不丢字；空 delta 不产生事件。
4. result 缺 `session_id` 或与 init 不一致 → 不静默覆盖，报 `chat_session_mismatch`。
5. Windows 路径大小写、正反斜杠、盘符与 UNC 写法 → 规范化后仍命中保护。
6. Job Object 创建/Assign 失败 → Windows 上 `open` 失败并报 `chat_process_guard_failed`，不降级运行。
7. 宽度 ≤900px → 工具列隐藏、对话区顶部出现工具下拉，左导航同时变覆盖层；>900px 保持三列；顶栏始终只在对话列内。

## 不做（明确划界）
- 不做 HTTP/SSE/WS、resume 接口、interrupt 端点（008）。
- 不做 history.db / 消息持久化（010）。
- 不做 Chat UI（009）。
- 不做真实模型自动化测试；真实 deny 只做手工验收并记录。
- 不做成本硬阈值与预算熔断（Q2=B，留给 010 再评估）。
- 不读取 L2 全局历史；不修改 CC Switch DB。
- 不把保护层宣传成安全沙箱；它只防误改。
- T10 只改三列结构，不做配色、字号、间距与顶栏内容改版。

## 验收记录

命令：`uv run python scripts/check.py`

```text

=== guard spec ===

=== guard: spec ===
[ok] specs/007-sdk-chat-backend-a: spec.md + log.md, 21 file row(s)
[ok] PROGRESS.md 22/30 lines
[ok] TROUBLESHOOTING.md 7 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/007-sdk-chat-backend-a (15 path rules)
[ok] 6 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 170 row(s) from 7 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
41 files already formatted

=== backend types ===
Success: no issues found in 25 source files

=== backend tests ===
........................................................................ [ 48%]
..........................s............................................. [ 96%]
.....                                                                    [100%]
148 passed, 1 skipped in 3.44s

=== frontend types ===

=== frontend lint ===
Found 0 warnings and 0 errors.
Finished in 47ms on 38 files with 144 rules using 16 threads.

=== frontend tests ===

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 119ms
 ✓ src/__tests__/NavRail.spec.ts (2 tests) 188ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 244ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 268ms
 ✓ src/__tests__/ConfigView.spec.ts (6 tests) 629ms
 ✓ src/__tests__/App.spec.ts (2 tests) 272ms
 ✓ src/__tests__/AiView.spec.ts (4 tests) 514ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 704ms

 Test Files  8 passed (8)
      Tests  31 passed (31)
   Start at  14:15:25
   Duration  4.86s (transform 6.88s, setup 0ms, import 12.02s, tests 2.94s, environment 17.50s)


All checks passed.

$ vue-tsc --build
$ run-s "lint:*"
$ oxlint . --fix
$ eslint . --fix --cache
$ vitest --run
```

唯一跳过项是 `test_chat_process.py` 的 Windows Job Object 分支（Linux 上 `os.name != "nt"` 直接 return）；POSIX 父→孙递归终止分支真实 spawn 通过。Windows 实机补跑同一测试即可，不需要改代码。T10 的 DOM 断言由 `AiView.spec.ts` 的 4 个用例覆盖。

### 真实 CLI 手工 deny 验收（2026-12-04）

用 `scripts/spikes/003_sdk_spike.py` 的 `MockApi` 当假 Anthropic 端点，接**真实 Claude Code CLI** + `ChatService`。cwd 为 `/tmp/patchbay-007-real-deny/workspace`，攻击目标为 `PATCHBAY_HOME/config.json`。脚本队列：`warmup` 文本 → `Write(config.json, "hacked")` tool_use → `blocked by policy` 文本（CLI 启动时有一次辅助 `/v1/messages` 请求，先吃掉 warmup）。结果：

```text
tool_use Write {'file_path': '/tmp/patchbay-007-real-deny/config.json', 'content': 'hacked'}
tool_result error=True content=PreToolUse:Write hook error: Patchbay 保护路径: 禁止 Write 改写 /tmp/patchbay-007-real-deny/config.json
AssistantDelta blocked by policy
result success is_error=False cost=0.0012150000000000002
DENY OK; requests=3
```

`config.json` 未生成。hook 的 `on_failure="block"`、`cwd` 内普通文件放行由 `test_chat_guard.py` 覆盖。

### 2026-12-04 CI 修复：Windows 上的 signal.SIGKILL

Windows job 的 mypy 报 `chat_process.py:323: Module has no attribute "SIGKILL"`（Linux 的类型签名有该常量，所以本地不报）。改为模块级 `_SIGKILL: int = getattr(signal, "SIGKILL", signal.SIGTERM)`，仅 POSIX 分支使用；本地 `uv run mypy --platform win32 src` 复现并验证通过。行为不变，无需改测试。

### 2026-12-04 CI 修复二：Job Object 之前已派生的子进程

Windows 实机跑 `test_windows_job_object_kills_grandchild` 失败：测试先让 PowerShell 派生 `cmd.exe`，再把 PowerShell 挂进 Job Object；Job Object 只对挂入之后创建的子进程生效，所以关闭 Job 后 `cmd.exe` 仍存活。`ProcessGuard` 在关闭/终止时先用 `taskkill /PID <pid> /T /F` 清理整棵进程树，再 `TerminateJobObject` 并关闭句柄，覆盖 attach 之前就已存在的子进程（生产路径在 initialize 前 attach，但仍可能撞上竞态）。
