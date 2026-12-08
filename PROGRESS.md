# PROGRESS

> 只写三块，上限 30 行（`guard spec` 会拦）。**当前状态只留最后一条**（新条顶掉旧条，不写按卡流水）；
> 已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 017d 端口释放边界收窄 + 退出 + WSL 应用识别（2026-12-08 收卡）：受限（restricted）降为 caution，危险判定改按进程身份；rail 底部退出（打包/dev 同入口，dev watcher 向进程组发 SIGINT）、`/ports` 自身行「退出并释放」、设置抽屉退出移除；`wslrelay` 行用 `wsl.exe` 解析内层发行版/PID/应用名，结束在 WSL 内做（假 wsl 单测）；`check.py` 0（后端 356 passed / 1 skipped、前端 22 文件 103 测试）。
- 最后更新：2026-12-08

## 未决问题
- 017c 改断言记录：`test_ports_probe` 用户名断言由 `== getpass.getuser()` 改为 `bare_user` 归一（跨平台，未放宽）；`AiView.spec.ts` 的断言未改，改的是 vitest setup 的 localStorage 垫片。
- 017c 已在 Windows 实机复跑通过（D: 镜像同一 commit）：backend `320 passed, 2 skipped`、frontend 22 文件 100 测试全绿；Windows 多跳过的两条是平台相关（`test_config_store` 的 chmod 只读位、`test_secrets` 的 Windows 拒绝构造）。
- 017d 的 Windows 实机验证待复跑：3080 只读显示为 DSH(WSL)、打包版 rail 退出、WSL 结束路径（勿点 3080，用 cc-switch 15721 或临时监听）。
- 017d 记录：`docs/plan/plan2.md` 纳入 scope（记录 F2-08/D2-17–19/里程碑 017d）；`PortsView.spec.ts` 受限行状态点由 fail 改 warn、`SettingsDrawer.spec.ts` 删退出按钮，理由均为 017d T5/T10 语义变更（D2-17/D2-18）。
- 017 改断言记录：`PortsView.spec.ts` 状态点 `title` 改 `risk_reason`、受限行 `data-state` 由 `warn` 改 `fail`（017 T5/T8 语义变更）；015/023 的记录见各自 spec。
- 010 只做归档，不做任何删除；单条删除/清空/永久删除留后续卡。
- Doctor `protection` 探针始终无拒绝记录、`doctor_budget_exceeded 5 > 4`：009 诊断逻辑，另开卡查。
- 连通检测实测有 bug（015 拍板复用时确认）：015 的向导只展示检测结果、不据其放行；检测本身与上面 `protection` 恒 fail 一起另开卡修。
- Windows Job Object 已随 017c 的 Windows 全量 pytest 跑过（`tests/test_chat_process.py` 绿）；PyInstaller 打包仍未实机验证。
- 025 `/env` 重做已写入 `plan2.md` / `frontend-plan2.md`（2026-12-07 用户要求；计划文档临时纳入 017c scope，不动产品代码）。
- WSL 数据源已拍板（ADR-031）：端口 / 环境变量 / 全局包都要覆盖 WSL 发行版，排 024；开发机仍是 Linux，CC Switch DB / `~/.claude` 路径用 `PATCHBAY_CC_SWITCH_DB` 覆盖。
- 017 未做 PyInstaller 实机验证 psutil 新字段（随下次 Windows 打包确认，不阻塞）。

## 下一步
- 018 `/packages` 全局包页（依赖 016；017d 已收卡，019–025 按 plan2 顺序顺延）。
