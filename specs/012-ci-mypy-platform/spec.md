# 012 — 修 Windows CI 红：`fcntl` 平台分支让 mypy 报 attr-defined

> 开卡日期：2026-12-05 ｜ 文件地图：`log.md`

## 背景与目标
- GitHub Actions 从 `55722fa feat(011): Windows 便携包与运行时加固` 起连续 4 次红，且只有 `windows-latest` job 挂，`ubuntu-latest` / `macos-15-intel` 都是绿。
- 根因（run 47524648352 日志）：`backend/src/app/launcher.py:135,157` 的 `import fcntl` 落在 `os.name == "nt"` 的 else 分支里。mypy 在 win32 目标下能解析到 typeshed 的 `fcntl`，但该模块被 `sys.platform != "win32"` 守卫清空了定义，于是 `flock` / `LOCK_EX` / `LOCK_NB` / `LOCK_UN` 全成了 `Module has no attribute`。之前本地只在 WSL 跑 `check.py`，所以一直没暴露。
- 目标：三平台 CI 全绿；并且让「异平台类型错误」在任一平台的 `check.py` 里都能被抓到，不再依赖恰好有人在那个平台跑验收。

## 验收标准（DoD）
做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`Tn`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 `cd backend; uv run mypy src`（本机 win32）0 错误，且 `--platform win32` / `--platform linux` / `--platform darwin` 三个目标逐一 0 错误
- [x] T3 `scripts/check.py` 增加「异平台类型」步骤：Windows 上跑 `mypy --platform linux`，其它平台跑 `mypy --platform win32`；该步失败必须 `[FAIL]` 并以非 0 退出，不能静默跳过
- [x] T4 行为不变：Windows 上单实例锁仍用 `msvcrt.locking`，其它平台仍用 `fcntl.flock`；`backend/tests/test_launcher.py` 两个锁用例仍绿
- [x] T5 push 后 GitHub Actions 的 `ubuntu-latest` / `macos-15-intel` / `windows-latest` 三个 job 全绿
- [x] T6 `TROUBLESHOOTING.md` 新增一条「CI windows-latest 报 Module has no attribute flock」，含现象 / 原因 / 解决
- [x] T7 `backend/tests/test_chat_loop.py` 不再依赖宿主默认循环：Windows 上 `asyncio.new_event_loop()` 给的是 Proactor，测试要自己构造 Selector 循环才能验证「被拒」

## 范围

```scope
# 改这里之外的文件 guard 会拦
backend/src/app/launcher.py
backend/tests/test_chat_loop.py
scripts/check.py
TROUBLESHOOTING.md
PROGRESS.md
```

## 边界用例（实现时必须想到）
1. Windows 上 POSIX 分支不可达：修完不得让 `fcntl` 的导入在 Windows 运行期被触发（否则双击启动直接 ImportError）。
2. 锁语义不变：同一进程内第二个 `InstanceLock` `acquire()` 返回 `False` 而不是抛异常；锁随进程死亡释放，不留陈旧锁。
3. 异平台检查必须真的拦住回归：把 `launcher.py` 改回 `import fcntl` 时，Linux/macOS 上的 `check.py` 必须红。
4. `--platform` 取值随宿主变化（win32 / linux / darwin），macOS 上外平台目标必须是 win32，不能写死 linux。
5. 测试不能假设宿主默认循环：Windows 上 `new_event_loop()` 是 Proactor（本来就能起子进程），拿它去验「Selector 被拒」必然假红；同理 POSIX 上的 Selector 循环要显式构造，否则那条用例形同虚设。

## 不做（明确划界）
- 不改 `.github/workflows/ci.yml`：矩阵与步骤保持原样，修的是代码与本机验收口径。
- 不换单实例锁方案（不上 portalocker / 文件存在性探测），`msvcrt` + `fcntl` 的字节锁保留。
- 不顺手改 011 的打包、Doctor、T7 剧本等其它未决问题。

## 验收记录

命令：`uv run python scripts/check.py`

> CI 复核（task012 分支 push，commit `0f22dfd`，run [47534398072](https://github.com/xming-cell/Patchbay/actions/runs/47534398072)）：`windows-latest` success、`ubuntu-latest` success、`macos-15-intel` success。
>
> 下面这份是代码改完后的完整输出。之后只在 `log.md` 的文件表补了两行（`specs/CURRENT`、`docs/plan/file-map.md`），重跑仍退出码 0，差异仅 `7 file row(s)` / `319 row(s)` / 测试耗时。

```text
=== guard spec ===

=== guard: spec ===
[ok] specs/012-ci-mypy-platform: spec.md + log.md, 5 file row(s)
[ok] PROGRESS.md 24/30 lines
[ok] TROUBLESHOOTING.md 15 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/012-ci-mypy-platform (5 path rules)
[ok] 9 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 317 row(s) from 14 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
66 files already formatted

=== backend types ===
Success: no issues found in 38 source files

=== backend types (linux) ===
Success: no issues found in 38 source files

=== backend tests ===
........................................................................ [ 25%]
.....................................................s.................. [ 51%]
........................................................................ [ 77%]
.....................................s........................           [100%]
276 passed, 2 skipped in 13.21s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 43ms on 70 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 D:/MyFiles/projects/project4/frontend

 ✓ src/__tests__/Timeline.spec.ts (6 tests) 20ms
 ✓ src/__tests__/TokenBootstrap.spec.ts (5 tests) 66ms
 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 89ms
 ✓ src/__tests__/ChatStore.spec.ts (10 tests) 160ms
 ✓ src/__tests__/MarkdownBody.spec.ts (1 test) 225ms
 ✓ src/__tests__/HistoryStore.spec.ts (4 tests) 59ms
 ✓ src/__tests__/ConfigView.spec.ts (6 tests) 471ms
 ✓ src/__tests__/NavRail.spec.ts (2 tests) 263ms
 ✓ src/__tests__/ComposerBar.spec.ts (3 tests) 473ms
     ✓ inserts @ at the caret  326ms
 ✓ src/__tests__/SettingsDrawer.spec.ts (3 tests) 171ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 195ms
 ✓ src/__tests__/WorkspacePicker.spec.ts (1 test) 158ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 588ms
 ✓ src/__tests__/HistoryView.spec.ts (3 tests) 345ms
 ✓ src/__tests__/AiView.spec.ts (7 tests) 596ms
 ✓ src/__tests__/App.spec.ts (2 tests) 102ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 90ms
 ✓ src/__tests__/ChatStream.spec.ts (3 tests) 13ms

 Test Files  18 passed (18)
      Tests  73 passed (73)
   Start at  23:05:43
   Duration  13.62s (transform 17.93s, setup 0ms, import 33.23s, tests 4.09s, environment 109.79s)


All checks passed.
```
