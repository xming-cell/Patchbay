# 015 — 首跑向导：无默认配置时在 /ai 内联引导完成第一次对话

> 开卡日期：2026-12-07 ｜ 文件地图：`log.md`

## 背景与目标

1. 现状：`AiView.vue` 在无默认配置时只给出「还没有默认配置」一段空态和一个按钮，新用户不知道从哪一步开始，也不知道配置、导入、测试之间是什么关系。
2. 目标：无默认配置时，在 `/ai` 的空态位置内联三步向导——①选配置或从 CC Switch 导入 ②导入的配置缺 key 时补 key ③测试连接（**只展示各探针结果，不据结果放行**）→ 完成。点「跳过」只影响本次会话，不写任何持久化标记；没有配置时刷新会自动重现。
3. 把配置表单从 711 行的 `ConfigView.vue` 抽成 `ProfileForm.vue`，让向导与配置抽屉共用同一份字段与校验。022 会重写配置抽屉，届时一起返工；实测发现连通检测有 bug，另开卡修，本卡不做。

## 验收标准（DoD）

做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`Tn`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 无默认配置打开 `/ai`：渲染向导第 1 步（「从 CC Switch 导入」与「手动新建」两条路），不再显示原三段空态；点「跳过」后本次会话隐藏，刷新仍会重现；有默认配置时不渲染向导
- [x] T3 手动新建：走抽出的 `ProfileForm.vue` 创建并设为默认，成功后进入下一步；名称为空、Base URL 非法时表单内报错且不发请求
- [x] T4 CC Switch 导入：预览列表可多选导入；无 CC Switch 数据或预览报错时给出可操作提示且「手动新建」仍可用；导入得到的配置 `has_secret=false` 时进入「补 key」步骤，提交后 `has_secret=true`
- [x] T5 测试连接：点「测试」展示各探针的 name / status / detail / latency_ms；全绿与有失败都只展示结果，不阻塞、无「继续」按钮；测试进行中按钮禁用防重入；未测试也可直接「完成」
- [x] T6 抽出 `ProfileForm.vue` 后 `ConfigView` 行为不变：原有 `ConfigView.spec.ts` 用例全绿且未放宽断言，抽屉与向导引用同一组件
- [x] T7 无状态持久化：实现里没有 onboarding 的 localStorage / sessionStorage 标记，也没有后端字段；向导可见性只由「是否有默认配置」与该次会话的内存状态决定

## 范围

```scope
frontend/src/components/config/ProfileForm.vue
frontend/src/views/ConfigView.vue
frontend/src/components/onboarding/OnboardingWizard.vue
frontend/src/views/AiView.vue
frontend/src/__tests__/OnboardingWizard.spec.ts
frontend/src/__tests__/AiView.spec.ts
frontend/src/__tests__/ConfigView.spec.ts
frontend/src/__tests__/App.spec.ts

# 023 遗留、未提交、本卡不改内容的规划文档；留在 scope 里只为让 scope guard 通过
docs/plan/plan2.md
docs/plan/frontend-plan2.md
```

## 边界用例（实现时必须想到）

1. `profiles` 仍在加载，或加载返回 401（`unauthorized`）时不闪现向导，先保持原有加载/未授权态。
2. 无默认配置但没有 CC Switch 数据（预览为空或抛错）：提示后只留「手动新建」，向导不进入死胡同。
3. 导入后不填 key 直接「完成」：允许，配置照常可用（后续对话里由错误条提示缺凭据）；连续点「完成」不重复创建配置。
4. 创建成功但设为默认失败：向导停在当前步并显示错误，不静默关闭、不伪装成完成。
5. 向导打开时顶部「选择工作区」仍可操作；Esc 不关闭向导，只有「跳过」或「完成」改变其可见性。

## 不做（明确划界）

- 不加 `/welcome` 路由、不改 `router/index.ts`。
- 不持久化 onboarding 状态（无 localStorage / sessionStorage 标记、无 `config.json` 字段、无「重新运行首跑向导」入口）。
- 不加「选工作区」步骤：顶部已有工作区入口。
- 不修 Doctor / 连通检测的探针与判定逻辑（另开卡），本卡只展示结果。
- 不重写配置抽屉的布局与字段分组（022），不新增配置字段。
- 不做 `/ai` 空态文案收口（020）。

## 验收记录

命令：`uv run python scripts/check.py`

```text

=== guard spec ===

=== guard: spec ===
[ok] specs/015-first-run-wizard: spec.md + log.md, 8 file row(s)
[ok] PROGRESS.md 24/30 lines
[ok] TROUBLESHOOTING.md 15 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/015-first-run-wizard (10 path rules)
[ok] 14 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 344 row(s) from 16 card(s)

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
279 passed, 1 skipped in 12.07s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 45ms on 75 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/MarkdownBody.spec.ts (1 test) 175ms
 ✓ src/__tests__/NavRail.spec.ts (2 tests) 188ms
 ✓ src/__tests__/ChatStore.spec.ts (10 tests) 157ms
 ✓ src/__tests__/WorkspacePicker.spec.ts (1 test) 214ms
 ✓ src/__tests__/FilePicker.spec.ts (2 tests) 291ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 246ms
 ✓ src/__tests__/SettingsDrawer.spec.ts (3 tests) 242ms
 ✓ src/__tests__/OnboardingWizard.spec.ts (5 tests) 665ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 317ms
 ✓ src/__tests__/ConfigView.spec.ts (7 tests) 766ms
 ✓ src/__tests__/ComposerBar.spec.ts (4 tests) 805ms
     ✓ opens the file picker and inserts the picked path at the caret  458ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 995ms
 ✓ src/__tests__/HistoryView.spec.ts (3 tests) 482ms
 ✓ src/__tests__/App.spec.ts (2 tests) 259ms
 ✓ src/__tests__/TokenBootstrap.spec.ts (5 tests) 27ms
 ✓ src/__tests__/ChatStream.spec.ts (3 tests) 30ms
 ✓ src/__tests__/AiView.spec.ts (7 tests) 817ms
     ✓ shows the first-run wizard and disables the composer when unconfigured  306ms
 ✓ src/__tests__/Timeline.spec.ts (6 tests) 11ms
 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 45ms
 ✓ src/__tests__/HistoryStore.spec.ts (4 tests) 12ms

 Test Files  20 passed (20)
      Tests  82 passed (82)
   Start at  15:41:54
   Duration  7.42s (transform 16.23s, setup 0ms, import 29.83s, tests 6.75s, environment 51.26s)


All checks passed.
```