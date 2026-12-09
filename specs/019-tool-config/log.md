# 019 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。

| 文件 | 动作 | 作用（一句话） | 关键位置（行号区间或函数名） |
|---|---|---|---|
| backend/src/app/schemas/tool_config.py | 新建 | 只读工具配置快照的 wire 模型与枚举 | `ToolConfigSource` / `ToolConfigSnapshot` |
| backend/src/app/repositories/tool_config_probe.py | 新建 | 只读探测：JSON 文件读取、CC Switch provider 计数 | `read_json_file()` / `count_providers()` |
| backend/src/app/services/tool_config.py | 新建 | 工具注册表 + cwd 解析 + 脱敏/裁剪 | `ClaudeCodeAdapter.sources()` / `ToolConfigService.snapshot()` |
| backend/src/app/api/tool_config.py | 新建 | `GET /api/tool-config` 路由与依赖注入 | `get_tool_config_service()` / `get_tool_config()` |
| backend/src/app/main.py | 修改 | 挂载 tool-config 路由 | `include_router` 块（约 124-134 行） |
| backend/tests/test_tool_config_probe.py | 新建 | 探针单测：缺失/坏 JSON/超大/CC Switch | 各 `test_*` 函数 |
| backend/tests/test_tool_config_api.py | 新建 | API 契约：鉴权、四行顺序、cwd 来源、脱敏、部分失败 | fixture + 各 `test_*` |
| frontend/src/api/toolConfig.ts | 新建 | 类型 + `fetchToolConfig()` | `fetchToolConfig` |
| frontend/src/components/ui/JsonViewer.vue | 新建 | 只读 JSON 展示：滚动 / 展开 / 复制 | `props.value` / `visibleText` / `copy()` |
| frontend/src/components/toolconfig/ToolConfigTable.vue | 新建 | 来源表格 + 行内展开 + 原文切换 | `toggle()` / `toggleReveal()` / `displayContent()` |
| frontend/src/views/ToolConfigView.vue | 新建 | 页面：页头 / 工具切换 / 骨架 / 错误 / 空态 | `load()` / `activeTool` |
| frontend/src/__tests__/ToolConfigView.spec.ts | 新建 | 页面行为测试 | 各 `it()` |
| frontend/src/router/index.ts | 修改 | `/tool-config` 指向 ToolConfigView | import 第 3-10 行 / 路由 43-47 行 |
| frontend/src/styles/tokens.css | 修改 | 追加 `--row-h` / `--code-max-h` / 状态底色 / 时长 | 文件末尾 `:root` |
| specs/CURRENT | 修改 | 指向 019 | 单行 |
| specs/019-tool-config/spec.md | 新建 | 本卡需求与验收 | — |
| specs/019-tool-config/log.md | 新建 | 本表 | — |
| PROGRESS.md | 修改 | 收卡时改写成当前一条 | 三个小节 |
| docs/plan/file-map.md | 修改 | `scripts/map.py` 重新生成 | 自动生成 |

## CI follow-up

`backend/tests/test_tool_config_api.py` 的 display path 断言改为按当前平台构造期望路径，匹配边界用例 9 的 Windows 分隔符约定。

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 约 200k / 约 25k（含两段压缩回收 51.7k） |
| 工具调用次数 | 约 62 次 |
| 会话数 | 1 |
