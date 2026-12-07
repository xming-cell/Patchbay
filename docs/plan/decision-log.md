# 决策日志

一条决策一条 ADR。只记**为什么**，不记怎么做（怎么做在代码和 `plan.md` 里）。
改主意不删旧条目，在条目末尾加「（已推翻 → ADR-NNN）」。
v5 重写日期：2026-11-29。ADR-014 起是配置隔离与前端 IA；ADR-016/017 是工具 / 多 Profile / 历史继续；ADR-005/006/014/015 已按新决策补注。

## 已拍板、别再问（快速索引）
> 每条一句话结论 + ADR 入口；理由、代价和已否决方案在正文各 ADR 里。`PROGRESS.md` 不重复这些内容。
> 索引是给「查旧账」用的：读完这 32 行仍不够，再去读对应 ADR 全文。
> 新增 ADR 时：标题写成结论句，并在这里补一行（一句话 + ADR 号）。
- uv + pnpm 管两套依赖，各自锁文件（ADR-001）。
- v1 纳入对话工作台，先 spike 真跑 CLI 再定契约（ADR-002）。
- 代码即设计稿，不引设计工具、不引组件库，自建 3 个基础组件（ADR-003）。
- 总计划叫 `plan.md`，上限 200 行；前端三产物放 `frontend-plan.md`（ADR-004）。
- 做独立 app「本机开发环境驾驶舱」，不 fork CC Switch，只依赖 CLI + 工具原生配置（ADR-005）。
- 不写工具原生配置，Provider 只注入子进程（ADR-006）。
- 对话走 Claude Code CLI 的 stream-json，不做 API chat（ADR-007）。
- v1 用全局 Node + 全局 Claude Code，不做私有 runtime（ADR-008，已被 ADR-022 修订）。
- 只接 Anthropic 兼容端点，先不做通用转换（ADR-009）。
- 环境变量 UI 只读，改值交给系统原生对话框（ADR-010）。
- v1 范围 10 卡 / 约 12.5 人日（ADR-011）。
- 后端 `ModuleSpec` / 前端 `ModuleDef` 作扩展点，模块只注册路由、命令、导航和状态（ADR-012）。
- 5 分钟演示剧本是 v1 验收标准，不是「功能列表全勾」（ADR-013）。
- 配置三层隔离：全局只读、app 自有、子进程私有（ADR-014）。
- 前端 IA：左导航 + AI 工作台，历史放右上角（ADR-015）。
- 工具 / 配置分层 Tool → Profile → Model，CC Switch 多配置不压平（ADR-016）。
- 历史写自有目录，v1 支持继续对话但不读全局历史（ADR-017）。
- 配置所有权四分：读 / 导入 / 启用 / 写全局是四个独立动作（ADR-018）。
- v1 运行时边界：只读、user-only、Token-only（ADR-019）。
- v7 运行时：全功能文件访问、SDK 常驻、只保护全局 AI 配置（ADR-020）。
- 本地 API 只绑本机、每次启动换 token、单实例单端口（ADR-021）。
- SDK 进正式依赖，用 SDK 自带的 `claude.exe`，不要求全局 Node / Claude（ADR-022）。
- Provider 不绑定厂商；首跑只读识别本机已有配置；示例默认 DeepSeek（ADR-023）。
- SDK 升级：锁版本、触发式升级、黄金探测、只回滚不修补（ADR-024）。
- 会话子进程只继承环境白名单；成本只透出不设本地阈值（ADR-025）。
- 会话服务：SSE 单轮流、协作式中断、resume、容量 3、无 turn 超时、turn_end 收尾（ADR-026）。
- 009 Chat UI：工作区点选、逐会话覆盖、Markdown、仅空失败重试、009 不落盘（ADR-027）。
- chat session id 是唯一路由键；turn_end 之后断流不算放弃（ADR-028，修订 026）。
- 010 历史：归档优先、只追加、恢复用快照（ADR-029，修订 017）。
- v1 交付便携 zip：不签名、不自动更新、数据目录不变；首跑向导另开 012（ADR-030）。
- 端口 / 环境变量 / 全局包都覆盖 WSL 发行版，行带来源（ADR-031）。
- 端口详情用右侧抽屉、风险三色按进程身份判定、只允许结束当前用户进程（ADR-032）。
## ADR-001 为什么用 uv + pnpm
- 背景：后端与前端各有一套工具链，需要可复现的锁文件与 CI 缓存。
- 决定：后端用 uv 管理 Python 3.12 依赖，前端用 pnpm 管理 Node 依赖。
- 代价：本地需安装 uv 与 pnpm；CI 需维护两套缓存配置。

## ADR-002 v1 纳入对话工作台（原计划不做）
- 背景：上一版把它列为 P2 且做砸了；`plan.md` 初稿的 D-1 默认值是「不做」。
- 决定：纳入 v1，明确「先 spike 真跑 CLI 再定契约」。
- 理由：这是用户明确要求做的功能；且它与环境面板共用同一套本机探测能力，拆开做等于返工。
- 代价：旧版总工期从约 10.5 人日涨到约 18 人日；风险集中在「接别人的 CLI」。
- （已调整 → ADR-005、ADR-011：v1 仍做对话，但不再是 6 张卡，也不再把配置管理作为主线。）

## ADR-003 前端不做设计工具，代码即设计稿
- 背景：上一版在 Penpot 画稿导 PNG，稿与代码是两套产物，最后一次翻译后走形。
- 已否决的方案：设计工具导出前端代码。理由：导出的是单屏像素还原、类名自动生成、无复用无响应式，
  只适合一次性静态页，不适合有状态的 app。
- 决定：IA → 线框 → tokens → 组件，四步都有文件产物，全部落在 `docs/plan/frontend-plan.md`。
  不引组件库，自建 3 个基础组件。
- 代价：视觉上限等于自己的审美；靠 tokens + 参照物 + 截图复盘来兜底，不靠设计灵感。

## ADR-004 总计划改名为 plan.md
- 背景：`test-plan.md` 这个名字与内容不符（内容是路线图，不是测试计划），且与「验收怎么测」混淆。
- 决定：改名 `docs/plan/plan.md`，上限 200 行；前端三个前置产物单独放 `frontend-plan.md`。
- 代价：旧引用需同步（已改 AGENTS.md、PROGRESS.md、001 的 log.md）。

## ADR-005 产品改为「本机开发环境驾驶舱」，不 fork CC Switch
- 背景：原主线是「AI CLI 配置管理器 + 对话」。复核 CC Switch v4.0.42 后确认它已经做了字段级安全写入、
  原子写、自动备份、Session Manager、MCP / Skills / 用量 / 会话等；再抄一遍配置层没有差异化，也不是用户想学的部分。
- 已否决的方案：
  1. fork CC Switch（Tauri 2 + Rust + React）加聊天页——要跟上游同步、维护整个桌面应用，学习目标变成 Rust/React；
  2. 读 `~/.cc-switch/cc-switch.db` 或内部 API 做插件——没有稳定插件 API，schema 会变，耦合脆弱。
- 决定：做独立 app，接口只依赖「CLI + 工具原生配置文件」，不依赖 CC Switch 的代码或数据库；
  产品定位改为「本机开发环境驾驶舱」：工具链、Provider 接入、环境变量、进程/端口/全局包、命令面板、对话。
- 理由：用户真正想要的是「看清本机环境 + 直接跑起来」，不是再做一个 CC Switch；竞品强不妨碍它作为练手项目。
- 代价：原 F-01～F-14、19 卡全部作废；v1 范围重切；进程/端口/包/命令面板推到 v1.1。
- （已调整 → ADR-014：CC Switch 仅作可选只读导入；→ ADR-016：多份配置作为 Profile 导入，不压平。）

## ADR-006 不写工具原生配置，Provider 只注入子进程
- 背景：写 `~/.claude/settings.json` / `~/.codex/config.toml` 需要 diff、备份、原子写、回滚、冲突检测；
  CC Switch 已经做过，且 Codex 0.149 的凭据继承变更证明配置格式会随 CLI 版本漂移。
- 决定：v1 不写任何工具原生配置。用户在 app 里选 Provider，启动 Claude Code 子进程时注入
  `ANTHROPIC_BASE_URL` / `ANTHROPIC_AUTH_TOKEN`（或 `ANTHROPIC_API_KEY`）/ `ANTHROPIC_MODEL`；
  app 自己的 `config.yaml` 只存 Provider Registry 和本机设置。
- 理由：这是「只影响本次对话」的最小侵入方式；不需要写配置的权限，也不会弄坏用户原有环境。
- 代价：app 外启动的终端不会使用这个 Provider；没有「一键切换全局配置」；Provider 选择只对 app 内对话生效。
- （已补充 → ADR-014：读取全局配置作为默认，但子进程隔离；仍不写原生配置；存储格式用 config.json，不是 config.yaml。→ ADR-016：Provider 概念拆成 Tool + Profile。）

## ADR-007 CLI 对话优先，不做 API chat
- 背景：用户明确要 VS Code 里 Claude Code 插件式的体验；API chat 要自己重写 agent loop、工具调用、
  权限、diff、会话管理，等于把 CLI 再做一遍。
