# 手动 E2E：Windows 便携版 5 分钟剧本

本文只做两件事：先说清打包产物为什么长这样，再给出可照着点的验收剧本与记录表。
命令与代码见 `scripts/build_win.py`、`backend/src/app/launcher.py`、`backend/src/app/static.py`。

## 1. 打包原理（先读这段，剧本才不玄学）

- **产物是"一个目录 + 一个 zip"，不是单文件 exe**（ADR-030）。PyInstaller `--onedir` 生成
  `dist/Patchbay/`：`Patchbay.exe`（引导器）+ `_internal/`（Python 运行时、FastAPI/uvicorn 等依赖、
  前端 `frontend_dist/`、以及 `claude_agent_sdk/_bundled/claude.exe`）。zip 只是把整个目录打进去，
  解压即用，不写注册表、不装服务。
- **为什么要带 `claude.exe`**：对话跑在 Claude Agent SDK 上，SDK wheel 自带 403 MB 的
  `claude.exe`（ADR-022）。`--collect-all claude_agent_sdk` 让 PyInstaller 把它一起收进来，
  所以 zip 约 400 MB——这是产品形态，不是构建出错。
- **为什么不用 onefile**：onefile 每次启动都要把几百 MB 解压到临时目录，冷启动慢、更容易被杀软误报；
  onedir 只有首次解压 zip 的成本。
- **为什么没有安装器 / 签名 / 自动更新**：v1 是"朋友解压后双击就能聊一次"的内部交付，安装器、签名、
  更新 feed 都要额外的活动件和失败面（ADR-030 已否决）。升级 = 退出后换一个新目录。
- **启动链**（对应 T3/T4/T5）：`Patchbay.exe` → `launcher.run()` → 单实例锁（`instance.lock`）
  → 在 `127.0.0.1` 的 17420–17429 里找空端口 → 写 `runtime.json`（0600，含 pid/port/token）
  → 起 uvicorn（同源托管前端）→ **写盘之后**才用 `http://127.0.0.1:<port>/#token=<token>` 打开浏览器。
  token 只在这一步进浏览器 fragment，不在查询串、不进日志；前端在路由初始化前把它读进内存。
- **数据与程序分离**：程序目录可以整个删掉；用户数据固定在 `%LOCALAPPDATA%\patchbay`
  （`runtime.json`、`logs/app.log`、配置、`history.db`、SDK 会话目录）。从开发模式切到便携版读的是同一份数据，
  不迁移、不丢。
- **退出路径**：设置抽屉的「退出 Patchbay」→ `POST /api/app/shutdown`（需 Bearer）→ uvicorn 优雅退出
  → 清 `runtime.json` → 进程退出码 0。直接关浏览器不会杀进程，要退出请用按钮或任务管理器。

## 2. 构建（只能在 Windows 上做）

PyInstaller 不能交叉编译，`claude.exe` 也是 Windows 产物，因此这一步必须在 Windows 机器上执行：

```powershell
uv sync --group dev
uv pip install pyinstaller        # 构建期工具，未进运行时依赖
uv run --no-sync python scripts/build_win.py
```

`--no-sync` 不能省：`uv run` 会按 `uv.lock` 同步环境，把没写进锁的 `pyinstaller` 清掉，脚本随即报
`ModuleNotFoundError: No module named 'PyInstaller'`。

脚本依次做：`pnpm build` → PyInstaller `--onedir --noconsole --collect-all claude_agent_sdk`
（把 `frontend/dist` 作为 `frontend_dist` 打入）→ 校验 `Patchbay.exe`、`frontend_dist/index.html`、
`claude.exe` > 300 MB → 打 `dist/Patchbay-<version>-win64.zip`。日志在 `dist/build-win.log`；
任一步失败退出码 1 且不产出 zip，非 Windows 平台直接退出码 2。

## 3. 5 分钟剧本（干净 Windows）

前置：一台没装过 Patchbay、没有全局 Node / Claude 的 Windows 10/11；拿到的文件是
`dist/Patchbay-0.1.0-win64.zip`。

| # | 操作 | 期望 |
|---|---|---|
| 1 | 把 zip 解压到 `C:\Users\<你>\Desktop\Patchbay 测试`（故意带空格和中文） | 得到 `Patchbay\` 目录，里面有 `Patchbay.exe` |
| 2 | 双击 `Patchbay.exe` | 出现 SmartScreen（未签名）→「更多信息」→「仍要运行」；没有黑框窗口 |
| 3 | 等浏览器自动打开 | 地址是 `http://127.0.0.1:<端口>/#token=...`，页面是 Patchbay 的 AI 工作台，不是 404 / JSON |
| 4 | 选一个工作目录，发一句话 | 字符流式出现；tool cards 正常；可停止 |
| 5 | 打开设置 → 配置 → 跑一次 Doctor | 四项探测有 pass/fail，不是白屏或堆栈 |
| 6 | 右上角进历史，点「继续此对话」再发一句 | 接着原会话，Profile/模型快照还在 |
| 7 | 设置抽屉 →「退出 Patchbay」 | 页面提示正在退出；5 秒内进程消失；`runtime.json` 被删；任务管理器里没有残留 |
| 8 | 再双击一次 `Patchbay.exe` | 正常启动（新 token、新端口或复用旧端口），不会因为上次的 `runtime.json` 卡住 |

排障入口：`%LOCALAPPDATA%\patchbay\logs\app.log`；无窗口、端口占用、浏览器没打开三条见
`TROUBLESHOOTING.md`。

## 4. 记录表

每次验收复制一行；`结果` 写 pass / fail + 现象。

| 日期 | 系统版本 | 产物路径 | 步骤 1–8 | 备注 |
|---|---|---|---|---|
| 2026-12-05 | Windows 11 家庭中文版 26200 | `D:\MyFiles\projects\project4\dist\Patchbay\Patchbay.exe` | 1–3、7–8 pass；4–6 用 API 补测 | 非干净机器（已装 uv/Node）。4：`POST /api/chat/sessions` + `/turns` 的 SSE 为 `session_started→assistant_delta→result→turn_end`，result_text=`ok`，约 1 s；5：`POST /api/profiles/<id>/test` 返回报告，但 `overall=fail`（`protection` 无拒绝记录、`doctor_budget_exceeded 5 > 4`），Windows dev 模式同样复现，非打包引入；6：`GET /api/history` 已收录新会话 |

## 5. 体积记录（T8）

| 项 | 体积 | 测量日期 | 来源 |
|---|---|---|---|
| onedir 目录 `dist/Patchbay/` | 461,409,981 B（约 440 MiB） | 2026-12-05 | 011 实机构建，目录递归合计 |
| `Patchbay.exe`（引导器） | 10,767,557 B（约 10.3 MiB） | 2026-12-05 | 同上 |
| 其中 `claude.exe` | 403,083,424 B（约 384 MiB） | 2026-12-05 | 同上；SDK wheel 169.9 MiB |
| `Patchbay-0.1.0-win64.zip` | 211,937,051 B（约 202 MiB），288 条目 | 2026-12-05 | 同上；同样内容未压缩时约 440 MiB |

不设体积上限；这里只记录事实，避免把 400 MB 当成构建故障。
