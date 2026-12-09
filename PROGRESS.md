# PROGRESS

> 只写三块，上限 30 行（`guard spec` 会拦）。**当前状态只留最后一条**（新条顶掉旧条，不写按卡流水）；
> 已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 019 `/tool-config` 工具配置只读页完成（2026-12-09）：`GET /api/tool-config` 四来源固定顺序（本机 `~/.claude/settings.json` / 本机 `~/.claude.json` / 项目 `.claude/settings.json` / CC Switch DB 只读），脱敏 / 256 KiB 裁剪 / 缺失 / 失败分行动；前端只读页 + 工具切换 + 行内 JsonViewer + 「显示原文」开关。CI follow-up 修正 Windows 用例的 POSIX 路径硬编码；全量验收通过（backend 400 passed, 1 skipped；frontend 24 文件 117 passed）。
- 最后更新：2026-12-09

## 未决问题
- 连通检测 + Doctor `protection` 恒 fail（015 拍板复用时确认）仍未修，另开卡。
- WSL 数据源（ADR-031）排 024；Windows 实机 PyInstaller 打包仍未验，随下次打包确认。
- 010 只做归档不做删除；单条删除 / 清空留后续卡。

## 下一步
- 下一步按 `plan2.md` 的顺序开始下一张卡。
