# PROGRESS

> 只写三块，上限 60 行（`guard spec` 会拦）。已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 001 骨架已验收：后端 `/api/health` + 1 个测试；前端首页显示 `Health: ok`；`check.py` 全绿；CI 三平台接通。
- v7 计划已定稿（2026-11-30）：全功能 Write/Edit/Bash、只保护全局 AI 配置、每会话常驻 Agent SDK client；
  002 docs-only 已完成 §1–§6 + §8 修订；`plan.md`、`decision-log.md`、`frontend-plan.md`、`README.md` 已同步。
  **尚未写新功能代码。**
- 最后更新：2026-11-30

## 未决问题
- 002 文档已齐：六项 CLI 契约 + v7 SDK/保护契约已写入 `docs/spikes/chat-runtime.md`；
  ADR-019 已由 ADR-020 补充，`check.py` 已通过。
- 第一家国产 Anthropic 兼容厂商尚未选定（002/004 要定）。
- exe 打包方案（PyInstaller 或其他）尚未验证。
- 003 的 SDK 常驻 spike 尚未开卡；全局 AI 配置保护的 hook 实测也放在 003。
- 本地 API 的鉴权 / 单实例 / 端口冲突 / 防火墙提示尚未设计；不能只绑定 127.0.0.1。
- 数据生命周期（SQLite 迁移、备份、保留、导出、删除、损坏）和成本（Doctor 费用、token 用量、预算上限）
  尚未落卡。
- 首跑 / 分发缺口：朋友没有 Node / Claude / API key；npm 全局安装权限、SmartScreen / 签名、代理 /
  企业 TLS、WebView2、自动更新、卸载保留数据。

## 下一步
- 002 已完成并收卡；下一步开 003 Agent SDK 常驻 spike；不要直接写产品代码。
- 002 之后：003（SDK 常驻 + 全局 AI 配置保护 spike）依赖 002；004（Tool / Profile Registry + Doctor）依赖 002/003。