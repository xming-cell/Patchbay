# PROGRESS

> 只写三块，上限 30 行（`guard spec` 会拦）。**当前状态只留最后一条**（新条顶掉旧条，不写按卡流水）；
> 已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 004 全部完成（T1~T12，2026-12-02）：Profile CRUD + Credential Manager、CC Switch 只读导入、Resolver、Doctor 四项/保护探测、Bearer 加锁 API、`/config` 自测页、T11 只读来源 SHA256 回归、T12 文档状态同步均已落地；`uv run python scripts/check.py` 退出码 0（77 backend + 7 frontend tests）。
- Windows CI 已修并合回 `main`：`1d058de` 让 chmod 只读目录用例在 Windows 跳过并补跨平台写失败用例；`efb9539` 让 `DoctorService` 复用 `RegistryService` 的 secret store（Windows 下默认 resolver 自建 Credential Manager，读不到测试注入的 FileSecretStore）。修复后 task005 run 46902990490 三平台全绿；`main` 的 run 46908352260（#23）windows/ubuntu 绿，macos-latest 因 GitHub hosted runner 获取失败（infra，非代码）；同 commit 的 task005 run 46908335622 同因；run #24（46912125252）同因再失败。已判定为 GitHub macOS arm64 runner 容量问题；CI 的 macOS leg 改用 `macos-15-intel`（Intel 标准池，公开仓库免费；macos-13 已于 2025-12 退役），push `bbe127e` 后 run 46918237246（#25）三平台全绿（ubuntu-latest / macos-15-intel / windows-latest 各 14 step 全 success），CI 红已解除。
- 最后更新：2026-12-02

## 未决问题
- 已拍板、别再问：本地 API 加锁（ADR-021）、SDK 进正式依赖 + 用自带 `claude.exe`（ADR-022）、
  厂商不绑定 + 首跑识别本机配置 + 示例默认 DeepSeek（ADR-023）。004 的开工闸门已清。
- 唯一真未决：哪家国产 provider 四项跑分最高（011 后排个序，只换示例值，不动架构）。
- 已移交卡、不占本文件：011 打包/签名/更新与体积、012 首跑向导（零安装）、010 数据生命周期、
  007 Job Object + 真实 deny 验证 + 成本预算阈值（见 `plan.md` §14）。
- 004 改断言记录：`backend/tests/test_cc_switch_import.py` 坏 JSON 的警告断言从匹配原始 JSON 改为匹配 `p-broken`——实现按 `source_id` 提示更可操作，且不回显 `settings_config` 原文。
- WSL/Windows 路径待拍板：产品定位仅 Windows（`plan.md` N-1），WSL 内自测时 CC Switch DB / `~/.claude` 落在 Linux home；是否加 `/mnt/c` 自动探测（方案 B）未拍板，当前用 `PATCHBAY_CC_SWITCH_DB` 覆盖（方案 A）。本机配置读取（`~/.claude/settings.json` → Profile）不在 004 范围，按 ADR-023 排 005/012。

## 下一步
- 确认 `macos-15-intel` 新 run 三平台绿后收尾；开 005 环境变量只读 + 原生入口，或 006 模块壳（004 下游，可并行开工）。