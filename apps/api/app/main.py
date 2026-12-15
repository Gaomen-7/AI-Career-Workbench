"""Application factory: middleware, unified error handling, routers.

P0 scope only: no business routes, no agent orchestration.
"""

import logging
from collections.abc import Awaitable, Callable
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import Engine
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.health import router as health_router
from app.core.config import Settings, get_settings
from app.core.db import build_engine
from app.core.errors import AppError

logger = logging.getLogger("acw.api")


def _error_response(status_code: int, code: str, message: str, request: Request) -> JSONResponse:
    request_id = getattr(request.state, "request_id", "")
    return JSONResponse(
        status_code=status_code,
        content={"code": code, "message": message, "request_id": request_id},
    )


def create_app(settings: Settings | None = None, engine: Engine | None = None) -> FastAPI:
    resolved = settings if settings is not None else get_settings()
    app = FastAPI(title="AI Career Workbench API", version="0.0.1")
    app.state.settings = resolved
    app.state.engine = (
        engine
        if engine is not None
        else build_engine(resolved.database_url, resolved.db_connect_timeout_seconds)
    )

    # CORS: explicit allowlist from configuration, added before request-id so that
    # the request-id middleware wraps it (outermost) and tags every response.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved.cors_origin_list,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Idempotency-Key", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
    )

    @app.middleware("http")
    async def request_id_middleware(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request_id = request.headers.get("X-Request-ID") or uuid4().hex
        request.state.request_id = request_id
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("Unhandled error", extra={"request_id": request_id})
            response = _error_response(500, "internal_error", "Internal server error", request)
        response.headers["X-Request-ID"] = request_id
        return response

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: Exception) -> JSONResponse:
        assert isinstance(exc, AppError)
        return _error_response(exc.status_code, exc.code, exc.message, request)

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(request: Request, exc: Exception) -> JSONResponse:
        assert isinstance(exc, StarletteHTTPException)
        return _error_response(
            exc.status_code, f"http_{exc.status_code}", str(exc.detail), request
        )

    app.include_router(health_router)
    return app


app = create_app()