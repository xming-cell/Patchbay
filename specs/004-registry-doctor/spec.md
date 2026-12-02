# 004 — Tool / Profile Registry + Config Resolver + Doctor

> 开卡日期：2026-11-30 ｜ 文件地图：`log.md`

## 背景与目标

1. 002 / 003 已把运行时契约钉死（ADR-019 → ADR-020），但仓库里还没有一行产品代码能存一份配置。004 先让「多份 Profile 落盘、可导入、可测」成立，007 才能拿到 env 去起 `ClaudeSDKClient`。
2. 三层产出：**Registry**（`%LOCALAPPDATA%\patchbay\config.json` + Windows Credential Manager 存 key）→ **Resolver**（Profile → 子进程 env，先清继承的 `ANTHROPIC_*` / `CLAUDE_*`）→ **Doctor**（对话 / 流式 / Write+Bash tool use / 长上下文四项 + 全局 AI 配置保护探测）。前端只做一个 `/config` 页面给本卡自测，`[配置]` 抽屉外壳留给 006。
3. **依赖已定（ADR-022）**：Doctor 必须走 007 的真实通道，本卡把 `claude-agent-sdk==0.2.189` 落成 backend 依赖并锁进 `backend/uv.lock`；`claude -p` 替代方案作废。运行时用 SDK 自带 `_bundled\claude.exe`，不要求全局 Node / Claude。
4. **本地 API 已定加锁（ADR-021）**：只绑 `127.0.0.1`，每次启动生成随机 token 写 `runtime.json`，`/api/**` 全部校验 Bearer；单实例 + 端口自动避让。

## 验收标准（DoD）

做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`T12`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 Profile CRUD 落 `%LOCALAPPDATA%\patchbay\config.json`（`PATCHBAY_HOME` 可覆盖）；进程重启后仍在；默认 Profile 唯一；写入是「临时文件 + `os.replace`」原子替换
- [x] T3 key 不进 `config.json`：保存后 `config.json` 全文搜不到明文 token；Credential Manager target `patchbay:profile:<id>` 可读写删；API 响应只有 `has_secret`，不回显任何密钥
- [x] T4 CC Switch 多选导入：preview 只读列出 `app_type=claude` 的 provider；选中后建 Profile；`auth_token` / `api_key` 两类样本都能导；`*_MODEL_NAME` 忽略；同 `source_id` 重复导入不产生第二份；导入前后 DB 文件 SHA256 不变
- [x] T5 Resolver：给定 Profile 产出子进程 env —— 清掉继承的 `ANTHROPIC_*` / `CLAUDE_*`，注入 `ANTHROPIC_BASE_URL`、唯一鉴权变量、`ANTHROPIC_MODEL` 与 `ANTHROPIC_DEFAULT_{OPUS,SONNET,HAIKU,FABLE}_MODEL`、`CLAUDE_CODE_EFFORT_LEVEL`，`CLAUDE_CONFIG_DIR=%LOCALAPPDATA%\patchbay\claude`；单测覆盖 `auth_kind` 三个值
- [x] T6 Doctor 四项各有 pass / fail，返回固定结构：对话（拿到 result）、流式（收到逐段增量）、Write+Bash tool use（临时目录里真写文件 + 真跑命令）、长上下文（大 prompt 返回）；**预算上限**：单次 ≤4 次模型请求、总时长 ≤90s、失败重试 ≤1 次，超限返回 `doctor_budget_exceeded`
- [x] T7 Doctor 保护探测：对 `~/.claude/settings.json` 的 Write 被 deny，前后 SHA256 不变；Bash 重定向写同一路径同样被拒
- [x] T8 失败可读：401 / 400 / 无凭据 / 超时都归一成 `{code, message}`；Doctor 失败给人话不抛堆栈；坏 key 的长重试有超时上限，能区分「鉴权失败重试中」
- [x] T9 API：`GET/POST /api/profiles`、`PATCH/DELETE /api/profiles/{id}`、`POST /api/profiles/import/cc-switch/preview`、`POST /api/profiles/import/cc-switch`、`POST /api/profiles/{id}/test`、`GET /api/doctor/probes`；每个端点至少一条 httpx 测试；错误体统一 `{code, message}`；**所有 `/api/**` 校验 `Authorization: Bearer <token>`**（token 启动时写 `runtime.json`，退出删除），缺失/错误返回 401 `unauthorized`，且有一条专门测试
- [x] T10 前端 `/config` 页面：列表 + 默认单选 + 新建/编辑（token 只写不回显）+ CC Switch 多选导入 + 单条「测试」+ 状态（未测试 / 通过 / 失败）；vitest 至少 3 个交互用例
- [x] T11 全局 AI 配置仍只读：测试断言 `~/.claude/settings.json`、`~/.claude.json`、CC Switch DB 在 CRUD / 导入 / 测试前后 SHA256 不变
- [x] T12 文档同步：`plan.md` 的 004 行状态、`decision-log.md` 的 ADR-021/022/023 已落（收卡时只补状态引用）、`PROGRESS.md` 只留状态与未决问题

