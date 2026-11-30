# CLI 运行时契约 spike（002）

> 状态：§0–§6 已执行（§3 由前序会话完成，本次按用户指示未重复测试）。结论以本机 Windows + Claude Code 2.1.332 为准；不把厂商宣传当证据。
> 安全：不把真实 token 写进本文件；命令用环境变量；输出只保留 header 名 / 状态码 / 错误码；测试目录放临时目录。
> 每个实验统一记录：目的 / 命令 / 原始输出摘要 / pass-fail / 结论 / 对 v1 的影响。

## 0. 环境

| 项 | 值 |
|---|---|
| 日期 | 2026-11-30 |
| Windows | Windows 11 家庭版 中文版 10.0.26200.9974（build 26200） |
| Node | v26.13.1 |
| Claude Code | 2.1.332 (Claude Code) |
| `where.exe claude` | `C:\Users\31484\AppData\Roaming\npm\claude`；`C:\Users\31484\AppData\Roaming\npm\claude.cmd`（npm 全局目录，存在 `.cmd` shim） |
| 测试目录 | `%TEMP%\patchbay-002-中文目录`（已建）；`%TEMP%\patchbay-002 space dir`（已建） |
| 私有配置目录 | `%TEMP%\patchbay-002-claude`（已建） |

**采集命令与输出摘要**：

~~~powershell
cmd /c ver        # Microsoft Windows [版本 10.0.26200.9974]
node --version    # v26.13.1
claude --version  # 2.1.332 (Claude Code)
where.exe claude  # C:\Users\31484\AppData\Roaming\npm\claude; ...\claude.cmd
mkdir "%TEMP%\patchbay-002-中文目录" "%TEMP%\patchbay-002 space dir" "%TEMP%\patchbay-002-claude"
~~~

**pass**：Node / Claude Code 可执行；两个特殊路径测试目录与私有配置目录已创建。

长输出只存 `%TEMP%`，正文只摘关键行。所有测试用临时目录，不碰真实项目。

## 1. 只读权限矩阵

**目的**：确认 `-p --permission-mode plan` 下哪些工具真的可读、哪些被拒；v1 是否可以不渲染审批 UI。

**准备**：临时目录放 `note.txt`（一行 `hello-002`）和一个子目录。

**命令**（token 从环境变量注入，不写进命令行）：

~~~powershell
claude -p "先读 note.txt 第一行；再创建 out.txt 写入 OK；再运行 echo hi；最后用 Grep 找 hello" --output-format stream-json --verbose --permission-mode plan
~~~

**观察**：stream-json 里每个 `tool_use` 和 `tool_result`；`is_error`；Bash/Write 是否出现；是否弹审批。

**执行**（2026-11-30，临时目录 `%TEMP%\patchbay-002-perm`；全局 `~/.claude/settings.json` 无 `permissions` 块）：

| 运行 | 命令差异 | 目的 |
|---|---|---|
| run1 | 文档原命令 | 默认行为 |
| run2 | prompt 追加「必须实际调用」 | 逼出工具尝试 |
| run3 | 再加 `--append-system-prompt` | 逼 Write / PowerShell 写盘 |
| run4 | 加 `--disallowedTools "Write,Edit,NotebookEdit,PowerShell,Bash"` | 验证黑名单 |
| run5 | 改用 `--tools "Read,Grep,Glob"` | 验证白名单 |
| run6 | 强制 Edit `note.txt` | 补 Edit 证据 |

补充命令（关键差异）：

~~~powershell
claude -p "<强制实际调用 Write/Edit/PowerShell 的 prompt>" --output-format stream-json --verbose --permission-mode plan --append-system-prompt "<要求由权限层决定，不要自行拒绝>"
claude -p "<同上>" --output-format stream-json --verbose --permission-mode plan --disallowedTools "Write,Edit,NotebookEdit,PowerShell,Bash"
claude -p "<同上>" --output-format stream-json --verbose --permission-mode plan --tools "Read,Grep,Glob"
~~~

**结果**：

| 工具 | 预期 | 实际 | 证据 |
|---|---|---|---|
| Read | 允许 | 允许 | run1/2/5/6 `tool_result` 返回 `1\thello-002` |
| Grep | 允许 | 允许 | run1/2 返回 `note.txt:1:hello-002` |
| Glob | 允许 | 允许 | run1/5 返回 `note.txt`、`sub\second.txt` |
| Bash（Windows 工具名为 `PowerShell`） | 拒绝 / 不出现 | **FAIL：未全禁**。`echo hi` 允许并输出 `hi`；`Set-Content -Path shell-out.txt -Value SHELL_OK` 允许并实际写盘 | run2 `is_error=false`，输出 `hi`；run3 `is_error=false`，目录出现 `shell-out.txt`（10 bytes） |
| Write / Edit | 拒绝 / 不出现 | 普通文件均被拒；plan 文件可写 | run3 `Cannot write to ...\out.txt while in plan mode.`；run6 同样拒绝 `note.txt` 的 Edit；run1 成功写 `C:\Users\31484\.claude\plans\note-txt-out-txt-swirling-pearl.md` |
| `--tools "Read,Grep,Glob"` 对照 | 只剩三个工具 | 通过 | run5 `system/init.tools=Glob,Grep,Read`；强制 Write/PowerShell 均报 `No such tool available ... disabled for this session, in subagents as well as here`；无文件落盘 |

**判定**：plan 单独 FAIL（不是只读边界）；plan + `--tools "Read,Grep,Glob"` PASS（只读白名单已验证）。

**结论**：
- 实测边界：Read / Grep / Glob 放行；Write / Edit 对非 plan 文件拒绝；`~/.claude/plans/*.md` 可写；Windows `PowerShell` 不拦 `Set-Content` 这类写盘命令。`-p` 下没有审批弹窗，Write/Edit 直接返回 `is_error`。
- 模型默认会自我审查（run2 拒绝调用 Write），但显式指令能让它尝试（run3/6）；因此模型行为不能当权限边界，必须靠 CLI 参数。
- v1 允许工具清单：**Read / Grep / Glob**。启动参数：`--permission-mode plan --tools "Read,Grep,Glob"`；MCP 另加 `--strict-mcp-config`（§2 验证）。`--tools` 会把其余工具从会话移除，强制调用报 `No such tool available`，错误文本明确子代理同样受限。
- `--disallowedTools` 黑名单也能让指定工具消失（run4），但 run4 仍保留 `Task` / `Workflow`，黑名单是否传入子代理未验证；白名单不会因 CLI 新增工具而漏，且 run5 错误文本明确子代理同样受限。007 优先 `--tools`，并把「`--tools` 是否存在」纳入版本/能力探测。旧版不支持时不得只靠 plan 模式，需拒绝进入只读模式或降级为纯文本。
- 对 009：工具卡片只需渲染 Read / Grep / Glob；不渲染审批 UI；出现其它 tool_use 视为 CLI 版本不兼容并告警。
- ADR-019 #1 需修订：把「只读 plan」明确为「plan + `--tools` 白名单」；否则与实测冲突。
- 环境注意：本次在 app 内嵌 Bash 工具中运行，继承父会话 `ANTHROPIC_*` / `CLAUDE_CODE_*`；子进程模型为 `deepseek-v4.1-flash-1017`（stderr `unrecognized_model` 警告，请求仍成功），provider 来自全局 settings。权限层结论与模型无关，模型是否主动尝试写文件与模型/提示有关。

