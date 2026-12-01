# 规则：SDK 升级（claude-agent-sdk / 自带 claude.exe）

> 决策在 `docs/plan/decision-log.md` ADR-024。本文件只有**怎么做**，没有为什么。
> 一次升级 = 一张卡，不许在别的工作里顺手升。

## 什么时候升

三个触发条件，满足任意一个才开卡：

1. 安全通告或严重 bug（上游 issue / CHANGELOG 明确）；
2. 有一张卡必须要新版本才做得了；
3. 每 4–6 周一次例行体检——**读完 CHANGELOG 再决定，看 ≠ 升**。

## 8 步

1. **读 CHANGELOG**，重点五处：`connect/query/receive_response` 签名、`permission_mode`、
   `PreToolUse` hook 的 schema、`setting_sources` / `strict_mcp_config`、`resume` 语义。
2. **只改两个文件**：`backend/pyproject.toml` 的 `==<新版本>` → `uv lock`，单独一个 commit。
3. **`uv run python scripts/check.py` 全绿**（尤其是用假 SDK 的那几个测试）。
4. **跑黄金探测**（见下表，五项缺一不可）。
5. **新旧各跑一次真实会话**，记录：首字节延迟、token 用量、有无新告警。
6. **打包对比**：onedir 体积、`_bundled\claude.exe --version`、冷启动时间。
7. **写迁移说明**：老会话的 `cli_version` 变了要怎么提示；`TROUBLESHOOTING.md` 记一条现象→原因→解决。
8. **收卡**：`PROGRESS.md` 当前状态换成「SDK 已升到 x.y.z，黄金探测全过」，贴 `check.py` 完整输出。

## 黄金探测（复用 003 spike 的那套，别重新发明）

| # | 探测 | 判定 |
|---|---|---|
| 1 | Doctor 四项 | 对话 / 流式 / Write+Bash tool use / 长上下文 全 pass |
| 2 | 常驻 client 两轮 | 第二个 `query()` 能看到第一轮上下文 |
| 3 | `interrupt()` | 能停，且进程树清干净 |
| 4 | `resume` | 旧 `session_id` 能接上；失败时只读打开 |
| 5 | deny 三条规则 | `Edit(<盘符>:/.../.claude/**)`、Bash 重定向、`Write` 保护路径：前后 SHA256 不变 |

## 回滚

- 开发机：`git revert` 升级那个 commit（`pyproject.toml` + `uv.lock` 一起回）。
- 已发布的 exe：binary 是打包固化的，**回不了滚**，只能出补丁版——所以第 4 步必须在开发机跑满。

## 版本展示（设置页只读）

- 当前 SDK 版本、自带 Claude Code 版本（`claude.exe --version`）、上游最新版本号。
- 只查不装：不做自动下载、不做静默升级。
