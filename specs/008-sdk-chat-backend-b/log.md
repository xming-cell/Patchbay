# 008 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 `（待建）`。
> `scripts/map.py` 会把所有卡的这张表合并成 `docs/plan/file-map.md`，修 bug 时只读那一份。

| 文件 | 动作 | 作用（一句话） |
|---|---|---|
| backend/src/app/api/chat.py | 新建 | 会话 open / send(SSE) / interrupt / close / 查询路由 |
| backend/src/app/schemas/chat.py | 修改 | 新增 `turn_end`、`idle` 状态与请求/响应模型 |
| backend/src/app/services/chat.py | 修改 | interrupt、resume、空闲回收、容量与断开清理 |
| backend/src/app/main.py | 修改 | 挂 chat 路由，lifespan 启动/停止回收任务 |
| backend/tests/support.py | 修改 | 抽出可复用的 fake registry / client / 消息构造器 |
| backend/tests/test_chat_service.py | 修改 | interrupt、resume、回收、容量、断开与错误归一 |
| backend/tests/test_chat_api.py | 新建 | SSE 帧、HTTP 状态、鉴权与校验 |
| docs/plan/decision-log.md | 修改 | ADR-026：008 的六项拍板与理由 |
| docs/plan/file-map.md | 修改 | map.py 合并本卡文件表（自动生成） |
| PROGRESS.md | 修改 | 008 当前状态、未决问题、下一步 |
| specs/CURRENT | 修改 | 指向 008 |
| specs/008-sdk-chat-backend-b/spec.md | 新建 | 本卡范围、DoD 与验收记录 |
| specs/008-sdk-chat-backend-b/log.md | 新建 | 本文件地图与消耗 |

已删除：无。新增 `backend/src/app/api/chat.py` 与 `backend/tests/test_chat_api.py`。

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 4.27M 输入（缓存 3.85M，52 次请求）/ 114.0K 输出（`acp_cache` 账本） |
| 工具调用次数 | 约 60 次（估算；含 ruff / mypy / pytest / check 与前端检查） |
| 会话数 | 1 |