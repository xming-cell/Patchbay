"""构建 Windows 便携版（T6）。

只能在 Windows 上运行：PyInstaller 不能交叉编译，claude.exe 也是 Windows 产物。
步骤：前端 pnpm build -> PyInstaller --onedir --noconsole -> 校验产物 -> 打 zip。
日志写到 dist/build-win.log；任一步失败退出码 1，成功退出码 0，非 Windows 退出码 2。
"""

from __future__ import annotations

import os
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
FRONTEND_DIST = FRONTEND / "dist"
ENTRY = BACKEND / "patchbay_entry.py"
DIST = ROOT / "dist"
BUILD = ROOT / "build"
LOG_FILE = DIST / "build-win.log"
APP_NAME = "Patchbay"
BUNDLE = DIST / APP_NAME
ZIP_SUFFIX = "win64"
MIN_CLAUDE_EXE_BYTES = 300 * 1024 * 1024


class BuildError(RuntimeError):
    """A build step failed; the message ends up in the log and on stderr."""


def read_version(pyproject: Path = BACKEND / "pyproject.toml") -> str:
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    return str(data["project"]["version"])


def frontend_build_command() -> list[str]:
    if os.name == "nt":
        # pnpm 在 Windows 上是 .cmd，必须经 cmd /c 才能启动。
        return ["cmd", "/c", "pnpm", "build"]
    return ["pnpm", "build"]


def pyinstaller_command() -> list[str]:
    return [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--noconsole",
        "--name",
        APP_NAME,
        "--collect-all",
        "claude_agent_sdk",
        "--add-data",
        f"{FRONTEND_DIST}{os.pathsep}frontend_dist",
        "--distpath",
        str(DIST),
        "--workpath",
        str(BUILD),
        "--specpath",
        str(BUILD),
        str(ENTRY),
    ]


def bundle_internal(bundle: Path) -> Path:
    """PyInstaller 6 puts binaries and data under _internal; older layouts keep them at the root."""
    internal = bundle / "_internal"
    return internal if internal.is_dir() else bundle


def find_claude_exe(bundle: Path) -> Path | None:
    matches = sorted(bundle.rglob("claude.exe"))
    return matches[0] if matches else None


def verify_bundle(bundle: Path = BUNDLE, min_claude_bytes: int = MIN_CLAUDE_EXE_BYTES) -> None:
    exe = bundle / f"{APP_NAME}.exe"
    if not exe.is_file():
        raise BuildError(f"缺少 {exe}")

    index = bundle_internal(bundle) / "frontend_dist" / "index.html"
    if not index.is_file():
        raise BuildError(f"缺少 {index}")

    claude = find_claude_exe(bundle)
    if claude is None:
        raise BuildError("缺少 claude.exe，--collect-all claude_agent_sdk 没有带上 SDK 二进制")
    size = claude.stat().st_size
    if size < min_claude_bytes:
        raise BuildError(f"claude.exe 只有 {size} 字节，至少需要 {min_claude_bytes} 字节")


def zip_bundle(bundle: Path = BUNDLE, archive: Path | None = None) -> Path:
    target = archive or DIST / f"{APP_NAME}-{read_version()}-{ZIP_SUFFIX}.zip"
    if target.exists():
        target.unlink()
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(bundle.rglob("*")):
            if path.is_file():
                zf.write(path, Path(bundle.name) / path.relative_to(bundle))
    return target


def write_log(lines: list[str]) -> None:
    DIST.mkdir(parents=True, exist_ok=True)
    LOG_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run(command: list[str], cwd: Path, log: list[str]) -> None:
    log.append(f"$ {' '.join(command)}")
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)
    if result.stdout:
        log.append(result.stdout.rstrip())
    if result.stderr:
        log.append(result.stderr.rstrip())
    if result.returncode != 0:
        raise BuildError(f"命令失败（退出码 {result.returncode}）：{' '.join(command)}")


def build() -> int:
    if os.name != "nt":
        print(
            "build_win.py 只能在 Windows 上运行：PyInstaller 不能交叉编译，claude.exe 是 Windows 产物。",
            file=sys.stderr,
        )
        return 2

    log: list[str] = []
    try:
        run(frontend_build_command(), FRONTEND, log)
        run(pyinstaller_command(), ROOT, log)
        verify_bundle()
        archive = zip_bundle()
        log.append(f"zip: {archive}")
    except BuildError as exc:
        log.append(f"[FAIL] {exc}")
        write_log(log)
        print(f"构建失败：{exc}", file=sys.stderr)
        print(f"完整日志：{LOG_FILE}", file=sys.stderr)
        return 1

    write_log(log)
    print(f"产物：{BUNDLE / (APP_NAME + '.exe')}")
    print(f"压缩包：{archive}")
    return 0


def main() -> int:
    return build()


if __name__ == "__main__":
    sys.exit(main())
