"""M2 public request schemas (D05 §3.5 / D02 §2.4, §6.1).

All models are strict, extra=forbid and reject server-only fields. Length
and blank rules are enforced here; cross-row/global catalog rules live in
the catalog service under the governance advisory lock.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictStr, field_validator, model_validator

from app.domain.skills.normalization import CATEGORIES, SKILL_KEY_PATTERN

Category = Literal[
    "programming",
    "llm_application",
    "agent_engineering",
    "retrieval",
    "backend",
    "data_engineering",
    "infrastructure",
    "quality_assurance",
    "observability",
    "system_design",
    "professional",
    "other",
]

_DATETIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}[T ].+$")


def _ensure_category(value: object) -> object:
    if not isinstance(value, str) or value not in CATEGORIES:
        raise ValueError("invalid category")
    return value


def _validate_name(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("name must be a string")
    if len(value) > 200:
        raise ValueError("name too long")
    if value.strip() == "":
        raise ValueError("name must not be blank")
    return value.strip()


def _validate_description(value: object) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("description must be a string")
    if len(value) > 2000:
        raise ValueError("description too long")
    return value


def _validate_aliases(value: object) -> list[str]:
    if not isinstance(value, list):
        raise ValueError("aliases must be a list")
    if len(value) > 20:
        raise ValueError("too many aliases")
    result: list[str] = []
    for item in value:
        if not isinstance(item, str):
            raise ValueError("alias must be a string")
        if len(item) > 100 or item.strip() == "":
            raise ValueError("invalid alias")
        result.append(item)
    return result


class EmptyBody(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SkillCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    skill_key: StrictStr
    name: StrictStr
    description: StrictStr | None = None
    category: Category
    aliases: list[StrictStr] = Field(default_factory=list)

    @field_validator("skill_key")
    @classmethod
    def _check_key(cls, value: str) -> str:
        if not SKILL_KEY_PATTERN.fullmatch(value):
            raise ValueError("invalid skill_key")
        return value

    @field_validator("name")
    @classmethod
    def _check_name(cls, value: str) -> str:
        return _validate_name(value)

    @field_validator("description")
    @classmethod
    def _check_description(cls, value: str | None) -> str | None:
        return _validate_description(value)

    @field_validator("category")
    @classmethod
    def _check_category(cls, value: str) -> str:
        return str(_ensure_category(value))

    @field_validator("aliases")
    @classmethod
    def _check_aliases(cls, value: list[str]) -> list[str]:
        return _validate_aliases(value)


class SkillUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: StrictStr | None = None
    description: StrictStr | None = None
    category: Category | None = None
    aliases: list[StrictStr] | None = None

    @model_validator(mode="after")
    def _check_provided(self) -> SkillUpdate:
        provided = set(self.model_fields_set)
        allowed = {"name", "description", "category", "aliases"}
        if not provided or not provided <= allowed:
            raise ValueError("at least one editable field is required")
        if "name" in provided:
            if self.name is None:
                raise ValueError("name cannot be null")
            self.name = _validate_name(self.name)
        if "description" in provided:
            self.description = _validate_description(self.description)
        if "category" in provided:
            if self.category is None:
                raise ValueError("category cannot be null")
            self.category = str(_ensure_category(self.category))  # type: ignore[assignment]
        if "aliases" in provided:
            if self.aliases is None:
                raise ValueError("aliases cannot be null")
            self.aliases = _validate_aliases(self.aliases)
        return self

    @field_validator("category")
    @classmethod
    def _check_category(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return str(_ensure_category(value))

    @field_validator("aliases")
    @classmethod
    def _check_aliases(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        return _validate_aliases(value)

    @field_validator("name")
    @classmethod
    def _check_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _validate_name(value)

    @field_validator("description")
    @classmethod
    def _check_description(cls, value: str | None) -> str | None:
        return _validate_description(value)


def _parse_tz_aware(value: object) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("invalid timestamp") from exc
    else:
        raise ValueError("invalid timestamp")
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp must be timezone-aware")
    return parsed.astimezone(UTC)


def _validate_review_note(value: object) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("note must be a string")
    if len(value) > 500:
        raise ValueError("note too long")
    return value


class MappingReview(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["approve", "reject", "select"]
    skill_ids: list[UUID] | None = None
    note: StrictStr | None = None
    expected_updated_at: datetime | None = None

    @field_validator("skill_ids", mode="before")
    @classmethod
    def _check_skill_ids(cls, value: object) -> object:
        if value is None:
            return None
        if not isinstance(value, list):
            raise ValueError("skill_ids must be an array")
        return value

    @field_validator("note")
    @classmethod
    def _check_note(cls, value: str | None) -> str | None:
        return _validate_review_note(value)

    @field_validator("expected_updated_at", mode="before")
    @classmethod
    def _check_expected(cls, value: object) -> datetime:
        return _parse_tz_aware(value)

    @model_validator(mode="after")
    def _check_action_fields(self) -> MappingReview:
        if self.action == "select":
            if "skill_ids" not in self.model_fields_set:
                raise ValueError("select requires skill_ids")
            if not self.skill_ids:
                raise ValueError("select requires non-empty skill_ids")
        else:
            if "skill_ids" in self.model_fields_set:
                raise ValueError("skill_ids is only valid for select")
        if "expected_updated_at" in self.model_fields_set and self.expected_updated_at is None:
            raise ValueError("expected_updated_at cannot be null")
        return self


class MappingConfirm(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_updated_at: datetime | None = None

    @field_validator("expected_updated_at", mode="before")
    @classmethod
    def _check_expected(cls, value: object) -> datetime:
        return _parse_tz_aware(value)

    @model_validator(mode="after")
    def _check_null(self) -> MappingConfirm:
        if "expected_updated_at" in self.model_fields_set and self.expected_updated_at is None:
            raise ValueError("expected_updated_at cannot be null")
        return self


class SeedSkill(BaseModel):
    model_config = ConfigDict(extra="forbid")

    skill_key: StrictStr
    name: StrictStr
    description: StrictStr | None = None
    category: Category
    aliases: list[StrictStr] = Field(default_factory=list)

    @field_validator("skill_key")
    @classmethod
    def _check_key(cls, value: str) -> str:
        if not SKILL_KEY_PATTERN.fullmatch(value):
            raise ValueError("invalid skill_key")
        return value

    @field_validator("name")
    @classmethod
    def _check_name(cls, value: str) -> str:
        return _validate_name(value)

    @field_validator("description")
    @classmethod
    def _check_description(cls, value: str | None) -> str | None:
        return _validate_description(value)

    @field_validator("aliases")
    @classmethod
    def _check_aliases(cls, value: list[str]) -> list[str]:
        return _validate_aliases(value)


class SeedPackage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    taxonomy_version: StrictStr
    seed_version: StrictStr
    skills: list[SeedSkill]

    @field_validator("taxonomy_version")
    @classmethod
    def _check_taxonomy(cls, value: str) -> str:
        if value != "1.0":
            raise ValueError("unsupported taxonomy_version")
        return value

    @field_validator("seed_version")
    @classmethod
    def _check_seed_version(cls, value: str) -> str:
        if not value.strip() or len(value) > 50:
            raise ValueError("invalid seed_version")
        return value

    @model_validator(mode="after")
    def _check_package(self) -> SeedPackage:
        keys = [skill.skill_key for skill in self.skills]
        if len(set(keys)) != len(keys):
            raise ValueError("duplicate skill_key in seed package")
        return self
