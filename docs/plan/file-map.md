# 文件地图（自动生成，勿手改）

> 由 `uv run python scripts/map.py` 从各卡的 `specs/<卡>/log.md` 合并生成。
> 修 bug 的顺序：本表查文件 -> 拿到卡号与关键位置 -> 读 `specs/<卡>/spec.md`。
> 「关键位置」是那一行代码的行号区间或函数名，直接按它读，不要整文件重读。
> 覆盖 30 张卡、600 行。

| 文件 | 卡 | 动作 | 作用 | 关键位置 |
|---|---|---|---|---|
| .gitattributes | 001 | 新建 | 固定 `* text=auto eol=lf`，避免 CRLF 误报越界 |  |
| .github/workflows/ci.yml | 001 | 新建 | 三平台 CI：后端 lint / 类型 / 测试 + 前端类型 / lint / 测试 |  |
| .github/workflows/ci.yml | 004 | 修改 | CI matrix：macos-latest → macos-15-intel（macOS arm64 runner 容量；macos-13 已退役） |  |
| .github/workflows/ci.yml | 017e | 修改 | CI 仅保留 Linux 与 Windows jobs | `strategy.matrix.os` |
| .gitignore | 001 | 新建 | 忽略 `.venv` / `node_modules` / `*.db` / `.env` |  |
| .gitignore | 017c | 修改 | 收编本地数据与 Windows 本地文件 | 末尾「本地数据」段 |
| AGENTS.md | 001 | 新建 | 硬性约定：命令、读取顺序、开卡/收卡、零例外 |  |
| AGENTS.md | 013 | 修改 | 起服务命令改成 uv run python -m app.dev |  |
| AGENTS.md | 017b | 改 | 命令表、开卡步骤、文档职责同步 | 命令表 8-10、开卡 22-28、职责表 44-52 |
| PROGRESS.md | 001 | 新建 | 当前状态 / 未决问题 / 下一步，上限 60 行 |  |
| PROGRESS.md | 002 | 修改 | v7 当前状态与下一步 |  |
| PROGRESS.md | 003 | 修改 | 003 开卡状态与下一步 |  |
| PROGRESS.md | 004 | 修改 | 004 状态与未决问题 |  |
| PROGRESS.md | 005 | 修改 | 005 状态、未决与下一步 |  |
| PROGRESS.md | 006 | 修改 | 006 状态、未决与下一步 |  |
| PROGRESS.md | 007 | 修改 | 当前状态与未决问题 |  |
| PROGRESS.md | 008 | 修改 | 008 当前状态、未决问题、下一步 |  |
| PROGRESS.md | 009 | 修改 | 改写为 009 当前状态 |  |
| PROGRESS.md | 010 | 改 | 改写为 010 当前状态、未决问题、下一步 |  |
| PROGRESS.md | 011 | 修改 | 当前状态与下一步改成 011 |  |
| PROGRESS.md | 012 | 修改 | 当前状态换成 012 修 CI 红，未决问题补测试改动记录 |  |
| PROGRESS.md | 013 | 修改 | 当前状态换成 013 这一条 |  |
| PROGRESS.md | 014 | 修改 | 当前状态换成 014，补改断言记录 |  |
| PROGRESS.md | 015 | 修改 | 当前状态换成 015，补改断言记录与连通检测 bug 待办 |  |
| PROGRESS.md | 016 | 修改 | 收卡时把当前状态换成 016 |  |
| PROGRESS.md | 016b | 修改 | 当前状态快照与下一步 |  |
| PROGRESS.md | 017 | 修改 | 当前状态、未决问题与下一步 |  |
| PROGRESS.md | 017d | 修改 | 收卡时当前状态/未决/下一步 | — |
| PROGRESS.md | 017e | 修改 | 当前状态和下一步 | — |
| PROGRESS.md | 018 | 修改 | 记录当前卡与下一步 | 当前状态 / 下一步 |
| PROGRESS.md | 019 | 修改 | 收卡时改写成当前一条 | 三个小节 |
| PROGRESS.md | 020 | 修改 | 收卡时更新为当前状态 | 当前状态 / 下一步 |
| PROGRESS.md | 021 | 修改 | 收卡时更新为当前状态 | 当前状态 / 下一步 |
| PROGRESS.md | 022 | 修改 | 收卡时更新为当前状态和下一步 | 三块固定结构 |
| PROGRESS.md | 023 | 修改 | 当前状态换成 023，未决问题补改断言记录 |  |
| PROGRESS.md | 025 | 修改 | 收卡时更新为当前状态 | 当前状态 / 下一步 |
| README.md | 001 | 新建 | 项目说明与本地启动方式 |  |
| README.md | 002 | 修改 | v7 范围与限制 |  |
| README.md | 011 | 修改 | 便携版启动、数据/日志、SmartScreen、更新、剧本链接 |  |
| README.md | 017e | 修改 | 声明产品运行与开发/CI 支持平台 | `开发环境` |
| TROUBLESHOOTING.md | 001 | 新建 | 现象 → 原因 → 解决，只增不删 |  |
| TROUBLESHOOTING.md | 009 | 修改 | 记录 Windows 慢源、本地 wheel 与 UV_NO_SYNC 的排障步骤 |  |
| TROUBLESHOOTING.md | 011 | 修改 | 补无窗口/端口占用/浏览器没打开三条 |  |
| TROUBLESHOOTING.md | 012 | 修改 | 记录 CI windows-latest 的 `Module has no attribute "flock"` 现象与解法 |  |
| TROUBLESHOOTING.md | 013 | 修改 | 记录现象 → 原因 → 解决 |  |
| TROUBLESHOOTING.md | 017c | 修改 | Windows 卡启动 / 端口不一致两条 | 文末两节 |
| backend/patchbay_entry.py | 011 | 新建 | PyInstaller / 开发模式共用的启动入口 |  |
| backend/pyproject.toml | 001 | 新建 | 后端依赖与 ruff / mypy / pytest 配置 |  |
| backend/pyproject.toml | 004 | 修改 | 加 `claude-agent-sdk==0.2.189`（Doctor 用） |  |
| backend/pyproject.toml | 016 | 修改 | 运行时 `psutil`、开发 `types-psutil` 及理由 |  |
| backend/src/app/api/chat.py | 008 | 新建 | 会话 open / send(SSE) / interrupt / close / 查询路由 |  |
| backend/src/app/api/chat.py | 009 | 修改 | `open` 传 model / effort；仅 `turn_end` 前断流才关会话 |  |
| backend/src/app/api/chat.py | 010 | 改 | 透传 `history_id`，归档前检查活动会话 |  |
| backend/src/app/api/doctor.py | 004 | 新建 | `GET /api/doctor/probes` 能力清单 |  |
| backend/src/app/api/env.py | 005 | 新建 | `GET /api/env`、`GET /api/env/variable`、`GET /api/env/export`、`POST /api/env/open-editor` |  |
| backend/src/app/api/env.py | 024 | 修改 | 合并 Windows 与 WSL 环境变量并支持 WSL 密钥揭示 | `get_env_service()` |
| backend/src/app/api/env.py | 025 | 修改 | 增加本地认证保护的打开目录路由 | `open_environment_path()` |
| backend/src/app/api/health.py | 001 | 新建 | `GET /api/health` 返回 `{"status":"ok"}` |  |
| backend/src/app/api/history.py | 010 | 新建 | `/api/history` 列表、详情、归档、取消归档；Bearer 校验 |  |
| backend/src/app/api/packages.py | 018 | 新建 | 鉴权后的 `/api/packages` GET、全量刷新与单管理器重试 | `read_packages()` |
| backend/src/app/api/ports.py | 016 | 新建 | `GET /api/ports`，只做校验与转发 |  |
| backend/src/app/api/ports.py | 017 | 修改 | 新增 POST /api/ports/kill |  |
| backend/src/app/api/ports.py | 017d | 修改 | 注入 owner_port/WSL 探测；新增 /wsl-kill | `get_ports_service()`、`wsl_kill_process()` |
| backend/src/app/api/profiles.py | 004 | 新建 | Profile CRUD + CC Switch preview/import + 单条测试 |  |
| backend/src/app/api/system.py | 011 | 新建 | `GET /api/app/version` 与 `POST /api/app/shutdown` |  |
| backend/src/app/api/tool_config.py | 019 | 新建 | `GET /api/tool-config` 路由与依赖注入 | `get_tool_config_service()` / `get_tool_config()` |
| backend/src/app/api/workspaces.py | 009 | 新建 | 工作区目录浏览的 HTTP 入口 |  |
| backend/src/app/api/workspaces.py | 023 | 修改 | 新增 include_files 查询参数并透传 |  |
| backend/src/app/core/config.py | 001 | 新建 | 应用配置读取 |  |
| backend/src/app/core/config.py | 004 | 新建 | 应用设置里加数据根与 CC Switch DB 路径 |  |
| backend/src/app/core/dev_exit.py（待建） | 017d | 新建 | dev 模式让 reload 父进程一起退 | `request_process_group_interrupt()` |
| backend/src/app/core/errors.py | 004 | 新建 | `AppError` + 全局 handler（rules/backend 要求的第一次建） |  |
| backend/src/app/core/local_auth.py | 004 | 新建 | `runtime.json` 写 token/端口、单实例、Bearer 校验依赖（ADR-021） |  |
| backend/src/app/core/local_auth.py | 011 | 修改 | 端口范围常量与运行时复用判断的公共函数 |  |
| backend/src/app/core/paths.py | 004 | 新建 | `%LOCALAPPDATA%\patchbay` 根目录、`PATCHBAY_HOME` 覆盖、私有 `claude` 目录 |  |
| backend/src/app/core/paths.py | 010 | 改 | 增加 `history_dir` 与 `history_db`，并在 `ensure()` 建目录 |  |
| backend/src/app/core/paths.py | 011 | 修改 | 单实例锁文件等新增路径 |  |
| backend/src/app/core/paths.py | 017c | 修改 | 目录不可写时快速失败 + Windows 数据根回落 | `DataRootError` / `_probe_writable` / `choose_windows_root` / `write_text_atomic` / `ensure` |
| backend/src/app/core/platform_support.py | 017e | 新建 | 集中检查运行平台 | `ensure_supported_platform()` |
| backend/src/app/core/version.py | 011 | 新建 | `__version__` 单一来源与 `is_frozen()` |  |
| backend/src/app/dev.py | 013 | 新建 | 开发启动器：给 uvicorn 一个 Proactor 工厂，Windows 上 --reload 也能起子进程 |  |
| backend/src/app/dev.py | 017c | 修改 | dev 端口写进环境，runtime.json 端口与实际一致 | `main()` 里 uvicorn.run 之前 |
| backend/src/app/dev.py | 017d | 修改 | 标记 `PATCHBAY_DEV=1` | `main()` |
| backend/src/app/launcher.py | 011 | 新建 | 单实例、端口避让、日志、起 uvicorn、开浏览器 |  |
| backend/src/app/launcher.py | 012 | 修改 | POSIX 分支改用 `importlib.import_module("fcntl")`，与 msvcrt 分支对称，绕开 win32 下 typeshed 的属性守卫 |  |
| backend/src/app/main.py | 001 | 新建 | FastAPI 应用入口，挂载 `/api` 路由 |  |
| backend/src/app/main.py | 004 | 修改 | 注册 `{code,message}` 错误处理与 profiles 路由 |  |
| backend/src/app/main.py | 005 | 修改 | 注册 env 路由 |  |
| backend/src/app/main.py | 007 | 修改 | lifespan 关闭所有 chat 会话 |  |
| backend/src/app/main.py | 008 | 修改 | 挂 chat 路由，lifespan 启动/停止回收任务 |  |
| backend/src/app/main.py | 009 | 修改 | 注册 workspaces router |  |
| backend/src/app/main.py | 010 | 改 | 启动时构造 HistoryService、标记遗留 active、注入 ChatService 与 app.state |  |
| backend/src/app/main.py | 011 | 修改 | 版本号读 `version.py`、挂静态托管与 `/api/app` 路由 |  |
| backend/src/app/main.py | 016 | 修改 | 注册 ports 路由 |  |
| backend/src/app/main.py | 017d | 修改 | lifespan 起 dev 退出 watcher | `lifespan()` 内 `_watch_dev_shutdown` |
| backend/src/app/main.py | 017e | 修改 | 应用 lifespan 开始前拒绝不支持平台 | `lifespan()` |
| backend/src/app/main.py | 018 | 修改 | packages service 生命周期与 router 注册 | `lifespan()` / router includes |
| backend/src/app/main.py | 019 | 修改 | 挂载 tool-config 路由 | `include_router` 块（约 124-134 行） |
| backend/src/app/main.py | 024 | 修改 | Windows 生命周期注册 WSL 包探针 | `lifespan()` |
| backend/src/app/repositories/config_store.py | 004 | 新建 | `config.json` 原子读写，损坏给 `config_corrupt` |  |
| backend/src/app/repositories/history.py | 010 | 新建 | SQLite 建表/迁移/备份/损坏检测；conversation 与 message 的读写 |  |
| backend/src/app/repositories/package_probe.py | 018 | 新建 | 固定 argv 探测九种管理器并解析结果 | `PackageProbe.probe()` / manager parsers |
| backend/src/app/repositories/package_probe.py | 024 | 修改 | 固定 argv 的 WSL 包管理器探针与缓存 | `WslPackageProbe` |
| backend/src/app/repositories/port_probe.py | 016 | 新建 | psutil 的 OS 边界：抓监听 socket，逐 pid 读进程名与命令行，失败标受限 |  |
| backend/src/app/repositories/port_probe.py | 017 | 修改 | 采集 exe / 用户 / 父进程 / 启动时间 / 连接数 / 是否 Patchbay 进程 |  |
| backend/src/app/repositories/process_control.py | 017 | 新建 | 结束进程的 OS 边界：terminate → 2s → kill |  |
| backend/src/app/repositories/secrets.py | 004 | 新建 | Windows Credential Manager（ctypes `win32cred`）存取删，target `patchbay:profile:<id>` |  |
| backend/src/app/repositories/secrets.py | 017e | 修改 | 删除注释中的 macOS 支持暗示 | 模块文档 |
| backend/src/app/repositories/tool_config_probe.py | 019 | 新建 | 只读探测：JSON 文件读取、CC Switch provider 计数 | `read_json_file()` / `count_providers()` |
| backend/src/app/repositories/windows_env.py | 005 | 新建 | winreg 读 HKCU / HKLM 两套环境变量，固定 argv 打开系统对话框；非 Windows 空实现 |  |
| backend/src/app/repositories/windows_env.py | 025 | 修改 | 读取注册表类型并安全打开 PATH 目录 | `RawEnvVar` / `WindowsEnvSource` |
| backend/src/app/repositories/wsl_probe.py | 024 | 修改 | 发行版缓存、端口/环境变量读取与固定执行器 | `WslCliProbe` |
| backend/src/app/repositories/wsl_probe.py（待建） | 017d | 新建 | 调 wsl.exe 枚举发行版、解析 ss、在 WSL 内 kill | `WslCliProbe.snapshot()` / `kill()` |
| backend/src/app/schemas/chat.py | 007 | 新建 | 事件与会话的 Pydantic 模型 |  |
| backend/src/app/schemas/chat.py | 008 | 修改 | 新增 `turn_end`、`idle` 状态与请求/响应模型 |  |
| backend/src/app/schemas/chat.py | 009 | 修改 | `OpenChatSessionRequest` 与会话信息增加 model / effort |  |
| backend/src/app/schemas/chat.py | 010 | 改 | `ChatSessionInfo`/open 请求增加 `history_id`，恢复错误码扩展 |  |
| backend/src/app/schemas/chat.py | 014 | 修改 | 新增 ThinkingDelta 事件并进 ChatEvent 联合 |  |
| backend/src/app/schemas/env.py | 005 | 新建 | EnvScope / EnvVariable / PathEntry / 导出 / open-editor 的 Pydantic 模型 |  |
| backend/src/app/schemas/env.py | 024 | 修改 | Env scope 增加 source/distro 与 warnings | `EnvScope` / `EnvSnapshot` |
| backend/src/app/schemas/env.py | 025 | 修改 | 为变量与 PATH 条目补充重做页面所需的类型化元数据 | `PathEntry` / `EnvVariable` |
| backend/src/app/schemas/history.py | 010 | 新建 | 历史列表/详情/消息/归档响应的 Pydantic 模型 |  |
| backend/src/app/schemas/packages.py | 018 | 新建 | 包生态、管理器状态、包行与快照的 wire models | `PackageRow` / `PackagesSnapshot` |
| backend/src/app/schemas/packages.py | 024 | 修改 | 包行与生态快照增加 source/distro/warnings | `PackageRow` / `PackageEcosystemSnapshot` |
| backend/src/app/schemas/ports.py | 016 | 新建 | `PortRow` / `PortsSnapshot` 的 Pydantic 模型与协议、地址族枚举 |  |
| backend/src/app/schemas/ports.py | 017 | 修改 | PortRow 增详情与风险字段；新增 KillRequest / KillResult |  |
| backend/src/app/schemas/ports.py | 017d | 修改 | 新字段与 WSL 请求/结果模型 | `PortRow`、新增 `WslApp`/`WslKillRequest`/`WslKillResult` |
| backend/src/app/schemas/ports.py | 024 | 修改 | Port 行增加 source/distro/warnings | `PortRow` / `PortsSnapshot` |
| backend/src/app/schemas/profile.py | 004 | 新建 | Profile / ModelMap / Effort / 导入预览 / Doctor 报告的 Pydantic 模型 |  |
| backend/src/app/schemas/tool_config.py | 019 | 新建 | 只读工具配置快照的 wire 模型与枚举 | `ToolConfigSource` / `ToolConfigSnapshot` |
| backend/src/app/schemas/workspace.py | 009 | 新建 | 目录、父级、快捷入口的响应模型 |  |
| backend/src/app/schemas/workspace.py | 023 | 修改 | 条目增加 kind（dir/file），默认 dir 保持 009 兼容 |  |
| backend/src/app/services/cc_switch.py | 004 | 新建 | 只读 `cc-switch.db`：列 provider、`settings_config.env` → Profile 字段映射 |  |
| backend/src/app/services/chat.py | 007 | 新建 | ChatService：会话打开/发送/关闭、每会话 client 与锁 |  |
| backend/src/app/services/chat.py | 008 | 修改 | interrupt、resume、空闲回收、容量与断开清理 |  |
| backend/src/app/services/chat.py | 009 | 修改 | 保存 model / effort；已发 `turn_end` 的断流不再判 abandoned |  |
| backend/src/app/services/chat.py | 010 | 改 | 打开时建历史、发送时落用户消息、turn_end 落助手/工具、恢复用快照、暴露历史关联 |  |
| backend/src/app/services/chat.py | 013 | 修改 | 让该 AppError 原样冒泡，不被包成 chat_open_failed |  |
| backend/src/app/services/chat_events.py | 007 | 新建 | SDK 消息到 ChatEvent 的归一 |  |
| backend/src/app/services/chat_events.py | 014 | 修改 | 把 SDK 的 thinking_delta 归一成事件 |  |
| backend/src/app/services/chat_guard.py | 007 | 新建 | 保护路径、Bash 命令判定、PreToolUse hook、disallowed_tools |  |
| backend/src/app/services/chat_process.py | 007 | 新建 | Windows Job Object 与 POSIX 进程组兜底 |  |
| backend/src/app/services/chat_process.py | 013 | 修改 | 连接前检查当前事件循环是否支持子进程，不支持就抛可读的 AppError |  |
| backend/src/app/services/chat_process.py | 017e | 修改 | 将 `/proc` 回退描述为通用 POSIX 回退 | `_ps_children()` |
| backend/src/app/services/doctor.py | 004 | 新建 | 四项探测 + 保护探测，SDK 常驻 client，超时与并发锁 |  |
| backend/src/app/services/env_vars.py | 005 | 新建 | 排序、密钥判定与打码、PATH 拆条与展开、导出、reveal / open-editor 规则 |  |
| backend/src/app/services/env_vars.py | 024 | 修改 | 合并 Windows 与逐发行版 WSL 环境变量 | `EnvVarsService.snapshot()` |
| backend/src/app/services/env_vars.py | 025 | 修改 | 安全展开密钥引用并生成限时 PATH 元数据 | `_lookup()` / `_bounded_isdir()` / `split_path()` |
| backend/src/app/services/history.py | 010 | 新建 | 历史业务规则：快照、归档、状态迁移、只读降级、回放数据组装 |  |
| backend/src/app/services/packages.py | 018 | 新建 | 并发采集、局部降级、排序与 60s 缓存 | `PackagesService.snapshot()` |
| backend/src/app/services/packages.py | 024 | 修改 | 合并 Windows 与逐发行版包快照并隔离失败 | `PackagesService._add_wsl()` |
| backend/src/app/services/port_risk.py | 017 | 新建 | 风险三档判定：身份、系统目录、服务宿主、端口提示表 |  |
| backend/src/app/services/port_risk.py | 017d | 修改 | restricted 降 caution；新增 WSL 内层进程判定 | `evaluate()`、新增 `evaluate_wsl()` |
| backend/src/app/services/ports.py | 016 | 新建 | 排序、过滤非法端口、探针失败的 503 归一 |  |
| backend/src/app/services/ports.py | 017 | 修改 | 列表逐行定档；结束前按 pid + create_time 复核再执行 |  |
| backend/src/app/services/ports.py | 017d | 修改 | 自身端口标记、relay 映射、受限可结束、WSL 结束 | `snapshot()`、`kill()`、新增 `kill_wsl()` |
| backend/src/app/services/ports.py | 024 | 修改 | 合并 Windows 与逐发行版监听端口 | `PortsService.snapshot()` |
| backend/src/app/services/registry.py | 004 | 新建 | Profile CRUD、默认唯一、按 `source_id` 去重、删除级联清 secret |  |
| backend/src/app/services/resolver.py | 004 | 新建 | Profile → 子进程 env（清继承变量、单 header、模型/强度映射、私有 config dir） |  |
| backend/src/app/services/resolver.py | 007 | 修改 | 继承环境改为白名单 |  |
| backend/src/app/services/resolver.py | 009 | 修改 | 环境变量按 model / effort 覆盖值注入 |  |
| backend/src/app/services/tool_config.py | 019 | 新建 | 工具注册表 + cwd 解析 + 脱敏/裁剪 | `ClaudeCodeAdapter.sources()` / `ToolConfigService.snapshot()` |
| backend/src/app/services/workspace_browser.py | 009 | 新建 | 列子目录、父级、快捷入口与错误归一 |  |
| backend/src/app/services/workspace_browser.py | 023 | 修改 | list_directory 支持 include_files，目录在前、同类按 casefold 排序 |  |
| backend/src/app/static.py | 011 | 新建 | 前端 `dist` 解析、SPA fallback、缓存头与防穿越 |  |
| backend/tests/support.py | 005 | 新建 | 两个测试文件共用的 FakeEnvSource（可注入读失败 / 拉起失败） |  |
| backend/tests/support.py | 008 | 修改 | 抽出可复用的 fake registry / client / 消息构造器 |  |
| backend/tests/support.py | 009 | 修改 | 测试 Profile 可配置 model_map，供覆盖用例使用 |  |
| backend/tests/support.py | 010 | 改 | 增加历史场景开关，注入真实 HistoryService |  |
| backend/tests/support.py | 025 | 修改 | 为 API 测试假环境源提供打开目录边界 | `FakeEnvSource.open_path()` |
| backend/tests/test_app_api.py | 011 | 新建 | 版本号、鉴权、shutdown、版本与 pyproject 一致 |  |
| backend/tests/test_build_win.py | 011 | 新建 | 构建参数、zip 命名、非 Windows 拒绝的纯函数测试 |  |
| backend/tests/test_cc_switch_import.py | 004 | 新建 | 两类 auth 样本、`*_NAME` 忽略、DB 哈希不变（fixture 库） |  |
| backend/tests/test_chat_api.py | 008 | 新建 | SSE 帧、HTTP 状态、鉴权与校验 |  |
| backend/tests/test_chat_api.py | 009 | 修改 | 覆盖 open 请求的 model / effort 与错误码 |  |
| backend/tests/test_chat_events.py | 007 | 新建 | 事件序列与字段归一 |  |
| backend/tests/test_chat_events.py | 014 | 修改 | thinking 映射的契约测试 |  |
| backend/tests/test_chat_guard.py | 007 | 新建 | 保护路径/Bash 判定/hook 拒绝 |  |
| backend/tests/test_chat_history.py | 010 | 新建 | 聊天写入历史、恢复快照、失败只读、追加同一条记录 |  |
| backend/tests/test_chat_loop.py | 012 | 修改 | 用显式构造的 Selector 循环替掉宿主默认循环，Windows 上也能验证「win32 拒 Selector」 |  |
| backend/tests/test_chat_loop.py | 013 | 新建 | 循环检查（win32/Linux 两支）与工厂返回值的单测 |  |
| backend/tests/test_chat_loop.py | 017e | 修改 | 移除 Darwin 作为受支持平台的测试断言 | POSIX loop 用例 |
| backend/tests/test_chat_process.py | 007 | 新建 | Job Object 真实 spawn（Windows）与进程组兜底 |  |
| backend/tests/test_chat_service.py | 007 | 新建 | 会话生命周期、并发、关闭、成本透出 |  |
| backend/tests/test_chat_service.py | 008 | 修改 | interrupt、resume、回收、容量、断开与错误归一 |  |
| backend/tests/test_chat_service.py | 009 | 修改 | 覆盖 spawn / resume 的生效值与非法模型 |  |
| backend/tests/test_config_store.py | 004 | 新建 | 缺失/损坏/并发/原子写 |  |
| backend/tests/test_dev_exit.py（待建） | 017d | 新建 | dev watcher 只发一次组信号、打包不触发 | — |
| backend/tests/test_doctor.py | 004 | 新建 | 四项探测结构、保护 deny、超时/无凭据/忙碌（假 SDK） |  |
| backend/tests/test_env_api.py | 005 | 新建 | 真实路由的鉴权、响应形状、错误体、依赖注入假 source |  |
| backend/tests/test_env_api.py | 024 | 修改 | WSL scope、密钥遮罩与失败降级测试 | 新增 env API 用例 |
| backend/tests/test_env_api.py | 025 | 修改 | 验证目录打开路由与参数边界 | 新增 open-path 用例 |
| backend/tests/test_env_vars.py | 005 | 新建 | 假 env source 测打码 / PATH / 导出 / reveal / open-editor 回退 |  |
| backend/tests/test_env_vars.py | 025 | 修改 | 验证元数据、PATH 分隔符与限时未知状态 | PATH 与快照用例 |
| backend/tests/test_health.py | 001 | 新建 | health 端点测试 |  |
| backend/tests/test_history_api.py | 010 | 新建 | 列表过滤、详情、404、401、归档 409 |  |
| backend/tests/test_history_repository.py | 010 | 新建 | 建表、迁移、备份、损坏、幂等归档 |  |
| backend/tests/test_history_service.py | 010 | 新建 | 快照、用户消息即时落盘、turn_end 合并、遗留状态 |  |
| backend/tests/test_launcher.py | 011 | 新建 | 端口选择、单实例锁、浏览器等待、显式端口失败 |  |
| backend/tests/test_local_auth.py | 004 | 新建 | 无/错 token 返回 401、`runtime.json` 缺失与损坏、端口避让 |  |
| backend/tests/test_packages_api.py | 018 | 新建 | 覆盖响应结构、鉴权、缓存、截止时间、强制刷新与单管理器重试 | endpoint behavior |
| backend/tests/test_packages_api.py | 024 | 修改 | 包来源分组、同名保留与失败测试 | 新增 package API 用例 |
| backend/tests/test_packages_probe.py | 018 | 新建 | 覆盖九类管理器解析、缺失、超时、固定 argv 与局部错误 | probe behavior |
| backend/tests/test_packages_probe.py | 024 | 修改 | WSL npm 固定 argv 与来源标记测试 | `test_wsl_npm_probe_uses_fixed_argv_and_marks_source` |
| backend/tests/test_paths.py | 017c | 新建 | 原子写、不可写报错、回落三情形 | `test_write_text_atomic_*` / `test_choose_windows_root_*`（7 例） |
| backend/tests/test_platform_support.py | 017e | 新建 | 覆盖支持平台与拒绝平台及 lifespan 拒绝 | 平台校验用例 |
| backend/tests/test_port_risk.py | 017 | 新建 | 判定表逐条用例 |  |
| backend/tests/test_port_risk.py | 017d | 修改 | 断言受限→caution，保留身份类 blocked | `test_restricted_details_are_caution` |
| backend/tests/test_ports_api.py | 016 | 新建 | 假探针覆盖排序、受限行、空列表、探针失败 503、未授权 401 |  |
| backend/tests/test_ports_api.py | 017 | 修改 | 新字段、kill 的 403 / 409 / 200 / 幂等 / 401 |  |
| backend/tests/test_ports_api.py | 017d | 修改 | 受限可结束、自身 403、WSL 结束契约 | kill 相关用例、新增 wsl 用例 |
| backend/tests/test_ports_api.py | 024 | 修改 | 多发行版端口与失败降级测试 | 新增 ports API 用例 |
| backend/tests/test_ports_probe.py | 016 | 新建 | 真实 socket 集成：TCP listen / UDP bind 能被探针看到，pid 正确 |  |
| backend/tests/test_ports_probe.py | 017 | 修改 | 真实子进程监听 → 详情字段 → 结束 → 端口消失 |  |
| backend/tests/test_ports_probe.py | 017c | 修改 | 用户名断言用 bare_user 归一 | `test_row_carries_the_fields_the_drawer_shows` |
| backend/tests/test_ports_probe.py | 017d | 未改 | relay 行字段随 schema 默认值，原断言兼容 | — |
| backend/tests/test_profiles_api.py | 004 | 新建 | 每个端点的 httpx 用例、错误体形状、T11 只读来源 SHA256 回归 |  |
| backend/tests/test_registry.py | 004 | 新建 | CRUD、默认回落、去重、级联删 secret |  |
| backend/tests/test_resolver.py | 004 | 新建 | 三个 auth_kind、残留变量清理、模型/强度映射 |  |
| backend/tests/test_resolver.py | 007 | 修改 | 白名单行为 |  |
| backend/tests/test_resolver.py | 009 | 修改 | 覆盖 model / effort 的环境变量覆盖 |  |
| backend/tests/test_secrets.py | 004 | 新建 | Credential Manager 存取删（Windows 外 skip 不用 `.skip` 装饰器） |  |
| backend/tests/test_static.py | 011 | 新建 | 静态托管、SPA fallback、API 隔离、缺 dist 的测试 |  |
| backend/tests/test_tool_config_api.py | 019 | 新建 | API 契约：鉴权、四行顺序、cwd 来源、脱敏、部分失败 | fixture + 各 `test_*` |
| backend/tests/test_tool_config_probe.py | 019 | 新建 | 探针单测：缺失/坏 JSON/超大/CC Switch | 各 `test_*` 函数 |
| backend/tests/test_workspaces_api.py | 009 | 新建 | 工作区 API 的正常、非法、权限与 token 用例 |  |
| backend/tests/test_workspaces_api.py | 023 | 修改 | 覆盖 include_files 的文件/目录/排序与默认隐藏 |  |
| backend/tests/test_wsl_probe.py | 024 | 修改 | 发行版缓存、端口来源与受限行测试 | 新增 WSL probe 用例 |
| backend/tests/test_wsl_probe.py（待建） | 017d | 新建 | 假 runner 解析/缓存/未识别/超时 | — |
| backend/uv.lock | 001 | 新建 | 依赖锁文件 |  |
| backend/uv.lock | 004 | 修改 | 锁 SDK 版本与自带 binary |  |
| backend/uv.lock | 016 | 修改 | 依赖锁同步 |  |
| docs/guides/env-vars.md | 005 | 新建 | 环境变量修改教程：备份、系统对话框步骤、生效范围、PATH 风险 |  |
| docs/guides/scaffold.md | 017b | 新建 | 骨架文档优化版（代码块与仓库同步） | §3.1-§3.3、§4.5/§4.6/§4.11/§4.16、§6 |
| docs/guides/windows-runbook.md | 017c | 新建 | WSL→Windows 同步与起服务全流程 | 全文六步 |
| docs/plan/decision-log.md | 001 | 新建 | ADR 决策日志 |  |
| docs/plan/decision-log.md | 002 | 修改 | ADR-019 CLI 契约 + ADR-020 v7 运行时边界 |  |
| docs/plan/decision-log.md | 003 | 修改 | 如实测需要，补 ADR-020 备注 |  |
| docs/plan/decision-log.md | 004 | 修改 | ADR-021/022/023 补 004 已交付状态 |  |
| docs/plan/decision-log.md | 007 | 修改 | 记录 007 的 env/成本/Job 决策 |  |
| docs/plan/decision-log.md | 008 | 修改 | ADR-026：008 的六项拍板与理由 |  |
| docs/plan/decision-log.md | 009 | 修改 | 新增 ADR-027（009 五项拍板）与 ADR-028（会话 id / 断流语义） |  |
| docs/plan/decision-log.md | 010 | 改 | 增补 ADR-029（归档优先 + 恢复策略） |  |
| docs/plan/decision-log.md | 011 | 修改 | 新增 ADR-030，ADR-024 第 5 条加延后注 |  |
| docs/plan/decision-log.md | 016 | 修改 | 新增 ADR-031：端口 / 环境变量 / 全局包都覆盖 WSL 发行版 |  |
| docs/plan/decision-log.md | 016b | 修改 | 记录 017 详情 / 释放的决策（ADR-032） |  |
| docs/plan/decision-log.md | 017b | 改 | 顶部索引覆盖全部 ADR | 第 7-16 行索引块 |
| docs/plan/file-map.md | 001 | 新建 | 由 `map.py` 自动生成的总索引，勿手改 |  |
| docs/plan/file-map.md | 003 | 自动生成 | `map.py` 合并本卡文件表 |  |
| docs/plan/file-map.md | 004 | 自动生成 | `map.py` 合并本卡文件表 |  |
| docs/plan/file-map.md | 005 | 自动生成 | `map.py` 合并本卡文件表 |  |
| docs/plan/file-map.md | 006 | 修改 | map.py 合并本卡文件表（自动生成） |  |
| docs/plan/file-map.md | 007 | 修改 | map.py 合并本卡文件表（自动生成） |  |
| docs/plan/file-map.md | 008 | 修改 | map.py 合并本卡文件表（自动生成） |  |
| docs/plan/file-map.md | 010 | 改 | `map.py` 自动重建文件地图 |  |
| docs/plan/file-map.md | 011 | 修改 | `map.py` 自动重建 |  |
| docs/plan/file-map.md | 012 | 修改 | `map.py` 自动重建（316 → 317 行） |  |
| docs/plan/file-map.md | 013 | 修改 | map.py 自动重建（本卡新增的 7 行） |  |
| docs/plan/file-map.md | 014 | 修改 | map.py 自动重建 |  |
| docs/plan/file-map.md | 015 | 修改 | `map.py` 自动重建 |  |
| docs/plan/file-map.md | 016 | 修改 | `map.py` 自动重建 |  |
| docs/plan/file-map.md | 016b | 自动生成 | map.py 合并本卡文件表 |  |
| docs/plan/file-map.md | 017 | 自动生成 | map.py 合并本卡文件表 |  |
| docs/plan/file-map.md | 017d | 修改 | `map.py` 生成 | — |
| docs/plan/file-map.md | 017e | 修改 | `map.py` 生成 | — |
| docs/plan/file-map.md | 018 | 修改 | `map.py` 自动重建 | 018 路径行 |
| docs/plan/file-map.md | 019 | 修改 | `scripts/map.py` 重新生成 | 自动生成 |
| docs/plan/file-map.md | 020 | 修改 | 由 `scripts/map.py` 更新任务卡地图 | 自动生成 |
| docs/plan/file-map.md | 021 | 修改 | 由 `scripts/map.py` 更新任务卡地图 | 自动生成 |
| docs/plan/file-map.md | 022 | 修改 | 收卡时由脚本重建任务卡地图 | 自动生成 |
| docs/plan/file-map.md | 023 | 修改 | `map.py` 自动重建（并入本卡 12 行文件表） |  |
| docs/plan/file-map.md | 024 | 修改 | 重建任务文件地图 | map.py 自动生成 |
| docs/plan/file-map.md | 025 | 修改 | 由 `scripts/map.py` 更新任务卡地图 | 自动生成 |
| docs/plan/frontend-plan.md | 001 | 新建 | 前端 IA / 线框 / tokens 三章 |  |
| docs/plan/frontend-plan.md | 002 | 修改 | v7 权限/配置边界的 UI 说明 |  |
| docs/plan/frontend-plan.md | 004 | 修改 | 标注 `/config` 是 004 自测页、006 收进抽屉 |  |
| docs/plan/frontend-plan.md | 007 | 修改 | T10 断点从 1200px 调到 900px，125% 缩放仍三列 |  |
| docs/plan/plan.md | 001 | 新建 | 总计划、里程碑、覆盖矩阵、待拍板（替代 test-plan.md） |  |
| docs/plan/plan.md | 002 | 修改 | v7 全功能/SDK 常驻/全局 AI 配置保护 |  |
| docs/plan/plan.md | 003 | 修改 | 修正 F-01 锚点、记录 002/003 状态 |  |
| docs/plan/plan.md | 004 | 修改 | 004 标记已交付、下一张 005/006 |  |
| docs/plan/plan.md | 005 | 修改 | 005 标记已交付、下一张 006 |  |
| docs/plan/plan.md | 006 | 修改 | 标记 006 交付、下一张 007 |  |
| docs/plan/plan.md | 011 | 修改 | 011 行改写、补 012 行、合计与 F-09 同步 |  |
| docs/plan/plan2.md | 016 | 修改 | 用户要求在 016 内补 WSL 数据源：F2-06 / Q23 / D2-14 / 024 / P-6（ADR-031） |  |
| docs/plan/plan2.md | 017d | 修改 | 记录 017d（F2-08 / D2-17–19 / 里程碑），纳入 scope | §1、§4、§8、§10 |
| docs/release/manual-e2e.md | 011 | 新建 | 5 分钟手动验收剧本与记录表 |  |
| docs/spikes/chat-runtime.md | 002 | 新建 | 六项 CLI 实验 + §8 v7 SDK 常驻/配置保护契约 |  |
| docs/spikes/chat-runtime.md | 003 | 修改 | 追加 §9 SDK 常驻/保护/进程树实测 |  |
| docs/superpowers/plans/2026-12-09-core-flow.md | 020 | 新建 | 本卡分步实现计划 | Tasks 1–2 |
| docs/superpowers/plans/2026-12-12-wsl-data-source.md | 024 | 新建 | 保存 024 执行计划与任务切分 | 任务拆分与验收 |
| docs/superpowers/plans/2026-12-13-env-redesign.md | 025 | 新建 | 记录按测试先行的实现任务 | 实施任务 |
| docs/superpowers/specs/2026-12-13-env-redesign-design.md | 025 | 新建 | 记录方案取舍与 UI/数据约束 | 设计 |
| frontend/index.html | 001 | 新建 | Vite 入口 HTML |  |
| frontend/index.html | 006 | 修改 | 中文 lang + Patchbay title |  |
| frontend/package.json | 001 | 新建 | 前端依赖与脚本（type-check / lint / vitest） |  |
| frontend/package.json | 006 | 修改 | 加 lucide-vue-next 依赖 |  |
| frontend/package.json | 009 | 修改 | 增加 marked、dompurify 依赖 |  |
| frontend/pnpm-lock.yaml | 006 | 修改 | 同步依赖锁 |  |
| frontend/pnpm-lock.yaml | 009 | 修改 | 锁定新增前端依赖 |  |
| frontend/src/App.vue | 001 | 新建 | 根组件 |  |
| frontend/src/App.vue | 006 | 修改 | 套上 AppShell |  |
| frontend/src/__tests__/AiView.spec.ts | 006 | 新建 | 空态、禁用输入、配置入口 |  |
| frontend/src/__tests__/AiView.spec.ts | 007 | 修改 | T10：三列结构与顶栏归属断言 |  |
| frontend/src/__tests__/AiView.spec.ts | 009 | 修改 | 新空态、工作区与发送可用性断言 |  |
| frontend/src/__tests__/AiView.spec.ts | 010 | 改 | 恢复横幅、刷新回填、后端重启后空白 |  |
| frontend/src/__tests__/AiView.spec.ts | 015 | 修改 | 无默认配置显示向导、跳过不持久化（原「旧空态」用例结构替换） |  |
| frontend/src/__tests__/AiView.spec.ts | 020 | 修改 | 覆盖连接中、流式等待、失败恢复的可见行为 | `it()` |
| frontend/src/__tests__/App.spec.ts | 001 | 新建 | 首页渲染测试 |  |
| frontend/src/__tests__/App.spec.ts | 006 | 修改 | 重写 / → /ai 的壳测试 |  |
| frontend/src/__tests__/App.spec.ts | 015 | 修改 | 壳层用例原断言旧空态文案，改为断言向导渲染（结构变化，非放宽） |  |
| frontend/src/__tests__/ChatStore.spec.ts | 009 | 新建 | chat store 的会话打开、流式、工具卡、停止、重试、401 与多轮 |  |
| frontend/src/__tests__/ChatStore.spec.ts | 010 | 改 | 历史 id 透传、活动会话存取、继续发送 |  |
| frontend/src/__tests__/ChatStore.spec.ts | 014 | 修改 | thinking 事件落库断言 |  |
| frontend/src/__tests__/ChatStore.spec.ts | 020 | 修改 | 覆盖工具调用中断后的失败状态 | `it()` |
| frontend/src/__tests__/ChatStream.spec.ts | 009 | 新建 | SSE 分帧、CRLF、坏 JSON、401 与提前结束 cancel |  |
| frontend/src/__tests__/ComposerBar.spec.ts | 009 | 新建 | 发送键、锁定态与 @ 插入 |  |
| frontend/src/__tests__/ComposerBar.spec.ts | 023 | 修改 | 新行为：打开选择器并插入 `@src/a.ts `；无工作区时按钮禁用 |  |
| frontend/src/__tests__/ConfigDrawer.spec.ts | 006 | 新建 | 抽屉打开 / 关闭、2.2 内容 |  |
| frontend/src/__tests__/ConfigDrawer.spec.ts | 022 | 修改 | 验证抽屉关闭和脏编辑放弃确认 | `asks to discard dirty edits before closing` |
| frontend/src/__tests__/ConfigView.spec.ts | 004 | 新建 | 列表渲染、token 不回显、导入多选、测试状态 |  |
| frontend/src/__tests__/ConfigView.spec.ts | 015 | 未改 | 抽组件后 7 例原样跑绿，选择器未动 |  |
| frontend/src/__tests__/ConfigView.spec.ts | 022 | 修改 | 验证星标、来源摘要、鉴权、导入、删除和脏边界 | `ConfigView` describe |
| frontend/src/__tests__/ConfigView.spec.ts | 023 | 修改 | 标签切换、无鉴权隐藏、无鉴权保存不带 secret |  |
| frontend/src/__tests__/EnvView.spec.ts | 005 | 新建 | 两个 scope、打码、reveal、复制、PATH chips、open-editor 回退、导出 |  |
| frontend/src/__tests__/EnvView.spec.ts | 024 | 修改 | WSL scope 与 warning 页面测试 | 新增 EnvView 用例 |
| frontend/src/__tests__/EnvView.spec.ts | 025 | 修改 | 覆盖搜索、筛选、行详情与密钥安全交互 | `EnvView` 行为用例 |
| frontend/src/__tests__/FilePicker.spec.ts | 023 | 新建 | 列表、过滤、下钻、相对路径、根目录上级禁用 |  |
| frontend/src/__tests__/HistoryStore.spec.ts | 010 | 新建 | 筛选、归档幂等、恢复失败状态 |  |
| frontend/src/__tests__/HistoryView.spec.ts | 010 | 新建 | 列表/空态/归档/只读降级/继续跳转 |  |
| frontend/src/__tests__/MarkdownBody.spec.ts | 009 | 新建 | Markdown 渲染与 XSS 清洗 |  |
| frontend/src/__tests__/NavRail.spec.ts | 006 | 新建 | 56 / 200、aria、设置入口 |  |
| frontend/src/__tests__/NavRail.spec.ts | 016 | 修改 | 断言五项顺序与 href |  |
| frontend/src/__tests__/NavRail.spec.ts | 017d | 修改 | 退出按钮与确认调用 | 新增用例 |
| frontend/src/__tests__/OnboardingWizard.spec.ts | 015 | 新建 | 向导四分支：手动新建校验、CC Switch 导入补 key、Doctor 只展示、无候选回退 |  |
| frontend/src/__tests__/PackagesView.spec.ts | 018 | 新建 | 覆盖筛选、搜索、复制、状态、全页刷新与单管理器重试 | page behavior |
| frontend/src/__tests__/PackagesView.spec.ts | 024 | 修改 | WSL 包 badge 与 warning 页面测试 | 新增 PackagesView 用例 |
| frontend/src/__tests__/PortsView.spec.ts | 016 | 新建 | 列表渲染、筛选、空态、错误、刷新防重入 |  |
| frontend/src/__tests__/PortsView.spec.ts | 016b | 修改 | 断言状态点与完整 title，替换受限徽章用例 |  |
| frontend/src/__tests__/PortsView.spec.ts | 017 | 修改 | 抽屉 / 确认 / 结束 / 失败用例 |  |
| frontend/src/__tests__/PortsView.spec.ts | 017d | 修改 | 受限黄点/徽标、自身/WSL 流程 | 状态点与 kill 用例 |
| frontend/src/__tests__/PortsView.spec.ts | 024 | 修改 | WSL port badge 与 warning 页面测试 | 新增 PortsView 用例 |
| frontend/src/__tests__/SettingsDrawer.spec.ts | 011 | 新建 | 版本/退出按钮的打包态与开发态测试 |  |
| frontend/src/__tests__/SettingsDrawer.spec.ts | 017d | 修改 | 退出按钮断言移除 | 第二/三例 |
| frontend/src/__tests__/StyleGuideView.spec.ts | 006 | 新建 | tokens、圆角与组件展示 |  |
| frontend/src/__tests__/Timeline.spec.ts | 014 | 新建 | 分组与答案选择的单测 |  |
| frontend/src/__tests__/TokenBootstrap.spec.ts | 011 | 新建 | fragment token 在路由前进入内存 |  |
| frontend/src/__tests__/TokenGate.spec.ts | 017c | 新建 | 粘贴框与 401 清 token 的三条行为 | 三个用例 |
| frontend/src/__tests__/ToolConfigView.spec.ts | 019 | 新建 | 页面行为测试 | 各 `it()` |
| frontend/src/__tests__/ToolLogo.spec.ts | 006 | 新建 | logo 加载失败回退 monogram |  |
| frontend/src/__tests__/WorkspacePicker.spec.ts | 009 | 新建 | 浏览、父级、最近工作区与选择 |  |
| frontend/src/api/app.ts | 011 | 新建 | `/api/app/version` 与 `shutdown` 的前端调用 |  |
| frontend/src/api/chat.ts | 009 | 新建 | 会话 HTTP 与 SSE 流解析；提前结束读取时 cancel 响应体 |  |
| frontend/src/api/chat.ts | 010 | 改 | open 请求增加 `history_id`，错误归一 |  |
| frontend/src/api/chat.ts | 014 | 修改 | ThinkingDeltaEvent 类型 |  |
| frontend/src/api/client.ts | 001 | 新建 | 统一请求封装与 `ApiError` 归一 |  |
| frontend/src/api/client.ts | 017c | 修改 | 401 时清 token 并标记未授权 | `requestJson` 的 `!response.ok` 分支 |
| frontend/src/api/env.ts | 005 | 新建 | Env 快照 / reveal / open-editor / export 的请求与类型 |  |
| frontend/src/api/env.ts | 024 | 修改 | 增加 Env source/distro/warnings 与 WSL reveal 查询 | `EnvScope` / `revealEnvVariable()` |
| frontend/src/api/env.ts | 025 | 修改 | 扩展响应类型并调用打开目录 API | `PathEntry` / `openEnvPath()` |
| frontend/src/api/history.ts | 010 | 新建 | 历史列表/详情/归档/取消归档的 fetch 封装 |  |
| frontend/src/api/packages.ts | 018 | 新建 | 包快照类型与 API 调用 / 错误归一，支持单管理器重试 | `fetchPackages()` |
| frontend/src/api/packages.ts | 024 | 修改 | 增加包 source/distro/warnings 类型 | package snapshot 类型 |
| frontend/src/api/ports.ts | 016 | 新建 | `/api/ports` 的类型与调用，错误归一为 ApiError |  |
| frontend/src/api/ports.ts | 017 | 修改 | 类型扩展 + killPortProcess |  |
| frontend/src/api/ports.ts | 017d | 修改 | WSL 类型与 `killWslProcess` | `PortRow`、`killWslProcess` |
| frontend/src/api/ports.ts | 024 | 修改 | 增加 Port source/distro/warnings 类型 | `PortRow` / `PortsSnapshot` |
| frontend/src/api/profiles.ts | 004 | 新建 | Profile / 导入 / Doctor 的请求与类型，错误转 `ApiError` |  |
| frontend/src/api/profiles.ts | 009 | 修改 | 导出 authHeaders，供 chat API 复用 |  |
| frontend/src/api/profiles.ts | 011 | 修改 | 启动时抓取 fragment token 的导出函数 |  |
| frontend/src/api/session.ts | 017c | 新建 | 401 的全局状态与订阅 | `markUnauthorized` / `onUnauthorizedChange` |
| frontend/src/api/toolConfig.ts | 019 | 新建 | 类型 + `fetchToolConfig()` | `fetchToolConfig` |
| frontend/src/api/workspaces.ts | 009 | 新建 | 工作区列表请求 |  |
| frontend/src/api/workspaces.ts | 023 | 修改 | 条目 kind 与 listWorkspaces(includeFiles) 参数 |  |
| frontend/src/assets/logos/claude.svg | 006 | 新建 | 本地单色工具 logo |  |
| frontend/src/components/chat/ChatBanner.vue | 009 | 新建 | 错误 / 提示横幅 |  |
| frontend/src/components/chat/ChatEmpty.vue | 009 | 新建 | 未选工作区与首条消息前的空态 |  |
| frontend/src/components/chat/ComposerBar.vue | 009 | 新建 | 输入、发送 / 停止 / 重试与锁定态 |  |
| frontend/src/components/chat/ComposerBar.vue | 020 | 修改 | 发送/连接中的可见状态与防重入 | `props.opening` / `onSubmit()` |
| frontend/src/components/chat/ComposerBar.vue | 023 | 修改 | @文件 按钮改为打开选择器并插入 `@相对路径`；无工作区/禁用/流式时禁用 |  |
| frontend/src/components/chat/FilePicker.vue | 023 | 新建 | 工作区根内浏览目录/文件、过滤、发出相对根的正斜杠路径 |  |
| frontend/src/components/chat/MarkdownBody.vue | 009 | 新建 | marked + DOMPurify 的助手消息渲染 |  |
| frontend/src/components/chat/MessageBubble.vue | 009 | 新建 | 用户 / 助手消息与工具卡片容器 |  |
| frontend/src/components/chat/MessageList.vue | 009 | 新建 | 消息列表与自动滚动 |  |
| frontend/src/components/chat/MessageList.vue | 014 | 修改 | 改成按 timeline 渲染 |  |
| frontend/src/components/chat/MessageList.vue | 020 | 修改 | 等待状态及单处轮次错误/恢复动作 | `showPending` / 轮次错误区域 |
| frontend/src/components/chat/ModelMenu.vue | 009 | 新建 | 按 Profile 分组的模型与强度选择；弹层右对齐、限宽、只纵向滚动 |  |
| frontend/src/components/chat/ProcessTrace.vue | 014 | 新建 | 折叠的过程区（思考 + 工具 + 中间文字）+ 回答 |  |
| frontend/src/components/chat/ToolCard.vue | 009 | 新建 | 工具调用折叠 / 展开与结果回填 |  |
| frontend/src/components/chat/WorkspacePicker.vue | 009 | 新建 | 目录浏览弹窗与最近工作区 |  |
| frontend/src/components/config/ConfigDrawer.vue | 006 | 新建 | 560px 配置抽屉外壳 |  |
| frontend/src/components/config/ConfigDrawer.vue | 022 | 修改 | 承载抽屉关闭拦截并把关闭请求交给配置视图 | `onClose()` / `requestClose` |
| frontend/src/components/config/ProfileForm.vue | 015 | 新建 | 从 ConfigView 抽出的配置表单：字段、校验、提交按钮，抽屉与向导共用 |  |
| frontend/src/components/config/ProfileForm.vue | 022 | 修改 | 移除表内默认入口并向父组件报告脏状态 | `emit('dirty')` / `watch(form)` |
| frontend/src/components/env/EnvPathEntries.vue | 025 | 新建 | 展示 PATH 摘要及条目表、复制与打开动作 | `summary()` / `existenceLabel()` |
| frontend/src/components/env/EnvScopePanel.vue | 005 | 新建 | 单个 scope 的表格、warnings 与空态 |  |
| frontend/src/components/env/EnvScopePanel.vue | 006 | 修改 | visually-hidden 的 1px 改用 --bw |  |
| frontend/src/components/env/EnvScopePanel.vue | 024 | 修改 | 显示 WSL 发行版来源 | `scopeLabel()` |
| frontend/src/components/env/EnvScopePanel.vue | 025 | 修改 | 渲染紧凑来源表与单行展开状态 | `expandedName` / table |
| frontend/src/components/env/EnvVarRow.vue | 005 | 新建 | 一行变量：打码、显示 / 隐藏、复制、PATH chips 与详情 |  |
| frontend/src/components/env/EnvVarRow.vue | 006 | 修改 | chip 的 999px 改用 --r-pill |  |
| frontend/src/components/env/EnvVarRow.vue | 025 | 修改 | 渲染紧凑变量行、值摘要和详情触发器 | 44px row / actions |
| frontend/src/components/env/EnvVariableDetails.vue | 025 | 新建 | 展示完整变量值、范围、注册表类型与展开值 | detail fields |
| frontend/src/components/env/TutorialDialog.vue | 005 | 新建 | 非 Windows / 打开失败时的教程弹窗 |  |
| frontend/src/components/history/HistoryList.vue | 010 | 新建 | 历史行、状态、日期、Profile·模型、继续按钮 |  |
| frontend/src/components/history/HistoryReplay.vue | 010 | 新建 | 只读消息流与工具卡片回放 |  |
| frontend/src/components/history/HistoryReplay.vue | 014 | 修改 | 回放复用同一套分组 |  |
| frontend/src/components/onboarding/OnboardingWizard.vue | 015 | 新建 | 三步向导：选 / 导入配置 → 补 key → 测试连接（只展示结果，不据其放行） |  |
| frontend/src/components/packages/PackagesTable.vue | 018 | 新建 | 包行表格与复制动作 | table rendering |
| frontend/src/components/packages/PackagesTable.vue | 024 | 修改 | 显示包来源 badge | `sourceLabel()` |
| frontend/src/components/ports/KillConfirmDialog.vue | 017 | 新建 | 结束进程二次确认框 |  |
| frontend/src/components/ports/KillConfirmDialog.vue | 017d | 修改 | WSL/DSH 警告文案 | `<template>` warning |
| frontend/src/components/ports/KillConfirmDialog.vue | 021 | 修改 | 包装统一危险确认组件并保留进程事实信息 | `Dialog` 替换为 `DangerConfirmDialog` |
| frontend/src/components/ports/PortDrawer.vue | 017 | 新建 | 右侧详情抽屉 |  |
| frontend/src/components/ports/PortDrawer.vue | 017d | 修改 | 主按钮文案/禁用、WSL 事实块 | `canKill()`、footer |
| frontend/src/components/ports/PortsTable.vue | 016 | 新建 | 六列表格、受限 badge、IPv6 方括号、命令行截断 |  |
| frontend/src/components/ports/PortsTable.vue | 016b | 修改 | 固定六列宽度、行首状态点、进程名独立省略、命令行 title |  |
| frontend/src/components/ports/PortsTable.vue | 017 | 修改 | 行可选中、三态状态点、选中高亮 |  |
| frontend/src/components/ports/PortsTable.vue | 017d | 修改 | 受限徽标、WSL 进程列 | `<td class="process">` |
| frontend/src/components/ports/PortsTable.vue | 024 | 修改 | 显示端口来源 badge | `sourceLabel()` |
| frontend/src/components/settings/SettingsDrawer.vue | 006 | 新建 | 偏好设置占位抽屉 |  |
| frontend/src/components/settings/SettingsDrawer.vue | 011 | 修改 | 显示版本号与「退出 Patchbay」 |  |
| frontend/src/components/settings/SettingsDrawer.vue | 017d | 修改 | 删退出按钮 | packaged 区块 |
| frontend/src/components/shell/AppShell.vue | 006 | 新建 | rail + 主内容布局 |  |
| frontend/src/components/shell/AppShell.vue | 017c | 修改 | 未授权时用 TokenGate 顶掉 RouterView | 模板 `shell-main`、`unlock()`、`epoch` |
| frontend/src/components/shell/AppTopbar.vue | 006 | 新建 | AI 顶栏：工具 / Profile / 模型 / 动作 |  |
| frontend/src/components/shell/AppTopbar.vue | 009 | 修改 | 显示工作区、启用新建、历史仍禁用 |  |
| frontend/src/components/shell/AppTopbar.vue | 010 | 改 | 启用 History 按钮并跳转 `/history` |  |
| frontend/src/components/shell/NavRail.vue | 006 | 新建 | 56 / 200 左导航与设置入口 |  |
| frontend/src/components/shell/NavRail.vue | 016 | 修改 | rail 从 2 项扩到 5 项 |  |
| frontend/src/components/shell/NavRail.vue | 017d | 修改 | rail-bottom 退出入口 | `.rail-bottom` |
| frontend/src/components/shell/QuitDialog.vue | 021 | 修改 | 包装统一危险确认组件并保留退出影响说明 | `Dialog` 替换为 `DangerConfirmDialog` |
| frontend/src/components/shell/QuitDialog.vue（待建） | 017d | 新建 | 通用退出确认 | — |
| frontend/src/components/shell/TokenGate.vue | 017c | 新建 | 粘贴 token 的最小表单 | `submit()` |
| frontend/src/components/shell/ToolLogo.vue | 006 | 新建 | 工具 logo + 加载失败 monogram 兜底 |  |
| frontend/src/components/shell/ToolRail.vue | 006 | 新建 | 200px 工具列，仅 Claude Code |  |
| frontend/src/components/toolconfig/ToolConfigTable.vue | 019 | 新建 | 来源表格 + 行内展开 + 原文切换 | `toggle()` / `toggleReveal()` / `displayContent()` |
| frontend/src/components/ui/Button.vue | 006 | 新建 | primary / ghost / danger + 图标按钮 |  |
| frontend/src/components/ui/DangerConfirmDialog.vue | 021 | 新建 | 危险操作统一居中的确认框和 busy/取消行为 | `DangerConfirmDialog` props / footer 插槽 |
| frontend/src/components/ui/Dialog.vue | 006 | 新建 | 遮罩 + 右侧抽屉 / 居中 |  |
| frontend/src/components/ui/Dialog.vue | 017 | 修改 | 新增 size="port" 抽屉宽度 |  |
| frontend/src/components/ui/Dialog.vue | 022 | 修改 | 接入配置抽屉宽度档位并保留关闭拦截接口 | `.dialog-config` / responsive media |
| frontend/src/components/ui/Field.vue | 006 | 新建 | label + input + 错误行 |  |
| frontend/src/components/ui/JsonViewer.vue | 019 | 新建 | 只读 JSON 展示：滚动 / 展开 / 复制 | `props.value` / `visibleText` / `copy()` |
| frontend/src/components/ui/PageHeader.vue | 021 | 新建 | 四个一级页共用的标题、徽标、说明和动作区 | `PageHeader` props / actions 插槽 |
| frontend/src/components/ui/PageState.vue | 021 | 新建 | 加载骨架、错误、空态和无匹配的共享状态壳 | `PageState` props / error/action 插槽 |
| frontend/src/main.ts | 001 | 新建 | 挂载 Vue 应用 |  |
| frontend/src/main.ts | 006 | 修改 | 引入 tokens.css |  |
| frontend/src/main.ts | 011 | 修改 | 路由初始化前调用 token 抓取 |  |
| frontend/src/modules/tools.ts | 006 | 新建 | 前端静态工具注册（仅 Claude Code） |  |
| frontend/src/router/index.ts | 001 | 新建 | 路由表 |  |
| frontend/src/router/index.ts | 004 | 修改 | 加 `/config` 路由 |  |
| frontend/src/router/index.ts | 005 | 修改 | 加 `/env` 路由 |  |
| frontend/src/router/index.ts | 006 | 修改 | / → /ai，收编 /env，去掉 /config 页面 |  |
| frontend/src/router/index.ts | 010 | 改 | 注册 `/history` 路由 |  |
| frontend/src/router/index.ts | 016 | 修改 | 加 `/ports`、`/packages`、`/tool-config` 三条路由 |  |
| frontend/src/router/index.ts | 018 | 修改 | `/packages` 使用 PackagesView 替换占位页 | `/packages` route |
| frontend/src/router/index.ts | 019 | 修改 | `/tool-config` 指向 ToolConfigView | import 第 3-10 行 / 路由 43-47 行 |
| frontend/src/stores/chat.ts | 009 | 新建 | 会话状态机；用 open 返回的 chat id，`turn_end` 后继续读到 EOF |  |
| frontend/src/stores/chat.ts | 010 | 改 | `historyId`、恢复/回填、活动会话持久化、继续发送 |  |
| frontend/src/stores/chat.ts | 020 | 修改 | 网络断流时统一完成失败轮次状态 | `runTurn()` |
| frontend/src/stores/chatEvents.ts | 009 | 新建 | SSE reducer；不把 CLI session id 覆盖 chat id |  |
| frontend/src/stores/chatEvents.ts | 010 | 改 | 从历史消息构建 transcript、恢复横幅数据 |  |
| frontend/src/stores/chatEvents.ts | 014 | 修改 | thinking 条目、按内容块切开文字、block 指针 |  |
| frontend/src/stores/chatEvents.ts | 020 | 修改 | 失败收尾时退出运行中的工具状态 | `failChatTurn()` |
| frontend/src/stores/history.ts | 010 | 新建 | 历史列表状态、筛选、详情加载、归档动作、恢复入口 |  |
| frontend/src/stores/profiles.ts | 004 | 新建 | 列表、默认、导入选择、测试状态的 Pinia store |  |
| frontend/src/stores/shell.ts | 006 | 新建 | rail / 配置 / 设置抽屉状态 |  |
| frontend/src/stores/workspaces.ts | 009 | 新建 | 当前工作区、目录列表、最近 5 个（localStorage） |  |
| frontend/src/style.css | 001 | 新建 | 全局样式 |  |
| frontend/src/styles/tokens.css | 006 | 新建 | tokens 唯一来源 + 旧变量兼容别名 |  |
| frontend/src/styles/tokens.css | 017 | 修改 | 新增 --port-drawer-w |  |
| frontend/src/styles/tokens.css | 019 | 修改 | 追加 `--row-h` / `--code-max-h` / 状态底色 / 时长 | 文件末尾 `:root` |
| frontend/src/styles/tokens.css | 022 | 修改 | 增加配置抽屉宽度与主从列表宽度档位 | `:root` token 区 |
| frontend/src/test/setup.ts | 017c | 新建 | Node 26 下补 localStorage/sessionStorage 垫片 | `createStorage()` |
| frontend/src/utils/timeline.ts | 014 | 新建 | 按用户消息分段，选出回答与过程项 |  |
| frontend/src/views/AiView.vue | 006 | 新建 | AI 三栏骨架、空态与禁用输入 |  |
| frontend/src/views/AiView.vue | 007 | 修改 | T10：顶栏移入对话列，工具列独立成列 |  |
| frontend/src/views/AiView.vue | 009 | 修改 | 组装空态、消息区、输入区与弹窗；发送即清空输入框，打开失败时恢复原文 |  |
| frontend/src/views/AiView.vue | 010 | 改 | 恢复横幅、刷新自动回填、新对话清理活动 id |  |
| frontend/src/views/AiView.vue | 014 | 修改 | 把 streaming 传给列表驱动 live 模式 |  |
| frontend/src/views/AiView.vue | 015 | 修改 | 无默认配置时在空态位置渲染向导，替代原三段空态；跳过只影响本次会话 |  |
| frontend/src/views/AiView.vue | 020 | 修改 | 将 store 流程状态接到对话 UI | `displayError` / `ComposerBar` / `MessageList` |
| frontend/src/views/AiView.vue | 023 | 修改 | 把当前工作区传给 ComposerBar |  |
| frontend/src/views/ComingSoonView.vue | 016 | 新建 | `/packages`、`/tool-config` 的共用占位页，018/019 替换 |  |
| frontend/src/views/ConfigView.vue | 004 | 新建 | `/config` 自测页：列表 / 编辑 / 导入 / 测试 |  |
| frontend/src/views/ConfigView.vue | 006 | 修改 | 改成配置抽屉内容，按 frontend-plan 2.2 重排 |  |
| frontend/src/views/ConfigView.vue | 015 | 修改 | 改用 ProfileForm，自身只留列表、导入与测试入口（711 → 496 行） |  |
| frontend/src/views/ConfigView.vue | 022 | 修改 | 重做主从布局、详情/编辑/导入/空态、星标默认与确认 | `ConfigMode` / `requestClose()` / `profile-row` |
| frontend/src/views/ConfigView.vue | 023 | 修改 | 凭据 label/占位符随鉴权方式变化，无鉴权隐藏且不提交 secret |  |
| frontend/src/views/EnvView.vue | 005 | 新建 | `/env` 页面：tab、搜索、导出、打开系统对话框、教程与错误态 |  |
| frontend/src/views/EnvView.vue | 006 | 修改 | tab 的 999px 改用 --r-pill |  |
| frontend/src/views/EnvView.vue | 021 | 修改 | 接入 PageHeader 和共享加载/错误状态 | `<PageHeader>` / `<PageState>` |
| frontend/src/views/EnvView.vue | 024 | 修改 | 展示 WSL scope 与 warning | Env snapshot 渲染 |
| frontend/src/views/EnvView.vue | 025 | 修改 | 完成工具条、过滤、揭示计时及刷新清理 | `filteredVariables` / `toggleReveal()` |
| frontend/src/views/HistoryView.vue | 010 | 新建 | `/history` 页面：列表 + 只读回放 + 归档切换 |  |
| frontend/src/views/HomeView.vue | 001 | 新建 | 首页，显示 `Health: ok` |  |
| frontend/src/views/PackagesView.vue | 018 | 新建 | 分类、管理器筛选、搜索、刷新、局部错误与单管理器重试 | `load()` / retry |
| frontend/src/views/PackagesView.vue | 021 | 修改 | 接入 PageHeader 和共享加载/错误/空态状态 | `<PageHeader>` / `<PageState>` |
| frontend/src/views/PackagesView.vue | 024 | 修改 | 合并生态来源并展示 warning | `visibleRows` / warning |
| frontend/src/views/PortsView.vue | 016 | 新建 | 页头、刷新、搜索与协议筛选、加载/空/错误/无匹配态 |  |
| frontend/src/views/PortsView.vue | 016b | 修改 | 去掉 72rem 宽度上限，页面撑满内容区 |  |
| frontend/src/views/PortsView.vue | 017 | 修改 | 行选中、抽屉、确认框、结束提示与刷新 |  |
| frontend/src/views/PortsView.vue | 017d | 修改 | 自身退出、WSL 结束分流与提示 | `requestKill()`、`confirmKill()` |
| frontend/src/views/PortsView.vue | 021 | 修改 | 接入 PageHeader 和共享加载/错误/空态状态 | `<PageHeader>` / `<PageState>` |
| frontend/src/views/PortsView.vue | 024 | 修改 | 展示 WSL 来源与 warning | ports snapshot 渲染 |
| frontend/src/views/StyleGuideView.vue | 006 | 新建 | tokens 与三个组件的自检页 |  |
| frontend/src/views/ToolConfigView.vue | 019 | 新建 | 页面：页头 / 工具切换 / 骨架 / 错误 / 空态 | `load()` / `activeTool` |
| frontend/src/views/ToolConfigView.vue | 021 | 修改 | 接入 PageHeader 和共享加载/错误/空态状态 | `<PageHeader>` / `<PageState>` |
| frontend/vite.config.ts | 001 | 新建 | dev server 与 `/api` 代理 |  |
| frontend/vitest.config.ts | 001 | 新建 | 前端单测配置 |  |
| frontend/vitest.config.ts | 017c | 修改 | 挂 setupFiles | `test.setupFiles` |
| rules/backend.md | 001 | 新建 | 后端分层（api → services → repositories）与接口约定 |  |
| rules/frontend.md | 001 | 新建 | 前端请求 / 状态 / 组件约束 |  |
| rules/git.md | 001 | 新建 | 提交粒度与消息格式 |  |
| rules/testing.md | 001 | 新建 | 测试顺序、只测行为、边界必须覆盖 |  |
| rules/testing.md | 017e | 修改 | 明确验收主机与平台支持边界 | 测试规则 |
| scripts/build_win.py | 011 | 新建 | Windows 前端构建 + PyInstaller onedir + zip + 校验 |  |
| scripts/check.py | 001 | 新建 | 一键验收，串起全部检查 |  |
| scripts/check.py | 012 | 修改 | 新增「异平台类型」步骤：本机平台之外再跑一遍 `mypy --platform` |  |
| scripts/check.py | 017b | 改 | 加 `--only` / `--quiet` | `run()`、`parse_args()`、`main()` 全文 54 行 |
| scripts/check.py | 017e | 修改 | macOS/未知主机拒绝运行验收 | `main()` |
| scripts/guards.py | 001 | 新建 | `scope` / `forbidden` / `spec` 三道门禁 |  |
| scripts/guards.py | 006 | 修改 | forbidden 增加 .vue/.css 的 px / hex 检查 |  |
| scripts/guards.py | 017b | 改 | 校验当前卡的关键位置列与实现要点节 | `check_task_card()` 222-258、新增 `file_map_header()` |
| scripts/map.py | 001 | 新建 | 合并各卡 `log.md` 生成 `docs/plan/file-map.md`（v2 追加） |  |
| scripts/map.py | 017b | 改 | 文件表多解析一列关键位置 | `parse_rows()` 34-52、`collect()` 59-76、`render()` 79-93 |
| scripts/spikes/003_sdk_spike.py | 003 | 新建 | 可重复的 SDK 实验脚本（describe / launch / t2b 路径边界 / t3 两轮 / t4 中断 / t5 续接 / t6 护栏 / t7 规则 / t8 进程树） |  |
| specs/003-agent-sdk-spike/log.md | 003 | 新建 | 本卡文件地图与消耗 |  |
| specs/003-agent-sdk-spike/spec.md | 003 | 新建 | 003 的 DoD、范围与验收记录 |  |
| specs/004-registry-doctor/log.md | 004 | 新建 | 本卡文件地图与消耗 |  |
| specs/004-registry-doctor/spec.md | 004 | 新建 | 004 的 DoD、范围与验收记录 |  |
| specs/005-env-vars/log.md | 005 | 新建 | 本卡文件地图与消耗 |  |
| specs/005-env-vars/spec.md | 005 | 新建 | 005 的 DoD、范围与验收记录 |  |
| specs/006-module-shell/log.md | 006 | 新建 | 本卡文件地图与消耗 |  |
| specs/006-module-shell/spec.md | 006 | 新建 | 006 的 DoD、范围与验收记录 |  |
| specs/007-sdk-chat-backend-a/log.md | 007 | 新建 | 本文件地图与消耗 |  |
| specs/007-sdk-chat-backend-a/spec.md | 007 | 新建 | 本卡范围、DoD 与验收记录 |  |
| specs/008-sdk-chat-backend-b/log.md | 008 | 新建 | 本文件地图与消耗 |  |
| specs/008-sdk-chat-backend-b/spec.md | 008 | 新建 | 本卡范围、DoD 与验收记录 |  |
| specs/009-chat-ui/log.md | 009 | 新建 | 本表 |  |
| specs/009-chat-ui/spec.md | 009 | 新建 | 本卡需求、边界与验收 |  |
| specs/010-history-resume/log.md | 010 | 新建 | 本文件地图与本卡消耗 |  |
| specs/010-history-resume/spec.md | 010 | 新建 | 本卡 DoD、范围、边界、不做 |  |
| specs/015-first-run-wizard/log.md | 015 | 新建 | 本卡文件地图与消耗 |  |
| specs/015-first-run-wizard/spec.md | 015 | 新建 | 本卡验收标准、scope、边界与验收记录 |  |
| specs/016-ports-page/log.md | 016 | 新建 | 本卡文件地图与消耗 |  |
| specs/016-ports-page/spec.md | 016 | 新建 | 本卡验收标准、scope、边界与验收记录 |  |
| specs/016b-ports-layout/log.md | 016b | 新建 | 本卡文件地图 |  |
| specs/016b-ports-layout/spec.md | 016b | 新建 | 本卡验收标准与记录 |  |
| specs/017-port-detail-release/log.md | 017 | 新建 | 本卡文件地图 |  |
| specs/017-port-detail-release/spec.md | 017 | 新建 | 本卡验收标准与记录 |  |
| specs/017c-windows-runtime/spec.md | 017d | 修改 | 计划文档注释补 017d 日期 | scope 注释行 |
| specs/017d-exit-wsl/log.md | 017d | 新建 | 本文件 | — |
| specs/017d-exit-wsl/spec.md | 017d | 新建 | 本卡验收与范围 | — |
| specs/017e-platform-policy/log.md | 017e | 新建 | 本文件 | — |
| specs/017e-platform-policy/spec.md | 017e | 新建 | 本卡验收与范围 | — |
| specs/018-global-packages/log.md | 018 | 新建 | 本文件与文件地图 | — |
| specs/018-global-packages/spec.md | 018 | 新建 | 本卡 DoD、边界、实现要点与验收记录 | — |
| specs/019-tool-config/log.md | 019 | 新建 | 本表 | — |
| specs/019-tool-config/spec.md | 019 | 新建 | 本卡需求与验收 | — |
| specs/020-core-flow/log.md | 020 | 新建 | 本卡文件地图 | — |
| specs/020-core-flow/spec.md | 020 | 新建 | 本卡目标、验收、范围与边界 | — |
| specs/021-consistency/log.md | 021 | 新建 | 本卡文件地图 | — |
| specs/021-consistency/spec.md | 021 | 新建 | 本卡目标、验收、范围与边界 | — |
| specs/022-config-drawer/log.md | 022 | 新建 | 本卡实际文件地图与消耗 | 全文件 |
| specs/022-config-drawer/spec.md | 022 | 新建 | 本卡目标、验收、范围与完整验收记录 | 全文件 |
| specs/023-composer-file-picker/log.md | 023 | 新建 | 本卡文件地图与消耗 |  |
| specs/023-composer-file-picker/spec.md | 023 | 新建 | 本卡需求、边界、验收记录 |  |
| specs/024-wsl-data-source/log.md | 024 | 修改 | 校正实际文件与消耗 | 本卡文件地图 |
| specs/024-wsl-data-source/spec.md | 024 | 修改 | 勾选 DoD并记录验收 | 本卡需求与验收 |
| specs/025-env-redesign/log.md | 025 | 新建 | 登记预测触及文件与关键位置 | 本卡文件地图 |
| specs/025-env-redesign/spec.md | 025 | 新建 | 定义 `/env` 重做目标、DoD、范围与验收记录 | 本卡需求 |
| specs/CURRENT | 003 | 修改 | 指向 003 |  |
| specs/CURRENT | 004 | 修改 | 指向 004 |  |
| specs/CURRENT | 005 | 修改 | 指向 005 |  |
| specs/CURRENT | 006 | 修改 | 指向 006 |  |
| specs/CURRENT | 007 | 修改 | 指向 007 |  |
| specs/CURRENT | 008 | 修改 | 指向 008 |  |
| specs/CURRENT | 009 | 修改 | 008 → 009 |  |
| specs/CURRENT | 010 | 改 | 指向 010 |  |
| specs/CURRENT | 011 | 修改 | 指向 011 |  |
| specs/CURRENT | 012 | 修改 | 指向 012 |  |
| specs/CURRENT | 014 | 修改 | 指向 014 |  |
| specs/CURRENT | 015 | 修改 | 指向 015 |  |
| specs/CURRENT | 016 | 修改 | 指向 016 |  |
| specs/CURRENT | 016b | 修改 | 指向 016b |  |
| specs/CURRENT | 017 | 修改 | 指向 017 |  |
| specs/CURRENT | 017d | 修改 | 指向 017d | — |
| specs/CURRENT | 017e | 修改 | 指向 017e | — |
| specs/CURRENT | 018 | 修改 | 指向 018 | — |
| specs/CURRENT | 019 | 修改 | 指向 019 | 单行 |
| specs/CURRENT | 020 | 修改 | 指向当前任务卡 020 | 单行 |
| specs/CURRENT | 021 | 修改 | 指向当前任务卡 021 | 单行 |
| specs/CURRENT | 022 | 修改 | 指向当前任务卡 022 | 单行 |
| specs/CURRENT | 023 | 修改 | 指向 023 |  |
| specs/CURRENT | 024 | 修改 | 当前卡切换到 024 | 单行目录名 |
| specs/CURRENT | 025 | 修改 | 指向当前任务卡 025 | 单行 |
| specs/_template/log.md | 017b | 改 | 文件表加「关键位置」列 | 表头 7-9 行 |
| specs/_template/spec.md | 017b | 改 | 加「实现要点」小节 | 全文 39 行 |
