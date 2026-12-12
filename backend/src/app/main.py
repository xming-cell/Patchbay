"""Patchbay local API application.

The process binds only to localhost and is protected by a per-run bearer token
written to runtime.json (ADR-021). The health route stays unauthenticated so the
web shell can poll it before it has read the token.
"""

import asyncio
import os
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import static as static_site
from app.api import chat as chat_api
from app.api import doctor as doctor_api
from app.api import env as env_api
from app.api import history as history_api
from app.api import packages as packages_api
from app.api import ports as ports_api
from app.api import profiles as profiles_api
from app.api import system as system_api
from app.api import tool_config as tool_config_api
from app.api import workspaces as workspaces_api
from app.api.health import router as health_router
from app.core.config import settings
from app.core.dev_exit import DEV_ENV, request_process_group_interrupt
from app.core.errors import install_error_handlers
from app.core.local_auth import (
    clear_runtime,
    new_runtime_info,
    read_runtime,
    write_runtime,
)
from app.core.paths import resolve_app_paths
from app.core.platform_support import ensure_supported_platform
from app.core.version import __version__
from app.repositories.package_probe import WslPackageProbe
from app.services.chat import ChatService
from app.services.history import HistoryService
from app.services.packages import PackagesService
from app.services.registry import RegistryService
from app.services.resolver import ResolverService
from app.services.workspace_browser import WorkspaceBrowser

DEFAULT_PORT = 17420
DEV_EXIT_GRACE_SECONDS = 0.2


def _runtime_port() -> int:
    raw = os.environ.get("PATCHBAY_PORT", "")
    try:
        port = int(raw)
    except ValueError:
        return DEFAULT_PORT
    if 0 < port < 65536:
        return port
    return DEFAULT_PORT


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    ensure_supported_platform()
    paths = resolve_app_paths()
    paths.ensure()
    port = getattr(_app.state, "default_port", None) or _runtime_port()
    info = new_runtime_info(port=port)
    write_runtime(paths, info)
    _app.state.runtime_info = info
    _app.state.shutdown_event = asyncio.Event()
    dev_exit_task = _start_dev_exit_watcher(_app)
    history = HistoryService(paths.history_db_file)
    chat = ChatService(
        paths,
        RegistryService(paths),
        ResolverService(paths),
        history=history,
    )
    _app.state.history_service = history
    _app.state.chat_service = chat
    _app.state.workspace_browser = WorkspaceBrowser()
    wsl_packages = WslPackageProbe() if sys.platform == "win32" else None
    packages = PackagesService(wsl=wsl_packages)
    _app.state.packages_service = packages
    chat.start_reaper()
    try:
        yield
    finally:
        if dev_exit_task is not None:
            dev_exit_task.cancel()
            with suppress(asyncio.CancelledError):
                await dev_exit_task
        await chat.close_all()
        packages.close()
        current = read_runtime(paths)
        if current is not None and current.pid == info.pid and current.token == info.token:
            clear_runtime(paths)


def _start_dev_exit_watcher(app: FastAPI) -> asyncio.Task[None] | None:
    """Only a dev server needs this: the packaged launcher waits on the event itself."""
    if os.environ.get(DEV_ENV) != "1":
        return None
    return asyncio.create_task(_watch_dev_exit(app))


async def _watch_dev_exit(app: FastAPI) -> None:
    """Let the shutdown HTTP response leave, then wake the reloader parent (D2-18)."""
    await app.state.shutdown_event.wait()
    await asyncio.sleep(DEV_EXIT_GRACE_SECONDS)
    request_process_group_interrupt()


def create_app(port: int | None = None) -> FastAPI:
    app = FastAPI(title=settings.app_name, version=__version__, lifespan=lifespan)
    if port is not None:
        app.state.default_port = port
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )
    install_error_handlers(app)
    app.include_router(health_router)
    app.include_router(profiles_api.router)
    app.include_router(chat_api.router)
    app.include_router(history_api.router)
    app.include_router(workspaces_api.router)
    app.include_router(doctor_api.router)
    app.include_router(env_api.router)
    app.include_router(packages_api.router)
    app.include_router(ports_api.router)
    app.include_router(system_api.router)
    app.include_router(tool_config_api.router)
    # The SPA catch-all must stay last: it must never shadow an API route.
    static_site.install_spa(app, static_site.resolve_dist_dir())
    return app


app = create_app()
