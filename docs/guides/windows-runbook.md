# 从 WSL 同步到 Windows 并起服务

> 一页跑完：**WSL 改代码 → rsync 到 D: → Windows 起后端 → 起前端 → 打开带 token 的地址**。
> 仓库主线在 WSL（/home/dev/projects/project4），Windows 侧是镜像（D:\MyFiles\projects\project4）。
> 报错先按 TROUBLESHOOTING.md 的原文 grep，再回来看这里的自检清单。

## 0. 环境（只需装一次）

| 侧 | 需要 |
|---|---|
| WSL | uv、pnpm、Python 3.12 |
| Windows | uv、node（≥22.18 或 ≥24.12）、pnpm、Python 3.12 |

Windows 侧依赖目录**不用每次重装**：backend\.venv 与 frontend\node_modules 已在镜像里，下面的 rsync 会显式排除它们。

## 1. 同步代码（在 WSL 里跑）

```bash
cd /home/dev/projects/project4 && rsync -a --delete --no-perms --no-owner --no-group \
  --exclude=.venv --exclude=node_modules --exclude=__pycache__ --exclude=.pytest_cache \
  --exclude=.mypy_cache --exclude=.ruff_cache --exclude=dist --exclude=coverage --exclude=.vite \
  --exclude=artifacts --exclude=fix_win.sh --exclude=fix_wsl.sh --exclude=.patchbay-data \
  ./ /mnt/d/MyFiles/projects/project4/
```

- --delete 会删掉镜像里多余的文件，所以 Windows 本地的东西要么进排除表，要么会被清掉。
- 同步后核对一眼：

```bash
git -C /home/dev/projects/project4 log -1 --format=%h
git -C /mnt/d/MyFiles/projects/project4 log -1 --format=%h   # 应与上面同一个 hash
```

## 2. 起后端（Windows PowerShell）

```powershell
cd D:\MyFiles\projects\project4\backend
$env:PATCHBAY_PORT = "8000"                                              # 必须：前端代理写死 8000
$env:PATCHBAY_HOME = "D:\MyFiles\projects\project4\.patchbay-data"    # 建议：数据目录，可写且好找
uv run python -m app.dev
```

看到 Application startup complete. 才算起来了。**只看到 Waiting for application startup. 就是没起来**（多半是数据目录不可写，见 TROUBLESHOOTING.md 对应条目）。

校验（另开一个 PowerShell）：

```powershell
$rt = Get-Content "D:\MyFiles\projects\project4\.patchbay-data\runtime.json" -Raw | ConvertFrom-Json
$rt.port      # 应该是 8000，和上面设的一致
$rt.token     # 前端要粘的就是它
Invoke-RestMethod "http://127.0.0.1:8000/api/ports" -Headers @{ Authorization = "Bearer $($rt.token)" } |
  Select-Object -ExpandProperty rows | Select-Object -First 3
```

- 不设 PATCHBAY_HOME 也行：Windows 默认根（%LOCALAPPDATA%\patchbay）不可写时会自动回落到仓库内 .patchbay-data，并在控制台给出提示。
- 不要用 uvicorn app.main:app --reload 代替 app.dev：Windows 上热重载会换掉事件循环，chat 起不了子进程。

## 3. 起前端（Windows PowerShell，第二个窗口）

```powershell
cd D:\MyFiles\projects\project4\frontend
pnpm dev
```

打开 http://localhost:5173 。Vite 把 /api 代理到 http://127.0.0.1:8000。

带 token 打开（省掉粘贴）：

```powershell
$rt = Get-Content "D:\MyFiles\projects\project4\.patchbay-data\runtime.json" -Raw | ConvertFrom-Json
Start-Process "http://localhost:5173/#token=$($rt.token)"
```

忘了带 token 也没关系：页面 401 时主区直接出现「需要本地访问令牌」的粘贴框，把 $rt.token 粘进去点「保存并继续」即可（token 只存当前标签页的 sessionStorage，刷新还在，关掉标签就没）。

## 4. 改代码后怎么办

| 改哪 | 要不要重启 |
|---|---|
| frontend/src/** | 不用，Vite HMR 自己刷新 |
| backend/src/** | 不用，app.dev 的 reload 自己重启；重启会换 token，前端会弹粘贴框，重新粘一次 |
| 依赖或配置（pyproject.toml、package.json） | 要：Windows 侧重新 uv sync / pnpm install |

流程就是**回到第 1 步再 rsync 一次**，两个窗口都不用关（热重载会捡到）。

## 5. 自检清单

在 WSL 里跑（唯一完成信号）：

```bash
uv run python scripts/check.py
```

在 Windows 里抽查（验证「Windows 也能测」）：

```powershell
cd D:\MyFiles\projects\project4\backend; uv run pytest -q
cd D:\MyFiles\projects\project4\frontend; pnpm exec vitest --run
```

017c 起 artifacts/、fix_win.sh、fix_wsl.sh、.patchbay-data/ 都已进 .gitignore，所以在镜像里跑 check.py 不会再被 guard scope 拦。

## 6. 收工

两个 PowerShell 窗口各 Ctrl+C；后端收到中断会清掉 runtime.json，下次启动换新 token。

## 常见现象对照

| 现象 | 先看 |
|---|---|
| 前端全部 401 | token 没粘 / 后端重启过（换 token） |
| 后端停在 Waiting for application startup. | 数据目录不可写，见 TROUBLESHOOTING.md 同名条目 |
| 前端 /api 502 | 后端没起，或不是 8000 端口 |
| port 与日志里的端口不一致 | PATCHBAY_PORT 没设，见 TROUBLESHOOTING.md |
| git status 里多出文件 | 加进 .gitignore 或 rsync 的排除表 |
