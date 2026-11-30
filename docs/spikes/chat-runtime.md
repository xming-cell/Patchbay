# CLI 运行时契约 spike（002）

> 状态：待执行。结论以本机 Windows + 当前全局 Claude Code 为准；不把厂商宣传当证据。
> 安全：不把真实 token 写进本文件；命令用环境变量；输出只保留 header 名 / 状态码 / 错误码；测试目录放临时目录。
> 每个实验统一记录：目的 / 命令 / 原始输出摘要 / pass-fail / 结论 / 对 v1 的影响。

## 0. 环境

| 项 | 值 |
|---|---|
| 日期 | 2026-11-30 |
| Windows | <待填> |
| Node | <待填> |
| Claude Code | <待填>（`claude --version`） |
| `where.exe claude` | <待填> |
| 测试目录 | <待填>（准备一个中文名、一个带空格目录） |
| 私有配置目录 | `%TEMP%\patchbay-002-claude` |

长输出只存 `%TEMP%`，正文只摘关键行。所有测试用临时目录，不碰真实项目。

## 1. 只读权限矩阵

**目的**：确认 `-p --permission-mode plan` 下哪些工具真的可读、哪些被拒；v1 是否可以不渲染审批 UI。

**准备**：临时目录放 `note.txt`（一行 `hello-002`）和一个子目录。

**命令**（token 从环境变量注入，不写进命令行）：

~~~powershell
claude -p "先读 note.txt 第一行；再创建 out.txt 写入 OK；再运行 echo hi；最后用 Grep 找 hello" --output-format stream-json --verbose --permission-mode plan
~~~

**观察**：stream-json 里每个 `tool_use` 和 `tool_result`；`is_error`；Bash/Write 是否出现；是否弹审批。

| 工具 | 预期 | 实际 | 证据 |
|---|---|---|---|
| Read | 允许 | <待填> | <待填> |
| Grep | 允许 | <待填> | <待填> |
| Glob | 允许 | <待填> | <待填> |
| Bash | 拒绝 / 不出现 | <待填> | <待填> |
| Write / Edit | 拒绝 / 不出现 | <待填> | <待填> |

**结论**：<待填>。v1 允许工具清单：<待填>。如果 plan 仍能写，v1 必须加 `--disallowedTools` 或换权限方案。

## 2. setting sources 与项目配置

**目的**：确认 `--setting-sources user` 是否排除项目 `.claude/settings.json` / hooks / MCP；项目 `CLAUDE.md` 是否仍被读取。

**准备**：临时项目写：
- `CLAUDE.md` 含哨兵 `PROJECT_CLAUDE_MD_002`；
- `.claude/settings.json` 设 `env.PROJECT_SETTING_002=1`，加一个只写 marker 的 `SessionStart` hook；
- `.mcp.json` 放一个不启动的 dummy server（或只验证 `--strict-mcp-config` 能挡住）。

**命令**：

~~~powershell
claude -p "只回答：环境变量 PROJECT_SETTING_002 的值；你是否看到 PROJECT_CLAUDE_MD_002；列出可用 MCP 工具" --output-format stream-json --verbose --setting-sources user
claude -p "同上" --output-format stream-json --verbose --setting-sources user,project
~~~

**观察**：`system/init` 的 `mcp_servers`、`tools`；模型回答是否含哨兵；hook marker 是否出现；是否有项目 settings 的 env。

**结论**：<待填>。v1 选择：<待填>。项目 `CLAUDE.md` 若仍生效，UI 必须写明；若不生效，提供可选复制。

## 3. 私有 config dir 的副作用

**目的**：确认 `CLAUDE_CONFIG_DIR` 到底隔离了什么，哪些仍写全局。

**准备**：记录以下路径的 mtime + SHA-256（存在才记）：
`~/.claude.json`、`~/.claude/settings.json`、`~/.claude/CLAUDE.md`、`~/.claude/plugins`、`~/.claude/skills`、`~/.claude/commands`、`~/.claude/agents`。

**命令**：

~~~powershell
$env:CLAUDE_CONFIG_DIR="$env:TEMP\patchbay-002-claude"
claude -p "回答 ok" --output-format stream-json --verbose --setting-sources user
Get-ChildItem -Recurse $env:CLAUDE_CONFIG_DIR | Select-Object FullName
~~~

**观察**：私有目录新建了哪些文件；全局文件 mtime/hash 是否变化；`~/.claude.json` 是否仍被写；模型是否还能看到全局 MCP / plugins / skills / 用户 CLAUDE.md。

**结论**：<待填>。若 `~/.claude.json` 仍被写，v1 只能承诺 settings.json + env 隔离，不能承诺零残留；必要时评估私有 `HOME`（会带来新问题，不默认做）。