- 决定：聊天走 Claude Code CLI 的 `-p --output-format stream-json --verbose`；exe 只打包 UI，
  不打包 Claude Code 的安装、登录、账号。v1 先只读 `plan` 模式；v1.1 用 Agent SDK 的 `can_use_tool`
  做逐次允许/拒绝。
- 理由：agent 能力由 CLI 提供，app 专注「接入、展示、控制、记录」；这也是最容易做出 demo 的路径。
- 代价：朋友仍需安装 Claude Code；纯 CLI `-p` 的权限只能选 mode，做不到逐次审批；Windows 上要处理
  `.cmd` shim、进程树、UTF-8、SmartScreen。

## ADR-008 全局 Node + 全局 Claude Code，不做私有 runtime
- 背景：用户的机器已有全局 Node；产品定位是「看清本机环境」，私有 runtime 反而把环境藏起来；
  便携 Node + 本地 npm 安装会增加打包、升级、许可和路径维护成本。
- 决定：v1 使用全局 Node 与全局 Claude Code；安装器只负责检测、提示、调用 `winget`/MSI 和
  `npm install -g @anthropic-ai/claude-code`；不做内置 Node、不做私有 runtime。
- 理由：与「驾驶舱」定位一致；朋友装完后，其他终端也能用同一个 Node/Claude；卸载简单。
- 代价：需要 UAC/管理员；全局 Node 版本冲突和 PATH 污染要由 app 展示和文档兜底；不能保证隔离。
- 状态：**已被 ADR-022 修订**——v7 起用 SDK 自带的 `claude.exe`，不要求全局 Node / 全局 Claude；本条的「全局安装」只保留为可选覆盖与诊断项。

## ADR-009 国产模型只接 Anthropic 兼容端点，先不做通用转换
- 背景：朋友没有 Claude 账号；国产模型更现实。Claude Code 说 Anthropic Messages API；
  部分国产厂商提供原生 Anthropic 兼容端点，另一些只有 OpenAI 兼容。
- 决定：v1 只支持原生 Anthropic 兼容的 Provider；Provider Registry 记录
  `base_url / model / auth_style / key_ref / docs_url`；Doctor 测对话、流式、tool use、长上下文。
  OpenAI-only 的厂商先不做通用代理；需要时 v1.1 接 LiteLLM 或 claude-code-router。
- 理由：通用转换层会引入新的失败面（协议差异、tool call、流式、错误格式），不适合第一版。
- 代价：可选厂商变少；仍需要厂商 API key；「不用 Claude 账号」不等于「不用账号」；tool use 可能失败，
  失败时只能降级为只读聊天。

## ADR-010 环境变量 UI 只读，修改交给 Windows 原生对话框
- 背景：用户想要「查看环境变量，顺便删除」。但环境变量没有回收站；删错 `PATH` / `SystemRoot`
  会让 Node、npm、Claude 甚至 Windows 工具找不到；`setx` 有 1024 字符截断；已打开的进程不会更新；
  系统变量还要 UAC。
- 决定：v1 只做只读列表 + 搜索 + PATH chips + 密钥打码 + 复制/导出；提供
  「打开 Windows 环境变量」按钮（`rundll32.exe sysdm.cpl,EditEnvironmentVariables`）和教程；
  app 不写注册表、不提供删除按钮。PATH 条目清理也放到 v1.1 再评估。
- 理由：把「看清」和「修改」分开，责任边界清楚；与用户对杀进程「危险操作先给文档」的原则一致。
- 代价：用户要跳到系统对话框操作；app 不能校验、不能撤销；教程必须写清备份和生效范围。

## ADR-011 范围重切：v1 10 卡 / 约 12.5 人日
- 背景：旧计划 19 卡 / 18.25 人日是按「配置管理器 + 对话」估的；新定位和只读策略改变了工作量。
- 决定：v1 只做 F-01～F-10：CLI/Provider spike、工具链检测与安装、Provider Registry + Doctor、
  环境变量只读、模块壳、CLI chat 后端/前端、L3 历史、exe + Setup + 手动 E2E。
  进程/端口/全局包/命令面板/工具配置只读/编辑审批放 v1.1；更多 provider 放 v1.2。
- 理由：先把「朋友能装、能测、能聊」这条主链路打通；环境驾驶舱的其余模块用同一套 Module 机制增量加。
- 代价：v1 不包含用户最初提的进程/端口/全局包/命令面板；这些要在 v1.1 补，不能假装 v1 已覆盖。

## ADR-012 模块注册表 + CommandSpec 作为扩展点
- 背景：用户明确「可扩展性是最重要的」；后续要加进程、端口、包、命令、更多 provider。
- 决定：后端 `ModuleSpec` / `Module`，前端 `ModuleDef`；功能模块只注册路由、命令、导航和状态；
  `CommandSpec` 用白名单 argv + `danger(safe|caution|danger)`，不接受任意 shell 字符串。
- 理由：加模块不改核心；危险等级在注册表里显式声明，UI 和文档可以统一处理。
- 代价：要先定接口，v1 只能用 3～4 个模块验证；接口设计错了会返工。

## ADR-013 演示优先：5 分钟剧本是 v1 的验收标准
- 背景：用户担心「别人没法用，我就白做了」；朋友不是开发者，不会看文档自己配环境。
- 决定：v1 的最终验收不是「功能列表全勾」，而是朋友按 `docs/guides/demo.md` 在 5 分钟内完成：
  双击 setup → Doctor 绿灯 → 选示例仓库 → 发一句话 → 看到流式/tool cards → 停止 → 重开能看到历史。
- 理由：这个剧本同时覆盖安装、Provider、Doctor、CLI 进程、流式、L3 历史，是最小可演示闭环。
- 代价：安装器和打包必须进 v1；不能只交一个开发模式能跑的仓库；需要两台机器手动验收。

## ADR-014 配置隔离：全局只读、app 自有、子进程私有

- 背景：用户要求把终端 / 其他工具的 Claude Code 配置与 Patchbay 使用的配置分开，避免 app 写配置污染别处；
  同时保留「本地默认读取」和「CC Switch 导入」。本机三套来源已经在打架：~/.claude/settings.json、
  ~/.claude.json、CC Switch 的 cc-switch.db 与 OS env 各有一份 provider / model / effort；直接读一个字段
  会静默覆盖另一份。
- 决定：
  1. 全局只读：~/.claude/settings.json、~/.claude.json、CC Switch DB 和 OS env 只读，不写、不删、不 setx。
  2. app 自有：只写 %LOCALAPPDATA%\patchbay\config.json；密钥进 Windows Credential Manager / DPAPI，
     配置和日志只存 key_ref，不存明文。
  3. 子进程私有：启动 Claude Code 时设 CLAUDE_CONFIG_DIR=%LOCALAPPDATA%\patchbay\claude；
     环境变量走白名单，不继承终端的 ANTHROPIC_*；注入 ANTHROPIC_BASE_URL、ANTHROPIC_AUTH_TOKEN
     （或 ANTHROPIC_API_KEY）、ANTHROPIC_MODEL、CLAUDE_CODE_EFFORT_LEVEL；加 --setting-sources user；
     每会话用 --settings 指向 %LOCALAPPDATA%\patchbay\sessions\<id>\settings.json；需要时再加
     --strict-mcp-config + --mcp-config。全局文件不动。
  4. CC Switch 导入：只读、可选、手动刷新；不做运行时依赖，不写回；schema 漂移时以手动添加保底。
  5. 本机默认：settings.json 的值只作为默认 / 兜底；app store 保存后优先；提供「重新读取本机配置」。
  6. 来源可见：每个生效字段在配置抽屉里显示 source（本机 / CC Switch / 自有 / 会话覆盖 / 默认）；
     冲突不静默合并，显示两边值和本次采用值。
- 理由：读可以广，写必须窄。只读 + 自有 store + 子进程私有环境，既保留「本机默认」和 CC Switch 导入，
  又不会和 CC Switch 抢 settings.json，也不会改掉用户所有终端的配置。
- 代价 / 待验证：
  - ~/.claude.json 是独立的 9130 bytes 全局文件，CLAUDE_CONFIG_DIR 是否把它带走需要 spike；
    不带走时，v1 只保证 settings.json 与子进程 env 的隔离。
  - OAuth 私有目录没有可复制凭据；v1 以 token / API key 为主，OAuth 用私有登录或复制凭据。
  - plugins / skills 不会自动跟着私有目录走；只复制白名单，不整目录复制。
  - CC Switch 内部 schema 会漂移；导入失败时不让用户卡死，手动添加始终可用。
  - 用户不能「一键切换所有终端」；这是有意的边界，换来不污染。
- 状态：accepted；补充 ADR-005（CC Switch 仅可选只读导入）、ADR-006（读全局默认，但子进程隔离，仍不写原生配置）与 ADR-017（历史目录独立，不读全局会话；多 Profile 见 ADR-016）。

## ADR-015 前端 IA v4：左导航 + AI 工作台，历史放右上角

- 背景：用户否定了「顶部导航 + 总览 + 模型页」的驾驶舱首屏，要求：左侧导航；删总览；「模型」改名「AI」；
  模型列表和 CC Switch 对齐；配置直接读 CC Switch；右侧对话；输入框下方放文件 / 模型 / 模型强度；
  右上角放查看配置 / 新建对话 / 历史。历史明确不放左导航，放右上角，为后续功能留位。
