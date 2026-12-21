"""MVP Career Pack service (MVP-CP-03/04/05).

Deterministic generation from a confirmed gap analysis, owner-scoped read,
structured draft editing with optimistic concurrency, confirmation lifecycle,
freshness detection (reusing M3 fingerprint/applicability semantics) and
minimal-disclosure Markdown export.
"""

from __future__ import annotations

import copy
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, cast

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.canonical import SerializationError, sha256_hex
from app.core.errors import AppError
from app.domain.career_pack.content import build_sections
from app.domain.career_pack.entities import CareerPack
from app.domain.career_pack.enums import (
    CAREER_PACK_RULE_VERSION,
    CAREER_PACK_SECTIONS_SCHEMA_VERSION,
    CAREER_PACK_SNAPSHOT_SCHEMA_VERSION,
    CAREER_PACK_TEMPLATE_VERSION,
    CareerPackStatus,
)
from app.domain.career_pack.renderer import render_markdown
from app.domain.career_pack.schemas import CareerPackCreate, CareerPackUpdate
from app.domain.career_pack.structure import (
    CareerPackIntegrityError,
    pack_summary_from_sections,
    snapshot_fingerprint,
    validate_sections,
    validate_source_snapshot,
)
from app.domain.gap.entities import GapAnalysis, GapAnalysisItem, GapRecommendation
from app.domain.profile.entities import CareerProfileRevision, CareerSkillEvidence
from app.repositories import career_packs as pack_repo
from app.repositories import career_profiles as career_repo
from app.repositories import gap_analyses as gap_repo
from app.repositories import jobs as jobs_repo
from app.repositories import skill_catalog as catalog_repo
from app.repositories import skill_mappings as mapping_repo
from app.services import gap_analyses as gap_service
from app.services import p3_idempotency as idem

_MESSAGES = {
    "gap_analysis_not_found": "Gap analysis not found",
    "gap_analysis_not_confirmed": "Gap analysis must be confirmed before generating a career pack",
    "gap_analysis_superseded": "Gap analysis was superseded; use the latest confirmed gap analysis",
    "gap_analysis_stale": "Gap analysis inputs changed; regenerate and confirm the gap analysis",
    "career_pack_not_found": "Career pack not found",
    "career_pack_not_confirmed": "Only a confirmed career pack can be exported",
    "career_pack_superseded": "Career pack was superseded by a newer confirmed version",
    "career_pack_stale": "Career pack inputs changed; generate and confirm a new draft",
    "career_pack_integrity_error": "Career pack integrity check failed",
    "invalid_state_transition": "Current state does not allow this operation",
    "version_conflict": "Career pack was modified by another request",
    "idempotency_conflict": "Idempotency-Key was already used with a different request",
    "validation_error": "Request validation failed",
    "internal_error": "Internal server error",
}

_FRESHNESS_ORDER = [
    "gap_analysis_status",
    "gap_content_digest",
    "profile_revision_status",
    "jd_analysis_status",
    "mapping_version",
    "catalog_snapshot",
    "p2_reference_states",
    "rule_version",
    "gap_consumer_version",
    "jd_analysis_content_digest",
    "template_version",
    "pack_rule_version",
]


def _err(code: str, status: int, details: dict[str, Any] | None = None) -> AppError:
    return AppError(code, _MESSAGES.get(code, "Request failed"), status, details=details)


def _integrity() -> AppError:
    return _err("career_pack_integrity_error", 422)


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


# ---------------------------------------------------------------------------
# Stored structure validation + DTOs
# ---------------------------------------------------------------------------


