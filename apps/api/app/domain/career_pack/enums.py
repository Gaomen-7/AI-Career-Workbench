"""MVP Career Pack enums and frozen constants (template/rule versions)."""

from enum import StrEnum
from typing import Final

CAREER_PACK_TEMPLATE_VERSION: Final = "mvp.career_pack.template.v1"
CAREER_PACK_RULE_VERSION: Final = "mvp-cp-rules-1.0"
CAREER_PACK_SNAPSHOT_SCHEMA_VERSION: Final = "mvp.career_pack_snapshot.v1"
CAREER_PACK_SECTIONS_SCHEMA_VERSION: Final = "mvp.career_pack_sections.v1"

MAX_BLOCK_CONTENT_LENGTH: Final = 5000
MAX_BLOCK_TITLE_LENGTH: Final = 200


class CareerPackStatus(StrEnum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"
    SUPERSEDED = "superseded"


class SectionCode(StrEnum):
    RESUME_FOCUS = "resume_focus"
    JD_KEYWORDS = "jd_keywords"
    INTERVIEW_PREP = "interview_prep"
    IMPROVEMENT_PLAN = "improvement_plan"


SECTION_ORDER: Final[tuple[str, ...]] = (
    SectionCode.RESUME_FOCUS.value,
    SectionCode.JD_KEYWORDS.value,
    SectionCode.INTERVIEW_PREP.value,
    SectionCode.IMPROVEMENT_PLAN.value,
)

SECTION_TITLES: Final[dict[str, str]] = {
    SectionCode.RESUME_FOCUS.value: "简历定向建议",
    SectionCode.JD_KEYWORDS.value: "JD 关键词与覆盖情况",
    SectionCode.INTERVIEW_PREP.value: "面试准备",
    SectionCode.IMPROVEMENT_PLAN.value: "技能与证据提升计划",
}

SECTION_BLOCK_PREFIX: Final[dict[str, str]] = {
    SectionCode.RESUME_FOCUS.value: "rf",
    SectionCode.JD_KEYWORDS.value: "kw",
    SectionCode.INTERVIEW_PREP.value: "ip",
    SectionCode.IMPROVEMENT_PLAN.value: "pl",
}


class BlockKind(StrEnum):
    EXISTING_CLAIM = "existing_claim"
    SUGGESTION = "suggestion"
    PENDING = "pending"
    GENERIC_EXAMPLE = "generic_example"
    USER_EDITED = "user_edited"


GENERATED_BLOCK_KINDS: Final[tuple[str, ...]] = (
    BlockKind.EXISTING_CLAIM.value,
    BlockKind.SUGGESTION.value,
    BlockKind.PENDING.value,
    BlockKind.GENERIC_EXAMPLE.value,
)

BLOCK_KIND_LABELS: Final[dict[str, str]] = {
    BlockKind.EXISTING_CLAIM.value: "已有声明/引用",
    BlockKind.SUGGESTION.value: "建议",
    BlockKind.PENDING.value: "待补充",
    BlockKind.GENERIC_EXAMPLE.value: "通用示例（非你的经历）",
    BlockKind.USER_EDITED.value: "用户编辑（未经验证）",
}

PROVENANCE_REF_TYPES: Final[tuple[str, ...]] = (
    "gap_analysis",
    "gap_item",
    "gap_recommendation",
    "requirement",
    "skill",
    "profile_skill",
    "profile_evidence",
)