- 决定：
  1. 左导航 56px 图标 rail，可展开 200px；一级只有 AI 和环境变量，设置放底部；不再有总览页。
  2. 路由：/ 重定向 /ai；/ai 三栏（rail / 服务商 280px / 对话）；/env；/history 从右上角进入；
     /styleguide 开发自检；/system 留 v1.1。删除独立 /providers，Provider 管理收进 AI 页。
  3. 右上角固定三个动作：查看配置（抽屉）、新建对话（主按钮）、历史（进 /history）。历史不占左导航，
     后续搜索 / 导出 / 对比 / 继续对话都从这里长。
  4. 命名：一级叫 AI；紧邻对话的列叫「服务商」；输入框下拉才叫「模型」；强度叫「推理强度」。
  5. 输入区：@文件只插入 @相对路径，不做上传、不复制文件；模型切换写会话覆盖；强度显示生效值 + 来源。
  6. 配置抽屉显示 source map 和冲突；首跑状态（CLI / provider / 配置无效）必须有下一步，不能空白聊天。
  7. tokens 继续用 frontend-plan.md 第三章；新增 rail / provider / topbar / composer 布局变量；
     px 与 hex 只允许在 tokens.css。
- 理由：对话是主任务，总览只是入口；服务商不是模型，分开命名才不会把 Provider 和 model 混为一谈；
  历史是上下文动作，放右上角既不抢一级导航，又给后续功能留空间。
- 代价：
  - AI 页承载服务商、配置、首跑、历史入口，组件和状态比四页驾驶舱更密；窄屏要收成下拉 / 抽屉。
  - 删总览后，工具链和 Doctor 必须塞进首跑横幅与服务商详情，信息密度更高。
  - /history 是独立路由但入口在右上角，导航高亮要单独处理。
  - 这不是最终视觉；tokens 和线框先落地，截图复盘后再调。
- 状态：accepted，已由 ADR-016 / ADR-017 调整：服务商列改工具；配置为多 Profile；历史可继续，且只读 app 自有目录。落地卡 004、006、009、010。
## ADR-016 工具 / 配置分层：Tool → Profile → Model，CC Switch 多配置不压平

- 背景：用户确认 v1 只做 Claude Code，Codex 等后续再加，可扩展性优先；同时 CC Switch 可以存多份
  `app_type='claude'` 配置。v4 的「服务商」一列只有一个 Provider，导入多份配置会被压成一份，用户无法
  在端点之间切，历史和会话也无法还原当时用的是哪一份。
- 决定：
  1. 一级列表改叫 **工具**（Tool），只显示代码里已实现的 adapter；v1 只有 Claude Code，Codex /
     DeepSeek Harness 等 adapter 写完再出现，不摆「敬请期待」空壳，也不做搜索 / 添加按钮。
  2. 工具下面允许 **多份 Profile（配置）**：name、base_url、auth_ref、default_model、default_effort、
     extra_env、source、source_id、is_default。UI 叫「配置」，不叫「服务商」；模型只是 Profile 的一个字段。
  3. `[配置]` 管理 Profile 列表、默认配置、测试、编辑、删除、手动添加、CC Switch 多选导入；工具行只显示
     logo + 名称 + 选中态，不显示配置状态；未测试 / 失败 / 异常只在 `[配置]` 显示。
  4. 新对话默认用默认 Profile；输入区的模型下拉按 Profile 分组（`DeepSeek 官方 · v4.1`），选中即选定
     「配置 + 模型」。首条消息发出后锁定 Profile / 模型 / 强度；要换就新建对话。
  5. 会话落盘时保存 `profile_id` + `profile_snapshot`（base_url、model、effort、名称），不保存 token；
     历史继续用快照，不跟当前默认走；原 Profile 被删 / token 失效时只读，不偷偷换配置。
  6. CC Switch 导入只读：按工具过滤 `app_type`，预览多选，按 provider id 做 `source_id` 去重；token 进
     Windows Credential Manager；不写回 CC Switch，不自动覆盖用户改过的字段。
- 理由：CC Switch 的多份配置是用户资产，不能导入时丢信息；Tool → Profile 两层也让 Codex 以后只加一个
  ToolAdapter + 自己的 Profile 列表，不改对话 / 历史 / 配置页的主结构。
- 代价：
  - 数据模型多一层，004 / 007 / 009 的验收都要改；配置页从「单表单」变成列表 + 编辑。
  - 会话中途换配置会有 session 兼容问题；v1 选择「首条消息后锁定」，以后再用 `--fork-session` 做分支。
  - 多份 Profile 的 token 管理、导入去重、默认选择都需要测试。
- 状态：accepted；落地卡 004（Tool / Profile Registry）、006（工具列）、009（配置 / 模型选择）、010（历史快照）。

## ADR-017 历史自有目录 + v1 继续对话，不读全局历史

- 背景：用户要求历史对话不读取别的地方的对话，而是在另一个目录单开这个软件自己的历史，软件只读这个
  目录；同时尽量不污染全局。另一个需求是「继续输入」必须在 v1 实现，不能只做只读回放。
