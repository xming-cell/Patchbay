# 008 — SDK chat 后端 B：SSE 流、中断、resume 与空闲回收

> 开卡日期：2026-12-04 ｜ 文件地图：`log.md`

## 背景与目标
1. 007 已有常驻 `ClaudeSDKClient`、事件归一和每会话锁，但没有 HTTP 流、interrupt、resume 与空闲回收；008 把 `ChatService` 接到本地 API。
2. 每轮用一条 SSE 流回事件，轮末统一发 `turn_end` 收尾；停止只中断当前轮、会话保留；resume 同时支持显式打开与空闲回收后的自动接回。
3. 资源边界：同时最多 3 个活跃 client，空闲 600s 回收，后台每 30s 扫一次；按已拍板的 5D 不设 turn 级超时。

## 验收标准（DoD）
做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`Tn`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 每轮 SSE：`POST /api/chat/sessions/{session_id}/turns` 返回 `text/event-stream`，帧格式为 `data: <json>\n\n`；响应头含 `cache-control: no-cache` 与 `x-accel-buffering: no`；无 token 为 401；事件顺序为 `session_started` → … → `result` → `turn_end`，`seq` 跨轮严格递增
- [x] T3 `turn_end`：`reason` 只有 `completed` / `interrupted` / `failed` 三种；`result.is_error=false` → `completed`，`result.is_error=true` → `failed`，流在 `result` 前结束 → 先发 `error(chat_result_missing)` 再发 `turn_end(failed)`；`turn_end` 永远是本轮最后一条事件
- [x] T4 interrupt：`POST /api/chat/sessions/{session_id}/interrupt` 返回 202 与 `interrupted: true`；本轮以 `result(subtype=error_during_execution)` + `turn_end(interrupted)` 结束，会话仍为 `open`，下一轮 `send` 能继续（fake client 记录到第二次 `query`）；空闲时调用返回 202 `interrupted: false`；已关闭会话返回 409 `chat_closed`；重复调用幂等
- [x] T5 显式 resume：`POST /api/chat/sessions` 接受可选 `cli_session_id`；传入时 `ClaudeAgentOptions.resume` 等于该值，`session_info.cli_session_id` 立即等于该值；resume 失败返回 409 `chat_resume_failed`，不登记新会话且 client 工厂只被调用一次；错误信息保留 SDK 的原始原因（如 `No conversation found with session ID`）
- [x] T6 空闲回收与自动 resume：发过至少一轮的会话空闲 ≥600s 后转为 `idle`、断开 client 但保留记录；未发过消息的空会话空闲后直接 `closed`；对 `idle` 会话 `send` 时自动用 `cli_session_id` 重连（`options.resume` 正确、状态回 `open`）；重连失败返回 409 `chat_resume_failed` 且会话保持 `idle` 可重试；`send` 开始与本轮结束都刷新空闲计时
- [x] T7 容量：默认同时最多 3 个 `open` 会话，第 4 个 `open` 返回 429 `chat_capacity`；4 个并发 `open` 恰好 3 个成功、1 个 `chat_capacity`（用 pending 计数防超卖）；`close` 一个后可再 `open`；`idle` 会话不占槽
- [x] T8 close 与断开：`close` 幂等并返回 `closed` 事件；`idle` 会话 `close` 不重复调用 `disconnect`；轮进行中 `close` → SSE 以 `turn_end(interrupted)` 收尾；SSE 消费端被取消/断开 → 该会话转 `closed`、`disconnect` 恰好一次、锁释放（service 层用例覆盖）
- [x] T9 API 形状与校验：`GET /api/chat/sessions/{id}` 返回会话快照，`GET /api/chat/sessions` 返回列表；未知 id 404 `chat_session_not_found`；`OpenChatSessionRequest` 的 `profile_id`/`cwd` 为空、`ChatTurnRequest.text` 为空或超过 100000 字符均 422；所有路由都要 Bearer
- [x] T10 后台回收接线：应用 lifespan 启动扫描任务，`close_all` 取消它且不留下未完成的 task；用小间隔 + 零空闲阈值真实触发一次后台回收（断言会话进入 `idle` 或被关闭）
- [x] T11 错误归一：轮内 `AppError`（含 `chat_session_mismatch`）与未知异常不再冒泡成 HTTP 错误，而是 `error` 事件 + `turn_end(failed)`；未知异常用 `chat_internal` 且不泄露堆栈；007 中“drain 抛 `AppError`”的断言改为断言事件序列
- [x] T12 文档：`docs/plan/decision-log.md` 新增 ADR-026（传输 / 停止语义 / resume / 容量 / 无超时 / `turn_end` 六项及理由）；`PROGRESS.md` 改写为 008 当前状态；`log.md` 按 `git diff` 校正为实际文件