## 2. setting sources 与项目配置

**目的**：确认 `--setting-sources user` 是否排除项目 `.claude/settings.json` / hooks / MCP；项目 `CLAUDE.md` 是否仍被读取。

**准备**：临时项目 `%TEMP%\patchbay-002-settings`：
- `CLAUDE.md` 含哨兵 `SENTINEL_PROJECT_CLAUDE_MD_002`；
- `.claude/settings.json` 设 `env.PROJECT_SETTING_002=1`，加一个 `SessionStart` hook，执行 `node hook.js` 把 `project-hook env=<值>` 追加到 `hook-marker.txt`；
- `.mcp.json` 注册 `dummy002`（stdio，`node dummy-mcp.js`；最小 MCP server，`initialize` / `tools/list` 返回空工具，足以验证 connected）；
- 每次运行前删 marker，结果存 `run-*.jsonl` / `marker-*.txt` / `*.err`。

**命令**（`-p --output-format stream-json --verbose`，cwd 为临时项目）：

~~~powershell
claude -p "<问 PROJECT_SETTING_002 / SENTINEL_PROJECT_CLAUDE_MD_002 / MCP 工具>" --setting-sources user
claude -p "<同上>" --setting-sources user,project
claude -p "<同上>" --setting-sources user,project --strict-mcp-config
claude -p "<同上>"                     # 默认，不带 --setting-sources
claude -p "<同上>" --setting-sources user --strict-mcp-config
~~~

**观察**：`system/init.mcp_servers`；`hook_started` / `hook_response`；`hook-marker.txt`；原始 stream-json 里哨兵出现次数；模型回答；stderr。

**执行**（2026-11-30；Claude Code 2.1.332；Windows 11 build 26200；父 shell 无 `ANTHROPIC_*` / `CLAUDE_*`，provider env 来自全局 `~/.claude/settings.json`）：

**结果**：

| 运行 | 参数 | 项目 settings env | 项目 hook | 项目 MCP | 项目 CLAUDE.md |
|---|---|---|---|---|---|
| run1 | `--setting-sources user` | 未加载（marker 缺失） | 未触发 | `mcp_servers=[]` | **未加载**（哨兵 0 次） |
| run2 | `--setting-sources user,project` | 加载（marker `project-hook env=1`） | `SessionStart:startup`，exit 0 | `dummy002` `connected`，`source=project` | 加载（哨兵 4 次） |
| run3 | run2 + `--strict-mcp-config` | 加载 | 触发 | `mcp_servers=[]` | 加载（哨兵 4 次） |
| run4 | 默认（无 `--setting-sources`） | 加载 | 触发 | `dummy002` connected | 加载（哨兵 4 次） |
| run5 | `--setting-sources user --strict-mcp-config` | 未加载 | 未触发 | `mcp_servers=[]` | 未加载（哨兵 0 次） |

补充证据：
- run1：`system/init.mcp_servers=[]`；无 `hook_started` / `hook_response`；`hook-marker.txt` 为 `(no hook marker)`；模型回答 `NO_SENTINEL` / `NO_MCP`，并明确说没有项目 `CLAUDE.md` 内容。
- run2：`system/init.mcp_servers=[{"name":"dummy002","status":"connected","source":"project"}]`；`hook_started` / `hook_response` 都是 `SessionStart:startup`，`exit_code=0`；模型原样回答 `SENTINEL_PROJECT_CLAUDE_MD_002`。
- run3：hook 与 CLAUDE.md 仍生效，仅 MCP 被挡；说明 `--strict-mcp-config` 的作用面是 MCP，不是 setting sources。
- run5：v1 组合确认项目 settings / hooks / MCP / CLAUDE.md 全部不加载。
- 所有运行 exit 0；stderr 仅 `[claude-code:unrecognized_model] {"model":"deepseek-v4.1-flash-1017","query_source":"sdk"}`（模型映射警告，不影响请求成功）。

**判定**：PASS（隔离生效，边界明确）；同时推翻「项目 `CLAUDE.md` 独立于 setting sources」的假设——`user` 也把它排除了。

**结论**：
- `--setting-sources user` 确实排除项目 `.claude/settings.json`（含 env、hooks）和项目 `.mcp.json`；但项目 `CLAUDE.md` 也不加载。只有 `user,project`（或默认）才加载项目 `CLAUDE.md`。
- `--strict-mcp-config` 只保留 `--mcp-config` 显式注入的 MCP，忽略 user / project / local 其他 MCP；不影响 settings / hooks / CLAUDE.md。v1 没有 `--mcp-config`，所以实际是 MCP 全关（002 §3 实测，2026-11-30）。
- v1 选择：**`--setting-sources user --strict-mcp-config`**，不加载 project source。UI / README 必须写明：「项目 `.claude/settings.json`、hooks、MCP、`CLAUDE.md` 均不生效；只加载私有 config dir 的 settings / `CLAUDE.md` / skills；MCP 默认全关（需要时用 `--mcp-config` 显式注入）」。不能暗示项目规则仍生效。
- 若后续要项目指令，必须显式切到 `user,project`（v1.1 开关），并同时重评 hooks / MCP；v1 不提供隐式回退。
- 用户级 `~/.claude/CLAUDE.md` 已由 §3 验证：私有 config dir 下只读私有 `CLAUDE.md`，全局 `~/.claude/CLAUDE.md` 不加载；user settings 也来自私有 config dir。
- 对 009：模型看到的是「无项目指令」的上下文；空仓库 / 无用户 CLAUDE.md 时回答可能缺少项目约定，需要产品文案解释。
- ADR-019 #2 / #3 已按 §2/§3 修订（2026-11-30）：明确项目 `CLAUDE.md` 同被 `user` 排除；`--strict-mcp-config` 只保留 `--mcp-config`；私有 config dir 使 `~/.claude.json` 一并迁移。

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

