# PROGRESS

> 只写三块，上限 30 行（`guard spec` 会拦）。**当前状态只留最后一条**（新条顶掉旧条，不写按卡流水）；
> 已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 010 收卡（2026-12-05）：`history/history.db` 落盘（user_version=1、启动备份 + integrity_check，损坏/版本过新只读）；`/history` 左列表右只读回放，可切换「未归档/已归档」并手动归档；「继续此对话」用原 Profile 快照恢复同一条记录，session 丢失则只读。
- 落盘时机：开会话即写 conversation；用户消息在流开始前落盘；助手/工具在 `turn_end` 一次落盘；启动把遗留 active 标 interrupted。
- 恢复：`POST /api/chat/sessions` 支持 `history_id`，沿用快照 model/effort/base_url，跳过 model_map；已归档会话继续时自动取消归档。
- 前端：`/ai` 刷新且后端存活时用 `sessionStorage` 回填，后端重启后空白；继续只从 `/history` 进入，并显示「已恢复 · 日期」与原配置。
- 验收：`uv run python scripts/check.py` 退出码 0（231 backend passed + 1 skipped，58 frontend passed）；完整输出见 `specs/010-history-resume/spec.md`。
- 唯一跳过：`test_chat_process.py` 的 Windows Job Object 分支（Linux 上 skip）。
- 最后更新：2026-12-05

## 未决问题
- 唯一真未决：哪家国产 provider 四项跑分最高（011 后排个序，只换示例值，不动架构）。
- 已移交卡、不占本文件：011 打包/签名/更新与体积、012 首跑向导（零安装）（见 `plan.md` §14）。
- 010 只做归档，不做任何删除（含手动永久删除）；单条删除/清空/永久删除留后续卡，且不做自动删除。
- Windows Job Object 未实机跑（本机 WSL/Linux）：在 Windows 执行 `cd backend; uv run pytest tests/test_chat_process.py -q`，结果补进 007 的 spec。
- 005 改断言记录：`backend/tests/test_env_api.py` 的 PATH 样本 `C:\Windows;%SystemRoot%\System32;;` 实含 2 个空条目，断言从 1 改为 2——修正期望，未放宽行为。
- WSL/Windows 路径待拍板：产品定位仅 Windows（`plan.md` N-1），WSL 内自测时 CC Switch DB / `~/.claude` 落在 Linux home；是否加 `/mnt/c` 自动探测（方案 B）未拍板，当前用 `PATCHBAY_CC_SWITCH_DB` 覆盖（方案 A）。
- 本地前端 401：直接开 `localhost:5173` 不会自动带 `runtime.json` 的 token；当前需在配置抽屉粘贴 token 或用 `?token=`。是否给 Vite dev 注入 token 待定。

## 下一步
- 开 011：打包/签名/更新与体积（见 `plan.md` §14）。
