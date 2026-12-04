# PROGRESS

> 只写三块，上限 30 行（`guard spec` 会拦）。**当前状态只留最后一条**（新条顶掉旧条，不写按卡流水）；
> 已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 008 收卡（2026-12-04）：`ChatService` 接上本地 HTTP——每轮 `POST /api/chat/sessions/{id}/turns` 走 SSE（`data: <json>`），轮末恰好一条 `turn_end`（completed/interrupted/failed）；`interrupt` 只停当前轮，`close` 幂等；显式 `cli_session_id` 与空闲 600s 回收后的自动 resume；同时最多 3 个 open、第 4 个 429；后台 30s 扫描空闲回收，lifespan 启停。
- 验收：`uv run python scripts/check.py` 退出码 0（184 backend passed + 1 skipped，31 frontend passed）；完整输出见 `specs/008-sdk-chat-backend-b/spec.md`。
- 唯一跳过：`test_chat_process.py` 的 Windows Job Object 分支（Linux 上 skip）。
- 最后更新：2026-12-04

## 未决问题
- 唯一真未决：哪家国产 provider 四项跑分最高（011 后排个序，只换示例值，不动架构）。
- 已移交卡、不占本文件：010 数据生命周期/历史与跨重启 resume、011 打包/签名/更新与体积、012 首跑向导（零安装）（见 `plan.md` §14）。
- Windows Job Object 未实机跑（本机 WSL/Linux）：在 Windows 执行 `cd backend; uv run pytest tests/test_chat_process.py -q`，结果补进 007 的 spec。
- 005 改断言记录：`backend/tests/test_env_api.py` 的 PATH 样本 `C:\Windows;%SystemRoot%\System32;;` 实含 2 个空条目，断言从 1 改为 2——修正期望，未放宽行为。
- WSL/Windows 路径待拍板：产品定位仅 Windows（`plan.md` N-1），WSL 内自测时 CC Switch DB / `~/.claude` 落在 Linux home；是否加 `/mnt/c` 自动探测（方案 B）未拍板，当前用 `PATCHBAY_CC_SWITCH_DB` 覆盖（方案 A）。
- 本地前端 401：直接开 `localhost:5173` 不会自动带 `runtime.json` 的 token；当前需在配置抽屉粘贴 token 或用 `?token=`。是否给 Vite dev 注入 token 待定。

## 下一步
- 开 009：前端 Chat UI 接 SSE（`fetch` + `ReadableStream`），复用 T10 三列容器；错误/中断/恢复态按 008 的 `turn_end` reason 渲染。
