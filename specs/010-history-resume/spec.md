# 010 — L3 历史 + 继续对话

开卡日期：2026-12-05
文件地图：[log.md](log.md)

## 背景与目标

1. 009 的对话只活在内存，刷新页面或重启后端就丢；本卡把会话写入 app 自有的 `history/history.db`，并在右上角提供历史入口与只读回放。
2. 历史采用「归档优先」：只做手动归档/恢复，不自动清理、不永久删除；归档只影响列表可见性，不搬文件、不删 CLI session。
3. 「继续此对话」使用原 Profile 快照（名称、base_url、model、effort）和同一条私有 CLI session 恢复；session 文件丢失、损坏、Profile 被删或 CLI 恢复失败时降级为只读，不偷偷换配置、不偷偷新建会话。

## 验收标准 DoD

- [x] T1 `uv run python scripts/check.py` 退出码 0，完整输出贴入「验收记录」。
- [x] T2 首次启动创建 `history/history.db`，使用 `PRAGMA user_version` 迁移（当前 schema 版本 1）；启动时先备份为 `history/history.db.bak`；`PRAGMA integrity_check` 失败或版本高于当前时进入只读模式，保留原文件，不静默重建。
- [x] T3 打开聊天会话即写一条 conversation（`profile_snapshot` 含名称/base_url/model/effort，不含任何 secret；另存 cwd、tool_id、cli_session_id、cli_version、status）；用户消息在 `POST /turns` 返回流之前同步落盘；助手文本与工具调用在 `turn_end` 一次性落盘；后端启动时把遗留的 `active` conversation 标为 `interrupted`。
- [x] T4 新增 `GET /api/history`（未归档/已归档过滤、倒序、limit/offset）、`GET /api/history/{id}`（详情含消息与 profile 快照）、`POST /api/history/{id}/archive`、`POST /api/history/{id}/unarchive`；全部要求本地 Bearer token；未知 id 返回 404，运行中的会话归档返回 409 `history_active`。
- [x] T5 `POST /api/chat/sessions` 支持携带 `history_id` 恢复：沿用快照中的 model/effort/base_url，跳过「model 必须在当前 model_map」的校验；新输入追加到同一条 conversation，不复制新记录；恢复失败返回可分类错误并保持该历史只读。
- [x] T6 前端新增 `/history`：左侧列表显示日期、标题、工具、Profile·模型、状态、「继续此对话」；右侧只读回放用户消息、助手 Markdown、可展开工具卡片；顶部可切换「未归档/已归档」并可归档/恢复；窄屏列表与回放同一路由下切换。
- [x] T7 点「继续此对话」后跳转 `/ai`，顶部显示「已恢复 · <日期> 的会话」与原 Profile/模型快照，输入区可继续发送；恢复失败留在历史页并显示只读提示与原始错误文本。
- [x] T8 页面刷新且后端仍存活时，`/ai` 通过 `sessionStorage/localStorage` 中的活动会话 id 自动回填历史消息并保留可继续状态；后端重启后 id 失效则回到空白新对话，不自动恢复。
- [x] T9 归档不删除 CLI session 与消息；继续已归档会话时先自动取消归档再恢复。
- [x] T10 文档：`docs/plan/decision-log.md` 增补 ADR-029（D-11 改为归档优先、永久删除后续且仅手动、不做自动删除；记录 Q2–Q5 策略）；`PROGRESS.md` 改写为 010 当前状态；`specs/CURRENT` 为 010。

## 范围

```scope
backend/src/app/core/paths.py
backend/src/app/repositories/history.py
backend/src/app/services/history.py
backend/src/app/schemas/history.py
backend/src/app/api/history.py
backend/src/app/services/chat.py
backend/src/app/schemas/chat.py
backend/src/app/api/chat.py
backend/src/app/main.py
backend/tests/support.py
backend/tests/test_history_repository.py
backend/tests/test_history_service.py
backend/tests/test_history_api.py
backend/tests/test_chat_history.py
backend/tests/test_chat_api.py
backend/tests/test_chat_service.py
frontend/src/api/history.ts
frontend/src/stores/history.ts
frontend/src/views/HistoryView.vue
frontend/src/components/history/HistoryList.vue
frontend/src/components/history/HistoryReplay.vue
frontend/src/router/index.ts
frontend/src/components/shell/AppTopbar.vue
frontend/src/views/AiView.vue
frontend/src/stores/chat.ts
frontend/src/stores/chatEvents.ts
frontend/src/api/chat.ts
frontend/src/__tests__/HistoryView.spec.ts
frontend/src/__tests__/HistoryStore.spec.ts
frontend/src/__tests__/AiView.spec.ts
frontend/src/__tests__/ChatStore.spec.ts
docs/plan/decision-log.md
PROGRESS.md
specs/CURRENT
specs/010-history-resume/spec.md
specs/010-history-resume/log.md
```

