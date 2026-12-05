# 014 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。

| 文件 | 动作 | 作用（一句话） |
|---|---|---|
| backend/src/app/schemas/chat.py | 修改 | 新增 ThinkingDelta 事件并进 ChatEvent 联合 |
| backend/src/app/services/chat_events.py | 修改 | 把 SDK 的 thinking_delta 归一成事件 |
| backend/tests/test_chat_events.py | 修改 | thinking 映射的契约测试 |
| frontend/src/api/chat.ts | 修改 | ThinkingDeltaEvent 类型 |
| frontend/src/stores/chatEvents.ts | 修改 | thinking 条目、按内容块切开文字、block 指针 |
| frontend/src/utils/timeline.ts | 新建 | 按用户消息分段，选出回答与过程项 |
| frontend/src/components/chat/ProcessTrace.vue | 新建 | 折叠的过程区（思考 + 工具 + 中间文字）+ 回答 |
| frontend/src/components/chat/MessageList.vue | 修改 | 改成按 timeline 渲染 |
| frontend/src/components/history/HistoryReplay.vue | 修改 | 回放复用同一套分组 |
| frontend/src/views/AiView.vue | 修改 | 把 streaming 传给列表驱动 live 模式 |
| frontend/src/__tests__/Timeline.spec.ts | 新建 | 分组与答案选择的单测 |
| frontend/src/__tests__/ChatStore.spec.ts | 修改 | thinking 事件落库断言 |
| specs/CURRENT | 修改 | 指向 014 |
| PROGRESS.md | 修改 | 当前状态换成 014，补改断言记录 |
| docs/plan/file-map.md | 修改 | map.py 自动重建 |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 约 210k / 22k（含 2 次压缩） |
| 工具调用次数 | 约 44 次 |
| 会话数 | 1 |
