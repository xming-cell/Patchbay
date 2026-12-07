# TROUBLESHOOTING.md

记录实际踩过的坑；只写「现象 → 原因 → 解决办法」。

## 问题列表

### guard scope 报 specs/001-skeleton/spec.md not found
- **原因**：`specs/CURRENT` 已经指向 001，但任务卡文件还没建。
- **解决**：按 4.7 建 `spec.md`（scope 块不能为空），或把 `CURRENT` 临时改成 `none`。

### guard scope 把 frontend/.eslintcache 列为越界文件
- **原因**：`pnpm run lint` 带 `--cache`，会生成 `.eslintcache`；根 `.gitignore` 的规则不覆盖它。
- **解决**：保留 create-vue 生成的 `frontend/.gitignore`（里面已有 `.eslintcache`），不要用根目录那份覆盖它。

### pnpm run test:unit 看起来卡住不退出
- **原因**：`test:unit` 是 vitest 的 watch 模式。
- **解决**：单次执行用 `pnpm run test:unit --run`；脚本里没有 `test:unit:run` 这个命令。

### 2.12 报 TS1294 / ESLint couldn't find eslint.config.* / location is not defined
- **原因**：2.1 用了 `pnpm create vite`（create-vite 极简模板），缺少 create-vue 才有的 vitest / eslint / tsconfig 配置。
- **解决**：按 2.1 改用 `pnpm create vue@latest frontend --ts --router --pinia --vitest --eslint --prettier` 重新生成；只补文件的话，需要补 `vitest.config.ts`、`eslint.config.ts`、`.oxlintrc.json`、`tsconfig.vitest.json`、`env.d.ts`，并把 `tsconfig.*.json` 换成 create-vue 版本。

### pnpm create vue@latest . 停在「请输入包名称」
- **原因**：`.` 不是合法包名，create-vue 进入交互模式。
- **解决**：在仓库根执行 `pnpm create vue@latest frontend ...`，不要先 `cd frontend`。

### corepack: command not found（Node 25+）
- **原因**：Node 25 起不再自带 corepack。
- **解决**：`npm install -g pnpm@9`。

### 前端显示 Health: error
- **原因**：后端没起、端口不是 8000，或 `vite.config.ts` 的代理路径与 `/api` 不一致。
- **解决**：先确认 `http://127.0.0.1:8000/api/health` 可访问，再检查代理配置。

### Windows 上 `uv sync` 卡在 170MB 的 claude-agent-sdk wheel
- **现象**：Windows 原生 `uv sync --frozen` 在 `claude_agent_sdk-0.2.189-py3-none-win_amd64.whl`（169.9MiB）停住；files.pythonhosted.org 实测 18–19 KB/s，预计 2.5 小时。同步被 Ctrl+C 打断后，`uvicorn` 等小包已经装进 venv、这三个大包没有，于是 `uv run uvicorn app.main:app` 能起到 import 阶段才报 `ModuleNotFoundError: No module named 'claude_agent_sdk'`。
- **原因**：lock 记录的是 files.pythonhosted.org 的绝对 URL；`--default-index` 只影响解析，不改写 lock 里的下载地址，换镜像也没用。
- **解决**：从镜像（Aliyun `https://mirrors.aliyun.com/pypi/simple`，实测约 2 MB/s）手工下载三个 Windows wheel，用本地 venv 安装，绕过慢源：
  - `claude_agent_sdk-0.2.189-py3-none-win_amd64.whl`（169.9 MiB，sha256 `8ac25a2a7499955abb89e5efd7e06489fd3ea71f9b4854dcb719dacf5ddc17c6`）
    <https://mirrors.aliyun.com/pypi/packages/c9/12/72ddb299f0921e679c521120c290e9b2197a2422fcf1646d97f86583bf4b/claude_agent_sdk-0.2.189-py3-none-win_amd64.whl>
  - `cryptography-51.0.0-cp311-abi3-win_amd64.whl`（3.79 MiB，sha256 `2ba0ff8bcdc3f3da7440568ae98ebd9ca66047ffc0d9d690b4caf9faa9d8154f`）
    <https://mirrors.aliyun.com/pypi/packages/d4/2b/8ef9a72f0285316ba55b7d001e678c9974ce052f5c1250c3d3f75fb22190/cryptography-51.0.0-cp311-abi3-win_amd64.whl>
  - `pywin32-312-cp312-cp312-win_amd64.whl`（6.59 MiB，sha256 `b457f6d628a47e8a7346ce22acb7e1a46a4a78b52e1d17e1af56871bd19a93bc`）
    <https://mirrors.aliyun.com/pypi/packages/03/d9/77040d3b43df3f3be32ea289433d660d2727f5ba327bc73be835127d9d60/pywin32-312-cp312-cp312-win_amd64.whl>
  - venv 是 3.13 时，`pywin32` 换 `pywin32-312-cp313-cp313-win_amd64.whl`（lock 里已有该条）；`cryptography` 是 abi3、`claude-agent-sdk` 是 py3-none，不随小版本变。
  - 2026-12-05 实测：三条直链均 HTTP 200，sha256 与 `backend/uv.lock` 的记录逐位一致。
  命令：`uv pip install --python backend\.venv\Scripts\python.exe --no-index --no-deps <wheel...>`；随后 `uv sync --frozen ... --no-install-package claude-agent-sdk --no-install-package cryptography --no-install-package pywin32`。
