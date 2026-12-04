# 006 文件地图

> 开卡时写预测，收卡时按 git diff --name-only 校正成实际。
> 路径写仓库相对路径（正斜杠）。
> scripts/map.py 会把所有卡的这张表合并成 docs/plan/file-map.md，修 bug 时只读那一份。

| 文件 | 动作 | 作用（一句话） |
|---|---|---|
| specs/006-module-shell/spec.md | 新建 | 006 的 DoD、范围与验收记录 |
| specs/006-module-shell/log.md | 新建 | 本卡文件地图与消耗 |
| specs/CURRENT | 修改 | 指向 006 |
| PROGRESS.md | 修改 | 006 状态、未决与下一步 |
| frontend/src/styles/tokens.css | 新建 | tokens 唯一来源 + 旧变量兼容别名 |
| frontend/src/main.ts | 修改 | 引入 tokens.css |
| frontend/src/App.vue | 修改 | 套上 AppShell |
| frontend/src/router/index.ts | 修改 | / → /ai，收编 /env，去掉 /config 页面 |
| frontend/src/views/AiView.vue | 新建 | AI 三栏骨架、空态与禁用输入 |
| frontend/src/views/StyleGuideView.vue | 新建 | tokens 与三个组件的自检页 |
| frontend/src/views/ConfigView.vue | 修改 | 改成配置抽屉内容，按 frontend-plan 2.2 重排 |
| frontend/src/components/shell/AppShell.vue | 新建 | rail + 主内容布局 |
| frontend/src/components/shell/NavRail.vue | 新建 | 56 / 200 左导航与设置入口 |
| frontend/src/components/shell/AppTopbar.vue | 新建 | AI 顶栏：工具 / Profile / 模型 / 动作 |
| frontend/src/components/shell/ToolRail.vue | 新建 | 200px 工具列，仅 Claude Code |
| frontend/src/components/shell/ToolLogo.vue | 新建 | 工具 logo + 加载失败 monogram 兜底 |
| frontend/src/components/ui/Button.vue | 新建 | primary / ghost / danger + 图标按钮 |
| frontend/src/components/ui/Field.vue | 新建 | label + input + 错误行 |
| frontend/src/components/ui/Dialog.vue | 新建 | 遮罩 + 右侧抽屉 / 居中 |
| frontend/src/components/config/ConfigDrawer.vue | 新建 | 560px 配置抽屉外壳 |
| frontend/src/components/settings/SettingsDrawer.vue | 新建 | 偏好设置占位抽屉 |
| frontend/src/components/env/EnvScopePanel.vue | 修改 | visually-hidden 的 1px 改用 --bw |
| frontend/src/components/env/EnvVarRow.vue | 修改 | chip 的 999px 改用 --r-pill |
| frontend/src/views/EnvView.vue | 修改 | tab 的 999px 改用 --r-pill |
| frontend/src/stores/shell.ts | 新建 | rail / 配置 / 设置抽屉状态 |
| frontend/src/modules/tools.ts | 新建 | 前端静态工具注册（仅 Claude Code） |
| frontend/src/assets/logos/claude.svg | 新建 | 本地单色工具 logo |
| frontend/src/__tests__/App.spec.ts | 修改 | 重写 / → /ai 的壳测试 |
| frontend/src/__tests__/AiView.spec.ts | 新建 | 空态、禁用输入、配置入口 |
| frontend/src/__tests__/ConfigDrawer.spec.ts | 新建 | 抽屉打开 / 关闭、2.2 内容 |
| frontend/src/__tests__/NavRail.spec.ts | 新建 | 56 / 200、aria、设置入口 |
| frontend/src/__tests__/StyleGuideView.spec.ts | 新建 | tokens、圆角与组件展示 |
| frontend/src/__tests__/ToolLogo.spec.ts | 新建 | logo 加载失败回退 monogram |
| frontend/package.json | 修改 | 加 lucide-vue-next 依赖 |
| frontend/pnpm-lock.yaml | 修改 | 同步依赖锁 |
| frontend/index.html | 修改 | 中文 lang + Patchbay title |
| scripts/guards.py | 修改 | forbidden 增加 .vue/.css 的 px / hex 检查 |
| docs/plan/plan.md | 修改 | 标记 006 交付、下一张 007 |
| docs/plan/file-map.md | 修改 | map.py 合并本卡文件表（自动生成） |

已删除：frontend/src/style.css（Vite 模板样式）、frontend/src/views/HomeView.vue（health 探针页）。两者不再被 import；删除记录保留在本行，不进上方文件表。

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 约 85k / 约 25k |
| 工具调用次数 | 约 60 |
| 会话数 | 1 |
