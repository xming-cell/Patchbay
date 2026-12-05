# 011 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。

| 文件 | 动作 | 作用（一句话） |
|---|---|---|
| backend/src/app/core/version.py | 新建 | `__version__` 单一来源与 `is_frozen()` |
| backend/src/app/main.py | 修改 | 版本号读 `version.py`、挂静态托管与 `/api/app` 路由 |
| backend/src/app/core/local_auth.py | 修改 | 端口范围常量与运行时复用判断的公共函数 |
| backend/src/app/core/paths.py | 修改 | 单实例锁文件等新增路径 |
| backend/src/app/static.py | 新建 | 前端 `dist` 解析、SPA fallback、缓存头与防穿越 |
| backend/src/app/launcher.py | 新建 | 单实例、端口避让、日志、起 uvicorn、开浏览器 |
| backend/src/app/api/system.py | 新建 | `GET /api/app/version` 与 `POST /api/app/shutdown` |
| backend/patchbay_entry.py | 新建 | PyInstaller / 开发模式共用的启动入口 |
| backend/tests/test_static.py | 新建 | 静态托管、SPA fallback、API 隔离、缺 dist 的测试 |
| backend/tests/test_app_api.py | 新建 | 版本号、鉴权、shutdown、版本与 pyproject 一致 |
| backend/tests/test_launcher.py | 新建 | 端口选择、单实例锁、浏览器等待、显式端口失败 |
| backend/tests/test_build_win.py | 新建 | 构建参数、zip 命名、非 Windows 拒绝的纯函数测试 |
| frontend/src/api/app.ts | 新建 | `/api/app/version` 与 `shutdown` 的前端调用 |
| frontend/src/api/profiles.ts | 修改 | 启动时抓取 fragment token 的导出函数 |
| frontend/src/main.ts | 修改 | 路由初始化前调用 token 抓取 |
| frontend/src/components/settings/SettingsDrawer.vue | 修改 | 显示版本号与「退出 Patchbay」 |
| frontend/src/__tests__/SettingsDrawer.spec.ts | 新建 | 版本/退出按钮的打包态与开发态测试 |
| frontend/src/__tests__/TokenBootstrap.spec.ts | 新建 | fragment token 在路由前进入内存 |
| scripts/build_win.py | 新建 | Windows 前端构建 + PyInstaller onedir + zip + 校验 |
| README.md | 修改 | 便携版启动、数据/日志、SmartScreen、更新、剧本链接 |
| docs/release/manual-e2e.md | 新建 | 5 分钟手动验收剧本与记录表 |
| docs/plan/plan.md | 修改 | 011 行改写、补 012 行、合计与 F-09 同步 |
| docs/plan/decision-log.md | 修改 | 新增 ADR-030，ADR-024 第 5 条加延后注 |
| PROGRESS.md | 修改 | 当前状态与下一步改成 011 |
| TROUBLESHOOTING.md | 修改 | 补无窗口/端口占用/浏览器没打开三条 |
| specs/CURRENT | 修改 | 指向 011 |
| docs/plan/file-map.md | 修改 | `map.py` 自动重建 |

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 输入约 1.3M（含工具结果与压缩摘要重放），输出约 45k（估算，无精确计数） |
| 工具调用次数 | 约 80 次（估算） |
| 会话数 | 2（WSL 编写 + Windows 实机构建测试） |

> 2026-12-05 追加：实机构建与验收在 Windows 侧完成；期间修了 `backend/src/app/launcher.py` 的单实例锁
> 并补 `backend/tests/test_launcher.py` 回归测试，实际改动仍在上面这张表内。
