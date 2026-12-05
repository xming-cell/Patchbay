# PROGRESS

> 只写三块，上限 30 行（`guard spec` 会拦）。**当前状态只留最后一条**（新条顶掉旧条，不写按卡流水）；
> 已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 012 修 GitHub CI 红（2026-12-05）：四个 run 都只有 `windows-latest` 挂，根因是 `backend/src/app/launcher.py` 的 `import fcntl` 在 win32 mypy 目标下报 `Module has no attribute "flock"`；已改为 `importlib.import_module("fcntl")`，并在 `scripts/check.py` 增加「异平台类型」步骤（异平台 mypy 目标），本机 win32/linux/darwin 三目标全 0 错误；顺带修掉 `test_chat_loop.py` 依赖宿主默认循环造成的 Windows 假红。已 push task012，run 47534398072 三平台全绿，本卡已合入 main（2026-12-05）。
- 011 Windows 便携包已实机收口（2026-12-05）：同源静态托管、端口避让与单实例、浏览器带 token、`/api/app/version` 与 `shutdown`、`scripts/build_win.py`；Windows 11 实机构建出 onedir 440 MiB / zip 202 MiB，跑通解压→双击→开页→退出，并修掉第二个实例弹异常对话框的锁 bug；T7 第 4–6 步已用 API 补测，Doctor 返回 `overall=fail`（见未决问题）。
- 最后更新：2026-12-05

## 未决问题
- 唯一真未决：哪家国产 provider 四项跑分最高（011 后排个序，只换示例值，不动架构）。
- 011 已在实机收口，T7/T8 已勾；余项只有第 4–6 步剧本待有 key 时补跑，不改代码。
- 010 只做归档，不做任何删除（含手动永久删除）；单条删除/清空/永久删除留后续卡，且不做自动删除。
- Doctor `protection` 探针始终无拒绝记录、`doctor_budget_exceeded 5 > 4`：Windows 打包版与 dev 模式都复现，非打包引入；属 009 诊断逻辑，另开卡查。
- Windows Job Object 未实机跑（本机 WSL/Linux）：在 Windows 执行 `cd backend; uv run pytest tests/test_chat_process.py -q`，结果补进 007 的 spec。
- 012 改测试记录：`backend/tests/test_chat_loop.py` 原先用 `asyncio.new_event_loop()` 代表「Selector 循环」，但 Windows 上它返回 Proactor，导致「win32 拒 Selector」必然假红。现改为显式 `asyncio.SelectorEventLoop()`（断言未改）。
- 014 改断言记录：`backend/tests/test_chat_events.py` 原 `test_empty_and_non_text_deltas_are_ignored` 断言 thinking delta 不产生事件，现改为透传 `ThinkingDelta`（需求新增思考展示，属行为变更，未放宽其它断言）。
- 005 改断言记录：`backend/tests/test_env_api.py` 的 PATH 样本 `C:\Windows;%SystemRoot%\System32;;` 实含 2 个空条目，断言从 1 改为 2——修正期望，未放宽行为。
- WSL/Windows 路径待拍板：产品定位仅 Windows（`plan.md` N-1），WSL 内自测时 CC Switch DB / `~/.claude` 落在 Linux home；是否加 `/mnt/c` 自动探测未拍板，当前用 `PATCHBAY_CC_SWITCH_DB` 覆盖。
- 本地前端 401：直接开 `localhost:5173` 不会自动带 `runtime.json` 的 token；当前需粘贴 token 或用 `?token=`。是否给 Vite dev 注入 token 待定。

## 下一步
- 013 首跑向导（原定 012 让位给修 CI）：把「无 Profile / 无 key」的首跑状态做成引导（识别或导入 Profile、填一个 key、Doctor 绿灯后进对话）。012 号已让位给修 CI。
