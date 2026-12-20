"""M2 skill catalog / mapping enums (D02-R1.4 §3/§4; VARCHAR + CHECK storage)."""

from enum import StrEnum
from typing import Final

M2_RULE_VERSION: Final = "m2-rules-1.0"
SKILL_TAXONOMY_VERSION: Final = "1.0"


class MappingSetStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    SUPERSEDED = "superseded"


class MappingStatus(StrEnum):
    MAPPED = "mapped"
    UNMAPPED = "unmapped"
    AMBIGUOUS = "ambiguous"


class MatchMethod(StrEnum):
    EXACT_KEY = "exact_key"
    EXACT_NAME = "exact_name"
    EXACT_ALIAS = "exact_alias"
    NORMALIZED_NAME = "normalized_name"
    NORMALIZED_ALIAS = "normalized_alias"
    TECHNOLOGY_CANDIDATE = "technology_candidate"
    MANUAL_SELECTION = "manual_selection"
    NONE = "none"


class Confidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    NONE = "none"


class MappingReviewStatus(StrEnum):
    NOT_REQUIRED = "not_required"
    NEEDS_REVIEW = "needs_review"
    APPROVED = "approved"
    REJECTED = "rejected"


# Frozen 21-tuple allowlist for (mapping_status, match_method, confidence, review_status)
# (D02 §3.3; DB CHECK and service layer share this exact set).
RULE_TUPLES: Final[tuple[tuple[str, str, str, str], ...]] = (
    ("mapped", "exact_key", "high", "not_required"),
    ("mapped", "exact_name", "high", "not_required"),
    ("mapped", "exact_alias", "high", "not_required"),
    ("mapped", "normalized_name", "medium", "needs_review"),
    ("mapped", "normalized_name", "medium", "approved"),
    ("mapped", "normalized_name", "medium", "rejected"),
    ("mapped", "normalized_alias", "medium", "needs_review"),
    ("mapped", "normalized_alias", "medium", "approved"),
    ("mapped", "normalized_alias", "medium", "rejected"),
    ("mapped", "manual_selection", "high", "approved"),
    ("unmapped", "none", "none", "not_required"),
    ("ambiguous", "exact_name", "low", "needs_review"),
    ("ambiguous", "exact_alias", "low", "needs_review"),
    ("ambiguous", "normalized_name", "low", "needs_review"),
    ("ambiguous", "normalized_alias", "low", "needs_review"),
    ("ambiguous", "technology_candidate", "low", "needs_review"),
    ("ambiguous", "exact_name", "low", "rejected"),
    ("ambiguous", "exact_alias", "low", "rejected"),
    ("ambiguous", "normalized_name", "low", "rejected"),
    ("ambiguous", "normalized_alias", "low", "rejected"),
    ("ambiguous", "technology_candidate", "low", "rejected"),
)
