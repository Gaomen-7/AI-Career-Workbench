"""M3 gap analysis enums and frozen constants (D03 v1.0 §3/§6)."""

from enum import StrEnum
from typing import Final

M3_RULE_VERSION: Final = "m3-rules-1.0"
GAP_CONSUMER_VERSION: Final = "m3-input.v1"
GAP_SCHEMA_VERSION: Final = "m3.input_snapshot.v1"


class GapStatus(StrEnum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"
    SUPERSEDED = "superseded"


class ItemKind(StrEnum):
    NO_GAP = "no_gap"
    SKILL_GAP = "skill_gap"
    EVIDENCE_GAP = "evidence_gap"
    INFO_UNKNOWN = "info_unknown"
    REQUIREMENT_UNRESOLVED = "requirement_unresolved"


class MappingResolutionStatus(StrEnum):
    MATCHED = "matched"
    REJECTED_ONLY = "rejected_only"
    AMBIGUOUS = "ambiguous"
    UNMAPPED = "unmapped"


class RecommendationKind(StrEnum):
    DEVELOP_SKILL_AND_EVIDENCE = "develop_skill_and_evidence"
    PROVIDE_SUPPORTING_EVIDENCE = "provide_supporting_evidence"
    DECLARE_OR_ASSESS_SKILL = "declare_or_assess_skill"
    COMPLETE_SKILL_MAPPING = "complete_skill_mapping"


class ReasonCode(StrEnum):
    SKILL_GAP = "skill_gap"
    EVIDENCE_GAP = "evidence_gap"
    INFO_UNKNOWN = "info_unknown"
    REQUIREMENT_UNRESOLVED = "requirement_unresolved"


class Priority(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
