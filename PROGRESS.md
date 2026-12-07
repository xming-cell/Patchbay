# PROGRESS

> 只写三块，上限 30 行（`guard spec` 会拦）。**当前状态只留最后一条**（新条顶掉旧条，不写按卡流水）；
> 已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 017b 降低读取成本（2026-12-07 收卡）：`log.md` 文件表加「关键位置」列、`spec.md` 加「实现要点」节（`guard spec` 强制）、`check.py` 支持 `--only`/`--quiet`、`decision-log.md` 顶部 32 条一句话索引；这些约定同步进 `docs/guides/scaffold.md`（代码块与仓库逐字一致）；`check.py` 0（后端 314 passed / 前端 21 文件 97 测试）。
- 最后更新：2026-12-07

## 未决问题
- 017b 事故：改 `docs/plan/decision-log.md` 顶部索引时误把 ADR-029～032 正文截掉，已从 HEAD 重建并核对 32 条 ADR + 索引齐全；以后改大文件前先 `git diff` 或复制备份。
- 017 改断言记录：`frontend/src/__tests__/PortsView.spec.ts` 状态点 `title` 由「进程信息可读」改为后端 `risk_reason`，受限行 `data-state` 由 `warn` 改 `fail`；属 017 T5/T8 三态语义变更，未放宽其它断言。
- 015 改断言记录：`frontend/src/__tests__/App.spec.ts` 与 `AiView.spec.ts` 原断言的「还没有默认配置」旧空态已被向导取代，改为断言向导渲染 + 跳过不持久化；属结构性替换，未放宽其它断言。
- 023 改断言记录：`frontend/src/__tests__/ComposerBar.spec.ts` 旧用例「inserts @ at the caret」断言的正是缺陷行为（只插裸 `@`），现改为 stub FilePicker 后断言插入 `hello@src/a.ts `；属需求变更，未放宽其它断言。
- 012/014/005 的改断言记录已在各自收卡时写明（012 换显式 Selector 循环；014 透传 ThinkingDelta；005 PATH 空条目 1→2），本卡不重复。
- 唯一真未决：哪家国产 provider 四项跑分最高（011 后排个序，只换示例值，不动架构）。
- 010 只做归档，不做任何删除；单条删除/清空/永久删除留后续卡，且不做自动删除。
- Doctor `protection` 探针始终无拒绝记录、`doctor_budget_exceeded 5 > 4`：009 诊断逻辑，另开卡查。
- 连通检测实测有 bug（015 拍板复用时确认）：015 的向导只展示检测结果、不据其放行；检测本身与上面 `protection` 恒 fail 一起另开卡修。
- Windows Job Object 未实机跑：在 Windows 执行 `cd backend; uv run pytest tests/test_chat_process.py -q`，结果补进 007 的 spec。
- WSL 数据源已拍板（ADR-031）：端口 / 环境变量 / 全局包都要覆盖 WSL 发行版，排 024；开发机仍是 Linux，CC Switch DB / `~/.claude` 路径用 `PATCHBAY_CC_SWITCH_DB` 覆盖。
- 本地前端 401：直接开 `localhost:5173` 不带 token，需粘贴或用 `?token=`；是否给 Vite dev 注入 token 待定。
- 017 未做 PyInstaller 实机验证 psutil 新字段（随下次 Windows 打包确认，不阻塞）。

## 下一步
- 018 `/packages`：全局包列表与卸载边界（按 plan2 §5）；开工照例开卡、读 ADR 与 016 的 rail 约定。