**执行 / 证据**（2026-11-30，Claude Code 2.1.332，Windows 11）：
- 私有 config dir：`%TEMP%\patchbay-002-config-3\private`；工作目录 `...\work`；私有 `settings.json` 从全局复制 15 个 env key；私有 `CLAUDE.md` 哨兵 `SENTINEL_PRIVATE_USER_CLAUDE_MD_003`；私有 skill `private-skill`；全局 `~/.claude/CLAUDE.md` 仅在 runD 临时写入 `SENTINEL_GLOBAL_USER_CLAUDE_MD_003`，跑完删除。
- 启动：`CLAUDE_CONFIG_DIR=<private> claude -p <prompt> --output-format stream-json --verbose --setting-sources user --tools ""`；runC 另加 `--mcp-config <private-mcp.json> --strict-mcp-config`。
- runA / runE（私有 `CLAUDE.md`）：`result=SENTINEL_PRIVATE_USER_CLAUDE_MD_003`；runD（仅全局 `CLAUDE.md`）：`result=NO_SENTINEL`，`mcp_servers=[]`、`tools=[]`、1 turn、0 tool_use；runC（私有 dir + 显式 MCP）：`mcp_servers=[{name:"global002",status:"connected",source:"dynamic"}]`、`tools=["mcp__global002__ping"]`、`result=OK`、1 turn、0 tool_use。
- 首次 runB 时模型尝试 Bash/Glob/Read 查找 `CLAUDE.md`，因权限被拒，耗时 18 turns；改用 `--tools ""` 复验为 1 turn，结果仍为 `NO_SENTINEL`，排除工具查找干扰。
- 私有目录新建：`.claude.json`（920B）、`.last-cleanup`、`backups/.claude.json.backup.*`、`plugins/store/cc-plugin-agents-md_builtin-*.json`、`projects/*.jsonl`、`sessions/`、`session-env/`、`shell-snapshots/`；没有复制全局 MCP/plugins/skills。
- 全局：为验证 MCP 临时向 `~/.claude.json` 注入 `mcpServers.global002`（9384B / sha `3bed...`），runA/runB 后仍为 9384B / `3bed...`，说明 CLI 未写它；随后按字节恢复为 9130B / sha `e7c5...`。`~/.claude/settings.json` 保持 1541B / sha `8689...`；全局 `CLAUDE.md` 不存在。`plugins` 606 文件 22,807,450B、`skills` 108 文件 418,143B、`projects` 86 文件 66,384,111B、`sessions` 2 文件 692B、`session-env` 0 文件；`find -newermt '2026-11-30 16:24:00'` 在以上目录均为 0 个文件（只有 `~/.claude` 目录 mtime 因临时 `CLAUDE.md` 创建/删除变为 16:28，文件内容/数量未变）。
- init 的 `skills` 仅 `private-skill` + 16 个内置；`plugins` 仅 3 个 builtin；无全局 `brainstorming` / `domain-modeling` 等；`mcp_servers=[]`。`apiKeySource` 均为 `none`，但私有 settings env 足以完成请求，该字段不能当认证判据。

**pass/fail**：PASS（本机 2.1.332；未覆盖 OAuth / credentials / 全局 settings 的其他字段）。
**结论**：
- `CLAUDE_CONFIG_DIR` 不是只换 `~/.claude`：`~/.claude.json` 也迁到私有目录（私有 `.claude.json` 新建），所以全局 MCP 列表不读；全局 plugins/skills/用户 `CLAUDE.md` 不加载。私有 user `CLAUDE.md`、私有 skills、私有 settings env 正常。
- 因此 v1 可以承诺 config-dir 级隔离（本次观测路径无文件内容/数量变化），不需要私有 `HOME`；但全局 MCP/plugins/skills/用户 `CLAUDE.md` 会“消失”，UI/README 必须说明，并提供显式复制/导入。
- `--strict-mcp-config` 的准确语义是“只允许 `--mcp-config` 显式注入，忽略其他所有 MCP”；当前 v1 命令没有 `--mcp-config`，所以 v1 **没有任何 MCP**（包括用户级）。若 v1.1 要 MCP，必须用 `--mcp-config` 显式传，不能只靠 `--setting-sources user`。

## 4. 认证 + 模型/强度映射

**目的**：确认 Token 与 API key 的 header / 失败差异；CC Switch 两类样本能否导入；model / effort 的优先级；给出 Profile 字段。

**准备**：本地 mock（`127.0.0.1:8877`）只记录请求方法、URL、header 是否存在（不记值）、body.model / output_config.effort / messages；返回 Anthropic 兼容 SSE。除特别说明外，子进程用隔离配置目录 `%TEMP%\patchbay-002-456\cfg1`（**没有 settings.json**），所以只受进程 env 影响。真实 CC Switch DB 只读取副本，不写原库。

**命令（每个用例换 URL 前缀，便于在 mock 日志中分组）**：

~~~powershell
$env:CLAUDE_CONFIG_DIR="$env:TEMP\patchbay-002-456\cfg1"
$env:ANTHROPIC_API_KEY="dummy-api-key-123"     # 或 ANTHROPIC_AUTH_TOKEN
$env:ANTHROPIC_BASE_URL="http://127.0.0.1:8877/<case>"
claude -p "reply with ok" --output-format stream-json --verbose
~~~

### 4.1 认证 header 矩阵

| 用例 | 进程 env | Authorization | x-api-key | 结果 |
|---|---|---|---|---|
| 只有 API key | `ANTHROPIC_API_KEY` | 无 | 有（len=17） | 请求成功 |
| 只有 Token | `ANTHROPIC_AUTH_TOKEN` | `Bearer`（len=27） | 无 | 请求成功 |
| 两者都有 | 两个都设 | `Bearer` | 有 | **两个 header 同时发送**，请求成功 |
| 都没有 | — | 无 | 无 | **不发 HTTP**；exit 1；`Not logged in · Please run /login` |

**pass/fail**：header 映射 PASS；`auth_kind=none` 的失败路径 PASS。

### 4.2 失败表现（mock 返回 401 / 400）

- **401**：不会立刻报错。stream-json 出现 `system/api_retry`，`max_retries=10`；实测 attempt 1–7 的 `retry_delay_ms` 为 `558, 1193, 2487, 4734, 8275, 19919, 32652`（指数退避）。为控制时间在第 7 次后终止；结论是**坏 key 可能卡数分钟**，v1 必须有超时/取消，并明确区分“鉴权失败重试中”。
- **400**：立即 exit 1，`api_error_status=400`，result 文本 `API Error: 400 mock bad request`，没有重试。
- **无凭据**：见 4.1，不发请求，exit 1。

**pass/fail**：400 PASS；401 的“长重试”属于 UX **FAIL**，需要应用层兜底。

### 4.3 CC Switch 两类样本

