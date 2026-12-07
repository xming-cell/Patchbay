# PROGRESS

> 只写三块，上限 30 行（`guard spec` 会拦）。**当前状态只留最后一条**（新条顶掉旧条，不写按卡流水）；
> 已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 016 端口页（2026-12-07）：新增只读 `/api/ports`（psutil 采集本机 TCP LISTEN / UDP 绑定，v4/v6 分行，受限行不拖垮整页，探针失败 503 `ports_probe_failed`）与 `/ports` 六列表格（搜索 / 协议筛选、加载骨架 / 空态 / 错误 banner / 受限 badge、刷新防重入）；rail 扩到五项，`/packages`、`/tool-config` 共用占位页。本机 snapshot 连续 3 次 10 / 5 / 5 ms、28 行。`check.py` 退出码 0。
- 最后更新：2026-12-07

## 未决问题
- 015 改断言记录：`frontend/src/__tests__/App.spec.ts` 与 `AiView.spec.ts` 原断言的「还没有默认配置」旧空态已被向导取代，改为断言向导渲染 + 跳过不持久化；属结构性替换，未放宽其它断言。
- 023 改断言记录：`frontend/src/__tests__/ComposerBar.spec.ts` 旧用例「inserts @ at the caret」断言的正是缺陷行为（只插裸 `@`），现改为 stub FilePicker 后断言插入 `hello@src/a.ts `；属需求变更，未放宽其它断言。
- 012/014/005 的改断言记录已在各自收卡时写明（012 换显式 Selector 循环；014 透传 ThinkingDelta；005 PATH 空条目 1→2），本卡不重复。
- 唯一真未决：哪家国产 provider 四项跑分最高（011 后排个序，只换示例值，不动架构）。
- 010 只做归档，不做任何删除；单条删除/清空/永久删除留后续卡，且不做自动删除。
- Doctor `protection` 探针始终无拒绝记录、`doctor_budget_exceeded 5 > 4`：009 诊断逻辑，另开卡查。
- 连通检测实测有 bug（015 拍板复用时确认）：015 的向导只展示检测结果、不据其放行；检测本身与上面 `protection` 恒 fail 一起另开卡修。
- 016 把 `docs/plan/plan2.md` 纳入 scope：用户要求在本卡把 WSL 数据源写进 plan2（ADR-031）；`frontend-plan2.md` 仍按 015 提交版本使用，未改。
- Windows Job Object 未实机跑：在 Windows 执行 `cd backend; uv run pytest tests/test_chat_process.py -q`，结果补进 007 的 spec。
- WSL 数据源已拍板（ADR-031）：端口 / 环境变量 / 全局包都要覆盖 WSL 发行版，排 024；开发机仍是 Linux，CC Switch DB / `~/.claude` 路径用 `PATCHBAY_CC_SWITCH_DB` 覆盖。
- 本地前端 401：直接开 `localhost:5173` 不带 token，需粘贴或用 `?token=`；是否给 Vite dev 注入 token 待定。

## 下一步
- 017 端口详情与释放：行选中、右侧 320px 详情、父进程、可结束判定与确认框（见 `docs/plan/plan2.md`）。
