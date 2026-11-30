# Patchbay

本机 Claude Code 工作台：选工具和配置，在浏览器里直接对话；配置和历史都放在 Patchbay 自己的目录里。
不写工具原生配置；Profile 只注入 Patchbay 自己的 Claude 子进程；全局 AI 配置只读，普通文件可写。

> 当前状态：v7 计划已定稿，**尚未实现新功能**。仓库里目前只有 001 骨架（后端 `/api/health` + 前端首页）。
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
- 运行时前置（v1 目标，不是当前骨架的要求）：Windows 10/11；Claude Code binary 随 `claude-agent-sdk` 打包，
  不要求全局 Node/Claude。系统 CLI 只作可选覆盖。安装器尚未实现。

## 本地启动

```powershell
# 终端 1：后端
cd backend
uv sync
uv run uvicorn app.main:app --reload --port 8000

# 终端 2：前端
cd frontend
pnpm install
pnpm dev
```

后端接口文档：`http://127.0.0.1:8000/docs`；前端：`http://localhost:5173`。

## 验收

```powershell
uv run python scripts/check.py
```

退出码 0 才算完成。规则见 `rules/`，任务卡见 `specs/`，交接状态见 `PROGRESS.md`。

Agent 的读取顺序写在 `AGENTS.md`：`specs/CURRENT` → 该卡 `spec.md` → 该卡 `log.md`
→ `PROGRESS.md` → 按需读 `rules/`。要查某个功能改了哪些文件，看自动生成的
`docs/plan/file-map.md`（`uv run python scripts/map.py` 重建）。