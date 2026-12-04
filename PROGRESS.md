# PROGRESS

> 只写三块，上限 30 行（`guard spec` 会拦）。**当前状态只留最后一条**（新条顶掉旧条，不写按卡流水）；
> 已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 006 全部完成（T1~T12，2026-12-04）：56 / 200 左导航、`/ai` 三栏骨架与禁用输入、`/env` 收编、560px 配置抽屉、`/styleguide`；`tokens.css` 唯一来源，guard 拦非 0 px / hex。
- 验收：`uv run python scripts/check.py` 退出码 0（111 backend passed + 1 skipped，30 frontend passed）；完整输出见 `specs/006-module-shell/spec.md`。
- 最后更新：2026-12-04

## 未决问题
- 唯一真未决：哪家国产 provider 四项跑分最高（011 后排个序，只换示例值，不动架构）。
- 已移交卡、不占本文件：007 Job Object + 真实 deny 验证 + 成本预算阈值、010 数据生命周期、
  011 打包/签名/更新与体积、012 首跑向导（零安装）（见 `plan.md` §14）。
- 005 改断言记录：`backend/tests/test_env_api.py` 的 PATH 样本 `C:\Windows;%SystemRoot%\System32;;` 实含 2 个空条目，断言从 1 改为 2——修正期望，未放宽行为。
- WSL/Windows 路径待拍板：产品定位仅 Windows（`plan.md` N-1），WSL 内自测时 CC Switch DB / `~/.claude` 落在 Linux home；是否加 `/mnt/c` 自动探测（方案 B）未拍板，当前用 `PATCHBAY_CC_SWITCH_DB` 覆盖（方案 A）。本机配置读取（`~/.claude/settings.json` → Profile）不在 005 范围，按 ADR-023 排 012。

## 下一步
- 开 007 SDK chat 后端 A：`ClaudeSDKClient` 常驻、私有 `CLAUDE_CONFIG_DIR`、env 白名单、事件归一、session_id、PreToolUse 保护、假 SDK 测试。
