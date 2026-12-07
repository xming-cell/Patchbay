# 017b 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 `（待建）`。
> `scripts/map.py` 会把所有卡的这张表合并成 `docs/plan/file-map.md`，修 bug 时只读那一份。

| 文件 | 动作 | 作用（一句话） | 关键位置（行号区间或函数名） |
|---|---|---|---|
| scripts/check.py | 改 | 加 `--only` / `--quiet` | `run()`、`parse_args()`、`main()` 全文 54 行 |
| scripts/map.py | 改 | 文件表多解析一列关键位置 | `parse_rows()` 34-52、`collect()` 59-76、`render()` 79-93 |
| scripts/guards.py | 改 | 校验当前卡的关键位置列与实现要点节 | `check_task_card()` 222-258、新增 `file_map_header()` |
| specs/_template/spec.md | 改 | 加「实现要点」小节 | 全文 39 行 |
| specs/_template/log.md | 改 | 文件表加「关键位置」列 | 表头 7-9 行 |
| docs/guides/scaffold.md | 新建 | 骨架文档优化版（代码块与仓库同步） | §3.1-§3.3、§4.5/§4.6/§4.11/§4.16、§6 |
| docs/plan/decision-log.md | 改 | 顶部索引覆盖全部 ADR | 第 7-16 行索引块 |
| AGENTS.md | 改 | 命令表、开卡步骤、文档职责同步 | 命令表 8-10、开卡 22-28、职责表 44-52 |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 输入 ≈ 1.3M（含缓存重放与 1 次上下文压缩）/ 输出 ≈ 52K |
| 工具调用次数 | 约 34 次（含 1 次子代理） |
| 会话数 | 1 |
