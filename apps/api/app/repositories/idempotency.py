"""Idempotency ledger repository primitives (P1_T1_PLAN R3b §4).

Lookup + insert only. Replay orchestration, request-hash conflict policy
and same-transaction business coupling belong to T2+ Services. Unique
(operation, idempotency_key) violations surface as plain IntegrityError by
design (plan §4): the caller decides rollback/replay semantics.

Operation naming (plan §4 / P1_DESIGN §5.8, ADR-P1-003 unchanged): fixed
lowercase enum; existing-resource operations are scoped with the target
ID (`<operation>:{resource_id}`); collection-level `jobs:create` never
takes a pre-existing ID (the created job_id goes to resource_id instead).
The same idempotency_key under different operations never conflicts.
T1 defines constants + normalization; T2+ Services consume them.
"""

from typing import Final
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.jd.entities import IdempotencyRecord
from app.domain.jd.schemas import IdempotencyRecordIn

# Collection-level creation: no resource ID exists at request time.
OP_JOBS_CREATE: Final = "jobs:create"

# Existing-resource operations: must be scoped with the target resource ID.
OP_JOBS_UPDATE: Final = "jobs.update"
OP_JOBS_ANALYSES_CREATE: Final = "jobs.analyses.create"
OP_ANALYSES_REVISIONS_CREATE: Final = "analyses.revisions.create"
OP_ANALYSES_CONFIRM: Final = "analyses.confirm"
OP_RUNS_RETRY: Final = "runs.retry"
OP_RUNS_CANCEL: Final = "runs.cancel"

SCOPED_OPERATIONS: Final[frozenset[str]] = frozenset(
    {
        OP_JOBS_UPDATE,
        OP_JOBS_ANALYSES_CREATE,
        OP_ANALYSES_REVISIONS_CREATE,
        OP_ANALYSES_CONFIRM,
        OP_RUNS_RETRY,
        OP_RUNS_CANCEL,
    }
)

# --- P2-T1 append-only whitelist extension (R2 §6, Q9; approved contract) ---
# Collection-level P2 creation: no resource ID exists at request time (the
# created resource id goes to the ledger's resource_id column instead).
OP_PROJECTS_CREATE: Final = "projects:create"
OP_REPOSITORIES_REGISTER: Final = "repositories:register"

# Existing-resource P2 operations: scoped with the target project ID.
OP_PROJECTS_UPDATE: Final = "projects:update"
OP_PROJECTS_LINK_REPOSITORY: Final = "projects:link_repository"
OP_PROJECTS_UNLINK_REPOSITORY: Final = "projects:unlink_repository"

# --- P2-T3..T5 append-only whitelist extension (API contract R2.3 §1.9) ---
OP_REPOSITORIES_IMPORT_SNAPSHOT: Final = "repositories:import_snapshot"
OP_PROJECTS_CREATE_EVIDENCE: Final = "projects:create_evidence"
OP_PROJECTS_CREATE_AUDIT: Final = "projects:create_audit"
OP_AUDITS_CONFIRM: Final = "audits:confirm"
OP_PROJECTS_CREATE_CONTRIBUTION: Final = "projects:create_contribution"

P2_COLLECTION_OPERATIONS: Final[frozenset[str]] = frozenset(
    {
        OP_PROJECTS_CREATE,
        OP_REPOSITORIES_REGISTER,
    }
)

P2_SCOPED_OPERATIONS: Final[frozenset[str]] = frozenset(
    {
        OP_PROJECTS_UPDATE,
        OP_PROJECTS_LINK_REPOSITORY,
        OP_PROJECTS_UNLINK_REPOSITORY,
        OP_REPOSITORIES_IMPORT_SNAPSHOT,
        OP_PROJECTS_CREATE_EVIDENCE,
        OP_PROJECTS_CREATE_AUDIT,
        OP_AUDITS_CONFIRM,
        OP_PROJECTS_CREATE_CONTRIBUTION,
    }
)


# --- MVP JD core append-only whitelist extension (ADR-MVP-001) ---
OP_JOBS_REVISIONS_CREATE: Final = "jobs.revisions.create"
OP_JOB_REVISIONS_ANALYSES_CREATE: Final = "job_revisions.analyses.create"
OP_JD_ANALYSES_CONFIRM: Final = "jd_analyses.confirm"

MVP_SCOPED_OPERATIONS: Final[frozenset[str]] = frozenset(
    {
        OP_JOBS_REVISIONS_CREATE,
        OP_JOB_REVISIONS_ANALYSES_CREATE,
        OP_JD_ANALYSES_CONFIRM,
    }
)

