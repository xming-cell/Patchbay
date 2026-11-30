# PROGRESS

> 只写三块，上限 60 行（`guard spec` 会拦）。已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 001 骨架已验收：后端 `/api/health` + 1 个测试；前端首页显示 `Health: ok`；`check.py` 全绿；CI 三平台接通。
- v6 计划已收窄（2026-11-30）：v1 只读 `plan`、Token/API key、user-only 设置、每轮独立子进程；
  002 卡已开，docs-only，先做 CLI 六项契约实验；`plan.md`、`decision-log.md`、`frontend-plan.md` 已同步。
  **尚未写新功能代码。**
- 最后更新：2026-11-30

## 未决问题
- 002 已开卡（docs-only）；六项实验未执行，结论未回写 ADR-019。
- 第一家国产 Anthropic 兼容厂商尚未选定（002/004 要定）。
- exe 打包方案（PyInstaller 或其他）尚未验证。
- 002 要回答：`-p` + `--permission-mode plan` 的只读工具边界；`--setting-sources user` 是否排除项目
  settings/hooks/MCP；`CLAUDE_CONFIG_DIR` 对 `~/.claude.json` / MCP / plugins 的隔离；Token 与 API key
  的 header/失败差异；wrapper 是否覆盖注入 env；取消进程树与 resume 的锁。
- 本地 API 的鉴权 / 单实例 / 端口冲突 / 防火墙提示尚未设计；不能只绑定 127.0.0.1。
- 数据生命周期（SQLite 迁移、备份、保留、导出、删除、损坏）和成本（Doctor 费用、token 用量、预算上限）
  尚未落卡。
- 首跑 / 分发缺口：朋友没有 Node / Claude / API key；npm 全局安装权限、SmartScreen / 签名、代理 /
  企业 TLS、WebView2、自动更新、卸载保留数据。

## 下一步
- 002：按 `docs/spikes/chat-runtime.md` 跑六项实验；先回写结论，再开 004；不要直接写产品代码。
- 002 之后：004（Tool / Profile Registry + Doctor）依赖 002；003（工具链检测 + 一键安装）只依赖 001，可并行。