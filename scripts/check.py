"""一键验收。任何一步失败立即以非零码退出，这是 agent 的唯一成功信号。

用法：
  uv run python scripts/check.py                   # 全量，收卡时唯一完成信号
  uv run python scripts/check.py --only backend    # 开发中只查后端，省一次全量跑
  uv run python scripts/check.py --quiet           # 只打每段结论，失败时再贴子进程输出

--only 与 --quiet 只改变"跑哪些段"和"打印多少"，不改变检查项、顺序与退出码语义。
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
IS_WIN = sys.platform == "win32"

STAGES: tuple[str, ...] = ("guard", "backend", "frontend")


def run(name: str, args: list[str], cwd: Path, *, quiet: bool) -> None:
    if not quiet:
        print(f"\n=== {name} ===", flush=True)
    # Windows 上 pnpm 是 .cmd，必须经 shell 才能启动
    command = subprocess.list2cmdline(args) if IS_WIN else args
    # quiet 时收走子进程输出：成功不刷屏，失败再原样贴出来
    result = subprocess.run(command, cwd=cwd, shell=IS_WIN, capture_output=quiet, text=quiet)
    if result.returncode != 0:
        if quiet:
            print(f"\n=== {name} ===", flush=True)
            sys.stdout.write(result.stdout or "")
            sys.stderr.write(result.stderr or "")
        print(f"\n[FAIL] {name}", flush=True)
        sys.exit(result.returncode)
    if quiet:
        print(f"[ok] {name}", flush=True)


def guard_stage(quiet: bool) -> None:
    # 硬门禁先行：越界改动 / 禁用写法都是秒级检查，不必等两套测试跑完才发现
    guards = str(ROOT / "scripts" / "guards.py")
    # 结构门禁：任务卡三件套、实现要点、文件表关键位置、PROGRESS 行数、TROUBLESHOOTING 格式
    run("guard spec", [sys.executable, guards, "spec"], ROOT, quiet=quiet)
    run("guard scope", [sys.executable, guards, "scope"], ROOT, quiet=quiet)
    run("guard forbidden", [sys.executable, guards, "forbidden"], ROOT, quiet=quiet)
    # 每次验收重建文件地图，保证它不会过期
    run("file map", [sys.executable, str(ROOT / "scripts" / "map.py")], ROOT, quiet=quiet)


def backend_stage(quiet: bool) -> None:
    run("backend lint", ["uv", "run", "ruff", "check", "."], BACKEND, quiet=quiet)
    run("backend format", ["uv", "run", "ruff", "format", "--check", "."], BACKEND, quiet=quiet)
    run("backend types", ["uv", "run", "mypy", "src"], BACKEND, quiet=quiet)
    # 异平台类型：win32 与 POSIX 的 typeshed 差异（fcntl / msvcrt 的平台守卫）只在
    # 对方目标下才暴露，本机平台验收永远看不到。
    foreign = "linux" if IS_WIN else "win32"
    run(
        f"backend types ({foreign})",
        ["uv", "run", "mypy", "--platform", foreign, "src"],
        BACKEND,
        quiet=quiet,
    )
    run("backend tests", ["uv", "run", "pytest", "-q"], BACKEND, quiet=quiet)


def frontend_stage(quiet: bool) -> None:
    run("frontend types", ["pnpm", "run", "type-check"], FRONTEND, quiet=quiet)
    run("frontend lint", ["pnpm", "run", "lint"], FRONTEND, quiet=quiet)
    # --run：单次执行，避免 vitest 在终端里进入 watch 模式卡住
    run("frontend tests", ["pnpm", "run", "test:unit", "--run"], FRONTEND, quiet=quiet)


STAGE_RUNNERS = {
    "guard": guard_stage,
    "backend": backend_stage,
    "frontend": frontend_stage,
}


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="一键验收: 任何一步失败立即非零退出")
    parser.add_argument(
        "--only",
        default="",
        help="逗号分隔，只跑这些阶段: " + " / ".join(STAGES),
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="只打每段结论，失败时才贴该段子进程输出",
    )
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    if sys.platform not in {"win32", "linux"}:
        print(
            f"[FAIL] Patchbay checks support only Windows and Linux; {sys.platform} is unsupported.",
            flush=True,
        )
        return 2
    args = parse_args(argv)
    wanted = [item.strip() for item in args.only.split(",") if item.strip()]
    unknown = [item for item in wanted if item not in STAGES]
    if unknown:
        print(f"[FAIL] unknown stage: {', '.join(unknown)}", flush=True)
        print(f"      available: {', '.join(STAGES)}", flush=True)
        return 2
    selected = wanted or list(STAGES)
    for stage in STAGES:  # 顺序由这里定，--only 只做过滤，不重排
        if stage in selected:
            STAGE_RUNNERS[stage](args.quiet)
    print("\nAll checks passed.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
