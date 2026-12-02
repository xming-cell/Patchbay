# PROGRESS

> 只写三块，上限 30 行（`guard spec` 会拦）。**当前状态只留最后一条**（新条顶掉旧条，不写按卡流水）；
> 已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 004 后端 T1~T9 + 前端 T10 已完成（2026-12-02）：Profile CRUD + Credential Manager、CC Switch 只读导入、Resolver、Doctor 四项/保护探测、Bearer 加锁 API、`/config` 自测页（列表/默认/新建编辑/导入/单条测试）全部落地；`uv run python scripts/check.py` 退出码 0（75 backend + 7 frontend tests）。
- 本卡未做：T11 `~/.claude/settings.json` / `~/.claude.json` 的 SHA256 断言、T12 文档状态同步。
- 最后更新：2026-12-02

## 未决问题
- 已拍板、别再问：本地 API 加锁（ADR-021）、SDK 进正式依赖 + 用自带 `claude.exe`（ADR-022）、
  厂商不绑定 + 首跑识别本机配置 + 示例默认 DeepSeek（ADR-023）。004 的开工闸门已清。
- 唯一真未决：哪家国产 provider 四项跑分最高（011 后排个序，只换示例值，不动架构）。
- 已移交卡、不占本文件：011 打包/签名/更新与体积、012 首跑向导（零安装）、010 数据生命周期、
  007 Job Object + 真实 deny 验证 + 成本预算阈值（见 `plan.md` §14）。
- 004 改断言记录：`backend/tests/test_cc_switch_import.py` 坏 JSON 的警告断言从匹配原始 JSON 改为匹配 `p-broken`——实现按 `source_id` 提示更可操作，且不回显 `settings_config` 原文。

## 下一步
- 004 收尾：补 T11 只读文件 SHA256 断言、T12 文档同步；然后重跑 `check.py` 并提交。