## 范围

```scope
# 优先写具体文件路径；确实整个目录才写 glob。改这里之外的文件 guard 会拦。
backend/src/app/api/chat.py
backend/src/app/schemas/chat.py
backend/src/app/services/chat.py
backend/src/app/main.py
backend/tests/support.py
backend/tests/test_chat_service.py
backend/tests/test_chat_api.py
docs/plan/decision-log.md
PROGRESS.md
specs/008-sdk-chat-backend-b/spec.md
specs/008-sdk-chat-backend-b/log.md
specs/CURRENT
```

## 边界用例（实现时必须想到）
1. 空 `text` / 超长 `text` / 空 `profile_id` → 422；未带 token → 401，且不 spawn client。
2. 同一会话并发 `send` → 第二个 409 `chat_busy`，进行中的轮不受影响；`interrupt` 重复调用幂等；空闲 `interrupt` 返回 `false`。
3. 第 4 个活跃会话 429；`close` 一个后可开；`idle` 不占槽；4 个并发 `open` 不超卖。
4. 显式 resume 一个不存在的 id → 409 `chat_resume_failed`，不登记会话；`idle` 自动 resume 失败后仍是 `idle`，可再次 `send` 重试。
5. `close` 后再 `send` / `interrupt` → 409 `chat_closed`；重复 `close` 返回同一个事件。
6. 轮进行中 `close` → `turn_end(interrupted)`；SSE 消费端断开 → 会话 `closed` 且 `disconnect` 恰好一次。
7. `result` 缺 `session_id` 或与 init 不一致 → `error(chat_session_mismatch)` + `turn_end(failed)`，不静默覆盖。
8. 只 `open` 未发消息的会话空闲 → 直接 `closed`（没有 `cli_session_id` 可 resume）。
9. 中文 / emoji 的 delta 在 SSE 中仍是单行 JSON，拼接后不丢字；`seq` 跨轮连续。
10. 轮内未知异常 → `error(chat_internal)` + `turn_end(failed)`，HTTP 状态仍是 200（流已开始）。

## 不做（明确划界）
- 不做前端 SSE 客户端与 Chat UI（009）。
- 不做 `history.db`、跨重启历史列表、消息持久化（010）。
- 不做 WebSocket、`Last-Event-ID`、断线重放。
- 不设任何 turn 级超时（5D）；坏 key 触发的 `api_retry` 退避只能靠用户 `interrupt` / `close` 结束。
- 不做跨进程 / 跨会话同一 `cli_session_id` 的互斥（需要持久化锁，留给 010）。
- 不呈现 `RateLimitEvent` / `ConversationResetMessage`，不新增重试状态事件。
- 不改 007 的 env 白名单、PreToolUse guard、Job Object 与进程终止逻辑。
- 不做成本阈值与预算熔断（ADR-025）。

## 验收记录

命令：`uv run python scripts/check.py`

```text

=== guard spec ===

=== guard: spec ===
[ok] specs/008-sdk-chat-backend-b: spec.md + log.md, 13 file row(s)
[ok] PROGRESS.md 21/30 lines
[ok] TROUBLESHOOTING.md 7 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/008-sdk-chat-backend-b (12 path rules)
[ok] 13 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 183 row(s) from 8 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
43 files already formatted

=== backend types ===
Success: no issues found in 26 source files

=== backend tests ===
........................................................................ [ 38%]
..............................................................s......... [ 77%]
.........................................                                [100%]
184 passed, 1 skipped in 6.97s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 70ms on 38 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 113ms
 ✓ src/__tests__/NavRail.spec.ts (2 tests) 291ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 261ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 371ms
 ✓ src/__tests__/ConfigView.spec.ts (6 tests) 797ms
 ✓ src/__tests__/AiView.spec.ts (4 tests) 629ms
     ✓ shows the unconfigured empty state and disables the composer  336ms
 ✓ src/__tests__/App.spec.ts (2 tests) 315ms
     ✓ renders the AI workspace at /ai  307ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 876ms

 Test Files  8 passed (8)
      Tests  31 passed (31)
   Start at  17:28:47
   Duration  6.36s (transform 9.61s, setup 0ms, import 16.32s, tests 3.65s, environment 22.02s)


All checks passed.
```
