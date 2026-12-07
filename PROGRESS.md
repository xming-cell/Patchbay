# PROGRESS

> 只写三块，上限 30 行（`guard spec` 会拦）。**当前状态只留最后一条**（新条顶掉旧条，不写按卡流水）；
> 已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 017c Windows 可测性（2026-12-07 收卡）：数据目录不可写时秒失败（`DataRootError` 继承 `OSError`，消息带目录与 `PATCHBAY_HOME`）、Windows 默认根不可写回落仓库内 `.patchbay-data`、`dev.py` 把端口写进 `PATCHBAY_PORT`、401 弹 token 粘贴框、vitest 补 localStorage 垫片、用户名断言跨平台归一、`.gitignore` 收编本地文件，并新增 `docs/guides/windows-runbook.md` 与两条 TROUBLESHOOTING；`check.py` 0（后端 321 passed / 1 skipped、前端 22 文件 100 测试）。
- 最后更新：2026-12-07

## 未决问题
- 017c 改断言记录：`test_ports_probe` 用户名断言由 `== getpass.getuser()` 改为 `bare_user` 归一（跨平台，未放宽）；`AiView.spec.ts` 的断言未改，改的是 vitest setup 的 localStorage 垫片。
- 017c 已在 Windows 实机复跑通过（D: 镜像同一 commit）：backend `320 passed, 2 skipped`、frontend 22 文件 100 测试全绿；Windows 多跳过的两条是平台相关（`test_config_store` 的 chmod 只读位、`test_secrets` 的 Windows 拒绝构造）。
- 017 改断言记录：`PortsView.spec.ts` 状态点 `title` 改 `risk_reason`、受限行 `data-state` 由 `warn` 改 `fail`（017 T5/T8 语义变更）；015/023 的记录见各自 spec。
- 010 只做归档，不做任何删除；单条删除/清空/永久删除留后续卡。
- Doctor `protection` 探针始终无拒绝记录、`doctor_budget_exceeded 5 > 4`：009 诊断逻辑，另开卡查。
- 连通检测实测有 bug（015 拍板复用时确认）：015 的向导只展示检测结果、不据其放行；检测本身与上面 `protection` 恒 fail 一起另开卡修。
- Windows Job Object 已随 017c 的 Windows 全量 pytest 跑过（`tests/test_chat_process.py` 绿）；PyInstaller 打包仍未实机验证。
- 025 `/env` 重做已写入 `plan2.md` / `frontend-plan2.md`（2026-12-07 用户要求；计划文档临时纳入 017c scope，不动产品代码）。
- WSL 数据源已拍板（ADR-031）：端口 / 环境变量 / 全局包都要覆盖 WSL 发行版，排 024；开发机仍是 Linux，CC Switch DB / `~/.claude` 路径用 `PATCHBAY_CC_SWITCH_DB` 覆盖。
- 017 未做 PyInstaller 实机验证 psutil 新字段（随下次 Windows 打包确认，不阻塞）。

## 下一步
- 018 `/packages`：全局包列表与卸载边界（按 plan2 §5）；开工照例开卡、读 ADR 与 016 的 rail 约定。
