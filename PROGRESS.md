# PROGRESS

> 只写三块，上限 30 行（`guard spec` 会拦）。**当前状态只留最后一条**（新条顶掉旧条，不写按卡流水）；
> 已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 021 一致性收口完成（2026-12-12）：`/env`、`/ports`、`/packages`、`/tool-config` 共用页头与加载/错误/空态组件；结束进程和退出 Patchbay 共用危险确认组件，忙碌与 Escape 防误关闭。全量验收通过（backend 400 passed, 1 skipped；frontend 24 文件 124 passed）。
- 最后更新：2026-12-12

## 未决问题
- 连通检测 + Doctor `protection` 恒 fail（015 拍板复用时确认）仍未修，另开卡。
- WSL 数据源（ADR-031）排 024；Windows 实机 PyInstaller 打包仍未验，随下次打包确认。
- 010 只做归档不做删除；单条删除 / 清空留后续卡。

## 下一步
- 提交 021；提交后按 `plan2.md` 顺序开始 025 `/env` 重做。
