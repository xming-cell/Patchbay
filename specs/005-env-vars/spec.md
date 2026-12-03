# 005 — 环境变量只读 + 原生入口

> 开卡日期：2026-12-03 ｜ 文件地图：`log.md`

## 背景与目标

1. 补齐 F-06 / F-07：一个独立可用的 `/env` 页，读 Windows User / Machine 两套环境变量，PATH 拆成条目，密钥默认打码；不提供任何写入入口（ADR-010）。
2. 修改仍交给系统：`POST /api/env/open-editor` 只以固定 argv 启动 `rundll32.exe sysdm.cpl,EditEnvironmentVariables`（`shell=False`），失败或非 Windows 回退到应用内教程，教程同时落 `docs/guides/env-vars.md`。
3. 本卡交付独立页面与路由，暂不接左导航；006 再把 `/env` 收编进模块壳（已拍板）。非 Windows 返回 `supported=false` + 教程，测试注入假 env source，Windows 上跑真实注册表读取。

## 验收标准（DoD）

做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`T10`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 `GET /api/env` 一次返回 user / machine 两个 scope；Windows 从 HKCU\\Environment 与 HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Environment 真实读取，变量按名称稳定排序；非 Windows 返回 `supported=false`、空 scopes，不抛 500
- [x] T3 密钥默认打码：名称命中 KEY / TOKEN / SECRET / PASSWORD / PASSWD / CREDENTIAL / AUTH（不区分大小写）时，列表与导出里的值只保留首尾各 4 位、中段用 `•` 遮住；短值整体遮住；响应带 `is_secret`，但不带明文
- [x] T4 `GET /api/env/variable` 只为密钥变量返回明文；未知变量 404 `env_var_not_found`，非密钥变量 400 `env_not_secret`；非 Windows 400 `env_unsupported`
- [x] T5 PATH 按 `;` 拆成 `entries`（raw + expanded），空条目丢弃并在 warnings 里说明数量；非 PATH 变量保持原值；大小写不同的 `Path` 也按 PATH 处理
- [x] T6 `GET /api/env/export` 返回 `values_revealed=false` 的 JSON，所有密钥仍是打码值；前端导出下载同一份内容并提示「密钥已打码」
- [x] T7 `POST /api/env/open-editor` 用固定 argv 与 `shell=False` 启动；返回 `{opened,fallback,message}`；失败 / 非 Windows 为 `opened=false, fallback=true`，前端自动打开教程弹窗
- [x] T8 前端 `/env`：User / Machine 两个 tab、名称搜索、每行复制（复制当前显示值）、密钥「显示 / 隐藏」、PATH chips + 详情、空态 / 错误红条 / 不支持平台提示；vitest 至少 6 个交互用例
- [x] T9 所有 `/api/env` 端点都要求 `Authorization: Bearer <token>`，缺失 / 错误返回 401 `unauthorized`；错误体统一 `{code, message}`
- [x] T10 文档同步：`docs/guides/env-vars.md` 写清备份、生效范围、PATH 风险；`docs/plan/plan.md` 标记 005 交付、下一张 006；`PROGRESS.md` 只留当前状态与未决

## 范围

```scope
# 优先写具体文件路径；确实整个目录才写 glob。改这里之外的文件 guard 会拦。
backend/src/app/main.py
backend/src/app/schemas/env.py
backend/src/app/repositories/windows_env.py
backend/src/app/services/env_vars.py
backend/src/app/api/env.py
backend/tests/test_env_vars.py
backend/tests/test_env_api.py
backend/tests/support.py
frontend/src/api/env.ts
frontend/src/views/EnvView.vue
frontend/src/components/env/EnvScopePanel.vue
frontend/src/components/env/EnvVarRow.vue
frontend/src/components/env/TutorialDialog.vue
frontend/src/router/index.ts
frontend/src/__tests__/EnvView.spec.ts
docs/guides/env-vars.md
docs/plan/plan.md
```

## 边界用例（实现时必须想到）

1. 注册表键缺失 / 无权限 / 值类型不是字符串：读取失败归一成 `{code,message}`，不返回半份快照；非字符串值跳过而不是让整页 500。
2. PATH 为空串、只有 `;`、结尾多个 `;`、条目含 `%SystemRoot%`：空条目不进 chips，warning 计数正确，expanded 用两个 scope + 进程 env 解析，解析不了保留原样。
3. 密钥短值（`abc`、空串）、超长值、名称只是含 `KEY` 的普通变量（如 `KEYBOARD`）：短值全遮；`KEYBOARD` 不误判为密钥；列表与导出都拿不到明文。
4. `reveal` 未知变量 / 非密钥 / 非 Windows；重复点「显示」幂等；隐藏后复制得到打码值。
5. `open-editor` 进程启动失败（假 source 抛 `OSError`）、非 Windows、连续点击：都返回 fallback 而不是 500；前端只弹一个教程。
6. 空 scope / 搜索无结果 / 未授权 / token 错误：显示空态或错误红条，不渲染半张表。

## 不做（明确划界）

- 不写注册表、不调 `setx`、不删除 / 编辑变量、不做 PATH 条目清理（v1.1）、不请求 UAC。
- 不读进程级环境变量、不读 `~/.claude/settings.json` 的 env（本机识别留 012）。
- 不做左导航 / 模块壳 / 右上方动作（006）；`/env` 只保证独立可用。
- 非 Windows 不做注册表模拟，只返回 `supported=false` + 教程；测试用假 env source。

## 验收记录

命令：`uv run python scripts/check.py`

```text
=== guard spec ===

=== guard: spec ===
[ok] specs/005-env-vars: spec.md + log.md, 22 file row(s)
[ok] PROGRESS.md 21/30 lines
[ok] TROUBLESHOOTING.md 7 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/005-env-vars (17 path rules)
[ok] 22 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 110 row(s) from 5 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
32 files already formatted

=== backend types ===
Success: no issues found in 20 source files

=== backend tests ===
..............................................................s......... [ 64%]
........................................                                 [100%]
111 passed, 1 skipped in 1.49s

=== frontend types ===

=== frontend lint ===
Found 0 warnings and 0 errors.
Finished in 52ms on 20 files with 144 rules using 16 threads.

=== frontend tests ===

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/App.spec.ts (1 test) 30ms
 ✓ src/__tests__/ConfigView.spec.ts (6 tests) 178ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 188ms

 Test Files  3 passed (3)
      Tests  20 passed (20)
   Start at  23:09:20
   Duration  1.37s (transform 840ms, setup 0ms, import 1.39s, tests 396ms, environment 1.75s)


All checks passed.
```
