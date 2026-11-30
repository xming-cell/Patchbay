# 总计划

> 状态：v6 · 2026-11-30。本文件只回答「做什么、为什么这么切、按什么顺序」。
> 单卡细节在 `specs/NNN-*/`；前端 IA / 线框 / tokens 在 `docs/plan/frontend-plan.md`；
> 决策理由在 `docs/plan/decision-log.md`。计划变更改本文件；本文件上限 200 行。
> 个人长期项目：不设发布日期，不拿「快」换「烂」；单卡超过 2 天就拆，不扩 v1。
## 0. v6 改了什么（v5 的工具 / Profile / 历史 / 隔离仍有效）

| 维度 | v5 | v6 |
|---|---|---|
| 权限 | 未定 | 只读 `plan`；无审批 UI；Bash/Write/Edit 不做 |
| 配置来源 | 读全局默认 | user-only；不加载项目 settings/hooks/MCP |
| 扩展 | 未定 | v1 不继承 MCP/plugins/skills；只可选复制用户 CLAUDE.md |
| 认证 | Token/OAuth 混杂 | Token/API key；OAuth 延后 |
| 模型 | `default_model` | `model_map` + `effort`；CC Switch `modelSettings` 不压平 |
| 运行时 | 未定 | 每轮子进程 + Job Object + 本地 API 鉴权 |
## 1. 一句话产品

打开一个本地面板，左边选工具，右边直接和 Claude Code 对话；配置和历史都放在 Patchbay 自己的目录里，不污染终端、全局配置和其他工具。
## 2. 用户与场景

| 用户 | 场景 | v1 要给什么 |
|---|---|---|
| 我自己 | 在几份配置之间切，继续昨天的会话 | 工具 / Profile 切换 + 历史继续 + 环境只读 |
| 朋友（非开发者） | 装好 exe，从 CC Switch 导入多份配置，选一份直接聊 | Setup + 多选导入 + Doctor + 示例仓库 |
| 未来的我 | 加 Codex / 新工具，不改核心 | ToolAdapter / Profile Registry + 独立数据目录 |
## 3. 七条策略

| 策略 | 含义 | 由此砍掉 |
|---|---|---|
| 全局只读，写入自有 | 读 `~/.claude/settings.json`、`~/.claude.json`、CC Switch DB、系统 env；只写 `%LOCALAPPDATA%\patchbay\**`；密钥进 Credential Manager | 写 `settings.json`、`setx`、改 PowerShell profile |
| 子进程隔离 | `CLAUDE_CONFIG_DIR` 私有；env 白名单；`--setting-sources user`；每会话 `--settings` | 继承终端 `ANTHROPIC_*`；全局会话 / 历史被污染 |
| 不写工具原生配置 | 不碰 `settings.json` / `cc-switch.db` / 用户 / 系统 env | 写回、备份、回滚原生配置 |
| CLI 优先 | `claude -p --output-format stream-json --verbose`；需要时 `--resume` | API chat、自建 agent loop |
| 工作台优先 | 左导航 + 默认 AI；工具列表只显示已实现工具；配置收进 `[配置]` | 四页驾驶舱、总览卡、搜索框、添加按钮 |
| 历史自有 + 可继续 | 历史只读自己的 `history.db`；继续用原 session / Profile 快照 | 扫描 `~/.claude/projects`、导入全局历史 |
| 模块化 + 可演示 | ToolAdapter / ModuleSpec；5 分钟剧本；两台机器验收 | 单体大页面、只在自己机器上能跑的 demo |
## 4. 功能清单（编号不复用）

| 编号 | 功能 | 优先级 |
|---|---|---|
| F-01 | 工具链检测：Node / npm / Claude Code 的安装状态、版本、路径 | P0 |
| F-02 | Tool / Profile Registry：Claude Code + 多份 Profile；auth_kind / model_map / effort；手动添加 + CC Switch 多选只读导入；记录 source | P0 |
| F-03 | Doctor：按 Profile 测对话 / 流式 / 只读 tool use / 长上下文；不开放写权限 | P0 |
| F-04 | CLI 对话：只读 plan；隔离子进程、流式回复、tool cards、停止 / 重试、session_id / resume；不做审批 UI | P0 |
| F-05 | L3 历史：app 自有 `history.db` + 只读回放 + 继续对话；不读全局历史 | P0 |
| F-06 | 环境变量只读：User / Machine、搜索、PATH chips、密钥打码、复制 / 导出 | P0 |
| F-07 | 打开 Windows 环境变量对话框 + 修改教程 | P0 |
| F-08 | 模块壳 + 左导航 + AI 工作台骨架 + `/styleguide` | P0 |
| F-09 | 检测优先 + 一键安装：全局 Node + 全局 Claude Code + Profile 配置 + Doctor；安装前显示命令 / 版本 / 来源 | P0 |
| F-10 | exe + Setup 向导 + 5 分钟演示剧本 | P0 |
| F-11～F-16 | v1.1 / v1.2：进程 / 端口 / 包 / 命令面板 / 工具配置只读 / 编辑审批 / Codex adapter | P1 / P2 |
| F-17 | 配置与数据隔离：source map、只读源、私有运行目录、独立历史目录、不写原生配置 | P0 |

