# 012 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。

| 文件 | 动作 | 作用（一句话） |
|---|---|---|
| backend/src/app/launcher.py | 修改 | POSIX 分支改用 `importlib.import_module("fcntl")`，与 msvcrt 分支对称，绕开 win32 下 typeshed 的属性守卫 |
| scripts/check.py | 修改 | 新增「异平台类型」步骤：本机平台之外再跑一遍 `mypy --platform` |
| backend/tests/test_chat_loop.py | 修改 | 用显式构造的 Selector 循环替掉宿主默认循环，Windows 上也能验证「win32 拒 Selector」 |
| TROUBLESHOOTING.md | 修改 | 记录 CI windows-latest 的 `Module has no attribute "flock"` 现象与解法 |
| PROGRESS.md | 修改 | 当前状态换成 012 修 CI 红，未决问题补测试改动记录 |
| specs/CURRENT | 修改 | 指向 012 |
| docs/plan/file-map.md | 修改 | `map.py` 自动重建（316 → 317 行） |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 输入约 260k（含工具结果与压缩摘要重放），输出约 30k（估算，无精确计数） |
| 工具调用次数 | 约 30 次（估算） |
| 会话数 | 1 |