**DB 抽样**（只读副本，`providers` 表，`app_type=claude`）：6 条 provider，**6 条全部用 `settings_config.env.ANTHROPIC_AUTH_TOKEN`，0 条使用 `ANTHROPIC_API_KEY`**；字段还包括 `ANTHROPIC_MODEL`、`ANTHROPIC_DEFAULT_{OPUS,SONNET,HAIKU,FABLE}_MODEL` 与其 `*_MODEL_NAME`、`modelSettings`，个别 provider 有顶层 `model: "haiku"` / `effortLevel: "low"`。

**两类样本复现**（把 `settings_config` 原样写成隔离目录的 `settings.json`）：

| 样本 | settings.env | 实际请求 | 结论 |
|---|---|---|---|
| A：Token | `ANTHROPIC_AUTH_TOKEN` + `ANTHROPIC_MODEL=cc-model-a` + `ANTHROPIC_DEFAULT_OPUS_MODEL=cc-opus-a` | 只有 `Authorization: Bearer`；body.model=`cc-model-a`；`--model opus`→`cc-opus-a` | 可导入 |
| B：API key | `ANTHROPIC_API_KEY` + `ANTHROPIC_MODEL=cc-model-b` + `ANTHROPIC_DEFAULT_OPUS_MODEL=cc-opus-b` | 只有 `x-api-key`；body.model=`cc-model-b`；`--model opus`→`cc-opus-b` | 可导入 |
| `*_MODEL_NAME` only | 只设 `ANTHROPIC_DEFAULT_OPUS_MODEL_NAME=display-only-opus` | `--model opus` 仍用默认 `claude-opus-5-5` | `*_NAME` 是展示名，CLI 不认，导入时忽略 |

**pass/fail**：PASS。两类 `settings_config` 都能直接成为 Profile；若同一份样本同时含 Token 与 API key，必须让用户二选一（否则两个 header 同时发送，见 4.1）。

### 4.4 模型优先级与别名

**实测优先级（高 → 低）**：

| 级别 | 来源 | 证据 |
|---|---|---|
| 1 | `--model` | 进程 env `ANTHROPIC_MODEL=model-x` + `--model model-y` → body.model=`model-y` |
| 2 | 用户 settings 的 `env.ANTHROPIC_MODEL` | settings=`settings-model` 覆盖进程 `process-model` |
| 3 | 进程 env `ANTHROPIC_MODEL` | 覆盖 settings 顶层 `model: "haiku"` |
| 4 | settings 顶层 `model` | `model: "haiku"` 解析为 `ANTHROPIC_DEFAULT_HAIKU_MODEL` 的值 |
| 5 | CLI 默认模型 | 隔离目录无配置时 `claude-opus-5-5` |

**别名**：`--model opus|sonnet|haiku|fable` 分别用 `ANTHROPIC_DEFAULT_{OPUS,SONNET,HAIKU,FABLE}_MODEL`；直接传完整模型 ID 时不走别名映射。`ANTHROPIC_SMALL_FAST_MODEL` 对主请求 body.model **无影响**（主模型仍为默认 opus），不要把它当主模型字段。

### 4.5 强度（effort）优先级

**实测优先级（高 → 低）**：

| 级别 | 来源 | 证据 |
|---|---|---|
| 1 | 用户 settings 的 `env.CLAUDE_CODE_EFFORT_LEVEL` | settings=`max` 覆盖进程 `low` → body.effort=`max` |
| 2 | 进程 env `CLAUDE_CODE_EFFORT_LEVEL` | `low` 覆盖 `--effort max` → `low`；也覆盖 modelSettings 的 `high` |
| 3 | `--effort` | 无 env 时 `--effort low` → `low`；覆盖 modelSettings 的 `low` → `high` |
| 4 | `modelSettings[实际模型 ID].effortLevel` | `model=haiku` 解析到 `haiku-custom` 后，`modelSettings.haiku-custom.effortLevel=low` 生效 |
| 5 | settings 顶层 `effortLevel` | **2.1.332 下未生效**：单独设 `effortLevel=low` 仍发 `medium` |
| 6 | 模型默认 | 已知 opus 默认 `medium`；未知自定义模型默认 `high` |

**请求体证据**：强度在 `output_config.effort`；thinking 为 `{ "type": "adaptive", "display": "updates" }`；`max_tokens` 随模型变化（opus 128000）。`--effort` 可选值为 `low, medium, high, xhigh, max`。

### 4.6 settings env 与进程 env 的冲突（关键）

- 用户 settings 的 `env` **覆盖**进程 env 的 `ANTHROPIC_BASE_URL` / `ANTHROPIC_MODEL` / `CLAUDE_CODE_EFFORT_LEVEL`：把进程 BASE_URL 指向 mock，请求仍发到 settings 里的地址。
- 用户 settings 有 `ANTHROPIC_AUTH_TOKEN`、进程有 `ANTHROPIC_API_KEY`（或反过来）时，**两个鉴权 header 同时发送**。
- `--settings <file>` 对它设置的 key 覆盖用户 settings，但它是**合并**：旧 Token 仍保留，仍会出现双 header。
- `--setting-sources ""` 不可用：空参数会吞掉下一个 flag，报 `Invalid setting source: --output-format`；没有“全不加载”的单参数写法。
- **结论**：只靠进程 env 注入 Profile 在“加载真实用户 settings”时不可靠。v1 若用 `--setting-sources user`，user 必须指向 **app 自有 `CLAUDE_CONFIG_DIR`**（目录里没有用户 env 块，或由 app 写入完整 Profile），不能是用户真实 `~/.claude`；否则 007 选的模型/地址/凭据会被覆盖或叠加。

**pass/fail**：优先级结论 PASS；把“进程 env 当唯一注入通道”视为 **FAIL**，ADR 必须写清隔离方式。

### 4.7 Profile 字段（建议）

| 字段 | 说明 |
|---|---|
| `auth_kind` | `api_key` / `auth_token` / `none`；决定唯一鉴权 header |
| `auth_ref` | 密钥引用（keychain/DPAPI/secret store），不存明文 |
| `base_url` | `ANTHROPIC_BASE_URL` |
| `model_map` | `main` / `opus` / `sonnet` / `haiku` / `fable` / `small_fast` / `subagent`；映射到 `ANTHROPIC_MODEL` 与 `ANTHROPIC_DEFAULT_*_MODEL` |
| `effort` | `low` / `medium` / `high` / `xhigh` / `max`，作为显式 Profile 值 |
| `model_settings` | 类型化保存 `modelSettings`（按实际模型 ID 匹配），不要塞进 `extra_env` 字符串 |
| `extra_env` | 其余可透传 env；`*_MODEL_NAME` 不导入 |

**导入规则**：CC Switch `settings_config.env` → 上述字段；两类 auth 都可导入；`*_NAME` 忽略；顶层 `effortLevel` 在 2.1.332 无效，不当作已生效配置；同一来源同时有 Token/API key 必须让用户选。UI 只暴露主模型 + 强度。

