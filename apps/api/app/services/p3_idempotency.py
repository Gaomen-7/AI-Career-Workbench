"""P3 idempotency helpers (D05 §5.1/§6.3/§6.4/§6.5).

Reuses the shared idempotency_records table and P1/P2 lookup primitives without
changing P1/P2 request_hash or operation normalization behavior.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.core.canonical import SerializationError, sha256_hex, validate_json_tree
from app.core.errors import AppError
from app.domain.jd.entities import IdempotencyRecord
from app.repositories.idempotency import get_record

IDEMPOTENCY_CONFLICT = "idempotency_conflict"


def request_hash(*, method: str, operation: str, path_params: dict[str, str], body: object) -> str:
    """D05 §6.4 unified P3 payload hash; strict JSON tree only (fail-closed)."""
    for key, value in path_params.items():
        if type(key) is not str or type(value) is not str or value != value.lower():
            raise SerializationError("path params must be lowercase strings")
    payload = {
        "method": method,
        "operation": operation,
        "path_params": path_params,
        "body": body,
    }
    validate_json_tree(payload)
    return sha256_hex(payload)


def lookup(session: Session, *, operation: str, idempotency_key: str) -> IdempotencyRecord | None:
    return get_record(session, operation, idempotency_key)


def replay(record: IdempotencyRecord, *, request_hash_value: str) -> tuple[int, dict[str, Any]]:
    if record.request_hash != request_hash_value:
        raise AppError(
            IDEMPOTENCY_CONFLICT,
            "Idempotency-Key was already used with a different request",
            409,
        )
    payload = record.response_json
    if not isinstance(payload, dict):
        raise AppError("internal_error", "Stored idempotent response is invalid", 500)
    return int(record.response_status), dict(payload)


def record_success(
    session: Session,
    *,
    operation: str,
    idempotency_key: str,
    request_hash_value: str,
    resource_type: str,
    resource_id: uuid.UUID,
    response_status: int,
    response_json: dict[str, Any],
) -> None:
    """Validate and insert the ledger row in the caller's transaction (flush)."""
    try:
        validate_json_tree(response_json)
    except SerializationError as exc:
        raise AppError("internal_error", "Response is not storable JSON", 500) from exc
    session.add(
        IdempotencyRecord(
            operation=operation,
            idempotency_key=idempotency_key,
            request_hash=request_hash_value,
            resource_type=resource_type,
            resource_id=resource_id,
            response_status=response_status,
            response_json=response_json,
            created_at=datetime.now(UTC),
        )
    )
    session.flush()