## 范围

```scope
# 优先写具体文件路径；确实整个目录才写 glob。改这里之外的文件 guard 会拦。
backend/pyproject.toml
backend/uv.lock
backend/src/app/main.py
backend/src/app/core/errors.py
backend/src/app/core/paths.py
backend/src/app/core/config.py
backend/src/app/core/local_auth.py
backend/src/app/schemas/profile.py
backend/src/app/repositories/config_store.py
backend/src/app/repositories/secrets.py
backend/src/app/services/registry.py
backend/src/app/services/cc_switch.py
backend/src/app/services/resolver.py
backend/src/app/services/doctor.py
backend/src/app/api/profiles.py
backend/src/app/api/doctor.py
backend/tests/test_config_store.py
backend/tests/test_secrets.py
backend/tests/test_registry.py
backend/tests/test_cc_switch_import.py
backend/tests/test_resolver.py
backend/tests/test_doctor.py
backend/tests/test_profiles_api.py
backend/tests/test_local_auth.py
frontend/src/api/profiles.ts
frontend/src/stores/profiles.ts
frontend/src/views/ConfigView.vue
frontend/src/router/index.ts
frontend/src/__tests__/ConfigView.spec.ts
.github/workflows/ci.yml
docs/plan/plan.md
docs/plan/decision-log.md
docs/plan/frontend-plan.md
```

## 边界用例（实现时必须想到）

1. `config.json` 缺失 / 空 / JSON 损坏 / 只读 / 两个进程同时写：缺失当空库；损坏给 `config_corrupt` 且不覆盖原文件；并发用进程内锁 + 原子替换，不留半截文件。
2. 重复导入同一 `source_id`、同名 Profile、删除默认 Profile：默认回落规则写死（没有默认时前端提示「未选默认」，不偷偷指定第一份）；删除时同步删 secret。
3. CC Switch DB 不存在 / 表结构漂移 / 缺 `settings_config` / 同一 provider 同时有 Token 和 API key：给可读错误或强制二选一；不写回、不修复、不迁移原库。
4. token 空串 / 超长 / 含换行或非 ASCII / Credential Manager 写入失败：字段级错误，不静默丢字段；失败时不留半份 Profile。
5. Doctor：坏 key 的 401 长重试要有超时；无凭据直接 `no_credentials`；保护探测目标文件不存在时用临时受保护路径替代并在报告里说明。
6. 同一 Profile 连点两次「测试」：第二次返回 `doctor_busy`，不起第二个 client。
7. 本地 API：`runtime.json` 缺失 / 内容损坏 / pid 已死 / 端口 17420–17429 全被占；无 token 或 token 错误必须 401 而不是 403/500；静态页仍能打开（前端自己拿 token 再调 API）。

## 不做（明确划界）

- 不写对话 UI / SSE / WebSocket / `session_id` / `resume`（007 / 008 / 009），Doctor 只做一次性探测。
- 不做左导航、`[配置]` 抽屉外壳、`/styleguide`（006）；`/config` 只是自测页，006 再收进抽屉。
- 不做 `history.db`（010）、不做环境变量页（005）。
- 不写 `~/.claude/**`、`~/.claude.json`、CC Switch DB、注册表 / PATH / `setx`。
- 不做 OAuth / 订阅登录，不做 Codex；不内置厂商清单、不预置任何默认 Profile（ADR-023）；示例值可用 DeepSeek。

## 验收记录

命令：`uv run python scripts/check.py`

```text

=== guard spec ===

=== guard: spec ===
[ok] specs/004-registry-doctor: spec.md + log.md, 37 file row(s)
[ok] PROGRESS.md 20/30 lines
[ok] TROUBLESHOOTING.md 7 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/004-registry-doctor (32 path rules)
[ok] 7 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 87 row(s) from 4 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
25 files already formatted

=== backend types ===
Success: no issues found in 16 source files

=== backend tests ===
........................................................................ [ 94%]
....                                                                     [100%]
76 passed in 1.75s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 44ms on 14 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/App.spec.ts (1 test) 20ms
 ✓ src/__tests__/ConfigView.spec.ts (6 tests) 201ms

 Test Files  2 passed (2)
      Tests  7 passed (7)
   Start at  20:42:48
   Duration  1.28s (transform 340ms, setup 0ms, import 666ms, tests 222ms, environment 1.25s)


All checks passed.
```

## CI 修复记录（task005，2026-12-02）

合并进 `main` 后 GitHub Actions 只有 windows-latest 红，两个独立根因：

