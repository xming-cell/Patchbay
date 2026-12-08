"""硬门禁：把 AGENTS.md 里"零例外"的规则变成可执行断言。

三个检查：
  spec       当前任务卡的结构是否完整（spec.md + log.md 齐全、无 tasks.md、spec.md 有「实现要点」节、文件表非空
             且路径真实存在）；顺带守住 PROGRESS.md 行数上限与 TROUBLESHOOTING 的格式
  scope      改动是否越出当前任务卡 specs/<CURRENT>/spec.md 的 scope 块
  forbidden  源码里是否有被禁写法（type: ignore / as any / .skip ...）

用法：
  python scripts/guards.py all
  python scripts/guards.py spec
  python scripts/guards.py scope
  python scripts/guards.py scope --base origin/main
  python scripts/guards.py forbidden

注意：屏幕输出一律用 ASCII，避免 Windows 控制台代码页（cp936）把中文打成乱码，
中文解释放在 specs/ 与 rules/ 里。
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPECS_DIR = ROOT / "specs"
CURRENT_POINTER = SPECS_DIR / "CURRENT"

# 任务簿记永远放行，否则每张卡都要重复列一遍。
# file-map.md 是 map.py 每次验收都会重写的产物，同理放行。
# 规则与工具链（AGENTS.md / rules/ / scripts/）是流程文件，不是产品代码，同样放行；
# 它们由人维护，改它们不需要开卡。
ALWAYS_ALLOWED: tuple[str, ...] = (
    "PROGRESS.md",
    "specs/**",
    "docs/plan/file-map.md",
    "docs/plan/decision-log.md",
    "AGENTS.md",
    "rules/**",
    "scripts/**",
    # 计划文档与规则同属流程文件；改路线图/计划说明不需要开卡。
    "docs/plan/*.md",
)

# PROGRESS.md 只记最后一条状态 + 未决问题 + 下一步；超了就说明它又开始记历史了
PROGRESS_MAX_LINES = 30

# 文件表第四列：实现期只读这一段，避免把整个文件读进上下文
FILE_MAP_WHERE = "关键位置"
# spec 里照抄签名与字段名的一节，实现期不用回读 DoD
SPEC_REQUIRED_SECTION = "## 实现要点"

# 只扫这些目录：既覆盖源码，又不会把 .venv / node_modules 扫进来
SCAN_ROOTS: tuple[str, ...] = ("backend/src", "backend/tests", "frontend/src")
SCAN_SUFFIXES = {".py", ".ts", ".vue", ".css"}

# 样式里的 px / hex 只允许出现在 tokens.css；其余组件必须用 token。
STYLE_SUFFIXES = {".vue", ".css"}
STYLE_TOKENS = "frontend/src/styles/tokens.css"
_STYLE_BLOCK = re.compile(r"<style\b[^>]*>(.*?)</style>", re.IGNORECASE | re.DOTALL)
_PX_LITERAL = re.compile(r"(?<![\w.-])-?(?:\d+(?:\.\d+)?|\.\d+)px\b")
_HEX_LITERAL = re.compile(r"#[0-9a-fA-F]{3,8}\b")

# (路径 glob, 正则, 给人看的名字)
BANNED: tuple[tuple[str, str, str], ...] = (
    ("backend/**/*.py", r"#\s*type:\s*ignore", "# type: ignore"),
    ("backend/**/*.py", r"@pytest\.mark\.skip", "@pytest.mark.skip"),
    ("frontend/**/*.ts", r"//\s*@ts-ignore", "@ts-ignore"),
    ("frontend/**/*.ts", r"//\s*@ts-expect-error", "@ts-expect-error"),
    ("frontend/**/*.vue", r"//\s*@ts-ignore", "@ts-ignore"),
    ("frontend/**/*.vue", r"//\s*@ts-expect-error", "@ts-expect-error"),
    ("frontend/**/*.ts", r"\bas\s+any\b", "as any"),
    ("frontend/**/*.vue", r"\bas\s+any\b", "as any"),
    ("frontend/**/*.ts", r"\b(?:it|test|describe)\.(?:skip|only)\b", ".skip / .only"),
    ("frontend/**/*.vue", r"\b(?:it|test|describe)\.(?:skip|only)\b", ".skip / .only"),
)

_SCOPE_OPEN = re.compile(r"^\s*```+\s*scope\s*$")
_FENCE_CLOSE = re.compile(r"^\s*```+\s*$")


def use_utf8_stdout() -> None:
    """Windows 控制台默认 cp936，直接 print 源码片段会抛 UnicodeEncodeError。"""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")


def glob_to_regex(pattern: str) -> re.Pattern[str]:
    """把 glob 转成正则：**/ 可跨零到多级目录，* 不跨 /，? 单字符。"""
    out: list[str] = ["^"]
    i = 0
    while i < len(pattern):
        chunk = pattern[i : i + 3]
        if chunk == "**/":
            out.append("(?:.*/)?")
            i += 3
            continue
        if chunk.startswith("**"):
            out.append(".*")
            i += 2
            continue
        ch = pattern[i]
        if ch == "*":
            out.append("[^/]*")
        elif ch == "?":
            out.append("[^/]")
        else:
            out.append(re.escape(ch))
        i += 1
    out.append("$")
    return re.compile("".join(out))


def parse_scope(text: str) -> list[str]:
    """取出 markdown 里 scope 围栏中的 glob 清单（# 起头为注释）。"""
    patterns: list[str] = []
    inside = False
    for line in text.splitlines():
        if not inside:
            if _SCOPE_OPEN.match(line):
                inside = True
            continue
        if _FENCE_CLOSE.match(line):
            break
        item = line.split("#", 1)[0].strip().lstrip("-").strip()
        if item:
            patterns.append(item)
    return patterns


