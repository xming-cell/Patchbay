"""开发启动器: 让 Windows 上的热重载也跑得动子进程.

uvicorn 在 Windows 上只要开 `--reload` 或 `--workers>1` 就返回
`asyncio.SelectorEventLoop` (`uvicorn/loops/asyncio.py`), 而 Windows 的 Selector
循环不支持子进程: `anyio.open_process` 抛一个消息为空的 `NotImplementedError`,
Claude SDK 把它包成 `Failed to start Claude Code: `, chat 因此打不开 (013).

这里显式交给 uvicorn 一个 Proactor 工厂, 于是热重载与 chat 可以共存:

    cd backend; uv run python -m app.dev
"""

from __future__ import annotations

import asyncio
import os
import sys
from typing import cast

import uvicorn

from app.core.dev_exit import DEV_ENV

DEFAULT_DEV_PORT = 8000


def proactor_loop_factory() -> asyncio.AbstractEventLoop:
    """uvicorn 的 `--loop` 工厂: Windows 上必须是 Proactor 事件循环."""
    proactor = getattr(asyncio, "ProactorEventLoop", None)
    if sys.platform == "win32" and proactor is not None:
        return cast(asyncio.AbstractEventLoop, proactor())
    return asyncio.new_event_loop()


def _dev_port() -> int:
    raw = os.environ.get("PATCHBAY_PORT", "")
    try:
        port = int(raw)
    except ValueError:
        return DEFAULT_DEV_PORT
    if 0 < port < 65536:
        return port
    return DEFAULT_DEV_PORT


def main() -> None:
    """Start the API with reload, on a loop that can spawn the Claude CLI."""
    port = _dev_port()
    # app.main 的 lifespan 用 PATCHBAY_PORT 写 runtime.json; 不设就会写 17420,
    # 前端和 launcher 因此拿到一个没人监听的端口 (017c T4).
    os.environ["PATCHBAY_PORT"] = str(port)
    # main.py 的 lifespan 据此在收到 shutdown 后叫醒 reload 父进程 (017d T6).
    os.environ[DEV_ENV] = "1"
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=port,
        reload=True,
        loop="app.dev:proactor_loop_factory",
    )


if __name__ == "__main__":
    main()