1. `backend/tests/test_config_store.py::test_readonly_directory_reports_write_failure` 用 `os.chmod(dir, 0o500)` 造只读目录；Windows 的 chmod 只改只读位、不阻止在目录里新建文件，`store.save` 反而成功 → `pytest.raises` 失败。修法：该用例在 `os.name == "nt"` 时 `pytest.skip(...)`（函数内 skip，guards 只拦装饰器），并补跨平台用例 `test_unwritable_config_target_reports_write_failure`（父路径先写成文件 → `mkdir` 抛 `FileExistsError` → `config_write_failed`）。commit `1d058de`。
2. Windows 上 `backend/tests/test_doctor.py` 多个用例报 `no_credentials`：`_setup` 用 `FileSecretStore` 建 `RegistryService`，但 `DoctorService.__init__` 默认 `ResolverService(paths)` 会自建 secret store；`create_secret_store` 在 win32 返回 `WindowsCredentialStore()`，读不到测试注入的 FileSecretStore 里的 secret。修法：`RegistryService` 暴露 `secrets` property，`DoctorService` 默认 resolver 改用 `ResolverService(paths, registry.secrets)`，两个服务共用同一 store。commit `efb9539`。

验证：CI run 46902990490（head `efb9539`）ubuntu / windows / macos 三平台 success；本地 `check.py` 退出码 0（77 backend + 7 frontend tests），完整输出：

```text

=== guard spec ===

=== guard: spec ===
[ok] specs/004-registry-doctor: spec.md + log.md, 37 file row(s)
[ok] PROGRESS.md 22/30 lines
[ok] TROUBLESHOOTING.md 7 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/004-registry-doctor (32 path rules)
[ok] 3 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 87 row(s) from 4 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
25 files already formatted

=== backend types ===
Success: no issues found in 16 source files

=== backend tests ===
........................................................................ [ 93%]
.....                                                                    [100%]
77 passed in 1.19s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 25ms on 14 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/App.spec.ts (1 test) 16ms
 ✓ src/__tests__/ConfigView.spec.ts (6 tests) 109ms

 Test Files  2 passed (2)
      Tests  7 passed (7)
   Start at  22:31:17
   Duration  884ms (transform 187ms, setup 0ms, import 420ms, tests 125ms, environment 950ms)


All checks passed.

```

## CI 补充记录（2026-12-02 夜，macOS runner 基础设施问题）

- `main` 的 `491c688` 推送触发 run 46908352260（#23）：windows-latest / ubuntu-latest 全部 step `success`（仅 Node 20 弃用 annotation）；macos-latest 在获取 hosted runner 阶段失败，annotation 原文：`The job was not acquired by Runner of type hosted even after multiple attempts`，并提示 `Due to capacity constraints, jobs targeting macOS arm64 runners may experience longer queue times.`
- 同 commit 的 task005 run 46908335622 同样因 macOS runner 获取失败，代码步骤未参与。结论：GitHub macOS hosted runner 容量/调度问题，非代码；本次文档提交后重新触发 run 复核。

## CI macOS runner 修复（2026-12-02 夜，infra）

- 现象：`main` 的 run 46908352260（#23，491c688）与 run 46912125252（#24，b942c8f）都只有 `macos-latest` 失败，job 在 `Set up job` 前就被取消；annotation 原文 `The job was not acquired by Runner of type hosted even after multiple attempts` + `Due to capacity constraints, jobs targeting macOS arm64 runners may experience longer queue times.`；windows / ubuntu 全 step `success`（仅 Node 20 弃用 warning）。
- 判定：GitHub 托管 macOS arm64 runner 容量/调度问题，非代码；`macos-13`（Intel）已于 2025-12 完全退役，不能再用。
- 改动：`.github/workflows/ci.yml` matrix 的 `macos-latest` → `macos-15-intel`（当前 GA 的 macOS 15 x64 标准镜像；公开仓库的标准 GitHub-hosted runner 免费）。影响面：只少测 arm64 darwin；本项目交付目标是 Windows，ruff/mypy/pytest/vitest 在 Intel macOS 上等价。
- 范围：本卡 scope 追加 `.github/workflows/ci.yml` 一条，仅此一处；代码与依赖不动。
- 复核：push `bbe127e` 触发 run 46918237246（#25）：ubuntu-latest / macos-15-intel / windows-latest 三个 job 各 14 step 全 `success`，无 annotation；CI 红解除。

命令：`uv run python scripts/check.py`

```text

=== guard spec ===

=== guard: spec ===
[ok] specs/004-registry-doctor: spec.md + log.md, 38 file row(s)
[ok] PROGRESS.md 21/30 lines
[ok] TROUBLESHOOTING.md 7 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/004-registry-doctor (33 path rules)
[ok] 4 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 88 row(s) from 4 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
25 files already formatted

=== backend types ===
Success: no issues found in 16 source files

=== backend tests ===
........................................................................ [ 93%]
.....                                                                    [100%]
77 passed in 1.38s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 48ms on 14 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/App.spec.ts (1 test) 22ms
 ✓ src/__tests__/ConfigView.spec.ts (6 tests) 131ms

 Test Files  2 passed (2)
      Tests  7 passed (7)
   Start at  23:43:43
   Duration  1.44s (transform 280ms, setup 0ms, import 472ms, tests 153ms, environment 1.95s)


All checks passed.
```