def _validated_parts(pack: CareerPack) -> tuple[dict[str, Any], dict[str, Any]]:
    try:
        snapshot = validate_source_snapshot(pack.source_snapshot_json)
        sections = validate_sections(pack.sections_json)
        if snapshot_fingerprint(snapshot) != pack.input_fingerprint:
            raise CareerPackIntegrityError("input_fingerprint mismatch")
        if snapshot["gap_analysis"]["id"] != str(pack.gap_analysis_id):
            raise CareerPackIntegrityError("gap_analysis id mismatch")
        if snapshot["career_profile_revision"]["id"] != str(pack.career_profile_revision_id):
            raise CareerPackIntegrityError("career_profile_revision id mismatch")
        if snapshot["jd_analysis"]["id"] != str(pack.jd_analysis_id):
            raise CareerPackIntegrityError("jd_analysis id mismatch")
        if snapshot["mapping_set"]["id"] != str(pack.mapping_set_id):
            raise CareerPackIntegrityError("mapping_set id mismatch")
        if snapshot["template_version"] != pack.template_version:
            raise CareerPackIntegrityError("template_version mismatch")
        if snapshot["rule_version"] != pack.rule_version:
            raise CareerPackIntegrityError("rule_version mismatch")
        if snapshot["gap_analysis"]["status_at_generation"] != "confirmed":
            raise CareerPackIntegrityError("gap status_at_generation")
    except CareerPackIntegrityError as exc:
        raise _integrity() from exc
    return snapshot, sections


def _summary_dto(pack: CareerPack) -> dict[str, Any]:
    _, sections = _validated_parts(pack)
    return {
        "id": str(pack.id),
        "gap_analysis_id": str(pack.gap_analysis_id),
        "career_profile_revision_id": str(pack.career_profile_revision_id),
        "job_revision_id": str(pack.job_revision_id),
        "jd_analysis_id": str(pack.jd_analysis_id),
        "mapping_set_id": str(pack.mapping_set_id),
        "version": pack.version,
        "status": pack.status,
        "template_version": pack.template_version,
        "rule_version": pack.rule_version,
        "input_fingerprint": pack.input_fingerprint,
        "summary": pack_summary_from_sections(sections),
        "created_at": _ts(pack.created_at),
        "updated_at": _ts(pack.updated_at),
        "confirmed_at": _ts(pack.confirmed_at) if pack.confirmed_at is not None else None,
    }


def _detail_dto(
    session: Session, pack: CareerPack, *, owner_id: str, include_freshness: bool
) -> dict[str, Any]:
    snapshot, sections = _validated_parts(pack)
    payload = _summary_dto(pack)
    payload["sections"] = sections["sections"]
    if include_freshness:
        payload["freshness"] = _compute_pack_freshness(
            session, pack=pack, snapshot=snapshot, owner_id=owner_id
        )
    return payload


# ---------------------------------------------------------------------------
# Generation context + gap digest
# ---------------------------------------------------------------------------


def _gap_content_digest(
    items: list[GapAnalysisItem], recommendations: list[GapRecommendation]
) -> str:
    payload = {
        "items": [
            {
                "id": str(item.id),
                "requirement_id": str(item.requirement_id),
                "target_skill_id": (
                    str(item.target_skill_id) if item.target_skill_id is not None else None
                ),
                "item_kind": item.item_kind,
                "requirement_type": item.requirement_type,
                "importance": item.importance,
                "required_theory_level": item.required_theory_level,
                "required_practice_level": item.required_practice_level,
                "profile_skill_id": (
                    str(item.profile_skill_id) if item.profile_skill_id is not None else None
                ),
                "mapping_resolution_status": item.mapping_resolution_status,
                "level_evaluation_json": item.level_evaluation_json,
                "evidence_summary_json": item.evidence_summary_json,
                "detail_json": item.detail_json,
                "rule_version": item.rule_version,
            }
            for item in items
        ],
        "recommendations": [
            {
                "id": str(rec.id),
                "item_id": str(rec.item_id),
                "requirement_id": str(rec.requirement_id),
                "target_skill_id": (
                    str(rec.target_skill_id) if rec.target_skill_id is not None else None
                ),
                "recommendation_kind": rec.recommendation_kind,
                "reason_code": rec.reason_code,
                "priority": rec.priority,
                "rule_version": rec.rule_version,
            }
            for rec in recommendations
        ],
    }
    try:
        return sha256_hex(payload)
    except SerializationError as exc:
        raise _integrity() from exc