非功能约束：N-1 仅 Windows；N-2 app 自有 `history.db`，CC Switch DB 只读；N-3 仓库 / 日志不存明文 key；N-4 只绑定 localhost；N-5 不写工具原生配置、不读全局历史、不写用户 / 系统 env；N-6 不承诺日期，单卡 ≤ 2 天。
## 5. 范围

**v1 做**：F-01～F-10 + F-17。一个 Claude Code 工具；多份 Profile；只读 plan / Token 或 API key /
user-only 设置；环境变量只读；全局 Node / Claude；exe + Setup；app 自有历史 + 继续对话；配置隔离。

**v1.1 做**：F-11～F-15。进程 / 端口 / 全局包只读、命令面板、工具配置只读、Agent SDK 编辑审批。

**v1.2 做**：F-16，Codex adapter，以及更多工具 / Provider 类型；先有备份 / 撤销 / 审计再开写操作。

**v1 不做**：写工具原生配置；OAuth / 订阅登录；MCP / plugins / 项目 settings 继承；读 / 导入全局历史；API chat；私有 Node runtime；多工具同时对话；跨工具迁移会话；自动删除历史。
## 6. 领域模型与命名

    Tool          : id, name, logo, adapter, version, status
    Profile       : id, tool_id, name, base_url, auth_kind(api_key|auth_token|none),
                    auth_ref, model_map{main,opus,sonnet,haiku,small_fast,subagent},
                    effort, extra_env, source(manual|native|ccswitch), source_id, is_default
    ConfigSource  : kind(native|ccswitch|app|env|default), path, readable, fields[]
    ResolvedConfig: tool_id, profile_id, base_url, model, effort, cwd,
                    sources{field: ConfigSource}, warnings[]
    Conversation  : id, tool_id, profile_id, profile_snapshot, cwd,
                    cli_session_id, cli_version, permission_mode, status, title, created_at, updated_at
    Message       : id, conversation_id, seq, role, content, created_at
    HistoryStore  : root, db_path, schema_version
    Doctor        : profile_id, checks[{name,status,detail,latency_ms}], overall
    EnvVar        : name, value_masked, scope(user|machine), kind, is_secret
    Module        : id, title, route, commands[], status
    Command       : id, argv[], danger(safe|caution|danger), timeout, cwd_policy

命名先定死：

| 词 | 只指 | 不指 |
|---|---|---|
| Tool / 工具 | Claude Code 这类 CLI / agent runtime | 模型厂商、API 端点 |
| Profile / 配置 | 一份 base_url + 凭据 + 默认 model / effort | 整个工具、单个模型 |
| Model / 模型 | `ANTHROPIC_MODEL` 的值 | 配置本身 |
| Provider | 旧称，不再作为 UI 词；只保留在 CC Switch 外部字段 | 工具、Profile |
| 本机配置 | `~/.claude/settings.json`，只读 | 可写配置 |
| 自有配置 | `%LOCALAPPDATA%\patchbay\config.json` | 工具原生配置 |
| 私有运行目录 | `%LOCALAPPDATA%\patchbay\claude` | `~/.claude` |
| 历史目录 | `%LOCALAPPDATA%\patchbay\history` | 全局会话目录 |
## 7. 状态矩阵

| 对象 | 状态 | UI | 下一步 |
|---|---|---|---|
| Toolchain | Node / Claude 缺失、过旧、正常 | AI 首跑横幅 + `[配置]` | 安装 / 升级 / 继续 |
| Tool | 已实现 / 未实现 | 工具列表只显示已实现项；不显示配置状态 | 选中 / 进配置 |
| Profile | 未配置 / 未测试 / 测试中 / 通过 / 失败 | `[配置]` 里的配置行 | 添加 / 测试 / 设为默认 |
| Config | 已解析 / 部分来源 / 冲突 / 错误 | 配置抽屉 + 首跑横幅 | 重读 / 修正 / 继续 |
| Conversation | 无配置 / 空闲 / 流式 / 退出 / 异常 / 已恢复 | 对话区 | 选配置 / 发送 / 停止 / 重试 |
| History | 空 / 可回放 / 可继续 / 读不到 | 右上角历史 | 新建 / 继续 / 导出 |
## 8. 前端策略

