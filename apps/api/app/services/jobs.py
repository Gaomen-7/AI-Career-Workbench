"""MVP-JD-CORE Services: Jobs, immutable JD revisions, manual JD analyses (ADR-MVP-001).

Each function runs inside the caller's single transaction (``run_in_transaction``)
and returns ``(http_status, payload)``. All writes require an idempotency key
recorded through the shared ``p3_idempotency`` helpers. Domain validation is
delegated to the frozen P1 repositories/validators: nothing here re-implements
BR-05, evidence slice checks or capability-key uniqueness.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.domain.jd.entities import JdAnalysis, Job, JobRevision, Requirement, RequirementEvidence
from app.domain.jd.enums import (
    ANALYSIS_SCHEMA_VERSION,
    TAXONOMY_VERSION,
    AnalysisOrigin,
    AnalysisStatus,
    CapabilityCategory,
    Importance,
    RequirementType,
    RequirementTypeSource,
    SourceType,
)
from app.domain.jd.http_schemas import (
    JdAnalysisCreateRequest,
    JobCreateRequest,
    RequirementInRequest,
    RevisionCreateRequest,
    derive_capability_key,
)
from app.domain.jd.schemas import (
    AnalysisBundle,
    EvidenceIn,
    JobCreate,
    RequirementIn,
    RevisionCreate,
    RevisionMetadata,
)
from app.domain.jd.validators import is_valid_analysis_transition
from app.repositories import DomainValidationError, DuplicateVersionError
from app.repositories import analyses as analyses_repo
from app.repositories import jobs as jobs_repo
from app.repositories import revisions as revisions_repo
from app.repositories.gap_analyses import requirement_evidence_for_analysis
from app.repositories.skill_mappings import requirements_for_analysis
from app.services import p3_idempotency as idem

_MESSAGES: dict[str, str] = {
    "job_not_found": "Job not found",
    "job_revision_not_found": "Job revision not found",
    "analysis_not_found": "JD analysis not found",
    "invalid_state_transition": "Invalid state transition",
    "validation_error": "Request validation failed",
    "version_conflict": "Concurrent update conflict, please retry",
    "idempotency_conflict": "Idempotency-Key was already used with a different request",
}

_PROVENANCE: dict[str, Any] = {
    "entry_mode": "manual",
    "schema_version": ANALYSIS_SCHEMA_VERSION,
    "taxonomy_version": TAXONOMY_VERSION,
    "source": "user_entered",
}


def _err(code: str, status: int, details: dict[str, Any] | None = None) -> AppError:
    return AppError(code, _MESSAGES.get(code, "Request failed"), status, details)


def _ts(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.astimezone(UTC).isoformat()


def _lookup_replay(
    session: Session, *, operation: str, idempotency_key: str, request_hash_value: str
) -> tuple[int, dict[str, Any]] | None:
    record = idem.lookup(session, operation=operation, idempotency_key=idempotency_key)
    if record is None:
        return None
    return idem.replay(record, request_hash_value=request_hash_value)


def _lock_idempotency_key(session: Session, *, operation: str, idempotency_key: str) -> None:
    """Serialize same-key requests on collection-level creates (xact-scoped)."""
    session.execute(
        text("SELECT pg_advisory_xact_lock(hashtext(:lock_key))"),
        {"lock_key": f"mvp_jd:{operation}:{idempotency_key}"},
    )


# ---------------------------------------------------------------------------
# DTOs
# ---------------------------------------------------------------------------


def _revision_summary_dto(revision: JobRevision) -> dict[str, Any]:
    return {
        "id": str(revision.id),
        "job_id": str(revision.job_id),
        "version": revision.version,
        "content_hash": revision.content_hash,
        "metadata": dict(revision.metadata_json or {}),
        "created_at": _ts(revision.created_at),
    }


def _revision_detail_dto(revision: JobRevision, *, job_title: str | None) -> dict[str, Any]:
    payload = _revision_summary_dto(revision)
    payload["job_title"] = job_title
    payload["raw_jd"] = revision.raw_jd
    return payload


def _job_dto(job: Job, latest: JobRevision | None) -> dict[str, Any]:
    return {
        "id": str(job.id),
        "title": job.title,
        "company": job.company,
        "source_url": job.source_url,
        "status": job.status,
        "created_at": _ts(job.created_at),
        "updated_at": _ts(job.updated_at),
        "latest_revision": _revision_summary_dto(latest) if latest is not None else None,
    }


def _analysis_summary_dto(
    analysis: JdAnalysis, *, revision: JobRevision | None, requirement_count: int
) -> dict[str, Any]:
    return {
        "id": str(analysis.id),
        "job_revision_id": str(analysis.job_revision_id),
        "job_id": str(revision.job_id) if revision is not None else None,
        "revision_version": revision.version if revision is not None else None,
        "version": analysis.version,
        "status": analysis.status,
        "origin": analysis.origin,
        "schema_version": analysis.schema_version,
        "taxonomy_version": analysis.taxonomy_version,
        "requirement_count": requirement_count,
        "created_at": _ts(analysis.created_at),
        "updated_at": _ts(analysis.updated_at),
        "confirmed_at": _ts(analysis.confirmed_at),
    }


def _requirement_dto(
    requirement: Requirement, evidence_rows: list[RequirementEvidence]
) -> dict[str, Any]:
    return {
        "id": str(requirement.id),
        "capability_key": requirement.capability_key,
        "name": requirement.name,
        "category": requirement.category,
        "description": requirement.description,
        "technologies": list(requirement.technologies or []),
        "requirement_type": requirement.requirement_type,
        "requirement_type_source": requirement.requirement_type_source,
        "importance": requirement.importance,
        "source_type": requirement.source_type,
        "reasoning_summary": requirement.reasoning_summary,
        "sort_order": requirement.sort_order,
        "evidence": [
            {
                "id": str(ev.id),
                "segment_id": ev.segment_id,
                "source_quote": ev.source_quote,
                "start_offset": ev.start_offset,
                "end_offset": ev.end_offset,
            }
            for ev in evidence_rows
        ],
    }


def _analysis_detail_dto(
    analysis: JdAnalysis,
    *,
    revision: JobRevision | None,
    requirements: list[Requirement],
    evidence_rows: list[RequirementEvidence],
) -> dict[str, Any]:
    by_requirement: dict[str, list[RequirementEvidence]] = {}
    for row in evidence_rows:
        by_requirement.setdefault(str(row.requirement_id), []).append(row)
    payload = _analysis_summary_dto(
        analysis, revision=revision, requirement_count=len(requirements)
    )
    payload["summary"] = analysis.summary_json
    payload["unknowns"] = analysis.unknowns_json
    payload["provenance"] = analysis.provenance_json
    payload["requirements"] = [
        _requirement_dto(item, by_requirement.get(str(item.id), [])) for item in requirements
    ]
    return payload


# ---------------------------------------------------------------------------
# Jobs
# ---------------------------------------------------------------------------


def _job_with_latest(session: Session, job: Job) -> dict[str, Any]:
    latest = revisions_repo.get_latest_revision(session, job.id)
    return _job_dto(job, latest)


def create_job(
    session: Session,
    *,
    payload: JobCreateRequest,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = "jobs:create"
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    _lock_idempotency_key(session, operation=operation, idempotency_key=idempotency_key)
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    job = jobs_repo.create_job(
        session,
        JobCreate(title=payload.title, company=payload.company, source_url=payload.source_url),
    )
    revision: JobRevision | None = None
    if payload.raw_jd is not None:
        revision = revisions_repo.create_revision(
            session,
            job.id,
            RevisionCreate(
                raw_jd=payload.raw_jd,
                metadata=RevisionMetadata(
                    title=job.title, company=job.company, source_url=job.source_url
                ),
            ),
        )
    response = _job_dto(job, revision)
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="job",
        resource_id=job.id,
        response_status=201,
        response_json=response,
    )
    return 201, response


def list_jobs(session: Session, *, status: str | None, limit: int, offset: int) -> dict[str, Any]:
    jobs = jobs_repo.list_jobs(session, status=status, limit=limit, offset=offset)  # type: ignore[arg-type]
    return {
        "items": [_job_with_latest(session, job) for job in jobs],
        "limit": limit,
        "offset": offset,
    }


def get_job_detail(session: Session, *, job_id: uuid.UUID) -> dict[str, Any]:
    job = jobs_repo.get_job(session, job_id)
    if job is None:
        raise _err("job_not_found", 404)
    return _job_with_latest(session, job)


# ---------------------------------------------------------------------------
# Revisions
# ---------------------------------------------------------------------------


def create_revision(
    session: Session,
    *,
    job_id: uuid.UUID,
    payload: RevisionCreateRequest,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = f"jobs.revisions.create:{job_id}"
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    job = jobs_repo.lock_job_for_update(session, job_id)
    if job is None:
        raise _err("job_not_found", 404)
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    if payload.metadata is not None:
        metadata = RevisionMetadata(
            title=payload.metadata.title,
            company=payload.metadata.company,
            source_url=payload.metadata.source_url,
        )
    else:
        metadata = RevisionMetadata(title=job.title, company=job.company, source_url=job.source_url)
    latest_before = revisions_repo.get_latest_revision(session, job_id)
    try:
        revision = revisions_repo.create_revision(
            session, job_id, RevisionCreate(raw_jd=payload.raw_jd, metadata=metadata)
        )
    except DuplicateVersionError as exc:
        raise _err("version_conflict", 409) from exc
    reused = latest_before is not None and revision.id == latest_before.id
    response = _revision_detail_dto(revision, job_title=job.title)
    response["reused"] = reused
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="job_revision",
        resource_id=revision.id,
        response_status=201,
        response_json=response,
    )
    return 201, response


def list_revisions(session: Session, *, job_id: uuid.UUID) -> dict[str, Any]:
    job = jobs_repo.get_job(session, job_id)
    if job is None:
        raise _err("job_not_found", 404)
    return {
        "items": [
            _revision_summary_dto(row) for row in revisions_repo.list_revisions(session, job_id)
        ]
    }


def get_revision_detail(session: Session, *, revision_id: uuid.UUID) -> dict[str, Any]:
    revision = revisions_repo.get_revision(session, revision_id)
    if revision is None:
        raise _err("job_revision_not_found", 404)
    job = jobs_repo.get_job(session, revision.job_id)
    return _revision_detail_dto(revision, job_title=job.title if job is not None else None)


# ---------------------------------------------------------------------------
# Manual JD analyses
# ---------------------------------------------------------------------------


def _resolve_evidence(raw_jd: str, requirement: RequirementInRequest) -> list[EvidenceIn]:
    """Translate client evidence into frozen EvidenceIn.

    Offsets omitted -> first exact occurrence of source_quote in raw_jd
    (Python code point offsets). Offsets provided -> passed through to
    verify_evidence unchanged. A quote that cannot be located is rejected with
    the same violation code the repository emits for a bad slice.
    """
    resolved: list[EvidenceIn] = []
    for item in requirement.evidence:
        if item.start_offset is not None and item.end_offset is not None:
            start, end = item.start_offset, item.end_offset
        else:
            start = raw_jd.find(item.source_quote)
            if start < 0:
                raise _err("validation_error", 422, {"violations": ["invalid_evidence"]})
            end = start + len(item.source_quote)
        resolved.append(
            EvidenceIn(
                segment_id=item.segment_id,
                source_quote=item.source_quote,
                start_offset=start,
                end_offset=end,
            )
        )
    return resolved


def _build_bundle(raw_jd: str, payload: JdAnalysisCreateRequest) -> AnalysisBundle:
    requirements: list[RequirementIn] = []
    for sort_order, item in enumerate(payload.requirements):
        capability_key = (
            item.capability_key
            if item.capability_key is not None
            else derive_capability_key(item.name)
        )
        requirement_type_source = (
            item.requirement_type_source
            if item.requirement_type_source is not None
            else SourceType.EXPLICIT.value
        )
        requirements.append(
            RequirementIn(
                capability_key=capability_key,
                name=item.name,
                category=CapabilityCategory(item.category),
                description=item.description,
                technologies=list(item.technologies),
                requirement_type=RequirementType(item.requirement_type),
                requirement_type_source=RequirementTypeSource(requirement_type_source),
                importance=Importance(item.importance),
                source_type=SourceType(item.source_type),
                reasoning_summary=item.reasoning_summary,
                sort_order=sort_order,
                evidence=_resolve_evidence(raw_jd, item),
            )
        )
    summary = (
        dict(payload.summary)
        if payload.summary is not None
        else {"entry_mode": "manual", "requirement_count": len(requirements)}
    )
    return AnalysisBundle(
        origin=AnalysisOrigin.MANUAL,
        summary=summary,
        requirements=requirements,
        unknowns=list(payload.unknowns),
        provenance=dict(_PROVENANCE),
    )


def _domain_error(exc: DomainValidationError) -> AppError:
    return _err("validation_error", 422, {"violations": list(exc.codes)})


def create_analysis(
    session: Session,
    *,
    revision_id: uuid.UUID,
    payload: JdAnalysisCreateRequest,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = f"job_revisions.analyses.create:{revision_id}"
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    if revisions_repo.get_revision(session, revision_id) is None:
        raise _err("job_revision_not_found", 404)
    revision = analyses_repo.lock_revision_for_update(session, revision_id)
    if revision is None:
        raise _err("job_revision_not_found", 404)
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    bundle = _build_bundle(revision.raw_jd, payload)
    # P1_DESIGN §6.2: a newer draft supersedes the older draft of the same revision
    # (partial unique index uq_jd_analyses_draft_per_revision).
    existing_rows = analyses_repo.list_analyses(session, revision_id)
    superseded_any = False
    for existing in existing_rows:
        if existing.status == AnalysisStatus.DRAFT.value:
            if not is_valid_analysis_transition(AnalysisStatus.DRAFT, AnalysisStatus.SUPERSEDED):
                raise _err("invalid_state_transition", 409)
            analyses_repo.supersede_draft(session, existing.id)
            superseded_any = True
    if superseded_any:
        session.flush()
    try:
        analysis = analyses_repo.create_analysis_bundle(session, revision_id, bundle)
    except DomainValidationError as exc:
        raise _domain_error(exc) from exc
    except DuplicateVersionError as exc:
        raise _err("version_conflict", 409) from exc
    session.flush()
    requirements = requirements_for_analysis(session, analysis.id)
    evidence_rows = requirement_evidence_for_analysis(session, analysis.id)
    response = _analysis_detail_dto(
        analysis, revision=revision, requirements=requirements, evidence_rows=evidence_rows
    )
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="analysis",
        resource_id=analysis.id,
        response_status=201,
        response_json=response,
    )
    return 201, response


def list_analyses(session: Session, *, revision_id: uuid.UUID) -> dict[str, Any]:
    revision = revisions_repo.get_revision(session, revision_id)
    if revision is None:
        raise _err("job_revision_not_found", 404)
    items = []
    for analysis in analyses_repo.list_analyses(session, revision_id):
        requirements = requirements_for_analysis(session, analysis.id)
        items.append(
            _analysis_summary_dto(analysis, revision=revision, requirement_count=len(requirements))
        )
    return {"items": items}


def _load_analysis_detail(
    session: Session, analysis: JdAnalysis, *, revision: JobRevision | None
) -> dict[str, Any]:
    requirements = requirements_for_analysis(session, analysis.id)
    evidence_rows = requirement_evidence_for_analysis(session, analysis.id)
    return _analysis_detail_dto(
        analysis, revision=revision, requirements=requirements, evidence_rows=evidence_rows
    )


def get_analysis_detail(session: Session, *, analysis_id: uuid.UUID) -> dict[str, Any]:
    analysis = analyses_repo.get_analysis(session, analysis_id)
    if analysis is None:
        raise _err("analysis_not_found", 404)
    revision = revisions_repo.get_revision(session, analysis.job_revision_id)
    return _load_analysis_detail(session, analysis, revision=revision)


def _fresh_analysis(session: Session, analysis_id: uuid.UUID) -> JdAnalysis | None:
    return session.scalars(
        select(JdAnalysis)
        .where(JdAnalysis.id == analysis_id)
        .execution_options(populate_existing=True)
    ).one_or_none()


def confirm_analysis(
    session: Session,
    *,
    analysis_id: uuid.UUID,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = f"jd_analyses.confirm:{analysis_id}"
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    probe = analyses_repo.get_analysis(session, analysis_id)
    if probe is None:
        raise _err("analysis_not_found", 404)
    revision = analyses_repo.lock_revision_for_update(session, probe.job_revision_id)
    if revision is None:
        raise _err("job_revision_not_found", 404)
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    analysis = _fresh_analysis(session, analysis_id)
    if analysis is None:
        raise _err("analysis_not_found", 404)
    if analysis.status != AnalysisStatus.DRAFT.value:
        raise _err("invalid_state_transition", 409)
    for sibling in analyses_repo.list_analyses(session, analysis.job_revision_id):
        if sibling.id != analysis.id and sibling.status == AnalysisStatus.CONFIRMED.value:
            if not is_valid_analysis_transition(
                AnalysisStatus.CONFIRMED, AnalysisStatus.SUPERSEDED
            ):
                raise _err("invalid_state_transition", 409)
            analyses_repo.supersede_confirmed(session, sibling.id)
    session.flush()
    analyses_repo.confirm(session, analysis.id)
    session.flush()
    session.refresh(analysis)
    response = _load_analysis_detail(session, analysis, revision=revision)
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="analysis",
        resource_id=analysis.id,
        response_status=200,
        response_json=response,
    )
    return 200, response
