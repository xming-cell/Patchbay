# 019 — /tool-config 工具配置只读页

> 开卡日期：2026-12-09 ｜ 文件地图：`log.md`

## 背景与目标
1. 用户现在只能去文件系统里翻 `~/.claude/settings.json`、`~/.claude.json`、项目 `.claude/settings.json`，以及 CC Switch 的 SQLite 库；出了问题无法在应用里确认"实际读到的是哪一份、里面是什么"。
2. 本卡给出只读的 `/tool-config`：顶部按工具切换（当前只有 Claude Code），四类来源固定顺序一行一个，行内展开看 JSON，缺失给空态，CC Switch 只给路径 + provider 数量。
3. 为后续加 Codex 留出"加一个 adapter + 一个 tab"的注册位；本卡不实现 Codex。

## 验收标准（DoD）
- [x] T1 `uv run python scripts/check.py` 退出码 0，输出贴进文末「验收记录」
- [x] T2 `GET /api/tool-config` 需要本地 token（无 token 401）；返回 `tools` 数组，每个工具带 `id`/`name`/`sources`；当前注册表里只有 `claude-code`
- [x] T3 每个工具的 `sources` 固定四行、顺序固定：本机 `~/.claude/settings.json` → 本机 `~/.claude.json` → 项目 `<cwd>/.claude/settings.json` → CC Switch DB；每行带 `kind`/`file_name`/`path`/`display_path`/`state`
- [x] T4 文件来源：存在且是合法 JSON → `state=parsed` + `content` + `fields_count`（顶层键数）；不存在 → `state=missing`、`content=null`、无 error 文案（空态，不是错误）；JSON 非法 / 非文件 / 无权限 → `state=error` + `error` 原文
- [x] T5 项目行的 cwd 由后端解析：优先当前打开的对话会话（取最后打开的 OPEN 会话）→ 否则最近一条未归档历史会话 → 都没有则 `cwd=null`、`cwd_source="none"`、该行 `state=missing` 并给说明文案；响应里的 `cwd_source` 为 `current`/`recent`/`none`
- [x] T6 CC Switch 行：只读连接 `~/.cc-switch/cc-switch.db`（`PATCHBAY_CC_SWITCH_DB` 可覆盖），`readonly=true`，`fields_count=null`，`note` 形如 `N 个 Claude provider`，`content=null`（不摊 schema）；库缺失 → `state=missing`，库存在但表不可读 → 该行 `state=error`，不影响其它行
- [x] T7 脱敏：键名命中 `token|secret|password|passwd|api[_-]?key|auth[_-]?token|access[_-]?key|private[_-]?key|credential|machineid|userid`（忽略大小写）的值在 `content` 中替换为 `••••` 且 `masked=true`；未命中不改写、`masked=false`；`raw_content` 仅在 `masked=true` 时给出未脱敏版本
- [x] T8 大文件：文件 > 8 MiB 不解析，该行 `state=error` 且 error 含实际字节数；解析结果序列化 > 256 KiB 时按顶层键从大到小替换成 `<已省略 N 字节>`，`truncated=true`，`content` 仍是可渲染的 JSON
- [x] T9 页面 `/tool-config`：页头（标题 + 只读徽标 + 上次刷新时间 + 刷新按钮）、工具切换条（单工具时也显示）、四行表格（来源 badge + 文件名、路径 mono 截断 + 复制、状态 badge、展开 chevron）；行高用 `--row-h`
- [x] T10 展开行为：详情行插在该行下方，含完整路径 + 复制 + 解析字段数 + JsonViewer（`--code-max-h` 内滚动，长内容可展开/收起）；可同时展开多行；折叠只收本行；点"显示原文"看到未脱敏 JSON 且切走后不保留
- [x] T11 空态与失败：没有可读来源时给「这个工具还没有可读的配置来源」；单行失败只有该行 danger、展开看错误原文；全部失败给页级 banner + 重试；首屏 4 行骨架
- [x] T12 页面无写入按钮（全页无 input/textarea/保存类按钮），tokens.css 只增变量不改旧值

## 实现要点（实现期照抄这一节，不用回读 DoD）