- **注意（装完为何还会重下）**：`uv pip install` 从本地 wheel 装，会把来源写进 `site-packages/<pkg>.dist-info/direct_url.json`（`file:///C:/Users/.../Temp/...whl`），而 `uv.lock` 记的是 registry 源；`uv run` 的隐式同步按来源比对，于是判定这三个包要重装——`uv sync --dry-run` 会打印 `- claude-agent-sdk==0.2.189 (from file:///...)` 和 `+ claude-agent-sdk==0.2.189`，`uv run uvicorn` 就再下一遍 170MB。
  删掉这三个 `direct_url.json`（或用 `uv pip install --index-url https://mirrors.aliyun.com/pypi/simple <pkg>==<ver>` 让来源变成 registry）后，`uv sync --dry-run` 变成 `Would make no changes`，`uv run` 不再重下，也就不需要 `UV_NO_SYNC=1`。
  wheel 缓存放仓库外的 `%TEMP%\patchbay-wheels-009`，不要提交进 git。
- **验证**：`uv pip check` 报 "All installed packages are compatible"；Windows 上 `scripts/check.py` 为 205 passed, 2 skipped（chmod/ACL 平台限制）。

### Windows 上开会话报 "Claude SDK 连接失败: Failed to start Claude Code: "（冒号后为空）
- **现象**：Windows 端 `POST /api/chat/sessions` 返回 502 `chat_open_failed`，message 冒号后为空；同一份代码换个不带 `--reload` 的实例就正常。cause 链是 `CLIConnectionError: Failed to start Claude Code: ` → `NotImplementedError: ''`。
- **原因**：uvicorn ≥0.36 在 Windows 上只要 `--reload` 或 `--workers>1` 就选 `asyncio.SelectorEventLoop`（`uvicorn/loops/asyncio.py`，`config.py` 的 `use_subprocess`）；Windows 的 Selector 循环不支持子进程，`anyio.open_process` 抛的消息为空，SDK 于是包出上面那句只有冒号的错误。
- **解决**：用 `cd backend; uv run python -m app.dev` 启动（显式给 uvicorn 一个 Proactor 工厂，热重载照常）；或去掉 `--reload`。走前者后，再遇到同类循环后端会直接返回 `chat_loop_unsupported` 并提示这条命令。

### 双击 Patchbay.exe 没有任何窗口
- **原因**：011 起入口是 `--noconsole`，启动失败不会弹黑框；异常只进日志。
- **解决**：看 `%LOCALAPPDATA%\patchbay\logs\app.log`；常见原因是端口全占、`frontend_dist` 缺失、被 SmartScreen 拦截。把日志最后 20 行贴出来再排查。

### 启动报端口被占用 / 想固定端口
- **原因**：默认从 17420–17429 顺延找空端口；若显式设了 `PATCHBAY_PORT` 且被占，程序会直接失败，不会偷偷换端口。
- **解决**：关掉占用进程，或换一个 `PATCHBAY_PORT` 再启动；重复双击是安全的——已有实例在跑时，第二个进程会打开浏览器后自己退出 0，不覆盖 `runtime.json`。

### `scripts/build_win.py` 报 ModuleNotFoundError: No module named 'PyInstaller'
- **现象**：`uv pip install pyinstaller` 成功，`uv run python -c "import PyInstaller"` 却报找不到模块。
- **原因**：`uv run` 会先按 `uv.lock` 同步环境，`pyinstaller` 不在锁里，于是被当成多余包装掉。
- **解决**：构建用 `uv run --no-sync python scripts/build_win.py`，或直接跑 `backend\.venv\Scripts\python.exe scripts\build_win.py`。