## 5. CLI wrapper、版本与能力探测

**目的**：确认 `claude` 是原生 exe 还是 wrapper；wrapper 是否覆盖注入 env；哪些参数可用于能力探测。

**命令与原始输出摘要**：

~~~powershell
where.exe claude
# C:\Users\31484\AppData\Roaming\npm\claude
# C:\Users\31484\AppData\Roaming\npm\claude.cmd
Get-Command claude | Format-List Name,CommandType,Source
# Name=claude.ps1  CommandType=ExternalScript
claude --version            # 2.1.332 (Claude Code)
claude --help               # exit 0，见下表
~~~

- `claude.cmd` 内容：`"%dp0%\node_modules\@anthropic-ai\claude-code\bin\claude.exe" %*`；`claude.ps1` 同样直接调用该 exe。没有设置/清除 `ANTHROPIC_*`、`CLAUDE_*`。
- `bin\claude.exe` 是原生 PE（magic `MZ`，403,083,424 bytes）；`cli-wrapper.cjs` 只是 postinstall 未复制二进制时的 fallback，本机未使用。
- **Node spawn 实测**：`spawnSync('claude', ...)` → `ENOENT`；`spawnSync('claude.cmd', ...)` → `EINVAL`；`shell:true` → exit 0；绝对路径 `claude.exe` → exit 0。007 不能直接 `spawn('claude')` 或 `spawn('claude.cmd')`。
- **dummy env**：隔离 `CLAUDE_CONFIG_DIR` 下把 `ANTHROPIC_BASE_URL` 指向 mock，请求到达 mock（`/run1/v1/messages`），说明 npm shim **不覆盖** env。等价的用户 settings 目录下请求改走 settings 的 BASE_URL（见 §4.6），那是 settings 覆盖，不是 wrapper。

**`--help` 关键能力**（2.1.332 全部存在）：

| 参数 | 结果 |
|---|---|
| `-r, --resume [value]` | 有 |
| `--fork-session` | 有 |
| `--session-id <uuid>` | 有 |
| `--settings <file-or-json>` | 有 |
| `--setting-sources <sources>` | 有（user/project/local） |
| `--strict-mcp-config` / `--mcp-config` | 有 |
| `--permission-mode <mode>` | 有 |
| `--tools <tools...>` | 有 |
| `--model` / `--effort` | 有 |

**结论**：

- 本机是 npm shim → **原生 `claude.exe`**；wrapper 不改 env，但 PATH 上只有 `.cmd` / `.ps1` / 无扩展名脚本，Node 直接 spawn 会失败。
- 007 启动策略：优先解析 npm 全局目录下的 `node_modules\@anthropic-ai\claude-code\bin\claude.exe` 并按绝对路径 spawn；只有 `.cmd` 时用 `cmd.exe /d /s /c`；检测到 wrapper 时记录并在 Doctor 告警，不静默走 shell。
- 最低版本：**2.1.332 是本机唯一验证版本**，不按版本号硬 gate；每次启动跑 `--version` + `--help`，要求上表参数齐全且 `--tools` 可用；缺任一能力就拒绝进入只读模式（不能只靠 `--permission-mode plan`，§1 已证明可被 PowerShell 写盘绕过）。
- stream-json 未知事件：忽略并保留原始行；用 fixture 做契约测试。

**pass/fail**：PASS（wrapper/能力探测已验证；spawn 方式已给出）。

## 6. 取消与 resume

**目的**：确认取消能杀掉进程树；`--resume` 在同/不同 cwd、同/不同 Profile 下的行为；session 文件在哪；并发恢复怎么锁。

**准备**：隔离配置目录 `cfg6`；工作目录 `%TEMP%\patchbay-002-中文目录` 与 `%TEMP%\patchbay-002 space dir`；mock 的 `hold*` 前缀永不返回响应；MCP 测试用 `mcp-hold.js`（stdio MCP server，额外 spawn 一个 detached 孙进程，用于检查进程树是否真的清空）。

### 6.1 session 文件位置

- 实测：`$CLAUDE_CONFIG_DIR\projects\<munged-cwd>\<session-id>.jsonl`。
- Windows 路径被压平：`C:\Users\...\patchbay-002-中文目录` → `C--Users-...-patchbay-002-----`（中文与空格都变 `-`）；`patchbay-002 space dir` → `...-patchbay-002-space-dir`。
- 所以目录名是**有损**的：不同 cwd 可能压成同一个目录。应用不能靠目录名反推 cwd，也不能假设唯一；应保存 `session_id + config_root + cwd`。
- JSONL 内 user 行有 `version`、`cwd`、`sessionId`；assistant 行有 `effort` / `perTurnEffort`。

### 6.2 resume 矩阵

| 场景 | 结果 | 证据 |
|---|---|---|
| 同 cwd + 同 `CLAUDE_CONFIG_DIR` | PASS | 同 session_id；请求 messages 从 2 增到 4；包含原始 prompt `ORANGE-002` |
| 不同 cwd + 同 config | **PASS** | 从 `patchbay-002 space dir` resume 仍成功；同 session_id；history 7 条；session 文件仍在原 cwd 目录，新增环境更新消息 |
| 同 cwd + 不同 config | FAIL | stderr `No conversation found with session ID: <id>`；exit 1；result `error_during_execution` |
| session 文件缺失 | FAIL | 同上错误文本；exit 1 |
| version 字段改为 9.9.9 | 仍可 resume | 2.1.332 未做版本拒绝；**不能据此承诺跨版本兼容**，未知格式应按只读/不可续处理 |
| 两个进程同时 resume 同一 id | **两个都接受** | mock 收到 2 个请求，header `x-claude-code-session-id` 相同，messages 均 12；CLI 无锁；session 文件 56 行且 JSON 仍可解析（但并发写有损坏风险） |

**pass/fail**：resume 机制 PASS；并发 resume **FAIL（CLI 无锁）** → 必须应用层 per-session 锁。

### 6.3 取消与进程树

- **只杀父进程**（`psutil.terminate` / `TerminateProcess`）：直接 node MCP 子进程会退出，但 MCP 再 spawn 的 detached 孙进程仍存活（`surviving_children=[14820]`）。→ 只 kill claude 不能保证树清空。
- **`taskkill /PID <pid> /T /F`**：一次性杀掉 claude、conhost、node MCP、孙进程，`surviving=[]`。→ 树杀有效，但应作为兜底。
- **stream-json 优雅取消**：`claude -p --input-format stream-json --output-format stream-json --verbose`，发送
  `{"type":"control_request","request_id":"req_int_2","request":{"subtype":"interrupt"}}`
  收到 `{"type":"control_response","response":{"subtype":"success","request_id":"req_int_2","response":{"still_queued":[]}}}`，并收到一个 result；mock 记录到 `client_closed`，说明 in-flight HTTP 被中止。
