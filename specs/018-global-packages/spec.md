# 018 — `/packages` 全局包只读页

> 开卡日期：2026-12-08 ｜ 文件地图：`log.md`

## 背景与目标

1. 落地 `/packages` 全局包页，按 Node / Python / Windows / Rust / Go 分类展示当前机器可见的全局包或工具。
2. 只读展示名称、版本、管理器与安装位置；单个管理器缺失或失败不影响其他管理器和生态。
3. 采集与展示遵循 `plan2.md` §5、§10 和 `frontend-plan2.md` §6.3；WSL 数据源不在本卡，归 024。

## 验收标准（DoD）

做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`Tn`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 需本地 token 的 `GET /api/packages` 返回五类生态、生成时间、各管理器状态及包行；未带 token 返回 401；每行含名称、版本、管理器和安装位置
- [x] T3 支持 npm / pnpm / yarn、pip / uv、winget / scoop、cargo、go；缺失的管理器清楚标记为未安装，安装位置可读且管理器来源不混淆
- [x] T4 每个管理器独立失败降级为该管理器的局部错误；其它管理器结果仍返回；失败模块提供「重试」，只重跑该管理器并合并结果；某生态无结果时展示空态和已检查的管理器
- [x] T5 探测只调用固定 argv、禁止 shell；单管理器有超时；管理器并行采集，冷缓存首屏全量在 5 秒内返回，超时仅影响该管理器
- [x] T6 成功快照缓存 60 秒；缓存期普通请求复用快照，显式全页刷新绕过缓存；指定管理器重试只刷新该管理器并保留其它缓存结果；快照时间与缓存状态可供 UI 展示
- [x] T7 `/packages` 替换占位页，展示五个生态分段与计数、生态内管理器筛选、包名 / 版本 / 管理器 / 安装位置表格、刷新与上次采集时间；包含加载、空、部分错误与整体错误状态，失败管理器模块内显示错误和重试操作
- [x] T8 搜索可匹配名称、版本、管理器和位置；可复制包名与安装位置；页面无安装 / 卸载 / 升级操作，键盘可完成筛选和复制
- [x] T9 后端覆盖管理器输出解析、缺失 / 失败隔离、认证、缓存 / 强制刷新 / 单管理器重试与截止时间；前端覆盖分类、管理器筛选、搜索、复制、空态、部分错误和局部重试

## 实现要点（实现期照抄这一节，不用回读 DoD）

- 新模块：`backend/src/app/repositories/package_probe.py` 提供管理器探测；`backend/src/app/services/packages.py` 负责隔离、并发、排序与缓存。
- API：`GET /api/packages`；查询参数 `refresh: bool = false`、`retry_manager: PackageManager | None = None`。两者互斥；`refresh=true` 全量重采，`retry_manager=<manager>` 只重采指定管理器并合并到已有快照；只由 API 层校验参数并转发 service。
- 新模型：`PackageEcosystem`（node / python / windows / rust / go）、`PackageManager`（npm / pnpm / yarn / pip / uv / winget / scoop / cargo / go）、`PackageRow`（name / version / manager / install_location）、`PackageManagerStatus`（manager / state / message）、`PackagesSnapshot`（generated_at / cached / ecosystems）。
- 缓存 service 存于 FastAPI `app.state` 并随应用 lifespan 创建 / 销毁，不用模块级单例；TTL 60 秒，显式 refresh 重新采集。九个管理器并发探测，整页最多等待 5 秒；单管理器异常或超时只产生该管理器状态，不吞掉其它结果。单管理器重试沿用相同 5 秒上限，替换该管理器的状态与包行，保留其余管理器快照。
- Python 口径：`pip` 查询 PATH 上 Patchbay 自身虚拟环境之外的首个可用 Python；`uv` 只列 `uv tool list` 的工具。
- Go 口径：展示 `go env GOPATH` 下 `bin` 中的已安装可执行工具；不把 `pkg` 编译缓存误报为已安装全局包。
- 包管理器命令使用固定参数和 `shell=False`；解析失败返回局部错误状态，不伪造为空列表；无新增依赖。
- 前端新增 `fetchPackages(options?: { refresh?: boolean; retryManager?: PackageManager }): Promise<PackagesSnapshot>`；失败管理器状态行提供独立「重试」按钮，重试期间仅禁用该管理器的重试按钮；`PackagesView.vue` 提供生态 / 管理器筛选、搜索、复制与四态展示，表格用 `PackagesTable.vue`。

