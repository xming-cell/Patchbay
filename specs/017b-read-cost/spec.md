# 017b — 降低读取成本：关键位置、实现要点、分段验收

> 开卡日期：2026-12-07 ｜ 文件地图：`log.md`

## 背景与目标

017 收卡时暴露的四个读取成本，逐个改成机制而不是靠自觉：

1. 大文件被全文读两次 → 文件表加「关键位置」列，实现期只读那一段。
2. 实现期回读 DoD 只为确认签名与字段名 → spec 加「实现要点」块，照抄即可。
3. `check.py` 全量跑 3 次、每次只能看尾部 → 加 `--only` 与 `--quiet`。
4. 查旧决策要读整条 ADR → 决策日志顶部索引覆盖全部 ADR，每条一句话结论。

同时把这四条约定写进骨架文档 `docs/guides/scaffold.md`，下一个项目直接继承。

## 验收标准（DoD）

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 `--only guard` 只跑 4 段且全绿；`--only` 传未知阶段非零退出并列出可用阶段；`--quiet` 成功时输出不超过 15 行，失败时仍打印该段子进程完整输出
- [x] T3 `specs/_template/log.md` 文件表含「关键位置」列；`map.py` 生成的 `docs/plan/file-map.md` 带该列；`guard spec` 对缺该列的当前卡判 FAIL
- [x] T4 `specs/_template/spec.md` 含「实现要点」小节；`guard spec` 对缺该节的当前卡判 FAIL
- [x] T5 `docs/plan/decision-log.md` 顶部索引覆盖 ADR-001～ADR-032，每条一句话 + 编号
- [x] T6 `AGENTS.md` 的命令表、开卡步骤、每份文档职责三处与本卡约定一致
- [x] T7 `docs/guides/scaffold.md` 的 §3.1/§3.2/§3.3/§4.5/§4.6/§4.11/§4.16 代码块与仓库对应文件逐字一致（抽块 diff 为空）
- [x] T8 老卡兼容：`map.py` 对只有三列的历史 `log.md`（如 017）不报错，关键位置留空

## 实现要点（实现期照抄这一节，不用回读 DoD）

- `scripts/check.py`：`run(name, args, cwd, *, quiet: bool)`；`STAGES = ("guard", "backend", "frontend")`；`--only` 接收逗号分隔，`--quiet` 只打结论
- `scripts/map.py`：`parse_rows() -> list[tuple[str, str, str, str]]`；渲染表头 `| 文件 | 卡 | 动作 | 作用 | 关键位置 |`
- `scripts/guards.py`：`file_map_header(text) -> list[str]`；常量 `FILE_MAP_WHERE = "关键位置"`（表头）、`SPEC_REQUIRED_SECTION = "## 实现要点"`
- 模板小节名固定：`## 实现要点（实现期照抄这一节，不用回读 DoD）`、列名固定 `关键位置（行号区间或函数名）`

## 范围

```scope
scripts/check.py
scripts/map.py
scripts/guards.py
specs/_template/spec.md
specs/_template/log.md
docs/guides/scaffold.md
docs/plan/decision-log.md
AGENTS.md
```

## 边界用例（实现时必须想到）

1. 历史卡 `log.md` 只有三列 → `map.py` 仍合并，关键位置渲染空单元格。
2. `--only` 传未知阶段或空值 → 非零退出、打印可用阶段，不静默跑全量。
3. `--quiet` 下某段失败 → 先打该段标题与完整子进程输出，再 `[FAIL]`，退出码同全量。
4. `--quiet` 不改变执行顺序与退出码，只改变输出量。
5. 当前卡缺「实现要点」或「关键位置」列 → `guard spec` FAIL 并指向模板文件。
6. 骨架文档与仓库漂移 → 抽块 diff 必须为空；改仓库不改文档视为未完成。

## 不做（明确划界）

- 不改 `check.py` 已跑的检查项与顺序（只加参数与输出控制）。
- 不重构 `guards.py` 现有检查逻辑。
- 不给历史卡补「关键位置」列（只对当前卡与后续卡生效）。
- 不把骨架文档拆成多个文件。

