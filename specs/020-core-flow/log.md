# 020 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。

| 文件 | 动作 | 作用（一句话） | 关键位置（行号区间或函数名） |
|---|---|---|---|
| frontend/src/components/chat/ComposerBar.vue | 修改 | 发送/连接中的可见状态与防重入 | `props.opening` / `onSubmit()` |
| frontend/src/components/chat/MessageList.vue | 修改 | 等待状态及单处轮次错误/恢复动作 | `showPending` / 轮次错误区域 |
| frontend/src/views/AiView.vue | 修改 | 将 store 流程状态接到对话 UI | `displayError` / `ComposerBar` / `MessageList` |
| frontend/src/__tests__/AiView.spec.ts | 修改 | 覆盖连接中、流式等待、失败恢复的可见行为 | `it()` |
| frontend/src/stores/chat.ts | 修改 | 网络断流时统一完成失败轮次状态 | `runTurn()` |
| frontend/src/stores/chatEvents.ts | 修改 | 失败收尾时退出运行中的工具状态 | `failChatTurn()` |
| frontend/src/__tests__/ChatStore.spec.ts | 修改 | 覆盖工具调用中断后的失败状态 | `it()` |
| specs/CURRENT | 修改 | 指向当前任务卡 020 | 单行 |
| specs/020-core-flow/spec.md | 新建 | 本卡目标、验收、范围与边界 | — |
| specs/020-core-flow/log.md | 新建 | 本卡文件地图 | — |
| docs/superpowers/plans/2026-12-09-core-flow.md | 新建 | 本卡分步实现计划 | Tasks 1–2 |
| PROGRESS.md | 修改 | 收卡时更新为当前状态 | 当前状态 / 下一步 |
| docs/plan/file-map.md | 修改 | 由 `scripts/map.py` 更新任务卡地图 | 自动生成 |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 约 55k / 9k（估算） |
| 工具调用次数 | 约 45 次（估算） |
| 会话数 | 1 |
