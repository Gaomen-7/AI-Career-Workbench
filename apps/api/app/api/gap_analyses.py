"""M3 gap analysis HTTP endpoints (M3-01..M3-07; D05 §3.4, §6.5)."""

from __future__ import annotations

from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Body, Header, Query, Request, Response
from sqlalchemy.orm import Session

from app.api.career_profiles import require_p3_idempotency_key
from app.api.helpers import run_in_transaction
from app.domain.gap.schemas import GapAnalysisCreate, GapConfirm
from app.services import gap_analyses as service
from app.services import p3_idempotency as idem

router = APIRouter(prefix="/api/v1", tags=["gap-analyses"])

_CONFIRM_BODY = Body(default_factory=GapConfirm)


def _owner(request: Request) -> str:
    return str(request.app.state.settings.p3_owner_id)


@router.post("/gap-analyses", status_code=201)
def generate_gap_analysis(
    request: Request,
    body: GapAnalysisCreate,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    operation = "gap_analyses:create"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={},
        body=body.model_dump(mode="json"),
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.generate_gap_analysis(
            session,
            owner_id=_owner(request),
            payload=body,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.post("/gap-analyses/{gap_analysis_id}/confirm")
def confirm_gap_analysis(
    request: Request,
    gap_analysis_id: UUID,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    body: GapConfirm = _CONFIRM_BODY,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    _ = body
    operation = f"gap_analyses.confirm:{gap_analysis_id}"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={"gap_analysis_id": str(gap_analysis_id)},
        body={},
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.confirm_gap_analysis(
            session,
            owner_id=_owner(request),
            gap_analysis_id=gap_analysis_id,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.get("/gap-analyses")
def list_gap_analyses(
    request: Request,
    career_profile_revision_id: UUID | None = None,
    jd_analysis_id: UUID | None = None,
    status: Literal["draft", "confirmed", "superseded"] | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        payload = service.list_gap_analyses(
            session,
            owner_id=_owner(request),
            career_profile_revision_id=career_profile_revision_id,
            jd_analysis_id=jd_analysis_id,
            status=status,
            limit=limit,
            offset=offset,
        )
        return 200, payload

    return run_in_transaction(request, run)


@router.get("/gap-analyses/{gap_analysis_id}")
def get_gap_analysis(
    request: Request,
    gap_analysis_id: UUID,
    include_freshness: bool = False,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        payload = service.get_gap_analysis_detail(
            session,
            owner_id=_owner(request),
            gap_analysis_id=gap_analysis_id,
            include_freshness=include_freshness,
            limit=limit,
            offset=offset,
        )
        return 200, payload

    return run_in_transaction(request, run)


@router.get("/gap-analyses/{gap_analysis_id}/items")
def list_gap_items(
    request: Request,
    gap_analysis_id: UUID,
    item_kind: (
        Literal[
            "no_gap",
            "skill_gap",
            "evidence_gap",
            "info_unknown",
            "requirement_unresolved",
        ]
        | None
    ) = None,
    requirement_id: UUID | None = None,
    include_rejected_history: bool = False,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        payload = service.list_gap_items(
            session,
            owner_id=_owner(request),
            gap_analysis_id=gap_analysis_id,
            item_kind=item_kind,
            requirement_id=requirement_id,
            include_rejected_history=include_rejected_history,
            limit=limit,
            offset=offset,
        )
        return 200, payload

    return run_in_transaction(request, run)


@router.get("/gap-analyses/{gap_analysis_id}/recommendations")
def list_gap_recommendations(
    request: Request,
    gap_analysis_id: UUID,
    recommendation_kind: (
        Literal[
            "develop_skill_and_evidence",
            "provide_supporting_evidence",
            "declare_or_assess_skill",
            "complete_skill_mapping",
        ]
        | None
    ) = None,
    priority: Literal["high", "medium", "low"] | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        payload = service.list_gap_recommendations(
            session,
            owner_id=_owner(request),
            gap_analysis_id=gap_analysis_id,
            recommendation_kind=recommendation_kind,
            priority=priority,
            limit=limit,
            offset=offset,
        )
        return 200, payload

    return run_in_transaction(request, run)


@router.get("/gap-analyses/{gap_analysis_id}/snapshot")
def get_gap_snapshot(
    request: Request,
    gap_analysis_id: UUID,
) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        payload = service.get_gap_snapshot(
            session,
            owner_id=_owner(request),
            gap_analysis_id=gap_analysis_id,
        )
        return 200, payload

    return run_in_transaction(request, run)
