# 010 文件地图

| 文件 | 动作 | 作用 |
|---|---|---|
| backend/src/app/core/paths.py | 改 | 增加 `history_dir` 与 `history_db`，并在 `ensure()` 建目录 |
| backend/src/app/repositories/history.py | 新建 | SQLite 建表/迁移/备份/损坏检测；conversation 与 message 的读写 |
| backend/src/app/services/history.py | 新建 | 历史业务规则：快照、归档、状态迁移、只读降级、回放数据组装 |
| backend/src/app/schemas/history.py | 新建 | 历史列表/详情/消息/归档响应的 Pydantic 模型 |
| backend/src/app/api/history.py | 新建 | `/api/history` 列表、详情、归档、取消归档；Bearer 校验 |
| backend/src/app/services/chat.py | 改 | 打开时建历史、发送时落用户消息、turn_end 落助手/工具、恢复用快照、暴露历史关联 |
| backend/src/app/schemas/chat.py | 改 | `ChatSessionInfo`/open 请求增加 `history_id`，恢复错误码扩展 |
| backend/src/app/api/chat.py | 改 | 透传 `history_id`，归档前检查活动会话 |
| backend/src/app/main.py | 改 | 启动时构造 HistoryService、标记遗留 active、注入 ChatService 与 app.state |
| backend/tests/support.py | 改 | 增加历史场景开关，注入真实 HistoryService |
| backend/tests/test_history_repository.py | 新建 | 建表、迁移、备份、损坏、幂等归档 |
| backend/tests/test_history_service.py | 新建 | 快照、用户消息即时落盘、turn_end 合并、遗留状态 |
| backend/tests/test_history_api.py | 新建 | 列表过滤、详情、404、401、归档 409 |
| backend/tests/test_chat_history.py | 新建 | 聊天写入历史、恢复快照、失败只读、追加同一条记录 |
| frontend/src/api/history.ts | 新建 | 历史列表/详情/归档/取消归档的 fetch 封装 |
| frontend/src/stores/history.ts | 新建 | 历史列表状态、筛选、详情加载、归档动作、恢复入口 |
| frontend/src/views/HistoryView.vue | 新建 | `/history` 页面：列表 + 只读回放 + 归档切换 |
| frontend/src/components/history/HistoryList.vue | 新建 | 历史行、状态、日期、Profile·模型、继续按钮 |
| frontend/src/components/history/HistoryReplay.vue | 新建 | 只读消息流与工具卡片回放 |
| frontend/src/router/index.ts | 改 | 注册 `/history` 路由 |
| frontend/src/components/shell/AppTopbar.vue | 改 | 启用 History 按钮并跳转 `/history` |
| frontend/src/views/AiView.vue | 改 | 恢复横幅、刷新自动回填、新对话清理活动 id |
| frontend/src/stores/chat.ts | 改 | `historyId`、恢复/回填、活动会话持久化、继续发送 |
| frontend/src/stores/chatEvents.ts | 改 | 从历史消息构建 transcript、恢复横幅数据 |
| frontend/src/api/chat.ts | 改 | open 请求增加 `history_id`，错误归一 |
| frontend/src/__tests__/HistoryView.spec.ts | 新建 | 列表/空态/归档/只读降级/继续跳转 |
| frontend/src/__tests__/HistoryStore.spec.ts | 新建 | 筛选、归档幂等、恢复失败状态 |
| frontend/src/__tests__/AiView.spec.ts | 改 | 恢复横幅、刷新回填、后端重启后空白 |
| frontend/src/__tests__/ChatStore.spec.ts | 改 | 历史 id 透传、活动会话存取、继续发送 |
| docs/plan/decision-log.md | 改 | 增补 ADR-029（归档优先 + 恢复策略） |
| docs/plan/file-map.md | 改 | `map.py` 自动重建文件地图 |
| PROGRESS.md | 改 | 改写为 010 当前状态、未决问题、下一步 |
| specs/CURRENT | 改 | 指向 010 |
| specs/010-history-resume/spec.md | 新建 | 本卡 DoD、范围、边界、不做 |
| specs/010-history-resume/log.md | 新建 | 本文件地图与本卡消耗 |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 18.32M 输入（缓存 16.91M，224 次请求）/ 298.5K 输出（`acp_cache` 账本） |
| 工具调用次数 | 约 300 次（估算；含 check / pytest / vitest / lint 与文件读写） |
| 会话数 | 1 |
