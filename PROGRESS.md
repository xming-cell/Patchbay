# PROGRESS

> 只写三块，上限 30 行（`guard spec` 会拦）。**当前状态只留最后一条**（新条顶掉旧条，不写按卡流水）；
> 已完成的事看 `git log` 和各卡的 `spec.md`。

## 当前状态
- 023 文件引用选择器与凭据标签（2026-12-06）：@文件 按钮原本只插裸 `@`（连点连出多个），现改为打开 FilePicker 在工作区根内浏览/过滤并插入 `@相对路径`（后端 workspaces API 新增 `include_files=true` 与条目 `kind`，目录在前、同类 casefold 排序，默认行为不变）；配置表单凭据框标签随鉴权方式显示 Token / API Key，选「无鉴权」时整块隐藏且保存不带 `secret`（后端对 none+secret 返 422）。已用 Edge + Windows MCP 实机验证：标签切换、无鉴权保存成功、选工作区后点 @文件 过滤并插入 `@AGENTS.md `、连点两次不会出现裸 @。`check.py` 退出码 0。
- 最后更新：2026-12-06

## 未决问题
- 023 改断言记录：`frontend/src/__tests__/ComposerBar.spec.ts` 旧用例「inserts @ at the caret」断言的正是缺陷行为（只插裸 `@`），现改为 stub FilePicker 后断言插入 `hello@src/a.ts `；属需求变更，未放宽其它断言。
- 012/014/005 的改断言记录已在各自收卡时写明（012 换显式 Selector 循环；014 透传 ThinkingDelta；005 PATH 空条目 1→2），本卡不重复。
- 唯一真未决：哪家国产 provider 四项跑分最高（011 后排个序，只换示例值，不动架构）。
- 010 只做归档，不做任何删除；单条删除/清空/永久删除留后续卡，且不做自动删除。
- Doctor `protection` 探针始终无拒绝记录、`doctor_budget_exceeded 5 > 4`：009 诊断逻辑，另开卡查。
- Windows Job Object 未实机跑：在 Windows 执行 `cd backend; uv run pytest tests/test_chat_process.py -q`，结果补进 007 的 spec。
- WSL/Windows 路径待拍板：产品定位仅 Windows，WSL 自测时 CC Switch DB / `~/.claude` 落 Linux home；当前用 `PATCHBAY_CC_SWITCH_DB` 覆盖。
- 本地前端 401：直接开 `localhost:5173` 不带 token，需粘贴或用 `?token=`；是否给 Vite dev 注入 token 待定。

## 下一步
- 013 首跑向导：把「无 Profile / 无 key」首跑状态做成引导（识别或导入 Profile、填一个 key、Doctor 绿灯后进对话）。