def git(*args: str) -> list[str]:
    proc = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def has_head() -> bool:
    proc = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode == 0


def changed_paths(base: str | None) -> list[str]:
    """待提交的改动：工作区（含暂存）+ 未跟踪文件，可选叠加 base...HEAD 区间。"""
    paths: set[str] = set()
    if has_head():
        paths.update(git("diff", "--name-only", "--no-renames", "HEAD"))
    else:
        paths.update(git("diff", "--name-only", "--no-renames", "--cached"))
    paths.update(git("ls-files", "--others", "--exclude-standard"))
    if base:
        paths.update(git("diff", "--name-only", "--no-renames", f"{base}...HEAD"))
    return sorted(p.replace("\\", "/") for p in paths)


def current_task_dir() -> Path | None:
    if not CURRENT_POINTER.is_file():
        return None
    raw = CURRENT_POINTER.read_text(encoding="utf-8")
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if not lines:
        return None
    wanted = lines[0]
    if wanted.lower() in {"none", "null", "-", "无"}:
        return None
    matches = sorted(p for p in SPECS_DIR.glob(f"{wanted}*") if p.is_dir())
    if not matches:
        raise RuntimeError(
            f"specs/CURRENT = '{wanted}' but no matching dir; expected specs/{wanted}-<slug>/"
        )
    return matches[0]


_TABLE_SEPARATOR_CHARS = set("-: ")


def parse_table_rows(text: str) -> list[tuple[str, str]]:
    """取 markdown 表格的数据行 -> [(第一列, 其余列用 | 拼回去)]，表头与分隔行跳过。"""
    rows: list[tuple[str, str]] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if len(cells) < 2:
            continue
        first = cells[0].strip().strip("`").strip()
        if not first or first == "文件" or set(first) <= _TABLE_SEPARATOR_CHARS:
            continue
        rows.append((first, " | ".join(cells[1:])))
    return rows


def file_map_rows(text: str) -> list[tuple[str, str]]:
    """只取文件表：第一个 `## ` 标题之前的内容，免得把「本卡消耗」的表算成文件。"""
    head = text.split("\n## ", 1)[0]
    return parse_table_rows(head)




def file_map_header(text: str) -> list[str]:
    """取文件表的表头单元格；没有表头时返回空列表。"""
    head = text.split("\n## ", 1)[0]
    for line in head.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if cells and cells[0].strip().strip("`").strip() == "文件":
            return cells
    return []

def parse_sections(text: str) -> list[tuple[str, str]]:
    """按 ### 标题切段 -> [(标题, 正文)]。"""
    sections: list[tuple[str, list[str]]] = []
    for line in text.splitlines():
        if line.startswith("### "):
            sections.append((line[4:].strip(), []))
        elif sections:
            sections[-1][1].append(line)
    return [(title, "\n".join(body)) for title, body in sections]


