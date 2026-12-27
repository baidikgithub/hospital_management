"""Every error leaves the API as {"error": {"code", "message"}}."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException

from ..shared.errors import AppError

log = logging.getLogger("uvicorn.error")


def _body(code: str, message: str) -> dict:
    return {"error": {"code": code, "message": message}}


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error(_request: Request, exc: AppError):
        return JSONResponse(_body(exc.code, exc.message), status_code=exc.status)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        """Raised by the framework itself, for an unknown address or a wrong method."""
        log.warning("%s %s -> %s", request.method, request.url.path, exc.status_code)
        code = {404: "not_found", 405: "method_not_allowed"}.get(exc.status_code, "http_error")
        message = "No such endpoint." if exc.status_code == 404 else str(exc.detail)
        return JSONResponse(_body(code, message), status_code=exc.status_code, headers=exc.headers)

    @app.exception_handler(Exception)
    async def server_error(_request: Request, _exc: Exception):
        # The exception is raised again after this reply, so the log gets the full traceback.
        return JSONResponse(
            _body("server_error", "The server had a problem. Try again in a moment."), status_code=500
        )

    @app.exception_handler(IntegrityError)
    async def integrity_error(_request: Request, _exc: IntegrityError):
        # Two requests raced past the friendly checks and a unique index stopped one.
        return JSONResponse(
            _body("conflict", "Someone else changed this at the same moment. Try again."),
            status_code=409,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, exc: RequestValidationError):
        first = exc.errors()[0]
        field = ".".join(str(part) for part in first["loc"][1:])
        message = first["msg"].removeprefix("Value error, ")
        return JSONResponse(
            _body("validation_error", f"{field}: {message}" if field else message),
            status_code=422,
        )
