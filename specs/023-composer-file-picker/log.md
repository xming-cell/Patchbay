# 023 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 `（待建）`。
> `scripts/map.py` 会把所有卡的这张表合并成 `docs/plan/file-map.md`，修 bug 时只读那一份。

| 文件 | 动作 | 作用（一句话） |
|---|---|---|
| backend/src/app/schemas/workspace.py | 修改 | 条目增加 kind（dir/file），默认 dir 保持 009 兼容 |
| backend/src/app/services/workspace_browser.py | 修改 | list_directory 支持 include_files，目录在前、同类按 casefold 排序 |
| backend/src/app/api/workspaces.py | 修改 | 新增 include_files 查询参数并透传 |
| backend/tests/test_workspaces_api.py | 修改 | 覆盖 include_files 的文件/目录/排序与默认隐藏 |
| frontend/src/api/workspaces.ts | 修改 | 条目 kind 与 listWorkspaces(includeFiles) 参数 |
| frontend/src/components/chat/FilePicker.vue | 新建 | 工作区根内浏览目录/文件、过滤、发出相对根的正斜杠路径 |
| frontend/src/components/chat/ComposerBar.vue | 修改 | @文件 按钮改为打开选择器并插入 `@相对路径`；无工作区/禁用/流式时禁用 |
| frontend/src/views/AiView.vue | 修改 | 把当前工作区传给 ComposerBar |
| frontend/src/views/ConfigView.vue | 修改 | 凭据 label/占位符随鉴权方式变化，无鉴权隐藏且不提交 secret |
| frontend/src/__tests__/ComposerBar.spec.ts | 修改 | 新行为：打开选择器并插入 `@src/a.ts `；无工作区时按钮禁用 |
| frontend/src/__tests__/FilePicker.spec.ts | 新建 | 列表、过滤、下钻、相对路径、根目录上级禁用 |
| frontend/src/__tests__/ConfigView.spec.ts | 修改 | 标签切换、无鉴权隐藏、无鉴权保存不带 secret |
| specs/CURRENT | 修改 | 指向 023 |
| specs/023-composer-file-picker/spec.md | 新建 | 本卡需求、边界、验收记录 |
| specs/023-composer-file-picker/log.md | 新建 | 本卡文件地图与消耗 |
| PROGRESS.md | 修改 | 当前状态换成 023，未决问题补改断言记录 |
| docs/plan/file-map.md | 修改 | `map.py` 自动重建（并入本卡 12 行文件表） |

预存未跟踪的 `docs/plan/plan2.md`、`docs/plan/frontend-plan2.md` 不是本卡产物（只写进 spec 的 scope 让 guard 放行），本卡未改其内容、不提交。

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 输入约 700k（含实机截图与压缩摘要重放），输出约 55k（估算，无精确计数） |
| 工具调用次数 | 约 110 次（估算，含 Windows MCP 实机操作） |
| 会话数 | 1 |