def check_task_card(task_dir: Path) -> bool:
    rel = task_dir.relative_to(ROOT).as_posix()
    ok = True
    for name in ("spec.md", "log.md"):
        if not (task_dir / name).is_file():
            print(f"[FAIL] {rel}/{name} not found", flush=True)
            ok = False
    if (task_dir / "tasks.md").is_file():
        print(f"[FAIL] {rel}/tasks.md is retired; merge it into spec.md", flush=True)
        ok = False

    spec_file = task_dir / "spec.md"
    if spec_file.is_file():
        spec_text = spec_file.read_text(encoding="utf-8-sig")
        if SPEC_REQUIRED_SECTION not in spec_text:
            print(f"[FAIL] {rel}/spec.md has no {SPEC_REQUIRED_SECTION} section", flush=True)
            print("      copy it from specs/_template/spec.md:", flush=True)
            print("      signatures and field names go there, so DoD need not be re-read", flush=True)
            ok = False
    log_file = task_dir / "log.md"
    if not log_file.is_file():
        return ok

    log_text = log_file.read_text(encoding="utf-8-sig")
    header = file_map_header(log_text)
    if header and FILE_MAP_WHERE not in " ".join(header):
        print(f"[FAIL] {rel}/log.md file map lacks the {FILE_MAP_WHERE} column", flush=True)
        print("      it keeps the next session from re-reading whole files;", flush=True)
        print("      see specs/_template/log.md", flush=True)
        ok = False

    rows = file_map_rows(log_text)
    if not rows:
        print(f"[FAIL] {rel}/log.md has no file map row (| file | action | purpose |)", flush=True)
        return False

    missing: list[str] = []
    for path, _rest in rows:
        norm = path.replace("\\", "/").strip()
        if not norm or "待建" in norm:
            continue
        if not (ROOT / norm).exists():
            missing.append(norm)
    if missing:
        print(f"[FAIL] {rel}/log.md lists {len(missing)} path(s) that do not exist:", flush=True)
        for path in missing[:10]:
            print(f"  - {path}", flush=True)
        print("      fix the path, or mark it as (待建).", flush=True)
        ok = False

    if ok:
        print(f"[ok] {rel}: spec.md + log.md, {len(rows)} file row(s)", flush=True)
    return ok


def check_progress() -> bool:
    path = ROOT / "PROGRESS.md"
    if not path.is_file():
        print("[FAIL] PROGRESS.md not found", flush=True)
        return False
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    if len(lines) > PROGRESS_MAX_LINES:
        print(f"[FAIL] PROGRESS.md is {len(lines)} lines (limit {PROGRESS_MAX_LINES})", flush=True)
        print("      it records state, not history; past work belongs to git log.", flush=True)
        return False
    print(f"[ok] PROGRESS.md {len(lines)}/{PROGRESS_MAX_LINES} lines", flush=True)
    return True


def check_troubleshooting() -> bool:
    path = ROOT / "TROUBLESHOOTING.md"
    if not path.is_file():
        print("[FAIL] TROUBLESHOOTING.md not found", flush=True)
        return False
    sections = parse_sections(path.read_text(encoding="utf-8-sig"))
    bad = [title for title, body in sections if "**原因**" not in body or "**解决**" not in body]
    if bad:
        print(f"[FAIL] {len(bad)} TROUBLESHOOTING section(s) lack **原因** or **解决**:", flush=True)
        for title in bad[:5]:
            print(f"  - {title}", flush=True)
        return False
    print(f"[ok] TROUBLESHOOTING.md {len(sections)} section(s) well formed", flush=True)
    return True


def check_spec() -> bool:
    print("\n=== guard: spec ===", flush=True)
    ok = True
    try:
        task_dir = current_task_dir()
    except RuntimeError as exc:
        print(f"[FAIL] {exc}", flush=True)
        return False

    if task_dir is None:
        print("[skip] specs/CURRENT points to no task card", flush=True)
    else:
        ok = check_task_card(task_dir) and ok

    ok = check_progress() and ok
    ok = check_troubleshooting() and ok
    return ok


