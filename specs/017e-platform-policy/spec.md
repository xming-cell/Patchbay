# 017e — 将官方支持平台收敛到 Windows 与 Linux

> 开卡日期：2026-12-08 ｜ 文件地图：`log.md`

## 背景与目标

1. macOS 不再是 Patchbay 的支持或 CI 验收平台；当前 macOS runner 的端口探测受权限限制，且产品交付目标是 Windows。
2. 统一 CI、`check.py`、启动时平台校验和当前支持文档：Windows 用于产品运行，Linux 用于开发与 CI；macOS 明确不支持。

## 验收标准（DoD）
做完一项就把 `[ ]` 改成 `[x]`。第一条固定不变。编号 `T1`–`Tn`；讨论时用 `T2` 指第 2 条。

- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 GitHub Actions CI matrix 只包含 `ubuntu-latest` 和 `windows-latest`
- [x] T3 README 与测试规则明确 Windows 是产品目标、Linux 是开发/CI 平台，macOS 不受支持
- [x] T4 macOS 上 `check.py` 明确以非零码拒绝运行；应用 lifespan 对 macOS 明确报不支持，Windows/Linux 放行
- [x] T5 平台能力单测覆盖 Windows/Linux 放行、macOS/未知平台拒绝；测试不再将 Darwin 当作已支持平台

## 实现要点（实现期照抄这一节，不用回读 DoD）

- 新函数：`backend/src/app/core/platform_support.py` 的 `ensure_supported_platform(platform: str | None = None) -> None`
- 错误：不支持的平台抛出带当前平台及支持列表的 `RuntimeError`
- `scripts/check.py`：仅允许 `win32` 与 `linux` 主机执行检查，否则打印明确失败原因并返回非零
- 应用：`backend/src/app/main.py` lifespan 初始化前调用平台校验
- 无新增依赖

## 范围

```scope
.github/workflows/ci.yml
README.md
rules/testing.md
scripts/check.py
backend/src/app/core/platform_support.py
backend/src/app/main.py
backend/src/app/repositories/secrets.py
backend/src/app/services/chat_process.py
backend/tests/test_platform_support.py
backend/tests/test_chat_loop.py
specs/CURRENT
specs/017e-platform-policy/spec.md
specs/017e-platform-policy/log.md
PROGRESS.md
docs/plan/file-map.md
```

## 边界用例（实现时必须想到）
1. Windows `win32` 与 Linux `linux` 均可启动应用并运行 `check.py`。
2. macOS `darwin` 在应用启动与验收命令入口都明确拒绝，错误说明受支持的平台。
3. 非 Windows/Linux 的未知平台也不能被误当作 Linux 或 POSIX 支持平台。

## 不做（明确划界）
- 不改历史任务卡、历史 CI 验收记录或通用脚手架教程中的示例矩阵；这些文本记录当时事实或通用示例，不代表 Patchbay 当前支持承诺。
- 不删依赖锁文件中的 macOS wheel 元数据；它们由跨平台依赖解析器生成，不构成产品支持承诺。
- 不移除 Linux 的 POSIX 行为或通用 `/proc` 缺失回退。
- 不改 Windows/WSL 的实现、功能范围和验收标准。

## 验收记录

命令：`uv run python scripts/check.py`

```text
=== guard spec ===

=== guard: spec ===
[ok] specs/017e-platform-policy: spec.md + log.md, 15 file row(s)
[ok] PROGRESS.md 22/30 lines
[ok] TROUBLESHOOTING.md 17 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/017e-platform-policy (15 path rules)
[ok] 15 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 472 row(s) from 23 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
82 files already formatted

=== backend types ===
Success: no issues found in 47 source files

=== backend types (win32) ===
Success: no issues found in 47 source files

=== backend tests ===
........................................................................ [ 19%]
........................................................................ [ 39%]
................................s....................................... [ 59%]
........................................................................ [ 79%]
........................................................................ [ 99%]
..                                                                       [100%]
361 passed, 1 skipped in 9.59s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend


 Test Files  22 passed (22)
      Tests  103 passed (103)
   Start at  21:54:01
   Duration  9.46s (transform 22.02s, setup 1.51s, import 37.82s, tests 12.61s, environment 61.96s)


All checks passed.
```
