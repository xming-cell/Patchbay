# 017c 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。

| 文件 | 动作 | 作用（一句话） | 关键位置（行号区间或函数名） |
|---|---|---|---|
| backend/src/app/core/paths.py | 修改 | 目录不可写时快速失败 + Windows 数据根回落 | `DataRootError` / `_probe_writable` / `choose_windows_root` / `write_text_atomic` / `ensure` |
| backend/src/app/dev.py | 修改 | dev 端口写进环境，runtime.json 端口与实际一致 | `main()` 里 uvicorn.run 之前 |
| backend/tests/test_paths.py | 新建 | 原子写、不可写报错、回落三情形 | `test_write_text_atomic_*` / `test_choose_windows_root_*`（7 例） |
| backend/tests/test_ports_probe.py | 修改 | 用户名断言用 bare_user 归一 | `test_row_carries_the_fields_the_drawer_shows` |
| frontend/src/api/session.ts | 新建 | 401 的全局状态与订阅 | `markUnauthorized` / `onUnauthorizedChange` |
| frontend/src/api/client.ts | 修改 | 401 时清 token 并标记未授权 | `requestJson` 的 `!response.ok` 分支 |
| frontend/src/components/shell/TokenGate.vue | 新建 | 粘贴 token 的最小表单 | `submit()` |
| frontend/src/components/shell/AppShell.vue | 修改 | 未授权时用 TokenGate 顶掉 RouterView | 模板 `shell-main`、`unlock()`、`epoch` |
| frontend/src/test/setup.ts | 新建 | Node 26 下补 localStorage/sessionStorage 垫片 | `createStorage()` |
| frontend/vitest.config.ts | 修改 | 挂 setupFiles | `test.setupFiles` |
| frontend/src/__tests__/TokenGate.spec.ts | 新建 | 粘贴框与 401 清 token 的三条行为 | 三个用例 |
| .gitignore | 修改 | 收编本地数据与 Windows 本地文件 | 末尾「本地数据」段 |
| TROUBLESHOOTING.md | 修改 | Windows 卡启动 / 端口不一致两条 | 文末两节 |
| docs/guides/windows-runbook.md | 新建 | WSL→Windows 同步与起服务全流程 | 全文六步 |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 输入 ≈ 0.9M（含 1 次上下文压缩）/ 输出 ≈ 33K |
| 工具调用次数 | 约 24 次 |
| 会话数 | 1 |