def _build_context(
    session: Session,
    *,
    gap: GapAnalysis,
    items: list[GapAnalysisItem],
    recommendations: list[GapRecommendation],
) -> dict[str, Any]:
    requirements = mapping_repo.requirements_for_analysis(session, gap.jd_analysis_id)
    req_by_id = {str(req.id): req for req in requirements}
    skill_ids = [item.target_skill_id for item in items if item.target_skill_id is not None]
    skills = catalog_repo.skills_by_ids(session, skill_ids)
    skill_by_id = {
        str(row.id): {"id": str(row.id), "name": row.name, "skill_key": row.skill_key}
        for row in skills.values()
    }

    children = career_repo.revision_children(session, gap.career_profile_revision_id)
    profile_skills_by_id = {str(ps.id): ps for ps in children["profile_skills"]}
    evidence_rows_by_id = {str(ev.id): ev for ev in children["career_skill_evidence"]}

    context_items: list[dict[str, Any]] = []
    rec_by_item: dict[str, dict[str, Any]] = {}
    supporting_by_item: dict[str, list[dict[str, Any]]] = {}
    profile_skills_ctx: dict[str, dict[str, Any]] = {}

    for rec in recommendations:
        rec_by_item[str(rec.item_id)] = {
            "id": str(rec.id),
            "recommendation_kind": rec.recommendation_kind,
            "priority": rec.priority,
        }

    for item in items:
        req = req_by_id.get(str(item.requirement_id))
        if req is None:
            raise _integrity()
        skill_ctx = None
        if item.target_skill_id is not None:
            skill_ctx = skill_by_id.get(str(item.target_skill_id))
            if skill_ctx is None:
                raise _integrity()
        ps_ctx = None
        if item.profile_skill_id is not None:
            ps_row = profile_skills_by_id.get(str(item.profile_skill_id))
            if ps_row is None:
                raise _integrity()
            if item.target_skill_id is None or ps_row.skill_id != item.target_skill_id:
                raise _integrity()
            ps_ctx = {"id": str(ps_row.id), "skill_id": str(ps_row.skill_id)}
            profile_skills_ctx[str(ps_row.id)] = ps_ctx

        ev_summary = (
            item.evidence_summary_json if isinstance(item.evidence_summary_json, dict) else {}
        )
        ev_items = ev_summary.get("evidence_items") or []
        if not isinstance(ev_items, list):
            raise _integrity()
        supporting: list[dict[str, Any]] = []
        for state in ev_items:
            if not isinstance(state, dict) or not state.get("counts_as_capability_support"):
                continue
            ev_row = evidence_rows_by_id.get(str(state.get("career_skill_evidence_id")))
            if ev_row is None or not isinstance(ev_row, CareerSkillEvidence):
                raise _integrity()
            if ev_row.evidence_kind != state.get("evidence_kind"):
                raise _integrity()
            if (
                item.profile_skill_id is not None
                and ev_row.profile_skill_id != item.profile_skill_id
            ):
                raise _integrity()
            supporting.append(
                {
                    "id": str(ev_row.id),
                    "evidence_kind": ev_row.evidence_kind,
                    "note": ev_row.note,
                    "source_reference": ev_row.source_reference,
                }
            )
        supporting_by_item[str(item.id)] = supporting

        context_items.append(
            {
                "id": str(item.id),
                "requirement_id": str(item.requirement_id),
                "target_skill_id": str(item.target_skill_id) if item.target_skill_id else None,
                "item_kind": item.item_kind,
                "requirement_type": item.requirement_type,
                "importance": item.importance,
                "required_theory_level": item.required_theory_level,
                "required_practice_level": item.required_practice_level,
                "profile_skill_id": str(item.profile_skill_id) if item.profile_skill_id else None,
                "mapping_resolution_status": item.mapping_resolution_status,
                "level_evaluation": item.level_evaluation_json
                if isinstance(item.level_evaluation_json, dict)
                else {},
                "evidence_summary": ev_summary,
                "detail": item.detail_json if isinstance(item.detail_json, dict) else {},
            }
        )

    return {
        "gap_analysis_id": str(gap.id),
        "gap_version": gap.version,
        "sections_schema_version": CAREER_PACK_SECTIONS_SCHEMA_VERSION,
        "requirements": {
            str(req.id): {
                "id": str(req.id),
                "name": req.name,
                "description": req.description,
                "technologies": list(req.technologies or []),
                "importance": req.importance,
                "requirement_type": req.requirement_type,
                "capability_key": req.capability_key,
            }
            for req in requirements
        },
        "skills": skill_by_id,
        "profile_skills": profile_skills_ctx,
        "items": context_items,
        "recommendations": rec_by_item,
        "supporting_evidence": supporting_by_item,
    }


