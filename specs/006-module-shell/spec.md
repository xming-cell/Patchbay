# 006 — 模块壳 + 左导航 + AI 工作台骨架

> 开卡日期：2026-12-04 ｜ 文件地图：log.md

## 背景与目标

1. 004 / 005 已交付独立页面，但应用还没有统一外壳。006 把 /config 收进 560px 右侧配置抽屉，把 /env 收编进 56 / 200px 左导航，并交付 /ai 三栏骨架与 /styleguide。
2. 只做壳与静态骨架：真实对话、消息流、tool cards、历史、继续对话留给 007–010；006 的输入框禁用，不伪造消息。
3. 设计系统先落地：frontend/src/styles/tokens.css 成为唯一来源；px / hex 由 guard 拦在 tokens.css 之外。

## 验收标准（DoD）

做完一项就把 [ ] 改成 [x]。第一条固定不变。编号 T1–T12。

- [x] T1 uv run python scripts/check.py 退出码 0，输出贴进文末「验收记录」
- [x] T2 / 重定向 /ai；/ai、/env、/styleguide 可达；/config 与 /providers 重定向 /ai；不建 /history 路由
- [x] T3 左导航默认 56px、可展开 200px；一级 AI / 环境变量，底部设置打开偏好抽屉；收起有 title + aria-label，展开显示文字，当前项有选中态
- [x] T4 /ai 三栏：左 rail、200px 工具列（仅 Claude Code）、对话区；顶栏左显示工具 logo + Claude Code + 默认 Profile / 模型，右为配置 / 新建 / 历史；新建与历史禁用且带 title
- [x] T5 /ai 空态明确说明对话在 007 接入；textarea 与发送按钮禁用；加载 / 未授权 / 无默认 Profile 各有可操作提示；不渲染假消息
- [x] T6 配置抽屉 560px 右侧；头部 logo + Claude Code；顶部默认配置选择器；行显示名称 / 模型 / Base URL host / 来源 / 状态 / 默认单选；编辑 / 测试 / 删除；底部从 CC Switch 导入 / 手动添加 + 边界说明；复用 004 的 store 与 API，token 不回显
- [x] T7 /env 在壳内可用，原有 EnvView 13 个用例继续通过；环境变量页仍无删除 / 编辑入口
- [x] T8 /styleguide 展示 tokens（色板 / 字号 / 间距 / 圆角）、Button 三态、Field、Dialog、status dot、两种图标尺寸
- [x] T9 tokens.css 被 main.ts 引入；style.css 已删除；tokens.css 之外没有非 0 px 与十六进制颜色（guard forbidden 新增检查）；EnvScopePanel / EnvVarRow 的硬编码 px 改成 token
- [x] T10 lucide-vue-next 安装并同步 pnpm-lock.yaml；工具 logo 从 frontend/src/assets/logos/ 本地读取，缺素材有 monogram 兜底；不出现第二个图标库
- [x] T11 窄屏：<1200px 工具列收成对话上方 select；<900px 左导航变覆盖层；顶栏动作仍可用
- [x] T12 测试：重写 App.spec；新增 AiView / ConfigDrawer / NavRail / StyleGuideView 用例；ConfigView 与 EnvView 原用例通过；无 .skip / .only

## 范围

```scope
# 优先写具体文件路径；确实整个目录才写 glob。改这里之外的文件 guard 会拦。
frontend/src/styles/tokens.css
frontend/src/main.ts
frontend/src/App.vue
frontend/src/router/index.ts
frontend/src/style.css
frontend/src/views/HomeView.vue
frontend/src/views/AiView.vue
frontend/src/views/StyleGuideView.vue
frontend/src/views/ConfigView.vue
frontend/src/components/shell/**
frontend/src/components/ui/**
frontend/src/components/config/ConfigDrawer.vue
frontend/src/components/settings/SettingsDrawer.vue
frontend/src/components/env/EnvScopePanel.vue
frontend/src/components/env/EnvVarRow.vue
frontend/src/views/EnvView.vue
frontend/src/stores/shell.ts
frontend/src/modules/tools.ts
frontend/src/assets/logos/claude.svg
frontend/src/__tests__/App.spec.ts
frontend/src/__tests__/AiView.spec.ts
frontend/src/__tests__/ConfigDrawer.spec.ts
frontend/src/__tests__/NavRail.spec.ts
frontend/src/__tests__/StyleGuideView.spec.ts
frontend/src/__tests__/ToolLogo.spec.ts
frontend/src/__tests__/ConfigView.spec.ts
frontend/package.json
frontend/pnpm-lock.yaml
frontend/index.html
scripts/guards.py
docs/plan/plan.md
```

## 边界用例（实现时必须想到）

1. 没有 Profile / Profile 未测试 / 401 未授权：/ai 不能渲染半张聊天；顶栏显示未配置，配置抽屉给出入口。
2. 配置为空、默认 select 为空、删除默认 Profile：select 与服务端默认值同步，不抛异常；编辑器保存失败保留抽屉与表单。
3. 左侧 rail 在 900px 以下展开：覆盖内容但不遮挡顶栏动作；关闭后恢复 56px；所有纯图标按钮有 title 与 aria-label。
4. 1200px 以下工具列收起：仍能识别当前工具，select 切换不改变路由；/styleguide 不依赖工具列。
5. 无 logo 素材 / 图片加载失败：用单字 monogram 兜底，不阻塞导航与配置抽屉。
6. tokens guard 跳过 tokens.css；0 允许；组件中的 rem / rgb() 不误报；只报 .vue 的 style 块与 .css。

## 不做（明确划界）

- 不接 007 / 008 真实对话、SSE、tool cards、停止、resume；不伪造消息。
- 不做 010 历史页、继续对话、history.db；不建 /history 路由。
- 不做 /system；不新增后端 API、ModuleSpec、数据库表；工具列表是前端静态注册。
- 不写全局配置、不读 ~/.claude、不写 CC Switch DB、不改系统环境变量。
- 不做浅色主题、视觉打磨、动效、空态插画；不新增第四个 UI 组件。
- 配置抽屉暂不显示 CLI 版本与真实「检查」入口（没有对应 API，007 再接）；不伪造版本号。

## 验收记录

命令：uv run python scripts/check.py

```text
=== guard spec ===

=== guard: spec ===
[ok] specs/006-module-shell: spec.md + log.md, 39 file row(s)
[ok] PROGRESS.md 19/30 lines
[ok] TROUBLESHOOTING.md 7 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/006-module-shell (31 path rules)
[ok] 41 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 149 row(s) from 6 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
32 files already formatted

=== backend types ===
Success: no issues found in 20 source files

=== backend tests ===
..............................................................s......... [ 64%]
........................................                                 [100%]
111 passed, 1 skipped in 3.77s

=== frontend types ===

=== frontend lint ===
Found 0 warnings and 0 errors.
Finished in 71ms on 38 files with 144 rules using 16 threads.

=== frontend tests ===

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 114ms
 ✓ src/__tests__/NavRail.spec.ts (2 tests) 201ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 189ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 287ms
 ✓ src/__tests__/ConfigView.spec.ts (6 tests) 626ms
 ✓ src/__tests__/AiView.spec.ts (3 tests) 416ms
 ✓ src/__tests__/App.spec.ts (2 tests) 266ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 647ms

 Test Files  8 passed (8)
      Tests  30 passed (30)
   Start at  11:32:47
   Duration  4.76s (transform 6.20s, setup 0ms, import 12.20s, tests 2.75s, environment 16.89s)


All checks passed.
```
