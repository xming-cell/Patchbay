# 025 — `/env` 重做

> 开卡日期：2026-12-13 ｜ 文件地图：`log.md`

## 背景与目标
1. 将环境变量页改为与 `/ports` 一致的工具条卡 + 紧凑表格卡，让长变量与 PATH 不再撑开首屏。
2. 让用户能搜索、筛选、检查 PATH 条目，并安全查看和复制密钥。
3. 保留 Windows / WSL 来源分组和既有只读边界；不写注册表或修改变量。

## 验收标准（DoD）
做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`Tn`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，完整输出贴进文末「验收记录」
- [x] T2 页头继续使用共享 `PageHeader`；工具条含用户/系统分段及各自计数、搜索和「仅密钥 / 仅路径 / 用户覆盖」筛选；搜索匹配变量名、原值及展开值并显示结果数。
- [x] T3 表格为独立卡片，表头粘性；变量行高 44px，名称列 240px，值单行省略，操作列 88px；1440×900 首屏至少显示 12 行，1280px 且 125% 缩放无横向滚动，按钮文字对比度至少 4.5:1。
- [x] T4 每次至多展开一行；详情显示完整值、来源范围、注册表类型与展开值。PATH 默认仅显示不超过 44px 的摘要；展开详情以表格列出序号、重复、存在性、单条复制与打开目录。
- [x] T5 Windows 环境变量响应增加 `registry_type` 与安全的 `expanded_value`；PATH 条目增加 `duplicate` 与 `exists: bool | null`。PATH 存在性检查总预算 500ms，超时/不可判定为 `null`；WSL PATH 使用冒号分隔、Windows PATH 使用分号分隔。
- [x] T6 密钥复制在揭示前不可操作；揭示值 60 秒自动隐藏，切范围或刷新立即清除；普通快照及导出仍不含密钥明文。
- [x] T7 页面含 6 行加载骨架、可重试错误、空态与无匹配态；键盘可走完分段、搜索、行展开和动作；目录打开不会执行 shell 命令。
- [x] T8 更新聚焦的后端 API/服务与前端页面测试，覆盖普通值、PATH 重复/缺失/未知/超时、密钥引用脱敏、搜索过滤、密钥复制门控/自动隐藏、来源切换清理和错误恢复。

## 实现要点（实现期照抄这一节，不用回读 DoD）

- `PathEntry`：`raw: str`、`expanded: str`、`duplicate: bool`、`exists: bool | None`。
- `EnvVariable`：新增 `expanded_value: str`、`registry_type: str | None`；密钥字段 `value` 与 `expanded_value` 均保持遮罩，明文只从已有 reveal 端点获取。
- `RawEnvVar`：增加 `registry_type: str | None = None`；Windows 注册表源映射 `REG_SZ` / `REG_EXPAND_SZ`，其它类型保留可读类型名；WSL 为 `null`。
- `EnvVarsService._lookup(...)`：所有密钥名称的值在展开查找表中替换为完整遮罩，避免普通变量或 PATH 引用密钥时泄漏明文。
- `EnvVarsService._build_scope(...)`：根据来源使用 `;` / `:` 分割 PATH；重复按规范化后不区分大小写的 expanded 路径识别；本机目录检测共用 500ms 单调时钟预算，单次检查异步运行且只允许一个探针；超时、WSL 路径或 UNC 路径均为 `null`。
- 新 API：`POST /api/env/open-path`，请求 `OpenPathRequest(path: str, source: EnvSourceName, distro: str)`、响应 `OpenPathResult(opened: bool, message: str)`；仅启动资源管理器打开目录，使用固定可执行文件与 argv、`shell=False`。WSL 绝对路径转换为 `\\wsl.localhost\<distro>\...`。
- 前端：`EnvView` 持有搜索、过滤、揭示与 60s 定时器；`EnvScopePanel` 持有单行展开；`EnvVarRow` 展示紧凑行与详情；PATH 条目表由 `EnvPathEntries.vue` 渲染。
- 错误继续使用项目现有 `{code, message}` / `ApiError`；不新增运行时依赖，不写注册表、不修改环境变量。

## 范围

```scope
# 优先写具体文件路径；确实整个目录才写 glob。改这里之外的文件 guard 会拦。
backend/src/app/schemas/env.py
backend/src/app/repositories/windows_env.py
backend/src/app/services/env_vars.py
backend/src/app/api/env.py
backend/tests/support.py
backend/tests/test_env_vars.py
backend/tests/test_env_api.py
frontend/src/api/env.ts
frontend/src/views/EnvView.vue
frontend/src/components/env/EnvScopePanel.vue
frontend/src/components/env/EnvVarRow.vue
frontend/src/components/env/EnvPathEntries.vue
frontend/src/components/env/EnvVariableDetails.vue
frontend/src/__tests__/EnvView.spec.ts
specs/CURRENT
specs/025-env-redesign/spec.md
specs/025-env-redesign/log.md
docs/plan/file-map.md
docs/superpowers/specs/2026-12-13-env-redesign-design.md
docs/superpowers/plans/2026-12-13-env-redesign.md
PROGRESS.md
```

反例（等于没写范围，会被后续卡沿用而失控）：`backend/**`

## 边界用例（实现时必须想到）
1. 空 PATH、重复路径、不存在路径以及检查预算耗尽分别得到正确条目和警告/未知状态。
2. `%VAR%` 展开与 WSL `$HOME`/冒号 PATH 不串源；密钥原值和展开值都不能从普通快照或导出泄漏。
3. 多发行版同名 PATH 不交叉，WSL 路径不能被当成 Windows 本地路径统计。
4. 揭示期间切 scope 或刷新后，旧密钥立即隐藏；复制密钥必须基于当前揭示值。
5. 路径包含空格、中文或 shell 元字符时，打开目录仍作为单一 argv 参数，不会执行 shell。
6. PATH 间接引用密钥时，快照、展开值、条目和导出都不能包含密钥明文；慢速本机路径探测不能阻塞快照。

## 不做（明确划界）
- 不写入或删除任何环境变量，不修改注册表；打开系统对话框仍是唯一修改入口。
- 不改变 `/ports`、`/packages`、WSL 采集/缓存策略或密钥识别规则。
- 不新增 PATH 自动修复、环境变量编辑、批量复制或跨来源合并。
- 不新增运行时依赖。

## 验收记录

命令：`uv run python scripts/check.py`

```text
=== guard spec ===

=== guard: spec ===
[ok] specs/025-env-redesign: spec.md + log.md, 21 file row(s)
[ok] PROGRESS.md 15/30 lines
[ok] TROUBLESHOOTING.md 17 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/025-env-redesign (21 path rules)
[ok] 21 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 600 row(s) from 30 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
94 files already formatted

=== backend types ===
Success: no issues found in 55 source files

=== backend types (win32) ===
Success: no issues found in 55 source files

=== backend tests ===
........................................................................ [ 17%]
........................................................................ [ 34%]
...........................................s............................ [ 51%]
........................................................................ [ 68%]
........................................................................ [ 85%]
...........................................................              [100%]
420 passed, 1 skipped in 10.82s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend


 Test Files  24 passed (24)
      Tests  135 passed (135)
   Start at  18:43:17
   Duration  10.42s (transform 24.77s, setup 1.50s, import 46.03s, tests 19.10s, environment 59.55s)


All checks passed.
```
