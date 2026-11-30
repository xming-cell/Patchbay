# PROGRESS

> 只写三块，上限 60 行（`guard spec` 会拦）。已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 001 骨架已验收：后端 `/api/health` + 1 个测试；前端首页显示 `Health: ok`；`check.py` 全绿；CI 三平台接通。
- v7 计划已定稿（2026-11-30）：全功能 Write/Edit/Bash、只保护全局 AI 配置、每会话常驻 Agent SDK client；
  002 docs-only 已完成 §1–§6 + §8 修订；`plan.md`、`decision-log.md`、`frontend-plan.md`、`README.md` 已同步。
- 003 SDK spike 已验收：常驻 client 两轮上下文、`interrupt()`、`resume`、`bypassPermissions`+`PreToolUse` deny、deny 规则写法、进程树、PyInstaller onedir 全部实测通过；结论在 `docs/spikes/chat-runtime.md` §9，ADR-020 已据此修订。
  **尚未写新功能代码。**
- 004 已开卡（2026-11-30）：`specs/004-registry-doctor/` 就绪，`specs/CURRENT` = 004；SDK 依赖、本地 API 加锁、厂商策略已拍板（ADR-021/022/023），可直接写代码。
- 最后更新：2026-11-30

## 未决问题
- 已拍板、别再问：本地 API 加锁（ADR-021）、SDK 进正式依赖 + 用自带 `claude.exe`（ADR-022）、
  厂商不绑定 + 首跑识别本机配置 + 示例默认 DeepSeek（ADR-023）。004 的开工闸门已清。
- 唯一真未决：哪家国产 provider 四项跑分最高（011 后排个序，只换示例值，不动架构）。
- 已移交卡、不占本文件：011 打包/签名/更新与体积、012 首跑向导（零安装）、010 数据生命周期、
  007 Job Object + 真实 deny 验证 + 成本预算阈值（见 `plan.md` §14）。

## 下一步
- 004 顺序：`config.json` + Credential Manager → Resolver → Doctor → `/config` 自测页；开工前先把 spec 的 5 行摘要发给用户点头（plan §12），不要直接写产品 UI。