# ---------------------------------------------------------------------------
# Freshness
# ---------------------------------------------------------------------------


def _other_confirmed_gap_exists(session: Session, *, gap: GapAnalysis) -> bool:
    stmt = (
        select(GapAnalysis.id)
        .where(
            GapAnalysis.career_profile_revision_id == gap.career_profile_revision_id,
            GapAnalysis.jd_analysis_id == gap.jd_analysis_id,
            GapAnalysis.status == "confirmed",
            GapAnalysis.id != gap.id,
        )
        .limit(1)
    )
    return session.execute(stmt).first() is not None


def _compute_pack_freshness(
    session: Session, *, pack: CareerPack, snapshot: dict[str, Any], owner_id: str
) -> dict[str, Any]:
    _ = owner_id  # owner scope is enforced by the caller's owner-scoped load
    changed: list[str] = []
    gap = session.get(GapAnalysis, pack.gap_analysis_id)
    if gap is None or gap.status != "confirmed" or _other_confirmed_gap_exists(session, gap=gap):
        changed.append("gap_analysis_status")
    if gap is not None:
        items = gap_repo.items_for_analysis(session, gap.id)
        recs = gap_repo.recommendations_for_analysis(session, gap.id)
        try:
            digest = _gap_content_digest(items, recs)
        except AppError:
            changed.append("gap_content_digest")
        else:
            if digest != snapshot["gap_analysis"]["content_digest"]:
                changed.append("gap_content_digest")
        try:
            gap_fresh = gap_service.compute_gap_freshness(session, gap)
        except AppError:
            changed.extend(
                [
                    "profile_revision_status",
                    "jd_analysis_status",
                    "mapping_version",
                    "catalog_snapshot",
                    "p2_reference_states",
                    "jd_analysis_content_digest",
                ]
            )
        else:
            changed.extend(str(name) for name in gap_fresh["changed_inputs"])
    if (
        pack.template_version != snapshot["template_version"]
        or snapshot["template_version"] != CAREER_PACK_TEMPLATE_VERSION
    ):
        changed.append("template_version")
    if (
        pack.rule_version != snapshot["rule_version"]
        or snapshot["rule_version"] != CAREER_PACK_RULE_VERSION
    ):
        changed.append("pack_rule_version")
    deduped = sorted(set(changed), key=_FRESHNESS_ORDER.index)
    return {"matches_current_inputs": len(deduped) == 0, "changed_inputs": deduped}


def validated_pack_parts(pack: CareerPack) -> tuple[dict[str, Any], dict[str, Any]]:
    """Public wrapper for downstream artifacts (resume, interview practice)."""
    return _validated_parts(pack)


def compute_pack_freshness(
    session: Session, *, pack: CareerPack, owner_id: str
) -> dict[str, Any]:
    """Public wrapper around the validated Career Pack freshness computation."""
    snapshot, _sections = _validated_parts(pack)
    return _compute_pack_freshness(session, pack=pack, snapshot=snapshot, owner_id=owner_id)


# ---------------------------------------------------------------------------
# Service operations
# ---------------------------------------------------------------------------


def _owner_pack(
    session: Session, *, owner_id: str, pack_id: uuid.UUID, for_update: bool = False
) -> CareerPack:
    pack = pack_repo.get_pack_for_owner(
        session, owner_id=owner_id, pack_id=pack_id, for_update=for_update
    )
    if pack is None:
        raise _err("career_pack_not_found", 404)
    return pack


