# 018 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 `（待建）`。
> `scripts/map.py` 会把所有卡的这张表合并成 `docs/plan/file-map.md`，修 bug 时只读那一份。

| 文件 | 动作 | 作用（一句话） | 关键位置（行号区间或函数名） |
|---|---|---|---|
| backend/src/app/schemas/packages.py | 新建 | 包生态、管理器状态、包行与快照的 wire models | `PackageRow` / `PackagesSnapshot` |
| backend/src/app/repositories/package_probe.py | 新建 | 固定 argv 探测九种管理器并解析结果 | `PackageProbe.probe()` / manager parsers |
| backend/src/app/services/packages.py | 新建 | 并发采集、局部降级、排序与 60s 缓存 | `PackagesService.snapshot()` |
| backend/src/app/api/packages.py | 新建 | 鉴权后的 `/api/packages` GET、全量刷新与单管理器重试 | `read_packages()` |
| backend/src/app/main.py | 修改 | packages service 生命周期与 router 注册 | `lifespan()` / router includes |
| backend/tests/test_packages_probe.py | 新建 | 覆盖九类管理器解析、缺失、超时、固定 argv 与局部错误 | probe behavior |
| backend/tests/test_packages_api.py | 新建 | 覆盖响应结构、鉴权、缓存、截止时间、强制刷新与单管理器重试 | endpoint behavior |
| frontend/src/api/packages.ts | 新建 | 包快照类型与 API 调用 / 错误归一，支持单管理器重试 | `fetchPackages()` |
| frontend/src/components/packages/PackagesTable.vue | 新建 | 包行表格与复制动作 | table rendering |
| frontend/src/views/PackagesView.vue | 新建 | 分类、管理器筛选、搜索、刷新、局部错误与单管理器重试 | `load()` / retry |
| frontend/src/router/index.ts | 修改 | `/packages` 使用 PackagesView 替换占位页 | `/packages` route |
| frontend/src/__tests__/PackagesView.spec.ts | 新建 | 覆盖筛选、搜索、复制、状态、全页刷新与单管理器重试 | page behavior |
| specs/CURRENT | 修改 | 指向 018 | — |
| specs/018-global-packages/spec.md | 新建 | 本卡 DoD、边界、实现要点与验收记录 | — |
| specs/018-global-packages/log.md | 新建 | 本文件与文件地图 | — |
| PROGRESS.md | 修改 | 记录当前卡与下一步 | 当前状态 / 下一步 |
| docs/plan/file-map.md | 修改 | `map.py` 自动重建 | 018 路径行 |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 约 48K / 14K（估算） |
| 工具调用次数 | 约 43（估算，含开卡与实现） |
| 会话数 | 1 |
