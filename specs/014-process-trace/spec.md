# 014 — 过程区：工具与思考收起后置顶，回答在下

> 开卡日期：2026-12-05 ｜ 文件地图：`log.md`

## 背景与目标
- 现在每一轮的工具卡按到达顺序平铺在消息流里，回答结束后仍然全部展开，且位置在回答文字下方；DSH 的做法是：流式时实时显示调用过程，这一轮结束后把过程（思考 + 工具 + 中间说明文字）收进一个可展开的折叠块，放在回答文字**上方**。
- 后端目前完全不转发 thinking（`chat_events.normalize` 只认 `text_delta`），所以 DSH 里的「思考」在 Patchbay 里根本没有数据。本卡同时把 `thinking_delta` 透传到前端。

## 验收标准（DoD）
- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 一轮结束（`turn_end` 后 `streaming` 为 false）时，该轮的思考、工具卡、中间说明文字收进一个默认折叠的「过程区」，整块位于该轮回答文字上方，可点开查看
- [x] T3 流式过程中按真实时间顺序实时显示文字、思考与工具卡，不提前折叠
- [x] T4 后端把 SDK 的 `thinking_delta` 归一成 `thinking_delta` 事件，前端落成独立的 thinking 条目并显示在过程区
- [x] T5 单测覆盖：分段与答案选择、live 模式不平铺折叠、thinking 事件映射（后端 + 前端）

## 范围

```scope
backend/src/app/schemas/chat.py
backend/src/app/services/chat_events.py
backend/tests/test_chat_events.py
frontend/src/api/chat.ts
frontend/src/stores/chatEvents.ts
frontend/src/utils/timeline.ts
frontend/src/components/chat/ProcessTrace.vue
frontend/src/components/chat/MessageList.vue
frontend/src/components/history/HistoryReplay.vue
frontend/src/views/AiView.vue
frontend/src/__tests__/Timeline.spec.ts
frontend/src/__tests__/ChatStore.spec.ts
```

## 边界用例（实现时必须想到）
1. 只有思考没有工具：过程区标题不能出现「0 个工具」。
2. 只有工具没有文字（例如末轮失败）：过程区仍然折叠显示，回答区为空。
3. 多轮对话：每条用户消息切一段；历史段永远折叠，只有最后一轮在流式时展开。
4. 历史回放没有 thinking 数据：沿用同一套分组渲染，不能崩。
5. 中断（`turn_end` reason=interrupted）也走折叠，不能把工具卡留在展开态。

## 不做（明确划界）
- 不把 thinking 落盘到历史库（`history` 表结构不动），回放里没有思考是预期。
- 不改工具卡自身的展开/收起交互与样式，只改它们的挂载位置与分组。
- 不做耗时/耗时统计、不动 Composer 与顶栏。

## 验收记录

```text

=== guard spec ===

=== guard: spec ===
[ok] specs/014-process-trace: spec.md + log.md, 15 file row(s)
[ok] PROGRESS.md 22/30 lines
[ok] TROUBLESHOOTING.md 9 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/014-process-trace (12 path rules)
[ok] 17 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 285 row(s) from 12 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
57 files already formatted

=== backend types ===
Success: no issues found in 34 source files

=== backend tests ===
........................................................................ [ 30%]
........................................................................ [ 60%]
.............s.......................................................... [ 90%]
......................                                                   [100%]
237 passed, 1 skipped in 8.15s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 59ms on 67 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/MarkdownBody.spec.ts (1 test) 124ms
 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 131ms
 ✓ src/__tests__/ChatStream.spec.ts (3 tests) 35ms
 ✓ src/__tests__/NavRail.spec.ts (2 tests) 179ms
 ✓ src/__tests__/ComposerBar.spec.ts (3 tests) 326ms
 ✓ src/__tests__/ChatStore.spec.ts (10 tests) 153ms
 ✓ src/__tests__/HistoryStore.spec.ts (4 tests) 45ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 159ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 198ms
 ✓ src/__tests__/WorkspacePicker.spec.ts (1 test) 183ms
 ✓ src/__tests__/ConfigView.spec.ts (6 tests) 522ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 614ms
 ✓ src/__tests__/Timeline.spec.ts (6 tests) 15ms
 ✓ src/__tests__/App.spec.ts (2 tests) 247ms
 ✓ src/__tests__/HistoryView.spec.ts (3 tests) 434ms
 ✓ src/__tests__/AiView.spec.ts (7 tests) 650ms

 Test Files  16 passed (16)
      Tests  65 passed (65)
   Start at  16:21:25
   Duration  6.40s (transform 15.56s, setup 0ms, import 26.26s, tests 4.01s, environment 42.25s)


All checks passed.
```

退出码 0。
