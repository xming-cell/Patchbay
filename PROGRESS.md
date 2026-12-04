# PROGRESS

> 只写三块，上限 30 行（`guard spec` 会拦）。**当前状态只留最后一条**（新条顶掉旧条，不写按卡流水）；
> 已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 009 收卡（2026-12-05）：`/ai` 支持工作区点选、懒开会话、SSE 流式消息、工具卡片、Markdown（marked + DOMPurify）、停止与「空失败」重试；首条消息后锁定 Profile / 模型 / 强度 / 工作区；发送即清空输入框，打开失败时恢复原文；消息不落盘，最近 5 个工作区存 `localStorage`。
- 后端：`GET /api/workspaces`（Bearer、默认主目录、父级、快捷入口）；`POST /api/chat/sessions` 接受可选 `model` / `effort`，按 Profile `model_map` 校验并在 resume 后保持；`ChatSessionInfo` 回传生效值。
- 验收：`uv run python scripts/check.py` 退出码 0（208 backend passed + 1 skipped，47 frontend passed）；完整输出见 `specs/009-chat-ui/spec.md`。
- Windows 实机：仓库已迁到 `D:\MyFiles\projects\project4`（task009），用本机 CC Switch 当前 provider 跑通文本与 Read 工具轮；Windows 原生 check 为 205 passed / 2 skipped（修复前基线；chmod/ACL 平台限制）。
- 实机修复（m00785）：同一会话多轮不再 404（chat id 不被 SSE 的 CLI id 覆盖）；`turn_end` 后断流不再关会话；模型菜单右对齐且只纵向滚动。
- 为记录 Windows 依赖慢源，009 scope 追加 `TROUBLESHOOTING.md`（只加一条排障记录，不改代码）。
- 唯一跳过：`test_chat_process.py` 的 Windows Job Object 分支（Linux 上 skip）。
- 最后更新：2026-12-05

## 未决问题
- 唯一真未决：哪家国产 provider 四项跑分最高（011 后排个序，只换示例值，不动架构）。
- 已移交卡、不占本文件：010 数据生命周期/历史与跨重启 resume、011 打包/签名/更新与体积、012 首跑向导（零安装）（见 `plan.md` §14）。
- Windows Job Object 未实机跑（本机 WSL/Linux）：在 Windows 执行 `cd backend; uv run pytest tests/test_chat_process.py -q`，结果补进 007 的 spec。
- 005 改断言记录：`backend/tests/test_env_api.py` 的 PATH 样本 `C:\Windows;%SystemRoot%\System32;;` 实含 2 个空条目，断言从 1 改为 2——修正期望，未放宽行为。
- WSL/Windows 路径待拍板：产品定位仅 Windows（`plan.md` N-1），WSL 内自测时 CC Switch DB / `~/.claude` 落在 Linux home；是否加 `/mnt/c` 自动探测（方案 B）未拍板，当前用 `PATCHBAY_CC_SWITCH_DB` 覆盖（方案 A）。
- 本地前端 401：直接开 `localhost:5173` 不会自动带 `runtime.json` 的 token；当前需在配置抽屉粘贴 token 或用 `?token=`。是否给 Vite dev 注入 token 待定。

## 下一步
- 开 010：`history.db` + `/history` 路由 + 跨重启 resume；补齐 009 刷新即丢消息的持久化缺口（最近工作区已单独存 `patchbay.recent-workspaces`）。