后端
- `backend/src/app/schemas/tool_config.py`：
  - `ToolConfigSourceKind(StrEnum)`: `MACHINE="machine"` / `PROJECT="project"` / `CCSWITCH="ccswitch"`
  - `ToolConfigSourceState(StrEnum)`: `PARSED="parsed"` / `MISSING="missing"` / `ERROR="error"`
  - `ToolConfigSource`: `id: str`, `kind`, `file_name: str`, `path: str`, `display_path: str`, `state`, `readonly: bool = False`, `fields_count: int | None = None`, `content: JsonValue | None = None`, `raw_content: JsonValue | None = None`, `masked: bool = False`, `truncated: bool = False`, `size_bytes: int | None = None`, `error: str | None = None`, `note: str | None = None`
  - `ToolConfigTool`: `id`, `name`, `sources: list[ToolConfigSource]`
  - `ToolConfigSnapshot`: `generated_at: datetime`（`datetime.now(UTC)`）, `cwd: str | None`, `cwd_source: Literal["current", "recent", "none"]`, `tools: list[ToolConfigTool]`
  - `JsonValue` 用 `from pydantic import JsonValue`（2.14.4 已验证可用）
- `backend/src/app/repositories/tool_config_probe.py`（不 import services）：
  - `@dataclass(frozen=True) class JsonSourceRead: state: str; content: object; error: str | None; size_bytes: int | None`
  - `read_json_file(path: Path) -> JsonSourceRead`：不存在 → missing；不是文件 → error `"不是文件"`；`size > MAX_FILE_BYTES (8 MiB)` → error `f"文件 {size} 字节，超过 8 MiB 读取上限"`；`OSError` → error 原文；`json.loads` 失败 → error 原文（含行号）
  - `count_providers(db_path: Path, app_type: str = "claude") -> int`：`sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True, timeout=5)`，`SELECT count(*) FROM providers WHERE app_type = ?`；缺失 → `FileNotFoundError`；坏库/缺表 → `sqlite3.Error` 透出（服务层转成行错误）
- `backend/src/app/services/tool_config.py`：
  - `@runtime_checkable protocol ToolConfigAdapter`: `tool_id: str`, `tool_name: str`, `def sources(self, cwd: Path | None) -> list[ToolConfigSource]`
  - `class ClaudeCodeAdapter`：`__init__(self, *, home: Path | None = None)`（默认 `Path.home()`）；`sources()` 固定四行，id 为 `machine-settings`/`machine-config`/`project-settings`/`cc-switch`
  - `_display_path(path, home) -> str`：路径在 home 下时把前缀换成 `~`（`~/.claude/settings.json`），否则原样
  - `_mask(value) -> tuple[JsonValue, bool]`：递归；键名命中 `_SENSITIVE_KEY` 正则 → 值整体替换 `"••••"`，标记 masked
  - `_trim(content, budget: int) -> tuple[JsonValue, bool]`：顶层为 dict 时按 `len(json.dumps(v))` 从大到小替换为 `f"<已省略 {n} 字节>"` 直到总量 ≤ `MAX_PREVIEW_BYTES (256 * 1024)`
  - `fields_count`：`len(content)`（dict/list），否则 None
  - `class ToolConfigService`: `__init__(self, *, chat=None, history=None, adapters: Sequence[ToolConfigAdapter] | None = None)`；`async def snapshot(self) -> ToolConfigSnapshot`：先 `await self._resolve_cwd()`，再 `await asyncio.to_thread(self._collect, cwd, source)`
  - `_resolve_cwd() -> tuple[Path | None, Literal["current","recent","none"]]`：`chat.list_sessions()` 里最后一个 `state == "open"` 的 cwd → `await history.list(archived=False, limit=1, offset=0)` 的 `items[0].cwd`（`AppError` 吞掉）→ none
  - CC Switch DB 路径：`from app.services.cc_switch import resolve_cc_switch_db`
