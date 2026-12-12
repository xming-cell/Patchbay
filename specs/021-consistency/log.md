# 021 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 `（待建）`。
> `scripts/map.py` 会把所有卡的这张表合并成 `docs/plan/file-map.md`，修 bug 时只读那一份。

| 文件 | 动作 | 作用（一句话） | 关键位置（行号区间或函数名） |
|---|---|---|---|
| frontend/src/components/ui/PageHeader.vue | 新建 | 四个一级页共用的标题、徽标、说明和动作区 | `PageHeader` props / actions 插槽 |
| frontend/src/components/ui/PageState.vue | 新建 | 加载骨架、错误、空态和无匹配的共享状态壳 | `PageState` props / error/action 插槽 |
| frontend/src/components/ui/DangerConfirmDialog.vue | 新建 | 危险操作统一居中的确认框和 busy/取消行为 | `DangerConfirmDialog` props / footer 插槽 |
| frontend/src/views/EnvView.vue | 修改 | 接入 PageHeader 和共享加载/错误状态 | `<PageHeader>` / `<PageState>` |
| frontend/src/views/PortsView.vue | 修改 | 接入 PageHeader 和共享加载/错误/空态状态 | `<PageHeader>` / `<PageState>` |
| frontend/src/views/PackagesView.vue | 修改 | 接入 PageHeader 和共享加载/错误/空态状态 | `<PageHeader>` / `<PageState>` |
| frontend/src/views/ToolConfigView.vue | 修改 | 接入 PageHeader 和共享加载/错误/空态状态 | `<PageHeader>` / `<PageState>` |
| frontend/src/components/ports/KillConfirmDialog.vue | 修改 | 包装统一危险确认组件并保留进程事实信息 | `Dialog` 替换为 `DangerConfirmDialog` |
| frontend/src/components/shell/QuitDialog.vue | 修改 | 包装统一危险确认组件并保留退出影响说明 | `Dialog` 替换为 `DangerConfirmDialog` |
| specs/CURRENT | 修改 | 指向当前任务卡 021 | 单行 |
| specs/021-consistency/spec.md | 新建 | 本卡目标、验收、范围与边界 | — |
| specs/021-consistency/log.md | 新建 | 本卡文件地图 | — |
| PROGRESS.md | 修改 | 收卡时更新为当前状态 | 当前状态 / 下一步 |
| docs/plan/file-map.md | 修改 | 由 `scripts/map.py` 更新任务卡地图 | 自动生成 |

「关键位置」写实现时要改的行号区间或函数名。它的唯一用途是让下一次只读那一段，
而不是把整个文件读进上下文；收卡校正预测时一起更新。

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 约 35k / 8k（估算） |
| 工具调用次数 | 约 32 次（估算） |
| 会话数 | 1 |
