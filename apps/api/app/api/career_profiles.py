"""M1 Career Profile HTTP endpoints (P3.1 WP1; D05 §3.3, §4.2, §7).

M1-01..M1-08. No DELETE/PUT; no revision content PATCH. All writes require a
valid Idempotency-Key header; owner_id comes only from server settings.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Body, Header, Query, Request, Response
from sqlalchemy.orm import Session

from app.api.helpers import run_in_transaction
from app.core.errors import AppError
from app.domain.profile.schemas import EmptyBody, ProfileCreate, ProfileUpdate, RevisionCreate
from app.services import career_profiles as service
from app.services import p3_idempotency as idem

router = APIRouter(prefix="/api/v1", tags=["career-profiles"])

MAX_IDEMPOTENCY_KEY_LENGTH = 128
_EMPTY_BODY = Body(default_factory=EmptyBody)


def require_p3_idempotency_key(key: str | None) -> str:
    """D05 §3.1: missing/blank -> 422 validation_error; >128 ->
    422 idempotency_key_invalid; valid key stored verbatim (never trimmed)."""
    if key is None or key.strip() == "":
        raise AppError("validation_error", "Request validation failed", 422)
    if len(key) > MAX_IDEMPOTENCY_KEY_LENGTH:
        raise AppError(
            "idempotency_key_invalid",
            "Idempotency-Key exceeds 128 characters",
            422,
        )
    return key


def _owner_id(request: Request) -> str:
    owner: str = request.app.state.settings.p3_owner_id
    return owner


@router.post("/career-profiles", status_code=201)
def create_profile(
    request: Request,
    body: ProfileCreate,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    operation = "career_profiles:create"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={},
        body=body.model_dump(mode="json"),
    )
    owner = _owner_id(request)

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.create_profile(
            session,
            owner_id=owner,
            payload=body,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.get("/career-profiles")
def list_profiles(
    request: Request,
    status: Literal["active", "archived"] | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    owner = _owner_id(request)

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        payload = service.list_profiles(
            session, owner_id=owner, status=status, limit=limit, offset=offset
        )
        return 200, payload

    return run_in_transaction(request, run)


@router.get("/career-profiles/{profile_id}")
def get_profile(request: Request, profile_id: UUID) -> Response:
    owner = _owner_id(request)

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.get_profile_detail(session, owner_id=owner, profile_id=profile_id)

    return run_in_transaction(request, run)


@router.patch("/career-profiles/{profile_id}")
def update_profile(
    request: Request,
    profile_id: UUID,
    body: ProfileUpdate,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    operation = f"career_profiles.update:{profile_id}"
    request_hash = idem.request_hash(
        method="PATCH",
        operation=operation,
        path_params={"profile_id": str(profile_id)},
        body=body.model_dump(mode="json", exclude_unset=True),
    )
    owner = _owner_id(request)

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.update_profile(
            session,
            owner_id=owner,
            profile_id=profile_id,
            payload=body,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.post("/career-profiles/{profile_id}/revisions", status_code=201)
def create_revision(
    request: Request,
    profile_id: UUID,
    body: RevisionCreate,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    operation = f"career_profiles.revisions.create:{profile_id}"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={"profile_id": str(profile_id)},
        body=body.model_dump(mode="json"),
    )
    owner = _owner_id(request)

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.create_revision(
            session,
            owner_id=owner,
            profile_id=profile_id,
            payload=body,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.get("/career-profiles/{profile_id}/revisions")
def list_revisions(
    request: Request,
    profile_id: UUID,
    status: Literal["draft", "confirmed", "superseded"] | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    owner = _owner_id(request)

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        payload = service.list_revisions(
            session,
            owner_id=owner,
            profile_id=profile_id,
            status=status,
            limit=limit,
            offset=offset,
        )
        return 200, payload

    return run_in_transaction(request, run)


@router.get("/career-profile-revisions/{revision_id}")
def get_revision(request: Request, revision_id: UUID) -> Response:
    owner = _owner_id(request)

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.get_revision_detail(session, owner_id=owner, revision_id=revision_id)

    return run_in_transaction(request, run)


@router.post("/career-profile-revisions/{revision_id}/confirm")
def confirm_revision(
    request: Request,
    revision_id: UUID,
    body: EmptyBody = _EMPTY_BODY,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    operation = f"career_profiles.revisions.confirm:{revision_id}"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={"revision_id": str(revision_id)},
        body={},
    )
    owner = _owner_id(request)

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.confirm_revision(
            session,
            owner_id=owner,
            revision_id=revision_id,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)
