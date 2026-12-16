"""Pydantic v2 strict input schemas for the P1 JD domain (entity level).

Contract: docs/dev-log/P1_T1_PLAN.md R3b §5 and P1_DESIGN 1.3 §3/§5.
- strict=True, extra="forbid" on every model;
- enum members and length/range bounds align with the DB CHECK constraints;
- RequirementIn.requirement_type_source is REQUIRED with no default
  (ADR-P1-006); AnalysisBundle.schema_version is fixed to "1.1".

These are domain input models, not HTTP request models (API schemas are T2).
Cross-field deterministic rules (BR-05 consistency, evidence slice equality,
capability-key dedup) are T1.2 validators, intentionally NOT implemented here.
Server-assigned fields (ids, versions, hashes, timestamps, lifecycle status)
are not creation inputs.
"""

from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.jd.enums import (
    ANALYSIS_SCHEMA_VERSION,
    TAXONOMY_VERSION,
    AnalysisOrigin,
    CapabilityCategory,
    Importance,
    RequirementType,
    RequirementTypeSource,
    SourceType,
)


class _StrictModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class JobCreate(_StrictModel):
    """Metadata input for a new job. JD text is a separate RevisionCreate;
    status starts as active via the ORM default (archiving is a later
    lifecycle operation, not a creation input)."""

    title: Annotated[str | None, Field(max_length=200)] = None
    company: Annotated[str | None, Field(max_length=200)] = None
    source_url: str | None = None


class RevisionMetadata(_StrictModel):
    """Fixed-key metadata snapshot (ADR-P1-007): title/company/source_url,
    missing keys explicit null. extra=forbid enforces the fixed key set;
    values are stored verbatim (no trimming or rewriting here)."""

    title: Annotated[str | None, Field(max_length=200)] = None
    company: Annotated[str | None, Field(max_length=200)] = None
    source_url: str | None = None


class RevisionCreate(_StrictModel):
    """Immutable JD snapshot input. content_hash (raw_jd UTF-8 SHA-256) and
    version are computed/assigned by the revisions Repository (T1.5)."""

    raw_jd: Annotated[str, Field(min_length=1)]
    metadata: RevisionMetadata


class EvidenceIn(_StrictModel):
    """Verbatim evidence input. start/end are Python Unicode code point
    half-open offsets; end > start and slice equality are enforced by the
    T1.2 validator and the DB CHECK, not by this schema."""

    segment_id: Annotated[str, Field(min_length=1, max_length=30)]
    source_quote: Annotated[str, Field(min_length=1)]
    start_offset: Annotated[int, Field(ge=0)]
    end_offset: int


class RequirementIn(_StrictModel):
    """Identified capability input. source_type (capability identification
    provenance) and requirement_type_source (necessity classification
    provenance) are independent required fields (ADR-P1-006)."""

    capability_key: Annotated[str, Field(min_length=1, max_length=150)]
    name: Annotated[str, Field(max_length=200)]
    category: CapabilityCategory
    description: str
    technologies: list[str]
    requirement_type: RequirementType
    requirement_type_source: RequirementTypeSource
    importance: Importance
    source_type: SourceType
    reasoning_summary: str | None = None
    sort_order: Annotated[int, Field(ge=0)]
    evidence: list[EvidenceIn]


class AnalysisBundle(_StrictModel):
    """Content of one analysis report, written atomically with its
    requirements/evidence by the analyses Repository (T1.5). Linkage ids
    (job_revision_id/run_id/parent_analysis_id) and version are Repository
    arguments, not bundle content."""

    origin: AnalysisOrigin
    schema_version: Literal["1.1"] = ANALYSIS_SCHEMA_VERSION
    taxonomy_version: Literal["1.0"] = TAXONOMY_VERSION
    summary: dict[str, Any]
    requirements: list[RequirementIn]
    unknowns: list[Any]
    provenance: dict[str, Any]


class RunCreate(_StrictModel):
    """New workflow run input. provider/model/prompt_version/usage are
    written after actual provider calls (T3), never fabricated at creation."""

    job_revision_id: UUID
    workflow: Annotated[str, Field(max_length=100)] = "jd_intelligence"
    retry_of_run_id: UUID | None = None


class IdempotencyRecordIn(_StrictModel):
    """Idempotency ledger input, inserted in the same transaction as the
    business write (caller guarantees). response_json must not contain raw
    JD text or secrets (enforced by Services, T2+)."""

    operation: Annotated[str, Field(min_length=1, max_length=200)]
    idempotency_key: Annotated[str, Field(min_length=1, max_length=128)]
    request_hash: Annotated[str, Field(min_length=64, max_length=64)]
    resource_type: Literal["job", "run", "analysis"]
    resource_id: UUID
    response_status: Annotated[int, Field(ge=100, le=599)]
    response_json: dict[str, Any]
