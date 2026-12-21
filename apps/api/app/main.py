"""Application factory: middleware, unified error handling, routers.

P0 scope only: no business routes, no agent orchestration.
"""

import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import Engine
from sqlalchemy.exc import InterfaceError, OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.audits import router as audits_router
from app.api.career_packs import router as career_packs_router
from app.api.career_profiles import router as career_profiles_router
from app.api.contributions import router as contributions_router
from app.api.dossier import router as dossier_router
from app.api.evidence import router as evidence_router
from app.api.gap_analyses import router as gap_analyses_router
from app.api.health import router as health_router
from app.api.interview_practices import router as interview_practices_router
from app.api.jd_analyses import router as jd_analyses_router
from app.api.jobs import router as jobs_router
from app.api.projects import router as projects_router
from app.api.repositories import router as repositories_router
from app.api.resumes import router as resumes_router
from app.api.skill_mappings import router as skill_mappings_router
from app.api.skills import router as skills_router
from app.api.snapshots import router as snapshots_router
from app.core.config import Settings, get_settings
from app.core.db import build_engine
from app.core.errors import AppError, DatabaseUnavailableError
from app.services.upload_storage import reconcile_uploads

logger = logging.getLogger("acw.api")


def _error_response(
    status_code: int,
    code: str,
    message: str,
    request: Request,
    details: dict[str, object] | None = None,
) -> JSONResponse:
    request_id = getattr(request.state, "request_id", "")
    content: dict[str, object] = {"code": code, "message": message, "request_id": request_id}
    if details is not None:
        content["details"] = details
    return JSONResponse(status_code=status_code, content=content)


def create_app(settings: Settings | None = None, engine: Engine | None = None) -> FastAPI:
    resolved = settings if settings is not None else get_settings()
    resolved_engine = (
        engine
        if engine is not None
        else build_engine(resolved.database_url, resolved.db_connect_timeout_seconds)
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # Startup reconciliation runs once per process; failures are logged
        # inside reconcile_uploads and never block application startup.
        reconcile_uploads(resolved_engine, resolved)
        yield

    app = FastAPI(title="AI Career Workbench API", version="0.0.1", lifespan=lifespan)
    app.state.settings = resolved
    app.state.engine = resolved_engine

    # CORS: explicit allowlist from configuration, added before request-id so that
    # the request-id middleware wraps it (outermost) and tags every response.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved.cors_origin_list,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Idempotency-Key", "X-Request-ID"],
        expose_headers=["X-Request-ID", "Content-Disposition"],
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
        return _error_response(exc.status_code, exc.code, exc.message, request, exc.details)

    @app.exception_handler(OperationalError)
    @app.exception_handler(InterfaceError)
    @app.exception_handler(PoolTimeoutError)
    async def database_unavailable_handler(request: Request, exc: Exception) -> JSONResponse:
        # D05 G03-N10: failed commit / lost connection / pool timeout map to 503
        # database_unavailable (transaction already rolled back by the router).
        logger.warning(
            "Database unavailable",
            extra={"request_id": getattr(request.state, "request_id", "")},
        )
        err = DatabaseUnavailableError()
        return _error_response(err.status_code, err.code, err.message, request)

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(request: Request, exc: Exception) -> JSONResponse:
        assert isinstance(exc, StarletteHTTPException)
        return _error_response(exc.status_code, f"http_{exc.status_code}", str(exc.detail), request)

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: Exception) -> JSONResponse:
        # P2-T1: unified 422 shape. The message stays generic on purpose —
        # validation details can echo request values (e.g. filesystem paths),
        # and error responses must never expose local absolute paths
        # (API contract §6).
        return _error_response(422, "validation_error", "Request validation failed", request)

    app.include_router(health_router)
    app.include_router(projects_router)
    app.include_router(repositories_router)
    app.include_router(snapshots_router)
    app.include_router(evidence_router)
    app.include_router(audits_router)
    app.include_router(contributions_router)
    app.include_router(dossier_router)
    app.include_router(career_profiles_router)
    app.include_router(skills_router)
    app.include_router(skill_mappings_router)
    app.include_router(gap_analyses_router)
    app.include_router(career_packs_router)
    app.include_router(resumes_router)
    app.include_router(interview_practices_router)
    app.include_router(jobs_router)
    app.include_router(jd_analyses_router)
    return app


app = create_app()
