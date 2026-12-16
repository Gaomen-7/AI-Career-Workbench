"""P2 snapshot/evidence/audit/contribution enums (Schema R2.2, DB VARCHAR + CHECK)."""

from enum import StrEnum


class SnapshotStatus(StrEnum):
    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"
    INTEGRITY_FAILED = "integrity_failed"


class IntegrityStatus(StrEnum):
    PENDING = "pending"
    VERIFIED = "verified"
    FAILED = "failed"


class ContentInspectionStatus(StrEnum):
    NOT_INSPECTED = "not_inspected"
    INSPECTED = "inspected"
    TOO_LARGE = "too_large"
    REJECTED_BINARY = "rejected_binary"
    REJECTED_SENSITIVE = "rejected_sensitive"
    REJECTED_ENCODING = "rejected_encoding"


class EvidenceSourceType(StrEnum):
    GIT_METADATA = "git_metadata"
    USER_UPLOADED = "user_uploaded"
    USER_DECLARED = "user_declared"
    AGENT_REPORTED = "agent_reported"
    SYSTEM_VERIFIED = "system_verified"


class EvidenceType(StrEnum):
    DESIGN = "design"
    IMPLEMENTATION = "implementation"
    TEST = "test"
    ISSUE = "issue"
    DECISION = "decision"
    REVIEW = "review"
    CONTRIBUTION = "contribution"
    RELEASE = "release"
    OTHER = "other"


class VerificationStatus(StrEnum):
    UNVERIFIED = "unverified"
    SOURCE_CHECKED = "source_checked"
    SYSTEM_VERIFIED = "system_verified"
    REJECTED = "rejected"
    STALE = "stale"


class AuditStatus(StrEnum):
    DRAFT = "draft"
    GENERATING = "generating"
    REVIEW_REQUIRED = "review_required"
    CONFIRMED = "confirmed"
    FAILED = "failed"
    SUPERSEDED = "superseded"


class AuditLinkRole(StrEnum):
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"
    CONTEXT = "context"


class AIAssistanceLevel(StrEnum):
    NONE = "none"
    LIMITED = "limited"
    SUBSTANTIAL = "substantial"
    DOMINANT = "dominant"


class ProficiencyLevel(StrEnum):
    NOVICE = "novice"
    ADVANCED_BEGINNER = "advanced_beginner"
    COMPETENT = "competent"
    PROFICIENT = "proficient"
    EXPERT = "expert"
