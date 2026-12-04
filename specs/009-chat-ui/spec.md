# 009 — Chat UI：工作区选择、流式消息与工具卡片

> 开卡日期：2026-12-04 ｜ 文件地图：`log.md`

## 背景与目标
1. 008 已交付 SSE、中断与 resume，但 `/ai` 仍是 006 的骨架：输入禁用、没有消息流。009 把后端接成真正可用的聊天界面。
2. 按拍板结果：进入前点选工作区（仿 DeepSeek Harness，不手输路径）；Profile / 模型 / 推理强度可在首条消息前选择，并逐会话覆盖；Markdown 渲染；停止保留半截输出；只有「空失败」可重试；消息不落盘（010 再做历史）。
3. 后端为此补两项能力：受 Bearer 保护的目录浏览 API，以及 `open` 时按会话覆盖 model / effort；前端新增 SSE 客户端、chat / workspaces store 和聊天组件。

## 验收标准（DoD）
做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`Tn`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 工作区 API：`GET /api/workspaces?path=`（Bearer）返回 `{path,parent,entries,shortcuts}`；`path` 省略时用主目录，支持 `~`；`entries` 只列子目录、按名称（casefold）排序；`parent` 在文件系统根为 `null`；`shortcuts` 至少含主目录与根（Windows 为盘符）；相对路径、文件、不存在路径 → 400 `workspace_path_invalid`；无读取权限 → 403 `workspace_access_denied`；无 token → 401
- [x] T3 工作区选择：`/ai` 未选工作区时显示「选择一个工作区开始」，发送禁用，按钮打开目录弹窗（默认主目录）；弹窗可进入子目录、返回上级、确认当前目录；选中的路径显示在工作区按钮上；最近工作区最多 5 条、去重、最近在前，存 `localStorage` 的 `patchbay.recent-workspaces`（只存路径，不存消息）；取消选择不改变当前状态
- [x] T4 会话打开：首次发送才调用 `POST /api/chat/sessions`，请求含 `profile_id`、`cwd`、可选的 `model` / `effort`；返回的 `ChatSessionInfo` 带有效 `model` / `effort`；打开失败（坏 cwd、无凭据等）显示可读错误且不发送本轮，用户可重新选工作区；首条消息前不 spawn client
- [x] T5 逐会话覆盖：`OpenChatSessionRequest.model` / `effort` 可选；生效值 = 请求值或 Profile 默认值；`ANTHROPIC_MODEL` 与 `CLAUDE_CODE_EFFORT_LEVEL` 按生效值注入；`ChatSessionInfo` 回传生效值；空闲回收后的自动 resume 继续用同一组覆盖值；`model` 不在该 Profile `model_map` 的非空值里 → 400 `chat_model_invalid` 且不 spawn；空串 / 全空白 `model` → 422；非法 `effort` → 422；都不传时为 008 的默认行为
- [x] T6 SSE 流：`POST /api/chat/sessions/{id}/turns` 用 `fetch` 读取 `ReadableStream`，按空行分帧、兼容 `\r\n`，`TextDecoder(stream: true)` 不切断多字节字符；`assistant_delta` 依序拼进同一条助手消息，`session_started` 记录 session / model，`result` 记录用量与成本，`turn_end(completed)` 回到空闲；流在 `turn_end` 前结束 → 显示「连接中断」并按 T9 判断能否重试；单帧坏 JSON 被跳过且不影响后续帧
- [x] T7 工具卡片：`tool_use` 生成卡片，折叠态显示工具名 + 一行摘要（优先 `file_path` / `command` / `path`，截断 80 字符）；展开显示格式化后的 input 与对应 `tool_result` 内容；`is_error` 有可见标记；`tool_result` 先于 `tool_use` 到达时先建占位再回填，不丢结果
- [x] T8 停止：流式时发送按钮变为停止；点击只调用一次 `POST .../interrupt`，状态转 `stopping` 并继续读流直到 `turn_end`；`turn_end(interrupted)` 保留已收到的半截文本、回到空闲、不显示重试；重复点击无副作用；interrupt 请求失败只提示错误，不取消流、不 abort fetch
- [x] T9 重试：只有 `turn_end(failed)` 且本轮助手文本为空、没有工具卡片时显示「重试」；点击用同一会话重发上一条用户原文，不新增重复的用户气泡；`interrupted` 永不显示重试；失败但已有半截文本或工具卡片时只显示错误；会话已关闭 / 404 时重试改为提示「新建对话」
- [x] T10 Markdown：助手消息经 `marked` 渲染后由 `DOMPurify` 清洗；`<script>`、事件处理属性、`javascript:` 链接被移除；代码块为等宽 `<pre><code>`；链接带 `target="_blank"` 与 `rel="noopener noreferrer"`；用户消息按纯文本显示并转义；流式过程中对累积文本重新渲染
- [x] T11 错误与门禁：401 显示令牌横幅（提示 `?token=` 或配置抽屉粘贴）；`chat_busy` / `chat_closed` / `chat_session_not_found` / `chat_capacity` / `chat_cwd_invalid` / `no_credentials` 各有不暴露堆栈的可读文案；Doctor 失败只显示状态徽标与提示，不禁用发送；发送前置条件只有「有 Profile + 有本地 token + 已选工作区」
- [x] T12 输入区与新建：Enter 发送、Shift+Enter 换行、中文输入法组合期间 Enter 不发送；`@文件` 在当前光标处插入 `@`；空白输入不能发送；首条消息后 Profile / 模型 / 强度 / 工作区锁定（禁用并说明原因），新建对话后解锁；新建时若在流式先 interrupt 再 close，清空 transcript、保留工作区与选择；「历史」仍禁用并标注 010
- [x] T13 测试：后端新增工作区 API 用例（默认主目录、子目录、父级、非法路径、权限、token）与 chat 覆盖值用例（open / resume / 非法 model / 422）；前端 vitest 覆盖 T3 / T4 / T6 / T7 / T8 / T9 / T10 / T12；`AiView.spec.ts` 旧断言随新文案同步更新，不删用例
- [x] T14 文档：`docs/plan/decision-log.md` 新增 ADR-027（工作区点选、逐会话覆盖、Markdown 依赖、仅空失败重试、009 不落盘五项及理由）与 ADR-028（chat session id 权威、turn_end 后断流不关会话）；`PROGRESS.md` 改写为 009 当前状态；`log.md` 按 `git diff` 校正为实际文件
- [x] T15 多轮会话：Patchbay chat session id 在收到 SSE `session_started` 后不被 Claude CLI 的 resume id 覆盖；同一会话第二次发送仍请求 `/api/chat/sessions/{chat_id}/turns` 并正常返回；客户端在 `turn_end` 后断开不算 abandoned，服务端不关闭会话；服务层、API 层与前端各有一条回归测试
- [x] T16 模型菜单：弹层右对齐于触发按钮，宽度不超过视口（`calc(100vw - var(--sp-4))`），只纵向滚动；打开后菜单内和页面均不出现横向滚动条
- [x] T17 输入框即时清空：点击发送后输入框立刻清空，不等整轮流结束；若打开会话失败且用户尚未输入新内容，恢复原文；`AiView.spec.ts` 覆盖「发送后立即为空 / 打开失败后恢复」

