# 016b 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 `（待建）`。
> `scripts/map.py` 会把所有卡的这张表合并成 `docs/plan/file-map.md`，修 bug 时只读那一份。

| 文件 | 动作 | 作用（一句话） |
|---|---|---|
| frontend/src/views/PortsView.vue | 修改 | 去掉 72rem 宽度上限，页面撑满内容区 |
| frontend/src/components/ports/PortsTable.vue | 修改 | 固定六列宽度、行首状态点、进程名独立省略、命令行 title |
| frontend/src/__tests__/PortsView.spec.ts | 修改 | 断言状态点与完整 title，替换受限徽章用例 |
| specs/016b-ports-layout/spec.md | 新建 | 本卡验收标准与记录 |
| specs/016b-ports-layout/log.md | 新建 | 本卡文件地图 |
| specs/CURRENT | 修改 | 指向 016b |
| PROGRESS.md | 修改 | 当前状态快照与下一步 |
| docs/plan/decision-log.md | 修改 | 记录 017 详情 / 释放的决策（ADR-032） |
| docs/plan/file-map.md | 自动生成 | map.py 合并本卡文件表 |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 约 95k / 13k |
| 工具调用次数 | 15 |
| 会话数 | 1 |
