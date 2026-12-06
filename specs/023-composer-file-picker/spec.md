# 023 — 文件引用选择器与凭据标签

> 开卡日期：2026-12-06 ｜ 文件地图：`log.md`

## 背景与目标

1. 「@文件」按钮现在只往光标插一个裸 `@`：连点就连出多个 `@`，没有任何文件列表，用户以为它坏了。ADR-015 与 `docs/plan/frontend-plan.md:82` 要求的是「打开文件选择器，把 @相对路径 插到光标处」。
2. 配置表单的凭据输入框标签固定写「Token」、占位符「可留空」；把鉴权方式切成 API key 后仍显示 Token，用户以为没有填 API key 的入口。选「无鉴权」时该框仍然显示。

## 验收标准（DoD）

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 工作区 API 支持 `include_files=true`：`entries` 每项带 `kind: "dir" | "file"`；目录在前、同类按名称 casefold 排序；不传或 false 时与 009 行为完全一致（只列目录）；非法路径 / 无权限 / 无 token 的既有响应不变
- [x] T3 文件选择器：从当前工作区根打开，只允许在根内向下、向上浏览（到根时「上级目录」禁用）；列出目录与文件；可按名称过滤；点文件发出相对根的正斜杠路径；取消 / Esc 关闭且不插入
- [x] T4 ComposerBar：点「插入 @ 文件引用」打开选择器，不再直接插裸 `@`；选中后把 `@相对路径` 插到光标处（后跟一个空格），焦点与光标回到插入点之后；无工作区、禁用或流式时按钮禁用
- [x] T5 配置表单：凭据框标签随鉴权方式显示「Token」或「API Key」；选「无鉴权」时隐藏该框且保存不发 `secret`；占位符按鉴权方式提示；「清除已保存的 token」只在需要凭据且已有凭据时出现
- [x] T6 测试：后端补 `include_files` 用例；前端 ComposerBar / FilePicker / ConfigView 各至少一条新用例；旧的 ComposerBar「直接插 @」断言按新行为同步（理由记入 `PROGRESS.md`）
- [x] T7 文档：`PROGRESS.md` 只留当前这一条状态；`log.md` 按 `git diff` 校正为实际文件

## 范围

```scope
# 优先写具体文件路径；确实整个目录才写 glob。改这里之外的文件 guard 会拦。
backend/src/app/api/workspaces.py
backend/src/app/schemas/workspace.py
backend/src/app/services/workspace_browser.py
backend/tests/test_workspaces_api.py
frontend/src/api/workspaces.ts
frontend/src/components/chat/ComposerBar.vue
frontend/src/components/chat/FilePicker.vue
frontend/src/views/AiView.vue
frontend/src/views/ConfigView.vue
frontend/src/__tests__/ComposerBar.spec.ts
frontend/src/__tests__/FilePicker.spec.ts
frontend/src/__tests__/ConfigView.spec.ts
docs/plan/plan2.md  # 预存未跟踪计划文档：本卡未改内容，仅为让 scope guard 放行
docs/plan/frontend-plan2.md  # 同上
```

## 边界用例（实现时必须想到）

1. 工作区根是 `/` 或 `C:\\`；根为 null / 空串时按钮禁用，选择器不加载
2. 文件名含空格、中文、点号、大小写混合；目录与文件同名时目录排在前
3. 选择器打开期间工作区被切换：按新根重新加载，不沿用旧列表
4. 凭据框填过内容后再切「无鉴权」：保存请求里不能出现 `secret`（后端对 none + secret 返回 422）
5. 在子目录向上浏览到根即停，不能浏览到工作区之外

## 不做（明确划界）

- 不做上传、不复制文件（ADR-015）
- 不做输入框内 `@` 触发的补全列表，只做按钮打开的选择器
- 不改工作区选择器（009）本身的行为与外观
- 不把 `@路径` 展开成文件内容（后端没有该逻辑，模型自行 Read）

## 验收记录

命令：`uv run python scripts/check.py`

```text

=== guard spec ===

=== guard: spec ===
[ok] specs/023-composer-file-picker: spec.md + log.md, 17 file row(s)
[ok] PROGRESS.md 21/30 lines
[ok] TROUBLESHOOTING.md 15 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/023-composer-file-picker (14 path rules)
[ok] 19 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 336 row(s) from 15 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
66 files already formatted

=== backend types ===
Success: no issues found in 38 source files

=== backend types (win32) ===
Success: no issues found in 38 source files

=== backend tests ===
........................................................................ [ 25%]
........................................................................ [ 51%]
...........................s............................................ [ 77%]
................................................................         [100%]
279 passed, 1 skipped in 6.39s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 46ms on 72 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 86ms
 ✓ src/__tests__/MarkdownBody.spec.ts (1 test) 229ms
 ✓ src/__tests__/NavRail.spec.ts (2 tests) 157ms
 ✓ src/__tests__/WorkspacePicker.spec.ts (1 test) 149ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 180ms
 ✓ src/__tests__/FilePicker.spec.ts (2 tests) 209ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 146ms
 ✓ src/__tests__/ChatStore.spec.ts (10 tests) 154ms
 ✓ src/__tests__/ConfigView.spec.ts (7 tests) 486ms
 ✓ src/__tests__/SettingsDrawer.spec.ts (3 tests) 157ms
 ✓ src/__tests__/ComposerBar.spec.ts (4 tests) 409ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 625ms
 ✓ src/__tests__/App.spec.ts (2 tests) 258ms
 ✓ src/__tests__/HistoryView.spec.ts (3 tests) 492ms
 ✓ src/__tests__/TokenBootstrap.spec.ts (5 tests) 38ms
 ✓ src/__tests__/AiView.spec.ts (7 tests) 834ms
 ✓ src/__tests__/ChatStream.spec.ts (3 tests) 28ms
 ✓ src/__tests__/HistoryStore.spec.ts (4 tests) 33ms
 ✓ src/__tests__/Timeline.spec.ts (6 tests) 7ms

 Test Files  19 passed (19)
      Tests  77 passed (77)
   Start at  23:12:34
   Duration  5.83s (transform 15.92s, setup 0ms, import 27.42s, tests 4.67s, environment 36.00s)


All checks passed.
```
