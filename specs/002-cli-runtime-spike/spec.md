# 002 — CLI 运行时契约 spike

> 开卡日期：2026-11-30 ｜ 文件地图：`log.md`

## 背景与目标
1. 002 不写产品代码，只回答 v1 运行时最危险的契约问题，避免 007/009 写完才发现权限、配置、resume 对不上。
2. 产出 `docs/spikes/chat-runtime.md`：每项有命令、证据摘要、结论、对 v1 的影响。
3. 把 v1 定为：Claude Code 单工具、全功能 Write/Edit/Bash、Token/API key、user-only 设置、每会话常驻 Agent SDK client、app 自有数据根；唯一硬边界是全局 AI 配置只读；边界见 ADR-020。

## 验收标准（DoD）

- [x] `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] `docs/spikes/chat-runtime.md` 六节齐全；每节含目的、命令、原始输出摘要、pass/fail、结论
- [x] 权限：v6 只读 `plan` 实测（002 §1）已被 v7 取代；v7 契约：`bypassPermissions` + `PreToolUse`/`disallowed_tools` 保护全局 AI 配置，普通文件全开；hook 实测放 003
- [x] setting sources：`--setting-sources user` 与 `user,project` 下项目 settings/hooks/MCP/CLAUDE.md 是否生效；v1 选择 `--setting-sources user --strict-mcp-config`（项目 settings/hooks/MCP/CLAUDE.md 均不加载；strict 只保留 `--mcp-config`，无显式配置时 MCP 全关）
- [x] 私有目录：`CLAUDE_CONFIG_DIR` 隔离了哪些文件；`~/.claude.json` 是否仍被写；MCP/plugins/skills/用户 CLAUDE.md 是否丢失（§3：`~/.claude.json` 随 config dir 迁入私有目录，全局不写；全局 MCP/plugins/skills、全局 `~/.claude/CLAUDE.md` 不加载，私有 user CLAUDE.md/skills 正常）
- [x] 认证 + 模型/强度：`ANTHROPIC_API_KEY` vs `ANTHROPIC_AUTH_TOKEN` 的 header/失败表现；CC Switch 两类样本能否导入；`ANTHROPIC_MODEL` / `ANTHROPIC_DEFAULT_*` / `modelSettings` / `CLAUDE_CODE_EFFORT_LEVEL` 的优先级；给出 Profile 字段
- [x] CLI/wrapper：`where claude` 是否为 wrapper；dummy env 是否被覆盖；`--resume` / `--settings` / `--setting-sources` / `--permission-mode` 是否可用；给出最低版本/能力探测
- [x] 取消/resume：取消后进程树是否清空；`--resume` 是否同 cwd/同 Profile 可用；session 文件位置；给出锁/降级策略
- [x] 结论回写 `docs/plan/decision-log.md` ADR-019（实验后修订，不静默改实现）；不做功能代码
- [x] v7 修订：Agent SDK 常驻、全局 AI 配置保护、SDK 自带 binary 已写入 `docs/spikes/chat-runtime.md` §8 与 ADR-020

## 范围

```scope
README.md
PROGRESS.md
docs/plan/plan.md
docs/plan/frontend-plan.md
docs/plan/decision-log.md
docs/plan/file-map.md
docs/spikes/**
```

## 边界用例（实现时必须想到）
1. CLI 未安装 / 版本过旧 / `claude` 是 `.cmd` wrapper / PATH 里有多个 claude。
2. `~/.claude/settings.json` 不存在 / JSON 损坏 / 同时有 `ANTHROPIC_API_KEY` 和 `ANTHROPIC_AUTH_TOKEN`。
3. 取消时 Claude 已 spawn node 子进程；resume 时 session 文件丢失 / cwd 改变 / CLI 版本变化。
4. 项目目录含中文/空格；路径长度 > 260；CC Switch DB 被占用 / schema 变化。
5. 同一 session 并发 resume；app 崩溃后 stale lock。

## 不做（明确划界）
- 不写产品代码；不改 `backend/` / `frontend/`。
- 不做 OAuth / MCP/plugins 继承 / 项目 settings 开关；只测边界并给结论。
- 不选定 provider 厂商；只验证 Anthropic 兼容端点行为。
- 不做打包 / 安装器 / UI。

## 验收记录
```
=== guard spec ===

=== guard: spec ===
[ok] specs/002-cli-runtime-spike: spec.md + log.md, 6 file row(s)
[ok] PROGRESS.md 26/60 lines
[ok] TROUBLESHOOTING.md 7 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/002-cli-runtime-spike (7 path rules)
[ok] 9 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 41 row(s) from 2 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
5 files already formatted

=== backend types ===
Success: no issues found in 4 source files

=== backend tests ===
.                                                                        [100%]
============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  D:\MyFiles\projects\project4\backend\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
1 passed, 1 warning in 0.52s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
$ eslint . --fix --cache
Found 0 warnings and 0 errors.
Finished in 33ms on 10 files with 144 rules using 16 threads.

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 D:/MyFiles/projects/project4/frontend

 ✓ src/__tests__/App.spec.ts (1 test) 24ms

 Test Files  1 passed (1)
      Tests  1 passed (1)
   Start at  20:02:58
   Duration  2.02s (transform 208ms, setup 0ms, import 381ms, tests 24ms, environment 1.22s)


All checks passed.
```
