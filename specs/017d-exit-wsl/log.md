# 017d 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 `（待建）`。

| 文件 | 动作 | 作用（一句话） | 关键位置（行号区间或函数名） |
|---|---|---|---|
| backend/src/app/services/port_risk.py | 修改 | restricted 降 caution；新增 WSL 内层进程判定 | `evaluate()`、新增 `evaluate_wsl()` |
| backend/src/app/services/ports.py | 修改 | 自身端口标记、relay 映射、受限可结束、WSL 结束 | `snapshot()`、`kill()`、新增 `kill_wsl()` |
| backend/src/app/schemas/ports.py | 修改 | 新字段与 WSL 请求/结果模型 | `PortRow`、新增 `WslApp`/`WslKillRequest`/`WslKillResult` |
| backend/src/app/repositories/wsl_probe.py（待建） | 新建 | 调 wsl.exe 枚举发行版、解析 ss、在 WSL 内 kill | `WslCliProbe.snapshot()` / `kill()` |
| backend/src/app/api/ports.py | 修改 | 注入 owner_port/WSL 探测；新增 /wsl-kill | `get_ports_service()`、`wsl_kill_process()` |
| backend/src/app/core/dev_exit.py（待建） | 新建 | dev 模式让 reload 父进程一起退 | `request_process_group_interrupt()` |
| backend/src/app/main.py | 修改 | lifespan 起 dev 退出 watcher | `lifespan()` 内 `_watch_dev_shutdown` |
| backend/src/app/dev.py | 修改 | 标记 `PATCHBAY_DEV=1` | `main()` |
| backend/tests/test_port_risk.py | 修改 | 断言受限→caution，保留身份类 blocked | `test_restricted_details_are_caution` |
| backend/tests/test_ports_api.py | 修改 | 受限可结束、自身 403、WSL 结束契约 | kill 相关用例、新增 wsl 用例 |
| backend/tests/test_ports_probe.py | 未改 | relay 行字段随 schema 默认值，原断言兼容 | — |
| backend/tests/test_wsl_probe.py（待建） | 新建 | 假 runner 解析/缓存/未识别/超时 | — |
| backend/tests/test_dev_exit.py（待建） | 新建 | dev watcher 只发一次组信号、打包不触发 | — |
| frontend/src/api/ports.ts | 修改 | WSL 类型与 `killWslProcess` | `PortRow`、`killWslProcess` |
| frontend/src/views/PortsView.vue | 修改 | 自身退出、WSL 结束分流与提示 | `requestKill()`、`confirmKill()` |
| frontend/src/components/ports/PortsTable.vue | 修改 | 受限徽标、WSL 进程列 | `<td class="process">` |
| frontend/src/components/ports/PortDrawer.vue | 修改 | 主按钮文案/禁用、WSL 事实块 | `canKill()`、footer |
| frontend/src/components/ports/KillConfirmDialog.vue | 修改 | WSL/DSH 警告文案 | `<template>` warning |
| frontend/src/components/shell/QuitDialog.vue（待建） | 新建 | 通用退出确认 | — |
| frontend/src/components/shell/NavRail.vue | 修改 | rail-bottom 退出入口 | `.rail-bottom` |
| frontend/src/components/settings/SettingsDrawer.vue | 修改 | 删退出按钮 | packaged 区块 |
| frontend/src/__tests__/PortsView.spec.ts | 修改 | 受限黄点/徽标、自身/WSL 流程 | 状态点与 kill 用例 |
| frontend/src/__tests__/NavRail.spec.ts | 修改 | 退出按钮与确认调用 | 新增用例 |
| frontend/src/__tests__/SettingsDrawer.spec.ts | 修改 | 退出按钮断言移除 | 第二/三例 |
| specs/017d-exit-wsl/spec.md | 新建 | 本卡验收与范围 | — |
| specs/017d-exit-wsl/log.md | 新建 | 本文件 | — |
| specs/CURRENT | 修改 | 指向 017d | — |
| specs/017c-windows-runtime/spec.md | 修改 | 计划文档注释补 017d 日期 | scope 注释行 |
| PROGRESS.md | 修改 | 收卡时当前状态/未决/下一步 | — |
| docs/plan/file-map.md | 修改 | `map.py` 生成 | — |
| docs/plan/plan2.md | 修改 | 记录 017d（F2-08 / D2-17–19 / 里程碑），纳入 scope | §1、§4、§8、§10 |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 约 280K / 60K（含两次压缩，估算） |
| 工具调用次数 | 约 100 |
| 会话数 | 1 |