## 范围

```scope
# 优先写具体文件路径；确实整个目录才写 glob。改这里之外的文件 guard 会拦。
backend/src/app/api/chat.py
backend/src/app/api/workspaces.py
backend/src/app/main.py
backend/src/app/schemas/chat.py
backend/src/app/schemas/workspace.py
backend/src/app/services/chat.py
backend/src/app/services/resolver.py
backend/src/app/services/workspace_browser.py
backend/tests/support.py
backend/tests/test_chat_api.py
backend/tests/test_chat_service.py
backend/tests/test_resolver.py
backend/tests/test_workspaces_api.py
frontend/package.json
frontend/pnpm-lock.yaml
frontend/src/api/chat.ts
frontend/src/api/profiles.ts
frontend/src/api/workspaces.ts
frontend/src/components/chat/ChatBanner.vue
frontend/src/components/chat/ChatEmpty.vue
frontend/src/components/chat/ComposerBar.vue
frontend/src/components/chat/MarkdownBody.vue
frontend/src/components/chat/MessageBubble.vue
frontend/src/components/chat/MessageList.vue
frontend/src/components/chat/ModelMenu.vue
frontend/src/components/chat/ToolCard.vue
frontend/src/components/chat/WorkspacePicker.vue
frontend/src/components/shell/AppTopbar.vue
frontend/src/stores/chat.ts
frontend/src/stores/chatEvents.ts
frontend/src/stores/workspaces.ts
frontend/src/views/AiView.vue
frontend/src/__tests__/AiView.spec.ts
frontend/src/__tests__/ChatStore.spec.ts
frontend/src/__tests__/ChatStream.spec.ts
frontend/src/__tests__/ComposerBar.spec.ts
frontend/src/__tests__/MarkdownBody.spec.ts
frontend/src/__tests__/WorkspacePicker.spec.ts
docs/plan/decision-log.md
PROGRESS.md
specs/009-chat-ui/spec.md
specs/009-chat-ui/log.md
specs/CURRENT
TROUBLESHOOTING.md
```