- `backend/src/app/api/tool_config.py`：`router = APIRouter(prefix="/api/tool-config", tags=["tool-config"], dependencies=[Depends(require_local_token)])`；`def get_tool_config_service(request: Request) -> ToolConfigService`（从 `request.app.state.chat_service`/`history_service` 构造）；`@router.get("", response_model=ToolConfigSnapshot)` → `await service.snapshot()`
- `backend/src/app/main.py`：`from app.api import tool_config as tool_config_api` + 在 include 列表末尾 `app.include_router(tool_config_api.router)`

前端
- `frontend/src/api/toolConfig.ts`：`ToolConfigSourceKind`/`ToolConfigSourceState`/`ToolConfigSource`/`ToolConfigTool`/`ToolConfigSnapshot` 类型 + `fetchToolConfig(): Promise<ToolConfigSnapshot>`，照 `api/packages.ts` 的 token 与 `ApiError` 处理
- `frontend/src/components/ui/JsonViewer.vue`：props `content: JsonValue`（显式类型）、`maxLines?=20`；`JSON.stringify(content, null, 2)`；超过 `maxLines` 默认只显示 `--code-max-h` 内滚动 + 「展开全部 / 收起」；右上角「复制」用 `navigator.clipboard.writeText`
- `frontend/src/components/toolconfig/ToolConfigTable.vue`：props `sources: ToolConfigSource[]`；`<tbody>` 里源行 + `v-if` 详情行（`colspan`），展开状态用 `Set<string>`；badge 文案 `本机`/`项目`/`CC Switch`、`已解析`/`缺失`/`读取失败`；`expandedRaw` 记录"显示原文"的行
- `frontend/src/views/ToolConfigView.vue`：页头（`只读` 徽标 + `generated_at` 本地时间 + 刷新按钮 + tooltip 说明"页面只读，不会改写这些文件"）、工具切换（`role="tablist"`，当前 `aria-selected`）、`role="status"` 骨架 4 行、错误 banner `role="alert"` + 重试、空态、`ToolConfigTable`
- `frontend/src/router/index.ts:44-48`：`component: () => import('../views/ToolConfigView.vue')`，去掉 `ComingSoonView` 的 `props`（若 ComingSoonView 不再被引用则一并删 import）
- `frontend/src/styles/tokens.css`：只追加 `--row-h: 36px`、`--row-h-lg: 44px`、`--code-max-h: 240px`、`--ok-bg`、`--warn-bg`、`--danger-bg`、`--dur-fast`、`--dur-base`；已有同名变量则跳过

## 范围

```scope
backend/src/app/schemas/tool_config.py
backend/src/app/repositories/tool_config_probe.py
backend/src/app/services/tool_config.py
backend/src/app/api/tool_config.py
backend/src/app/main.py
backend/tests/test_tool_config_probe.py
backend/tests/test_tool_config_api.py
frontend/src/api/toolConfig.ts
frontend/src/components/ui/JsonViewer.vue
frontend/src/components/toolconfig/ToolConfigTable.vue
frontend/src/views/ToolConfigView.vue
frontend/src/__tests__/ToolConfigView.spec.ts
frontend/src/router/index.ts
frontend/src/styles/tokens.css
specs/CURRENT
specs/019-tool-config/spec.md
specs/019-tool-config/log.md
PROGRESS.md
docs/plan/file-map.md
```

## 边界用例（实现时必须想到）
1. 四个来源全缺失（新机器）：四行都是 `missing`、无 error、页面不报错、展开给说明而不是空 JsonViewer。
2. `~/.claude/settings.json` 写坏（只写一半的 `{`）：该行 `error` 带 JSONDecodeError 原文，其它三行不受影响；页面只有该行 danger。
3. `~/.claude.json` 恰好是顶层数组或标量：`fields_count` 取 list 长度或 null，`content` 照常渲染，不崩。
4. 文件 9 MiB：`state=error`、error 含 `9437184`；文件 300 KiB：`parsed` + `truncated=true`，`content` 里出现 `<已省略` 字样。
5. CC Switch 库存在但 `providers` 表没有：该行 `error`，其余行不受影响；库文件存在但 0 行 → `parsed` + `0 个 Claude provider`。
6. 无会话、无历史：`cwd=null`、`cwd_source="none"`、项目行 `missing` 且 note 说明"没有可用的工作目录"。
7. 两个会话同时打开：取最后打开的那个（列表末尾）的 cwd；会话关闭后回落到历史最近一条。
8. 重复刷新：幂等，`generated_at` 变化而 `sources` 顺序与 id 不变。
9. Windows 路径：`display_path` 用 `~` 缩写（`~\\.claude\\settings.json`），`path` 仍是绝对路径供复制。
10. 空 JSON 对象 `{}`：`parsed`、`fields_count=0`、`content={}`，页面显示 `{}` 而不是空态。

