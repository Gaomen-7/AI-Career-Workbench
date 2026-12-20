"""M1 Career Profile domain enums (D01-R2.3 §5/§11; VARCHAR + CHECK storage)."""

from enum import StrEnum
from typing import Final

SKILL_TAXONOMY_VERSION: Final = "1.0"
PROFILE_SCHEMA_VERSION: Final = "1.0"
M1_RULE_VERSION: Final = "m1-assessments-1.0"


class ProfileStatus(StrEnum):
    ACTIVE = "active"
    ARCHIVED = "archived"


class RevisionStatus(StrEnum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"
    SUPERSEDED = "superseded"


class DatePrecision(StrEnum):
    DAY = "day"
    MONTH = "month"


class EmploymentType(StrEnum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    INTERNSHIP = "internship"
    CONTRACT = "contract"
    FREELANCE = "freelance"
    VOLUNTEER = "volunteer"
    OTHER = "other"


class SkillOrigin(StrEnum):
    SEED = "seed"
    USER_CREATED = "user_created"


class SkillStatus(StrEnum):
    ACTIVE = "active"
    DEPRECATED = "deprecated"


class AssessmentOrigin(StrEnum):
    SELF_DECLARED = "self_declared"
    RULE_BASED = "rule_based"
    MANUAL_REVIEW = "manual_review"


class EvidenceKind(StrEnum):
    SELF_DECLARATION = "self_declaration"
    EDUCATION_RECORD = "education_record"
    WORK_EXPERIENCE_RECORD = "work_experience_record"
    EXTERNAL_MATERIAL = "external_material"
    ENGINEERING_EVIDENCE = "engineering_evidence"
    PROJECT_CONTRIBUTION = "project_contribution"


class SupportRole(StrEnum):
    PRIMARY = "primary"
    SUPPORTING = "supporting"
    CONTEXT = "context"
