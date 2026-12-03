# PROGRESS

> 只写三块，上限 30 行（`guard spec` 会拦）。**当前状态只留最后一条**（新条顶掉旧条，不写按卡流水）；
> 已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 005 全部完成（T1~T10，2026-12-03）：`/env` 独立页读 User / Machine 环境变量，PATH 拆条，密钥默认打码，复制 / 打码导出，`rundll32.exe sysdm.cpl,EditEnvironmentVariables` 原生入口 + 教程回退；`docs/guides/env-vars.md` 已落。
- 验收：`uv run python scripts/check.py` 退出码 0（111 backend passed + 1 skipped，20 frontend passed）；完整输出见 `specs/005-env-vars/spec.md`。
- 最后更新：2026-12-03

## 未决问题
- 已拍板、别再问：本地 API 加锁（ADR-021）、SDK 进正式依赖 + 用自带 `claude.exe`（ADR-022）、
  厂商不绑定 + 首跑识别本机配置 + 示例默认 DeepSeek（ADR-023）。
- 唯一真未决：哪家国产 provider 四项跑分最高（011 后排个序，只换示例值，不动架构）。
- 已移交卡、不占本文件：007 Job Object + 真实 deny 验证 + 成本预算阈值、010 数据生命周期、
  011 打包/签名/更新与体积、012 首跑向导（零安装）（见 `plan.md` §14）。
- 005 改断言记录：`backend/tests/test_env_api.py` 的 PATH 样本 `C:\Windows;%SystemRoot%\System32;;` 实含 2 个空条目，断言从 1 改为 2——修正期望，未放宽行为。
- WSL/Windows 路径待拍板：产品定位仅 Windows（`plan.md` N-1），WSL 内自测时 CC Switch DB / `~/.claude` 落在 Linux home；是否加 `/mnt/c` 自动探测（方案 B）未拍板，当前用 `PATCHBAY_CC_SWITCH_DB` 覆盖（方案 A）。本机配置读取（`~/.claude/settings.json` → Profile）不在 005 范围，按 ADR-023 排 012。

## 下一步
- 开 006 模块壳（把 `/env` 收编进左导航）；007 起按 `plan.md` §14 顺序推进。
