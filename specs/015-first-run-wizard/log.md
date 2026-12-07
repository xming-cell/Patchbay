# 015 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 `（待建）`。

| 文件 | 动作 | 作用（一句话） |
|---|---|---|
| frontend/src/components/config/ProfileForm.vue | 新建 | 从 ConfigView 抽出的配置表单：字段、校验、提交按钮，抽屉与向导共用 |
| frontend/src/views/ConfigView.vue | 修改 | 改用 ProfileForm，自身只留列表、导入与测试入口（711 → 496 行） |
| frontend/src/components/onboarding/OnboardingWizard.vue | 新建 | 三步向导：选 / 导入配置 → 补 key → 测试连接（只展示结果，不据其放行） |
| frontend/src/views/AiView.vue | 修改 | 无默认配置时在空态位置渲染向导，替代原三段空态；跳过只影响本次会话 |
| frontend/src/__tests__/OnboardingWizard.spec.ts | 新建 | 向导四分支：手动新建校验、CC Switch 导入补 key、Doctor 只展示、无候选回退 |
| frontend/src/__tests__/AiView.spec.ts | 修改 | 无默认配置显示向导、跳过不持久化（原「旧空态」用例结构替换） |
| frontend/src/__tests__/App.spec.ts | 修改 | 壳层用例原断言旧空态文案，改为断言向导渲染（结构变化，非放宽） |
| frontend/src/__tests__/ConfigView.spec.ts | 未改 | 抽组件后 7 例原样跑绿，选择器未动 |
| specs/015-first-run-wizard/spec.md | 新建 | 本卡验收标准、scope、边界与验收记录 |
| specs/015-first-run-wizard/log.md | 新建 | 本卡文件地图与消耗 |
| specs/CURRENT | 修改 | 指向 015 |
| PROGRESS.md | 修改 | 当前状态换成 015，补改断言记录与连通检测 bug 待办 |
| docs/plan/file-map.md | 修改 | `map.py` 自动重建 |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 约 470k / 52k（含 6 次压缩） |
| 工具调用次数 | 约 130 次（含 Windows MCP 实机自测） |
| 会话数 | 1 |
