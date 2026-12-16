"""P1 JD Intelligence domain enums and version constants.

Values follow docs/p1/P1_DESIGN.md 1.3 §2.4/§3.1/§5 and
docs/dev-log/P1_T1_PLAN.md R3b §2.2. Database storage uses VARCHAR + CHECK
(never PostgreSQL native ENUM); these StrEnum members are the Python-side
single source of truth for the allowed values.
"""

from enum import StrEnum
from typing import Final, Literal

# Analysis report structure contract version (ADR-P1-006: upgraded to 1.1).
ANALYSIS_SCHEMA_VERSION: Final[Literal["1.1"]] = "1.1"
# Capability taxonomy version (P1_DESIGN §3.1, unchanged by the amendment).
TAXONOMY_VERSION: Final[Literal["1.0"]] = "1.0"


class JobStatus(StrEnum):
    ACTIVE = "active"
    ARCHIVED = "archived"


class RunStatus(StrEnum):
    """Persisted Run states only; awaiting_review is a derived display state
    (ADR-P1-003) and must never appear here."""

    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AnalysisStatus(StrEnum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"
    SUPERSEDED = "superseded"


class AnalysisOrigin(StrEnum):
    LLM = "llm"
    MANUAL = "manual"


class RequirementType(StrEnum):
    """Job-side necessity classification (required / preferred / unspecified)."""

    REQUIRED = "required"
    PREFERRED = "preferred"
    UNSPECIFIED = "unspecified"


class Importance(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNKNOWN = "unknown"


class SourceType(StrEnum):
    """Capability identification provenance (ADR-P1-006). Independent from
    RequirementTypeSource; the two must never be conflated."""

    EXPLICIT = "explicit"
    INFERRED = "inferred"


class RequirementTypeSource(StrEnum):
    """Necessity-classification provenance (ADR-P1-006, BR-05 option A).
    Independent from SourceType (capability identification provenance)."""

    EXPLICIT = "explicit"
    INFERRED = "inferred"


class CapabilityCategory(StrEnum):
    """taxonomy v1 — twelve categories (P1_DESIGN §3.1)."""

    PROGRAMMING = "programming"
    LLM_APPLICATION = "llm_application"
    AGENT_ENGINEERING = "agent_engineering"
    RETRIEVAL = "retrieval"
    BACKEND = "backend"
    DATA_ENGINEERING = "data_engineering"
    INFRASTRUCTURE = "infrastructure"
    QUALITY_ASSURANCE = "quality_assurance"
    OBSERVABILITY = "observability"
    SYSTEM_DESIGN = "system_design"
    PROFESSIONAL = "professional"
    OTHER = "other"
