# PROGRESS

> 只写三块，上限 30 行（`guard spec` 会拦）。**当前状态只留最后一条**（新条顶掉旧条，不写按卡流水）；
> 已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 015 首跑向导（2026-12-07）：无默认配置时 `/ai` 空态位置内联三步向导（选 / 导入配置 → 缺 key 补 key → 测试连接），Doctor 只展示各探针结果、不据其放行、无「继续」按钮，点「跳过」只影响本次会话、不写任何持久化标记；配置表单从 711 行 `ConfigView.vue` 抽成 `ProfileForm.vue` 供抽屉与向导共用。已用 Edge + Windows MCP（隔离 `PATCHBAY_HOME` 环境，未碰用户真实配置）实机验证：向导渲染与跳过、空名拦截不发请求、手动新建 201 并自动设默认、测试中按钮禁用而「完成」仍可点、完成后刷新不再重现。`check.py` 退出码 0。
- 最后更新：2026-12-07

## 未决问题
- 015 改断言记录：`frontend/src/__tests__/App.spec.ts` 与 `AiView.spec.ts` 原断言的「还没有默认配置」旧空态已被向导取代，改为断言向导渲染 + 跳过不持久化；属结构性替换，未放宽其它断言。
- 023 改断言记录：`frontend/src/__tests__/ComposerBar.spec.ts` 旧用例「inserts @ at the caret」断言的正是缺陷行为（只插裸 `@`），现改为 stub FilePicker 后断言插入 `hello@src/a.ts `；属需求变更，未放宽其它断言。
- 012/014/005 的改断言记录已在各自收卡时写明（012 换显式 Selector 循环；014 透传 ThinkingDelta；005 PATH 空条目 1→2），本卡不重复。
- 唯一真未决：哪家国产 provider 四项跑分最高（011 后排个序，只换示例值，不动架构）。
- 010 只做归档，不做任何删除；单条删除/清空/永久删除留后续卡，且不做自动删除。
- Doctor `protection` 探针始终无拒绝记录、`doctor_budget_exceeded 5 > 4`：009 诊断逻辑，另开卡查。
- 连通检测实测有 bug（015 拍板复用时确认）：015 的向导只展示检测结果、不据其放行；检测本身与上面 `protection` 恒 fail 一起另开卡修。
- `docs/plan/plan2.md`、`docs/plan/frontend-plan2.md` 在 015 收卡时一并提交（023 遗留、未改内容），后续卡片按它们排期。
- Windows Job Object 未实机跑：在 Windows 执行 `cd backend; uv run pytest tests/test_chat_process.py -q`，结果补进 007 的 spec。
- WSL/Windows 路径待拍板：产品定位仅 Windows，WSL 自测时 CC Switch DB / `~/.claude` 落 Linux home；当前用 `PATCHBAY_CC_SWITCH_DB` 覆盖。
- 本地前端 401：直接开 `localhost:5173` 不带 token，需粘贴或用 `?token=`；是否给 Vite dev 注入 token 待定。

## 下一步
- 016 `/ports` + 导航栏扩到五项（见 `docs/plan/plan2.md`）：新增端口页与 rail 入口，先把列表壳与路由打通；017 再做端口详情与释放。