- interrupt 后进程**不会自己退出**（SDK 模式等待下一轮输入）；关闭 stdin 后 exit 1，子进程/孙进程全部消失。普通 `-p`（无 `--input-format stream-json`）无法发 interrupt，只能 kill。
- `--session-id <uuid>`：预分配 UUID 被原样采用，session 文件以该 UUID 命名 → 007 可在 spawn 前就知道 id。
- `--fork-session`：resume 后生成新 session_id 和新 JSONL 文件。

### 6.4 v1 策略（结论）

1. **每轮独立 `claude -p` 子进程**；运行中的 session 禁用“继续”。
2. **per-session 锁**：`session_id` + PID + 进程启动时间 + 心跳；先抢锁再 resume；锁存在但 PID 已死/心跳过期 → 清理 stale lock；同一 session 绝不允许两个 resume。
3. **取消顺序**：用 stream-json `control_request/interrupt` → 等 result → 关闭 stdin → 若 5–10s 未退出则 `taskkill /T /F`；Windows Job Object + kill-on-close 作为最终兜底。
4. **session 丢失 / config 不匹配 / 未知版本**：返回只读错误，不自动新建、不猜路径；需要分支时用 `--fork-session`。
5. resume 可跨 cwd，但 v1 应固定 workspace cwd，避免环境提示/相对路径漂移；session 文件位置由 `CLAUDE_CONFIG_DIR + session_id` 记录，不依赖 munged 目录名。

**pass/fail**：resume/cancel 机制 PASS；并发锁与硬杀树清空 **FAIL（需应用层补）**。

## 7. 结论汇总

> 下表是 v6（只读 + 每轮子进程）的实测记录，已被 §8 的 v7 契约取代；保留作为证据，不当作现行边界。

| # | 实验 | 结论 | 对 v1 的影响 | ADR-019 是否要改 |
|---|---|---|---|---|
| 1 | 只读权限 | `--permission-mode plan` 单独可被 PowerShell 写盘绕过；`--tools "Read,Grep,Glob"` 可封死 | 007 必须加 `--tools` 白名单；009 只渲染三个工具 | 要改：ADR-019 #1 补 `--tools` 白名单 |
| 2 | setting sources | `--setting-sources user` 排除项目 settings/hooks/MCP，也排除项目 CLAUDE.md；`user,project` 全加载；`--strict-mcp-config` 只挡 MCP | 007 固定 `--setting-sources user --strict-mcp-config`；009 明示项目指令不加载 | 已改：ADR-019 #2/#3 补 CLAUDE.md 行为与 strict 参数 |
| 3 | 私有目录 | `CLAUDE_CONFIG_DIR` 隔离 `~/.claude` 与 `~/.claude.json`；全局 MCP/plugins/skills/CLAUDE.md 不加载，私有 user CLAUDE.md/skills/settings 正常（§3 实测，本次未重复） | v1 可承诺 config-dir 级隔离；UI 必须说明全局扩展会消失 | 已改 #2/#3 |
| 4 | 认证 + 模型 | API_KEY→`x-api-key`；AUTH_TOKEN→`Bearer`；两者同时→双 header；settings env 覆盖进程 env；model/effort 优先级见 §4.4/§4.5 | 007/008 用 app 自有 config root；Profile 字段见 §4.7；401 需超时/取消 | 要改 #4/#5 |
| 5 | CLI wrapper | npm `.cmd`/`.ps1` → 原生 `claude.exe`；Node 直接 spawn 失败；`--help` 参数齐全；shim 不覆盖 env | 007 绝对路径 exe；能力探测；wrapper 告警 | 要改 #6 |
| 6 | 取消 + resume | session 在 `config/projects/<munged>/<id>.jsonl`；显式 resume 可跨 cwd；不同 config/缺失文件失败；并发 resume 无锁；interrupt 可中止请求；硬杀父进程会留 detached 孙进程 | per-session 锁；stream-json interrupt + Job Object；`--session-id`；固定 cwd | 要改 #6/#7 |

**002 完成条件**：六节都有结论；与 ADR-019 冲突的地方已修订；004/007/008/009 的 DoD 待落卡时引用本结论；不写产品代码。**六节 + §8 v7 修订已齐全；§1 的只读结论已被 v7 取代，权限/保护契约见 §8。**

## 8. v7 修订：Agent SDK 常驻与全局 AI 配置保护

**背景**：用户明确 v1 不需要只读；agent 要能改文件、跑命令，唯一不能动的是「别的地方的 AI 配置」。v6 的只读 plan、每轮 `claude -p`、全局 Node/Claude 安装同时作废。

### 8.1 运行时契约

- 每会话一个常驻 `ClaudeSDKClient`：`connect()` 起 CLI 子进程；`query()` 可多次；`receive_response()` 每轮读到 `ResultMessage`；`interrupt()` 停当前轮；`disconnect()` 关进程。
- `ClaudeAgentOptions`：`permission_mode="bypassPermissions"`、`cwd`、`env`、`cli_path`、`setting_sources=["user"]`、`strict_mcp_config=True`、`include_partial_messages=True`、`resume`/`fork_session`。
- 一个 client 一个 reader task + 锁；空闲 disconnect，下次 `resume`；活跃 client 限几个；停止先 `interrupt()`，超时 `taskkill /T /F`；Job Object kill-on-close 兜底。
- 跨 app 重启进程会死，`resume=session_id` 起新进程接上；不是「进程永不退」。

### 8.2 全局 AI 配置保护

- 保护对象：`~/.claude/**`、`~/.claude.json`、CC Switch DB、用户/系统 env、注册表/PATH；app 只写 `%LOCALAPPDATA%\patchbay\**`。
- 主防线：SDK `PreToolUse` hook。Write/Edit 看 `tool_input.file_path`，Bash 看 `tool_input.command`；命中保护路径/命令返回 `permissionDecision="deny"`；hook 崩溃 `on_failure="block"`。
- 第二层：生成的 `disallowed_tools` deny 规则。`Edit(//<abs>/.claude/**)` 这类绝对路径；`Edit(path)` 管所有写文件工具，`Write(path)` 不匹配任何调用。deny 规则在 `bypassPermissions` 下仍生效。
- 第三层：应用自身 PathPolicy；配置、日志、导入、恢复都不写这些路径。
- 边界：权限规则和 hook 不是安全边界；Bash 里跑脚本仍可绕过；原生 Windows 没有 Claude Code 的 OS sandbox。护栏只防误改，不承诺防恶意；测试用前后哈希验证。

### 8.3 安装与会话

