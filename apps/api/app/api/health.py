"""Health endpoints.

/api/v1/health    -> liveness only, never touches the database.
/api/v1/health/db -> database connectivity; 503 + unified error on failure.
"""

from fastapi import APIRouter, Request
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError

from app.core.db import check_database
from app.core.errors import DatabaseUnavailableError

router = APIRouter(prefix="/api/v1", tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/db")
def health_db(request: Request) -> dict[str, str]:
    engine: Engine = request.app.state.engine
    try:
        check_database(engine)
    except SQLAlchemyError as exc:
        raise DatabaseUnavailableError() from exc
    return {"status": "ok", "database": "ok"}
