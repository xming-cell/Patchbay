# 016 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 `（待建）`。

| 文件 | 动作 | 作用（一句话） |
|---|---|---|
| backend/src/app/schemas/ports.py | 新建 | `PortRow` / `PortsSnapshot` 的 Pydantic 模型与协议、地址族枚举 |
| backend/src/app/repositories/port_probe.py | 新建 | psutil 的 OS 边界：抓监听 socket，逐 pid 读进程名与命令行，失败标受限 |
| backend/src/app/services/ports.py | 新建 | 排序、过滤非法端口、探针失败的 503 归一 |
| backend/src/app/api/ports.py | 新建 | `GET /api/ports`，只做校验与转发 |
| backend/src/app/main.py | 修改 | 注册 ports 路由 |
| backend/tests/test_ports_probe.py | 新建 | 真实 socket 集成：TCP listen / UDP bind 能被探针看到，pid 正确 |
| backend/tests/test_ports_api.py | 新建 | 假探针覆盖排序、受限行、空列表、探针失败 503、未授权 401 |
| backend/pyproject.toml | 修改 | 运行时 `psutil`、开发 `types-psutil` 及理由 |
| backend/uv.lock | 修改 | 依赖锁同步 |
| frontend/src/api/ports.ts | 新建 | `/api/ports` 的类型与调用，错误归一为 ApiError |
| frontend/src/components/ports/PortsTable.vue | 新建 | 六列表格、受限 badge、IPv6 方括号、命令行截断 |
| frontend/src/views/PortsView.vue | 新建 | 页头、刷新、搜索与协议筛选、加载/空/错误/无匹配态 |
| frontend/src/views/ComingSoonView.vue | 新建 | `/packages`、`/tool-config` 的共用占位页，018/019 替换 |
| frontend/src/router/index.ts | 修改 | 加 `/ports`、`/packages`、`/tool-config` 三条路由 |
| frontend/src/components/shell/NavRail.vue | 修改 | rail 从 2 项扩到 5 项 |
| frontend/src/__tests__/PortsView.spec.ts | 新建 | 列表渲染、筛选、空态、错误、刷新防重入 |
| frontend/src/__tests__/NavRail.spec.ts | 修改 | 断言五项顺序与 href |
| specs/016-ports-page/spec.md | 新建 | 本卡验收标准、scope、边界与验收记录 |
| specs/016-ports-page/log.md | 新建 | 本卡文件地图与消耗 |
| specs/CURRENT | 修改 | 指向 016 |
| PROGRESS.md | 修改 | 收卡时把当前状态换成 016 |
| docs/plan/plan2.md | 修改 | 用户要求在 016 内补 WSL 数据源：F2-06 / Q23 / D2-14 / 024 / P-6（ADR-031） |
| docs/plan/decision-log.md | 修改 | 新增 ADR-031：端口 / 环境变量 / 全局包都覆盖 WSL 发行版 |
| docs/plan/file-map.md | 修改 | `map.py` 自动重建 |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 约 210k / 45k（含开卡侦察与两次压缩） |
| 工具调用次数 | 约 60 |
| 会话数 | 1 |
