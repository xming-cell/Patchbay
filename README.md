# Patchbay

本机 Claude Code 工作台：选工具和配置，在浏览器里直接对话；配置和历史都放在 Patchbay 自己的目录里。
不写工具原生配置；Profile 只注入 Patchbay 自己的 Claude 子进程；全局 AI 配置只读，普通文件可写。

> 当前状态：v1 功能已闭环（001–010、013、014），011 把它收成 Windows 便携包；下一步是 012 首跑向导。
> 计划见 `docs/plan/plan.md`，决策见 `docs/plan/decision-log.md`，前端三章见 `docs/plan/frontend-plan.md`。

## v1 目标

- 工具链检测：SDK 自带 Claude Code binary 的版本、路径、缺失项；系统 CLI 只作可选覆盖。
- Profile 接入：只接原生 Anthropic 兼容端点，保存 `base_url` / `auth_kind` / `auth_ref` / `model_map` / `effort`；Doctor 测对话、流式、真实 Write/Bash tool use、长上下文。
- 对话：选 Profile + 目录，启动常驻 Claude SDK client，流式展示，可停止；v1 全功能 Write/Edit/Bash，不做审批 UI；只保护全局 AI 配置。
- 环境变量：User / Machine 只读列表，PATH 拆条，密钥打码；提供「打开 Windows 环境变量」按钮和教程。
- 历史：本软件自己的 SQLite 会话记录；回放 + 继续对话，不读全局历史。
- 交付：Windows 上可双击的 exe + Setup 向导 + 手动 E2E。

v1 不做：写工具原生配置、OAuth/订阅登录、MCP/plugins/项目 settings 继承、进程管理器/卸载、
进程/端口/全局包面板、API 直连聊天、逐次权限审批。这些在 `plan.md` 的 v1.1 / v1.2 里。

运行时边界（ADR-020）：全功能 Write/Edit/Bash；只保护 `~/.claude`、`~/.claude.json`、CC Switch DB、env/注册表/PATH；只加载 user 设置；不继承全局/用户 MCP/plugins（MCP 默认全关）；只支持 Token/API key；
每会话常驻 Agent SDK client，空闲 disconnect、resume 接回；Doctor 的 tool use 用临时文件做真实写入/命令验证。

## 开发环境

- 后端：Python 3.12 + uv（`backend/`）
- 前端：Vue 3 + Vite + pnpm（`frontend/`）
- 平台支持：Windows 10/11 是产品运行目标；Linux 用于开发和 CI；macOS 不支持，也不纳入验收。
- 运行时前置：Windows 10/11；Claude Code binary 随 `claude-agent-sdk` 打包，
  不要求全局 Node/Claude。系统 CLI 只作可选覆盖。交付形态是便携 zip（见下节），不做安装器。

## 本地启动

```powershell
# 终端 1：后端
cd backend
uv sync
uv run python -m app.dev

# 终端 2：前端
cd frontend
pnpm install
pnpm dev
```

后端接口文档：`http://127.0.0.1:8000/docs`；前端：`http://localhost:5173`。

## Windows 便携版

构建只能在 Windows 上做（PyInstaller 不能交叉编译，SDK 自带的 `claude.exe` 也是 Windows 产物）：

```powershell
uv sync --group dev
uv pip install pyinstaller        # 构建期工具，不进运行时依赖
uv run --no-sync python scripts/build_win.py
```

> `--no-sync` 不能省：`uv run` 会按 `uv.lock` 同步环境，把没写进锁的 `pyinstaller` 清掉，
> 构建随即报 `ModuleNotFoundError: No module named 'PyInstaller'`（或直接跑
> `backend\.venv\Scripts\python.exe scripts\build_win.py`）。

产出 `dist/Patchbay/Patchbay.exe`（onedir）与 `dist/Patchbay-0.1.0-win64.zip`；2026-12-05 在
Windows 11 实测 onedir 约 440 MB、zip 约 202 MB，大头是 SDK 自带的 `claude.exe`（约 384 MB），
不是构建出错。日志在 `dist/build-win.log`。

- **使用**：解压到任意目录（含空格/中文也可以），双击 `Patchbay.exe`；程序自己在 17420–17429 里找端口、
  写 `runtime.json`，然后用 `#token=` 打开浏览器。没有黑框窗口，启动失败只进日志。
- **未签名**：首次运行会有 SmartScreen 提示，点「更多信息 → 仍要运行」；没有代码签名（ADR-030）。
- **数据与日志**：都在 `%LOCALAPPDATA%\patchbay`（`runtime.json`、`logs/app.log`、配置、`history.db`）；
  程序目录和数据目录分离，整个程序目录可以删。
- **升级**：退出 Patchbay，解压新 zip 到新目录，再双击新的 `Patchbay.exe`；数据不动，旧目录可删。
- **卸载**：删程序目录即可；要连数据一起删，再删 `%LOCALAPPDATA%\patchbay`（不自动清理）。
- **退出**：设置抽屉里的「退出 Patchbay」（只在打包版显示）；直接关浏览器不会停进程。
- **5 分钟剧本**：`docs/release/manual-e2e.md`（解压→双击→发一句话→Doctor→历史继续→退出）。

## 验收

```powershell
uv run python scripts/check.py
```

退出码 0 才算完成。规则见 `rules/`，任务卡见 `specs/`，交接状态见 `PROGRESS.md`。

Agent 的读取顺序写在 `AGENTS.md`：`specs/CURRENT` → 该卡 `spec.md` → 该卡 `log.md`
→ `PROGRESS.md` → 按需读 `rules/`。要查某个功能改了哪些文件，看自动生成的
`docs/plan/file-map.md`（`uv run python scripts/map.py` 重建）。