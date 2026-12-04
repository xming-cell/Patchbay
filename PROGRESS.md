# PROGRESS

> 只写三块，上限 30 行（`guard spec` 会拦）。**当前状态只留最后一条**（新条顶掉旧条，不写按卡流水）；
> 已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 007 收卡 + T10 三列布局返工（2026-12-04）：`ChatService` 一会话一常驻 client、事件归一与 seq、`session_id` 首次 query 捕获、私有 `CLAUDE_CONFIG_DIR` + 环境白名单、PreToolUse 保护、Windows Job / POSIX 递归终止、成本只透出；AI 工作台按 `frontend-plan.md` 改为「导航 / 工具 / 对话」三列，顶栏只在对话列顶部，工具列贯穿全高；窄屏断点从 1200px 下调到 900px，125% 缩放仍保持三列。
- 验收：`uv run python scripts/check.py` 退出码 0（148 backend passed + 1 skipped，31 frontend passed）；完整输出与真实 CLI deny 记录见 `specs/007-sdk-chat-backend-a/spec.md`。
- 唯一跳过：`test_chat_process.py` 的 Windows Job Object 分支（Linux 上 skip）；POSIX 父→孙终止已实测，Windows 实机补跑即可。
- 最后更新：2026-12-04

## 未决问题
- 唯一真未决：哪家国产 provider 四项跑分最高（011 后排个序，只换示例值，不动架构）。
- 已移交卡、不占本文件：010 数据生命周期、011 打包/签名/更新与体积、012 首跑向导（零安装）（见 `plan.md` §14）。
- Windows Job Object 未实机跑（本机 WSL/Linux）：在 Windows 执行 `cd backend; uv run pytest tests/test_chat_process.py -q`，结果补进 007 的 spec。
- 005 改断言记录：`backend/tests/test_env_api.py` 的 PATH 样本 `C:\Windows;%SystemRoot%\System32;;` 实含 2 个空条目，断言从 1 改为 2——修正期望，未放宽行为。
- WSL/Windows 路径待拍板：产品定位仅 Windows（`plan.md` N-1），WSL 内自测时 CC Switch DB / `~/.claude` 落在 Linux home；是否加 `/mnt/c` 自动探测（方案 B）未拍板，当前用 `PATCHBAY_CC_SWITCH_DB` 覆盖（方案 A）。本机配置读取（`~/.claude/settings.json` → Profile）不在 005 范围，按 ADR-023 排 012。
- 本地前端 401：直接开 `localhost:5173` 不会自动带 `runtime.json` 的 token，`/api/profiles` 返回 401；当前需在配置抽屉粘贴 token 或用 `?token=`。是否给 Vite dev 注入 token 待定。

## 下一步
- 开 008：SSE/WS、interrupt、超时、错误归一、resume、空闲 client 回收（复用 007 的 `ChatService`）。
- 009 的 Chat UI 直接复用 007 T10 的三列容器；`[logo]` 模型占位后补。
