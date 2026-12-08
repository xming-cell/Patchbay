# 017e 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 `（待建）`。
> `scripts/map.py` 会把所有卡的这张表合并成 `docs/plan/file-map.md`，修 bug 时只读那一份。

| 文件 | 动作 | 作用（一句话） | 关键位置（行号区间或函数名） |
|---|---|---|---|
| .github/workflows/ci.yml | 修改 | CI 仅保留 Linux 与 Windows jobs | `strategy.matrix.os` |
| README.md | 修改 | 声明产品运行与开发/CI 支持平台 | `开发环境` |
| rules/testing.md | 修改 | 明确验收主机与平台支持边界 | 测试规则 |
| scripts/check.py | 修改 | macOS/未知主机拒绝运行验收 | `main()` |
| backend/src/app/core/platform_support.py | 新建 | 集中检查运行平台 | `ensure_supported_platform()` |
| backend/src/app/main.py | 修改 | 应用 lifespan 开始前拒绝不支持平台 | `lifespan()` |
| backend/src/app/repositories/secrets.py | 修改 | 删除注释中的 macOS 支持暗示 | 模块文档 |
| backend/src/app/services/chat_process.py | 修改 | 将 `/proc` 回退描述为通用 POSIX 回退 | `_ps_children()` |
| backend/tests/test_platform_support.py | 新建 | 覆盖支持平台与拒绝平台及 lifespan 拒绝 | 平台校验用例 |
| backend/tests/test_chat_loop.py | 修改 | 移除 Darwin 作为受支持平台的测试断言 | POSIX loop 用例 |
| specs/CURRENT | 修改 | 指向 017e | — |
| specs/017e-platform-policy/spec.md | 新建 | 本卡验收与范围 | — |
| specs/017e-platform-policy/log.md | 新建 | 本文件 | — |
| PROGRESS.md | 修改 | 当前状态和下一步 | — |
| docs/plan/file-map.md | 修改 | `map.py` 生成 | — |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 约 24K / 7K（估算） |
| 工具调用次数 | 约 17 |
| 会话数 | 1 |