def check_scope(base: str | None) -> bool:
    print("\n=== guard: scope ===", flush=True)
    try:
        task_dir = current_task_dir()
    except RuntimeError as exc:
        print(f"[FAIL] {exc}", flush=True)
        return False
    if task_dir is None:
        print("[skip] specs/CURRENT points to no task card; scope check skipped", flush=True)
        return True

    spec_file = task_dir / "spec.md"
    rel_task = task_dir.relative_to(ROOT).as_posix()
    if not spec_file.is_file():
        print(f"[FAIL] {rel_task}/spec.md not found", flush=True)
        return False

    patterns = parse_scope(spec_file.read_text(encoding="utf-8"))
    if not patterns:
        print(f"[FAIL] {rel_task}/spec.md has no scope block (or it is empty)", flush=True)
        return False

    allowed = [glob_to_regex(p) for p in (*ALWAYS_ALLOWED, *patterns)]
    print(f"task card: {rel_task} ({len(patterns)} path rules)", flush=True)

    try:
        changed = changed_paths(base)
    except RuntimeError as exc:
        print(f"[FAIL] {exc}", flush=True)
        return False

    outside = [p for p in changed if not any(r.match(p) for r in allowed)]
    if outside:
        print(f"[FAIL] {len(outside)} changed file(s) outside the task card scope:", flush=True)
        for path in outside:
            print(f"  - {path}", flush=True)
        print(f"hint: revert them, or add the path to {rel_task}/spec.md scope block", flush=True)
        print("      and note why in PROGRESS.md.", flush=True)
        return False

    print(f"[ok] {len(changed)} changed file(s), all within scope", flush=True)
    return True


def style_fragments(rel: str, text: str) -> list[tuple[int, str]]:
    """Return (start_line, css_text) for a .css file or each Vue style block."""
    if rel.endswith(".css"):
        return [(1, text)]
    found: list[tuple[int, str]] = []
    for match in _STYLE_BLOCK.finditer(text):
        start = text.count("\n", 0, match.start(1)) + 1
        found.append((start, match.group(1)))
    return found


def style_hits(rel: str, text: str) -> list[str]:
    """Flag non-zero px and hex colors outside tokens.css."""
    hits: list[str] = []
    for start, fragment in style_fragments(rel, text):
        for offset, line in enumerate(fragment.splitlines()):
            lineno = start + offset
            for match in _PX_LITERAL.finditer(line):
                if float(match.group(0)[:-2]) != 0:
                    hits.append(f"{rel}:{lineno}  px literal  |  {match.group(0)}")
            for match in _HEX_LITERAL.finditer(line):
                hits.append(f"{rel}:{lineno}  hex literal  |  {match.group(0)}")
    return hits


def check_forbidden() -> bool:
    print("\n=== guard: forbidden ===", flush=True)
    rules = [(glob_to_regex(g), re.compile(p), label) for g, p, label in BANNED]
    hits: list[str] = []

    for rel_root in SCAN_ROOTS:
        root = ROOT / rel_root
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*")):
            if not path.is_file() or path.suffix not in SCAN_SUFFIXES:
                continue
            rel = path.relative_to(ROOT).as_posix()
            applicable = [item for item in rules if item[0].match(rel)]
            is_style = path.suffix in STYLE_SUFFIXES
            if not applicable and not is_style:
                continue
            text = path.read_text(encoding="utf-8-sig", errors="replace")
            if is_style and rel != STYLE_TOKENS:
                hits.extend(style_hits(rel, text))
            for lineno, line in enumerate(text.splitlines(), start=1):
                for _, pattern, label in applicable:
                    if pattern.search(line):
                        hits.append(f"{rel}:{lineno}  {label}  |  {line.strip()[:90]}")

    if hits:
        print(f"[FAIL] {len(hits)} banned pattern hit(s):", flush=True)
        for hit in hits:
            print(f"  - {hit}", flush=True)
        print("\nhint: zero-exception rule -> fix the code, do not add an escape hatch.", flush=True)
        return False

    print("[ok] no banned patterns in source", flush=True)
    return True


def main(argv: list[str]) -> int:
    use_utf8_stdout()
    known = {"all", "spec", "scope", "forbidden"}
    command = argv[0] if argv and not argv[0].startswith("-") else "all"
    if command not in known:
        print(f"unknown command: {command} (use: {', '.join(sorted(known))})", flush=True)
        return 2

    base: str | None = None
    if "--base" in argv:
        idx = argv.index("--base")
        if idx + 1 >= len(argv):
            print("--base requires a git ref", flush=True)
            return 2
        base = argv[idx + 1]

    ok = True
    if command in {"all", "spec"}:
        ok = check_spec() and ok
    if command in {"all", "scope"}:
        ok = check_scope(base) and ok
    if command in {"all", "forbidden"}:
        ok = check_forbidden() and ok

    print("\n[guard] PASS" if ok else "\n[guard] FAIL", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
