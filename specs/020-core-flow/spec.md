# 020 — 核心对话流程收口

> 开卡日期：2026-12-09 ｜ 文件地图：`log.md`

## 背景与目标
1. 让发送、等待回复、工具执行、错误恢复形成可读的一轮对话流程，贴近常见 agent 对话交互，不引入新的交互模式。
2. 发送时明确反馈正在连接；流式开始但尚无助手事件时显示等待状态；工具继续用现有可展开过程记录；失败提示和恢复动作贴近失败轮次。
3. 沿用 009 的安全边界：只重试没有助手文本和工具调用的空失败；保留部分回复，不自动重跑可能产生副作用的工具调用。

## 验收标准（DoD）
做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`Tn`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，完整输出贴进文末「验收记录」
- [x] T2 创建会话期间发送按钮显示「正在发送」并禁用；不会重复提交。
- [x] T3 已显示用户消息、尚未收到助手或工具事件时显示可访问的等待状态；收到首个助手/工具事件后等待提示消失。
- [x] T4 轮次失败时错误只在该轮显示，不再同时出现页级重复错误；空失败显示重试；401 仍提供打开配置动作。
- [x] T5 失败轮次已有部分助手文本或工具调用时，错误保留在该轮且不显示重试；未完成的工具调用不再显示为运行中。
- [x] T6 关闭会话时显示「新建对话」恢复动作；工具调用仍沿用现有过程记录与展开行为。
- [x] T7 无新增依赖、API 或工具重试策略。

## 实现要点（实现期照抄这一节，不用回读 DoD）

- `ComposerBar.vue` 新增可选 `opening: boolean` prop，默认 `false`；打开会话阶段发送按钮显示「正在发送」、禁用且保留可访问名称。
- `AiView.vue` 将 `chat.opening` 传给 `ComposerBar`；只有已失败轮次的 `chat.error` 由轮次内错误区显示，打开会话等非轮次错误继续使用页级 banner。
- `MessageList.vue` 新增可选 `turnError: string | null`、`showConfig: boolean` props；流式开始且最后一项是用户消息时显示 `role="status"` 等待提示；失败提示、重试/新建/配置动作共用一个轮次内区域。
- `chatEvents.ts` 新增 `failChatTurn(state: ChatTranscript) -> ChatTranscript`，将运行中的工具调用退出运行态并标记轮次失败；`chat.ts` 在流意外中断时调用。
- 重试权限仍由 `chat.canRetry` 和 `chat.retryNeedsNewConversation` 决定；不修改重试策略或事件协议。

## 范围

```scope
specs/CURRENT
specs/020-core-flow/spec.md
specs/020-core-flow/log.md
docs/superpowers/plans/2026-12-09-core-flow.md
docs/plan/file-map.md
PROGRESS.md
frontend/src/components/chat/ComposerBar.vue
frontend/src/components/chat/MessageList.vue
frontend/src/views/AiView.vue
frontend/src/stores/chat.ts
frontend/src/stores/chatEvents.ts
frontend/src/__tests__/AiView.spec.ts
frontend/src/__tests__/ChatStore.spec.ts
```

## 边界用例（实现时必须想到）
1. 创建会话请求延迟时，发送按钮明确反馈并防止重复提交；会话打开失败后输入恢复，错误仍显示在页级。
2. SSE 建立后暂时没有事件：等待状态出现；首个文本、思考或工具事件到达后不再显示等待状态。
3. 失败且没有助手内容或工具调用：单处显示错误和重试；重试不新增用户气泡。
4. 失败且已有部分助手文本或工具调用：保留已有内容、显示错误，但不提供重试；即使服务端只发 `turn_end(failed)` 而没有 `error` 事件，也显示通用失败提示。
5. 已关闭会话：提供新建对话动作，不显示重试动作。
6. SSE 请求返回 401：错误与「打开配置」动作同处轮次提示；打开会话阶段的 401 仍使用页级 banner。

## 不做（明确划界）
- 不改变 009 的空失败重试约定；不重试已有助手输出或工具调用的轮次。
- 不改 SSE/API、后端、历史记录、工具卡数据模型或视觉 tokens。
- 不新增自动重试、重试次数、确认步骤或新的 agent 交互范式。

## 验收记录

命令：`uv run python scripts/check.py`

```text
=== guard spec ===

=== guard: spec ===
[ok] specs/020-core-flow: spec.md + log.md, 13 file row(s)
[ok] PROGRESS.md 16/30 lines
[ok] TROUBLESHOOTING.md 17 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/020-core-flow (13 path rules)
[ok] 13 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 521 row(s) from 26 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
94 files already formatted

=== backend types ===
Success: no issues found in 55 source files

=== backend types (win32) ===
Success: no issues found in 55 source files

=== backend tests ===
........................................................................ [ 17%]
........................................................................ [ 35%]
................................s....................................... [ 53%]
........................................................................ [ 71%]
........................................................................ [ 89%]
.........................................                                [100%]
400 passed, 1 skipped in 10.08s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend


 Test Files  24 passed (24)
      Tests  124 passed (124)
   Start at  23:42:47
   Duration  6.91s (transform 16.01s, setup 1.24s, import 24.87s, tests 7.88s, environment 50.10s)

All checks passed.
```
