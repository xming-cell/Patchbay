# 021 — 一致性收口

> 开卡日期：2026-12-12 ｜ 文件地图：`log.md`

## 背景与目标
1. 将环境变量、端口、全局包、工具配置四个一级页收成同一套页头、状态与空态骨架，减少页面观感漂移。
2. 危险操作统一到一个居中确认组件，保留进程详情、退出影响说明和取消/确认的主流交互。
3. 本卡只做共享组件与接线，不提前重做 `/env` 的表格与筛选形态。

## 验收标准（DoD）
做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`Tn`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，完整输出贴进文末「验收记录」
- [x] T2 `/env`、`/ports`、`/packages`、`/tool-config` 使用同一页头组件与一致的只读/可释放徽标、说明和刷新区域。
- [x] T3 四页的加载、错误、空态与无匹配状态使用同一共享状态组件，并保留原重试、刷新和清空筛选行为。
- [x] T4 结束进程和退出 Patchbay 使用同一个危险确认组件；取消、确认、忙碌态、Escape 和详情展示行为一致。
- [x] T5 不新增后端 API、运行时依赖或 `/env` 重做行为；现有页面测试继续通过。

## 实现要点（实现期照抄这一节，不用回读 DoD）

- `frontend/src/components/ui/PageHeader.vue`：props `{ title: string; badge?: string; lead: string }`；actions 插槽放刷新/时间等头部动作。
- `frontend/src/components/ui/PageState.vue`：props `{ state: 'loading' | 'error' | 'empty' | 'no-match'; loadingRows?: number; message?: string }`；有 `error`、`action` 插槽；loading 支持传入骨架行。
- `frontend/src/components/ui/DangerConfirmDialog.vue`：props `{ open: boolean; title: string; description: string; confirmLabel: string; cancelLabel?: string; busy?: boolean }`；使用现有 `UiDialog`，默认居中；warning 插槽承载细节，footer 动作统一。
- 四页继续复用各自 API 与 store，不在共享组件里引入业务请求或数据模型。

## 范围

```scope
specs/CURRENT
specs/021-consistency/spec.md
specs/021-consistency/log.md
docs/plan/file-map.md
PROGRESS.md
frontend/src/components/ui/PageHeader.vue
frontend/src/components/ui/PageState.vue
frontend/src/components/ui/DangerConfirmDialog.vue
frontend/src/views/EnvView.vue
frontend/src/views/PortsView.vue
frontend/src/views/PackagesView.vue
frontend/src/views/ToolConfigView.vue
frontend/src/components/ports/KillConfirmDialog.vue
frontend/src/components/shell/QuitDialog.vue
frontend/src/__tests__/EnvView.spec.ts
frontend/src/__tests__/PortsView.spec.ts
frontend/src/__tests__/PackagesView.spec.ts
frontend/src/__tests__/ToolConfigView.spec.ts
```

反例（等于没写范围，会被后续卡沿用而失控）：`backend/**`

## 边界用例（实现时必须想到）
1. 首次加载、刷新中保留已有快照时只刷新数据区，不替换整页页头。
2. 错误和空态互斥出现；有过滤条件时优先展示无匹配，而不是全量空态。
3. 危险确认在 busy 时禁止重复确认和取消；Escape 不应在退出或结束中途关闭。
4. `/env` 密钥明文、隐藏和复制行为不受页头组件接线影响。

## 不做（明确划界）
- 不重做 `/env` 的表格、PATH 条目、密钥筛选或新增字段，具体形态留 025。
- 不改后端路由、端口释放规则、包管理器适配器或工具配置读取逻辑。
- 不新增配置抽屉、历史页、WSL 数据源或新的视觉 tokens。

## 验收记录

命令：`uv run python scripts/check.py`

```text
=== guard spec ===

=== guard: spec ===
[ok] specs/021-consistency: spec.md + log.md, 14 file row(s)
[ok] PROGRESS.md 16/30 lines
[ok] TROUBLESHOOTING.md 17 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/021-consistency (18 path rules)
[ok] 14 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 535 row(s) from 27 card(s)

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
........................................................................ [ 35%]
................................s....................................... [ 53%]
........................................................................ [ 71%]
........................................................................ [ 89%]
.........................................                                [100%]
400 passed, 1 skipped in 10.66s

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
       Tests  124 passed (124)
   Start at  14:24:31
   Duration  11.27s (transform 27.54s, setup 2.27s, import 44.53s, tests 13.69s, environment 77.78s)

All checks passed.
```