## 边界用例（至少覆盖以下场景）

1. **空历史**：`GET /api/history` 返回空列表而不是 500；`/history` 显示空态并可返回 `/ai`。
2. **重复归档**：对已归档会话再次 archive 幂等返回 200；unarchive 未归档会话同样幂等。
3. **运行中归档**：当前聊天会话正在流式输出时归档 → 409 `history_active`，DB 的 `archived_at` 不变。
4. **恢复时 cwd 不存在**：返回 `chat_cwd_invalid`，历史详情仍可只读查看，不创建新会话。
5. **恢复时 Profile 已删/无 secret**：返回 `chat_resume_profile_missing` 或 `no_credentials`，历史标记只读，不切换到默认 Profile。
6. **私有 CLI session 丢失或损坏**：CLI 报错归类为 `chat_resume_failed`，保留原始错误文本，历史只读。
7. **CLI 版本不同**：不设版本门槛，正常尝试；失败按恢复失败分类并展示记录中的 `cli_version`。
8. **DB 损坏/版本过新**：服务进入只读，API 返回 503 `history_unavailable` 与原因；原 `history.db` 不被删除或覆盖。
9. **刷新/重启**：页面刷新且后端存活 → 自动回填；后端重启 → 活动 id 失效，`/ai` 空白，不偷偷 resume。
10. **并发恢复同一 session**：第二个恢复请求得到 `chat_busy` 或独立的新 live session（不得双写同一条 conversation），不得损坏历史。

## 不做

- 不做自动清理、保留天数、磁盘配额、后台定时归档。
- 不做永久删除、单条删除、清空全部；这些留给后续卡，且只能手动。
- 不做导出、全文搜索、批量归档、收藏、按闲置天数预览。
- 不做全局 `~/.claude` 历史导入或扫描；只读 app 私有 `claude/` 与 `history.db`。
- 不做桌面壳、打包、首跑向导；仍按浏览器 + 本地后端的形态验收。
- 不改 009 已定的事件协议语义；只在事件之外增加历史落盘副作用。

## 验收记录

命令：`uv run python scripts/check.py`

```text

=== guard spec ===

=== guard: spec ===
[ok] specs/010-history-resume: spec.md + log.md, 35 file row(s)
[ok] PROGRESS.md 25/30 lines
[ok] TROUBLESHOOTING.md 8 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/010-history-resume (36 path rules)
[ok] 35 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 262 row(s) from 10 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
55 files already formatted

=== backend types ===
Success: no issues found in 33 source files

=== backend tests ===
........................................................................ [ 31%]
........................................................................ [ 62%]
.......s................................................................ [ 93%]
................                                                         [100%]
231 passed, 1 skipped in 9.13s

=== frontend types ===

=== frontend lint ===
Found 0 warnings and 0 errors.
Finished in 64ms on 64 files with 144 rules using 16 threads.

=== frontend tests ===

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 129ms
 ✓ src/__tests__/NavRail.spec.ts (2 tests) 259ms
 ✓ src/__tests__/ChatStream.spec.ts (3 tests) 40ms
 ✓ src/__tests__/HistoryStore.spec.ts (4 tests) 54ms
 ✓ src/__tests__/ChatStore.spec.ts (9 tests) 211ms
 ✓ src/__tests__/MarkdownBody.spec.ts (1 test) 265ms
 ✓ src/__tests__/ConfigView.spec.ts (6 tests) 724ms
 ✓ src/__tests__/WorkspacePicker.spec.ts (1 test) 288ms
 ✓ src/__tests__/ComposerBar.spec.ts (3 tests) 509ms
     ✓ inserts @ at the caret  327ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 302ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 237ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 1018ms
 ✓ src/__tests__/HistoryView.spec.ts (3 tests) 954ms
     ✓ renders the selected conversation as a read-only replay  434ms
 ✓ src/__tests__/App.spec.ts (2 tests) 382ms
     ✓ renders the AI workspace at /ai  370ms
 ✓ src/__tests__/AiView.spec.ts (7 tests) 1261ms
     ✓ shows the unconfigured empty state and disables the composer  387ms

 Test Files  15 passed (15)
      Tests  58 passed (58)
   Start at  14:56:56
   Duration  9.47s (transform 20.82s, setup 0ms, import 37.21s, tests 6.64s, environment 55.96s)


All checks passed.
```
