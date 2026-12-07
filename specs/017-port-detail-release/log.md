# 017 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 ``。
> `scripts/map.py` 会把所有卡的这张表合并成 `docs/plan/file-map.md`，修 bug 时只读那一份。

| 文件 | 动作 | 作用（一句话） |
|---|---|---|
| backend/src/app/schemas/ports.py | 修改 | PortRow 增详情与风险字段；新增 KillRequest / KillResult |
| backend/src/app/repositories/port_probe.py | 修改 | 采集 exe / 用户 / 父进程 / 启动时间 / 连接数 / 是否 Patchbay 进程 |
| backend/src/app/repositories/process_control.py | 新建 | 结束进程的 OS 边界：terminate → 2s → kill |
| backend/src/app/services/port_risk.py | 新建 | 风险三档判定：身份、系统目录、服务宿主、端口提示表 |
| backend/src/app/services/ports.py | 修改 | 列表逐行定档；结束前按 pid + create_time 复核再执行 |
| backend/src/app/api/ports.py | 修改 | 新增 POST /api/ports/kill |
| backend/tests/test_port_risk.py | 新建 | 判定表逐条用例 |
| backend/tests/test_ports_api.py | 修改 | 新字段、kill 的 403 / 409 / 200 / 幂等 / 401 |
| backend/tests/test_ports_probe.py | 修改 | 真实子进程监听 → 详情字段 → 结束 → 端口消失 |
| frontend/src/api/ports.ts | 修改 | 类型扩展 + killPortProcess |
| frontend/src/views/PortsView.vue | 修改 | 行选中、抽屉、确认框、结束提示与刷新 |
| frontend/src/components/ports/PortsTable.vue | 修改 | 行可选中、三态状态点、选中高亮 |
| frontend/src/components/ports/PortDrawer.vue | 新建 | 右侧详情抽屉 |
| frontend/src/components/ports/KillConfirmDialog.vue | 新建 | 结束进程二次确认框 |
| frontend/src/components/ui/Dialog.vue | 修改 | 新增 size="port" 抽屉宽度 |
| frontend/src/styles/tokens.css | 修改 | 新增 --port-drawer-w |
| frontend/src/__tests__/PortsView.spec.ts | 修改 | 抽屉 / 确认 / 结束 / 失败用例 |
| specs/017-port-detail-release/spec.md | 新建 | 本卡验收标准与记录 |
| specs/017-port-detail-release/log.md | 新建 | 本卡文件地图 |
| specs/CURRENT | 修改 | 指向 017 |
| PROGRESS.md | 修改 | 当前状态、未决问题与下一步 |
| docs/plan/file-map.md | 自动生成 | map.py 合并本卡文件表 |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 输入 ≈ 1.9M（含缓存重放与 2 次上下文压缩）/ 输出 ≈ 41K |
| 工具调用次数 | 约 46 次 |
| 会话数 | 1 |