### 打包版第二次双击弹「Unhandled exception in script」，进程不退出
- **现象**：第一个实例正常在跑，再双击 `Patchbay.exe` 只弹一个异常对话框；日志没有新行，第二个进程不退出。
- **原因**：011 初版的 `InstanceLock` 在加锁前先往锁文件写一个字节，而该字节已被第一个实例锁住，Windows 抛 `PermissionError`；失败分支里 `handle.close()` 又因未 flush 再抛一次，异常逃出 `run()`，`--noconsole` 下变成模态对话框。
- **解决**：2026-12-05 已修（`backend/src/app/launcher.py`：锁之前不写锁文件，失败路径吞掉 close 异常，补了回归测试）。旧包重新构建即可；临时办法是任务管理器结束该进程，或用第一个实例继续用。

### 启动后浏览器没有自动打开
- **原因**：默认浏览器关联异常，或系统策略阻止了 `start`；程序本身仍在跑。
- **解决**：手动打开 `http://127.0.0.1:<端口>/#token=<token>`；端口和 token 在 `%LOCALAPPDATA%\patchbay\runtime.json`，日志里不会打印 token。

### CI 只有 windows-latest 红：mypy 报 `Module has no attribute "flock"`
- **现象**：GitHub Actions 里 `ubuntu-latest` / `macos-15-intel` 绿，`windows-latest` 在 `backend types` 步红，报 `src\app\launcher.py:135: error: Module has no attribute "flock"  [attr-defined]`（`LOCK_EX` / `LOCK_NB` / `LOCK_UN` 同样，共 5 条）。
- **原因**：`InstanceLock` 用 `os.name == "nt"` 分流，POSIX 分支写成 `import fcntl`。mypy 在 win32 目标下能解析到 typeshed 的 `fcntl`，但它的全部定义都压在 `sys.platform != "win32"` 守卫里，于是每个属性都成了 `attr-defined`；`os.name` 不是 mypy 能静态折叠的条件，两个分支都会被检查。本地一直在 WSL 跑 `check.py`（platform=linux），所以没暴露。
- **解决**：POSIX 分支改用 `fcntl = importlib.import_module("fcntl")`，与既有 `msvcrt` 分支对称；`scripts/check.py` 另加「异平台类型」步骤（Windows 跑 `mypy --platform linux`，其它平台跑 `--platform win32`），这类错误以后在任一平台验收都能拦住。自检：`cd backend; uv run mypy --platform win32 src`。

### Windows 上启动停在 Waiting for application startup. 且 CPU 占满一个核
- **现象**：`uv run python -m app.dev`（或裸 uvicorn）日志停在 `INFO: Waiting for application startup.`，进程吃到 100% CPU，`%LOCALAPPDATA%\patchbay\runtime.json` 一直不出现，前端所有 `/api` 都是 401。
- **原因**：这台机器对 `python.exe` 的写入被策略拦住（受控文件夹/文件保护一类；同样的路径 PowerShell 能写，python 报 `PermissionError [WinError 5]`）。`paths.write_text_atomic` 原来走 `tempfile.mkstemp`，而 Python 3.12 的 `_mkstemp_inner` 对 `PermissionError` 是 `continue` 重试，要空转 32767 次才抛 `FileNotFoundError`，所以表现成卡死而不是报错。
- **解决**：017c 起 `write_text_atomic` / `AppPaths.ensure()` 第一次打开失败就抛 `DataRootError`，消息里带目录和 `PATCHBAY_HOME` 提示；Windows 默认根不可写时自动回落到仓库内 `.patchbay-data`（已在 .gitignore）。也可以显式指定 `$env:PATCHBAY_HOME="D:\MyFiles\projects\project4\.patchbay-data"`。验证：`Get-Content "$env:LOCALAPPDATA\patchbay\runtime.json"`（或回落目录里同名文件），`port` 与 `token` 都在里面。

### runtime.json 里的 port 与实际监听端口不一致
- **现象**：后端日志显示 `Uvicorn running on http://127.0.0.1:8000`，runtime.json 里却是 `"port":17420`，前端代理到 8000 正常但 launcher 打开的地址打不开。
- **原因**：`app/dev.py` 原来只把端口给了 uvicorn，没有设 `PATCHBAY_PORT`；`app/main.py` 的 lifespan 读 `PATCHBAY_PORT`，缺省写 `DEFAULT_PORT = 17420`。
- **解决**：017c 起 `dev.py` 启动时把 `PATCHBAY_PORT` 设成实际监听端口；自己手起 uvicorn 时记得同时设 `$env:PATCHBAY_PORT`。
