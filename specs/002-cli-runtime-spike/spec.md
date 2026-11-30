# 002 — CLI 运行时契约 spike

> 开卡日期：2026-11-30 ｜ 文件地图：`log.md`

## 背景与目标
1. 002 不写产品代码，只回答 v1 运行时最危险的六个契约问题，避免 007/009 写完才发现权限、配置、resume 对不上。
2. 产出 `docs/spikes/chat-runtime.md`：每项有命令、证据摘要、结论、对 v1 的影响。
3. 把 v1 收窄为：Claude Code 单工具、只读 `plan`、Token/API key、user-only 设置、每轮独立子进程、app 自有数据根；边界见 ADR-019。

## 验收标准（DoD）

- [ ] `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [ ] `docs/spikes/chat-runtime.md` 六节齐全；每节含目的、命令、原始输出摘要、pass/fail、结论
- [ ] 权限：`-p` + `--permission-mode plan` 下 Read/Grep/Glob/Bash/Write 的实际行为；给出 v1 允许工具清单
- [ ] setting sources：`--setting-sources user` 与 `user,project` 下项目 settings/hooks/MCP/CLAUDE.md 是否生效；给出 v1 选择
- [ ] 私有目录：`CLAUDE_CONFIG_DIR` 隔离了哪些文件；`~/.claude.json` 是否仍被写；MCP/plugins/skills/用户 CLAUDE.md 是否丢失
- [ ] 认证 + 模型/强度：`ANTHROPIC_API_KEY` vs `ANTHROPIC_AUTH_TOKEN` 的 header/失败表现；CC Switch 两类样本能否导入；`ANTHROPIC_MODEL` / `ANTHROPIC_DEFAULT_*` / `modelSettings` / `CLAUDE_CODE_EFFORT_LEVEL` 的优先级；给出 Profile 字段
- [ ] CLI/wrapper：`where claude` 是否为 wrapper；dummy env 是否被覆盖；`--resume` / `--settings` / `--setting-sources` / `--permission-mode` 是否可用；给出最低版本/能力探测
- [ ] 取消/resume：取消后进程树是否清空；`--resume` 是否同 cwd/同 Profile 可用；session 文件位置；给出锁/降级策略
- [ ] 结论回写 `docs/plan/decision-log.md` ADR-019（实验后修订，不静默改实现）；不做功能代码

## 范围

```scope
README.md
PROGRESS.md
docs/plan/plan.md
docs/plan/frontend-plan.md
docs/plan/decision-log.md
docs/plan/file-map.md
docs/spikes/**
```

## 边界用例（实现时必须想到）
1. CLI 未安装 / 版本过旧 / `claude` 是 `.cmd` wrapper / PATH 里有多个 claude。
2. `~/.claude/settings.json` 不存在 / JSON 损坏 / 同时有 `ANTHROPIC_API_KEY` 和 `ANTHROPIC_AUTH_TOKEN`。
3. 取消时 Claude 已 spawn node 子进程；resume 时 session 文件丢失 / cwd 改变 / CLI 版本变化。
4. 项目目录含中文/空格；路径长度 > 260；CC Switch DB 被占用 / schema 变化。
5. 同一 session 并发 resume；app 崩溃后 stale lock。

## 不做（明确划界）
- 不写产品代码；不改 `backend/` / `frontend/`。
- 不做 OAuth / MCP/plugins 继承 / 项目 settings 开关；只测边界并给结论。
- 不选定 provider 厂商；只验证 Anthropic 兼容端点行为。
- 不做打包 / 安装器 / UI。

## 验收记录
（check.py 全绿后贴完整输出）
