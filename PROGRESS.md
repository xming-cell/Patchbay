# PROGRESS

> 只写三块，上限 60 行（`guard spec` 会拦）。已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 001 骨架已验收：后端 `/api/health` + 1 个测试；前端首页显示 `Health: ok`；`check.py` 全绿；CI 三平台接通。
- v7 计划已定稿（2026-11-30）：全功能 Write/Edit/Bash、只保护全局 AI 配置、每会话常驻 Agent SDK client；
  002 docs-only 已完成 §1–§6 + §8 修订；`plan.md`、`decision-log.md`、`frontend-plan.md`、`README.md` 已同步。
- 003 SDK spike 已验收：常驻 client 两轮上下文、`interrupt()`、`resume`、`bypassPermissions`+`PreToolUse` deny、deny 规则写法、进程树、PyInstaller onedir 全部实测通过；结论在 `docs/spikes/chat-runtime.md` §9，ADR-020 已据此修订。
  **尚未写新功能代码。**
- 004 已开卡（2026-11-30）：`specs/004-registry-doctor/` 就绪，`specs/CURRENT` = 004；待确认 DoD 摘要与 SDK 依赖后再写代码。
- 最后更新：2026-11-30

## 未决问题
- 002 文档已齐：六项 CLI 契约 + v7 SDK/保护契约已写入 `docs/spikes/chat-runtime.md`；
  ADR-019 已由 ADR-020 补充，`check.py` 已通过。
- 第一家国产 Anthropic 兼容厂商尚未选定（002/004 要定）。
- exe 打包只做了预检：PyInstaller onedir 约 429MB，`--collect-all claude_agent_sdk` 能带上 `_bundled\claude.exe` 且 frozen 下可跑；完整打包/签名/自动更新在 011。
- 停止残留风险已实测：`disconnect()` 与 `taskkill /T /F` 都回收不了 agent 用 `Start-Process` 派生的分离进程；007 必须在 spawn 时建 Job Object（ADR-020 #4 已改为硬要求）。
- deny 规则写法已更正为 `Edit(<盘符>:/.../**)`；`//` 前缀在本机不生效，007 生成规则后要跑真实 deny 验证。
- 本地 API 的鉴权 / 单实例 / 端口冲突 / 防火墙提示尚未设计；不能只绑定 127.0.0.1。
- 数据生命周期（SQLite 迁移、备份、保留、导出、删除、损坏）和成本（Doctor 费用、token 用量、预算上限）
  尚未落卡。
- 首跑 / 分发缺口：朋友没有 Node / Claude / API key；npm 全局安装权限、SmartScreen / 签名、代理 /
  企业 TLS、WebView2、自动更新、卸载保留数据。

- 004 拟把 `claude-agent-sdk==0.2.189` 提前落成 backend 依赖（Doctor 要走 007 的真实通道）；003 原计划是 007 才锁 `uv.lock`。替代方案：Doctor 走 `claude -p` 子进程、004 不引依赖。**开工前拍板。**

## 下一步
- 004 顺序：`config.json` + Credential Manager → Resolver → Doctor → `/config` 自测页；开工前先把 spec 的 5 行摘要发给用户点头（plan §12），不要直接写产品 UI。