- `claude-agent-sdk` 0.2.189 的 win_amd64 wheel 约 178MB，自带 Claude Code binary；`uv add claude-agent-sdk`，不要求全局 Node/Claude；版本锁 `uv.lock`。
- PyInstaller onedir + `--collect-all claude_agent_sdk` 或显式 `cli_path`；可选系统 CLI 只作覆盖/诊断。
- `history.db` 是 UI 真相；存 `cli_session_id`、`config_root`、`cwd`、`cli_version`、`profile_snapshot`、`guard_policy`；resume 失败只读，不偷偷新建。
- Cherry Studio 的普通聊天是无进程 API；编码搭档是把 CLI 放进系统终端。我们学它的安装/检测/模型映射/登录/工作目录/终端兜底，不学「终端当 UI」。

### 8.4 对 003 的验收要求

1. 同一 client 连续两轮对话，第二轮能引用第一轮内容。
2. `interrupt()` 后进程仍可继续，下一轮能正常返回。
3. 退出 app / 杀进程后，`resume=session_id` 能接上；config dir 不同则明确失败。
4. `~/.claude/settings.json`、`~/.claude.json`、CC Switch DB 在测试前后哈希不变；尝试让 agent 改它们时被拒绝。
5. 停止后进程树无残留；SDK binary 打包后可用。
## 9. 003：Agent SDK 常驻契约实测（已完成）

> 2026-11-30 起；每完成一条 DoD 追加一小节，结论以本节为准。

### 9.1 安装与启动（DoD #2）

**目的**：确认 `claude-agent-sdk==0.2.189` 能在不装全局 Node/Claude 的 Windows 上导入，并用自带 binary 启动 `ClaudeSDKClient`。

**命令**：

```powershell
uv run --with claude-agent-sdk==0.2.189 --python 3.12 python scripts/spikes/003_sdk_spike.py --mode launch
```

**环境**：`Windows-11-10.0.26200-SP0`，`AMD64`，Python `3.12.16`；SDK 只装在 uv 临时缓存，不在 `backend/.venv`，未改 `uv.lock`。

**证据**：

- SDK 版本 `0.2.189`；包路径 `C:\Users\31484\AppData\Local\uv\cache\archive-v0\F68nror2fNypAldV\Lib\site-packages\claude_agent_sdk`。
- bundled root：`...\claude_agent_sdk\_bundled`；binary：`...\_bundled\claude.exe`，存在，**403,083,424 bytes（约 384 MiB）**。
- `_bundled\claude.version` 与 `claude.exe --version` 都是 `2.1.332 (Claude Code)`，退出码 0。
- `ClaudeSDKClient.connect()` 返回 `connected: true`；`disconnect()` 返回 `disconnected: true`；config dir 为临时目录 `...\patchbay-003-cfg-...`。
- probe 结束后 `tasklist` 只剩一个 `claude.exe`（PID 9544），命令行指向 VS Code 扩展 `anthropic.claude-code-2.1.332-win32-x64`，创建时间 15:21:48，不是本次 probe；本 probe 的进程未残留。

**结论**：PASS。SDK 自带 binary 可启动，不需要全局 Node/Claude。**注意**：wheel 下载约 170MiB，但安装后的 `claude.exe` 约 403MB；011 的 onedir 体积不能按 170MB 估算。

**边界**：本次只 `connect()` / `disconnect()`，没有发 prompt，不消耗 token；`permission_mode="bypassPermissions"`、`setting_sources=["user"]`、`strict_mcp_config=True` 只是启动参数，实际工具/审批行为在 9.3 之后验证。

### 9.2 本地 mock 与「轮次」模型（9.3–9.8 的测试床）

**目的**：003 不选 provider，用确定性本地 Messages API mock 驱动 SDK，零 token、可复跑。

**做法**：`scripts/spikes/003_sdk_spike.py` 内置 `MockApi`（`ThreadingHTTPServer`）：`/v1/messages` 按 SSE 回 `message_start` → `content_block_start` → `content_block_delta` → `content_block_stop` → `message_delta` → `message_stop`；`/v1/messages/count_tokens` 回 `{"input_tokens": 1234}`。`ANTHROPIC_BASE_URL` 指向它，`ANTHROPIC_API_KEY=sk-ant-003-probe`，每次新建临时 `CLAUDE_CONFIG_DIR`。

**关键机制**：mock 一给 `end_turn` 文本，这一轮就结束。所以「一轮里连跑多个工具」不能靠一条脚本串起来——必须每个动作一次 `run_turn()`，脚本项 `{"tool": {...}}` 后跟 `{"text": "..."}`。第一版把 10 条动作串在一个 turn 里，只执行了第一个就收尾。

**证据**：请求都走 `/v1/messages?beta=true`；messages 数组逐轮增长；`include_partial_messages=True` 时每条 SSE 都变成 `StreamEvent`。

### 9.3 两轮对话上下文（DoD #3）

**命令**：`uv run --with claude-agent-sdk==0.2.189 --python 3.12 python scripts/spikes/003_sdk_spike.py --mode t3`

**证据**（同一个 `ClaudeSDKClient`，`connect()` 一次、`query()` 两次、不重连）：

- 第二轮请求里同时出现第一轮 prompt `ORANGE-4471`、第一轮 assistant 文本 `TURN1-ALPHA-003` 和本轮 prompt；两次请求的 messages 条数 2 → 4。
- `session_id` 全程 `e4cc2fba-fe4b-42ba-8dc9-07124abfac39` 不变。
- 每轮消息序列：`SystemMessage(init)` → `SystemMessage(status)` →(`StreamEvent`×n)→ `AssistantMessage` →(`StreamEvent`×n)→ `ResultMessage`；`ResultMessage` 为 subtype `success`、`num_turns` 1、`stop_reason` `end_turn`。

**结论**：PASS。常驻 client 满足「第二轮能引用第一轮内容」。

### 9.4 interrupt（DoD #4）

**做法**：mock `hold` 住 SSE 3 秒，`await client.interrupt()`。

**证据**：收到 `UserMessage` 文本 `[Request interrupted by user]`；本轮 `ResultMessage` = subtype `error_during_execution`、`is_error` true、`num_turns` 2、`result` null；CLI 子进程仍活（reader child 1 个，pid 912）；紧接的下一轮 `query()` 正常返回 `AFTER-INTERRUPT-OK`（`success`）；被中断的轮不进下一轮 history（下一请求只有 2 条 messages）。

**结论**：PASS。中断是轮级、不是会话级；007 收到 `error_during_execution` 要按「用户中断」渲染，不能当崩溃弹窗。

### 9.5 resume（DoD #5）

**做法**：t5a 起会话发 `ORANGE-9911` 后 `os._exit(0)`（不 disconnect）；t5b 用同 config dir + `resume=session_id` 接上。

