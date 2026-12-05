# PROGRESS

> 只写三块，上限 30 行（`guard spec` 会拦）。**当前状态只留最后一条**（新条顶掉旧条，不写按卡流水）；
> 已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 014 收卡（2026-12-05）：聊天过程区。一轮结束后思考、工具卡、中间说明文字收进默认折叠的过程区，位于回答上方；流式时按真实时间顺序平铺。后端新增 `thinking_delta` 事件（SDK `thinking_delta` 透传），前端按内容块切分文字，历史回放复用同一套分组。
- 验收：`uv run python scripts/check.py` 退出码 0（完整输出见 `specs/014-process-trace/spec.md`）；唯一跳过仍为 `test_chat_process.py` 的 Windows Job Object 分支（Linux 上 skip）。
- 最后更新：2026-12-05

## 未决问题
- 唯一真未决：哪家国产 provider 四项跑分最高（011 后排个序，只换示例值，不动架构）。
- 已移交卡、不占本文件：011 打包/签名/更新与体积、012 首跑向导（零安装）（见 `plan.md` §14）。
- 010 只做归档，不做任何删除（含手动永久删除）；单条删除/清空/永久删除留后续卡，且不做自动删除。
- Windows Job Object 未实机跑（本机 WSL/Linux）：在 Windows 执行 `cd backend; uv run pytest tests/test_chat_process.py -q`，结果补进 007 的 spec。
- 014 改断言记录：`backend/tests/test_chat_events.py` 原 `test_empty_and_non_text_deltas_are_ignored` 断言 thinking delta 不产生事件，现改为透传 `ThinkingDelta`（需求新增思考展示，属行为变更，未放宽其它断言）。
- 005 改断言记录：`backend/tests/test_env_api.py` 的 PATH 样本 `C:\Windows;%SystemRoot%\System32;;` 实含 2 个空条目，断言从 1 改为 2——修正期望，未放宽行为。
- WSL/Windows 路径待拍板：产品定位仅 Windows（`plan.md` N-1），WSL 内自测时 CC Switch DB / `~/.claude` 落在 Linux home；是否加 `/mnt/c` 自动探测（方案 B）未拍板，当前用 `PATCHBAY_CC_SWITCH_DB` 覆盖（方案 A）。
- 本地前端 401：直接开 `localhost:5173` 不会自动带 `runtime.json` 的 token；当前需在配置抽屉粘贴 token 或用 `?token=`。是否给 Vite dev 注入 token 待定。

## 下一步
- 开 011：打包/签名/更新与体积（见 `plan.md` §14）。