## 验收记录

命令：`uv run python scripts/check.py`（全量；退出码 0）

补充自检：`--only bogus` → `[FAIL] unknown stage` + 可用阶段 + exit 2；`--quiet` 全绿 5 行；
`docs/guides/scaffold.md` 六个代码块与仓库文件逐行相等：guards.py 479、check.py 114、map.py 115、AGENTS.md 69、spec 模板 46、log 模板 20 行；
`map.py` 合并 20 张卡 412 行（含三列老卡，关键位置留空）。

```text

=== guard spec ===

=== guard: spec ===
[ok] specs/017b-read-cost: spec.md + log.md, 8 file row(s)
[ok] PROGRESS.md 26/30 lines
[ok] TROUBLESHOOTING.md 15 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/017b-read-cost (8 path rules)
[ok] 13 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 412 row(s) from 20 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
75 files already formatted

=== backend types ===
Success: no issues found in 44 source files

=== backend types (win32) ===
Success: no issues found in 44 source files

=== backend tests ===
........................................................................ [ 22%]
........................................................................ [ 45%]
...........................s............................................ [ 68%]
........................................................................ [ 91%]
...........................                                              [100%]
314 passed, 1 skipped in 24.47s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 108ms on 82 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/MarkdownBody.spec.ts (1 test) 265ms
 ✓ src/__tests__/ChatStore.spec.ts (10 tests) 226ms
 ✓ src/__tests__/WorkspacePicker.spec.ts (1 test) 479ms
     ✓ browses from the home directory and chooses a folder  475ms
 ✓ src/__tests__/SettingsDrawer.spec.ts (3 tests) 437ms
 ✓ src/__tests__/FilePicker.spec.ts (2 tests) 670ms
     ✓ descends into a directory and filters the current listing  435ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 535ms
     ✓ documents tokens, controls, and status dots  530ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 549ms
     ✓ renders the config view inside a config-sized dialog  321ms
 ✓ src/__tests__/ConfigView.spec.ts (7 tests) 1211ms
 ✓ src/__tests__/OnboardingWizard.spec.ts (5 tests) 1246ms
     ✓ creates a default profile from the manual form and refuses invalid input  402ms
     ✓ keeps manual creation available when CC Switch has no candidates  310ms
 ✓ src/__tests__/ComposerBar.spec.ts (4 tests) 1306ms
     ✓ opens the file picker and inserts the picked path at the caret  942ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 1676ms
     ✓ loads both scopes with the user scope active and hides secret plaintext  371ms
 ✓ src/__tests__/HistoryView.spec.ts (3 tests) 1173ms
     ✓ shows an empty state when there is no history  379ms
     ✓ renders the selected conversation as a read-only replay  478ms
     ✓ continues a conversation and navigates back to the chat  310ms
 ✓ src/__tests__/App.spec.ts (2 tests) 694ms
     ✓ renders the AI workspace at /ai  666ms
 ✓ src/__tests__/PortsView.spec.ts (15 tests) 2627ms
     ✓ shows a skeleton first, then the six-column table with IPv6 in brackets  358ms
 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 150ms
 ✓ src/__tests__/TokenBootstrap.spec.ts (5 tests) 88ms
 ✓ src/__tests__/Timeline.spec.ts (6 tests) 39ms
 ✓ src/__tests__/NavRail.spec.ts (2 tests) 332ms
 ✓ src/__tests__/ChatStream.spec.ts (3 tests) 50ms
 ✓ src/__tests__/HistoryStore.spec.ts (4 tests) 56ms
 ✓ src/__tests__/AiView.spec.ts (7 tests) 2116ms
     ✓ shows the first-run wizard and disables the composer when unconfigured  522ms
     ✓ keeps the topbar inside the chat column  346ms
     ✓ hides the wizard for this session when skipped, without persisting a flag  403ms

 Test Files  21 passed (21)
      Tests  97 passed (97)
   Start at  21:57:24
   Duration  12.71s (transform 32.01s, setup 0ms, import 54.61s, tests 15.92s, environment 78.16s)


All checks passed.
```