## 边界用例（实现时必须想到）
1. 未选工作区就点发送：不发任何网络请求，只打开工作区弹窗；空白输入发送被禁用。
2. 工作区路径：相对路径、指向文件、不存在、无权限分别 400 / 400 / 400 / 403；根目录 `parent=null`；含中文与空格的路径能列出并显示。
3. model / effort：不传 → 沿用 Profile；传 `model` 但不在 `model_map` → 400 且不 spawn；空串 / 空白 → 422；`effort=max` 合法，`effort=ultra` → 422；resume 后覆盖值不丢。
4. 流式期间再点发送：按钮已禁用；竞态下后端返回 409 `chat_busy` 时只提示，不破坏进行中的消息。
5. 停止：连点两次只发一次 interrupt；interrupt 返回 409 `chat_closed` 时提示并结束本地流式状态；停止后不自动重发。
6. 重试：`failed` 且无内容 → 可重试；`failed` 但已有半截文本 / 工具卡片 → 不可重试；`interrupted` → 不可重试；重试时会话已 404 → 提示新建。
7. 流边界：最后一条 `data:` 没有空行收尾仍能解析；`\r\n` 分隔；中文 / emoji 被 chunk 切开不损坏；坏 JSON 帧跳过后继续；没有 `turn_end` → 失败提示。
8. Markdown 安全：`<script>alert(1)</script>`、`<img src=x onerror=...>`、`[x](javascript:...)` 均不产生可执行内容；用户消息输入 `<b>x</b>` 原样显示。
9. 工具顺序：`tool_result` 先到、`tool_use` 后到；未知工具名；超长 result 可滚动。
10. 错误：401、429 `chat_capacity`、后端重启后的 404、`chat_closed` 各显示对应横幅；Doctor fail 不禁用发送。
11. 新建：流式中新建先 interrupt 再 close，不留下未处理 rejection；新建后工作区保留、模型/强度解锁、transcript 清空。
12. 输入法：组合期间按 Enter 不发送；`@` 插入到光标处而非末尾。
13. 多轮：第一轮 `session_started` 携带 CLI id 时，第二轮仍用 open 返回的 chat id；`turn_end` 后客户端 aclose / 断流，会话保持 open 且下一轮可继续。
14. 模型菜单：在视口右侧打开、窄视口（约 360px）下不产生横向滚动；模型名很长时省略号截断而不撑宽弹层。

## 不做（明确划界）
- 不做 `history.db`、`/history` 路由、消息回放与刷新后恢复（010）。
- 不持久化消息；只有最近工作区列表进 `localStorage`。
- 不做 Vite dev token 注入；401 仍用 `?token=` 或配置抽屉手工处理（009 拍板 7A）。
- 不做原生 Windows 目录选择框；工作区浏览走应用内弹窗与本地 API。
- 不做权限 / 审批 UI；会话仍是 007 的 `bypassPermissions`。
- 不做代码高亮、文件上传、真正的 `@` 文件索引或自动补全（只插入 `@` 文本）。
- 不做消息级 Markdown 增量解析；流式期间整体重渲染。
- 不做跨进程会话互斥、窗口关闭后的会话回收（010）。
- 不改 008 的 SSE 帧格式、容量 3、空闲 600s 与 `turn_end` 语义。

## 验收记录

命令：`uv run python scripts/check.py`

```text
=== guard spec ===

=== guard: spec ===
[ok] specs/009-chat-ui: spec.md + log.md, 44 file row(s)
[ok] PROGRESS.md 25/30 lines
[ok] TROUBLESHOOTING.md 8 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/009-chat-ui (44 path rules)
[ok] 6 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 227 row(s) from 9 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
47 files already formatted

=== backend types ===
Success: no issues found in 29 source files

=== backend tests ===
........................................................................ [ 34%]
........................................................................ [ 68%]
..s..............................................................        [100%]
208 passed, 1 skipped in 8.45s

=== frontend types ===

=== frontend lint ===
Found 0 warnings and 0 errors.
Finished in 63ms on 57 files with 144 rules using 16 threads.

=== frontend tests ===

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 86ms
 ✓ src/__tests__/ChatStream.spec.ts (3 tests) 115ms
 ✓ src/__tests__/MarkdownBody.spec.ts (1 test) 244ms
 ✓ src/__tests__/NavRail.spec.ts (2 tests) 290ms
 ✓ src/__tests__/ChatStore.spec.ts (6 tests) 149ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 193ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 277ms
 ✓ src/__tests__/ComposerBar.spec.ts (3 tests) 506ms
     ✓ inserts @ at the caret  322ms
 ✓ src/__tests__/WorkspacePicker.spec.ts (1 test) 238ms
 ✓ src/__tests__/ConfigView.spec.ts (6 tests) 602ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 630ms
 ✓ src/__tests__/App.spec.ts (2 tests) 150ms
 ✓ src/__tests__/AiView.spec.ts (6 tests) 503ms

 Test Files  13 passed (13)
      Tests  47 passed (47)
   Start at  00:05:28
   Duration  8.21s (transform 15.20s, setup 0ms, import 26.29s, tests 3.98s, environment 50.17s)


All checks passed.
```