- 左导航 56px rail，可展开 200px；一级只有 **AI**、**环境变量**；底部设置。
- `/` 重定向 `/ai`；`/ai` 三栏（rail / 工具 / 对话）；`/env`；`/history` 从右上角进入；
  `/styleguide` 开发用；`/system` 是 v1.1 预留。
- 工具列表：v1 只有 Claude Code，logo + 名称 + 选中态；无搜索框、无「+ 添加」、不显示配置异常。
- `[配置]`：多 Profile 列表、默认选择、来源、测试、手动添加、从 CC Switch 多选导入；异常只在这里显示。
- 输入区：引用文件（插入 `@路径`）、模型、推理强度；模型下拉按 Profile 分组；首条消息后锁定配置 / 模型。
- 历史：只查 app 自有 `history.db`；详情有「继续此对话」；恢复后显示原 Profile / 模型快照和 resumed 状态。
- 首跑状态在 AI 页：CLI 缺失 / 无 Profile / 配置无效，给下一步，不空白；安装入口显示命令 / 版本 / 来源。
- 线框、状态、tokens 全部在 `docs/plan/frontend-plan.md`。
## 9. 里程碑与任务卡

已完成：**001 骨架**。

| 编号 | 卡名 | 产出 / DoD | 依赖 | 预估 |
|---|---|---|---|---|
| **M0 验证** | | | | |
| 002 | CLI 运行时契约 spike | docs-only；六项：只读权限矩阵、setting sources、私有目录副作用、认证 + 模型/强度、CLI wrapper、取消/resume；产出 docs/spikes/chat-runtime.md；不写产品代码 | 001 | 2d |
| **M1 环境与接入** | | | | |
| 003 | 工具链检测 + 一键安装 | Node / npm / Claude 检测；`install.bat` 全局安装；版本 / 路径 / 错误归一；假 PATH 测试 | 001 | 1.5d |
| 004 | Tool / Profile Registry + Config Resolver + Doctor | 多 Profile CRUD；默认配置；auth_kind / model_map；CC Switch 多选导入；source map；四项探测；API + 页面；失败可读 | 002 | 2d |
| 005 | 环境变量只读 + 原生入口 | User / Machine 列表、PATH chips、密钥打码、复制 / 导出；`open-editor`；教程 | 001 | 1d |
| 006 | 模块壳 + 左导航 + AI 工作台骨架 | 56 / 200 rail；`/ai` 三栏；工具列表；`/env`；右上角动作；`/styleguide` 骨架 | 004、005 | 1.5d |
| **M2 对话** | | | | |
| 007 | CLI chat 后端 A | spawn Claude、私有 `CLAUDE_CONFIG_DIR`、env 白名单、stream-json 解析、session_id 捕获、事件归一、假 CLI 测试 | 002、004 | 2d |
| 008 | CLI chat 后端 B | SSE、取消 / 进程树终止、超时、错误归一、每会话 `--settings`、resume 接口、per-session 锁 | 007 | 2d |
| 009 | Chat UI | 工具列表、Profile / 模型选择、消息流、tool cards、输入区、配置页、首跑状态 | 008 | 2d |
| 010 | L3 历史 + 继续对话 | app 自有 SQLite 落盘、右上角历史、回放、继续此对话、原 Profile 快照、session 丢失降级 | 009 | 2d |
| **M3 收口** | | | | |
| 011 | exe + Setup + 手动 E2E | PyInstaller、setup 向导、README、5 分钟剧本；两台机器验收 | 003、006、010 | 1.5d |

合计约 **17.5 人日**（±3），只用于排序；配置隔离与历史隔离并入 002 / 004 / 007 / 008 / 009 / 010，不新增卡。
## 10. 需求覆盖矩阵

| 功能 | 落点卡 | 可观察的验收锚点 |
|---|---|---|
| F-01 | 003 | 删掉假 PATH 后 AI 首跑横幅显示「未安装 Node」，不是报错 |
| F-02 | 004 | 多份 Profile 重启后还在；可选默认；从 CC Switch 多选导入；auth_kind / model_map 可编辑；key 不明文回显 |
| F-03 | 004 | 四项探测各有 pass / fail；tool use 只读验证失败时标不支持，不放开写权限 |
| F-04 | 007、008、009 | 发一句话，字符逐段出现；Bash/Write 被拒且无审批弹窗；停止后进程树里查不到子进程；`--resume` 能接着聊 |
| F-05 | 010 | 历史只显示 app 自己的会话；点「继续」能接上原 session；全局历史不出现 |
| F-06 | 005 | User / Machine 两个 scope 正确；密钥默认打码；PATH 拆成条目 |
| F-07 | 005 | 点按钮打开 Windows 环境变量对话框；失败回退教程 |
| F-08 | 006 | `/ai`、`/env`、`/styleguide` 可达；工具列表只有已实现工具 |
| F-09 | 003、004、011 | 干净 Windows 上双击 setup，Doctor 绿灯 |
| F-10 | 011 | 朋友按剧本 5 分钟跑通一次对话，并能继续上次会话 |
| F-17 | 002、004、007、009、010 | 读 `settings.json` 不写；私有 config dir / history dir；配置页显示来源与 Profile |
## 11. 依赖顺序

