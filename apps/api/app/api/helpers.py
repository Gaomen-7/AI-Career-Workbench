"""Shared HTTP helpers for the P2-T1 routers.

Transaction boundary: one Session + one transaction per request; the
service layer owns orchestration, the router owns commit/rollback via the
context managers. AppError subclasses propagate to the unified error
handlers in app.main (P0 pattern).
"""

from collections.abc import Callable
from typing import Any

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.services.projects import IdempotencyKeyRequiredError

# Aligned with idempotency_records.idempotency_key VARCHAR(128).
MAX_IDEMPOTENCY_KEY_LENGTH = 128


def require_idempotency_key(key: str | None) -> str:
    """Stateful writes require a non-empty Idempotency-Key (API contract
    proposal; extended to DELETE unlink because R2 Q9 defines an
    idempotency operation for it)."""
    if key is None or key == "":
        raise IdempotencyKeyRequiredError()
    if len(key) > MAX_IDEMPOTENCY_KEY_LENGTH:
        raise AppError(
            "idempotency_key_invalid",
            "Idempotency-Key exceeds 128 characters",
            422,
        )
    return key


def run_in_transaction(
    request: Request, operation: Callable[[Session], tuple[int, dict[str, Any]]]
) -> Response:
    """Run one service operation inside a committed-on-success transaction.
    204 results carry no body; everything else is JSON."""
    engine: Engine = request.app.state.engine
    with Session(engine) as session:
        with session.begin():
            status, payload = operation(session)
    if status == 204:
        return Response(status_code=204)
    return JSONResponse(status_code=status, content=payload)
