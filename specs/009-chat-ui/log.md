# 009 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 `（待建）`。
> `scripts/map.py` 会把所有卡的这张表合并成 `docs/plan/file-map.md`，修 bug 时只读那一份。

| 文件 | 动作 | 作用（一句话） |
|---|---|---|
| backend/src/app/api/chat.py | 修改 | `open` 传 model / effort；仅 `turn_end` 前断流才关会话 |
| backend/src/app/api/workspaces.py | 新建 | 工作区目录浏览的 HTTP 入口 |
| backend/src/app/main.py | 修改 | 注册 workspaces router |
| backend/src/app/schemas/chat.py | 修改 | `OpenChatSessionRequest` 与会话信息增加 model / effort |
| backend/src/app/schemas/workspace.py | 新建 | 目录、父级、快捷入口的响应模型 |
| backend/src/app/services/chat.py | 修改 | 保存 model / effort；已发 `turn_end` 的断流不再判 abandoned |
| backend/src/app/services/resolver.py | 修改 | 环境变量按 model / effort 覆盖值注入 |
| backend/src/app/services/workspace_browser.py | 新建 | 列子目录、父级、快捷入口与错误归一 |
| backend/tests/support.py | 修改 | 测试 Profile 可配置 model_map，供覆盖用例使用 |
| backend/tests/test_chat_api.py | 修改 | 覆盖 open 请求的 model / effort 与错误码 |
| backend/tests/test_chat_service.py | 修改 | 覆盖 spawn / resume 的生效值与非法模型 |
| backend/tests/test_resolver.py | 修改 | 覆盖 model / effort 的环境变量覆盖 |
| backend/tests/test_workspaces_api.py | 新建 | 工作区 API 的正常、非法、权限与 token 用例 |
| frontend/package.json | 修改 | 增加 marked、dompurify 依赖 |
| frontend/pnpm-lock.yaml | 修改 | 锁定新增前端依赖 |
| frontend/src/api/chat.ts | 新建 | 会话 HTTP 与 SSE 流解析；提前结束读取时 cancel 响应体 |
| frontend/src/api/profiles.ts | 修改 | 导出 authHeaders，供 chat API 复用 |
| frontend/src/api/workspaces.ts | 新建 | 工作区列表请求 |
| frontend/src/components/chat/ChatBanner.vue | 新建 | 错误 / 提示横幅 |
| frontend/src/components/chat/ChatEmpty.vue | 新建 | 未选工作区与首条消息前的空态 |
| frontend/src/components/chat/ComposerBar.vue | 新建 | 输入、发送 / 停止 / 重试与锁定态 |
| frontend/src/components/chat/MarkdownBody.vue | 新建 | marked + DOMPurify 的助手消息渲染 |
| frontend/src/components/chat/MessageBubble.vue | 新建 | 用户 / 助手消息与工具卡片容器 |
| frontend/src/components/chat/MessageList.vue | 新建 | 消息列表与自动滚动 |
| frontend/src/components/chat/ModelMenu.vue | 新建 | 按 Profile 分组的模型与强度选择；弹层右对齐、限宽、只纵向滚动 |
| frontend/src/components/chat/ToolCard.vue | 新建 | 工具调用折叠 / 展开与结果回填 |
| frontend/src/components/chat/WorkspacePicker.vue | 新建 | 目录浏览弹窗与最近工作区 |
| frontend/src/components/shell/AppTopbar.vue | 修改 | 显示工作区、启用新建、历史仍禁用 |
| frontend/src/stores/chat.ts | 新建 | 会话状态机；用 open 返回的 chat id，`turn_end` 后继续读到 EOF |
| frontend/src/stores/chatEvents.ts | 新建 | SSE reducer；不把 CLI session id 覆盖 chat id |
| frontend/src/stores/workspaces.ts | 新建 | 当前工作区、目录列表、最近 5 个（localStorage） |
| frontend/src/views/AiView.vue | 修改 | 组装空态、消息区、输入区与弹窗；发送即清空输入框，打开失败时恢复原文 |
| frontend/src/__tests__/AiView.spec.ts | 修改 | 新空态、工作区与发送可用性断言 |
| frontend/src/__tests__/ChatStore.spec.ts | 新建 | chat store 的会话打开、流式、工具卡、停止、重试、401 与多轮 |
| frontend/src/__tests__/ChatStream.spec.ts | 新建 | SSE 分帧、CRLF、坏 JSON、401 与提前结束 cancel |
| frontend/src/__tests__/ComposerBar.spec.ts | 新建 | 发送键、锁定态与 @ 插入 |
| frontend/src/__tests__/MarkdownBody.spec.ts | 新建 | Markdown 渲染与 XSS 清洗 |
| frontend/src/__tests__/WorkspacePicker.spec.ts | 新建 | 浏览、父级、最近工作区与选择 |
| docs/plan/decision-log.md | 修改 | 新增 ADR-027（009 五项拍板）与 ADR-028（会话 id / 断流语义） |
| PROGRESS.md | 修改 | 改写为 009 当前状态 |
| specs/009-chat-ui/spec.md | 新建 | 本卡需求、边界与验收 |
| specs/009-chat-ui/log.md | 新建 | 本表 |
| specs/CURRENT | 修改 | 008 → 009 |
| TROUBLESHOOTING.md | 修改 | 记录 Windows 慢源、本地 wheel 与 UV_NO_SYNC 的排障步骤 |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 33.10M 输入（缓存 31.75M，353 次请求）/ 364.9K 输出（`acp_cache` 账本，含 Windows 实机复测） |
| 工具调用次数 | 约 220 次（估算；含 Windows MCP 截图与交互、lint / test / check 与前端构建子进程） |
| 会话数 | 1 |