# --- P3 append-only whitelist extension (D05 §6.3; P1/P2 unchanged) ---
OP_CAREER_PROFILES_CREATE: Final = "career_profiles:create"
OP_CAREER_PROFILES_UPDATE: Final = "career_profiles.update"
OP_CAREER_PROFILES_REVISIONS_CREATE: Final = "career_profiles.revisions.create"
OP_CAREER_PROFILES_REVISIONS_CONFIRM: Final = "career_profiles.revisions.confirm"
OP_SKILLS_CREATE: Final = "skills:create"
OP_SKILLS_UPDATE: Final = "skills.update"
OP_SKILLS_DEPRECATE: Final = "skills.deprecate"
OP_SKILLS_RESTORE: Final = "skills.restore"
OP_SKILL_MAPPINGS_GENERATE: Final = "skill_mappings.generate"
OP_SKILL_MAPPINGS_REVIEW: Final = "skill_mappings.review"
OP_SKILL_MAPPINGS_CONFIRM: Final = "skill_mappings.confirm"
OP_GAP_ANALYSES_CREATE: Final = "gap_analyses:create"
OP_GAP_ANALYSES_CONFIRM: Final = "gap_analyses.confirm"
# MVP Career Pack append-only extension (MVP-CP-03; disjoint from legacy ops)
OP_CAREER_PACKS_CREATE: Final = "career_packs:create"
OP_CAREER_PACKS_UPDATE: Final = "career_packs.update"
OP_CAREER_PACKS_CONFIRM: Final = "career_packs.confirm"

P3_COLLECTION_OPERATIONS: Final[frozenset[str]] = frozenset(
    {
        OP_CAREER_PROFILES_CREATE,
        OP_SKILLS_CREATE,
        OP_SKILL_MAPPINGS_GENERATE,
        OP_GAP_ANALYSES_CREATE,
        OP_CAREER_PACKS_CREATE,
    }
)

P3_SCOPED_OPERATIONS: Final[frozenset[str]] = frozenset(
    {
        OP_CAREER_PROFILES_UPDATE,
        OP_CAREER_PROFILES_REVISIONS_CREATE,
        OP_CAREER_PROFILES_REVISIONS_CONFIRM,
        OP_SKILLS_UPDATE,
        OP_SKILLS_DEPRECATE,
        OP_SKILLS_RESTORE,
        OP_SKILL_MAPPINGS_CONFIRM,
        OP_GAP_ANALYSES_CONFIRM,
        OP_CAREER_PACKS_UPDATE,
        OP_CAREER_PACKS_CONFIRM,
    }
)


def format_review_operation(set_id: UUID, row_id: UUID) -> str:
    """P3 only dual-ID scoped storage key: skill_mappings.review:{set_id}:{row_id}."""
    return f"{OP_SKILL_MAPPINGS_REVIEW}:{set_id}:{row_id}"


def normalize_operation(operation: str, resource_id: UUID | None = None) -> str:
    """Deterministic operation naming. Unknown operations, a scoped
    operation without resource_id, or a collection-level operation with a
    resource_id are rejected (ValueError). No case folding or other rewriting:
    the fixed enum is already lowercase by definition.

    P2-T1 (R2 §6): the whitelist recognizes the appended P2 collection-level
    and scoped operations above. P1 rules are unchanged — including the
    storage-key `<operation>:{resource_id}` suffix for scoped operations
    (callers pass the operation constant and resource_id separately and
    never pre-concatenate; the P1 normalization/scoping/hash rules and all
    P1 tests are preserved verbatim).
    """
    if (
        operation == OP_JOBS_CREATE
        or operation in P2_COLLECTION_OPERATIONS
        or operation in P3_COLLECTION_OPERATIONS
    ):
        if resource_id is not None:
            raise ValueError(f"{operation} is collection-level and takes no resource_id")
        return operation
    if (
        operation not in SCOPED_OPERATIONS
        and operation not in P2_SCOPED_OPERATIONS
        and operation not in P3_SCOPED_OPERATIONS
        and operation not in MVP_SCOPED_OPERATIONS
    ):
        raise ValueError(f"unknown operation: {operation!r}")
    if resource_id is None:
        raise ValueError(f"operation {operation!r} requires a resource_id scope")
    return f"{operation}:{resource_id}"


def get_record(session: Session, operation: str, idempotency_key: str) -> IdempotencyRecord | None:
    stmt = select(IdempotencyRecord).where(
        IdempotencyRecord.operation == operation,
        IdempotencyRecord.idempotency_key == idempotency_key,
    )
    return session.scalars(stmt).one_or_none()


def insert_record(session: Session, data: IdempotencyRecordIn) -> IdempotencyRecord:
    record = IdempotencyRecord(
        operation=data.operation,
        idempotency_key=data.idempotency_key,
        request_hash=data.request_hash,
        resource_type=data.resource_type,
        resource_id=data.resource_id,
        response_status=data.response_status,
        response_json=data.response_json,
    )
    session.add(record)
    session.flush()
    return record
