"""M1 public request schemas (P3; strict types, extra=forbid; D05 §3.3).

Public schemas never declare owner_id, assessment_origin, rule_version,
system_verified, id, profile_skill_id, assessment_id, timestamps or
fingerprints; any extra field fails L0 validation with 422 validation_error.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictInt,
    StrictStr,
    field_validator,
    model_validator,
)

Precision = Literal["day", "month"]
EmploymentType = Literal[
    "full_time", "part_time", "internship", "contract", "freelance", "volunteer", "other"
]
EvidenceKind = Literal[
    "self_declaration",
    "education_record",
    "work_experience_record",
    "external_material",
    "engineering_evidence",
    "project_contribution",
]
SupportRole = Literal["primary", "supporting", "context"]


def _nonblank(value: str) -> str:
    if not value.strip():
        raise ValueError("must not be blank")
    return value


def _parse_aware_datetime(value: object) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("expected tz-aware ISO-8601 datetime") from exc
    else:
        raise ValueError("expected tz-aware ISO-8601 datetime")
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("expected tz-aware datetime")
    return parsed


class _P3Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ProfileCreate(_P3Model):
    title: Annotated[StrictStr, Field(min_length=1, max_length=200)]

    @field_validator("title")
    @classmethod
    def _title_nonblank(cls, value: str) -> str:
        return _nonblank(value)


class ProfileUpdate(_P3Model):
    expected_updated_at: datetime
    title: Annotated[StrictStr, Field(min_length=1, max_length=200)] | None = None
    status: Literal["active", "archived"] | None = None

    @field_validator("expected_updated_at", mode="before")
    @classmethod
    def _expected_updated_at_aware(cls, value: object) -> datetime:
        return _parse_aware_datetime(value)

    @model_validator(mode="after")
    def _explicit_null_and_blank_rejected(self) -> ProfileUpdate:
        if "title" in self.model_fields_set:
            if self.title is None:
                raise ValueError("title cannot be null")
            _nonblank(self.title)
        if "status" in self.model_fields_set and self.status is None:
            raise ValueError("status cannot be null")
        return self


class EducationRecordIn(_P3Model):
    client_ref: Annotated[StrictStr, Field(min_length=1, max_length=64)]
    institution: Annotated[StrictStr, Field(min_length=1, max_length=300)]
    degree: Annotated[StrictStr, Field(max_length=100)] | None = None
    field_of_study: Annotated[StrictStr, Field(max_length=200)] | None = None
    start_date: StrictStr | None = None
    start_date_precision: Precision | None = None
    end_date: StrictStr | None = None
    end_date_precision: Precision | None = None
    is_current: StrictBool = False
    description: Annotated[StrictStr, Field(max_length=20000)] | None = None
    highlights: list[Annotated[StrictStr, Field(min_length=1, max_length=1000)]] = Field(
        default_factory=list
    )
    sort_order: Annotated[StrictInt, Field(ge=0)] = 0

    @field_validator("institution")
    @classmethod
    def _institution_nonblank(cls, value: str) -> str:
        return _nonblank(value)


class WorkExperienceRecordIn(_P3Model):
    client_ref: Annotated[StrictStr, Field(min_length=1, max_length=64)]
    organization: Annotated[StrictStr, Field(min_length=1, max_length=300)]
    role_title: Annotated[StrictStr, Field(min_length=1, max_length=200)]
    employment_type: EmploymentType | None = None
    start_date: StrictStr | None = None
    start_date_precision: Precision | None = None
    end_date: StrictStr | None = None
    end_date_precision: Precision | None = None
    is_current: StrictBool = False
    description: Annotated[StrictStr, Field(max_length=20000)] | None = None
    highlights: list[Annotated[StrictStr, Field(min_length=1, max_length=1000)]] = Field(
        default_factory=list
    )
    sort_order: Annotated[StrictInt, Field(ge=0)] = 0

    @field_validator("organization", "role_title")
    @classmethod
    def _nonblank_fields(cls, value: str) -> str:
        return _nonblank(value)


class CareerGoalIn(_P3Model):
    client_ref: Annotated[StrictStr, Field(min_length=1, max_length=64)]
    title: Annotated[StrictStr, Field(min_length=1, max_length=200)]
    target_role: Annotated[StrictStr, Field(max_length=200)] | None = None
    target_industry: Annotated[StrictStr, Field(max_length=200)] | None = None
    description: Annotated[StrictStr, Field(max_length=20000)] | None = None
    target_date: StrictStr | None = None
    target_date_precision: Precision | None = None
    target_job_id: UUID | None = None
    sort_order: Annotated[StrictInt, Field(ge=0)] = 0

    @field_validator("title")
    @classmethod
    def _title_nonblank(cls, value: str) -> str:
        return _nonblank(value)


class ManualReviewIn(_P3Model):
    assessed_theory_level: Annotated[StrictInt, Field(ge=0, le=4)] | None = None
    assessed_practice_level: Annotated[StrictInt, Field(ge=0, le=4)] | None = None
    summary: Annotated[StrictStr, Field(max_length=20000)] | None = None


class EvidenceIn(_P3Model):
    evidence_kind: EvidenceKind
    support_role: SupportRole
    education_record_ref: Annotated[StrictStr, Field(min_length=1, max_length=64)] | None = None
    work_experience_record_ref: Annotated[StrictStr, Field(min_length=1, max_length=64)] | None = (
        None
    )
    engineering_evidence_id: UUID | None = None
    project_contribution_id: UUID | None = None
    source_reference: Annotated[StrictStr, Field(max_length=500)] | None = None
    note: Annotated[StrictStr, Field(max_length=20000)] | None = None


class ProfileSkillIn(_P3Model):
    skill_id: UUID
    self_assessed_theory_level: Annotated[StrictInt, Field(ge=0, le=4)] | None = None
    self_assessed_practice_level: Annotated[StrictInt, Field(ge=0, le=4)] | None = None
    declaration_note: StrictStr | None = None
    manual_review: ManualReviewIn | None = None
    evidence: list[EvidenceIn] = Field(default_factory=list)


class RevisionCreate(_P3Model):
    parent_revision_id: UUID | None = None
    headline: Annotated[StrictStr, Field(max_length=300)] | None = None
    summary: Annotated[StrictStr, Field(max_length=20000)] | None = None
    change_summary: Annotated[StrictStr, Field(max_length=20000)] | None = None
    education_records: list[EducationRecordIn] = Field(default_factory=list)
    work_experience_records: list[WorkExperienceRecordIn] = Field(default_factory=list)
    career_goals: list[CareerGoalIn] = Field(default_factory=list)
    profile_skills: list[ProfileSkillIn] = Field(default_factory=list)

    @model_validator(mode="after")
    def _unique_client_refs(self) -> RevisionCreate:
        for name, items in (
            ("education_records", self.education_records),
            ("work_experience_records", self.work_experience_records),
            ("career_goals", self.career_goals),
        ):
            refs = [item.client_ref for item in items]
            if len(refs) != len(set(refs)):
                raise ValueError(f"duplicate client_ref in {name}")
        return self


class EmptyBody(_P3Model):
    """Confirm endpoints: body omitted or {}; extra=forbid rejects anything else."""
