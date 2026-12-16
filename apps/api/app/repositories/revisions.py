"""Revisions repository primitives (P1_T1_PLAN R3b §4; ADR-P1-007).

Revision reuse requires BOTH content_hash AND normalized metadata_json to
match the latest revision. Same raw JD with any metadata change creates a
new revision, preserving historical metadata snapshots. content_hash covers
raw_jd UTF-8 bytes only. Version allocation happens under the jobs row lock.
"""

import json
from collections.abc import Mapping
from typing import Any, Final
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.jd.entities import JobRevision
from app.domain.jd.schemas import RevisionCreate
from app.domain.jd.validators import content_hash
from app.repositories import DuplicateVersionError, constraint_name
from app.repositories.jobs import lock_job_for_update

# Fixed key set, sorted (ADR-P1-007 normalization basis).
METADATA_KEYS: Final[tuple[str, ...]] = ("company", "source_url", "title")


def normalize_metadata_json(metadata: Mapping[str, Any]) -> str:
    """Canonical form: fixed keys title/company/source_url, sorted keys,
    compact separators, ensure_ascii=False, missing keys explicit null.
    Values are used verbatim — no trimming, no rewriting."""
    fixed = {key: metadata.get(key) for key in METADATA_KEYS}
    return json.dumps(fixed, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def revision_is_duplicate(
    latest_content_hash: str | None,
    latest_metadata_normalized: str | None,
    new_content_hash: str,
    new_metadata_normalized: str,
) -> bool:
    """Pure dual-dedup decision (ADR-P1-007): reuse only when BOTH match."""
    return (
        latest_content_hash is not None
        and latest_metadata_normalized is not None
        and latest_content_hash == new_content_hash
        and latest_metadata_normalized == new_metadata_normalized
    )


def create_revision(session: Session, job_id: UUID, data: RevisionCreate) -> JobRevision:
    """Lock the job row, then reuse the latest revision only on dual match;
    otherwise allocate max(version)+1 and insert an immutable snapshot."""
    job = lock_job_for_update(session, job_id)
    if job is None:
        raise LookupError(f"job {job_id} not found")
    latest = get_latest_revision(session, job_id)
    new_hash = content_hash(data.raw_jd)
    snapshot: dict[str, Any] = {
        "title": data.metadata.title,
        "company": data.metadata.company,
        "source_url": data.metadata.source_url,
    }
    new_normalized = normalize_metadata_json(snapshot)
    if latest is not None and revision_is_duplicate(
        latest.content_hash,
        normalize_metadata_json(latest.metadata_json),
        new_hash,
        new_normalized,
    ):
        return latest
    version = latest.version + 1 if latest is not None else 1
    revision = JobRevision(
        job_id=job_id,
        version=version,
        raw_jd=data.raw_jd,
        content_hash=new_hash,
        metadata_json=snapshot,
    )
    try:
        with session.begin_nested():
            session.add(revision)
            session.flush()
    except IntegrityError as exc:
        if constraint_name(exc) == "uq_job_revisions_job_version":
            raise DuplicateVersionError(f"revision version conflict for job {job_id}") from exc
        raise
    return revision


def get_revision(session: Session, revision_id: UUID) -> JobRevision | None:
    return session.get(JobRevision, revision_id)


def get_latest_revision(session: Session, job_id: UUID) -> JobRevision | None:
    stmt = (
        select(JobRevision)
        .where(JobRevision.job_id == job_id)
        .order_by(JobRevision.version.desc())
        .limit(1)
    )
    return session.scalars(stmt).one_or_none()


def list_revisions(session: Session, job_id: UUID) -> list[JobRevision]:
    stmt = (
        select(JobRevision)
        .where(JobRevision.job_id == job_id)
        .order_by(JobRevision.version)
    )
    return list(session.scalars(stmt))