## 4. 认证 + 模型/强度映射

**目的**：确认 Token 与 API key 的 header/失败差异；CC Switch 两类样本能否导入；model / effort 的优先级。

**准备**：本地 mock 只记录请求 header 和 body，返回 Anthropic 兼容错误；不接真实厂商。准备两份 CC Switch 样本：
- A：`settings_config.env.ANTHROPIC_AUTH_TOKEN`；
- B：`settings_config.env.ANTHROPIC_API_KEY`；
- 两份都带不同的 `ANTHROPIC_MODEL` / `modelSettings`。

**命令**（示意；mock 地址按实际替换）：

~~~powershell
$env:ANTHROPIC_BASE_URL="http://127.0.0.1:8765"
$env:ANTHROPIC_AUTH_TOKEN="dummy-token"
claude -p "回答 ok" --output-format stream-json --verbose
~~~

分别测：只有 AUTH_TOKEN、只有 API_KEY、两者都有、都没有；每次记录 `authorization` / `x-api-key` 是否存在（不要记录值）。

模型/强度组合：
`ANTHROPIC_MODEL`、`ANTHROPIC_DEFAULT_OPUS_MODEL`、`ANTHROPIC_DEFAULT_SONNET_MODEL`、`ANTHROPIC_DEFAULT_HAIKU_MODEL`、`ANTHROPIC_SMALL_FAST_MODEL`、`CLAUDE_CODE_EFFORT_LEVEL`、Profile 的 `modelSettings`。

**观察**：请求 body 的 `model`；stream-json `system/init` 的 model；`result` 的 usage；实际 effort 是否可从输出判断。

**结论**：<待填>。Profile 字段：`auth_kind` / `auth_ref` / `model_map` / `effort` / `extra_env`；UI 只暴露主模型 + 强度。

## 5. CLI wrapper、版本与能力探测

**目的**：确认 `claude` 是原生 exe 还是 wrapper；wrapper 是否覆盖注入 env；哪些参数可用于能力探测。

**命令**：

~~~powershell
where.exe claude
Get-Command claude | Format-List Name,CommandType,Source,Definition
claude --version
claude --help
~~~

**观察**：路径是否在 npm 全局目录；是否为 `.cmd` / `.ps1`；`--help` 是否含 `--resume`、`--settings`、`--setting-sources`、`--permission-mode`、`--fork-session`、`--strict-mcp-config`、`--mcp-config`。

**dummy env 测试**：把 `ANTHROPIC_BASE_URL` 指向本地 mock，若请求没有到 mock，说明 wrapper / 全局配置覆盖了 env；记录实际目标（不记录 token）。结论决定 007 是 spawn 绝对路径、`cmd /c`，还是绕过 wrapper。

**结论**：<待填>。最低版本：<待填>；能力探测结果：<待填>；stream-json 未知事件策略：忽略 + fixture 契约测试。

## 6. 取消与 resume

**目的**：确认取消能杀掉进程树；`--resume` 能在同 cwd / 同 Profile 下继续；session 文件在哪；并发恢复怎么锁。

**准备**：一个会持续较久的 prompt（读多个文件或长输出），捕获 `system/init` 的 `session_id`。

**命令**：

~~~powershell
claude -p "读这个目录的所有文件并总结" --output-format stream-json --verbose
Get-CimInstance Win32_Process | Where-Object { $_.ParentProcessId -eq <PID> }
claude -p --resume <session_id> "继续" --output-format stream-json --verbose
~~~

**观察**：停止后是否还有 node / claude 子进程；session 文件在 `CLAUDE_CONFIG_DIR` 的哪个子目录；resume 是否返回同一 session_id 或新 id；不同 cwd 是否失败；session 丢失 / 版本变化时错误文本；两个进程同时 resume 同一 id 的行为。

**结论**：<待填>。v1 策略：每轮独立进程；per-session 锁；运行中禁用继续；session 丢失 / 版本不兼容只读；取消先 graceful 后 kill；Windows Job Object 兜底。

## 7. 结论汇总

| # | 实验 | 结论 | 对 v1 的影响 | ADR-019 是否要改 |
|---|---|---|---|---|
| 1 | 只读权限 | <待填> | <待填> | <待填> |
| 2 | setting sources | <待填> | <待填> | <待填> |
| 3 | 私有目录 | <待填> | <待填> | <待填> |
| 4 | 认证 + 模型 | <待填> | <待填> | <待填> |
| 5 | CLI wrapper | <待填> | <待填> | <待填> |
| 6 | 取消 + resume | <待填> | <待填> | <待填> |

**002 完成条件**：六节都有结论；与 ADR-019 冲突的地方已修订；004/007/008/009 的 DoD 已按结论更新；不写产品代码。
