# 025 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 `（待建）`。
> `scripts/map.py` 会把所有卡的这张表合并成 `docs/plan/file-map.md`，修 bug 时只读那一份。

| 文件 | 动作 | 作用（一句话） | 关键位置（行号区间或函数名） |
|---|---|---|---|
| backend/src/app/schemas/env.py | 修改 | 为变量与 PATH 条目补充重做页面所需的类型化元数据 | `PathEntry` / `EnvVariable` |
| backend/src/app/repositories/windows_env.py | 修改 | 读取注册表类型并安全打开 PATH 目录 | `RawEnvVar` / `WindowsEnvSource` |
| backend/src/app/services/env_vars.py | 修改 | 安全展开密钥引用并生成限时 PATH 元数据 | `_lookup()` / `_bounded_isdir()` / `split_path()` |
| backend/src/app/api/env.py | 修改 | 增加本地认证保护的打开目录路由 | `open_environment_path()` |
| backend/tests/support.py | 修改 | 为 API 测试假环境源提供打开目录边界 | `FakeEnvSource.open_path()` |
| backend/tests/test_env_vars.py | 修改 | 验证元数据、PATH 分隔符与限时未知状态 | PATH 与快照用例 |
| backend/tests/test_env_api.py | 修改 | 验证目录打开路由与参数边界 | 新增 open-path 用例 |
| frontend/src/api/env.ts | 修改 | 扩展响应类型并调用打开目录 API | `PathEntry` / `openEnvPath()` |
| frontend/src/views/EnvView.vue | 修改 | 完成工具条、过滤、揭示计时及刷新清理 | `filteredVariables` / `toggleReveal()` |
| frontend/src/components/env/EnvScopePanel.vue | 修改 | 渲染紧凑来源表与单行展开状态 | `expandedName` / table |
| frontend/src/components/env/EnvVarRow.vue | 修改 | 渲染紧凑变量行、值摘要和详情触发器 | 44px row / actions |
| frontend/src/components/env/EnvPathEntries.vue | 新建 | 展示 PATH 摘要及条目表、复制与打开动作 | `summary()` / `existenceLabel()` |
| frontend/src/components/env/EnvVariableDetails.vue | 新建 | 展示完整变量值、范围、注册表类型与展开值 | detail fields |
| frontend/src/__tests__/EnvView.spec.ts | 修改 | 覆盖搜索、筛选、行详情与密钥安全交互 | `EnvView` 行为用例 |
| specs/CURRENT | 修改 | 指向当前任务卡 025 | 单行 |
| specs/025-env-redesign/spec.md | 新建 | 定义 `/env` 重做目标、DoD、范围与验收记录 | 本卡需求 |
| specs/025-env-redesign/log.md | 新建 | 登记预测触及文件与关键位置 | 本卡文件地图 |
| docs/plan/file-map.md | 修改 | 由 `scripts/map.py` 更新任务卡地图 | 自动生成 |
| docs/superpowers/specs/2026-12-13-env-redesign-design.md | 新建 | 记录方案取舍与 UI/数据约束 | 设计 |
| docs/superpowers/plans/2026-12-13-env-redesign.md | 新建 | 记录按测试先行的实现任务 | 实施任务 |
| PROGRESS.md | 修改 | 收卡时更新为当前状态 | 当前状态 / 下一步 |

「关键位置」写实现时要改的行号区间或函数名。它的唯一用途是让下一次只读那一段，
而不是把整个文件读进上下文；收卡校正预测时一起更新。

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 当前会话累计 19,379,569 / 122,258（含任务前问答，无法单独拆分本卡） |
| 工具调用次数 | 本地会话记录未保存工具事件，无法可靠回溯 |
| 会话数 | 1 |
