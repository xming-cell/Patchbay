"""一键验收。任何一步失败立即以非零码退出，这是 agent 的唯一成功信号。"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
IS_WIN = sys.platform == "win32"


def run(name: str, args: list[str], cwd: Path) -> None:
    print(f"\n=== {name} ===", flush=True)
    if IS_WIN:
        # Windows 上 pnpm 是 .cmd，必须经 shell 才能启动
        result = subprocess.run(subprocess.list2cmdline(args), cwd=cwd, shell=True)
    else:
        result = subprocess.run(args, cwd=cwd)
    if result.returncode != 0:
        print(f"\n[FAIL] {name}", flush=True)
        sys.exit(result.returncode)


def main() -> None:
    # 硬门禁先行：越界改动 / 禁用写法都是秒级检查，不必等两套测试跑完才发现
    guards = str(ROOT / "scripts" / "guards.py")
    # 结构门禁：任务卡三件套、PROGRESS 行数、TROUBLESHOOTING 格式
    run("guard spec", [sys.executable, guards, "spec"], ROOT)
    run("guard scope", [sys.executable, guards, "scope"], ROOT)
    run("guard forbidden", [sys.executable, guards, "forbidden"], ROOT)
    # 每次验收重建文件地图，保证它不会过期
    run("file map", [sys.executable, str(ROOT / "scripts" / "map.py")], ROOT)

    run("backend lint", ["uv", "run", "ruff", "check", "."], BACKEND)
    run("backend format", ["uv", "run", "ruff", "format", "--check", "."], BACKEND)
    run("backend types", ["uv", "run", "mypy", "src"], BACKEND)
    # 异平台类型：win32 与 POSIX 的 typeshed 差异（fcntl / msvcrt 的平台守卫）只在
    # 对方目标下才暴露，本机平台验收永远看不到。
    foreign = "linux" if IS_WIN else "win32"
    run(
        f"backend types ({foreign})",
        ["uv", "run", "mypy", "--platform", foreign, "src"],
        BACKEND,
    )
    run("backend tests", ["uv", "run", "pytest", "-q"], BACKEND)
    run("frontend types", ["pnpm", "run", "type-check"], FRONTEND)
    run("frontend lint", ["pnpm", "run", "lint"], FRONTEND)
    # --run：单次执行，避免 vitest 在终端里进入 watch 模式卡住
    run("frontend tests", ["pnpm", "run", "test:unit", "--run"], FRONTEND)
    print("\nAll checks passed.", flush=True)


if __name__ == "__main__":
    main()