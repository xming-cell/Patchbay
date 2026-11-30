# 003 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 `（待建）`。

| 文件 | 动作 | 作用（一句话） |
|---|---|---|
| specs/003-agent-sdk-spike/spec.md | 新建 | 003 的 DoD、范围与验收记录 |
| specs/003-agent-sdk-spike/log.md | 新建 | 本卡文件地图与消耗 |
| specs/CURRENT | 修改 | 指向 003 |
| PROGRESS.md | 修改 | 003 开卡状态与下一步 |
| docs/spikes/chat-runtime.md | 修改 | 追加 §9 SDK 常驻/保护/进程树实测 |
| docs/plan/plan.md | 修改 | 修正 F-01 锚点、记录 002/003 状态 |
| docs/plan/decision-log.md | 修改 | 如实测需要，补 ADR-020 备注 |
| docs/plan/file-map.md | 自动生成 | `map.py` 合并本卡文件表 |
| scripts/spikes/003_sdk_spike.py | 新建 | 可重复的 SDK 实验脚本（describe / launch / t2b 路径边界 / t3 两轮 / t4 中断 / t5 续接 / t6 护栏 / t7 规则 / t8 进程树） |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 3.12M 输入（缓存命中 94.8%，其中 2.96M 复用）/ 60.0K 输出（`acp_cache` 账本，52 次模型往返） |
| 工具调用次数 | ≈60 次（含 7 次 `003_sdk_spike.py` 子进程与 1 次 PyInstaller 构建） |
| 会话数 | 1 |