def generate_career_pack(
    session: Session,
    *,
    owner_id: str,
    payload: CareerPackCreate,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = "career_packs:create"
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

    gap_probe = gap_repo.get_gap_analysis_for_owner(
        session, owner_id=owner_id, gap_analysis_id=payload.gap_analysis_id
    )
    if gap_probe is None:
        raise _err("gap_analysis_not_found", 404)
    revision_probe = session.get(CareerProfileRevision, gap_probe.career_profile_revision_id)
    if revision_probe is None:
        raise _integrity()
    profile = gap_repo.lock_profile_for_share(
        session, owner_id=owner_id, profile_id=revision_probe.profile_id
    )
    revision = gap_repo.lock_revision_for_share(session, gap_probe.career_profile_revision_id)
    analysis_inputs = gap_repo.lock_analysis_for_share(session, gap_probe.jd_analysis_id)
    mapping_sets = gap_repo.lock_mapping_sets_for_share(session, gap_probe.jd_analysis_id)
    scope_rows = gap_repo.lock_gap_analyses_scope(
        session,
        career_profile_revision_id=gap_probe.career_profile_revision_id,
        jd_analysis_id=gap_probe.jd_analysis_id,
    )
    gap = next((row for row in scope_rows if row.id == payload.gap_analysis_id), None)
    if gap is None:
        raise _err("gap_analysis_not_found", 404)
    existing_packs = pack_repo.lock_packs_for_gap(session, gap.id)
    if profile is None or revision is None:
        raise _err("gap_analysis_stale", 409, {"changed_inputs": ["profile_revision_status"]})

    if gap.status == "draft":
        raise _err("gap_analysis_not_confirmed", 409)
    if gap.status == "superseded":
        raise _err("gap_analysis_superseded", 409)
    if gap.status != "confirmed":
        raise _integrity()

    gap_fresh = gap_service.compute_gap_freshness(session, gap)
    if not gap_fresh["matches_current_inputs"]:
        raise _err(
            "gap_analysis_stale",
            409,
            {"changed_inputs": list(gap_fresh["changed_inputs"])},
        )
    active_sets = [row for row in mapping_sets if row.status == "active"]
    if len(active_sets) != 1 or active_sets[0].id != gap.mapping_set_id:
        raise _err("gap_analysis_stale", 409, {"changed_inputs": ["mapping_version"]})
    mapping_set = active_sets[0]
    if analysis_inputs is None or revision is None or profile is None:
        raise _err("gap_analysis_stale", 409, {"changed_inputs": ["jd_analysis_status"]})
    job_revision = mapping_repo.get_job_revision(session, gap.job_revision_id)
    job_row = jobs_repo.get_job(session, job_revision.job_id) if job_revision is not None else None
    if job_revision is None or job_row is None or job_revision.job_id != job_row.id:
        raise _integrity()

    gap_snapshot_raw = gap.input_snapshot_json
    if not isinstance(gap_snapshot_raw, dict):
        raise _integrity()
    gap_snapshot = cast(dict[str, Any], gap_snapshot_raw)
    try:
        career_snap = gap_snapshot["career_profile"]
        jd_snap = gap_snapshot["jd"]
        mapping_snap = gap_snapshot["mapping"]
        if (
            not isinstance(career_snap, dict)
            or not isinstance(jd_snap, dict)
            or not isinstance(mapping_snap, dict)
        ):
            raise _integrity()
        if career_snap["content_fingerprint"] != revision.content_fingerprint:
            raise _integrity()
        if mapping_snap["mapping_content_fingerprint"] != mapping_set.content_fingerprint:
            raise _integrity()
        jd_content_digest = str(jd_snap["jd_analysis_content_digest"])
    except (KeyError, TypeError) as exc:
        raise _integrity() from exc

    items = gap_repo.items_for_analysis(session, gap.id)
    recommendations = gap_repo.recommendations_for_analysis(session, gap.id)
    context = _build_context(session, gap=gap, items=items, recommendations=recommendations)
    try:
        sections = build_sections(context)
        validate_sections(sections)
    except (ValueError, CareerPackIntegrityError, SerializationError) as exc:
        raise _integrity() from exc

    snapshot: dict[str, Any] = {
        "schema_version": CAREER_PACK_SNAPSHOT_SCHEMA_VERSION,
        "gap_analysis": {
            "id": str(gap.id),
            "version": gap.version,
            "status_at_generation": "confirmed",
            "input_fingerprint": gap.input_fingerprint,
            "rule_version": gap.rule_version,
            "confirmed_at": _ts(gap.confirmed_at),
            "content_digest": _gap_content_digest(items, recommendations),
        },
        "career_profile_revision": {
            "id": str(revision.id),
            "profile_id": str(revision.profile_id),
            "version": revision.version,
            "content_fingerprint": revision.content_fingerprint,
        },
        "jd_analysis": {
            "id": str(gap.jd_analysis_id),
            "version": analysis_inputs.version,
            "content_digest": jd_content_digest,
        },
        "mapping_set": {
            "id": str(mapping_set.id),
            "version": mapping_set.version,
            "content_fingerprint": mapping_set.content_fingerprint,
        },
        "job": {
            "id": str(job_row.id),
            "revision_id": str(job_revision.id),
            "revision_version": job_revision.version,
            "title": str(job_row.title),
        },
        "template_version": CAREER_PACK_TEMPLATE_VERSION,
        "rule_version": CAREER_PACK_RULE_VERSION,
    }
    try:
        validate_source_snapshot(snapshot)
        fingerprint = snapshot_fingerprint(snapshot)
    except (CareerPackIntegrityError, SerializationError) as exc:
        raise _integrity() from exc

    version = max((row.version for row in existing_packs), default=0) + 1
    now = _now()
    superseded_any = False
    for row in existing_packs:
        if row.status == "draft":
            row.status = CareerPackStatus.SUPERSEDED.value
            row.updated_at = _next_updated_at(row.updated_at)
            superseded_any = True
    if superseded_any:
        # Flush supersede updates before inserting the new draft row.
        session.flush()

    pack = CareerPack(
        id=uuid.uuid4(),
        gap_analysis_id=gap.id,
        career_profile_revision_id=gap.career_profile_revision_id,
        job_revision_id=gap.job_revision_id,
        jd_analysis_id=gap.jd_analysis_id,
        mapping_set_id=gap.mapping_set_id,
        version=version,
        status=CareerPackStatus.DRAFT.value,
        template_version=CAREER_PACK_TEMPLATE_VERSION,
        rule_version=CAREER_PACK_RULE_VERSION,
        input_fingerprint=fingerprint,
        source_snapshot_json=snapshot,
        sections_json=sections,
        created_at=now,
        updated_at=now,
        confirmed_at=None,
    )
    pack_repo.insert_pack(session, pack)
    result = _detail_dto(session, pack, owner_id=owner_id, include_freshness=True)
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="career_pack",
        resource_id=pack.id,
        response_status=201,
        response_json=result,
    )
    return 201, result


