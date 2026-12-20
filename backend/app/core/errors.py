"""Typed application errors and the single JSON error envelope the API returns."""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class AppError(Exception):
    code = "INTERNAL_ERROR"
    status_code = 500

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class NotFoundError(AppError):
    code = "NOT_FOUND"
    status_code = 404


class DatabaseUnavailableError(AppError):
    code = "DATABASE_UNAVAILABLE"
    status_code = 503


class LlmOutputInvalidError(AppError):
    code = "LLM_OUTPUT_INVALID"
    status_code = 502


class LlmProviderError(AppError):
    code = "LLM_PROVIDER_ERROR"
    status_code = 502


class SqlValidationError(AppError):
    code = "SQL_INVALID"
    status_code = 400


class QueryTimeoutError(AppError):
    code = "QUERY_TIMEOUT"
    status_code = 408


class QueryExecutionError(AppError):
    code = "QUERY_FAILED"
    status_code = 400


def _envelope(code: str, message: str, details: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"error": {"code": code, "message": message, "details": details or {}}}


async def _app_error_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)
    return JSONResponse(_envelope(exc.code, exc.message, exc.details), status_code=exc.status_code)


async def _validation_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    errors = [{"loc": list(e["loc"]), "msg": e["msg"]} for e in exc.errors()]
    return JSONResponse(
        _envelope("VALIDATION_ERROR", "Invalid request", {"errors": errors}), status_code=422
    )


async def _unhandled_handler(_: Request, exc: Exception) -> JSONResponse:
    # Log the full exception server-side; never leak internals (e.g. connection strings).
    logger.exception("Unhandled error", exc_info=exc)
    return JSONResponse(
        _envelope("INTERNAL_ERROR", "An unexpected error occurred"), status_code=500
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _app_error_handler)
    app.add_exception_handler(RequestValidationError, _validation_handler)
    app.add_exception_handler(Exception, _unhandled_handler)
