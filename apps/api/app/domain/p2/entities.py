"""P2 T3–T5 ORM entities (six tables; frozen Database Schema R2.2).

Current stage: T3 — git_snapshots / git_snapshot_files (Migration 0004).
All conventions follow the P1/T1 entities: UUID PKs with Python-side uuid4
defaults, TIMESTAMPTZ with UTC-aware Python defaults, no server defaults,
VARCHAR + named CHECK constraints (never native PG enums), JSONB wholesale
assignment, every FK ON DELETE RESTRICT.
"""

import uuid
from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.base import Base
from app.domain.p2.enums import (
    AIAssistanceLevel,
    AuditLinkRole,
    AuditStatus,
    ContentInspectionStatus,
    EvidenceSourceType,
    EvidenceType,
    IntegrityStatus,
    SnapshotStatus,
    VerificationStatus,
)


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _enum_check(column: str, enum_cls: type[StrEnum], name: str) -> CheckConstraint:
    values = ", ".join(f"'{member.value}'" for member in enum_cls)
    return CheckConstraint(f"{column} IN ({values})", name=name)


class GitSnapshot(Base):
    """Metadata-only snapshot of one commit (Schema R2.2 §2)."""

    __tablename__ = "git_snapshots"
    __table_args__ = (
        _enum_check("snapshot_status", SnapshotStatus, "ck_git_snapshots_snapshot_status"),
        _enum_check("integrity_status", IntegrityStatus, "ck_git_snapshots_integrity_status"),
        CheckConstraint(
            "commit_sha ~ '^[0-9a-f]{40}$|^[0-9a-f]{64}$'",
            name="ck_git_snapshots_commit_sha",
        ),
        CheckConstraint(
            "tree_sha ~ '^[0-9a-f]{40}$|^[0-9a-f]{64}$'",
            name="ck_git_snapshots_tree_sha",
        ),
        CheckConstraint(
            "jsonb_typeof(parent_commit_shas) = 'array'",
            name="ck_git_snapshots_parent_commit_shas_array",
        ),
        CheckConstraint(
            "(snapshot_status = 'integrity_failed' AND integrity_status = 'failed') "
            "OR (snapshot_status <> 'integrity_failed' AND integrity_status <> 'failed')",
            name="ck_git_snapshots_status_combination",
        ),
        CheckConstraint("file_count >= 0", name="ck_git_snapshots_file_count"),
        CheckConstraint("metadata_bytes >= 0", name="ck_git_snapshots_metadata_bytes"),
        UniqueConstraint(
            "repository_id", "commit_sha", name="uq_git_snapshots_repository_commit"
        ),
        Index(
            "ix_git_snapshots_repository_created",
            "repository_id",
            text("created_at DESC"),
            "id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    repository_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("git_repositories.id", ondelete="RESTRICT"),
        nullable=False,
    )
    commit_sha: Mapped[str] = mapped_column(String(64), nullable=False)
    tree_sha: Mapped[str] = mapped_column(String(64), nullable=False)
    parent_commit_shas: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    author_name: Mapped[str] = mapped_column(String(500), nullable=False)
    author_email: Mapped[str] = mapped_column(String(320), nullable=False)
    committer_name: Mapped[str] = mapped_column(String(500), nullable=False)
    committer_email: Mapped[str] = mapped_column(String(320), nullable=False)
    author_timestamp: Mapped[int] = mapped_column(BigInteger, nullable=False)
    committer_timestamp: Mapped[int] = mapped_column(BigInteger, nullable=False)
    author_tz: Mapped[str] = mapped_column(String(6), nullable=False)
    committer_tz: Mapped[str] = mapped_column(String(6), nullable=False)
    commit_message: Mapped[str] = mapped_column(Text, nullable=False)
    commit_message_raw_b64: Mapped[str] = mapped_column(Text, nullable=False)
    commit_encoding: Mapped[str | None] = mapped_column(String(50), nullable=True)
    imported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    snapshot_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=SnapshotStatus.AVAILABLE.value
    )
    integrity_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=IntegrityStatus.PENDING.value
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    file_count: Mapped[int] = mapped_column(Integer, nullable=False)
    metadata_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    importer_version: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )


class GitSnapshotFile(Base):
    """One git tree entry (blob, tree directory node, or gitlink) (Schema R2.2 §2)."""

    __tablename__ = "git_snapshot_files"
    __table_args__ = (
        CheckConstraint(
            "mode IN ('100644', '100755', '120000', '160000', '040000')",
            name="ck_git_snapshot_files_mode",
        ),
        CheckConstraint(
            "object_type IN ('blob', 'tree', 'commit')",
            name="ck_git_snapshot_files_object_type",
        ),
        CheckConstraint(
            "object_sha ~ '^[0-9a-f]{40}$|^[0-9a-f]{64}$'",
            name="ck_git_snapshot_files_object_sha",
        ),
        CheckConstraint(
            "size_bytes IS NULL OR size_bytes >= 0",
            name="ck_git_snapshot_files_size_bytes",
        ),
        _enum_check(
            "content_inspection_status",
            ContentInspectionStatus,
            "ck_git_snapshot_files_content_inspection_status",
        ),
        CheckConstraint(
            "(mode IN ('100644','100755','120000') AND object_type = 'blob' "
            "AND size_bytes IS NOT NULL) "
            "OR (mode = '040000' AND object_type = 'tree' AND size_bytes IS NULL) "
            "OR (mode = '160000' AND object_type = 'commit' AND size_bytes IS NULL)",
            name="ck_git_snapshot_files_mode_object_type",
        ),
        CheckConstraint(
            "is_symlink = (mode = '120000') AND is_submodule = (mode = '160000')",
            name="ck_git_snapshot_files_mode_flags",
        ),
        UniqueConstraint(
            "snapshot_id", "path_raw_b64", name="uq_git_snapshot_files_snapshot_path"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    snapshot_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("git_snapshots.id", ondelete="RESTRICT"), nullable=False
    )
    path_raw_b64: Mapped[str] = mapped_column(Text, nullable=False)
    path_display: Mapped[str] = mapped_column(Text, nullable=False)
    mode: Mapped[str] = mapped_column(String(6), nullable=False)
    object_type: Mapped[str] = mapped_column(String(10), nullable=False)
    object_sha: Mapped[str] = mapped_column(String(64), nullable=False)
    size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    is_symlink: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_submodule: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    content_inspection_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default=ContentInspectionStatus.NOT_INSPECTED.value
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )


class EngineeringEvidence(Base):
    """Unified engineering evidence record (Schema R2.2 §3; Migration 0005).

    Evidence is never physically deleted (no delete primitive). Source type
    and verification status are independent dimensions constrained by DB
    CHECK policies; public endpoints only create user_declared/user_uploaded
    with server-fixed unverified status. Agent reports come only from the
    internal AgentReportIntakeService; git_metadata and system_verified are
    internal service paths.
    """

    __tablename__ = "engineering_evidence"
    __table_args__ = (
        _enum_check(
            "source_type", EvidenceSourceType, "ck_engineering_evidence_source_type"
        ),
        _enum_check("evidence_type", EvidenceType, "ck_engineering_evidence_evidence_type"),
        CheckConstraint(
            "commit_sha IS NULL OR commit_sha ~ '^[0-9a-f]{40}$|^[0-9a-f]{64}$'",
            name="ck_engineering_evidence_commit_sha",
        ),
        CheckConstraint(
            "jsonb_typeof(locator_json) = 'object'",
            name="ck_engineering_evidence_locator_object",
        ),
        CheckConstraint(
            "content_hash IS NULL OR content_hash ~ '^[0-9a-f]{64}$'",
            name="ck_engineering_evidence_content_hash",
        ),
        _enum_check(
            "verification_status",
            VerificationStatus,
            "ck_engineering_evidence_verification_status",
        ),
        CheckConstraint(
            "verification_json IS NULL OR jsonb_typeof(verification_json) = 'object'",
            name="ck_engineering_evidence_verification_json_object",
        ),
        CheckConstraint(
            "verification_status <> 'system_verified' OR (source_type = 'system_verified' "
            "AND verification_json IS NOT NULL)",
            name="ck_engineering_evidence_system_verified_policy",
        ),
        CheckConstraint(
            "verification_status <> 'source_checked' OR (source_type IN "
            "('git_metadata','user_uploaded','system_verified') "
            "AND verification_json IS NOT NULL)",
            name="ck_engineering_evidence_source_checked_policy",
        ),
        CheckConstraint(
            "source_type NOT IN ('user_declared','agent_reported') OR verification_status IN "
            "('unverified','rejected','stale')",
            name="ck_engineering_evidence_user_source_status_policy",
        ),
        Index(
            "ix_engineering_evidence_project_created",
            "project_id",
            text("created_at DESC"),
            "id",
        ),
        Index("ix_engineering_evidence_snapshot", "snapshot_id"),
        Index("ix_engineering_evidence_repository", "repository_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="RESTRICT"), nullable=False
    )
    repository_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("git_repositories.id", ondelete="RESTRICT"), nullable=True
    )
    snapshot_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("git_snapshots.id", ondelete="RESTRICT"), nullable=True
    )
    commit_sha: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source_type: Mapped[str] = mapped_column(String(20), nullable=False)
    evidence_type: Mapped[str] = mapped_column(String(20), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_reference: Mapped[str] = mapped_column(Text, nullable=False)
    locator_json: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=dict)
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=VerificationStatus.UNVERIFIED.value
    )
    verification_json: Mapped[dict[str, object] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )
    created_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )


class ProjectAudit(Base):
    """Immutable Audit version (Schema R2.2 §4; Migration 0006)."""

    __tablename__ = "project_audits"
    __table_args__ = (
        _enum_check("status", AuditStatus, "ck_project_audits_status"),
        CheckConstraint("version_number > 0", name="ck_project_audits_version_number"),
        CheckConstraint("provider_name = 'fixture'", name="ck_project_audits_provider_name"),
        CheckConstraint(
            "input_fingerprint ~ '^[0-9a-f]{64}$'",
            name="ck_project_audits_input_fingerprint",
        ),
        CheckConstraint(
            "jsonb_typeof(input_manifest_json) = 'object'",
            name="ck_project_audits_input_manifest_object",
        ),
        CheckConstraint(
            "output_json IS NULL OR jsonb_typeof(output_json) = 'object'",
            name="ck_project_audits_output_object",
        ),
        CheckConstraint(
            "status NOT IN ('review_required','confirmed','superseded') "
            "OR output_json IS NOT NULL",
            name="ck_project_audits_status_output_required",
        ),
        CheckConstraint(
            "status <> 'confirmed' OR confirmed_at IS NOT NULL",
            name="ck_project_audits_confirmed_at_required",
        ),
        UniqueConstraint(
            "project_id", "version_number", name="uq_project_audits_project_version"
        ),
        Index(
            "ix_project_audits_project_created",
            "project_id",
            text("created_at DESC"),
            "id",
        ),
        Index("ix_project_audits_parent", "parent_audit_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="RESTRICT"), nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    parent_audit_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("project_audits.id", ondelete="RESTRICT"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=AuditStatus.DRAFT.value
    )
    provider_name: Mapped[str] = mapped_column(String(50), nullable=False)
    provider_version: Mapped[str] = mapped_column(String(50), nullable=False)
    template_version: Mapped[str] = mapped_column(String(50), nullable=False)
    input_manifest_json: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    input_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    output_json: Mapped[dict[str, object] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )
    generated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )


class AuditEvidenceLink(Base):
    """Audit conclusion ↔ Evidence link (Schema R2.2 §4.3 revised key)."""

    __tablename__ = "audit_evidence_links"
    __table_args__ = (
        _enum_check("link_role", AuditLinkRole, "ck_audit_evidence_links_link_role"),
        CheckConstraint(
            "claim_key ~ '^[A-Za-z_][A-Za-z0-9_]*\\[[0-9]+\\]$' "
            "AND length(claim_key) <= 200",
            name="ck_audit_evidence_links_claim_key_format",
        ),
        UniqueConstraint(
            "audit_id",
            "claim_key",
            "evidence_id",
            name="uq_audit_evidence_links_audit_claim_evidence",
        ),
        Index("ix_audit_evidence_links_evidence", "evidence_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    audit_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("project_audits.id", ondelete="RESTRICT"), nullable=False
    )
    evidence_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("engineering_evidence.id", ondelete="RESTRICT"),
        nullable=False,
    )
    link_role: Mapped[str] = mapped_column(
        String(30), nullable=False, default=AuditLinkRole.SUPPORTS.value
    )
    claim_key: Mapped[str] = mapped_column(String(200), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class ProjectContribution(Base):
    """User contribution declaration version (Schema R2.2 §5; Migration 0006)."""

    __tablename__ = "project_contributions"
    __table_args__ = (
        CheckConstraint(
            "version_number > 0", name="ck_project_contributions_version_number"
        ),
        _enum_check(
            "ai_assistance_level",
            AIAssistanceLevel,
            "ck_project_contributions_ai_assistance_level",
        ),
        CheckConstraint(
            "self_assessed_proficiency IS NULL OR self_assessed_proficiency IN "
            "('novice','advanced_beginner','competent','proficient','expert')",
            name="ck_project_contributions_self_assessed_proficiency",
        ),
        CheckConstraint(
            "jsonb_typeof(related_evidence_ids) = 'array'",
            name="ck_project_contributions_related_array",
        ),
        CheckConstraint(
            "jsonb_typeof(claimed_tasks) = 'array'",
            name="ck_project_contributions_claimed_tasks_array",
        ),
        CheckConstraint(
            "jsonb_typeof(claimed_design_decisions) = 'array'",
            name="ck_project_contributions_claimed_design_decisions_array",
        ),
        CheckConstraint(
            "jsonb_typeof(claimed_implementation) = 'array'",
            name="ck_project_contributions_claimed_implementation_array",
        ),
        CheckConstraint(
            "jsonb_typeof(claimed_testing) = 'array'",
            name="ck_project_contributions_claimed_testing_array",
        ),
        CheckConstraint(
            "jsonb_typeof(claimed_reviews) = 'array'",
            name="ck_project_contributions_claimed_reviews_array",
        ),
        UniqueConstraint(
            "project_id",
            "version_number",
            name="uq_project_contributions_project_version",
        ),
        Index(
            "ix_project_contributions_project_created",
            "project_id",
            text("created_at DESC"),
            "id",
        ),
        Index("ix_project_contributions_parent", "parent_contribution_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="RESTRICT"), nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    parent_contribution_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("project_contributions.id", ondelete="RESTRICT"),
        nullable=True,
    )
    responsibility_area: Mapped[str] = mapped_column(String(200), nullable=False)
    claimed_tasks: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    claimed_design_decisions: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    claimed_implementation: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    claimed_testing: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    claimed_reviews: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    ai_assistance_level: Mapped[str] = mapped_column(String(20), nullable=False)
    self_assessed_proficiency: Mapped[str | None] = mapped_column(String(20), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    related_evidence_ids: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )
