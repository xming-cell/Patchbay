# FastAPI + Vue 骨架搭建步骤

所有命令都在仓库根目录的 PowerShell 里执行，按 ## 顺序做，不要跳步。
每个 ## 是一段可独立验收的工作，做完再做下一段。

> 约定：文中路径一律相对仓库根；命令块里需要进入子目录时会写明。
> 每个代码块默认从仓库根目录开始；如果上一块已经 `cd` 进子目录，先 `cd ..` 回根目录再执行下一块。
> 标记为「不要动」的文件是 create-vue 生成、且工具链依赖的，删了必挂。
> 只给内容块、没给创建命令的章节（如 0.3、0.4、1.1、1.2、2.3），在对应路径新建文件后粘贴内容即可。

## 0. 环境准备与目录

### 0.1 前置工具

| 工具 | 要求 | 检查命令 |
|---|---|---|
| uv | ≥ 0.5 | `uv --version` |
| Node.js | `^22.18.0 || >=24.12.0`（见 `frontend/package.json` 的 `engines`） | `node --version` |
| pnpm | ≥ 9 | `pnpm --version` |
| git | ≥ 2.40 | `git --version` |

```powershell
# uv（Windows 官方脚本；装完重开终端）
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# Node 装好后安装 pnpm。Node 22/24 自带 corepack 时也可以先 corepack enable pnpm；
# Node 25+ 已不再自带 corepack，直接用 npm 全局安装：
npm install -g pnpm@9
```

说明：

- `backend/.python-version` 写的是 3.12，本机就算装的是 3.14 也没关系，`uv sync` 会自己下载 3.12（**需要联网**）。
- 本地 pnpm 大版本和 CI 保持一致最省事。CI 里 pin 的是 pnpm 9，`pnpm-lock.yaml` 的 `lockfileVersion` 是 `9.0`，pnpm 9/10/12 都能读；但不要在两个大版本之间来回切。
- Node 25 起不再随 Node 分发 corepack，`corepack enable pnpm` 会报 `command not found`，用上面的 `npm install -g pnpm@9` 即可。

### 0.2 创建目录

```powershell
git init
git branch -M main

New-Item -ItemType Directory -Force backend\src\app\api
New-Item -ItemType Directory -Force backend\src\app\services
New-Item -ItemType Directory -Force backend\src\app\repositories
New-Item -ItemType Directory -Force backend\src\app\schemas
New-Item -ItemType Directory -Force backend\src\app\core
New-Item -ItemType Directory -Force backend\src\app\adapters
New-Item -ItemType Directory -Force backend\tests
New-Item -ItemType Directory -Force frontend
New-Item -ItemType Directory -Force scripts
New-Item -ItemType Directory -Force specs\_template
New-Item -ItemType Directory -Force specs\001-skeleton
New-Item -ItemType Directory -Force rules
New-Item -ItemType Directory -Force docs
New-Item -ItemType Directory -Force docs\plan
New-Item -ItemType Directory -Force .github\workflows
```

### 0.3 根配置 .gitattributes

```text
* text=auto eol=lf

*.png binary
*.jpg binary
*.jpeg binary
*.gif binary
*.ico binary
*.woff binary
*.woff2 binary
*.ttf binary
*.pdf binary
*.zip binary
```

### 0.4 根配置 .gitignore

```text
# Python
__pycache__/
*.py[cod]
.venv/
.mypy_cache/
.ruff_cache/
.pytest_cache/
*.egg-info/
dist/
build/

# Node
node_modules/
frontend/dist/
.vite/
.eslintcache

# 密钥与本地配置（注意 .env.example 要提交）
.env
.env.*
!.env.example

# 本地数据
*.db
*.sqlite3

# 编辑器
.vscode/
.idea/
.DS_Store
```

注意：这份 `.gitignore` **只放在仓库根**。`frontend/.gitignore` 由 create-vue 生成，
里面有 `.eslintcache`、`*.tsbuildinfo`、`coverage` 等条目，**不要拿上面这份去覆盖它**：
覆盖后 `frontend/.eslintcache` 会变成未跟踪文件，第 5 步的 `guard scope` 会把它判成越界。

### 0.5 编辑器推荐扩展 .vscode/extensions.json

VSCode 只在**工作区根目录**读 `.vscode/extensions.json`。工作区开在仓库根，这份才生效；
只打开 `frontend/` 时读的是 `frontend/.vscode/extensions.json`，两份内容要一致
（只维护 `frontend/` 那一份、根目录不建，等于没配置）。

```powershell
New-Item -ItemType Directory -Force .vscode
New-Item -ItemType File -Force .vscode\extensions.json
```

```json
{
  "recommendations": [
    "Vue.volar",
    "dbaeumer.vscode-eslint",
    "esbenp.prettier-vscode",
    "ms-python.python",
    "ms-python.vscode-pylance",
    "charliermarsh.ruff"
  ]
}
```

说明：

- 根 `.gitignore` 里 `.vscode/` 被忽略，所以它是**本地文件、不进版本库**：换机器、换克隆都要重写一份。
  好处是它不会进 `guard scope` 的变更集（guard 只看 git 能看到的改动）。
- 走 Remote-WSL / Remote-SSH 时扩展装在**远端**，目录名会带 `-linux-x64`；Windows 侧同名的
  `win32-x64` 版本对远端工作区不生效，两边是两套，别指望装一次到处可用。
- 装完把解释器钉到虚拟环境：WSL 是 `backend/.venv/bin/python`，Windows 是
  `backend\.venv\Scripts\python.exe`；用系统 Python 会让 mypy / pytest 的依赖对不上。

## 1. 后端配置

### 1.1 backend/.python-version

```text
3.12
```

### 1.2 backend/pyproject.toml

```toml
[project]
name = "app"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115",
    "uvicorn[standard]>=0.32",
    "pydantic>=2.9",
    "pydantic-settings>=2.6",
]

[dependency-groups]
dev = [
    "pytest>=8.3",
    "httpx>=0.27",
    "ruff>=0.8",
    "mypy>=1.13",
]

[[tool.uv.index]]
name = "pypi"
url = "https://pypi.org/simple"
default = true

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/app"]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM", "RUF", "ASYNC"]

[tool.mypy]
python_version = "3.12"
disallow_untyped_defs = true
disallow_incomplete_defs = true
check_untyped_defs = true
no_implicit_optional = true
warn_unused_ignores = true
plugins = ["pydantic.mypy"]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

### 1.3 先建包标记 backend/src/app/__init__.py

```powershell
New-Item -ItemType File -Force backend\src\app\__init__.py
```

内容留空即可。这一步必须在 `uv sync` **之前**做：hatchling 按 `src/app` 打包，
先有包标记，后面 `import app` 才是常规包，而不是行为不确定的命名空间包。

### 1.4 生成锁文件

```powershell
cd backend
uv sync
```

首次会下载 Python 3.12 与依赖，结束时应看到 `backend/uv.lock` 已生成。
`uv.lock` 要提交，CI 里的 `uv sync --locked` 依赖它。

### 1.5 backend/src/app/core/config.py

先把 1.5-1.9 要用的文件建出来（内容按各节粘贴）：

```powershell
New-Item -ItemType File -Force backend\src\app\core\config.py, backend\src\app\api\health.py, backend\src\app\main.py, backend\tests\test_health.py, backend\.env.example
```

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "app"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]


settings = Settings()
```

`env_file=".env"` 是相对**进程工作目录**的，所以 `.env` 要放在 `backend/.env`
（从 `backend` 目录启动服务和跑测试时才生效）。

### 1.6 backend/src/app/api/health.py

```python
from fastapi import APIRouter
from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str


router = APIRouter(tags=["health"])


@router.get("/api/health")
async def health() -> HealthResponse:
    return HealthResponse(status="ok")
```

返回类型注解不能省：`pyproject.toml` 里 `disallow_untyped_defs = true`，mypy 会拦。
`router` 只定义一次，装饰器括号要闭合——这两点写错就是 ImportError / SyntaxError。

### 1.7 backend/src/app/main.py

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.core.config import settings

app = FastAPI(title=settings.app_name, version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(health_router)
```

开发时前端走 vite 代理，本来用不到 CORS；但把 `cors_origins` 挂上，
以后前端改成直连 `http://127.0.0.1:8000` 或打包成桌面壳时不会突然被浏览器挡掉。
不用的 import 一律删掉（ruff `F401` 会让 `check.py` 直接失败）。

### 1.8 backend/tests/test_health.py

```python
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok() -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

### 1.9 backend/.env.example

```text
# 复制成 backend/.env 后再改；.env 不进版本库
APP_NAME=app
# list 类型的环境变量必须写成 JSON 数组，不能写 a,b,c
CORS_ORIGINS=["http://localhost:5173","http://127.0.0.1:5173"]
```

需要时把示例复制成 `backend/.env`（`.env` 已被根 `.gitignore` 忽略）：

```powershell
Copy-Item backend\.env.example backend\.env
```

### 1.10 后端本地验收

```powershell
cd backend
uv sync --locked
uv run pytest -q
```

期望：`1 passed`。

### 1.11 起后端（单独开一个终端，命令会一直占着）

```powershell
cd backend
uv run uvicorn app.main:app --reload --port 8000
```

浏览器打开 `http://127.0.0.1:8000/docs`，能看到 `GET /api/health`。
也可以直接访问 `http://127.0.0.1:8000/api/health` 确认返回 `{"status":"ok"}`。

## 2. 前端工程

### 2.1 用 create-vue 生成

```powershell
# 在仓库根目录执行；frontend 目录必须是空的（0.2 已建好）
pnpm create vue@latest frontend --ts --router --pinia --vitest --eslint --prettier
```

- **必须用 create-vue，不要用 `pnpm create vite`**。2.2 里的 `vitest.config.ts`、`eslint.config.ts`、`.oxlintrc.json`、`tsconfig.vitest.json`、`env.d.ts` 以及 2.3 的 `package.json` 都是 create-vue 生成的；create-vite 极简模板没有这些文件，2.12 会报 `TS1294`、`ESLint couldn't find an eslint.config.* file`、`location is not defined`。
- 这一串 flag 覆盖了所有选项，不会进入交互模式；`--eslint` 会自动带上 oxlint，不需要再写 `--oxlint`。
- 命令必须在仓库根目录执行，目录参数是 `frontend`。在 `frontend` 里执行 `pnpm create vue@latest .` 会停下来让你输入包名。
- `frontend` 目录必须是空的；0.2 建好的空目录可以直接用，不需要 `--force`。有残留文件时先手动清空，不要用 `--force` 把旧文件一起留着。
- 如果出现交互提示，说明 flag 没写全，按提示补选 `TypeScript` / `Router` / `Pinia` / `Vitest` / `ESLint` / `Prettier`。

### 2.2 生成后**不要删**这些模板文件

| 文件 | 作用 | 删/改错会怎样 |
|---|---|---|
| `vitest.config.ts` | 测试配置，`environment: 'jsdom'` 在这里 | 测试报 `location is not defined` / `document is not defined` |
| `tsconfig.json` / `tsconfig.app.json` / `tsconfig.node.json` / `tsconfig.vitest.json` | `vue-tsc --build` 的项目引用 | `pnpm run type-check` 直接报错 |
| `env.d.ts` | `import.meta.env` 的类型 | 路由和 vite 环境变量报 TS 错 |
| `eslint.config.ts` | lint 配置入口 | 没有 lint |
| `.oxlintrc.json` | 被 `eslint.config.ts` 里的 `buildFromOxlintConfigFile` 读取 | lint 启动即崩 |
| `.prettierrc.json` / `.editorconfig` | 格式化规则 | `pnpm run format` 与仓库风格不一致 |
| `index.html` | 含 `<div id="app">` 挂载点 | 白屏 |
| `.gitignore` | 已包含 `.eslintcache` / `*.tsbuildinfo` / `coverage` | 见 0.4 的提醒，**不要覆盖** |
| `public/`、`src/assets/` | 静态资源 | 删了不影响启动，但别再建同名目录 |

模板自带的 `HelloWorld.vue` 和它的测试请**两个一起删**（其余 `TheWelcome.vue`、`WelcomeItem.vue`、`icons/` 留着不影响验收，想清理可以一并删）：

```powershell
Remove-Item frontend\src\components\HelloWorld.vue
Remove-Item frontend\src\components\__tests__\HelloWorld.spec.ts
```

### 2.3 覆盖 frontend/package.json

```json
{
  "name": "frontend",
  "version": "0.0.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "run-p type-check \"build-only {@}\" --",
    "preview": "vite preview",
    "test:unit": "vitest",
    "build-only": "vite build",
    "type-check": "vue-tsc --build",
    "lint": "run-s \"lint:*\"",
    "lint:oxlint": "oxlint . --fix",
    "lint:eslint": "eslint . --fix --cache",
    "format": "prettier --write --experimental-cli src/"
  },
  "dependencies": {
    "pinia": "^4.0.3",
    "vue": "^3.5.42",
    "vue-router": "^5.3.1"
  },
  "devDependencies": {
    "@tsconfig/node24": "^24.0.5",
    "@types/jsdom": "^30.0.0",
    "@types/node": "^24.13.4",
    "@vitejs/plugin-vue": "^6.0.8",
    "@vitest/eslint-plugin": "^1.6.27",
    "@vue/eslint-config-typescript": "^14.9.0",
    "@vue/test-utils": "^2.5.0",
    "@vue/tsconfig": "^0.9.1",
    "eslint": "^10.10.0",
    "eslint-config-prettier": "^10.1.8",
    "eslint-plugin-oxlint": "~1.82.0",
    "eslint-plugin-vue": "~10.11.0",
    "jiti": "^2.7.0",
    "jsdom": "^30.0.1",
    "npm-run-all2": "^9.0.3",
    "oxlint": "~1.82.0",
    "prettier": "3.9.6",
    "typescript": "~6.0.0",
    "vite": "^8.2.2",
    "vite-plugin-vue-devtools": "^8.2.1",
    "vitest": "^4.1.11",
    "vue-eslint-parser": "^10.4.1",
    "vue-tsc": "^3.3.11"
  },
  "engines": {
    "node": "^22.18.0 || >=24.12.0"
  }
}
```

注意脚本名：只有 `test:unit`（`vitest` 的 watch 模式），**没有** `test:unit:run`。
要单次执行是 `pnpm run test:unit --run`（`check.py` 里就是这么调的）。

### 2.4 覆盖 frontend/vite.config.ts

```typescript
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
```

代理只影响开发服务器；生产构建后前端直连后端，靠 1.7 的 CORS 兜底。

create-vue 默认的 `vite.config.ts` 还带 `@` 别名和 `vite-plugin-vue-devtools`。本骨架用相对导入，这里只保留代理；以后要用 `@/` 导入，记得把 `resolve.alias` 补回来——tsconfig 里已经有这个别名，但 Vite 运行时没有，会解析失败。

### 2.5 新增 frontend/src/api/client.ts

create-vue 不会生成 `src/api/`，先建目录：

```powershell
New-Item -ItemType Directory -Force frontend\src\api
```

```typescript
export class ApiError extends Error {
  constructor(
    readonly code: string,
    message: string,
    readonly status: number,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

export async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init)

  if (!response.ok) {
    let code = 'http_error'
    let message = `请求失败：${response.status}`
    try {
      const body = (await response.json()) as { code?: string; message?: string }
      code = body.code ?? code
      message = body.message ?? message
    } catch {
      // 非 JSON 响应体，保留默认错误信息
    }
    throw new ApiError(code, message, response.status)
  }

  return (await response.json()) as T
}
```

这是 `rules/frontend.md` 里「所有请求走 `src/api/`」的落点：组件不再直接写 `fetch`，
后端错误也在这里统一归一成 `ApiError`。

### 2.6 新增 frontend/src/router/index.ts

```typescript
import { createRouter, createWebHistory } from 'vue-router'

import HomeView from '../views/HomeView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'home',
      component: HomeView,
    },
  ],
})

export default router
```

`main.ts` 引用了 `./router`，**这个文件不建，`pnpm run type-check` 必然 `TS2307`。**

### 2.7 新增 frontend/src/views/HomeView.vue

```vue
<script setup lang="ts">
import { onMounted, ref } from 'vue'

import { requestJson } from '../api/client'

const status = ref('loading')

onMounted(async () => {
  try {
    const data = await requestJson<{ status: string }>('/api/health')
    status.value = data.status
  } catch {
    status.value = 'error'
  }
})
</script>

<template>
  <p>Health: {{ status }}</p>
</template>
```

### 2.8 覆盖 frontend/src/App.vue

```vue
<template>
  <RouterView />
</template>
```

`RouterView` 由 `vue-router` 全局注册，不需要 import。

### 2.9 覆盖 frontend/src/main.ts

```ts
import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'

const app = createApp(App)

app.use(createPinia())
app.use(router)

app.mount('#app')
```

### 2.10 新建测试目录与 frontend/src/__tests__/App.spec.ts

```powershell
New-Item -ItemType Directory -Force frontend\src\__tests__
```

模板只在 `src/components/__tests__/` 下放过测试，`src/__tests__/` 需要自己建。

```ts
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'

import App from '../App.vue'
import router from '../router'

function jsonResponse(body: unknown): Response {
  return {
    ok: true,
    status: 200,
    json: () => Promise.resolve(body),
  } as unknown as Response
}

describe('App', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({ status: 'ok' })))
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('renders backend status', async () => {
    await router.push('/')
    await router.isReady()

    const wrapper = mount(App, { global: { plugins: [router] } })
    await flushPromises()

    expect(wrapper.text()).toContain('Health: ok')
  })
})
```

两个容易踩的点：

- 断言文本必须和 `HomeView.vue` 模板一致（`Health: ok`，不是 `backend: ok`）。
- `App.vue` 里是 `RouterView`，所以 `mount` 时必须把 `router` 作为插件传进去。

### 2.11 安装依赖

```powershell
cd frontend
pnpm install
```

**改完 `package.json` 就立刻跑这条**，它会生成/更新 `pnpm-lock.yaml`。
`pnpm-lock.yaml` 要提交，CI 的 `--frozen-lockfile` 依赖它。

### 2.12 前端本地验收

```powershell
cd frontend
pnpm install --frozen-lockfile
pnpm run type-check
pnpm run lint
pnpm run test:unit --run
```

期望：`type-check` / `lint` 无报错且退出码 0；`test:unit` 显示 `Test Files 1 passed (1)`。

说明：

- `lint` 是 `oxlint --fix` + `eslint --fix --cache`，**会顺手改文件**；`--cache` 会生成 `frontend/.eslintcache`（已被模板的 `.gitignore` 忽略）。
- `test:unit` 不带 `--run` 会进 watch 模式，看起来像「卡住」。

### 2.13 起前端（单独开一个终端，后端终端保持运行）

```powershell
cd frontend
pnpm dev
```

浏览器打开终端打印的地址（默认 `http://localhost:5173`），应显示 `Health: ok`。
如果显示 `Health: error`，先确认后端 8000 端口活着、`vite.config.ts` 的代理路径是 `/api`。

## 3. 护栏脚本

三个脚本 + 一份 CI。前两个是硬门禁，第三个是导航产物的生成器：

| 文件 | 负责什么 |
|---|---|
| `scripts/guards.py` | 把 AGENTS.md 的「零例外」变成断言：任务卡结构、scope 越界、禁用写法、PROGRESS 行数 |
| `scripts/check.py` | 一键验收，串行跑 11 段，任一段非零立即退出。这是 agent 唯一的成功信号 |
| `scripts/map.py` | 合并各卡 `log.md` 的文件表 → `docs/plan/file-map.md`，每次验收自动重建 |
| `.github/workflows/ci.yml` | 三个平台跑同一个 `check.py` |

先建这四个文件（内容按 3.1-3.4 粘贴）：

```powershell
New-Item -ItemType File -Force scripts\guards.py, scripts\check.py, scripts\map.py, .github\workflows\ci.yml
```

### 3.1 新建 scripts/guards.py

它拦四类问题，每个子命令一类：

| 子命令 | 拦什么 |
|---|---|
| `spec` | 当前卡必须同时有 `spec.md` 与 `log.md`；`tasks.md` 存在即失败（已废弃）；`log.md` 必须有文件表且列出的路径真实存在（没建的要标 `（待建）`）；`PROGRESS.md` ≤ 60 行；`TROUBLESHOOTING.md` 每节都要有 `**原因**` 与 `**解决**` |
| `scope` | `git diff` 里改到的每个文件都要落在当前卡 `spec.md` 的 `scope` 块内；`PROGRESS.md`、`specs/**`、`docs/plan/file-map.md` 永远放行 |
| `forbidden` | `# type: ignore`、`as any`、`@ts-ignore`、`@ts-expect-error`、`@pytest.mark.skip`、`.skip` / `.only` |

新增的两条守卫：(a) `spec.md` 必须含「## 实现要点」节，(b) `log.md` 的文件表必须含「关键位置」列。前者把签名 / 字段名 / 错误码钉在开卡时，后者让实现期只读一段代码。

几个必须保留的设计点，改动之前先想清楚：

- `specs/CURRENT` 写成 `none` 时，`spec` 与 `scope` 都跳过而不是失败，否则仓库初始化第一天就跑不起来。
- `spec.md` 里没有 `scope` 块时 `scope` **必须**失败，不允许「默认全放行」。
- 仓库还没有任何 commit（无 `HEAD`）时不能崩——第一次跑 `check.py` 正在这个状态。
- 输出强制 UTF-8：Windows 控制台默认 cp936，`print` 中文会抛 `UnicodeEncodeError`。
- 读文件统一 `encoding="utf-8-sig"`：记事本另存过的文件带 BOM。

````python
"""硬门禁：把 AGENTS.md 里"零例外"的规则变成可执行断言。

三个检查：
  spec       当前任务卡的结构是否完整（spec.md + log.md 齐全、无 tasks.md、spec.md 有「实现要点」节、文件表非空
             且路径真实存在）；顺带守住 PROGRESS.md 行数上限与 TROUBLESHOOTING 的格式
  scope      改动是否越出当前任务卡 specs/<CURRENT>/spec.md 的 scope 块
  forbidden  源码里是否有被禁写法（type: ignore / as any / .skip ...）

用法：
  python scripts/guards.py all
  python scripts/guards.py spec
  python scripts/guards.py scope
  python scripts/guards.py scope --base origin/main
  python scripts/guards.py forbidden

注意：屏幕输出一律用 ASCII，避免 Windows 控制台代码页（cp936）把中文打成乱码，
中文解释放在 specs/ 与 rules/ 里。
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPECS_DIR = ROOT / "specs"
CURRENT_POINTER = SPECS_DIR / "CURRENT"

# 任务簿记永远放行，否则每张卡都要重复列一遍。
# file-map.md 是 map.py 每次验收都会重写的产物，同理放行。
# 规则与工具链（AGENTS.md / rules/ / scripts/）是流程文件，不是产品代码，同样放行；
# 它们由人维护，改它们不需要开卡。
ALWAYS_ALLOWED: tuple[str, ...] = (
    "PROGRESS.md",
    "specs/**",
    "docs/plan/file-map.md",
    "docs/plan/decision-log.md",
    "AGENTS.md",
    "rules/**",
    "scripts/**",
)

# PROGRESS.md 只记最后一条状态 + 未决问题 + 下一步；超了就说明它又开始记历史了
PROGRESS_MAX_LINES = 30

# 文件表第四列：实现期只读这一段，避免把整个文件读进上下文
FILE_MAP_WHERE = "关键位置"
# spec 里照抄签名与字段名的一节，实现期不用回读 DoD
SPEC_REQUIRED_SECTION = "## 实现要点"

# 只扫这些目录：既覆盖源码，又不会把 .venv / node_modules 扫进来
SCAN_ROOTS: tuple[str, ...] = ("backend/src", "backend/tests", "frontend/src")
SCAN_SUFFIXES = {".py", ".ts", ".vue", ".css"}

# 样式里的 px / hex 只允许出现在 tokens.css；其余组件必须用 token。
STYLE_SUFFIXES = {".vue", ".css"}
STYLE_TOKENS = "frontend/src/styles/tokens.css"
_STYLE_BLOCK = re.compile(r"<style\b[^>]*>(.*?)</style>", re.IGNORECASE | re.DOTALL)
_PX_LITERAL = re.compile(r"(?<![\w.-])-?(?:\d+(?:\.\d+)?|\.\d+)px\b")
_HEX_LITERAL = re.compile(r"#[0-9a-fA-F]{3,8}\b")

# (路径 glob, 正则, 给人看的名字)
BANNED: tuple[tuple[str, str, str], ...] = (
    ("backend/**/*.py", r"#\s*type:\s*ignore", "# type: ignore"),
    ("backend/**/*.py", r"@pytest\.mark\.skip", "@pytest.mark.skip"),
    ("frontend/**/*.ts", r"//\s*@ts-ignore", "@ts-ignore"),
    ("frontend/**/*.ts", r"//\s*@ts-expect-error", "@ts-expect-error"),
    ("frontend/**/*.vue", r"//\s*@ts-ignore", "@ts-ignore"),
    ("frontend/**/*.vue", r"//\s*@ts-expect-error", "@ts-expect-error"),
    ("frontend/**/*.ts", r"\bas\s+any\b", "as any"),
    ("frontend/**/*.vue", r"\bas\s+any\b", "as any"),
    ("frontend/**/*.ts", r"\b(?:it|test|describe)\.(?:skip|only)\b", ".skip / .only"),
    ("frontend/**/*.vue", r"\b(?:it|test|describe)\.(?:skip|only)\b", ".skip / .only"),
)

_SCOPE_OPEN = re.compile(r"^\s*```+\s*scope\s*$")
_FENCE_CLOSE = re.compile(r"^\s*```+\s*$")


def use_utf8_stdout() -> None:
    """Windows 控制台默认 cp936，直接 print 源码片段会抛 UnicodeEncodeError。"""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")


def glob_to_regex(pattern: str) -> re.Pattern[str]:
    """把 glob 转成正则：**/ 可跨零到多级目录，* 不跨 /，? 单字符。"""
    out: list[str] = ["^"]
    i = 0
    while i < len(pattern):
        chunk = pattern[i : i + 3]
        if chunk == "**/":
            out.append("(?:.*/)?")
            i += 3
            continue
        if chunk.startswith("**"):
            out.append(".*")
            i += 2
            continue
        ch = pattern[i]
        if ch == "*":
            out.append("[^/]*")
        elif ch == "?":
            out.append("[^/]")
        else:
            out.append(re.escape(ch))
        i += 1
    out.append("$")
    return re.compile("".join(out))


def parse_scope(text: str) -> list[str]:
    """取出 markdown 里 scope 围栏中的 glob 清单（# 起头为注释）。"""
    patterns: list[str] = []
    inside = False
    for line in text.splitlines():
        if not inside:
            if _SCOPE_OPEN.match(line):
                inside = True
            continue
        if _FENCE_CLOSE.match(line):
            break
        item = line.split("#", 1)[0].strip().lstrip("-").strip()
        if item:
            patterns.append(item)
    return patterns


def git(*args: str) -> list[str]:
    proc = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def has_head() -> bool:
    proc = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode == 0


def changed_paths(base: str | None) -> list[str]:
    """待提交的改动：工作区（含暂存）+ 未跟踪文件，可选叠加 base...HEAD 区间。"""
    paths: set[str] = set()
    if has_head():
        paths.update(git("diff", "--name-only", "--no-renames", "HEAD"))
    else:
        paths.update(git("diff", "--name-only", "--no-renames", "--cached"))
    paths.update(git("ls-files", "--others", "--exclude-standard"))
    if base:
        paths.update(git("diff", "--name-only", "--no-renames", f"{base}...HEAD"))
    return sorted(p.replace("\\", "/") for p in paths)


def current_task_dir() -> Path | None:
    if not CURRENT_POINTER.is_file():
        return None
    raw = CURRENT_POINTER.read_text(encoding="utf-8")
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if not lines:
        return None
    wanted = lines[0]
    if wanted.lower() in {"none", "null", "-", "无"}:
        return None
    matches = sorted(p for p in SPECS_DIR.glob(f"{wanted}*") if p.is_dir())
    if not matches:
        raise RuntimeError(
            f"specs/CURRENT = '{wanted}' but no matching dir; expected specs/{wanted}-<slug>/"
        )
    return matches[0]


_TABLE_SEPARATOR_CHARS = set("-: ")


def parse_table_rows(text: str) -> list[tuple[str, str]]:
    """取 markdown 表格的数据行 -> [(第一列, 其余列用 | 拼回去)]，表头与分隔行跳过。"""
    rows: list[tuple[str, str]] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if len(cells) < 2:
            continue
        first = cells[0].strip().strip("`").strip()
        if not first or first == "文件" or set(first) <= _TABLE_SEPARATOR_CHARS:
            continue
        rows.append((first, " | ".join(cells[1:])))
    return rows


def file_map_rows(text: str) -> list[tuple[str, str]]:
    """只取文件表：第一个 `## ` 标题之前的内容，免得把「本卡消耗」的表算成文件。"""
    head = text.split("\n## ", 1)[0]
    return parse_table_rows(head)




def file_map_header(text: str) -> list[str]:
    """取文件表的表头单元格；没有表头时返回空列表。"""
    head = text.split("\n## ", 1)[0]
    for line in head.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if cells and cells[0].strip().strip("`").strip() == "文件":
            return cells
    return []

def parse_sections(text: str) -> list[tuple[str, str]]:
    """按 ### 标题切段 -> [(标题, 正文)]。"""
    sections: list[tuple[str, list[str]]] = []
    for line in text.splitlines():
        if line.startswith("### "):
            sections.append((line[4:].strip(), []))
        elif sections:
            sections[-1][1].append(line)
    return [(title, "\n".join(body)) for title, body in sections]


def check_task_card(task_dir: Path) -> bool:
    rel = task_dir.relative_to(ROOT).as_posix()
    ok = True
    for name in ("spec.md", "log.md"):
        if not (task_dir / name).is_file():
            print(f"[FAIL] {rel}/{name} not found", flush=True)
            ok = False
    if (task_dir / "tasks.md").is_file():
        print(f"[FAIL] {rel}/tasks.md is retired; merge it into spec.md", flush=True)
        ok = False

    spec_file = task_dir / "spec.md"
    if spec_file.is_file():
        spec_text = spec_file.read_text(encoding="utf-8-sig")
        if SPEC_REQUIRED_SECTION not in spec_text:
            print(f"[FAIL] {rel}/spec.md has no {SPEC_REQUIRED_SECTION} section", flush=True)
            print("      copy it from specs/_template/spec.md:", flush=True)
            print("      signatures and field names go there, so DoD need not be re-read", flush=True)
            ok = False
    log_file = task_dir / "log.md"
    if not log_file.is_file():
        return ok

    log_text = log_file.read_text(encoding="utf-8-sig")
    header = file_map_header(log_text)
    if header and FILE_MAP_WHERE not in " ".join(header):
        print(f"[FAIL] {rel}/log.md file map lacks the {FILE_MAP_WHERE} column", flush=True)
        print("      it keeps the next session from re-reading whole files;", flush=True)
        print("      see specs/_template/log.md", flush=True)
        ok = False

    rows = file_map_rows(log_text)
    if not rows:
        print(f"[FAIL] {rel}/log.md has no file map row (| file | action | purpose |)", flush=True)
        return False

    missing: list[str] = []
    for path, _rest in rows:
        norm = path.replace("\\", "/").strip()
        if not norm or "待建" in norm:
            continue
        if not (ROOT / norm).exists():
            missing.append(norm)
    if missing:
        print(f"[FAIL] {rel}/log.md lists {len(missing)} path(s) that do not exist:", flush=True)
        for path in missing[:10]:
            print(f"  - {path}", flush=True)
        print("      fix the path, or mark it as (待建).", flush=True)
        ok = False

    if ok:
        print(f"[ok] {rel}: spec.md + log.md, {len(rows)} file row(s)", flush=True)
    return ok


def check_progress() -> bool:
    path = ROOT / "PROGRESS.md"
    if not path.is_file():
        print("[FAIL] PROGRESS.md not found", flush=True)
        return False
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    if len(lines) > PROGRESS_MAX_LINES:
        print(f"[FAIL] PROGRESS.md is {len(lines)} lines (limit {PROGRESS_MAX_LINES})", flush=True)
        print("      it records state, not history; past work belongs to git log.", flush=True)
        return False
    print(f"[ok] PROGRESS.md {len(lines)}/{PROGRESS_MAX_LINES} lines", flush=True)
    return True


def check_troubleshooting() -> bool:
    path = ROOT / "TROUBLESHOOTING.md"
    if not path.is_file():
        print("[FAIL] TROUBLESHOOTING.md not found", flush=True)
        return False
    sections = parse_sections(path.read_text(encoding="utf-8-sig"))
    bad = [title for title, body in sections if "**原因**" not in body or "**解决**" not in body]
    if bad:
        print(f"[FAIL] {len(bad)} TROUBLESHOOTING section(s) lack **原因** or **解决**:", flush=True)
        for title in bad[:5]:
            print(f"  - {title}", flush=True)
        return False
    print(f"[ok] TROUBLESHOOTING.md {len(sections)} section(s) well formed", flush=True)
    return True


def check_spec() -> bool:
    print("\n=== guard: spec ===", flush=True)
    ok = True
    try:
        task_dir = current_task_dir()
    except RuntimeError as exc:
        print(f"[FAIL] {exc}", flush=True)
        return False

    if task_dir is None:
        print("[skip] specs/CURRENT points to no task card", flush=True)
    else:
        ok = check_task_card(task_dir) and ok

    ok = check_progress() and ok
    ok = check_troubleshooting() and ok
    return ok


def check_scope(base: str | None) -> bool:
    print("\n=== guard: scope ===", flush=True)
    try:
        task_dir = current_task_dir()
    except RuntimeError as exc:
        print(f"[FAIL] {exc}", flush=True)
        return False
    if task_dir is None:
        print("[skip] specs/CURRENT points to no task card; scope check skipped", flush=True)
        return True

    spec_file = task_dir / "spec.md"
    rel_task = task_dir.relative_to(ROOT).as_posix()
    if not spec_file.is_file():
        print(f"[FAIL] {rel_task}/spec.md not found", flush=True)
        return False

    patterns = parse_scope(spec_file.read_text(encoding="utf-8"))
    if not patterns:
        print(f"[FAIL] {rel_task}/spec.md has no scope block (or it is empty)", flush=True)
        return False

    allowed = [glob_to_regex(p) for p in (*ALWAYS_ALLOWED, *patterns)]
    print(f"task card: {rel_task} ({len(patterns)} path rules)", flush=True)

    try:
        changed = changed_paths(base)
    except RuntimeError as exc:
        print(f"[FAIL] {exc}", flush=True)
        return False

    outside = [p for p in changed if not any(r.match(p) for r in allowed)]
    if outside:
        print(f"[FAIL] {len(outside)} changed file(s) outside the task card scope:", flush=True)
        for path in outside:
            print(f"  - {path}", flush=True)
        print(f"hint: revert them, or add the path to {rel_task}/spec.md scope block", flush=True)
        print("      and note why in PROGRESS.md.", flush=True)
        return False

    print(f"[ok] {len(changed)} changed file(s), all within scope", flush=True)
    return True


def style_fragments(rel: str, text: str) -> list[tuple[int, str]]:
    """Return (start_line, css_text) for a .css file or each Vue style block."""
    if rel.endswith(".css"):
        return [(1, text)]
    found: list[tuple[int, str]] = []
    for match in _STYLE_BLOCK.finditer(text):
        start = text.count("\n", 0, match.start(1)) + 1
        found.append((start, match.group(1)))
    return found


def style_hits(rel: str, text: str) -> list[str]:
    """Flag non-zero px and hex colors outside tokens.css."""
    hits: list[str] = []
    for start, fragment in style_fragments(rel, text):
        for offset, line in enumerate(fragment.splitlines()):
            lineno = start + offset
            for match in _PX_LITERAL.finditer(line):
                if float(match.group(0)[:-2]) != 0:
                    hits.append(f"{rel}:{lineno}  px literal  |  {match.group(0)}")
            for match in _HEX_LITERAL.finditer(line):
                hits.append(f"{rel}:{lineno}  hex literal  |  {match.group(0)}")
    return hits


def check_forbidden() -> bool:
    print("\n=== guard: forbidden ===", flush=True)
    rules = [(glob_to_regex(g), re.compile(p), label) for g, p, label in BANNED]
    hits: list[str] = []

    for rel_root in SCAN_ROOTS:
        root = ROOT / rel_root
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*")):
            if not path.is_file() or path.suffix not in SCAN_SUFFIXES:
                continue
            rel = path.relative_to(ROOT).as_posix()
            applicable = [item for item in rules if item[0].match(rel)]
            is_style = path.suffix in STYLE_SUFFIXES
            if not applicable and not is_style:
                continue
            text = path.read_text(encoding="utf-8-sig", errors="replace")
            if is_style and rel != STYLE_TOKENS:
                hits.extend(style_hits(rel, text))
            for lineno, line in enumerate(text.splitlines(), start=1):
                for _, pattern, label in applicable:
                    if pattern.search(line):
                        hits.append(f"{rel}:{lineno}  {label}  |  {line.strip()[:90]}")

    if hits:
        print(f"[FAIL] {len(hits)} banned pattern hit(s):", flush=True)
        for hit in hits:
            print(f"  - {hit}", flush=True)
        print("\nhint: zero-exception rule -> fix the code, do not add an escape hatch.", flush=True)
        return False

    print("[ok] no banned patterns in source", flush=True)
    return True


def main(argv: list[str]) -> int:
    use_utf8_stdout()
    known = {"all", "spec", "scope", "forbidden"}
    command = argv[0] if argv and not argv[0].startswith("-") else "all"
    if command not in known:
        print(f"unknown command: {command} (use: {', '.join(sorted(known))})", flush=True)
        return 2

    base: str | None = None
    if "--base" in argv:
        idx = argv.index("--base")
        if idx + 1 >= len(argv):
            print("--base requires a git ref", flush=True)
            return 2
        base = argv[idx + 1]

    ok = True
    if command in {"all", "spec"}:
        ok = check_spec() and ok
    if command in {"all", "scope"}:
        ok = check_scope(base) and ok
    if command in {"all", "forbidden"}:
        ok = check_forbidden() and ok

    print("\n[guard] PASS" if ok else "\n[guard] FAIL", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
````

### 3.2 新建 scripts/check.py

11 段的顺序是刻意的：先跑秒级门禁（spec / scope / forbidden / file map），再跑最慢的两套测试。越界和禁用写法两分钟内就能发现，不必等整套测试跑完才知道白干。

- Windows 上 `pnpm` 是 `.cmd`，必须经 `shell=True` 才能启动，所以 `run()` 里分平台处理。
- `frontend tests` 一定带 `--run`：vitest 不加它会在终端里进 watch 模式，`check.py` 永远不返回。
- 任一段非零立刻 `sys.exit(returncode)`，不打「继续跑完再说」。

开发期自查可以用 `--only guard|backend|frontend`（逗号分隔可多选）指定要跑的段，或用 `--quiet` 收走子进程输出、只在失败时报错；这两个开关只服务于开发期自查，收卡仍必须全量跑。

````python
"""一键验收。任何一步失败立即以非零码退出，这是 agent 的唯一成功信号。

用法：
  uv run python scripts/check.py                   # 全量，收卡时唯一完成信号
  uv run python scripts/check.py --only backend    # 开发中只查后端，省一次全量跑
  uv run python scripts/check.py --quiet           # 只打每段结论，失败时再贴子进程输出

--only 与 --quiet 只改变"跑哪些段"和"打印多少"，不改变检查项、顺序与退出码语义。
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
IS_WIN = sys.platform == "win32"

STAGES: tuple[str, ...] = ("guard", "backend", "frontend")


def run(name: str, args: list[str], cwd: Path, *, quiet: bool) -> None:
    if not quiet:
        print(f"\n=== {name} ===", flush=True)
    # Windows 上 pnpm 是 .cmd，必须经 shell 才能启动
    command = subprocess.list2cmdline(args) if IS_WIN else args
    # quiet 时收走子进程输出：成功不刷屏，失败再原样贴出来
    result = subprocess.run(command, cwd=cwd, shell=IS_WIN, capture_output=quiet, text=quiet)
    if result.returncode != 0:
        if quiet:
            print(f"\n=== {name} ===", flush=True)
            sys.stdout.write(result.stdout or "")
            sys.stderr.write(result.stderr or "")
        print(f"\n[FAIL] {name}", flush=True)
        sys.exit(result.returncode)
    if quiet:
        print(f"[ok] {name}", flush=True)


def guard_stage(quiet: bool) -> None:
    # 硬门禁先行：越界改动 / 禁用写法都是秒级检查，不必等两套测试跑完才发现
    guards = str(ROOT / "scripts" / "guards.py")
    # 结构门禁：任务卡三件套、实现要点、文件表关键位置、PROGRESS 行数、TROUBLESHOOTING 格式
    run("guard spec", [sys.executable, guards, "spec"], ROOT, quiet=quiet)
    run("guard scope", [sys.executable, guards, "scope"], ROOT, quiet=quiet)
    run("guard forbidden", [sys.executable, guards, "forbidden"], ROOT, quiet=quiet)
    # 每次验收重建文件地图，保证它不会过期
    run("file map", [sys.executable, str(ROOT / "scripts" / "map.py")], ROOT, quiet=quiet)


def backend_stage(quiet: bool) -> None:
    run("backend lint", ["uv", "run", "ruff", "check", "."], BACKEND, quiet=quiet)
    run("backend format", ["uv", "run", "ruff", "format", "--check", "."], BACKEND, quiet=quiet)
    run("backend types", ["uv", "run", "mypy", "src"], BACKEND, quiet=quiet)
    # 异平台类型：win32 与 POSIX 的 typeshed 差异（fcntl / msvcrt 的平台守卫）只在
    # 对方目标下才暴露，本机平台验收永远看不到。
    foreign = "linux" if IS_WIN else "win32"
    run(
        f"backend types ({foreign})",
        ["uv", "run", "mypy", "--platform", foreign, "src"],
        BACKEND,
        quiet=quiet,
    )
    run("backend tests", ["uv", "run", "pytest", "-q"], BACKEND, quiet=quiet)


def frontend_stage(quiet: bool) -> None:
    run("frontend types", ["pnpm", "run", "type-check"], FRONTEND, quiet=quiet)
    run("frontend lint", ["pnpm", "run", "lint"], FRONTEND, quiet=quiet)
    # --run：单次执行，避免 vitest 在终端里进入 watch 模式卡住
    run("frontend tests", ["pnpm", "run", "test:unit", "--run"], FRONTEND, quiet=quiet)


STAGE_RUNNERS = {
    "guard": guard_stage,
    "backend": backend_stage,
    "frontend": frontend_stage,
}


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="一键验收: 任何一步失败立即非零退出")
    parser.add_argument(
        "--only",
        default="",
        help="逗号分隔，只跑这些阶段: " + " / ".join(STAGES),
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="只打每段结论，失败时才贴该段子进程输出",
    )
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    wanted = [item.strip() for item in args.only.split(",") if item.strip()]
    unknown = [item for item in wanted if item not in STAGES]
    if unknown:
        print(f"[FAIL] unknown stage: {', '.join(unknown)}", flush=True)
        print(f"      available: {', '.join(STAGES)}", flush=True)
        return 2
    selected = wanted or list(STAGES)
    for stage in STAGES:  # 顺序由这里定，--only 只做过滤，不重排
        if stage in selected:
            STAGE_RUNNERS[stage](args.quiet)
    print("\nAll checks passed.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
````

### 3.3 新建 scripts/map.py

它把所有卡 `log.md` 里的文件表合并成一张总表 `docs/plan/file-map.md`。日后修 bug 的顺序变成：查总表拿卡号 → 读那张卡的 `spec.md`，不用翻 git log。

两个坑：

1. 文件表必须是 `log.md` 里**第一个**二级标题之前的内容，脚本只读这一段（`file_map_rows()` 用 `text.split("\n## ", 1)[0]`）；正文里再放表格不会被误读，但文件表本身不能挪到后面。
2. 路径一律正斜杠、仓库相对；还没建的文件标 `（待建）`，否则 `guard spec` 会因为路径不存在而失败。

文件表的第四列是「关键位置」，由各卡自己的 `log.md` 填写（行号区间或函数名）；`map.py` 只负责把它原样搬进 `docs/plan/file-map.md`，不解析、不补全。

````python
"""合并各卡 log.md 的文件表，生成 docs/plan/file-map.md。

修 bug 的顺序：先在 file-map.md 查文件 -> 拿到卡号与关键位置 -> 读那张卡的 spec.md。
本表是生成的，不要手改；要改就去改对应卡的 log.md 再重跑本脚本。

用法：python scripts/map.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPECS_DIR = ROOT / "specs"
OUT_FILE = ROOT / "docs" / "plan" / "file-map.md"
SKIP_DIRS = {"_template"}

FILE_HEADER = "文件"


def use_utf8_stdout() -> None:
    """Windows 控制台默认 cp936，直接 print 中文会抛 UnicodeEncodeError。"""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")


def split_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def parse_rows(text: str) -> list[tuple[str, str, str, str]]:
    """只解析表头第一格是「文件」的那张表，避免把「本卡消耗」也算进来。

    第四列「关键位置」是可选的历史兼容列：旧卡只有三列时返回空串。
    """
    rows: list[tuple[str, str, str, str]] = []
    in_table = False
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            in_table = False
            continue
        cells = split_row(line)
        if not in_table:
            in_table = bool(cells) and cells[0] == FILE_HEADER
            continue
        if all(set(cell) <= set("-: ") for cell in cells):
            continue
        if len(cells) < 3 or not cells[0]:
            continue
        where = cells[3] if len(cells) > 3 else ""
        rows.append((cells[0], cells[1], cells[2], where))
    return rows


def card_id(dirname: str) -> str:
    return dirname.split("-", 1)[0]


def collect() -> tuple[list[tuple[str, str, str, str, str]], list[str]]:
    """返回 (文件, 卡, 动作, 作用, 关键位置) 列表与读到的卡目录名。"""
    entries: list[tuple[str, str, str, str, str]] = []
    cards: list[str] = []
    if not SPECS_DIR.is_dir():
        return entries, cards
    for card_dir in sorted(p for p in SPECS_DIR.iterdir() if p.is_dir()):
        if card_dir.name in SKIP_DIRS:
            continue
        log_file = card_dir / "log.md"
        if not log_file.is_file():
            continue
        cards.append(card_dir.name)
        card = card_id(card_dir.name)
        for path, action, purpose, where in parse_rows(log_file.read_text(encoding="utf-8-sig")):
            entries.append((path.replace("\\", "/"), card, action, purpose, where))
    entries.sort(key=lambda item: (item[0], item[1]))
    return entries, cards


def render(entries: list[tuple[str, str, str, str, str]], cards: list[str]) -> str:
    lines = [
        "# 文件地图（自动生成，勿手改）",
        "",
        "> 由 `uv run python scripts/map.py` 从各卡的 `specs/<卡>/log.md` 合并生成。",
        "> 修 bug 的顺序：本表查文件 -> 拿到卡号与关键位置 -> 读 `specs/<卡>/spec.md`。",
        "> 「关键位置」是那一行代码的行号区间或函数名，直接按它读，不要整文件重读。",
        f"> 覆盖 {len(cards)} 张卡、{len(entries)} 行。",
        "",
        "| 文件 | 卡 | 动作 | 作用 | 关键位置 |",
        "|---|---|---|---|---|",
    ]
    for path, card, action, purpose, where in entries:
        lines.append(f"| {path} | {card} | {action} | {purpose} | {where} |")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    use_utf8_stdout()
    entries, cards = collect()
    if not entries:
        print("[skip] no file tables found under specs/*/log.md", flush=True)
        return 0
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(render(entries, cards), encoding="utf-8", newline="\n")
    rel = OUT_FILE.relative_to(ROOT).as_posix()
    print(f"[ok] {rel}: {len(entries)} row(s) from {len(cards)} card(s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
````

### 3.4 新建 .github/workflows/ci.yml

CI 只做一件事：三个平台各跑一遍同一个 `check.py`。能跑的前提是 `backend/uv.lock` 与 `frontend/pnpm-lock.yaml` 都已入库。

````yaml
name: ci
"on": [push, pull_request]

jobs:
  check:
    name: ${{ matrix.os }}
    runs-on: ${{ matrix.os }}
    timeout-minutes: 30
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, macos-latest, windows-latest]
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
        with:
          enable-cache: true
      - uses: pnpm/action-setup@v4
        with:
          version: 9
      - uses: actions/setup-node@v4
        with:
          node-version: 22
          cache: pnpm
          cache-dependency-path: frontend/pnpm-lock.yaml
      - run: uv sync --locked --project backend
      - run: pnpm --dir frontend install --frozen-lockfile
      - run: uv run --project backend python scripts/check.py
````

## 4. 规则与任务卡

先把本节要用的文件建出来（内容分别按 4.1-4.17 粘贴）：

```powershell
$files = @(
  'rules\git.md', 'rules\backend.md', 'rules\frontend.md', 'rules\testing.md',
  'specs\_template\spec.md', 'specs\_template\log.md',
  'specs\001-skeleton\spec.md', 'specs\001-skeleton\log.md',
  'specs\CURRENT',
  'PROGRESS.md', 'AGENTS.md', 'README.md', 'TROUBLESHOOTING.md',
  'docs\plan\plan.md', 'docs\plan\frontend-plan.md', 'docs\plan\decision-log.md'
)
$files | ForEach-Object { New-Item -ItemType File -Force $_ | Out-Null }
```

`docs\plan\file-map.md` 不要手工建，它由 `scripts\map.py` 在每次 `check.py` 时生成。

### 4.1 rules/git.md

````markdown
# 提交规则

## 提交前
- 必跑 `uv run python scripts/check.py`，**退出码 0 才提交**。
- `git status` 确认没有本地临时脚本、没有 `.env`、没有 `*.db` 混进来。

## 粒度
- **一张任务卡 = 一个 commit**（大卡可以拆多个 commit，但同一 commit 不要跨卡）。
- 一个 commit 只做一件事：重构和改行为分开提交，格式化单独一次 `style:` 提交。

## 消息格式

    <type>(<scope>): <中文摘要，不超过 50 字>

    <为什么要改，一行；不写"修改了 XX 文件"这种废话>

- `type`：`feat` / `fix` / `refactor` / `test` / `docs` / `chore` / `ci` / `style`
- `scope`：`backend` / `frontend` / `scripts` / `ci` / `spec`（没有就省略括号）
- 例：`feat(backend): 新增订单创建端点并校验金额为正`

## 禁止
- `git push --force` 到 `main`；不要 rebase 已经推送过的提交。
- `git commit --no-verify`（本骨架还没有装钩子；以后加了钩子也不要绕过）。
- 一个 commit 里同时出现「改测试」和「改实现」而说不清哪个是主因——把测试改动单独提交，方便回滚。
````

### 4.2 rules/backend.md

````markdown
# 后端规则

技术栈：FastAPI · Python 3.12 · uv。参考实现：`backend/src/app/api/health.py`。

## 分层（不可跨越）
`api/` → `services/` → `repositories/`
- `api/`：只做参数校验 + 转发 service，**不写业务逻辑、不写 SQL、不拼 dict**。
- `services/`：业务规则都在这里，**不写 SQL**，不直接依赖 `fastapi.Request`。
- `repositories/`：只做数据访问，返回领域对象，不做业务判断。

跨层反向 import 一律拒绝：`repositories` 不许 import `services`。

## 接口约定
- 所有 API 输入输出必须是 Pydantic 模型（`schemas/`），禁止裸 `dict` / `Any` 当返回值。
- 金额一律 `Decimal`，禁止 `float`；序列化时用字符串，避免二进制浮点误差。
- 错误统一 `{code, message}`。本骨架还没有 `app/core/errors.py`：
  第一次需要区分错误码时**先建这个文件**（`class AppError(Exception)` + 全局 handler），
  并把它登记进 `PROGRESS.md`；在此之前不要写 `from app.core.errors import ...`。
- 时间统一带时区，禁止裸 `datetime.now()`。需要可注入时钟时先建 `app/core/clock.py`，
  规则同上：先建、先登记，再 import。

## 复用与命名
- 先用后写：`app/core/`（现有 `config.py`）里已有的不再造一遍。
  **AI 最常见的缺陷就是重写一个已有的工具函数**——动手前先 `grep` 一遍。
- 依赖注入用 `Depends`，不要模块级全局单例。

## 禁止
- `# type: ignore`（有病治病，改类型或加断言）。
- 顺手新增 `example/`、`demo_*.py`、`tmp_*.py` 之类演示文件——会被 `check.py` 的范围校验拦下，也确实会把仓库搞脏。
````

### 4.3 rules/frontend.md

````markdown
# 前端规则

技术栈：Vue 3 · Vite · TS · Pinia · pnpm。
参考实现：`frontend/src/api/client.ts`、`frontend/src/views/HomeView.vue`。

## 请求
- 所有 HTTP 请求走 `src/api/`，**组件里禁止直接 `fetch` / `axios`**。
- `src/api/` 里只做「拼 URL + 类型标注 + 错误归一」，返回值必须有显式类型，禁止 `any`。
- 后端错误统一 `{code, message}`，前端在 `src/api/` 里转成 `ApiError` 再抛，组件只处理 `ApiError`。

## 状态与逻辑
- 跨组件共享状态进 Pinia（`src/stores/`），单组件状态留在组件里，别为了「统一」把局部状态塞进 store。
- 可复用的纯逻辑进 `src/utils/`，可复用的有状态逻辑进 `src/composables/`（`useXxx`）。
- 组件内禁止写业务校验规则的副本——规则以后端为准，前端只做即时提示。

## 组件
- 单文件超过 ~150 行就考虑拆子组件或抽 composable。
- props / emits 必须显式声明类型（`defineProps<Props>()`），禁止 `defineProps()` 裸用。
- 所有 `v-for` 必须有稳定 `:key`，禁止用 index 当 key（列表会重排时）。

## 禁止
- `as any`、`// @ts-ignore`、`// @ts-expect-error`（`scripts/guards.py` 会拦）。
- `.skip` / `.only` 留在提交里（`.only` 会让其余测试静默不跑）。
- 内联 `style` 承载布局；样式写在 `<style scoped>`。
````

### 4.4 rules/testing.md

````markdown
# 测试规则

后端 `pytest`（`backend/tests/`），前端 `vitest`（`frontend/src/__tests__/`，`*.spec.ts`）。

## 写测试的顺序
1. 先写下失败用例（描述期望行为），确认它**因为功能没写而失败**，不是因为 import 错误。
2. 再改实现，把它跑绿。
3. 最后跑 `uv run python scripts/check.py`，全部段落通过才算完成。顺次是：
   3 道 guard（spec / scope / forbidden）→ `file map` 重建 → 后端 4 道
   （lint / format / types / tests）→ 前端 3 道（types / lint / tests）。
   `guard spec` 会拦：任务卡缺 `log.md`、残留 `tasks.md`、`log.md` 文件表为空或路径不存在、
   `PROGRESS.md` 超过 60 行、`TROUBLESHOOTING.md` 某条缺「原因」或「解决」。

## 只测行为，不测实现
- 断言用户/调用方能观察到的结果：HTTP 状态码、响应体字段、渲染出来的文本。
- 前端优先 `getByRole` / `getByText` / `user-event`，**不要断言组件内部 state、私有方法、DOM 结构层级**——那是实现细节，重构就碎。
- 后端用 `TestClient` 走真实路由，别直接调 service 内部方法当「集成测试」。

## 命名与结构
- 用例名写「行为 + 条件」：`test_create_order_rejects_negative_amount`。
- 一个用例只表达一个意图；多个断言可以，但要指向同一行为。
- 共享 fixture 放 `conftest.py`，禁止在每个文件里复制同一份 setup。

## 边界必须覆盖
每个新端点/新组件至少覆盖：正常路径、缺参/非法参、边界值（0、负数、超长、空列表）、重复调用（幂等性）。

## 禁止
- 为了让测试变绿而改断言（要改就在 `PROGRESS.md` 写清理由和原断言为什么错）。
- 注释掉断言、`@pytest.mark.skip`、`.skip` / `.only` —— `scripts/guards.py` 会拦。
- mock 掉被测对象本身（等于没测）。只能 mock 外部边界：网络、时间、随机数、文件系统。
````

### 4.5 specs/_template/spec.md

新增「实现要点」节是为了实现期照抄签名 / 字段名 / 错误码，不必回读 DoD。

````markdown
# NNN — <一句话标题>

> 开卡日期：<YYYY-MM-DD> ｜ 文件地图：`log.md`

## 背景与目标
<为什么做、做完之后什么变了。1-3 条，按优先级。>

## 验收标准（DoD）
做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`Tn`；讨论时用 `T2` 指第 2 条。

- [ ] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [ ] T2 <可被判定的结果，不要写"代码质量好"这种无法验收的话>
- [ ] T3 <每个新行为至少一条>

## 实现要点（实现期照抄这一节，不用回读 DoD）

- 新函数：`backend/src/app/services/ports.py` 的 `kill(pid: int, create_time: float) -> KillResult`
- 新字段：`risk_level: Literal['safe', 'caution', 'blocked']`；`connections: int | None`
- 错误码：`port_process_blocked`（403）、`port_process_changed`（409）
- 无：纯文档或配置卡就写这一行，别留空

## 范围

```scope
# 优先写具体文件路径；确实整个目录才写 glob。改这里之外的文件 guard 会拦。
backend/src/app/tools/codex.py
backend/tests/test_codex.py
```

反例（等于没写范围，会被后续卡沿用而失控）：`backend/**`

## 边界用例（实现时必须想到）
1. <空值 / 缺参 / 超长>
2. <重复调用 / 幂等>
3. <权限 / 并发>

## 不做（明确划界）
- <这次明确不碰的东西，防止 AI 顺手扩张>

## 验收记录

命令：`uv run python scripts/check.py`

```text
待填
```
````

### 4.6 specs/_template/log.md

这一份替代了旧版的 `tasks.md`，替换的理由比内容重要：

| | `tasks.md`（旧） | `log.md`（现） |
|---|---|---|
| 记什么 | 这张卡要做的几步 | 这张卡动了哪些文件 |
| 和别处的关系 | 与 `spec.md` 的 DoD 重复 | 是 `docs/plan/file-map.md` 的唯一来源 |
| 收卡时 | 没人再读 | 用 `git diff --name-only` 校准，预测与实际的差集就是 scope 漂移证据 |

开卡时写的是**预测**，收卡时改成**实际**。`tasks.md` 现在存在即被 `guard spec` 判失败，别建。

文件表固定四列，第四列填行号区间或函数名；实现期只读那一段，不必通读整个文件。

````markdown
# NNN 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 `（待建）`。
> `scripts/map.py` 会把所有卡的这张表合并成 `docs/plan/file-map.md`，修 bug 时只读那一份。

| 文件 | 动作 | 作用（一句话） | 关键位置（行号区间或函数名） |
|---|---|---|---|
| backend/src/app/tools/codex.py | 新建 | Codex `config.toml` 的读取与写入 | `load()` / `save()` 约 40-90 行 |

「关键位置」写实现时要改的行号区间或函数名。它的唯一用途是让下一次只读那一段，
而不是把整个文件读进上下文；收卡校正预测时一起更新。

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 待填 |
| 工具调用次数 | 待填 |
| 会话数 | 1 |
````

### 4.7 specs/001-skeleton/spec.md（一张填满的卡长什么样）

先复制模板再填。填完的主体长这样（`验收记录` 在收卡时才写，格式见 4.5 模板末尾）：

````markdown
# 001 — 骨架可验收

> 开卡日期：2026-11-22 ｜ 文件地图：`log.md`

## 背景与目标
1. 后端能起、`/api/health` 返回 ok，且有 1 个通过的测试。
2. 前端能起、首页显示 `Health: ok`，`type-check` / `lint` / `vitest` 全绿。
3. 一条命令 `uv run python scripts/check.py` 能同时验完后端与前端，且改错范围会被拦住。

## 验收标准（DoD）

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 `/api/health` 返回 `{"status":"ok"}`，且有 `test_health.py` 覆盖
- [x] T3 前端首页显示 `Health: ok`，`type-check` / `lint` / `vitest` 全绿
- [x] T4 `specs/CURRENT` 指向本卡时，在 `scope` 之外新增文件会让 `guard scope` 失败
- [x] T5 仓库没有 `HEAD`、`specs/CURRENT` 为 `none`、`spec.md` 无 scope 块三种边界都不崩

## 范围

```scope
# 001 是骨架卡，必须覆盖全部骨架文件；从 002 起收窄到具体文件路径。
.gitattributes
.gitignore
.env.example
README.md
AGENTS.md
PROGRESS.md
TROUBLESHOOTING.md
rules/**
scripts/**
specs/**
docs/**
.github/**
backend/**
frontend/**
```

## 边界用例（实现时必须想到）
1. 仓库还没有任何 commit（无 `HEAD`）时，`guard scope` 不能崩。
2. `specs/CURRENT` 写成 `none` 时，`guard scope` 跳过而不是失败，`guard spec` 同样跳过。
3. `spec.md` 里没有 scope 块时，`guard scope` 必须失败，不允许「默认全放行」。

## 不做（明确划界）
- 不接数据库、不接鉴权、不做部署脚本。
- 不引入 e2e / Playwright。
````

`001` 是唯一的例外：它是骨架卡，scope 只能写成整棵树。从 `002` 起一律写具体文件路径——写成 `backend/**` 等于没写范围，后面每张卡都会沿用这种写法，范围约束就废了。

### 4.8 specs/001-skeleton/log.md

骨架卡的文件地图约等于整棵树，所以它偏长；后面每张卡只有两三行。三个字段的写法：路径写仓库相对、正斜杠；动作只有新建 / 修改 / 删除三档；作用一句话说清这个文件干什么。

````markdown
# 001 文件地图

> 骨架卡，登记的是建仓时落地的文件。

| 文件 | 动作 | 作用（一句话） |
|---|---|---|
| AGENTS.md | 新建 | 硬性约定：命令、读取顺序、开卡/收卡、零例外 |
| README.md | 新建 | 项目说明与本地启动方式 |
| PROGRESS.md | 新建 | 当前状态 / 未决问题 / 下一步，上限 60 行 |
| TROUBLESHOOTING.md | 新建 | 现象 → 原因 → 解决，只增不删 |
| .gitattributes | 新建 | 固定 `* text=auto eol=lf`，避免 CRLF 误报越界 |
| .gitignore | 新建 | 忽略 `.venv` / `node_modules` / `*.db` / `.env` |
| rules/backend.md | 新建 | 后端分层（api → services → repositories）与接口约定 |
| rules/frontend.md | 新建 | 前端请求 / 状态 / 组件约束 |
| rules/testing.md | 新建 | 测试顺序、只测行为、边界必须覆盖 |
| rules/git.md | 新建 | 提交粒度与消息格式 |
| scripts/guards.py | 新建 | `scope` / `forbidden` / `spec` 三道门禁 |
| scripts/check.py | 新建 | 一键验收，串起全部检查 |
| scripts/map.py | 新建 | 合并各卡 `log.md` 生成 `docs/plan/file-map.md`（v2 追加） |
| docs/plan/plan.md | 新建 | 总计划、里程碑、覆盖矩阵、待拍板（替代 test-plan.md） |
| docs/plan/frontend-plan.md | 新建 | 前端 IA / 线框 / tokens 三章 |
| docs/plan/decision-log.md | 新建 | ADR 决策日志 |
| docs/plan/file-map.md | 新建 | 由 `map.py` 自动生成的总索引，勿手改 |
| backend/pyproject.toml | 新建 | 后端依赖与 ruff / mypy / pytest 配置 |
| backend/uv.lock | 新建 | 依赖锁文件 |
| backend/src/app/main.py | 新建 | FastAPI 应用入口，挂载 `/api` 路由 |
| backend/src/app/api/health.py | 新建 | `GET /api/health` 返回 `{"status":"ok"}` |
| backend/src/app/core/config.py | 新建 | 应用配置读取 |
| backend/tests/test_health.py | 新建 | health 端点测试 |
| frontend/package.json | 新建 | 前端依赖与脚本（type-check / lint / vitest） |
| frontend/vite.config.ts | 新建 | dev server 与 `/api` 代理 |
| frontend/vitest.config.ts | 新建 | 前端单测配置 |
| frontend/index.html | 新建 | Vite 入口 HTML |
| frontend/src/main.ts | 新建 | 挂载 Vue 应用 |
| frontend/src/App.vue | 新建 | 根组件 |
| frontend/src/style.css | 新建 | 全局样式 |
| frontend/src/router/index.ts | 新建 | 路由表 |
| frontend/src/api/client.ts | 新建 | 统一请求封装与 `ApiError` 归一 |
| frontend/src/views/HomeView.vue | 新建 | 首页，显示 `Health: ok` |
| frontend/src/__tests__/App.spec.ts | 新建 | 首页渲染测试 |
| .github/workflows/ci.yml | 新建 | 三平台 CI：后端 lint / 类型 / 测试 + 前端类型 / lint / 测试 |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 未记录（v2 之前的卡没有记账） |
| 工具调用次数 | 未记录 |
| 会话数 | 多 |
````

### 4.9 specs/CURRENT

一个文件只放一行：当前正在做的卡号。写 `none` 表示没有在做的卡，此时 `guard spec` 与 `guard scope` 都跳过而不是失败——否则仓库初始化第一天就跑不起来。

```text
none
```

### 4.10 PROGRESS.md

只记三块：当前状态 / 未决问题 / 下一步。**不记「刚解决了什么」**——那属于 git log，写了就该删。超过 60 行 `guard spec` 直接失败：它一超长就说明又开始记历史了，而这段历史每张卡都会被重新读进上下文，是这类项目最大的隐性开销。

````markdown
# PROGRESS

> 只写三块，上限 60 行（`guard spec` 会拦）。已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 001 骨架已验收：后端 `/api/health` + 1 个测试；前端首页显示 `Health: ok`；`check.py` 全绿；CI 三平台接通。
- 文档流程 v2 已落地：每卡 `log.md` 文件地图、`scripts/map.py` 生成总索引、`guard spec` 结构校验。
- 最后更新：2026-11-25

## 未决问题
- 无

## 下一步
- 开 002。总计划见 `docs/plan/plan.md`；前端三章见 `docs/plan/frontend-plan.md`。
````

### 4.11 AGENTS.md

唯一给 agent 读的总纲，其余文档都是它的下位文件。相对旧版加了四样东西：「一条会话 = 一张卡」「开工前读什么（按顺序，rules 按需读，不整篇读）」「开卡四步 / 收卡四步」「每份文档只管一件事」表。

````markdown
# AGENTS.md

硬性约定。本文件只写**代码里看不出来**的约束与验证命令；细则在 `rules/`，任务边界在 `specs/`。
目标：任何一次开工，要读的文件数固定，不随卡片数量增长。

## 命令
| 目的 | 命令 |
|---|---|
| 一键验收（唯一完成信号） | `uv run python scripts/check.py` |
| 只跑一段 / 只看结论 | `uv run python scripts/check.py --only backend`／`--quiet`（开发中自查，不替代收卡全量） |
| 单测某个文件 | `cd backend; uv run pytest tests/test_health.py -q` |
| 起服务 | `cd backend; uv run python -m app.dev`（热重载；Windows 必须用这个，见 TROUBLESHOOTING）／ `cd frontend; pnpm dev` |
| 重建文件地图 | `uv run python scripts/map.py` |

## 一条会话 = 一张卡
做完一张卡就结束会话，下一张卡开新会话。跨卡累积的上下文是 token 膨胀的最大来源，
比任何文档都大。交接只靠三样东西：`PROGRESS.md`、当前卡的 `spec.md`、`log.md`。

## 开工前读什么（按顺序，读到够用就停）
1. 本文件。
2. `specs/CURRENT` 指向的那张卡的 `spec.md`（要什么、边界在哪）。
3. 同一张卡的 `log.md`（改哪几个文件、每个文件干什么）。
4. `PROGRESS.md`（当前状态、未决问题、下一步）。
5. `rules/` **按需读**：改后端才读 `rules/backend.md`；改前端才读 `rules/frontend.md`；
   写测试读 `rules/testing.md`；要提交读 `rules/git.md`；升 SDK 读 `rules/sdk-upgrade.md`。不相干的不要读。
6. `TROUBLESHOOTING.md` **不要整篇读**：遇到报错时用报错原文 grep 它，命中了再读那一条。
7. `docs/plan/decision-log.md` **不是必读**：这里存放已拍板决策的「为什么」；要翻旧账、改主意，或追 `PROGRESS.md` 里的 ADR 编号时才查。

## 开卡（四步，一步别省）
1. 把 `specs/_template/` 复制成 `specs/NNN-短名/`。
2. 填 `spec.md`：DoD 写成可勾选清单；scope 优先写**具体文件路径**，确实整目录才写 glob；
   边界用例至少 3 条；再补「实现要点」：新函数签名、新字段名、错误码，实现期照抄不回读 DoD。
3. 填 `log.md`：先写**预测**要碰的文件、一句话作用与「关键位置」（行号区间或函数名，实现期只读那一段）；
   还没建的文件标 `（待建）`。
4. 把 `specs/CURRENT` 改成 `NNN`。

## 收卡（四步）
1. `git diff --name-only` 核对 `log.md`：把预测改成实际，多退少补。
2. 在 `log.md` 的「本卡消耗」记一行输入 / 输出 token 与工具调用次数。
3. `spec.md` 勾 DoD，把 `check.py` **完整输出**贴进「验收记录」。
4. `check.py` 退出码 0 → 一个 commit。`PROGRESS.md` 的三块改写成**当前这一条**：当前状态顶掉上一条，
   不追加「001 已完成 / 002 已完成」这类流水；历史留在 `git log` 和 `spec.md` 的验收记录里。

## 零例外（已机器化，别靠自觉）
1. `check.py` 退出码不是 0 就不算完成；报告完成必须贴完整输出。
2. 禁用 `# type: ignore`、`as any`、`@ts-ignore`、`.skip`、注释掉断言 → `scripts/guards.py` 会拦。
3. 只改当前任务卡 `spec.md` 中 scope 块列出的路径；要动别的先改任务卡。
4. 不准为让测试变绿而改断言；必须改就在 `PROGRESS.md` 写理由。
5. 新增依赖必须写明理由，且同步更新 `uv.lock` / `pnpm-lock.yaml`。
6. 实现 30 分钟仍无法让 `check.py` 退出码为 0：停止编码，在 `PROGRESS.md`「未决问题」
   写清卡在哪一步、报错原文、已试过的两种思路，然后向用户汇报。不准扩大 scope，不准改断言。
7. 文档或代码有歧义：先问，别猜，别先改代码。
8. 指定为管理员时，可豁免非规则类文件的部分限制。
9. `specs/<卡>/tasks.md` 已废弃，进度与验收记录都写在 `spec.md` 里（`guard spec` 会拦）。

## 每份文档只管一件事（互相抄就是重复计费）
| 文件 | 只写 | 不写 |
|---|---|---|
| `PROGRESS.md` | **最后一条**当前状态快照（新条顶掉旧条，不追加按卡流水）、未决问题、下一步；上限 30 行 | 已完成清单、历史、逐卡进度记录 |
| `docs/plan/decision-log.md` | 已拍板决策的 ADR + 顶部一句话索引（背景、决定、代价、已否决方案） | 进度、未决问题、实现细节 |
| `specs/<卡>/spec.md` | 这张卡要什么、边界、实现要点、验收记录 | 其它卡的事 |
| `specs/<卡>/log.md` | 这张卡碰了哪些文件、为什么、关键位置 | 需求讨论 |
| `docs/plan/file-map.md` | 由 `map.py` 自动生成，别手改 | — |
| `TROUBLESHOOTING.md` | 现象 → 原因 → 解决，只增不删 | 进度、计划 |
| `docs/plan/plan.md` | 总计划、里程碑、覆盖矩阵、待拍板；上限 200 行 | 单卡细节 |
| `docs/plan/frontend-plan.md` | 前端 IA、线框、tokens | 实现细节 |

## 参考实现
`backend/src/app/api/health.py`、`backend/tests/test_health.py`、`frontend/src/api/client.ts`。
````

### 4.12 README.md

````markdown
# FastAPI + Vue 骨架

一个带一键验收与规则护栏的 FastAPI + Vue 全栈骨架。

## 开发环境
- 后端：Python 3.12 + uv（`backend/`）
- 前端：Vue 3 + Vite + pnpm（`frontend/`）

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
````

### 4.13 TROUBLESHOOTING.md

只记踩过的坑，每条固定三行：症状（报错原文）／`**原因**`／`**解决**`，缺任一段 `guard spec` 会失败。用法是拿报错原文去 grep，**不要整篇读**——它只会越来越长，读它是纯开销。

````markdown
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
````

### 4.14 docs/plan/plan.md（总计划，上限 200 行）

这里只给骨架，内容按项目填。上一版把总计划写到 696 行，三分之二是从未开工的方向拆解和与 `spec.md` 重复的每卡描述；真正被反复回看的只有下面这些块，所以只留它们：

````markdown
# 总计划

## 0. 上一版错在哪      # 症状 | 根因 | 这版怎么处理，一张表
## 1. 一句话产品        # 一句话，能被别人复述
## 2. 三条策略          # 每条都写「由此砍掉了什么」，否则策略只是口号
## 3. 功能清单          # F-01 ~ F-NN，一行一条
## 4. 范围              # 做 / 不做，两张清单
## 5. 领域模型与命名     # 名词表：一个词只有一个意思
## 6. 状态矩阵          # 每个实体有哪几种状态 × 界面上怎么表现 × 能不能写
## 7. 前端策略          # 指向 frontend-plan.md
## 8. 里程碑与任务卡     # 卡号 | 标题 | 人日 | 依赖
## 9. 需求覆盖矩阵       # F-xx → 落点卡 → 可观察的验收锚点
## 10. 依赖顺序          # 关键路径，写成一串箭头
## 11. 每卡节奏          # 开卡做什么、收卡交什么
## 12. 待拍板            # D-1..D-N，每条都是「做 / 不做 + 为什么」
## 13. 风险与对策
````

人日估算按经验乘 1.5~2 倍再用它做承诺，否则一定会延期。

### 4.15 docs/plan/frontend-plan.md（三章）

前端不画在设计工具里，代码即设计稿。顺序固定：先信息架构，再线框，最后 tokens；跳步就是边写边想，返工从这一步开始。

````markdown
# 前端计划：IA / 线框 / tokens

# 第一章 IA（信息架构）
## 1.1 页面清单与路由        # 路由 | 页面名 | 一句话职责
## 1.2 每页的信息层级        # 谁最重要，次要的怎么降级
## 1.3 空状态与错误状态       # 每页都要列全，别等实现时现编

# 第二章 线框（ASCII）
## 2.1 <页面>                 # 一张图 + 三条说明：什么固定、什么滚动、什么可折叠

# 第三章 tokens
## 3.1 间距与字号             # 有限档，不写裸数值
## 3.2 语义色                 # 十六进制只在这里出现
## 3.3 三条硬规则             # 例如：.vue 里不许出现字面量颜色
````

约束写死才有用：`.vue` 里的 `px` 只能是 `0` 或来自 `tokens.css`；十六进制颜色只允许出现在 `tokens.css`；组件不许直接 `fetch`。这三条靠 code review 记不住，能进 lint 就进 lint。

### 4.16 docs/plan/decision-log.md（ADR）

每个「以后可能被问为什么」的决定一条，一节写完；超过一屏就是写多了。

ADR 标题要写成结论句（「用 SQLite 而不是 Postgres」），不要写成话题名（「数据库选型」）：三个月后只看标题就该知道当时拍板了什么。

`decision-log.md` 顶部维护一份「一句话结论 + ADR 号」的快速索引，新增 ADR 时同步补一行；读索引仍不够再读全文。

````markdown
# 决策日志

## ADR-001 <决定一句话>
- 背景：<当时面对什么问题>
- 决定：<选了什么>
- 代价：<放弃了什么>（这条最容易被跳过，而它恰好是三个月后最想知道的）
````

### 4.17 docs/plan/file-map.md（生成物）

由 `scripts/map.py` 每次验收时重建，内容是「文件 → 动作 → 作用 → 卡号」。放进版本库是为了让 git 看不到的导航信息也能 diff；**不要手改**，改了会被覆盖。

## 5. 首次验收与提交

### 5.1 跑一键验收

在仓库根目录执行：

```powershell
uv run python scripts/check.py

# 开发期自查：只跑一段 / 只看结论
uv run python scripts/check.py --only backend
uv run python scripts/check.py --quiet
```
`--only` 与 `--quiet` 只用于开发期自查；收卡必须全量跑并贴完整输出，退出码 0 才算完成。

期望看到 11 段 `=== ... ===`，顺序固定，最后一行是 `All checks passed.`，退出码 0。

第一次跑最容易在这几处失败，对照排查：

| 失败段落 | 常见原因 |
|---|---|
| `guard spec` | `specs/CURRENT` 指向的卡缺 `spec.md` 或 `log.md`；`log.md` 里列了不存在的路径又没标 `（待建）`；`PROGRESS.md` 超 60 行 |
| `guard scope` | `specs/001-skeleton/spec.md` 不存在，或 scope 没覆盖骨架路径 |
| `guard forbidden` | 源码里残留 `as any` / `# type: ignore` / `@ts-ignore` |
| `file map` | 某张卡的 `log.md` 没有文件表，或表头不是 `\| 文件 \| 动作 \| 作用 \|` |
| `backend lint` / `backend format` | 未使用的 import（如 `AsyncIterator`）、空行不规范 |
| `backend types` | 函数缺返回类型注解 |
| `backend tests` | `health.py` 里 import 缺失或路由路径不是 `/api/health` |
| `frontend types` | `./router`、`./api/client` 没建，或测试断言文本与模板不一致 |
| `frontend lint` | 未使用的 import（eslint 的 `no-unused-vars` 不会自动修） |
| `frontend tests` | 没传 `router` 插件，或 jsdom 环境没生效 |

### 5.2 首次提交

```powershell
git add -A
git commit -m "chore: 初始化 FastAPI + Vue 骨架并接通一键验收"
```

提交前确认 `git status` 里没有 `.env`、`*.db`、`node_modules/`。

### 5.3 人工确认

```powershell
# 终端 1
cd backend
uv run uvicorn app.main:app --reload --port 8000

# 终端 2
cd frontend
pnpm dev
```

浏览器打开 `http://localhost:5173`，看到 `Health: ok` 即通过。

### 5.4 之后每做一件事

**开卡**（新开一条会话，只做这张卡）：

1. 复制 `specs/_template/` 为 `specs/NNN-<短名>/`；
2. 填 `spec.md` 的 DoD、`scope`（写具体文件路径）、边界用例、不做；
3. 把 `log.md` 的文件表当**预测**先写出来，还没建的标 `（待建）`；
4. 把 `specs/CURRENT` 改成 `NNN`；
5. 开工前按 `AGENTS.md` 的顺序读：本文件 → `spec.md` → 本卡 `log.md` → `PROGRESS.md` → `rules/` 按需。

**收卡**：

1. `uv run python scripts/check.py` 退出码 0，把**完整输出**贴进 `spec.md` 的「验收记录」；
2. `git diff --name-only` 校准 `log.md` 的文件表，把预测改成实际；预测与实际的差集就是 scope 漂移证据；
3. 把本卡消耗（输入 / 输出 token、工具调用次数、会话数）填进 `log.md`；
4. 一张卡一个 commit。

每张卡收尾时问自己：改了什么、为什么这么改、下次遇到同类问题从哪里查——三个都答得出才算做完；答不出就是文档或代码结构出了问题，而不是「大概懂了」。

## 附：本文档怎么维护

1. §3、§4 围栏里的内容是骨架仓库的**逐字副本**，不是重写的。改了仓库却不改这里，下次照着做就会建出过期骨架；两侧不一致时一律以仓库为准。
2. 复制代码块时别把围栏一起粘进去。本文档里含反引号的脚本用四个反引号包围，粘的时候要连围栏一起看清。
3. 改完本文档，在骨架仓库里跑一遍 `check.py` 再提交：文档本身不过门禁，但能证明围栏没粘错。
4. §1、§2 的每个代码块都用 `py_compile`、`ruff`、`eslint`、`vue-tsc` 实际校验过；脚手架命令基于 create-vue 3.24.0，升级后以 `pnpm create vue@latest --help` 为准。
5. 目标读者是三个月后的自己：能照着做出一个跑得起来的骨架，比写得好读重要。
