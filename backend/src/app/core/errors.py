"""Application errors and the HTTP envelope that carries them.

Every expected failure crosses the API boundary as `{"code": ..., "message": ...}`
(rules/backend.md). Handlers live here so routers and services never build raw
JSON error payloads themselves.
"""

import logging
from typing import NoReturn

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class AppError(Exception):
    """A failure that is expected by design and safe to show to the user."""

    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def error_body(code: str, message: str) -> dict[str, str]:
    """Canonical error payload shared by every endpoint."""
    return {"code": code, "message": message}


async def app_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, AppError):
        raise exc
    return JSONResponse(status_code=exc.status_code, content=error_body(exc.code, exc.message))


def _first_error_message(exc: RequestValidationError) -> str:
    errors = exc.errors()
    if not errors:
        return "请求参数不合法"
    first = errors[0]
    location = ".".join(str(part) for part in first.get("loc", ()) if part != "body")
    message = str(first.get("msg", "请求参数不合法"))
    return f"{location}: {message}" if location else message


async def validation_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):
        raise exc
    return JSONResponse(
        status_code=422,
        content=error_body("validation_error", _first_error_message(exc)),
    )


async def unexpected_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled application error", exc_info=exc)
    return JSONResponse(
        status_code=500,
        content=error_body("internal_error", "服务器内部错误,请查看后端日志"),
    )


def install_error_handlers(app: FastAPI) -> None:
    """Register the {code, message} envelope on a freshly created app."""
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(Exception, unexpected_error_handler)


def raise_error(code: str, message: str, status_code: int = 400) -> NoReturn:
    """Small helper for code paths that must raise inside an expression."""
    raise AppError(code, message, status_code)
