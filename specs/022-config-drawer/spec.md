# 022 — 配置抽屉重设计

> 开卡日期：2026-12-12 ｜ 文件地图：`log.md`

## 背景与目标
1. 将现有 560px 单栏配置抽屉重做成 720 / 640 / 全宽的主从两栏，减少双重宽度约束与右侧大片空白。
2. 让星标成为唯一默认入口，并在右栏完成详情、编辑、导入和空态切换；脏编辑与删除使用明确确认。
3. 保持现有 Profile API、CC Switch 导入和 Doctor 行为不变，只重做交互与信息层级。

## 验收标准（DoD）
做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`Tn`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 ≥1280 时抽屉宽 720、1024–1280 时宽 640、<1024 全宽、<900 变为列表/详情前后两级且不横向溢出。
- [x] T3 左栏默认摘要只读、配置行高 48；星标是唯一设默认入口，任意时刻最多一个默认，切换失败回滚并显示错误。
- [x] T4 右栏同一时刻只显示详情、编辑、导入或空态；详情保留测试、编辑、删除动作，编辑提供脏关闭确认。
- [x] T5 编辑表单为名称 / Base URL、Model / Effort、鉴权 / Token 两列布局；保存中禁用字段与重复提交，失败保留首行错误。
- [x] T6 导入向导可预览候选、勾选、导入并替换右栏为成功/跳过/失败结果；已导入候选置灰不可选。
- [x] T7 空态提供手动添加、从 CC Switch 导入、读本机入口；未授权时抽屉顶部显示令牌连接条且列表与详情禁用。
- [x] T8 删除确认包含配置名并说明不影响历史与 `~/.claude`；取消、确认和危险操作与现有统一确认行为一致。

## 实现要点（实现期照抄这一节，不用回读 DoD）

- `frontend/src/components/config/ConfigDrawer.vue`：承载抽屉、宽度、脏关闭协调和关闭确认。
- `frontend/src/views/ConfigView.vue`：承载配置列表、详情、编辑、导入、空态和未授权状态，右栏模式互斥。
- `frontend/src/components/config/ProfileForm.vue`：继续复用现有创建/更新 API 与 Doctor，移除表内设为默认入口；新增脏状态给父组件。
- `frontend/src/components/ui/Dialog.vue`：保留通用 drawer/center 能力，只为配置宽度档位和关闭拦截接线，不新增业务逻辑。
- `frontend/src/styles/tokens.css`：新增或调整 `--config-drawer-w-lg`、`--config-drawer-w-md`、`--pane-list-w` 等视觉尺寸 token，保留现有其他 token。
- 不新增运行时依赖；继续走 `src/api/profiles.ts` 与 `useProfilesStore`。

## 范围

```scope
specs/CURRENT
specs/022-config-drawer/spec.md
specs/022-config-drawer/log.md
docs/plan/file-map.md
PROGRESS.md
frontend/src/styles/tokens.css
frontend/src/components/ui/Dialog.vue
frontend/src/components/config/ConfigDrawer.vue
frontend/src/components/config/ProfileForm.vue
frontend/src/views/ConfigView.vue
frontend/src/__tests__/ConfigDrawer.spec.ts
frontend/src/__tests__/ConfigView.spec.ts
```

反例（等于没写范围，会被后续卡沿用而失控）：`backend/**`

## 边界用例（实现时必须想到）
1. 无 Profile：右栏显示空态，三入口可用，不出现旧版默认下拉或 radio。
2. 20 条 Profile：列表独立滚动，右详情保持可见且不挤压成横向溢出。
3. 编辑中切换 Profile、点关闭或按 Escape：若脏则弹放弃确认；未脏直接切换或关闭。
4. 默认切换失败：回滚星标并在抽屉顶部/详情区保留错误 banner，可重试。
5. 保存中或导入中重复点击：禁用确认动作并阻止重复请求。
6. 删除确认取消不改数据；确认删除后清理选中详情，已有历史与 `~/.claude` 不受影响。
7. 未授权：令牌输入可连接；连接前禁用 Profile 列表、详情和导入。
8. 720 / 640 / 全宽及 125% 缩放无横向溢出；窄屏 <900 列表与详情改为前后两级。

## 不做（明确划界）
- 不改 Profile 后端 API、配置存储格式、CC Switch 数据库结构或 Doctor 探测逻辑。
- 不加载项目 settings、hooks、MCP 或全局插件；不新增安装、OAuth、配置导出或系统环境变量写入。
- 不改对话页、历史页、工具列表、工作区选择或配置以外的导航。

## 验收记录

命令：`uv run python scripts/check.py`

```text
=== guard spec ===

=== guard: spec ===
[ok] specs/022-config-drawer: spec.md + log.md, 12 file row(s)
[ok] PROGRESS.md 16/30 lines
[ok] TROUBLESHOOTING.md 17 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/022-config-drawer (12 path rules)
[ok] 11 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 547 row(s) from 28 card(s)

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
....................................... [100%]
400 passed, 1 skipped in 14.82s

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
       Tests  126 passed (126)
       Start at  16:07:51
       Duration  20.54s (transform 55.77s, setup 2.93s, import 92.48s, tests 30.14s, environment 124.93s)

All checks passed.
```
