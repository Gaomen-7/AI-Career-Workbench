"""MVP Resume public request schemas (strict Pydantic input validation)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.domain.resume.enums import (
    DATE_TOKEN_PATTERN,
    MAX_RESUME_EDUCATION,
    MAX_RESUME_EXPERIENCES,
    MAX_RESUME_HIGHLIGHTS,
    MAX_RESUME_LINKS,
    MAX_RESUME_SKILLS,
    RESUME_CONTENT_SCHEMA_VERSION,
)

MAX_NAME_LENGTH = 200
MAX_ORG_LENGTH = 300
MAX_CONTACT_LENGTH = 200
MAX_LINK_LENGTH = 300
MAX_SUMMARY_LENGTH = 2000
MAX_DESCRIPTION_LENGTH = 2000
MAX_HIGHLIGHT_LENGTH = 400


def _strip_or_none(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class ResumeCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    career_pack_id: UUID


class ResumeBasics(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=MAX_CONTACT_LENGTH)
    phone: str | None = Field(default=None, max_length=60)
    location: str | None = Field(default=None, max_length=MAX_CONTACT_LENGTH)
    links: list[str] = Field(default_factory=list, max_length=MAX_RESUME_LINKS)

    @field_validator("full_name", "email", "phone", "location")
    @classmethod
    def _clean_scalar(cls, value: str | None) -> str | None:
        return _strip_or_none(value)

    @field_validator("links")
    @classmethod
    def _clean_links(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for item in value:
            text = item.strip()
            if not text:
                raise ValueError("link must not be blank")
            if len(text) > MAX_LINK_LENGTH:
                raise ValueError("link too long")
            cleaned.append(text)
        if len(set(cleaned)) != len(cleaned):
            raise ValueError("duplicate link")
        return cleaned


class ResumeSourceRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ref_type: Literal[
        "profile_skill",
        "work_experience_record",
        "education_record",
        "profile_evidence",
    ]
    ref_id: UUID


class ResumeSkillEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=MAX_NAME_LENGTH)
    source_ref: ResumeSourceRef | None = None
    user_declared: bool = False

    @field_validator("name")
    @classmethod
    def _name_nonblank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("skill name must not be blank")
        return cleaned

    @model_validator(mode="after")
    def _single_origin(self) -> ResumeSkillEntry:
        if (self.source_ref is not None) == self.user_declared:
            raise ValueError("skill must have exactly one of source_ref or user_declared")
        if self.source_ref is not None and self.source_ref.ref_type != "profile_skill":
            raise ValueError("skill source_ref must reference a profile_skill")
        return self


class ResumeExperienceEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["work", "project", "self_declared"]
    organization: str | None = Field(default=None, max_length=MAX_ORG_LENGTH)
    role_title: str | None = Field(default=None, max_length=MAX_NAME_LENGTH)
    start_date: str | None = Field(default=None, pattern=DATE_TOKEN_PATTERN)
    end_date: str | None = Field(default=None, pattern=DATE_TOKEN_PATTERN)
    is_current: bool = False
    description: str | None = Field(default=None, max_length=MAX_DESCRIPTION_LENGTH)
    highlights: list[str] = Field(default_factory=list, max_length=MAX_RESUME_HIGHLIGHTS)
    source_ref: ResumeSourceRef | None = None
    user_declared: bool = False

    @field_validator("organization", "role_title", "end_date", "description")
    @classmethod
    def _clean_optional(cls, value: str | None) -> str | None:
        return _strip_or_none(value)

    @field_validator("highlights")
    @classmethod
    def _clean_highlights(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for item in value:
            text = item.strip()
            if not text:
                raise ValueError("highlight must not be blank")
            if len(text) > MAX_HIGHLIGHT_LENGTH:
                raise ValueError("highlight too long")
            cleaned.append(text)
        return cleaned

    @model_validator(mode="after")
    def _check(self) -> ResumeExperienceEntry:
        if (self.source_ref is not None) == self.user_declared:
            raise ValueError("experience must have exactly one of source_ref or user_declared")
        if self.source_ref is not None and self.source_ref.ref_type not in (
            "work_experience_record",
            "profile_evidence",
        ):
            raise ValueError("experience source_ref type is not allowed")
        if self.user_declared and self.kind != "self_declared":
            raise ValueError("user_declared experience must use kind self_declared")
        if not any(
            [
                self.organization,
                self.role_title,
                self.description,
                self.highlights,
            ]
        ):
            raise ValueError("experience must contain at least one content field")
        if self.is_current and self.end_date is not None:
            raise ValueError("current experience must not carry an end_date")
        return self


class ResumeEducationEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    institution: str = Field(min_length=1, max_length=MAX_ORG_LENGTH)
    degree: str | None = Field(default=None, max_length=100)
    field_of_study: str | None = Field(default=None, max_length=MAX_NAME_LENGTH)
    start_date: str | None = Field(default=None, pattern=DATE_TOKEN_PATTERN)
    end_date: str | None = Field(default=None, pattern=DATE_TOKEN_PATTERN)
    is_current: bool = False
    description: str | None = Field(default=None, max_length=MAX_DESCRIPTION_LENGTH)
    highlights: list[str] = Field(default_factory=list, max_length=MAX_RESUME_HIGHLIGHTS)
    source_ref: ResumeSourceRef | None = None
    user_declared: bool = False

    @field_validator("institution")
    @classmethod
    def _institution_nonblank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("institution must not be blank")
        return cleaned

    @field_validator("degree", "field_of_study", "end_date", "description")
    @classmethod
    def _clean_optional(cls, value: str | None) -> str | None:
        return _strip_or_none(value)

    @field_validator("highlights")
    @classmethod
    def _clean_highlights(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for item in value:
            text = item.strip()
            if not text:
                raise ValueError("highlight must not be blank")
            if len(text) > MAX_HIGHLIGHT_LENGTH:
                raise ValueError("highlight too long")
            cleaned.append(text)
        return cleaned

    @model_validator(mode="after")
    def _check(self) -> ResumeEducationEntry:
        if (self.source_ref is not None) == self.user_declared:
            raise ValueError("education must have exactly one of source_ref or user_declared")
        if self.source_ref is not None and self.source_ref.ref_type != "education_record":
            raise ValueError("education source_ref must reference an education_record")
        if self.is_current and self.end_date is not None:
            raise ValueError("current education must not carry an end_date")
        return self


class ResumeContentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["mvp.resume_content.v1"] = RESUME_CONTENT_SCHEMA_VERSION
    basics: ResumeBasics = Field(default_factory=ResumeBasics)
    target_role: str | None = Field(default=None, max_length=MAX_NAME_LENGTH)
    headline: str | None = Field(default=None, max_length=MAX_NAME_LENGTH)
    summary: str | None = Field(default=None, max_length=MAX_SUMMARY_LENGTH)
    skills: list[ResumeSkillEntry] = Field(default_factory=list, max_length=MAX_RESUME_SKILLS)
    experiences: list[ResumeExperienceEntry] = Field(
        default_factory=list, max_length=MAX_RESUME_EXPERIENCES
    )
    education: list[ResumeEducationEntry] = Field(
        default_factory=list, max_length=MAX_RESUME_EDUCATION
    )

    @field_validator("target_role", "headline", "summary")
    @classmethod
    def _clean_optional(cls, value: str | None) -> str | None:
        return _strip_or_none(value)


class ResumeUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_updated_at: datetime
    content: ResumeContentInput

    @field_validator("expected_updated_at")
    @classmethod
    def _expected_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("expected_updated_at must include timezone")
        return value.astimezone(UTC)


class ResumeConfirm(BaseModel):
    model_config = ConfigDict(extra="forbid")