def update_career_pack(
    session: Session,
    *,
    owner_id: str,
    pack_id: uuid.UUID,
    payload: CareerPackUpdate,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = f"career_packs.update:{pack_id}"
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

    pack = _owner_pack(session, owner_id=owner_id, pack_id=pack_id, for_update=True)
    snapshot, sections = _validated_parts(pack)
    if pack.status != CareerPackStatus.DRAFT.value:
        raise _err("invalid_state_transition", 409)
    if payload.expected_updated_at != pack.updated_at:
        raise _err("version_conflict", 409)

    new_sections = copy.deepcopy(sections)
    blocks_by_id: dict[str, dict[str, Any]] = {}
    for section in new_sections["sections"]:
        for block in section["blocks"]:
            blocks_by_id[str(block["block_id"])] = block

    now = _now()
    edited_at = _ts(now)
    for edit in payload.edits:
        block = blocks_by_id.get(edit.block_id)
        if block is None:
            raise _err("validation_error", 422)
        block["content"] = edit.content
        block["kind"] = "user_edited"
        block["edited"] = True
        block["edited_at"] = edited_at

    try:
        validate_sections(new_sections)
    except CareerPackIntegrityError as exc:
        raise _integrity() from exc

    pack.sections_json = new_sections
    pack.updated_at = _next_updated_at(pack.updated_at)
    session.flush()
    result = _detail_dto(session, pack, owner_id=owner_id, include_freshness=True)
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="career_pack",
        resource_id=pack.id,
        response_status=200,
        response_json=result,
    )
    return 200, result


