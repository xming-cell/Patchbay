"""Leave a development server the same way a packaged app leaves (017d, D2-18).

The packaged launcher consumes `app.state.shutdown_event` itself. Under
`uvicorn --reload` the listening socket lives in the reloader parent, so asking
only the server child to stop leaves the port held. Sending one interrupt to the
whole process group reaches both; it is the same thing as pressing Ctrl+C in the
terminal that started it (the accepted trade-off, m00124 Q1).
"""

from __future__ import annotations

import os
import signal
from collections.abc import Callable

DEV_ENV = "PATCHBAY_DEV"


def is_dev_server() -> bool:
    return os.environ.get(DEV_ENV) == "1"


def request_process_group_interrupt(
    *,
    platform: str | None = None,
    killer: Callable[[int, int], None] | None = None,
) -> None:
    """Interrupt every process in this group (pid 0), on POSIX and on Windows."""
    plat = os.name if platform is None else platform
    send = os.kill if killer is None else killer
    if plat == "nt":
        ctrl_c = getattr(signal, "CTRL_C_EVENT", None)
        if ctrl_c is None:
            return
        send(0, ctrl_c)
    else:
        send(0, signal.SIGINT)
