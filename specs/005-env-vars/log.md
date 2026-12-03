# 005 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 ``。
> `scripts/map.py` 会把所有卡的这张表合并成 `docs/plan/file-map.md`，修 bug 时只读那一份。

| 文件 | 动作 | 作用（一句话） |
|---|---|---|
| specs/005-env-vars/spec.md | 新建 | 005 的 DoD、范围与验收记录 |
| specs/005-env-vars/log.md | 新建 | 本卡文件地图与消耗 |
| specs/CURRENT | 修改 | 指向 005 |
| PROGRESS.md | 修改 | 005 状态、未决与下一步 |
| backend/src/app/main.py | 修改 | 注册 env 路由 |
| backend/src/app/schemas/env.py | 新建 | EnvScope / EnvVariable / PathEntry / 导出 / open-editor 的 Pydantic 模型 |
| backend/src/app/repositories/windows_env.py | 新建 | winreg 读 HKCU / HKLM 两套环境变量，固定 argv 打开系统对话框；非 Windows 空实现 |
| backend/src/app/services/env_vars.py | 新建 | 排序、密钥判定与打码、PATH 拆条与展开、导出、reveal / open-editor 规则 |
| backend/src/app/api/env.py | 新建 | `GET /api/env`、`GET /api/env/variable`、`GET /api/env/export`、`POST /api/env/open-editor` |
| backend/tests/test_env_vars.py | 新建 | 假 env source 测打码 / PATH / 导出 / reveal / open-editor 回退 |
| backend/tests/test_env_api.py | 新建 | 真实路由的鉴权、响应形状、错误体、依赖注入假 source |
| backend/tests/support.py | 新建 | 两个测试文件共用的 FakeEnvSource（可注入读失败 / 拉起失败） |
| frontend/src/api/env.ts | 新建 | Env 快照 / reveal / open-editor / export 的请求与类型 |
| frontend/src/views/EnvView.vue | 新建 | `/env` 页面：tab、搜索、导出、打开系统对话框、教程与错误态 |
| frontend/src/components/env/EnvScopePanel.vue | 新建 | 单个 scope 的表格、warnings 与空态 |
| frontend/src/components/env/EnvVarRow.vue | 新建 | 一行变量：打码、显示 / 隐藏、复制、PATH chips 与详情 |
| frontend/src/components/env/TutorialDialog.vue | 新建 | 非 Windows / 打开失败时的教程弹窗 |
| frontend/src/router/index.ts | 修改 | 加 `/env` 路由 |
| frontend/src/__tests__/EnvView.spec.ts | 新建 | 两个 scope、打码、reveal、复制、PATH chips、open-editor 回退、导出 |
| docs/guides/env-vars.md | 新建 | 环境变量修改教程：备份、系统对话框步骤、生效范围、PATH 风险 |
| docs/plan/plan.md | 修改 | 005 标记已交付、下一张 006 |
| docs/plan/file-map.md | 自动生成 | `map.py` 合并本卡文件表 |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 约 180K 输入（压缩前原文 115K + 当前上下文 63K）/ 约 35K 输出 |
| 工具调用次数 | 约 70 次 run_code（含 lint / test / check 子进程） |
| 会话数 | 1 |