def confirm_career_pack(
    session: Session,
    *,
    owner_id: str,
    pack_id: uuid.UUID,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = f"career_packs.confirm:{pack_id}"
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

    pack = _owner_pack(session, owner_id=owner_id, pack_id=pack_id, for_update=True)
    snapshot, _sections = _validated_parts(pack)
    if pack.status != CareerPackStatus.DRAFT.value:
        raise _err("invalid_state_transition", 409)
    packs_in_scope = pack_repo.lock_packs_for_gap(session, pack.gap_analysis_id)
    freshness = _compute_pack_freshness(session, pack=pack, snapshot=snapshot, owner_id=owner_id)
    if not freshness["matches_current_inputs"]:
        raise _err(
            "career_pack_stale",
            409,
            {"changed_inputs": list(freshness["changed_inputs"])},
        )
    now = _now()
    superseded_any = False
    for row in packs_in_scope:
        if row.id == pack.id:
            continue
        if row.status == CareerPackStatus.CONFIRMED.value:
            row.status = CareerPackStatus.SUPERSEDED.value
            row.updated_at = _next_updated_at(row.updated_at)
            superseded_any = True
    if superseded_any:
        # Flush the supersede updates first so the partial unique index
        # (one confirmed pack per gap analysis) never sees two confirmed rows.
        session.flush()
    pack.status = CareerPackStatus.CONFIRMED.value
    pack.confirmed_at = now
    pack.updated_at = _next_updated_at(pack.updated_at)
    session.flush()
    result = _detail_dto(session, pack, owner_id=owner_id, include_freshness=True)
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="career_pack",
        resource_id=pack.id,
        response_status=200,
        response_json=result,
    )
    return 200, result


def list_career_packs(
    session: Session,
    *,
    owner_id: str,
    gap_analysis_id: uuid.UUID | None,
    status: str | None,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    rows = pack_repo.list_packs(
        session,
        owner_id=owner_id,
        gap_analysis_id=gap_analysis_id,
        status=status,
        limit=limit,
        offset=offset,
    )
    return {"items": [_summary_dto(row) for row in rows], "limit": limit, "offset": offset}


def get_career_pack_detail(
    session: Session,
    *,
    owner_id: str,
    pack_id: uuid.UUID,
    include_freshness: bool,
) -> dict[str, Any]:
    pack = _owner_pack(session, owner_id=owner_id, pack_id=pack_id)
    return _detail_dto(session, pack, owner_id=owner_id, include_freshness=include_freshness)


def export_career_pack_markdown(
    session: Session,
    *,
    owner_id: str,
    pack_id: uuid.UUID,
    source_mode: str,
    include_evidence_notes: bool,
) -> tuple[str, str]:
    """Return (filename, markdown) for the current confirmed, fresh pack."""
    pack = _owner_pack(session, owner_id=owner_id, pack_id=pack_id)
    snapshot, sections = _validated_parts(pack)
    if pack.status == CareerPackStatus.DRAFT.value:
        raise _err("career_pack_not_confirmed", 409)
    if pack.status == CareerPackStatus.SUPERSEDED.value:
        raise _err("career_pack_superseded", 409)
    if pack.status != CareerPackStatus.CONFIRMED.value:
        raise _integrity()
    newer_confirmed = session.execute(
        select(CareerPack.id)
        .where(
            CareerPack.gap_analysis_id == pack.gap_analysis_id,
            CareerPack.status == CareerPackStatus.CONFIRMED.value,
            CareerPack.version > pack.version,
        )
        .limit(1)
    ).first()
    if newer_confirmed is not None:
        raise _err("career_pack_superseded", 409)
    freshness = _compute_pack_freshness(session, pack=pack, snapshot=snapshot, owner_id=owner_id)
    if not freshness["matches_current_inputs"]:
        raise _err(
            "career_pack_stale",
            409,
            {"changed_inputs": list(freshness["changed_inputs"])},
        )
    job_meta = snapshot.get("job")
    job_title = str(job_meta.get("title") or "") if isinstance(job_meta, dict) else ""
    pack_meta = {
        "version": pack.version,
        "status": pack.status,
        "job_title": job_title,
        "template_version": pack.template_version,
        "rule_version": pack.rule_version,
        "input_fingerprint": pack.input_fingerprint,
        "created_at": pack.created_at,
        "confirmed_at": pack.confirmed_at,
    }
    markdown = render_markdown(
        pack=pack_meta,
        sections_doc=sections,
        source_mode=source_mode,
        include_evidence_notes=include_evidence_notes,
    )
    filename = f"career-pack-v{pack.version}-{str(pack.id)[:8]}.md"
    return filename, markdown