```text
001 → 002 → 004 → {006, 007}
001 → 003 → 011
001 → 005 → 006
007 → 008 → 009 → 010
{003, 006, 010} → 011
```

关键路径：002 → 004 → 007 → 008 → 009 → 010 → 011。
## 12. 每张卡的节奏

1. 开工前：把 `spec.md` 的 scope + DoD 写成 5 行摘要发给你，你点头才开工。
2. 做完：贴 `uv run python scripts/check.py` 完整输出 + 「这张卡你应该能解释的 3 个问题」。
3. 你过了才提交：一张卡一个 commit，`specs/CURRENT` 同步更新。
4. 30 分钟搞不定就停，按 `AGENTS.md` 第 6 条写 `PROGRESS.md`「未决问题」。
## 13. 待拍板

| 编号 | 问题 | 默认 | 改动影响 |
|---|---|---|---|
| D-1 | 第一家国产 Anthropic 兼容 provider | 先选一家明确支持 Messages API 的 | 不支持则加 LiteLLM，+2 卡 |
| D-2 | v1 权限边界 | 只读 plan；Bash/Write/Edit 不做；无审批 UI | 可编辑走 Agent SDK，+2 卡 |
| D-3 | key 存哪 | 配置只存 `key_ref`；密钥进 Windows Credential Manager / DPAPI | 存明文要加加密 / 脱敏卡 |
| D-4 | exe 打包工具 | PyInstaller | 换 Tauri / Electron 则前端重做 |
| D-5 | 进程 / 端口 / 包 / 命令面板 | v1.1 | 提前则 +4 卡 / +4 人日 |
| D-6 | L2 全局历史 | 不读、不导入 | 做则 +1.5 卡，并破坏隔离 |
| D-7 | UI 语言 | 中文 | — |
| D-8 | OAuth 与私有目录 | v1 先 token / API key；OAuth 在私有目录登录一次或复制凭据 | 不复制则订阅用户多一步登录 |
| D-9 | 会话中途换 Profile / 模型 | 首条消息后锁定；换配置开新对话 | 允许中途换要处理 session 兼容与 fork |
| D-10 | 数据根目录 | `%LOCALAPPDATA%\patchbay`，支持 `PATCHBAY_DATA_DIR` 覆盖 | 便携模式要另做迁移 / 备份 |
| D-11 | 历史保留策略 | 不自动删；手动清空 / 导出 | 自动清理要加保留天数与磁盘配额 |
## 14. 风险与对策

| 风险 | 对策 |
|---|---|
| 配置隔离不完整：`CLAUDE_CONFIG_DIR` 可能不带走 `~/.claude.json` / MCP / plugins | 002 对比修改时间；必要时子进程私有 `HOME`；插件白名单复制；不承诺零残留 |
| resume 绑定 cwd / CLI 版本 / Profile | 002 实测 `-p --resume` / `--fork-session`；同 cwd、同工具、原 Profile 快照；版本不兼容时只读 |
| 并发恢复同一 session | per-session 锁；运行中禁用继续；崩溃后 stale lock 检测 |
| 多 Profile 凭据泄漏 | 密钥只进 Credential Manager；日志 / 导出默认不含 token；配置行只显示 `key_ref` 状态 |
| CC Switch schema 漂移 | 导入只读、可选、预览；按 source_id 去重；失败可手动添加；不阻塞主链路 |
| 历史 DB 迁移 / 损坏 | SQLite `user_version`；启动备份；损坏时只读提示，不静默重建 |
| 国产 provider 的「兼容」只兼容普通对话 | 002 先测；Doctor 四项分级；tool use 失败降级为只读聊天 |
| 全局 Node 版本冲突 / PATH 污染 | 003 只检测不静默升级；环境页只读；文档写清 |
| `.cmd` shim、进程树、UTF-8 | 007 / 008 用 `cmd /c` + psutil 进程树 + 显式 encoding；假 CLI 测试 |
| exe 打包后路径 / 参数变化 | 011 用打包产物跑 5 分钟剧本，不用开发模式验收 |
| 个人项目范围膨胀 | 新需求先进第 13 节；本文件超 200 行就砍；单卡 > 2 天先拆 |
