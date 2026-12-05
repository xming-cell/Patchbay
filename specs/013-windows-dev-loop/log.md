# 013 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。

| 文件 | 动作 | 作用（一句话） |
|---|---|---|
| backend/src/app/dev.py | 新建 | 开发启动器：给 uvicorn 一个 Proactor 工厂，Windows 上 --reload 也能起子进程 |
| backend/src/app/services/chat_process.py | 修改 | 连接前检查当前事件循环是否支持子进程，不支持就抛可读的 AppError |
| backend/src/app/services/chat.py | 修改 | 让该 AppError 原样冒泡，不被包成 chat_open_failed |
| backend/tests/test_chat_loop.py | 新建 | 循环检查（win32/Linux 两支）与工厂返回值的单测 |
| TROUBLESHOOTING.md | 修改 | 记录现象 → 原因 → 解决 |
| AGENTS.md | 修改 | 起服务命令改成 uv run python -m app.dev |
| PROGRESS.md | 修改 | 当前状态换成 013 这一条 |
| docs/plan/file-map.md | 修改 | map.py 自动重建（本卡新增的 7 行） |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 约 210k / 30k（含 Windows 端排障子会话） |
| 工具调用次数 | 约 55 |
| 会话数 | 1 |