## 不做（明确划界）
- 不写任何配置文件（本页只读，无 input / 保存按钮 / PATCH 路由）。
- 不做 Codex adapter 与第二个 tab，只留注册位。
- 不把 CC Switch 的 `settings_config` 摊开渲染，只给 provider 数量。
- 不引入 Pinia / 新 UI 依赖；PageHeader / DataTable / SegmentedTabs 归 016/021，本卡手写。
- 不做脱敏白名单配置、不做"复制整段 JSON 时自动还原"这类增强。

## 验收记录

命令：`uv run python scripts/check.py`

CI follow-up：Windows job 上 `test_machine_file_is_parsed_and_masked` 原先把 `display_path` 写死为 POSIX `/`，与边界用例 9 的 Windows 原生 `\\` 约定冲突。将期望值改为按当前平台构造路径；这是修正跨平台测试期望，不是放宽实现行为。

```text

=== guard spec ===

=== guard: spec ===
[ok] specs/019-tool-config: spec.md + log.md, 19 file row(s)
[ok] PROGRESS.md 16/30 lines
[ok] TROUBLESHOOTING.md 17 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/019-tool-config (19 path rules)
[ok] 19 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 508 row(s) from 25 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
94 files already formatted

=== backend types ===
Success: no issues found in 55 source files

=== backend types (win32) ===
Success: no issues found in 55 source files

=== backend tests ===
........................................................................ [ 17%]
........................................................................ [ 35%]
................................s....................................... [ 53%]
........................................................................ [ 71%]
........................................................................ [ 89%]
.........................................                                [100%]
400 passed, 1 skipped in 23.62s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
Found 0 warnings and 0 errors.
Finished in 67ms on 96 files with 144 rules using 16 threads.
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend

 ✓ src/__tests__/WorkspacePicker.spec.ts (1 test) 433ms
     ✓ browses from the home directory and chooses a folder  409ms
 ✓ src/__tests__/StyleGuideView.spec.ts (1 test) 383ms
     ✓ documents tokens, controls, and status dots  376ms
 ✓ src/__tests__/FilePicker.spec.ts (2 tests) 618ms
     ✓ lists directories and files and emits the path relative to the workspace root  351ms
 ✓ src/__tests__/NavRail.spec.ts (3 tests) 1011ms
     ✓ starts collapsed, expands, and exposes navigation links  520ms
 ✓ src/__tests__/OnboardingWizard.spec.ts (5 tests) 1712ms
     ✓ creates a default profile from the manual form and refuses invalid input  594ms
     ✓ imports CC Switch candidates, makes one default and asks for the missing credential  366ms
     ✓ shows doctor results without gating the finish action  372ms
     ✓ keeps manual creation available when CC Switch has no candidates  314ms
 ✓ src/__tests__/ConfigView.spec.ts (7 tests) 1773ms
     ✓ creates a profile, sends the token once and never renders it  498ms
 ✓ src/__tests__/ConfigDrawer.spec.ts (2 tests) 782ms
     ✓ renders the config view inside a config-sized dialog  421ms
     ✓ emits close from the dialog close button  328ms
 ✓ src/__tests__/PackagesView.spec.ts (5 tests) 1535ms
     ✓ shows the five ecosystems, manager statuses and read-only package rows  553ms
 ✓ src/__tests__/ComposerBar.spec.ts (4 tests) 1768ms
     ✓ opens the file picker and inserts the picked path at the caret  1222ms
 ✓ src/__tests__/ToolConfigView.spec.ts (9 tests) 2028ms
     ✓ renders a read-only page with the four fixed sources in order  524ms
     ✓ expands several rows inline and collapses only the clicked one  316ms
     ✓ masks sensitive values by default and reveals the raw content on demand  333ms
 ✓ src/__tests__/EnvView.spec.ts (13 tests) 2152ms
     ✓ loads both scopes with the user scope active and hides secret plaintext  477ms
 ✓ src/__tests__/HistoryView.spec.ts (3 tests) 1140ms
     ✓ renders the selected conversation as a read-only replay  372ms
     ✓ continues a conversation and navigates back to the chat  489ms
 ✓ src/__tests__/App.spec.ts (2 tests) 813ms
     ✓ renders the AI workspace at /ai  784ms
 ✓ src/__tests__/PortsView.spec.ts (18 tests) 2880ms
     ✓ shows a skeleton first, then the six-column table with IPv6 in brackets  443ms
     ✓ routes a self row to the quit dialog and posts shutdown  400ms
 ✓ src/__tests__/AiView.spec.ts (7 tests) 2569ms
     ✓ shows the first-run wizard and disables the composer when unconfigured  549ms
     ✓ keeps the topbar inside the chat column  511ms
     ✓ hides the wizard for this session when skipped, without persisting a flag  381ms
     ✓ restores a resumed conversation and shows the original profile snapshot  482ms
 ✓ src/__tests__/Timeline.spec.ts (6 tests) 28ms
 ✓ src/__tests__/ChatStream.spec.ts (3 tests) 82ms
 ✓ src/__tests__/TokenBootstrap.spec.ts (5 tests) 103ms
 ✓ src/__tests__/HistoryStore.spec.ts (4 tests) 61ms
 ✓ src/__tests__/ToolLogo.spec.ts (1 test) 132ms
 ✓ src/__tests__/ChatStore.spec.ts (10 tests) 222ms
 ✓ src/__tests__/TokenGate.spec.ts (3 tests) 191ms
 ✓ src/__tests__/MarkdownBody.spec.ts (1 test) 196ms
 ✓ src/__tests__/SettingsDrawer.spec.ts (2 tests) 102ms

 Test Files  24 passed (24)
      Tests  117 passed (117)
   Start at  16:56:44
   Duration  17.99s (transform 44.80s, setup 3.85s, import 80.20s, tests 22.72s, environment 108.35s)


All checks passed.
```

