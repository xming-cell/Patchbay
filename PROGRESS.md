# PROGRESS

> 只写三块，上限 30 行（`guard spec` 会拦）。**当前状态只留最后一条**（新条顶掉旧条，不写按卡流水）；
> 已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 018 `/packages` 全局包页完成（2026-12-09）：覆盖 Node / Python / Windows / Rust / Go；局部失败可独立重试；全量验收通过（backend 378 passed, frontend 108 passed）。
- 最后更新：2026-12-08

## 未决问题
- 017c 已在 Windows 实机复跑通过（D: 镜像同一 commit）：backend `320 passed, 2 skipped`、frontend 22 文件 100 测试全绿；Windows 多跳过的两条是平台相关（`test_config_store` 的 chmod 只读位、`test_secrets` 的 Windows 拒绝构造）。
- 017d 的 Windows 实机验证待复跑：3080 只读显示为 DSH(WSL)、打包版 rail 退出、WSL 结束路径（勿点 3080，用 cc-switch 15721 或临时监听）。
- 010 只做归档，不做任何删除；单条删除/清空/永久删除留后续卡。
- Doctor `protection` 探针始终无拒绝记录、`doctor_budget_exceeded 5 > 4`：009 诊断逻辑，另开卡查。
- 连通检测实测有 bug（015 拍板复用时确认）：015 的向导只展示检测结果、不据其放行；检测本身与上面 `protection` 恒 fail 一起另开卡修。
- Windows Job Object 已随 017c 的 Windows 全量 pytest 跑过（`tests/test_chat_process.py` 绿）；PyInstaller 打包仍未实机验证。
- 025 `/env` 重做已写入 `plan2.md` / `frontend-plan2.md`（2026-12-07 用户要求；计划文档临时纳入 017c scope，不动产品代码）。
- WSL 数据源已拍板（ADR-031）：端口 / 环境变量 / 全局包都要覆盖 WSL 发行版，排 024；开发机仍是 Linux，CC Switch DB / `~/.claude` 路径用 `PATCHBAY_CC_SWITCH_DB` 覆盖。
- 017 未做 PyInstaller 实机验证 psutil 新字段（随下次 Windows 打包确认，不阻塞）。

## 下一步
- 下一步按 `plan2.md` 开始 019 `/tool-config` 工具配置只读页。
