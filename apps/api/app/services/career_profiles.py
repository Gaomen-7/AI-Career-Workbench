"""M1 Career Profile service (P3.1 WP1; D01/D05).

Implements M1-01..M1-08 with server-side owner scope, archive gating, lock
order (profile row lock; skill_catalog FOR SHARE by id ASC), strict date and
evidence validation, M1 revision fingerprint, internal RuleAssessmentService
source generation and P3 idempotency ledger in the same transaction.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, cast

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.domain.jd.entities import Job
from app.domain.p2.entities import EngineeringEvidence, ProjectContribution
from app.domain.profile.date_rules import (
    DateValidationError,
    derive_date_order,
    validate_record_dates,
    validate_target_date,
)
from app.domain.profile.entities import (
    CareerGoal,
    CareerProfile,
    CareerProfileRevision,
    CareerSkillEvidence,
    EducationRecord,
    ProfileSkill,
    SkillAssessment,
    SkillCatalog,
    WorkExperienceRecord,
)
from app.domain.profile.enums import (
    M1_RULE_VERSION,
    PROFILE_SCHEMA_VERSION,
)
from app.domain.profile.evidence_rules import derive_evidence_view
from app.domain.profile.fingerprints import m1_content_fingerprint
from app.domain.profile.schemas import ProfileCreate, ProfileUpdate, RevisionCreate
from app.domain.profile.validators import (
    ProfileValidationError,
    validate_revision_payload,
)
from app.repositories import career_profiles as repo
from app.services import p3_idempotency as idem
from app.services.rule_assessment_service import (
    InvalidRuleAssessmentInput,
    RuleAssessmentService,
)

_MESSAGES: dict[str, str] = {
    "validation_error": "Request validation failed",
    "date_year_out_of_range": "Date year must be within 1000..9999",
    "date_order_invalid": "Date range is invalid",
    "career_profile_not_found": "Career profile not found",
    "profile_revision_not_found": "Profile revision not found",
    "profile_archived": "Career profile is archived",
    "version_conflict": "Version conflict",
    "idempotency_conflict": "Idempotency key conflict",
    "parent_revision_invalid": "Parent revision is invalid",
    "skill_not_found": "Skill not found",
    "skill_deprecated": "Skill is deprecated",
    "duplicate_skill_declaration": "Duplicate skill declaration",
    "cross_revision_reference": "Cross-revision reference is invalid",
    "skill_evidence_mismatch": "Skill evidence does not match the skill declaration",
    "evidence_not_found": "Engineering evidence not found",
    "contribution_not_found": "Project contribution not found",
    "invalid_state_transition": "Invalid state transition",
    "internal_error": "Internal error",
}

_ORIGIN_ORDER = {"manual_review": 0, "rule_based": 1, "self_declared": 2}


def _err(code: str, status: int = 422) -> AppError:
    return AppError(code, _MESSAGES.get(code, "Request failed"), status)


def _ts(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.astimezone(UTC).isoformat()


def _next_updated_at(old: datetime) -> datetime:
    now = datetime.now(UTC)
    floor = old + timedelta(microseconds=1)
    return now if now > floor else floor


def _profile_summary(profile: CareerProfile) -> dict[str, Any]:
    return {
        "id": str(profile.id),
        "title": profile.title,
        "status": profile.status,
        "created_at": _ts(profile.created_at),
        "updated_at": _ts(profile.updated_at),
    }


def _revision_summary(revision: CareerProfileRevision, counts: dict[str, int]) -> dict[str, Any]:
    return {
        "id": str(revision.id),
        "profile_id": str(revision.profile_id),
        "version": revision.version,
        "parent_revision_id": (
            str(revision.parent_revision_id) if revision.parent_revision_id else None
        ),
        "status": revision.status,
        "schema_version": revision.schema_version,
        "content_fingerprint": revision.content_fingerprint,
        "headline": revision.headline,
        "created_at": _ts(revision.created_at),
        "updated_at": _ts(revision.updated_at),
        "confirmed_at": _ts(revision.confirmed_at),
        "counts": counts,
    }


def _count_rows(children: dict[str, list[Any]]) -> dict[str, int]:
    return {
        "education_records": len(children["education_records"]),
        "work_experience_records": len(children["work_experience_records"]),
        "career_goals": len(children["career_goals"]),
        "profile_skills": len(children["profile_skills"]),
        "skill_assessments": len(children["skill_assessments"]),
        "career_skill_evidence": len(children["career_skill_evidence"]),
    }


def _date_order_fields(
    start: Any, start_precision: Any, end: Any, end_precision: Any, is_current: bool
) -> dict[str, object]:
    order = derive_date_order(start, start_precision, end, end_precision, is_current)
    return {"date_order_status": order.status, "date_order_reason": order.reason}


# ---------------------------------------------------------------------------
# M1-01 create, M1-02 list, M1-03 detail
# ---------------------------------------------------------------------------


def create_profile(
    session: Session,
    *,
    owner_id: str,
    payload: ProfileCreate,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = "career_profiles:create"
    existing = idem.lookup(session, operation=operation, idempotency_key=idempotency_key)
    if existing is not None:
        return idem.replay(existing, request_hash_value=request_hash_value)
    try:
        with session.begin_nested():
            profile = repo.create_profile(session, owner_id=owner_id, title=payload.title)
            response = _profile_summary(profile)
            idem.record_success(
                session,
                operation=operation,
                idempotency_key=idempotency_key,
                request_hash_value=request_hash_value,
                resource_type="career_profile",
                resource_id=profile.id,
                response_status=201,
                response_json=response,
            )
    except IntegrityError:
        existing = idem.lookup(session, operation=operation, idempotency_key=idempotency_key)
        if existing is None:
            raise
        return idem.replay(existing, request_hash_value=request_hash_value)
    return 201, response


def list_profiles(
    session: Session, *, owner_id: str, status: str | None, limit: int, offset: int
) -> dict[str, Any]:
    rows = repo.list_profiles(session, owner_id=owner_id, status=status, limit=limit, offset=offset)
    return {"items": [_profile_summary(row) for row in rows], "limit": limit, "offset": offset}


def get_profile_detail(session: Session, *, owner_id: str, profile_id: uuid.UUID) -> dict[str, Any]:
    profile = repo.get_profile(session, owner_id=owner_id, profile_id=profile_id)
    if profile is None:
        raise _err("career_profile_not_found", 404)
    draft = repo.draft_revision(session, profile_id)
    confirmed = repo.confirmed_revision(session, profile_id)
    return {
        **_profile_summary(profile),
        "current_confirmed_revision_id": str(confirmed.id) if confirmed else None,
        "draft_revision_id": str(draft.id) if draft else None,
    }


# ---------------------------------------------------------------------------
# M1-04 PATCH profile
# ---------------------------------------------------------------------------


def update_profile(
    session: Session,
    *,
    owner_id: str,
    profile_id: uuid.UUID,
    payload: ProfileUpdate,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = f"career_profiles.update:{profile_id}"
    existing = idem.lookup(session, operation=operation, idempotency_key=idempotency_key)
    if existing is not None:
        return idem.replay(existing, request_hash_value=request_hash_value)
    profile = repo.get_profile(session, owner_id=owner_id, profile_id=profile_id, for_update=True)
    if profile is None:
        raise _err("career_profile_not_found", 404)
    existing = idem.lookup(session, operation=operation, idempotency_key=idempotency_key)
    if existing is not None:
        return idem.replay(existing, request_hash_value=request_hash_value)
    fields = payload.model_fields_set
    title_provided = "title" in fields
    status_provided = "status" in fields
    new_status = payload.status if status_provided else None
    # L4 field checks already done by schema (non-blank, types, enums).
    if profile.status == "archived":
        # Only pure reactivation is allowed; everything else is 409 profile_archived.
        if not (status_provided and new_status == "active" and not title_provided):
            raise _err("profile_archived", 409)
    # L5 version token (after archive gate per D05 M1-04 order).
    if payload.expected_updated_at != profile.updated_at:
        raise _err("version_conflict", 409)
    if title_provided:
        assert payload.title is not None
        profile.title = payload.title
    if status_provided:
        assert new_status is not None
        profile.status = new_status
    profile.updated_at = _next_updated_at(profile.updated_at)
    session.flush()
    response = _profile_summary(profile)
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="career_profile",
        resource_id=profile.id,
        response_status=200,
        response_json=response,
    )
    return 200, response


# ---------------------------------------------------------------------------
# M1-05 create revision
# ---------------------------------------------------------------------------


def _validate_payload_errors(payload: RevisionCreate) -> None:
    try:
        validate_revision_payload(payload)
    except DateValidationError as exc:
        raise _err(exc.code, 422) from exc
    except ProfileValidationError as exc:
        raise _err(exc.code, 422) from exc


def _check_p2_references(session: Session, payload: RevisionCreate) -> None:
    eng_ids: list[uuid.UUID] = []
    contrib_ids: list[uuid.UUID] = []
    job_ids: set[uuid.UUID] = set()
    for goal in payload.career_goals:
        if goal.target_job_id is not None:
            job_ids.add(goal.target_job_id)
    for skill in payload.profile_skills:
        for evidence in skill.evidence:
            if evidence.engineering_evidence_id is not None:
                eng_ids.append(evidence.engineering_evidence_id)
            if evidence.project_contribution_id is not None:
                contrib_ids.append(evidence.project_contribution_id)
    if eng_ids:
        found = set(repo.engineering_evidence_facts(session, eng_ids))
        if any(evidence_id not in found for evidence_id in eng_ids):
            raise _err("evidence_not_found", 422)
    if contrib_ids:
        found_contrib = repo.contribution_ids_exist(session, contrib_ids)
        if any(cid not in found_contrib for cid in contrib_ids):
            raise _err("contribution_not_found", 422)
    if job_ids:
        found_jobs = set(session.scalars(select(Job.id).where(Job.id.in_(sorted(job_ids)))).all())
        if any(jid not in found_jobs for jid in job_ids):
            raise _err("validation_error", 422)


def _select_parent(
    session: Session, *, profile_id: uuid.UUID, explicit: uuid.UUID | None
) -> uuid.UUID | None:
    if explicit is not None:
        parent = session.scalars(
            select(CareerProfileRevision).where(
                CareerProfileRevision.id == explicit,
                CareerProfileRevision.profile_id == profile_id,
            )
        ).one_or_none()
        if parent is None or parent.status == "draft":
            raise _err("parent_revision_invalid", 422)
        return parent.id
    confirmed = repo.confirmed_revision(session, profile_id)
    if confirmed is not None:
        return confirmed.id
    latest_superseded = session.scalars(
        select(CareerProfileRevision)
        .where(
            CareerProfileRevision.profile_id == profile_id,
            CareerProfileRevision.status == "superseded",
        )
        .order_by(CareerProfileRevision.version.desc())
        .limit(1)
    ).one_or_none()
    if latest_superseded is not None:
        return latest_superseded.id
    return None


def create_revision(
    session: Session,
    *,
    owner_id: str,
    profile_id: uuid.UUID,
    payload: RevisionCreate,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = f"career_profiles.revisions.create:{profile_id}"
    existing = idem.lookup(session, operation=operation, idempotency_key=idempotency_key)
    if existing is not None:
        return idem.replay(existing, request_hash_value=request_hash_value)
    profile = repo.get_profile(session, owner_id=owner_id, profile_id=profile_id, for_update=True)
    if profile is None:
        raise _err("career_profile_not_found", 404)
    existing = idem.lookup(session, operation=operation, idempotency_key=idempotency_key)
    if existing is not None:
        return idem.replay(existing, request_hash_value=request_hash_value)

    # L4 domain validation (before parent / catalog / archive; D05 §6.5.2 order).
    _validate_payload_errors(payload)
    _check_p2_references(session, payload)
    parent_id = _select_parent(session, profile_id=profile_id, explicit=payload.parent_revision_id)

    skill_ids_sorted = sorted({skill.skill_id for skill in payload.profile_skills})
    locked_skills = repo.lock_skill_catalog_rows(session, skill_ids_sorted)
    for skill_id in skill_ids_sorted:
        status = locked_skills.get(skill_id)
        if status is None:
            raise _err("skill_not_found", 422)
        if status != "active":
            raise _err("skill_deprecated", 422)

    if profile.status == "archived":
        raise _err("profile_archived", 409)

    now = datetime.now(UTC)
    version = repo.latest_version(session, profile_id) + 1
    old_draft = repo.draft_revision(session, profile_id)
    if old_draft is not None:
        old_draft.status = "superseded"
        old_draft.updated_at = max(now, old_draft.updated_at + timedelta(microseconds=1))

    revision_id = uuid.uuid4()
    revision = CareerProfileRevision(
        id=revision_id,
        profile_id=profile_id,
        version=version,
        parent_revision_id=parent_id,
        status="draft",
        schema_version=PROFILE_SCHEMA_VERSION,
        headline=payload.headline,
        summary=payload.summary,
        change_summary=payload.change_summary,
        content_fingerprint="0" * 64,
        created_at=now,
        updated_at=now,
        confirmed_at=None,
    )

    # Build sub-rows (server-generated UUIDs).
    education_rows: list[EducationRecord] = []
    education_ids: dict[str, uuid.UUID] = {}
    for edu_item in payload.education_records:
        dates = validate_record_dates(
            start_date=edu_item.start_date,
            start_date_precision=edu_item.start_date_precision,
            end_date=edu_item.end_date,
            end_date_precision=edu_item.end_date_precision,
            is_current=edu_item.is_current,
        )
        row_id = uuid.uuid4()
        education_ids[edu_item.client_ref] = row_id
        education_rows.append(
            EducationRecord(
                id=row_id,
                revision_id=revision_id,
                institution=edu_item.institution,
                degree=edu_item.degree,
                field_of_study=edu_item.field_of_study,
                start_date=dates.start_date,
                start_date_precision=dates.start_date_precision,
                end_date=dates.end_date,
                end_date_precision=dates.end_date_precision,
                is_current=edu_item.is_current,
                description=edu_item.description,
                highlights_json=list(edu_item.highlights),
                sort_order=edu_item.sort_order,
                created_at=now,
            )
        )
    work_rows: list[WorkExperienceRecord] = []
    work_ids: dict[str, uuid.UUID] = {}
    for work_item in payload.work_experience_records:
        dates = validate_record_dates(
            start_date=work_item.start_date,
            start_date_precision=work_item.start_date_precision,
            end_date=work_item.end_date,
            end_date_precision=work_item.end_date_precision,
            is_current=work_item.is_current,
        )
        row_id = uuid.uuid4()
        work_ids[work_item.client_ref] = row_id
        work_rows.append(
            WorkExperienceRecord(
                id=row_id,
                revision_id=revision_id,
                organization=work_item.organization,
                role_title=work_item.role_title,
                employment_type=work_item.employment_type,
                start_date=dates.start_date,
                start_date_precision=dates.start_date_precision,
                end_date=dates.end_date,
                end_date_precision=dates.end_date_precision,
                is_current=work_item.is_current,
                description=work_item.description,
                highlights_json=list(work_item.highlights),
                sort_order=work_item.sort_order,
                created_at=now,
            )
        )
    goal_rows: list[CareerGoal] = []
    for goal_item in payload.career_goals:
        target_date, target_precision = validate_target_date(
            goal_item.target_date, goal_item.target_date_precision
        )
        goal_rows.append(
            CareerGoal(
                id=uuid.uuid4(),
                revision_id=revision_id,
                title=goal_item.title,
                target_role=goal_item.target_role,
                target_industry=goal_item.target_industry,
                description=goal_item.description,
                target_date=target_date,
                target_date_precision=target_precision,
                target_job_id=goal_item.target_job_id,
                sort_order=goal_item.sort_order,
                created_at=now,
            )
        )
    skill_rows: list[ProfileSkill] = []
    assessment_rows: list[SkillAssessment] = []
    evidence_rows: list[CareerSkillEvidence] = []
    rule_service = RuleAssessmentService()
    for skill in payload.profile_skills:
        profile_skill_id = uuid.uuid4()
        profile_skill = ProfileSkill(
            id=profile_skill_id,
            revision_id=revision_id,
            skill_id=skill.skill_id,
            self_assessed_theory_level=skill.self_assessed_theory_level,
            self_assessed_practice_level=skill.self_assessed_practice_level,
            declaration_note=skill.declaration_note,
            created_at=now,
        )
        skill_rows.append(profile_skill)
        if (
            skill.self_assessed_theory_level is not None
            or skill.self_assessed_practice_level is not None
        ):
            assessment_rows.append(
                SkillAssessment(
                    id=uuid.uuid4(),
                    revision_id=revision_id,
                    profile_skill_id=profile_skill_id,
                    assessment_origin="self_declared",
                    rule_version=None,
                    assessed_theory_level=skill.self_assessed_theory_level,
                    assessed_practice_level=skill.self_assessed_practice_level,
                    summary=None,
                    created_at=now,
                )
            )
        if skill.manual_review is not None:
            assessment_rows.append(
                SkillAssessment(
                    id=uuid.uuid4(),
                    revision_id=revision_id,
                    profile_skill_id=profile_skill_id,
                    assessment_origin="manual_review",
                    rule_version=None,
                    assessed_theory_level=skill.manual_review.assessed_theory_level,
                    assessed_practice_level=skill.manual_review.assessed_practice_level,
                    summary=skill.manual_review.summary,
                    created_at=now,
                )
            )
        try:
            rule_theory, rule_practice = rule_service.evaluate(
                self_assessed_theory_level=skill.self_assessed_theory_level,
                self_assessed_practice_level=skill.self_assessed_practice_level,
            )
        except InvalidRuleAssessmentInput as exc:
            raise _err("internal_error", 500) from exc
        if rule_theory is not None or rule_practice is not None:
            assessment_rows.append(
                SkillAssessment(
                    id=uuid.uuid4(),
                    revision_id=revision_id,
                    profile_skill_id=profile_skill_id,
                    assessment_origin="rule_based",
                    rule_version=M1_RULE_VERSION,
                    assessed_theory_level=rule_theory,
                    assessed_practice_level=rule_practice,
                    summary=None,
                    created_at=now,
                )
            )
        for evidence in skill.evidence:
            education_id = (
                education_ids[evidence.education_record_ref]
                if evidence.education_record_ref is not None
                else None
            )
            work_id = (
                work_ids[evidence.work_experience_record_ref]
                if evidence.work_experience_record_ref is not None
                else None
            )
            evidence_rows.append(
                CareerSkillEvidence(
                    id=uuid.uuid4(),
                    revision_id=revision_id,
                    profile_skill_id=profile_skill_id,
                    assessment_id=None,
                    evidence_kind=evidence.evidence_kind,
                    education_record_id=education_id,
                    work_experience_record_id=work_id,
                    engineering_evidence_id=evidence.engineering_evidence_id,
                    project_contribution_id=evidence.project_contribution_id,
                    source_reference=evidence.source_reference,
                    note=evidence.note,
                    support_role=evidence.support_role,
                    created_at=now,
                )
            )

    fingerprint_args: dict[str, Any] = {
        "profile_id": profile_id,
        "version": version,
        "parent_revision_id": parent_id,
        "headline": payload.headline,
        "summary": payload.summary,
        "education_records": education_rows,
        "work_experience_records": work_rows,
        "career_goals": goal_rows,
        "profile_skills": skill_rows,
        "skill_assessments": assessment_rows,
        "career_skill_evidence": evidence_rows,
    }
    fingerprint = m1_content_fingerprint(**fingerprint_args)
    revision.content_fingerprint = fingerprint
    if m1_content_fingerprint(**fingerprint_args) != fingerprint:
        raise _err("internal_error", 500)

    repo.insert_revision_bundle(
        session,
        revision=revision,
        education_rows=education_rows,
        work_rows=work_rows,
        goal_rows=goal_rows,
        skill_rows=skill_rows,
        assessment_rows=assessment_rows,
        evidence_rows=evidence_rows,
    )
    profile.updated_at = _next_updated_at(profile.updated_at)
    session.flush()

    counts = {
        "education_records": len(education_rows),
        "work_experience_records": len(work_rows),
        "career_goals": len(goal_rows),
        "profile_skills": len(skill_rows),
        "skill_assessments": len(assessment_rows),
        "career_skill_evidence": len(evidence_rows),
    }
    response = _revision_summary(revision, counts)
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="profile_revision",
        resource_id=revision.id,
        response_status=201,
        response_json=response,
    )
    return 201, response


def list_revisions(
    session: Session,
    *,
    owner_id: str,
    profile_id: uuid.UUID,
    status: str | None,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    profile = repo.get_profile(session, owner_id=owner_id, profile_id=profile_id)
    if profile is None:
        raise _err("career_profile_not_found", 404)
    revisions = repo.list_revisions(
        session, owner_id=owner_id, profile_id=profile_id, status=status
    )
    page = revisions[offset : offset + limit]
    items: list[dict[str, Any]] = []
    for revision in page:
        children = repo.revision_children(session, revision.id)
        items.append(_revision_summary(revision, _count_rows(children)))
    return {"items": items, "limit": limit, "offset": offset}


# ---------------------------------------------------------------------------
# M1-07 revision detail
# ---------------------------------------------------------------------------


def _education_dict(row: EducationRecord) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "revision_id": str(row.revision_id),
        "institution": row.institution,
        "degree": row.degree,
        "field_of_study": row.field_of_study,
        "start_date": row.start_date.isoformat() if row.start_date else None,
        "start_date_precision": row.start_date_precision,
        "end_date": row.end_date.isoformat() if row.end_date else None,
        "end_date_precision": row.end_date_precision,
        "is_current": row.is_current,
        "description": row.description,
        "highlights_json": row.highlights_json,
        "sort_order": row.sort_order,
        "created_at": _ts(row.created_at),
        **_date_order_fields(
            row.start_date,
            row.start_date_precision,
            row.end_date,
            row.end_date_precision,
            row.is_current,
        ),
    }


def _work_dict(row: WorkExperienceRecord) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "revision_id": str(row.revision_id),
        "organization": row.organization,
        "role_title": row.role_title,
        "employment_type": row.employment_type,
        "start_date": row.start_date.isoformat() if row.start_date else None,
        "start_date_precision": row.start_date_precision,
        "end_date": row.end_date.isoformat() if row.end_date else None,
        "end_date_precision": row.end_date_precision,
        "is_current": row.is_current,
        "description": row.description,
        "highlights_json": row.highlights_json,
        "sort_order": row.sort_order,
        "created_at": _ts(row.created_at),
        **_date_order_fields(
            row.start_date,
            row.start_date_precision,
            row.end_date,
            row.end_date_precision,
            row.is_current,
        ),
    }


def _goal_dict(row: CareerGoal) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "revision_id": str(row.revision_id),
        "title": row.title,
        "target_role": row.target_role,
        "target_industry": row.target_industry,
        "description": row.description,
        "target_date": row.target_date.isoformat() if row.target_date else None,
        "target_date_precision": row.target_date_precision,
        "target_job_id": str(row.target_job_id) if row.target_job_id else None,
        "sort_order": row.sort_order,
        "created_at": _ts(row.created_at),
    }


def _assessment_dict(row: SkillAssessment) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "revision_id": str(row.revision_id),
        "profile_skill_id": str(row.profile_skill_id),
        "assessment_origin": row.assessment_origin,
        "rule_version": row.rule_version,
        "assessed_theory_level": row.assessed_theory_level,
        "assessed_practice_level": row.assessed_practice_level,
        "summary": row.summary,
        "created_at": _ts(row.created_at),
    }


def get_revision_detail(
    session: Session, *, owner_id: str, revision_id: uuid.UUID
) -> dict[str, Any]:
    revision = repo.get_revision(session, owner_id=owner_id, revision_id=revision_id)
    if revision is None:
        raise _err("profile_revision_not_found", 404)
    children = repo.revision_children(session, revision.id)
    education_rows_d = cast(list[EducationRecord], children["education_records"])
    work_rows_d = cast(list[WorkExperienceRecord], children["work_experience_records"])
    goal_rows_d = cast(list[CareerGoal], children["career_goals"])
    skills = cast(list[ProfileSkill], children["profile_skills"])
    assessments = cast(list[SkillAssessment], children["skill_assessments"])
    evidence_rows = cast(list[CareerSkillEvidence], children["career_skill_evidence"])
    # D05 G01-N07: historical dirty rows whose child references point outside this
    # revision must fail closed instead of being served as a valid revision.
    skill_row_ids = {skill.id for skill in skills}
    education_ids = {row.id for row in education_rows_d}
    work_ids = {row.id for row in work_rows_d}
    assessment_ids = {row.id for row in assessments}
    for assessment_row in assessments:
        if assessment_row.profile_skill_id not in skill_row_ids:
            raise _err("internal_error", 500)
    for evidence_row in evidence_rows:
        if evidence_row.profile_skill_id not in skill_row_ids:
            raise _err("internal_error", 500)
        if (
            evidence_row.education_record_id is not None
            and evidence_row.education_record_id not in education_ids
        ):
            raise _err("internal_error", 500)
        if (
            evidence_row.work_experience_record_id is not None
            and evidence_row.work_experience_record_id not in work_ids
        ):
            raise _err("internal_error", 500)
        if (
            evidence_row.assessment_id is not None
            and evidence_row.assessment_id not in assessment_ids
        ):
            raise _err("internal_error", 500)
    skill_ids = [skill.skill_id for skill in skills]
    catalog: dict[uuid.UUID, SkillCatalog] = {}
    if skill_ids:
        catalog_rows = session.scalars(
            select(SkillCatalog).where(SkillCatalog.id.in_(sorted(set(skill_ids))))
        ).all()
        catalog = {row.id: row for row in catalog_rows}
    eng_ids = sorted(
        {row.engineering_evidence_id for row in evidence_rows if row.engineering_evidence_id}
    )
    facts: dict[uuid.UUID, tuple[str, str]] = {}
    if eng_ids:
        eng_rows = session.scalars(
            select(EngineeringEvidence).where(EngineeringEvidence.id.in_(eng_ids))
        ).all()
        facts = {row.id: (row.source_type, row.verification_status) for row in eng_rows}
    contrib_ids = sorted(
        {row.project_contribution_id for row in evidence_rows if row.project_contribution_id}
    )
    if contrib_ids:
        existing_contrib = set(
            session.scalars(
                select(ProjectContribution.id).where(ProjectContribution.id.in_(contrib_ids))
            ).all()
        )
        if any(cid not in existing_contrib for cid in contrib_ids):
            raise _err("internal_error", 500)

    def evidence_dict(row: CareerSkillEvidence) -> dict[str, Any]:
        source_type, verification = (None, None)
        if row.evidence_kind == "engineering_evidence" and row.engineering_evidence_id:
            source_type, verification = facts.get(row.engineering_evidence_id, (None, None))
        derived = derive_evidence_view(
            evidence_kind=row.evidence_kind,
            support_role=row.support_role,
            p2_source_type=source_type,
            p2_verification_status=verification,
        )
        return {
            "id": str(row.id),
            "revision_id": str(row.revision_id),
            "profile_skill_id": str(row.profile_skill_id),
            "assessment_id": str(row.assessment_id) if row.assessment_id else None,
            "evidence_kind": row.evidence_kind,
            "education_record_id": (
                str(row.education_record_id) if row.education_record_id else None
            ),
            "work_experience_record_id": (
                str(row.work_experience_record_id) if row.work_experience_record_id else None
            ),
            "engineering_evidence_id": (
                str(row.engineering_evidence_id) if row.engineering_evidence_id else None
            ),
            "project_contribution_id": (
                str(row.project_contribution_id) if row.project_contribution_id else None
            ),
            "source_reference": row.source_reference,
            "note": row.note,
            "support_role": row.support_role,
            "created_at": _ts(row.created_at),
            **derived,
        }

    assessments_by_skill: dict[uuid.UUID, list[SkillAssessment]] = {}
    for assessment in assessments:
        assessments_by_skill.setdefault(assessment.profile_skill_id, []).append(assessment)
    evidence_by_skill: dict[uuid.UUID, list[CareerSkillEvidence]] = {}
    for row in evidence_rows:
        evidence_by_skill.setdefault(row.profile_skill_id, []).append(row)

    skill_dtos: list[dict[str, Any]] = []
    for skill in skills:
        skill_assessments = sorted(
            assessments_by_skill.get(skill.id, []),
            key=lambda a: (_ORIGIN_ORDER.get(a.assessment_origin, 9), str(a.id)),
        )
        skill_evidence = sorted(
            evidence_by_skill.get(skill.id, []),
            key=lambda e: (e.evidence_kind, str(e.id)),
        )
        catalog_row = catalog.get(skill.skill_id)
        dto: dict[str, Any] = {
            "id": str(skill.id),
            "revision_id": str(skill.revision_id),
            "skill_id": str(skill.skill_id),
            "self_assessed_theory_level": skill.self_assessed_theory_level,
            "self_assessed_practice_level": skill.self_assessed_practice_level,
            "declaration_note": skill.declaration_note,
            "created_at": _ts(skill.created_at),
            "assessments": [_assessment_dict(a) for a in skill_assessments],
            "evidence": [evidence_dict(e) for e in skill_evidence],
            "skill_display": (
                {
                    "id": str(catalog_row.id),
                    "skill_key": catalog_row.skill_key,
                    "name": catalog_row.name,
                    "category": catalog_row.category,
                    "status": catalog_row.status,
                    "taxonomy_version": catalog_row.taxonomy_version,
                }
                if catalog_row is not None
                else None
            ),
        }
        skill_dtos.append(dto)

    return {
        "id": str(revision.id),
        "profile_id": str(revision.profile_id),
        "version": revision.version,
        "parent_revision_id": (
            str(revision.parent_revision_id) if revision.parent_revision_id else None
        ),
        "status": revision.status,
        "schema_version": revision.schema_version,
        "headline": revision.headline,
        "summary": revision.summary,
        "change_summary": revision.change_summary,
        "content_fingerprint": revision.content_fingerprint,
        "created_at": _ts(revision.created_at),
        "updated_at": _ts(revision.updated_at),
        "confirmed_at": _ts(revision.confirmed_at),
        "education_records": [_education_dict(r) for r in education_rows_d],
        "work_experience_records": [_work_dict(r) for r in work_rows_d],
        "career_goals": [_goal_dict(r) for r in goal_rows_d],
        "profile_skills": skill_dtos,
    }


# ---------------------------------------------------------------------------
# M1-08 confirm revision
# ---------------------------------------------------------------------------


def confirm_revision(
    session: Session,
    *,
    owner_id: str,
    revision_id: uuid.UUID,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = f"career_profiles.revisions.confirm:{revision_id}"
    existing = idem.lookup(session, operation=operation, idempotency_key=idempotency_key)
    if existing is not None:
        return idem.replay(existing, request_hash_value=request_hash_value)
    located = repo.get_revision(session, owner_id=owner_id, revision_id=revision_id)
    if located is None:
        raise _err("profile_revision_not_found", 404)
    profile = repo.get_profile(
        session, owner_id=owner_id, profile_id=located.profile_id, for_update=True
    )
    if profile is None:
        raise _err("profile_revision_not_found", 404)
    current_confirmed = repo.confirmed_revision(session, profile.id)
    lock_ids = sorted({revision_id} | ({current_confirmed.id} if current_confirmed else set()))
    locked: dict[uuid.UUID, CareerProfileRevision] = {}
    for lock_id in lock_ids:
        row = repo.lock_revision(session, lock_id)
        if row is not None:
            locked[lock_id] = row
    existing = idem.lookup(session, operation=operation, idempotency_key=idempotency_key)
    if existing is not None:
        return idem.replay(existing, request_hash_value=request_hash_value)
    target = locked.get(revision_id)
    if target is None or target.profile_id != profile.id:
        raise _err("profile_revision_not_found", 404)
    if target.status != "draft":
        raise _err("invalid_state_transition", 409)
    if profile.status == "archived":
        raise _err("profile_archived", 409)
    now = datetime.now(UTC)
    old_confirmed = locked.get(current_confirmed.id) if current_confirmed else None
    if old_confirmed is not None and old_confirmed.id != target.id:
        old_confirmed.status = "superseded"
        old_confirmed.updated_at = max(now, old_confirmed.updated_at + timedelta(microseconds=1))
        session.flush()
    target.status = "confirmed"
    target.confirmed_at = now
    target.updated_at = max(now, target.updated_at + timedelta(microseconds=1))
    profile.updated_at = _next_updated_at(profile.updated_at)
    session.flush()
    children = repo.revision_children(session, target.id)
    response = _revision_summary(target, _count_rows(children))
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="profile_revision",
        resource_id=target.id,
        response_status=200,
        response_json=response,
    )
    return 200, response
