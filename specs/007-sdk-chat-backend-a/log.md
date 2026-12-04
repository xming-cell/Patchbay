# 007 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 `（待建）`。
> `scripts/map.py` 会把所有卡的这张表合并成 `docs/plan/file-map.md`，修 bug 时只读那一份。

| 文件 | 动作 | 作用（一句话） |
|---|---|---|
| backend/src/app/services/chat.py | 新建 | ChatService：会话打开/发送/关闭、每会话 client 与锁 |
| backend/src/app/services/chat_events.py | 新建 | SDK 消息到 ChatEvent 的归一 |
| backend/src/app/services/chat_guard.py | 新建 | 保护路径、Bash 命令判定、PreToolUse hook、disallowed_tools |
| backend/src/app/services/chat_process.py | 新建 | Windows Job Object 与 POSIX 进程组兜底 |
| backend/src/app/services/resolver.py | 修改 | 继承环境改为白名单 |
| backend/src/app/schemas/chat.py | 新建 | 事件与会话的 Pydantic 模型 |
| backend/src/app/main.py | 修改 | lifespan 关闭所有 chat 会话 |
| backend/tests/test_chat_service.py | 新建 | 会话生命周期、并发、关闭、成本透出 |
| backend/tests/test_chat_events.py | 新建 | 事件序列与字段归一 |
| backend/tests/test_chat_guard.py | 新建 | 保护路径/Bash 判定/hook 拒绝 |
| backend/tests/test_chat_process.py | 新建 | Job Object 真实 spawn（Windows）与进程组兜底 |
| backend/tests/test_resolver.py | 修改 | 白名单行为 |
| frontend/src/views/AiView.vue | 修改 | T10：顶栏移入对话列，工具列独立成列 |
| frontend/src/__tests__/AiView.spec.ts | 修改 | T10：三列结构与顶栏归属断言 |
| docs/plan/frontend-plan.md | 修改 | T10 断点从 1200px 调到 900px，125% 缩放仍三列 |
| docs/plan/decision-log.md | 修改 | 记录 007 的 env/成本/Job 决策 |
| docs/plan/file-map.md | 修改 | map.py 合并本卡文件表（自动生成） |
| specs/CURRENT | 修改 | 指向 007 |
| specs/007-sdk-chat-backend-a/spec.md | 新建 | 本卡范围、DoD 与验收记录 |
| specs/007-sdk-chat-backend-a/log.md | 新建 | 本文件地图与消耗 |
| PROGRESS.md | 修改 | 当前状态与未决问题 |

已删除：无。

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 18.15M 输入（缓存 17.33M，230 次请求）/ 219.2K 输出（`acp_cache` 账本） |
| 工具调用次数 | 约 200 次（估算；含 ruff / mypy / pytest / check 与真实 CLI 探针子进程） |
| 会话数 | 1 |
