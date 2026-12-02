# 004 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 `（待建）`。
> `scripts/map.py` 会把所有卡的这张表合并成 `docs/plan/file-map.md`，修 bug 时只读那一份。

| 文件 | 动作 | 作用（一句话） |
|---|---|---|
| specs/004-registry-doctor/spec.md | 新建 | 004 的 DoD、范围与验收记录 |
| specs/004-registry-doctor/log.md | 新建 | 本卡文件地图与消耗 |
| specs/CURRENT | 修改 | 指向 004 |
| PROGRESS.md | 修改 | 004 状态与未决问题 |
| backend/pyproject.toml | 修改 | 加 `claude-agent-sdk==0.2.189`（Doctor 用） |
| backend/uv.lock | 修改 | 锁 SDK 版本与自带 binary |
| backend/src/app/main.py | 修改 | 注册 `{code,message}` 错误处理与 profiles 路由 |
| backend/src/app/core/errors.py | 新建 | `AppError` + 全局 handler（rules/backend 要求的第一次建） |
| backend/src/app/core/paths.py | 新建 | `%LOCALAPPDATA%\patchbay` 根目录、`PATCHBAY_HOME` 覆盖、私有 `claude` 目录 |
| backend/src/app/core/config.py | 新建 | 应用设置里加数据根与 CC Switch DB 路径 |
| backend/src/app/core/local_auth.py | 新建 | `runtime.json` 写 token/端口、单实例、Bearer 校验依赖（ADR-021） |
| backend/src/app/schemas/profile.py | 新建 | Profile / ModelMap / Effort / 导入预览 / Doctor 报告的 Pydantic 模型 |
| backend/src/app/repositories/config_store.py | 新建 | `config.json` 原子读写，损坏给 `config_corrupt` |
| backend/src/app/repositories/secrets.py | 新建 | Windows Credential Manager（ctypes `win32cred`）存取删，target `patchbay:profile:<id>` |
| backend/src/app/services/registry.py | 新建 | Profile CRUD、默认唯一、按 `source_id` 去重、删除级联清 secret |
| backend/src/app/services/cc_switch.py | 新建 | 只读 `cc-switch.db`：列 provider、`settings_config.env` → Profile 字段映射 |
| backend/src/app/services/resolver.py | 新建 | Profile → 子进程 env（清继承变量、单 header、模型/强度映射、私有 config dir） |
| backend/src/app/services/doctor.py | 新建 | 四项探测 + 保护探测，SDK 常驻 client，超时与并发锁 |
| backend/src/app/api/profiles.py | 新建 | Profile CRUD + CC Switch preview/import + 单条测试 |
| backend/src/app/api/doctor.py | 新建 | `GET /api/doctor/probes` 能力清单 |
| backend/tests/test_config_store.py | 新建 | 缺失/损坏/并发/原子写 |
| backend/tests/test_secrets.py | 新建 | Credential Manager 存取删（Windows 外 skip 不用 `.skip` 装饰器） |
| backend/tests/test_registry.py | 新建 | CRUD、默认回落、去重、级联删 secret |
| backend/tests/test_cc_switch_import.py | 新建 | 两类 auth 样本、`*_NAME` 忽略、DB 哈希不变（fixture 库） |
| backend/tests/test_resolver.py | 新建 | 三个 auth_kind、残留变量清理、模型/强度映射 |
| backend/tests/test_doctor.py | 新建 | 四项探测结构、保护 deny、超时/无凭据/忙碌（假 SDK） |
| backend/tests/test_profiles_api.py | 新建 | 每个端点的 httpx 用例、错误体形状、T11 只读来源 SHA256 回归 |
| backend/tests/test_local_auth.py | 新建 | 无/错 token 返回 401、`runtime.json` 缺失与损坏、端口避让 |
| frontend/src/api/profiles.ts | 新建 | Profile / 导入 / Doctor 的请求与类型，错误转 `ApiError` |
| frontend/src/stores/profiles.ts | 新建 | 列表、默认、导入选择、测试状态的 Pinia store |
| frontend/src/views/ConfigView.vue | 新建 | `/config` 自测页：列表 / 编辑 / 导入 / 测试 |
| frontend/src/router/index.ts | 修改 | 加 `/config` 路由 |
| frontend/src/__tests__/ConfigView.spec.ts | 新建 | 列表渲染、token 不回显、导入多选、测试状态 |
| .github/workflows/ci.yml | 修改 | CI matrix：macos-latest → macos-15-intel（macOS arm64 runner 容量；macos-13 已退役） |
| docs/plan/plan.md | 修改 | 004 标记已交付、下一张 005/006 |
| docs/plan/decision-log.md | 修改 | ADR-021/022/023 补 004 已交付状态 |
| docs/plan/frontend-plan.md | 修改 | 标注 `/config` 是 004 自测页、006 收进抽屉 |
| docs/plan/file-map.md | 自动生成 | `map.py` 合并本卡文件表 |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 19.88M（缓存 18.40M）/ 439.9K（含合并后 CI 修复会话） |
| 工具调用次数 | 约 264 次请求（含 lint/test 子进程与 CI 修复） |
| 会话数 | 1 |