CI follow-up 验收（`uv run python scripts/check.py`）：

```text
=== guard spec ===

=== guard: spec ===
[ok] specs/019-tool-config: spec.md + log.md, 19 file row(s)
[ok] PROGRESS.md 16/30 lines
[ok] TROUBLESHOOTING.md 17 section(s) well formed

[guard] PASS

=== guard scope ===

=== guard: scope ===
task card: specs/019-tool-config (19 path rules)
[ok] 4 changed file(s), all within scope

[guard] PASS

=== guard forbidden ===

=== guard: forbidden ===
[ok] no banned patterns in source

[guard] PASS

=== file map ===
[ok] docs/plan/file-map.md: 508 row(s) from 25 card(s)

=== backend lint ===
All checks passed!

=== backend format ===
94 files already formatted

=== backend types ===
Success: no issues found in 55 source files

=== backend types (win32) ===
Success: no issues found in 55 source files

=== backend tests ===
........................................................................ [ 17%]
........................................................................ [ 35%]
................................s....................................... [ 53%]
........................................................................ [ 71%]
........................................................................ [ 89%]
.........................................                                [100%]
400 passed, 1 skipped in 27.14s

=== frontend types ===
$ vue-tsc --build

=== frontend lint ===
$ run-s "lint:*"
$ oxlint . --fix
$ eslint . --fix --cache

=== frontend tests ===
$ vitest --run

 RUN  v4.1.12 /home/dev/projects/project4/frontend


 Test Files  24 passed (24)
      Tests  117 passed (117)
   Start at  17:59:01
   Duration  37.81s (transform 73.29s, setup 5.14s, import 120.24s, tests 53.70s, environment 290.57s)

All checks passed.
```
