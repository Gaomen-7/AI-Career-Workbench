"""MVP private interview practice service (AR-05).

Records a user's own STAR / free-text answers and private notes against a
single interview-prep question of a confirmed and fresh career pack. Records
are owner-scoped, never modified in place beyond the single practice record,
and never flow into the external resume.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.domain.career_pack.entities import CareerPack
from app.domain.career_pack.enums import SectionCode
from app.domain.interview.entities import InterviewPractice
from app.domain.interview.schemas import (
    InterviewAnswerInput,
    InterviewPracticeCreate,
    InterviewPracticeUpdate,
    validate_answer_json,
)
from app.repositories import gap_analyses as gap_repo
from app.repositories import interview_practices as practice_repo
from app.repositories import skill_catalog as catalog_repo
from app.repositories import skill_mappings as mapping_repo
from app.services import career_packs as pack_service
from app.services import p3_idempotency as idem

_MESSAGES = {
    "career_pack_not_found": "Career pack not found",
    "career_pack_not_confirmed": "Career pack must be confirmed before interview practice",
    "career_pack_superseded": "Career pack was superseded; use the latest confirmed version",
    "career_pack_stale": "Career pack inputs changed; regenerate and confirm a new career pack",
    "career_pack_integrity_error": "Career pack integrity check failed",
    "practice_not_found": "Interview practice record not found",
    "practice_already_exists": "This interview question already has a practice record",
    "practice_integrity_error": "Interview practice integrity check failed",
    "version_conflict": "Interview practice was modified by another request",
    "idempotency_conflict": "Idempotency-Key was already used with a different request",
    "validation_error": "Request validation failed",
    "internal_error": "Internal server error",
}


def _err(code: str, status: int, details: dict[str, Any] | None = None) -> AppError:
    return AppError(code, _MESSAGES.get(code, "Request failed"), status, details=details)


def _integrity() -> AppError:
    return _err("practice_integrity_error", 422)


def _now() -> datetime:
    return datetime.now(UTC)


def _ts(value: datetime | None) -> str:
    if value is None:
        return ""
    return value.astimezone(UTC).isoformat()


def _next_updated_at(old: datetime) -> datetime:
    return max(_now(), old + timedelta(microseconds=1))


def _lookup_replay(
    session: Session, *, operation: str, idempotency_key: str, request_hash_value: str
) -> tuple[int, dict[str, Any]] | None:
    existing = idem.lookup(session, operation=operation, idempotency_key=idempotency_key)
    if existing is None:
        return None
    return idem.replay(existing, request_hash_value=request_hash_value)


def _content_digest_pack(pack: CareerPack) -> dict[str, Any]:
    try:
        _snapshot, sections = pack_service.validated_pack_parts(pack)
    except AppError as exc:
        raise _err("career_pack_integrity_error", 422) from exc
    return sections


def _has_newer_confirmed(session: Session, pack: CareerPack) -> bool:
    newer = session.execute(
        select(CareerPack.id)
        .where(
            CareerPack.gap_analysis_id == pack.gap_analysis_id,
            CareerPack.status == "confirmed",
            CareerPack.version > pack.version,
        )
        .limit(1)
    ).first()
    return newer is not None


def _fresh_pack_for_write(
    session: Session, *, owner_id: str, career_pack_id: uuid.UUID, for_update: bool
) -> tuple[CareerPack, dict[str, Any]]:
    pack = practice_repo.owner_pack(
        session, owner_id=owner_id, career_pack_id=career_pack_id, for_update=for_update
    )
    if pack is None:
        raise _err("career_pack_not_found", 404)
    sections = _content_digest_pack(pack)
    if pack.status == "draft":
        raise _err("career_pack_not_confirmed", 409)
    if pack.status == "superseded":
        raise _err("career_pack_superseded", 409)
    if pack.status != "confirmed":
        raise _err("career_pack_integrity_error", 422)
    if _has_newer_confirmed(session, pack):
        raise _err("career_pack_superseded", 409)
    freshness = pack_service.compute_pack_freshness(session, pack=pack, owner_id=owner_id)
    if not freshness["matches_current_inputs"]:
        raise _err(
            "career_pack_stale", 409, {"changed_inputs": list(freshness["changed_inputs"])}
        )
    return pack, sections


def _pack_state(session: Session, *, pack: CareerPack | None, owner_id: str) -> dict[str, Any]:
    if pack is None:
        return {
            "career_pack_version": None,
            "career_pack_status": None,
            "stale": True,
            "changed_inputs": ["career_pack_status"],
        }
    stale = False
    changed: list[str] = []
    if pack.status != "confirmed":
        stale = True
        changed.append("career_pack_status")
    elif _has_newer_confirmed(session, pack):
        stale = True
        changed.append("career_pack_superseded")
    else:
        try:
            freshness = pack_service.compute_pack_freshness(session, pack=pack, owner_id=owner_id)
        except AppError:
            stale = True
            changed.append("career_pack_freshness")
        else:
            if not freshness["matches_current_inputs"]:
                stale = True
                changed.append("career_pack_freshness")
    return {
        "career_pack_version": pack.version,
        "career_pack_status": pack.status,
        "stale": stale,
        "changed_inputs": changed,
    }


def _dto(session: Session, practice: InterviewPractice, *, owner_id: str) -> dict[str, Any]:
    try:
        answer = validate_answer_json(practice.answer_json)
    except ValueError as exc:
        raise _integrity() from exc
    pack = session.get(CareerPack, practice.career_pack_id)
    state = _pack_state(session, pack=pack, owner_id=owner_id)
    return {
        "id": str(practice.id),
        "career_pack_id": str(practice.career_pack_id),
        "career_pack_version": state["career_pack_version"],
        "career_pack_status": state["career_pack_status"],
        "stale": state["stale"],
        "changed_inputs": state["changed_inputs"],
        "question_key": practice.question_key,
        "question_title": practice.question_title,
        "question_text": practice.question_text,
        "requirement_name": practice.requirement_name,
        "item_kind": practice.item_kind,
        "status": practice.status,
        "answer": answer,
        "created_at": _ts(practice.created_at),
        "updated_at": _ts(practice.updated_at),
    }


def _question_blocks(sections: dict[str, Any]) -> dict[str, dict[str, Any]]:
    for section in sections.get("sections", []):
        if section.get("code") != SectionCode.INTERVIEW_PREP.value:
            continue
        blocks: dict[str, dict[str, Any]] = {}
        for block in section.get("blocks", []):
            block_id = block.get("block_id")
            if isinstance(block_id, str):
                blocks[block_id] = block
        return blocks
    return {}


def _question_context(
    session: Session, *, pack: CareerPack, block: dict[str, Any]
) -> tuple[str | None, str | None]:
    """Resolve requirement name and gap item kind for a question block."""
    gap_item_id: str | None = None
    for entry in block.get("provenance", []):
        if isinstance(entry, dict) and entry.get("ref_type") == "gap_item":
            ref_id = entry.get("ref_id")
            if isinstance(ref_id, str):
                gap_item_id = ref_id
                break
    if gap_item_id is None:
        return None, None
    gap_items = gap_repo.items_for_analysis(session, pack.gap_analysis_id)
    item = next((row for row in gap_items if str(row.id) == gap_item_id), None)
    if item is None:
        return None, None
    requirements = mapping_repo.requirements_for_analysis(session, pack.jd_analysis_id)
    requirement = next((row for row in requirements if row.id == item.requirement_id), None)
    return (requirement.name if requirement is not None else None), item.item_kind


def create_practice(
    session: Session,
    *,
    owner_id: str,
    payload: InterviewPracticeCreate,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = "interview_practices:create"
    replay = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replay is not None:
        return replay

    catalog_repo.acquire_catalog_advisory_lock(session)
    replay = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replay is not None:
        return replay

    pack_id = uuid.UUID(payload.career_pack_id)
    pack, sections = _fresh_pack_for_write(
        session, owner_id=owner_id, career_pack_id=pack_id, for_update=True
    )
    blocks = _question_blocks(sections)
    block = blocks.get(payload.question_key)
    if block is None:
        raise _err("validation_error", 422, {"field": "question_key"})
    existing = practice_repo.get_practice_for_pack_question(
        session, career_pack_id=pack.id, question_key=payload.question_key
    )
    if existing is not None:
        raise _err("practice_already_exists", 409)

    requirement_name, item_kind = _question_context(session, pack=pack, block=block)
    title = str(block.get("title") or payload.question_key)[:300]
    text = str(block.get("content") or "")
    answer = payload.answer.model_dump(mode="json")
    now = _now()
    practice = InterviewPractice(
        id=uuid.uuid4(),
        owner_id=owner_id,
        career_pack_id=pack.id,
        question_key=payload.question_key,
        question_title=title,
        question_text=text,
        requirement_name=requirement_name[:200] if requirement_name else None,
        item_kind=item_kind,
        status=payload.status,
        answer_json=answer,
        created_at=now,
        updated_at=now,
    )
    practice_repo.insert_practice(session, practice)
    result = _dto(session, practice, owner_id=owner_id)
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="interview_practice",
        resource_id=practice.id,
        response_status=201,
        response_json=result,
    )
    return 201, result


def _owner_practice(
    session: Session, *, owner_id: str, practice_id: uuid.UUID, for_update: bool = False
) -> InterviewPractice:
    practice = practice_repo.get_practice_for_owner(
        session, owner_id=owner_id, practice_id=practice_id, for_update=for_update
    )
    if practice is None:
        raise _err("practice_not_found", 404)
    return practice


def update_practice(
    session: Session,
    *,
    owner_id: str,
    practice_id: uuid.UUID,
    payload: InterviewPracticeUpdate,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = f"interview_practices.update:{practice_id}"
    replay = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replay is not None:
        return replay

    catalog_repo.acquire_catalog_advisory_lock(session)
    replay = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replay is not None:
        return replay

    practice = _owner_practice(session, owner_id=owner_id, practice_id=practice_id, for_update=True)
    _fresh_pack_for_write(
        session, owner_id=owner_id, career_pack_id=practice.career_pack_id, for_update=False
    )
    if payload.expected_updated_at != practice.updated_at:
        raise _err("version_conflict", 409)
    answer: InterviewAnswerInput = payload.answer
    practice.answer_json = answer.model_dump(mode="json")
    practice.status = payload.status
    practice.updated_at = _next_updated_at(practice.updated_at)
    session.flush()
    result = _dto(session, practice, owner_id=owner_id)
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="interview_practice",
        resource_id=practice.id,
        response_status=200,
        response_json=result,
    )
    return 200, result


def list_practices(
    session: Session,
    *,
    owner_id: str,
    career_pack_id: uuid.UUID | None,
    status: str | None,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    rows = practice_repo.list_practices(
        session,
        owner_id=owner_id,
        career_pack_id=career_pack_id,
        status=status,
        limit=limit,
        offset=offset,
    )
    packs: dict[uuid.UUID, CareerPack | None] = {}
    items: list[dict[str, Any]] = []
    for row in rows:
        try:
            answer = validate_answer_json(row.answer_json)
        except ValueError as exc:
            raise _integrity() from exc
        if row.career_pack_id not in packs:
            packs[row.career_pack_id] = session.get(CareerPack, row.career_pack_id)
        state = _pack_state(session, pack=packs[row.career_pack_id], owner_id=owner_id)
        items.append(
            {
                "id": str(row.id),
                "career_pack_id": str(row.career_pack_id),
                "career_pack_version": state["career_pack_version"],
                "career_pack_status": state["career_pack_status"],
                "stale": state["stale"],
                "changed_inputs": state["changed_inputs"],
                "question_key": row.question_key,
                "question_title": row.question_title,
                "requirement_name": row.requirement_name,
                "item_kind": row.item_kind,
                "status": row.status,
                "answer": answer,
                "created_at": _ts(row.created_at),
                "updated_at": _ts(row.updated_at),
            }
        )
    return {"items": items, "limit": limit, "offset": offset}


def get_practice_detail(
    session: Session, *, owner_id: str, practice_id: uuid.UUID
) -> dict[str, Any]:
    practice = _owner_practice(session, owner_id=owner_id, practice_id=practice_id)
    return _dto(session, practice, owner_id=owner_id)


__all__ = [
    "create_practice",
    "update_practice",
    "list_practices",
    "get_practice_detail",
]