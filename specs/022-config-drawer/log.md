# 022 文件地图

> 开卡时写**预测**，收卡时按 `git diff --name-only` 校正成**实际**。
> 路径写仓库相对路径（正斜杠）；还没建的文件标 `（待建）`。
> `scripts/map.py` 会把所有卡的这张表合并成 `docs/plan/file-map.md`，修 bug 时只读那一份。

| 文件 | 动作 | 作用（一句话） | 关键位置（行号区间或函数名） |
|---|---|---|---|
| frontend/src/styles/tokens.css | 修改 | 增加配置抽屉宽度与主从列表宽度档位 | `:root` token 区 |
| frontend/src/components/ui/Dialog.vue | 修改 | 接入配置抽屉宽度档位并保留关闭拦截接口 | `.dialog-config` / responsive media |
| frontend/src/components/config/ConfigDrawer.vue | 修改 | 承载抽屉关闭拦截并把关闭请求交给配置视图 | `onClose()` / `requestClose` |
| frontend/src/components/config/ProfileForm.vue | 修改 | 移除表内默认入口并向父组件报告脏状态 | `emit('dirty')` / `watch(form)` |
| frontend/src/views/ConfigView.vue | 修改 | 重做主从布局、详情/编辑/导入/空态、星标默认与确认 | `ConfigMode` / `requestClose()` / `profile-row` |
| frontend/src/__tests__/ConfigDrawer.spec.ts | 修改 | 验证抽屉关闭和脏编辑放弃确认 | `asks to discard dirty edits before closing` |
| frontend/src/__tests__/ConfigView.spec.ts | 修改 | 验证星标、来源摘要、鉴权、导入、删除和脏边界 | `ConfigView` describe |
| specs/CURRENT | 修改 | 指向当前任务卡 022 | 单行 |
| specs/022-config-drawer/spec.md | 新建 | 本卡目标、验收、范围与完整验收记录 | 全文件 |
| specs/022-config-drawer/log.md | 新建 | 本卡实际文件地图与消耗 | 全文件 |
| docs/plan/file-map.md | 修改 | 收卡时由脚本重建任务卡地图 | 自动生成 |
| PROGRESS.md | 修改 | 收卡时更新为当前状态和下一步 | 三块固定结构 |

「关键位置」写实现时要改的行号区间或函数名。它的唯一用途是让下一次只读那一段，
而不是把整个文件读进上下文；收卡校正预测时一起更新。

## 本卡消耗

| 项 | 值 |
|---|---|
| 输入 / 输出 token | 约 180k / 35k（估算） |
| 工具调用次数 | 约 80 次（估算） |
| 会话数 | 1 |
