"""Analyses repository primitives (P1_T1_PLAN R3b §4).

create_analysis_bundle writes JdAnalysis + requirements + evidence
atomically within the caller's transaction: deterministic validation runs
BEFORE any write (BR-05 via validate_requirement_consistency, per-evidence
verify_evidence, capability-key validity and per-report uniqueness); any
violation raises DomainValidationError and nothing is persisted.

confirm / supersede are unconditional state primitives here; orchestration
(superseding siblings, choosing what to confirm) belongs to T4 Services,
which reuse the T1.2 transition tables. No Service/HTTP logic in T1.
"""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.jd.entities import JdAnalysis, JobRevision, Requirement, RequirementEvidence
from app.domain.jd.enums import AnalysisStatus
from app.domain.jd.schemas import AnalysisBundle
from app.domain.jd.validators import (
    find_duplicate_capability_keys,
    validate_capability_key,
    validate_requirement_consistency,
    verify_evidence,
)
from app.repositories import DomainValidationError, DuplicateVersionError, constraint_name


def lock_revision_for_update(session: Session, revision_id: UUID) -> JobRevision | None:
    stmt = select(JobRevision).where(JobRevision.id == revision_id).with_for_update()
    return session.scalars(stmt).one_or_none()


def create_analysis_bundle(
    session: Session,
    revision_id: UUID,
    bundle: AnalysisBundle,
    *,
    run_id: UUID | None = None,
    parent_analysis_id: UUID | None = None,
) -> JdAnalysis:
    """Validate deterministically, allocate version under the revision row
    lock, then persist analysis + requirements + evidence in the caller's
    transaction. On validation failure nothing is written."""
    revision = lock_revision_for_update(session, revision_id)
    if revision is None:
        raise LookupError(f"revision {revision_id} not found")

    codes: list[str] = []
    keys = [req.capability_key for req in bundle.requirements]
    if any(not validate_capability_key(key) for key in keys):
        codes.append("invalid_capability_key")
    if find_duplicate_capability_keys(keys):
        codes.append("duplicate_capability_key")
    for req in bundle.requirements:
        codes.extend(validate_requirement_consistency(req, revision.raw_jd))
        if any(
            not verify_evidence(revision.raw_jd, ev.source_quote, ev.start_offset, ev.end_offset)
            for ev in req.evidence
        ):
            codes.append("invalid_evidence")
    if codes:
        raise DomainValidationError(codes)

    latest = get_latest_analysis(session, revision_id)
    version = latest.version + 1 if latest is not None else 1
    analysis = JdAnalysis(
        job_revision_id=revision_id,
        run_id=run_id,
        parent_analysis_id=parent_analysis_id,
        version=version,
        origin=bundle.origin.value,
        schema_version=bundle.schema_version,
        taxonomy_version=bundle.taxonomy_version,
        summary_json=bundle.summary,
        unknowns_json=bundle.unknowns,
        provenance_json=bundle.provenance,
    )
    try:
        with session.begin_nested():
            session.add(analysis)
            session.flush()
    except IntegrityError as exc:
        if constraint_name(exc) == "uq_jd_analyses_revision_version":
            raise DuplicateVersionError(
                f"analysis version conflict for revision {revision_id}"
            ) from exc
        raise
    for req in bundle.requirements:
        requirement = Requirement(
            analysis_id=analysis.id,
            capability_key=req.capability_key,
            name=req.name,
            category=req.category.value,
            description=req.description,
            technologies=req.technologies,
            requirement_type=req.requirement_type.value,
            requirement_type_source=req.requirement_type_source.value,
            importance=req.importance.value,
            source_type=req.source_type.value,
            reasoning_summary=req.reasoning_summary,
            sort_order=req.sort_order,
        )
        session.add(requirement)
        session.flush()
        for ev in req.evidence:
            session.add(
                RequirementEvidence(
                    requirement_id=requirement.id,
                    segment_id=ev.segment_id,
                    source_quote=ev.source_quote,
                    start_offset=ev.start_offset,
                    end_offset=ev.end_offset,
                )
            )
    session.flush()
    return analysis


def get_analysis(session: Session, analysis_id: UUID) -> JdAnalysis | None:
    return session.get(JdAnalysis, analysis_id)


def get_latest_analysis(session: Session, revision_id: UUID) -> JdAnalysis | None:
    stmt = (
        select(JdAnalysis)
        .where(JdAnalysis.job_revision_id == revision_id)
        .order_by(JdAnalysis.version.desc())
        .limit(1)
    )
    return session.scalars(stmt).one_or_none()


def list_analyses(session: Session, revision_id: UUID) -> list[JdAnalysis]:
    stmt = (
        select(JdAnalysis)
        .where(JdAnalysis.job_revision_id == revision_id)
        .order_by(JdAnalysis.version)
    )
    return list(session.scalars(stmt))


def _get_or_raise(session: Session, analysis_id: UUID) -> JdAnalysis:
    analysis = get_analysis(session, analysis_id)
    if analysis is None:
        raise LookupError(f"analysis {analysis_id} not found")
    return analysis


def supersede_draft(session: Session, analysis_id: UUID) -> JdAnalysis:
    """State primitive draft -> superseded (table edge, T1.2)."""
    analysis = _get_or_raise(session, analysis_id)
    analysis.status = AnalysisStatus.SUPERSEDED.value
    session.flush()
    return analysis


def supersede_confirmed(session: Session, analysis_id: UUID) -> JdAnalysis:
    """State primitive confirmed -> superseded (table edge, T1.2)."""
    analysis = _get_or_raise(session, analysis_id)
    analysis.status = AnalysisStatus.SUPERSEDED.value
    session.flush()
    return analysis


def confirm(session: Session, analysis_id: UUID) -> JdAnalysis:
    """State primitive draft -> confirmed; sets confirmed_at."""
    analysis = _get_or_raise(session, analysis_id)
    analysis.status = AnalysisStatus.CONFIRMED.value
    analysis.confirmed_at = datetime.now(UTC)
    session.flush()
    return analysis
