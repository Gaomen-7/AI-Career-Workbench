"""MVP Career Pack HTTP endpoints (MVP-CP-03/04/05)."""

from __future__ import annotations

from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Body, Header, Query, Request, Response
from sqlalchemy.orm import Session

from app.api.career_profiles import require_p3_idempotency_key
from app.api.helpers import run_in_transaction
from app.domain.career_pack.schemas import (
    CareerPackConfirm,
    CareerPackCreate,
    CareerPackUpdate,
)
from app.services import career_packs as service
from app.services import p3_idempotency as idem

router = APIRouter(prefix="/api/v1", tags=["career-packs"])

_CONFIRM_BODY = Body(default_factory=CareerPackConfirm)


def _owner(request: Request) -> str:
    return str(request.app.state.settings.p3_owner_id)


@router.post("/career-packs", status_code=201)
def generate_career_pack(
    request: Request,
    body: CareerPackCreate,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    operation = "career_packs:create"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={},
        body=body.model_dump(mode="json"),
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.generate_career_pack(
            session,
            owner_id=_owner(request),
            payload=body,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.patch("/career-packs/{pack_id}")
def update_career_pack(
    request: Request,
    pack_id: UUID,
    body: CareerPackUpdate,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    operation = f"career_packs.update:{pack_id}"
    request_hash = idem.request_hash(
        method="PATCH",
        operation=operation,
        path_params={"pack_id": str(pack_id)},
        body=body.model_dump(mode="json"),
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.update_career_pack(
            session,
            owner_id=_owner(request),
            pack_id=pack_id,
            payload=body,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.post("/career-packs/{pack_id}/confirm")
def confirm_career_pack(
    request: Request,
    pack_id: UUID,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    body: CareerPackConfirm = _CONFIRM_BODY,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    _ = body
    operation = f"career_packs.confirm:{pack_id}"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={"pack_id": str(pack_id)},
        body={},
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.confirm_career_pack(
            session,
            owner_id=_owner(request),
            pack_id=pack_id,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.get("/career-packs")
def list_career_packs(
    request: Request,
    gap_analysis_id: UUID | None = None,
    status: Literal["draft", "confirmed", "superseded"] | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        payload = service.list_career_packs(
            session,
            owner_id=_owner(request),
            gap_analysis_id=gap_analysis_id,
            status=status,
            limit=limit,
            offset=offset,
        )
        return 200, payload

    return run_in_transaction(request, run)


@router.get("/career-packs/{pack_id}")
def get_career_pack(
    request: Request,
    pack_id: UUID,
    include_freshness: bool = True,
) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        payload = service.get_career_pack_detail(
            session,
            owner_id=_owner(request),
            pack_id=pack_id,
            include_freshness=include_freshness,
        )
        return 200, payload

    return run_in_transaction(request, run)


@router.get("/career-packs/{pack_id}/export")
def export_career_pack(
    request: Request,
    pack_id: UUID,
    format: Literal["markdown"] = "markdown",
    source_mode: Literal["external", "internal"] = "external",
    include_evidence_notes: bool = False,
) -> Response:
    _ = format
    engine = request.app.state.engine
    with Session(engine) as session:
        with session.begin():
            filename, markdown = service.export_career_pack_markdown(
                session,
                owner_id=_owner(request),
                pack_id=pack_id,
                source_mode=source_mode,
                include_evidence_notes=include_evidence_notes,
            )
    return Response(
        content=markdown,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
