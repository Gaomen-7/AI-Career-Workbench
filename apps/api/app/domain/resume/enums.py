"""MVP Resume enums and frozen constants (template/rule/schema versions)."""

from enum import StrEnum
from typing import Final

RESUME_TEMPLATE_VERSION: Final = "mvp.resume.template.v1"
RESUME_RULE_VERSION: Final = "mvp-resume-rules-1.0"
RESUME_SNAPSHOT_SCHEMA_VERSION: Final = "mvp.resume_snapshot.v1"
RESUME_CONTENT_SCHEMA_VERSION: Final = "mvp.resume_content.v1"

MAX_RESUME_SKILLS: Final = 40
MAX_RESUME_EXPERIENCES: Final = 20
MAX_RESUME_EDUCATION: Final = 10
MAX_RESUME_HIGHLIGHTS: Final = 10
MAX_RESUME_LINKS: Final = 5


class ResumeStatus(StrEnum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"
    SUPERSEDED = "superseded"


class ResumeExperienceKind(StrEnum):
    WORK = "work"
    PROJECT = "project"
    SELF_DECLARED = "self_declared"


SOURCE_REF_TYPES: Final[tuple[str, ...]] = (
    "profile_skill",
    "work_experience_record",
    "education_record",
    "profile_evidence",
)

EXPERIENCE_REF_TYPES: Final[tuple[str, ...]] = (
    "work_experience_record",
    "profile_evidence",
)

DATE_TOKEN_PATTERN: Final = r"^[0-9]{4}(-(0[1-9]|1[0-2])(-(0[1-9]|[12][0-9]|3[01]))?)?$"