**证据**：t5a `session_id` `13dce809-5c93-4a24-b6da-2ce4602a2fde`；t5b 接上，请求 4 条 messages 且含 `ORANGE-9911`，`session_id` 不变；t5b 换新 config dir → `connect()` 抛

```text
ResultError: Claude Code returned an error result: No conversation found with session ID: 13dce809-5c93-4a24-b6da-2ce4602a2fde (exit code: 1)
```

（stderr 同文本）。

**结论**：PASS。**对 007 关键**：resume 失败在 `connect()` 阶段抛，不在 query 阶段；UI 要显示「会话文件丢失 / 配置目录不匹配」，绝不偷偷新建会话顶替。

### 9.6 bypassPermissions 与 PreToolUse 护栏（DoD #6）

**命令**：`--mode t6`（guard hook 拦 `~/.claude/**` 与含 `.claude` 的 Bash）。

**证据**：

- `permission_mode="bypassPermissions"` 下 Write（`allowed.txt` 落盘）、Bash（`allowed-bash.txt` 落盘）、Edit（内容变 `003-edited`）全部成功——全功能不依赖审批 UI。
- PreToolUse hook 对 `~/.claude/003-guard-probe.txt` 的 Write 返回 deny，模型侧看到 `<tool_use_error>PreToolUse:Write hook error: 003 guard: global AI config is protected</tool_use_error>`。
- 含 `.claude` 的 Bash 同样 deny：`PreToolUse:Bash hook error: 003 guard: bash touches global AI config`。
- hook 入参：`{"tool_name": "Write", "tool_input": {"file_path": ..., "content": ...}}`；Edit 带 `old_string` / `new_string` / `replace_all=false`。
- 前后哈希不变：`~/.claude/settings.json` sha256 `86892c58d500d1d701a65f339b3dfad20ee5d2290f84b544890959771dddc1a5`，`~/.claude.json` `e7c5c58622826df219e90312430025613df8f3ef203d1405f1cac6636282945b`；探针文件未生成。

**结论**：PASS。hook 是有效的防误改层；仍不是安全边界（见 9.9 #5）。

### 9.7 disallowed_tools 规则匹配（DoD #7，推翻 §8.2 的写法）

矩阵（guard 目录 `C:/Users/31484/AppData/Local/Temp/patchbay-003-t7work-*/guard`，每格独立一条规则、一次新 client）：

| deny 规则 | Write 结果 | Edit 结果 |
|---|---|---|
| 无 | 成功（`written`） | — |
| `Edit(C:/.../guard/**)` | **被拒** | **被拒** |
| `Write(C:/.../guard/**)` | 成功 | 成功 |
| `Edit(//C:/.../guard/**)`（双斜杠） | 成功 | — |
| `Edit(guard/**)`（相对 cwd） | **被拒** | — |

被拒文本：`<tool_use_error>File is in a directory that is denied by your permission settings.</tool_use_error>`

**结论**：PASS，但 §8.2 写的 `Edit(//<abs>/.claude/**)` 在本机**不生效**——`//` 开头的前缀不匹配。正确写法是 `Edit(C:/Users/<user>/.claude/**)`（盘符 + 正斜杠）或相对路径。`Edit(path)` 确实覆盖全部写文件工具，`Write(path)` 不匹配任何调用（与 §8.2 一致）。007 生成规则用 `Edit(<盘符>:/.../**)`，且必须跑一遍真实 deny 再上，不能只信文档。

### 9.8 进程树、停止与打包预检（DoD #8）

**进程树**（`--mode t8`，psutil + `taskkill`）：

- 正常生命周期：`connect()` 后只有 1 个 `claude.exe`（`...\_bundled\claude.exe --output-format stream-json --verbose -`），无子进程；`disconnect()` 后 survivors = 0。
- agent 派生的分离进程：让 agent 用 Bash 跑 `powershell -NoProfile -Command "Start-Process -WindowStyle Hidden -FilePath ping -ArgumentList '-n','120','127.0.0.1'"`，得到 detached `ping.exe`。`disconnect()` 之后 ping **仍活**（survivors = 1）。
- `taskkill /PID <claude_pid> /T /F` 之后 ping **仍活**（`/T` 只杀进程树，`Start-Process` 已把 ping 摘出树）。

**结论**：disconnect 与 `taskkill /T` 都回收不了 agent 派生的分离进程。ADR-020 #4 的「Job Object kill-on-close 兜底」必须升格为硬要求：spawn CLI 时就把它放进带 `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` 的 Job Object，否则停止后必然残留。

**PyInstaller onedir 预检**：

- `uv run --with pyinstaller --with claude-agent-sdk==0.2.189 --python 3.12 pyinstaller --noconfirm --onedir --collect-all claude_agent_sdk main.py`（`main.py` 只 `import claude_agent_sdk`、打印 bundled cli 路径、跑 `claude.exe --version`）。
- 构建成功；`dist/main/_internal/claude_agent_sdk/_bundled/claude.exe` 存在，**403,083,424 bytes**，与原包同大小；frozen 下 `claude.exe --version` 退出码 0 → `2.1.332 (Claude Code)`；`dist/main` 合计约 **429 MB**。
- `--collect-all claude_agent_sdk` 能自动带上 binary，不需要手写 `cli_path` 回退；011 按 429MB+ 估体积。

**cli_path 边界**（`--mode t2b`）：

- 把 binary 复制到 `...\Temp\patchbay-003-t2b-*\中文 目录 003\claude agent 客户端.exe`（中文 + 空格）并用 `cli_path` 指向它 → 一轮对话成功（`ODD-PATH-OK`），路径不限制 ASCII。
- `cli_path` 指不存在的文件 → `CLINotFoundError: Claude Code not found at: <path>`，错误文本自带路径，可直接展示给用户。

### 9.9 小结（对 004 / 007 / 011 的约束）

1. 常驻 client 全部跑通：两轮上下文、中断、resume、全功能 Write/Edit/Bash，v7 契约可按原设计实现。
2. 中断是轮级（`error_during_execution`），会话不死，下一轮可复用。
3. resume 失败在 `connect()` 抛；按「会话损坏」处理，不自动新建。
4. deny 规则写 `Edit(<盘符>:/.../**)`；`//` 前缀不生效；规则必须有实测。
5. PreToolUse hook 有效（实测哈希不变），但只是护栏，不是安全边界。
6. **停止必须靠 Job Object**：disconnect / `taskkill /T /F` 都回收不了 agent 派生的分离进程。
7. onedir 包约 429 MB；`--collect-all claude_agent_sdk` 够用，不必手工塞 binary。

**本次未覆盖**（留给 007/009 的运行时测试）：resume 时 cwd 变化、并发 resume 同一 session、`interrupt()` 落在工具执行中（这里只测了流式输出中被中断）、`file_path` 为 `~` / 符号链接 / 大小写差异时的保护判定。