## 范围

```scope
backend/src/app/schemas/packages.py
backend/src/app/repositories/package_probe.py
backend/src/app/services/packages.py
backend/src/app/api/packages.py
backend/src/app/main.py
backend/tests/test_packages_probe.py
backend/tests/test_packages_api.py
frontend/src/api/packages.ts
frontend/src/components/packages/PackagesTable.vue
frontend/src/views/PackagesView.vue
frontend/src/router/index.ts
frontend/src/__tests__/PackagesView.spec.ts
specs/CURRENT
specs/018-global-packages/spec.md
specs/018-global-packages/log.md
PROGRESS.md
docs/plan/file-map.md
```

## 边界用例（实现时必须想到）

1. 一台机器只有 npm 和 pip 可用：其余管理器分别标未安装，已安装管理器的结果仍显示。
2. 一个管理器超时或输出格式变化：该管理器呈现局部错误与重试按钮，其他生态返回成功；不能把异常伪装成空包列表；点击重试只重新调用该管理器，不能清空或重采其他管理器的结果。
3. 管理器均未安装或所有已安装管理器均无包：五个生态仍可渲染，并区分「未安装」与「没有包」。
4. 同名包由不同管理器安装：按管理器与安装位置分别保留，不错误去重。
5. 60 秒缓存内普通读取不重复调用探测器；显式全页刷新重新采集；局部重试只重新探测指定管理器并保留其它缓存结果；并发慢管理器不得突破整页 5 秒截止。
6. Go 只有 `GOPATH/pkg` 缓存而没有 `GOPATH/bin` 工具时，Go 生态显示无已安装全局工具，不把缓存文件列成包。

## 不做（明确划界）

- 不安装、卸载、升级包，不调用包管理器写操作。
- 不覆盖 WSL 发行版；只采集当前主机，来源字段与 WSL 行留给 024。
- 不扫描所有磁盘上的 Python 安装；只查 PATH 上可用的外部 Python 与 uv tools。
- 不把 Go build cache（`GOPATH/pkg`）当作已安装全局工具。
- 不新增包管理器，不新增第三方运行时依赖，不改其它页面布局或导航。

## 验收记录

命令：`uv run python scripts/check.py`

真实主机只读采集冒烟：1.331s，5 个生态 / 9 个管理器 / 59 个包，0 个管理器错误（冷缓存）。

```text
=== guard spec ===

=== guard: spec ===
[ok] specs/018-global-packages: spec.md + log.md, 17 file row(s)
[ok] PROGRESS.md 22/30 lines
[ok] TROUBLESHOOTING.md 17 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/018-global-packages (17 path rules)
[ok] 17 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===

[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 489 row(s) from 24 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
88 files already formatted

=== backend types ===
Success: no issues found in 51 source files

=== backend types (win32) ===
Success: no issues found in 51 source files

=== backend tests ===
........................................................................ [ 18%]
........................................................................ [ 37%]
................................s....................................... [ 56%]
........................................................................ [ 75%]
........................................................................ [ 94%]
...................                                                      [100%]
378 passed, 1 skipped in 9.80s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend


 Test Files  23 passed (23)
      Tests  108 passed (108)
   Start at  13:44:39
   Duration  10.37s (transform 23.57s, setup 1.50s, import 40.10s, tests 17.12s, environment 69.34s)


All checks passed.
```