- 决定：
  1. 数据根：`%LOCALAPPDATA%\patchbay`；历史 `history\history.db`（SQLite，索引 + 消息）；CLI 私有
     `claude\`（`CLAUDE_CONFIG_DIR`）；每会话 `sessions\<id>\settings.json`；日志 `logs\`。
     支持 `PATCHBAY_DATA_DIR` 覆盖根目录，便于测试 / 便携。
  2. 读：历史列表 / 搜索 / 回放只查 app 自有 `history.db`；resume 只读同一根下的私有 `claude\`。
     不扫描 `~/.claude/projects`、`~/.claude/history.jsonl`、`~/.claude.json` 或 CC Switch 的会话。
  3. 写：运行时只写 `%LOCALAPPDATA%\patchbay\**`；不写 `~/.claude`、`~/.claude.json`、CC Switch DB、
     注册表、PATH、用户 / 系统环境变量。`~/.claude/settings.json` 只读作默认值，读完生成 app 私有配置。
  4. 每条 Conversation 存 `tool_id / profile_id / profile_snapshot / cwd / cli_session_id / status`；
     `history.db` 是 UI 的真相，CLI session 文件只负责模型上下文。
  5. v1 实现继续：每轮从 stream-json `system/init` 捕获 `session_id`；继续时用同 cwd、同工具、原 Profile
     起新进程：`claude -p --resume <id> --output-format stream-json ...`，只发新输入，不重复灌历史。
  6. per-session 锁；运行中禁用继续；崩溃后 stale lock 检测；session 文件丢失 / 损坏 / CLI 版本不兼容时
     标记「只能查看」，不偷偷新建 session。配置变更后的分支以后用 `--fork-session`。
  7. 不做全局历史导入；以后最多做显式「选择文件导入」，默认关闭，不自动扫描。
- 理由：历史变成 app 自己的数据，才不受用户是否用 Claude Code、全局配置是否变化影响；也能保证「继续」
  用的是当时那份配置和模型，不会把别的工具的会话混进来。
- 代价 / 待验证：
  - `CLAUDE_CONFIG_DIR` 是否连 `~/.claude.json` 一起隔离，需要 002 用 mtime / hash 实测；不隔离时要用
    子进程私有 `HOME` 或明确接受残留，不能口头承诺「零污染」。
  - `-p --resume` 实际行为、session 文件位置、`--setting-sources user` 是否挡住项目配置，都要 spike。
  - OAuth 私有目录没有现成凭据；v1 token / API key 优先，OAuth 要私有登录或复制凭据。
  - SQLite 需要 `user_version` 迁移、启动备份、损坏时只读提示；删除会话要同时删 app 记录和私有 session 文件。
- 状态：accepted；落地卡 002（隔离 + resume spike）、004（Profile）、007 / 008（session_id / resume）、
  009（Chat UI）、010（历史 + 继续）。

## ADR-018 配置所有权：读 / 导入 / 启用 / 写全局是四个动作

- 背景：用户问「已经读取了本地配置，是不是就不能继续导入或新建配置；能否让软件写自己的配置，
  在软件内启用，而不写全局」。v4 / v5 文档里「默认读取」「导入」「启用」「写 settings.json」容易被读成
  同一条链路；本机三套来源（`~/.claude/settings.json`、`~/.claude.json`、CC Switch DB / OS env）已经打架，
  必须把「谁是输入、谁是真相、谁被改」写死。
- 决定：
  1. 读（read）：`~/.claude/settings.json`、`~/.claude.json`、CC Switch DB / settings、OS env 全部只读；
     读到的值只是「候选 / 默认 / 来源证据」，不等于已启用，也不自动写入 app store。
  2. 导入（import）：用户选中的本机配置或 CC Switch provider 复制成 app 内 Profile 快照
     （name、base_url、auth_ref、default_model、default_effort、extra_env、source、source_id）；
     token 只进 Credential Manager；导入是单向快照，不建立 live link，不自动同步；重复导入按 source_id
     去重，由用户确认覆盖。
  3. 启用（enable）：只决定「新对话用哪份 Profile」，不改任何全局文件；已有对话继续用创建时的
     `profile_snapshot`，不跟当前默认走。v1 的文案统一叫「用于新对话 / 设为默认」。
  4. 写全局（write global）：v1 明确不做；不写 `settings.json`、`.claude.json`、`cc-switch.db`、注册表、
     PATH、User / Machine env；不调用 `setx`。终端里直接运行 `claude` 的行为不受 Patchbay 影响。
  5. 子进程契约：`CLAUDE_CONFIG_DIR=%LOCALAPPDATA%\patchbay\claude`；env 白名单；不继承终端
     `ANTHROPIC_*`；按 Profile 注入 `ANTHROPIC_BASE_URL`、`ANTHROPIC_AUTH_TOKEN` /
     `ANTHROPIC_API_KEY`、`ANTHROPIC_MODEL`、`CLAUDE_CODE_EFFORT_LEVEL`；`--setting-sources user`；
     每会话 `--settings %LOCALAPPDATA%\patchbay\sessions\<id>\settings.json`；token 不进 argv / settings 文件。
  6. 真相层级：已有会话用 `profile_snapshot`；新对话用用户选中的 Profile；没有选中时用 app 默认
     Profile；没有默认时才用本机 settings.json 作为「本机」候选（只读）并提示保存；本机候选不自动落成
     Profile，也不静默覆盖已有 Profile。配置抽屉必须显示每个字段的 source 和冲突。
  7. CC Switch 只读：按 `app_type` 过滤，预览多选，`source_id` 去重；不写回；schema 迁移 / 读取失败时
     手动添加保底；不把 CC Switch 当运行时依赖。
  8. 命名：产品名统一 **Patchbay**（原 CC Hub）；数据根 `%LOCALAPPDATA%\patchbay`；环境变量
     `PATCHBAY_DATA_DIR`；仓库尚无发布版，不做 `cc-hub` 兼容迁移；GitHub 仓库已叫 patchbay，不在本次改。
- 理由：把「读」与「写」解耦，才能同时保留本机默认读取和 CC Switch 导入，又不和 CC Switch 抢
  settings.json；把「启用」限定在子进程，用户 terminal 的 Claude Code 不会被悄悄改掉；Profile 快照让
  历史继续可复现。
- 代价 / 待验证：
  - 用户不能从 Patchbay 一键改所有终端的配置；这是有意的边界。
  - 本机配置变化不会自动进入 app；需要显式「重新读取本机配置」，并显示差异。
  - `--setting-sources user` 是否排除项目 `.claude/settings.json` / 项目 hooks；`--settings` 与全局
    user settings 的合并优先级；`CLAUDE_CONFIG_DIR` 是否隔离 `~/.claude.json`；OAuth 私有目录凭据；
    都进 002 spike。
  - 私有 config dir 会丢全局 MCP / plugins / skills / 用户 CLAUDE.md；v1 只复制白名单，不整目录复制；
    是否允许用户显式继承要另拍板。
- 状态：accepted；落地卡 002、004、006、007、008、009、010；补充 ADR-014（读全局默认、子进程隔离）、
  ADR-016（Profile 分层）、ADR-017（历史快照 / resume）。

## ADR-019 v1 运行时边界：只读、user-only、Token-only

- 背景：v1 同时想做只读 plan、Doctor tool use、可编辑审批、OAuth/订阅、项目 settings 和全局 MCP/plugins；
  这些不是同一档能力。002 前必须把 v1 的运行时契约写死，否则 002 会变成产品实现，007/009 也会反复改。
- 决定：
  1. 权限：v1 只读 `plan`；只允许 Read / Grep / Glob；Bash / Write / Edit / WebFetch 不开放；不做逐次审批 UI。
     Doctor 的 tool use 用临时文件 + Read 验证；失败就标「不支持」，不为测试放开写权限。
  2. 配置：v1 只用 `--setting-sources user`；不加载项目 `.claude/settings.json`、项目 hooks、项目 MCP，
     项目 `CLAUDE.md` 同样不加载（002 §2 实测，2026-11-30）。UI 必须说明项目指令不生效；v1.1 再评估 `user,project` 开关。
     补充（002 §4）：这里的 `user` 必须是 app 自有 `CLAUDE_CONFIG_DIR`；若加载真实 `~/.claude/settings.json`，
     其 `env` 会覆盖进程注入的 BASE_URL / MODEL / EFFORT，并可能再叠加一个鉴权 header。
  3. 扩展：v1 不继承全局 MCP / plugins / skills / commands / agents / statusline；`CLAUDE_CONFIG_DIR` 私有目录会把
     `~/.claude.json` 一并迁入私有目录，全局 MCP 因此不读（002 §3 实测）；再固定 `--strict-mcp-config`，只允许
     `--mcp-config` 显式注入的 MCP，无显式配置时 MCP 全关，且不影响 settings / hooks / CLAUDE.md。只提供可选的
     「复制用户 CLAUDE.md」。
  4. 认证：v1 只支持 `auth_kind=api_key|auth_token|none`；OAuth / 订阅登录延后；Profile 存 auth_kind +
     auth_ref + base_url。CC Switch 按 env key 映射：Token → `Authorization: Bearer`，API key → `x-api-key`；
     两种同时存在时 CLI 会同时发两个 header（002 §4 实测），导入必须让用户二选一；`*_MODEL_NAME` 只作展示名，
     不导入。子进程在 app 自有 `CLAUDE_CONFIG_DIR` 下启动，避免用户 settings 再注入凭据。
  5. 模型 / 强度：Profile 增加 `model_map`（main/opus/sonnet/haiku/fable/small_fast/subagent）和显式 `effort`。
     优先级（002 §4 实测）：模型 `--model` > settings.env.ANTHROPIC_MODEL > 进程 ANTHROPIC_MODEL > settings.model；
     强度 settings.env.CLAUDE_CODE_EFFORT_LEVEL > 进程 env > `--effort` > `modelSettings[实际模型 ID].effortLevel`
     > 模型默认；顶层 `effortLevel` 在 2.1.332 未生效。CC Switch `modelSettings` 以类型化 `model_settings`
     保存并按实际模型 ID 匹配，不塞进 `extra_env` 字符串；v1 UI 只暴露主模型 + 强度。
  6. CLI：启动时解析绝对路径（优先 npm 全局 `node_modules/@anthropic-ai/claude-code/bin/claude.exe`；
     只有 `.cmd` 时用 `cmd.exe /d /s /c`），记录 `--version`；用 `--help` 探测 `--resume` / `--fork-session` /
     `--session-id` / `--settings` / `--setting-sources` / `--permission-mode` / `--tools` / `--strict-mcp-config`，
     缺能力拒绝只读模式；wrapper 告警；Node 不能直接 spawn 裸 `claude` / `.cmd`（ENOENT / EINVAL，002 §5 实测）；
     stream-json 未知事件忽略，fixture 契约测试。
  7. 进程与本地 API：每轮独立 `claude -p` 子进程；取消用 `--input-format stream-json` +
     `control_request(interrupt)`，等 result 后关 stdin，超时再 `taskkill /T /F`；Windows Job Object + kill-on-close
     兜底（002 §6 实测：只杀父进程会留下 detached 孙进程）。per-session 锁（session_id + PID + 启动时间 + 心跳，
     stale 清理），同一 session 禁止并发 resume；session 文件在 `CLAUDE_CONFIG_DIR/projects/<munged-cwd>/<id>.jsonl`，
     munged 目录有损，不能靠目录名反推 cwd；显式 resume 可跨 cwd，但 v1 固定 workspace cwd；本地 API 随机端口 +
     启动 token + Origin/Host 校验 + WebSocket 首帧鉴权 + 单实例。
  8. 安装：检测优先、缺什么装什么、安装前显示命令 / 版本 / 来源；卸载不自动删全局 Node / Claude；
     代理 / TLS 白名单；代码签名在公开发布前必须有。
- 理由：v1 的目标是「可演示的对话工作台」，不是完整 agent IDE。权限 UI、项目配置合并、OAuth、扩展继承
  任意一个都会把 002/007 拖成平台工程；先把只读对话跑通，v1.1 再逐项开放。
- 代价：
  - 不能跑 Bash / 改文件；v1 是「读代码 + 对话」，不是完整 coding agent。
  - 用户全局 MCP / plugins / CLAUDE.md 默认不生效，可能觉得工具变弱，必须显式说明。
  - 项目级规则不生效，仓库行为可能和终端 Claude Code 不同。
  - 订阅用户不能直接用，必须 API key / token。
- 状态：accepted as v1 default；002 §2 已修订 #2/#3（项目 CLAUDE.md 同被 user 排除；`--strict-mcp-config` 只保留 `--mcp-config`）；002 §4–§6 已修订 #4/#5/#6/#7（双 header、settings env 覆盖进程 env、model/effort 优先级、CLI spawn、并发锁与 interrupt）；§3 已由前序会话完成，本次未重复测试。

## ADR-020 v7 运行时：全功能文件访问、SDK 常驻、只保护全局 AI 配置

- 背景：用户明确 v1 不需要只读；agent 应像终端里的 Claude Code 一样能改文件、跑命令。用户唯一不能接受的是改动「别的地方的 AI 配置」——`~/.claude/settings.json`、`~/.claude.json`、CC Switch DB、系统 env/注册表/PATH 等；项目文件和其他普通文件完全允许。v6 的只读 plan 与每轮 `claude -p` 同时被推翻。
- 决定：
  1. 权限：默认 `permission_mode="bypassPermissions"`；Write / Edit / Bash 全开；不做审批 UI；不默认启用 `--restricted`。`can_use_tool` 只留给未来的可选危险命令确认。
  2. 保护对象：全局 AI 配置只读。至少包括 `~/.claude/**`、`~/.claude.json`、CC Switch DB、用户/系统 env、注册表与 PATH；app 自身只写 `%LOCALAPPDATA%\patchbay\**`。项目文件、其他普通文件、工作区外文件均可写。
  3. 执行层：主防线是 SDK `PreToolUse` hook：Write/Edit 检查 `tool_input.file_path`，Bash 检查 `tool_input.command`，命中保护路径/命令返回 `permissionDecision="deny"`；hook 崩溃时 `on_failure="block"`。第二层是启动时生成的 `disallowed_tools` deny 规则：`Edit(<盘符>:/.../.claude/**)` 这类绝对路径（003 实测：`//` 开头的 `Edit(//C:/...)` **不生效**，相对路径 `Edit(guard/**)` 生效；`Edit(path)` 才管所有写文件工具，`Write(path)` 不匹配任何调用；规则必须跑一遍真实 deny 才算数）。第三层是应用自身 PathPolicy：配置、日志、导入、恢复都不写这些路径。
  4. 运行时：每会话常驻一个 `ClaudeSDKClient`（`connect()` 起 CLI 子进程，多次 `query()`，`receive_response()` 逐轮读，`interrupt()` 停，`disconnect()` 关）；一 client 一 reader task + 锁；空闲 disconnect，下次 `resume`；同时活跃 client 限几个；停止先 `interrupt()`，超时 `taskkill /T /F`；**spawn 时就必须把 CLI 放进带 `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` 的 Job Object**——003 实测 `disconnect()` 与 `taskkill /PID <cli> /T /F` 都回收不了 agent 用 `powershell Start-Process` 派生的分离进程，Job Object 不是兜底而是唯一可靠手段。跨 app 重启进程会死，靠 `resume=session_id` 接上。
  5. 配置：`CLAUDE_CONFIG_DIR=%LOCALAPPDATA%\patchbay\claude`；`setting_sources=["user"]`；`strict_mcp_config=True`；启动时清掉继承的 `ANTHROPIC_*` / `CLAUDE_*`，按 Profile 注入；不写 `~/.claude`、`~/.claude.json`、CC Switch DB、注册表/PATH。
  6. 安装：用 `claude-agent-sdk` 自带的 Claude Code binary（0.2.189 win_amd64 wheel 约 170MiB；安装后 `_bundled/claude.exe` 约 403MB（约 384MiB）），不要求全局 Node/Claude；版本锁 `uv.lock`；PyInstaller onedir + `--collect-all claude_agent_sdk` 或显式 `cli_path`；可选系统 CLI 只作覆盖/诊断。
  7. 会话：`history.db` 是 UI 真相；存 `cli_session_id`、`config_root`、`cwd`、`cli_version`、`profile_snapshot`、`guard_policy`；resume 失败只读，不偷偷新建。
- 理由：用户要的是「能干活」而不是「只读演示」；SDK 常驻同时解决连续对话、流式、工具调用和中断。全局 AI 配置保护是用户唯一的硬边界，必须独立于「工作区限制」实现；`--restricted` 会把所有文件工具锁进工作区并移除 Bash，正好违反「别的文件随便改」，所以不做默认。
- 代价 / 风险：
  - 权限规则和 hook 不是安全边界：Bash 里跑脚本仍可绕过；原生 Windows 没有 Claude Code 的 OS sandbox。护栏只防误改，不承诺防恶意；测试用前后哈希验证，不宣称「绝对安全」。
  - SDK 自带 binary 让安装包大约多 400MB（wheel 压缩后约 170MiB）；003 实测 onedir 产物约 429MB，`--collect-all claude_agent_sdk` 能把 `_bundled\claude.exe` 带进 `_internal`，frozen 下 `--version` 正常。
  - 每个常驻 client 有内存开销，必须限制并发、空闲回收。
  - 全功能意味着 agent 能改工作区外普通文件；UI 首次打开项目要明确提示「只打开信任的项目」。
- 状态：accepted as v7 default（003 spike 已实测复核：常驻两轮上下文、`interrupt()`、`resume`、`bypassPermissions` + `PreToolUse` deny、deny 规则写法、进程树、onedir 打包，结论见 `docs/spikes/chat-runtime.md` §9；据此修订 #3 规则写法与 #4 Job Object 为硬要求）。取代 ADR-019 #1（只读）、#7（每轮子进程）、#8（全局 Node/Claude 安装）；ADR-019 #2–#6 的配置/认证/模型/CLI 结论保留，但 #2 的 `--setting-sources user` 改由 SDK `setting_sources=["user"]` 实现；#6 的 CLI 能力探测保留给系统 CLI 覆盖项。落地卡 002/003/004/007/008/009/010/011。

## ADR-021 本地 API 安全：只绑本机、每次启动换 token、单实例单端口

- 背景：前端与后端之间要开一个 localhost HTTP 服务；Doctor 会真调模型（真扣费），而本机任何进程、
  以及任何网页（通过浏览器向 `127.0.0.1` 发请求）都能打这个端口。只绑 `127.0.0.1` 挡得住外网，
  挡不住同机程序与恶意网页（CSRF / DNS rebinding）。
- 决定：
  1. 只绑 `127.0.0.1`，不监听 `0.0.0.0` / `::`；不申请防火墙规则，也不提供「允许局域网访问」开关。
  2. 每次启动生成随机 Bearer token（`secrets.token_urlsafe(32)`），写进
     `%LOCALAPPDATA%\patchbay\runtime.json`（`pid` / `port` / `token` / `started_at`），正常退出时删除；
     前端从该文件取 token，不硬编码、不写 `localStorage`、不注入到 `index.html`。
  3. 所有 `/api/**` 校验 `Authorization: Bearer <token>`，失败返回 401 `{code:"unauthorized"}`；
     静态资源不校验（前端由同一服务托管，同源）。
  4. CORS 只允许同源与 `http://127.0.0.1:<port>`，禁止 `*`。
  5. 单实例：命名 Mutex `Local\PatchbayApp`；第二个实例若发现 `runtime.json` 里的 pid 仍活着，
     就复用该端口并退出，不新起服务。
  6. 端口：优先 `17420`–`17429` 依次试，全被占则交回系统分配（`bind(0)`）；实际端口写回 `runtime.json`，
     前端不假设端口。
- 理由：`127.0.0.1` 只解决「外网进不来」；token + 随机端口 + 同源 CORS 三件套加起来不到半天，
  而 Doctor 是直接花钱的路径，敞着门的代价远大于这点成本。
- 代价 / 不承诺：不防「同一 Windows 用户下的恶意进程」——它能读同一个 `runtime.json`，属于信任边界内，
  文档不宣称绝对安全；异常退出残留的 `runtime.json` 由下次启动的 pid 探测兜底。
- 落地：004（T9 增加 token 校验；新增 `backend/src/app/core/local_auth.py` + `test_local_auth.py`）；004 已交付（2026-12-02）。

## ADR-022 SDK 进正式依赖 + 用 SDK 自带的 claude.exe，不要求全局 Node / Claude（修订 ADR-008）

- 背景：004 的 Doctor 必须验证 007 真正会走的通道，否则测的是另一条路；003 用
  `uv run --with claude-agent-sdk==0.2.189` 的临时环境不可复现（CI、011 打包都要重来）。
  003 同时实测出 SDK 自带 `_bundled\claude.exe`，与 ADR-008「用户自己装全局 Node + Claude」冲突。
- 决定：
  1. `claude-agent-sdk==0.2.189` 进 `backend/pyproject.toml` 正式依赖并锁进 `backend/uv.lock`；
     004 起 Doctor 走 SDK，「Doctor 改走 `claude -p` 子进程」的替代方案作废。
  2. 运行时用 SDK 自带的 Claude Code 可执行文件；`cli_path` 只作为可选的系统 CLI 覆盖与诊断项。
     安装器不再执行 `npm install -g @anthropic-ai/claude-code`，也不要求用户先装 Node。
  3. 「零安装」成为产品前提：用户机器上没有 Node、没有 Claude Code、没有 Claude 账号也应能跑起来
     （前提是有一个 Anthropic 兼容的 key，或本机已有可识别的配置，见 ADR-023）。
- 理由：Doctor 的价值在于「测真实通道」，不可复现的临时依赖会让 CI 与打包结论失真；
  SDK 自带 binary 顺带解决了「朋友的电脑没 Node」这个分发阻塞。
- 代价：安装体积变大（win_amd64 wheel 约 170MiB，解压后 `claude.exe` 约 403MB；003 实测 PyInstaller
  onedir 产物约 429MB）；升级 SDK 等于升级 Claude Code，需在 011 用 onedir + `--collect-all claude_agent_sdk`
  验证并保留回滚方案。
- 状态：accepted；**修订 ADR-008**（全局 Node / 全局 Claude 安装部分作废，保留「不做私有 runtime」的判断）。
  落地：004（依赖 + Doctor；2026-12-02 已交付）、007（常驻 client 用同一 binary）、011（打包）。

## ADR-023 Provider 策略：产品不绑定厂商，首跑只读识别本机已有配置，示例默认 DeepSeek（补充 ADR-009）

- 背景：用户明确「产品不绑任何一家；默认就用本机已经配好的那套；硬要选一家就 DeepSeek」。
  ADR-009 只定了「只接原生 Anthropic 兼容端点」，没定「默认给谁」。
- 决定：
  1. 产品不带内置厂商清单、不硬编码默认 provider、不做「一键切某云」的营销位；Profile 只由三条路产生：
     **本机识别（只读）**、**CC Switch 导入（只读）**、**手动新建**。
  2. 首次启动不预置任何 Profile：识别到可导入项就列成清单让用户勾选，识别不到就空列表 + 手动新建引导，
     绝不偷偷造一份「默认 Profile」。
  3. 文档与示例值需要「一家」时用 DeepSeek 的 Anthropic 兼容端点：只出现在示例与测试夹具里，
     不进代码默认值、不作为 fallback。
  4. 「能不能用」由 Doctor 四项分级判定（对话 / 流式 / tool use / 长上下文），不采信厂商宣称的「兼容」。
- 理由：用户机器已有配置时「零输入可用」体验最好；产品替用户选云厂商会同时引入价格、合规、可用性三类麻烦；
  DeepSeek 作为示例只是「有个能抄的具体值」，不构成绑定。
- 代价：全新机器首次打开是空列表，需要首跑向导（建议新开 012）；跨机器迁移靠导出 / 导入。
- 落地：004（CC Switch 导入、不预置默认；2026-12-02 已交付）、005（环境变量页只读展示现有 `ANTHROPIC_*`，作为「本机识别」入口）、
  首跑向导卡（待开，建议 012）。

## ADR-024 SDK 升级策略：锁版本、触发式升级、黄金探测、只回滚不修补

- 背景：004 起 `claude-agent-sdk` 进正式依赖，而 wheel 里自带 `claude.exe`（ADR-022）——
  **升 SDK 就等于升 Claude Code 运行时**，不是普通依赖小版本变化。若改成"每次都装最新"，则
  Doctor 验的通道和用户实际跑的不是同一条，打包产物不可复现，`resume` 兼容性问题也无法定位。
- 对照事实：VS Code 里能选的 Claude 是**云模型客户端**——智能在 Anthropic 服务器上，本地只是一个薄客户端，
  而且扩展市场默认静默自动更新，用户当然"不用管"。`claude-agent-sdk` 是**本地 agent runtime**：
  工具循环、提示装配、权限判定、hook 匹配全在本机 binary 里。两者不是一类东西，"不用更新"不能照抄。
- 决定：
  1. `backend/pyproject.toml` 用 `==` 精确固定，`backend/uv.lock` 进 git；升级是独立 commit，可 `git revert`。
  2. **触发式升级**，不追最新：安全通告 / 必需功能 / 每 4–6 周体检一次。体检必须读 CHANGELOG，
     **看 ≠ 升**。
  3. 升级必须开一张卡，并照 `rules/sdk-upgrade.md` 的 8 步走，其中「黄金探测」五项缺一不可。
  4. 升上去发现 `resume` 坏了：**回滚，不改历史表结构去"修兼容"**。
  5. 不做 SDK 自动更新。设置页只做**只读展示**：当前 SDK 版本 + 自带 CLI 版本 + 上游最新版本号（可查不装）。
     自动更新只针对 Patchbay 自身（011）；v1 延后，见 ADR-030。
  6. 老会话 `resume` 失败：只读打开 + 提示「该会话由 <cli_version> 创建」，不偷偷新建（ADR-020 #7）。
- 理由：Doctor 的价值在于测用户真实走的通道；exe 里的 binary 是打包时固化的；历史行的 `cli_version` /
  `config_root` / `cwd` 绑定了 `resume` 能力。
- 代价：跟随上游有延迟（安全补丁要自己盯）；每次升级约半天（黄金探测 + 打包体积/冷启动对比）。
- 落地：004（锁版本）、011（打包与版本展示）、`rules/sdk-upgrade.md`（流程）。

## ADR-025 会话子进程：环境白名单继承，成本只透出不设阈值

- 背景：007 要把 Claude Code 常驻为会话。SDK 的 `SubprocessCLITransport` 在 connect 时把 `os.environ`
  合并进子进程（只去掉 `CLAUDECODE`），再叠加 `options.env`；因此 `options.env` 不能删除宿主变量，
  只能覆盖。宿主可能带 `ANTHROPIC_*` / `CLAUDE_*` 与 `AWS_SECRET_ACCESS_KEY` 等无关密钥。
  另一方面 `result` 自带 `total_cost_usd` / `usage` / `num_turns`，但那是 SDK 的估算值。
- 决定：
  1. 继承环境改为显式白名单：只保留 `PATH` / `HOME`、Windows 系统变量、`TEMP`、代理、CA 证书、
     语言/时区等运行必需项；其余一律覆盖为空串，`Profile` 的变量最后覆盖。Doctor 与聊天共用
     `ResolverService`，同一规则。
  2. 不安装成本硬阈值，不传 `max_budget_usd`；`result` 透出本轮与会话累计成本 / usage / num_turns，
     UI 自行展示，是否熔断留给 010。
- 理由：白名单是 SDK 无法真正 unset 前提下的最小可见面；若清空全部继承环境，Windows 上 CLI 可能
  找不到 `SystemRoot` / `COMSPEC` / 证书，Doctor 也会失真。成本方面，SDK 估算随模型定价与缓存折扣
  漂移，本地阈值会在用户不知情时中断对话；成本是观测信号，不是计费权威。
- 代价：白名单要随平台补（新增系统变量需改一处）；空串覆盖仍会让子进程看到变量名（值不可见）。
  没有本地预算保护，跑飞只能靠用户看成本或 provider 端限额。
- 落地：007 `resolver.py` / `chat.py`；是 ADR-020「全局配置只保护不继承」的延伸。

## ADR-026 会话服务：SSE 单轮流、协作式中断、resume、容量 3、无 turn 超时、turn_end 收尾

- 背景：007 只到「常驻 client + 事件归一 + 每会话锁」，没有传输层、停止语义与资源边界。
  008 需要让本地前端在不引入双向通道的前提下看得到流式输出，并能中断、关闭、空闲回收后接回。
- 决定：
  1. **传输用 HTTP SSE，不用 WebSocket**：每轮一个 `POST /api/chat/sessions/{id}/turns`，
     响应 `text/event-stream`，帧 `data: <json>\n\n`，并带 `cache-control: no-cache` /
     `x-accel-buffering: no`。事件是严格单向的（服务端 → 客户端），WebSocket 的双向能力用不上，
     却要额外维护连接生命周期与鉴权；SSE 复用现有 Bearer 中间件和普通 HTTP 错误码。
     浏览器侧用 `fetch` + `ReadableStream`（不是 `EventSource`，后者不能带 body/自定义头）。
  2. **停止是协作式的、只作用于当前轮**：`interrupt` 发 SDK control request，
     本轮以 `result(subtype=error_during_execution)` + `turn_end(interrupted)` 收尾；
     会话保持 `open`，下一条 send 继续同一 CLI 会话。轮内 `close` 或消费端断开走同一收尾路径
     （没有 result 时由服务端合成一条），保证「一轮一个终态」而不是各写一套。
  3. **resume 有两条入口、失败不登记**：开卡时可显式传 `cli_session_id`（立即写入
     `options.resume` 与 `session_info`），空闲回收后的 send 用已捕获的 `cli_session_id` 自动重连。
     两条路失败都返回 409 `chat_resume_failed`，新会话不登记、旧会话保持可重试状态，
     错误信息保留 SDK 原始原因（如 `No conversation found with session ID`）以便用户判断是会话过期还是路径变了。
  4. **容量默认 3 个 open**：每个 open 会话是一个常驻 CLI 子进程（含 MCP 子进程树），本机资源不能无限开；
     用 `_pending_opens` 计数把「正在 connect」也算进容量，避免并发 open 超卖；`idle` 不占槽。
     第 4 个返回 429 `chat_capacity`，由用户先关一个。
  5. **不设 turn 级超时（5D）**：CLI 内部对坏 key / 限流有自己的退避重试，长任务也可能合法地跑很久；
     服务端超时会误杀正常轮次，而且无法区分「慢」与「卡死」。退出通道是用户 `interrupt` 或 `close`，
     进程级兜底仍是 007 的 Job Object / 递归终止。成本失控留给 010 的预算讨论，不在这里加熔断。
  6. **`turn_end` 是每轮唯一的终态事件**：永远最后一条、且只带 `reason`（completed / interrupted / failed）。
     错误细节由前面的 `error` 事件承载，不再往 `turn_end` 里塞 `session_id` / `error_code`；
     客户端只需等一个终态就能收尾，避免「事件与状态双源」。
- 理由：单向流 + 普通 HTTP 状态码把复杂度留在服务端一处；协作式中断与合成 result 让「客户端看到什么」
  和「会话表怎么变」一致；容量与回收决定的是进程数，必须先有硬上限再加功能。
- 代价：SSE 不支持断线重放（`Last-Event-ID` 未做），刷新页面只能重新 `GET` 快照 + 重发；
  无超时意味着用户必须自己按停止；3 个并发会话对多窗口重度用户偏紧，需要时可调常量但不能跳过 pending 计数。
- 已否决：WebSocket（双向能力用不上、鉴权与代理更复杂）；轮级超时（误杀长任务、与 CLI 内部重试打架）；
  `turn_end` 里带 `session_id`/`error_code`（与 `error` 事件重复、客户端要合并两处真相）；
  把轮内错误冒泡成 HTTP 5xx（流已开始，状态码改不了，只能事件化）。
- 落地：008 `backend/src/app/api/chat.py`、`services/chat.py`、`schemas/chat.py`；前端消费在 009。

## ADR-027 009 Chat UI：工作区点选、逐会话覆盖、Markdown、仅空失败重试、009 不落盘

- 背景：008 已有 SSE 与中断，但前端仍是 006 骨架；009 要让 `/ai` 真正能选目录、发消息、看工具调用。
  需要先定「目录怎么来」「模型怎么选」「消息怎么渲染」「失败怎么重试」「历史什么时候做」。
- 决定：
  1. **工作区用应用内弹窗 + 本地目录 API，不用原生目录选择框、不手输路径**。新增受 Bearer 保护的
     `GET /api/workspaces?path=`，默认主目录、只列子目录、带父级与快捷入口。理由：手输路径容易错，
     原生 Windows 对话框不可跨平台、也难在 WSL 自测；API 能复用现有 token 与错误码，前端只做列表。
     代价：多一个后端端点与路径归一化测试；目录读取仍受当前进程权限约束。
  2. **model / effort 按会话覆盖，打开时定值并随 resume 保留**。`OpenChatSessionRequest` 增加可选
     `model`/`effort`，生效值 = 请求值或 Profile 默认值；model 必须在该 Profile `model_map` 的非空值里，
     否则 400 `chat_model_invalid` 且不 spawn。理由：用户要在首条消息前试不同模型/强度，但不该为此
     改全局 Profile；打开时定值也让「首条消息后锁定」有明确的服务端依据。代价：请求面变大，
     每个会话的覆盖值要跟着 resume 走。
  3. **助手 Markdown 用 marked + DOMPurify，用户消息纯文本**。理由：流式期间需要反复整体重渲染，
     成熟解析器 + 白名单清洗比手写正则可靠；用户输入不解析 Markdown，直接插值转义。代价：新增两个
     前端依赖；清洗策略要随 marked 输出变化维护（链接统一补 `target=_blank` / `rel=noopener noreferrer`）。
     已否决：`v-html` 直出（XSS）、自写 Markdown 子集（代码块/表格很快不够用）。
  4. **只有「空失败」可重试，interrupted 永不重试**。失败且本轮没有助手文本、没有工具卡片时才显示重试；
     重试复用同一会话与上一条用户原文，不新增用户气泡。理由：已有半截输出或工具卡片时重发可能重复执行
     有副作用的工具，且会把两轮内容混在一起；interrupted 是用户主动停止，不应诱导重发。代价：已有半截
     文本的失败只能新建对话；会话 404 时重试要引导新建而不是静默重开。
  5. **009 不持久化消息，只把最近 5 个工作区放 localStorage**。理由：消息历史需要 schema、保留策略、
     清理入口与跨重启 resume，属于 010；009 先做「打开就能聊」，避免半套存储以后再迁移。代价：刷新即丢
     transcript；最近工作区只是便利列表，不存消息内容。
- 理由：五项都围绕「首条消息前可配置、首条消息后稳定」；把目录、模型、渲染、重试、存储分别定死，
  前端状态机才能只依赖会话快照与 SSE 事件，不依赖页面刷新后的隐含状态。
- 已否决：手输 cwd（易错、无法浏览）；每个模型改一次 Profile（污染配置、切换成本高）；直出 HTML；
  失败一律可重试；009 顺手做 history.db（范围过大，和 010 冲突）。
- 落地：009 `backend/src/app/api/workspaces.py`、`services/workspace_browser.py`、
  `schemas/workspace.py`、`api/chat.py`、`services/chat.py`、`services/resolver.py`；
  前端 `api/chat.ts`、`api/workspaces.ts`、`stores/chat.ts`、`stores/chatEvents.ts`、
  `components/chat/*`、`views/AiView.vue`。

## ADR-028 chat session id 是唯一路由键；turn_end 之后断流不算放弃（修订 ADR-026）

- 背景：009 实机发现同一会话只能发一轮。SSE 的 `session_started.session_id` 来自 Claude CLI init，是 resume id
  （如 `d9c73279-...`）；前端 reducer 把它写进 transcript 后，第二轮请求 `/api/chat/sessions/{cli_id}/turns`，
  命中 404。同时客户端收到 `turn_end` 后立即停止读取，会被后端 `CancelledError` / `GeneratorExit` 判为
  消费端断开并 close 会话，出现「表里还是 open、下一轮却 404」的假象。
- 决定：
  1. Patchbay 的 `chat-...` session id 是 API 路由与前端状态的唯一权威；`SessionStarted` 只同步 model / cwd /
     工具与权限信息，不得覆盖 session id。前端在 open 响应处设置 chat id，测试用 `cli-*` 专门验证不被覆盖。
  2. `turn_end` 是每轮最后一条帧；已经 yield 过终态后，客户端关闭生成器 / 断流不再算 abandoned，会话保持 open。
     服务层用 `end_sent` 判断，API 层用 `ended` 判断，两层都不能无条件 close。
  3. 前端仍应在 `turn_end` 后把响应体读到 EOF（或显式 `reader.cancel()`），避免连接悬挂；但正确性不能依赖
     客户端配合。
- 理由：SSE 契约允许客户端在终态后立刻收尾；把传输层断开等同于「用户放弃本轮」会误杀正常多轮。CLI id 与
  chat id 语义不同，混用会让路由层出现「表里有会话但 API 找不到」的假 404。
- 代价：服务端多一个 `end_sent` 状态；客户端提前退出不再触发自动回收，异常退出的会话靠 008 的 idle 600s 回收兜底。
- 已否决：前端收到 `turn_end` 后 break（实测会关会话）；把 CLI id 当 chat id（路由不稳定）；在 API 层统一 close
  而不看终态（会误关）。
- 落地：009 `backend/src/app/services/chat.py`、`backend/src/app/api/chat.py`、`frontend/src/stores/chatEvents.ts`、
  `frontend/src/stores/chat.ts`、`frontend/src/api/chat.ts`；回归测试见 `backend/tests/test_chat_service.py`、
  `backend/tests/test_chat_api.py`、`frontend/src/__tests__/ChatStore.spec.ts`、`frontend/src/__tests__/ChatStream.spec.ts`。

## ADR-029 010 历史：归档优先、只追加、恢复用快照（修订 ADR-017 的 D-11）

- 背景：009 的 transcript 只活在内存，刷新/重启即丢。plan 原 D-11 是「不自动删；手动清空 / 导出」，
  但导出与搜索已明确不在 010，永久删除也缺少安全入口（要同时处理 sqlite 行、私有 CLI session 文件、
  正在运行的 turn）。若把「删除」和「落盘」挤进同一张 2 天的卡，最容易被误删。
- 决定：
  1. **history.db 是 app 自有的唯一历史真相**，位于 `%LOCALAPPDATA%\patchbay\history\history.db`；
     只用 `PRAGMA user_version` 迁移（当前 1）。启动先把现有文件复制为 `history.db.bak`，再跑
     `PRAGMA integrity_check`；损坏或版本高于当前时整个服务只读（API 503 `history_unavailable`），
     保留原文件，不静默重建。理由：历史不可再生，宁可看不了也不能被空库覆盖。
  2. **D-11 改为「归档优先，永久删除后续且仅手动，不做自动删除」**。010 只提供 archive / unarchive：
     归档只把 `archived_at` 置位，让记录从默认列表消失，不搬文件、不删 CLI session、不删消息；
     同一对话重复归档/取消归档幂等。不做保留天数、磁盘配额、后台定时归档，也不做单条删除 /
     清空全部 / 永久删除；这些留到后续卡，且只能由用户手动触发。理由：先用零风险动作解决
     「列表变长」，删除另行设计可恢复路径与运行中保护。
  3. **落盘时机按「用户输入优先」**：打开会话就写 conversation（profile_snapshot 只含名称 / base_url /
     model / effort，绝不写 token）；用户消息在 `POST /turns` 开始流之前同步落盘；助手文本与工具调用
     在该轮 `turn_end` 一次性落盘（按 turn_index 可重放替换，不重复累积）；后端启动把遗留 `active`
     统一标为 `interrupted`。理由：用户说过的话不能因为进程崩溃丢；助手半截输出则允许丢，
     避免把未完成轮次伪装成完整历史。
  4. **继续写回同一条 conversation，不复制新记录**：`POST /api/chat/sessions` 的 `history_id` 使用快照的
     model / effort / base_url，跳过「model 必须在当前 model_map」的校验；新输入追加到原记录；
     已归档会话继续前自动 unarchive。失败（Profile 已删、无 secret、cwd 不存在、私有 session 丢失/损坏、
     CLI 恢复失败）归类为 `history_readonly` / `chat_resume_failed` 等并保留原始错误，历史仍可只读查看；
     绝不偷偷切默认 Profile，也不偷偷新建会话。
  5. **恢复入口只在 `/history`；`/ai` 的刷新恢复只针对后端仍存活的同一会话**。前端把
     `{sessionId, historyId}` 放在 `sessionStorage`；刷新时 `GET /api/chat/sessions/{id}` 还活着才回填历史，
     后端重启返回 404 就回空白新对话，不自动 resume。恢复后顶部显示「已恢复 · <日期> 的会话」
     与原 Profile / 模型快照。
  6. **CLI 版本只记录、不设门槛**：conversation 存 `cli_version`（SDK 自带 CLI 常量），历史页展示用于排查；
     恢复时不比较版本，直接尝试，失败按上面的分类降级只读。理由：版本门槛会把本可恢复的会话提前判死，
     而恢复失败本身已有明确错误通道。
- 理由：010 的目标是「先不丢、能回看、能接着聊」，不是「生命周期管理」。把不可逆的删除排除在外，
  落盘、归档、恢复三条路径都能独立测试；快照恢复则保证旧会话不被用户后来的默认配置悄悄改写。
- 代价：history.db 会单调增长，用户暂时只能归档不能删；启动备份每次复制整库（当前量级可接受）；
  恢复依赖私有 CLI session，文件被 CLI 清理后只能只读；`/ai` 刷新恢复依赖 sessionStorage，
  换标签页/换浏览器不继承。
- 已否决：010 顺手做导出/搜索/批量归档/收藏（范围溢出，且都要新的 UI 与权限）；自动清理 + 保留天数
  （误删风险，且需磁盘配额）；恢复时改用当前默认 Profile（违反 ADR-016 #5 的快照原则）；
  CLI 版本不同直接判只读（把可尝试的恢复提前放弃）；整轮结束才写用户消息（崩溃丢输入）。
- 落地：010 `backend/src/app/repositories/history.py`、`services/history.py`、`schemas/history.py`、
  `api/history.py`、`services/chat.py`、`api/chat.py`、`main.py`、`core/paths.py`；
  前端 `api/history.ts`、`stores/history.ts`、`stores/chat.ts`、`stores/chatEvents.ts`、
  `views/HistoryView.vue`、`views/AiView.vue`、`components/history/*`、`router/index.ts`、
  `components/shell/AppTopbar.vue`；验收见 `specs/010-history-resume/spec.md`。

## ADR-030 v1 交付：便携 zip，不签名、不自动更新、数据目录不变

- 背景：011 原计划是「exe + Setup + 代码签名 + 自动更新」，但 010 收卡后功能已闭环，v1 的目标是先在干净 Windows 上跑通内部演示，而不是公开发布。安装器、签名证书、更新 feed 都会把 011 从 2 天拖成多张卡，且首跑体验还缺 012 向导；先把「能双击跑起来」交付更划算。
- 决定：
  1. 交付形态：PyInstaller onedir，整目录压成 Patchbay-0.1.0-win64.zip；不做 Inno Setup / MSI / MSIX，不做快捷方式与卸载登记。
  2. 不签名：v1 内部演示接受 SmartScreen「未知发布者」提示，README 写明；ADR-020 #8 的「公开发布前必须签名」不撤销，公开发布前另开签名卡。
  3. 不自动更新：升级 = 退出程序、用新 zip 覆盖程序目录；不做更新 feed、增量包、回滚器。ADR-024 第 5 条的「自动更新只针对 Patchbay 自身」在 v1 延后。
  4. 数据目录不变：仍用 %LOCALAPPDATA%\patchbay；卸载 = 删除程序目录，用户数据保留；不做迁移、不自动清理。
  5. 首跑向导不在本卡：011 只保证「双击能起、浏览器能开、页面能退出」；识别 / 导入 Profile、填 key、Doctor 绿灯的引导由 012 做。
- 理由：v1 是「朋友按 5 分钟剧本跑通一次对话」的内部演示；安装器 / 签名 / 更新器都要额外的活动件与失败面，而它们不改变「能不能聊」这个核心验收。便携 zip 最容易在干净机器上解压即跑，也最容易回退（换回旧目录）。
- 代价：分发靠 zip；每次启动可能看到 SmartScreen；升级要手动换目录；没有文件关联 / 开始菜单项；zip 约 400MB，下载与解压都慢。
- 已否决：Inno Setup / MSI（要签名、卸载登记、更多活动件）；onefile（每次启动解压 400MB 到临时目录，慢且易被 AV 误报）；自动更新器（要签名 + feed + 回滚，v1 不做）；MSIX（必须签名，且打包链更重）。
- 落地：011 的 backend/src/app/static.py、backend/src/app/launcher.py、scripts/build_win.py、README.md、docs/release/manual-e2e.md；012 首跑向导（待开）。

## ADR-031 WSL 作为一等数据源：端口 / 环境变量 / 全局包都覆盖发行版

- 背景：用户 2026-12-07 明确提出「全局包，和环境变量等，还应该包括 wsl 里面的」。日常开发同时使用 Windows 与 WSL：服务常跑在发行版里，包也常装在发行版里；只看 Windows 会漏掉真正占端口的进程和真正在用的工具链，面板会给出「没有」的错误结论。
- 决定：
  1. 端口、环境变量、全局包三个只读面板都同时采集「运行平台本机」与「每个已安装 WSL 发行版」，每行 / 每组带来源标识（Windows / WSL:发行版名）。
  2. WSL 侧统一经 `wsl.exe -e` 逐发行版执行只读命令，单次超时 3s，结果缓存 30s；不读 `\\\\wsl$` 文件，不在发行版内常驻进程。
  3. 降级：WSL 未安装、发行版停止、超时、命令缺失时显示「读不到 WSL」一行，Windows 结果照常显示；不自动启动发行版、不自动安装。
  4. 不跨来源合并同项：同一端口在 Windows 与 WSL 各占一行；同名包在不同发行版各占一行。
  5. 016 仍只做运行平台本机（WSL 主机上的 Linux 数据就是本机数据）；Windows 主机 + WSL 的聚合排新卡 024（plan2 F2-06 / D2-14）。
- 理由：用户的环境事实就在 WSL 里，只做 Windows 等于面板撒谎；采集走 `wsl.exe -e` 与「本机」共用 psutil / 文本解析的适配器，代价只是多一条通道与超时降级。
- 代价：`wsl.exe` 冷启动 0.3–1s，三个面板都要加超时与缓存；发行版间命令可用性不一致（ss / netstat / npm 可能缺）；UI 多一层来源分组，018 的「全量 ≤5s」需要实测。
- 已否决：只做 Windows（用户明确要 WSL）；读 `\\\\wsl$` 文件推断环境变量与包（实时性与格式都不可靠）；在发行版里装常驻 agent（侵入、升级、权限都更重）。
- 落地：024；016 保持本机单来源。

## ADR-032 端口详情与释放：风险三色、右侧抽屉、按进程身份判危险

- 背景：016 的端口页在真实浏览器里暴露三个布局问题（表格窄于窗口、进程列被「受限」徽章挤掉、命令行截断）；用户同时提出参考 VSCode 在行首加状态点、做可展开详情、区分「Windows 必要端口」与「用户进程」，为 017 的详情 / 释放定边界。
- 决定：
  1. 排卡：先开 016b 只修布局（宽度、列宽、状态点占位），详情与释放留 017；不把视觉修复和杀进程逻辑混在一张卡。
  2. 布局：页面与表格撑满内容区，不再用 72rem 居中；窄视口横向滚动；列宽固定 5 / 5 / 12 / 5 / 14rem + 命令行自适应。
  3. 状态点表达「风险 / 可结束性」而不是「是否在监听」（表里每行本来就都是监听中）：绿 = 当前用户可结束，黄 = 受限 / 系统服务，红 = 禁止结束；016b 先落绿 / 黄两态。
  4. 详情用右侧抽屉（320px 起步，可放宽到 360–420），不做行内展开或弹窗；字段能读到就显示，重要的优先：端口 / 协议 / 地址族、PID、进程名、可执行路径、完整命令行、用户、父进程、启动时间、风险等级与原因、连接数。
  5. 危险判定按进程身份三档（safe / caution / blocked）：PID 0 / 4、系统目录可执行文件、服务宿主、其他用户、Patchbay 自身命中则降级；端口黑名单只作兜底提示，不单独定罪。判定与结束前复核都在后端，AccessDenied 归为不可结束。
  6. 释放范围：只允许结束当前用户的普通进程；系统或其他用户一律禁止（前端禁用 + 后端复核），不做「先尝试再报错」。
  7. 不做「曾经监听」历史：监听是进程行为，刷新即快照；出站 SSH 连接不是监听端口，22 不出现即当前无 sshd 监听。WSL 发行版数据仍按 ADR-031 归 024。
- 理由：端口号可以被改（sshd 也能跑 2222），只靠黑名单会误判；进程身份 + 后端复核才能同时防误杀和绕过。状态点若只表示「监听中」则全绿、没有信息量，因此让它承载风险信息。
- 代价：017 需要读用户、父进程、路径与启动时间（psutil 已能取，Windows 侧有权限差异），判定逻辑与文案比「看端口号」多；抽屉让 017 的 UI 工作量高于原计划。
- 已否决：行内展开（长命令行把表格挤变形）；弹窗（遮挡上下文、后续加操作更重）；纯端口黑名单（可被自定义端口绕过）；只在前端判定（可被绕过，且无法覆盖 AccessDenied）；做端口历史采样（要后台轮询与存储，收益低）。
- 落地：016b 布局；017 详情 / 释放。


