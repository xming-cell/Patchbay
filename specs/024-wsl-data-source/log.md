# 024 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 `（待建）`。
> `scripts/map.py` 会把所有卡的这张表合并成 `docs/plan/file-map.md`，修 bug 时只读那一份。

| 文件 | 动作 | 作用（一句话） | 关键位置（行号区间或函数名） |
|---|---|---|---|
| backend/src/app/api/env.py | 修改 | 合并 Windows 与 WSL 环境变量并支持 WSL 密钥揭示 | `get_env_service()` |
| backend/src/app/main.py | 修改 | Windows 生命周期注册 WSL 包探针 | `lifespan()` |
| backend/src/app/repositories/package_probe.py | 修改 | 固定 argv 的 WSL 包管理器探针与缓存 | `WslPackageProbe` |
| backend/src/app/repositories/wsl_probe.py | 修改 | 发行版缓存、端口/环境变量读取与固定执行器 | `WslCliProbe` |
| backend/src/app/schemas/env.py | 修改 | Env scope 增加 source/distro 与 warnings | `EnvScope` / `EnvSnapshot` |
| backend/src/app/schemas/packages.py | 修改 | 包行与生态快照增加 source/distro/warnings | `PackageRow` / `PackageEcosystemSnapshot` |
| backend/src/app/schemas/ports.py | 修改 | Port 行增加 source/distro/warnings | `PortRow` / `PortsSnapshot` |
| backend/src/app/services/env_vars.py | 修改 | 合并 Windows 与逐发行版 WSL 环境变量 | `EnvVarsService.snapshot()` |
| backend/src/app/services/packages.py | 修改 | 合并 Windows 与逐发行版包快照并隔离失败 | `PackagesService._add_wsl()` |
| backend/src/app/services/ports.py | 修改 | 合并 Windows 与逐发行版监听端口 | `PortsService.snapshot()` |
| backend/tests/test_env_api.py | 修改 | WSL scope、密钥遮罩与失败降级测试 | 新增 env API 用例 |
| backend/tests/test_packages_api.py | 修改 | 包来源分组、同名保留与失败测试 | 新增 package API 用例 |
| backend/tests/test_packages_probe.py | 修改 | WSL npm 固定 argv 与来源标记测试 | `test_wsl_npm_probe_uses_fixed_argv_and_marks_source` |
| backend/tests/test_ports_api.py | 修改 | 多发行版端口与失败降级测试 | 新增 ports API 用例 |
| backend/tests/test_wsl_probe.py | 修改 | 发行版缓存、端口来源与受限行测试 | 新增 WSL probe 用例 |
| docs/plan/file-map.md | 修改 | 重建任务文件地图 | map.py 自动生成 |
| docs/superpowers/plans/2026-12-12-wsl-data-source.md | 新建 | 保存 024 执行计划与任务切分 | 任务拆分与验收 |
| frontend/src/__tests__/EnvView.spec.ts | 修改 | WSL scope 与 warning 页面测试 | 新增 EnvView 用例 |
| frontend/src/__tests__/PackagesView.spec.ts | 修改 | WSL 包 badge 与 warning 页面测试 | 新增 PackagesView 用例 |
| frontend/src/__tests__/PortsView.spec.ts | 修改 | WSL port badge 与 warning 页面测试 | 新增 PortsView 用例 |
| frontend/src/api/env.ts | 修改 | 增加 Env source/distro/warnings 与 WSL reveal 查询 | `EnvScope` / `revealEnvVariable()` |
| frontend/src/api/packages.ts | 修改 | 增加包 source/distro/warnings 类型 | package snapshot 类型 |
| frontend/src/api/ports.ts | 修改 | 增加 Port source/distro/warnings 类型 | `PortRow` / `PortsSnapshot` |
| frontend/src/components/env/EnvScopePanel.vue | 修改 | 显示 WSL 发行版来源 | `scopeLabel()` |
| frontend/src/components/packages/PackagesTable.vue | 修改 | 显示包来源 badge | `sourceLabel()` |
| frontend/src/components/ports/PortsTable.vue | 修改 | 显示端口来源 badge | `sourceLabel()` |
| frontend/src/views/EnvView.vue | 修改 | 展示 WSL scope 与 warning | Env snapshot 渲染 |
| frontend/src/views/PackagesView.vue | 修改 | 合并生态来源并展示 warning | `visibleRows` / warning |
| frontend/src/views/PortsView.vue | 修改 | 展示 WSL 来源与 warning | ports snapshot 渲染 |
| specs/CURRENT | 修改 | 当前卡切换到 024 | 单行目录名 |
| specs/024-wsl-data-source/spec.md | 修改 | 勾选 DoD并记录验收 | 本卡需求与验收 |
| specs/024-wsl-data-source/log.md | 修改 | 校正实际文件与消耗 | 本卡文件地图 |

「关键位置」写实现时要改的行号区间或函数名。它的唯一用途是让下一次只读那一段，
而不是把整个文件读进上下文；收卡校正预测时一起更新。

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 未统计 |
| 工具调用次数 | 未统计 |
| 会话数 | 1 |
