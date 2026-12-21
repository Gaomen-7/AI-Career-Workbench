"""MVP private interview practice schemas and stored-answer helpers."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.domain.interview.enums import (
    ANSWER_BODY_FIELDS,
    ANSWER_FIELDS,
    MAX_ANSWER_FIELD_LENGTH,
    QUESTION_KEY_PATTERN,
)

PracticeStatus = Literal["practiced", "needs_improvement"]


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class InterviewAnswerInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    situation: str | None = Field(default=None, max_length=MAX_ANSWER_FIELD_LENGTH)
    task: str | None = Field(default=None, max_length=MAX_ANSWER_FIELD_LENGTH)
    action: str | None = Field(default=None, max_length=MAX_ANSWER_FIELD_LENGTH)
    result: str | None = Field(default=None, max_length=MAX_ANSWER_FIELD_LENGTH)
    free_text: str | None = Field(default=None, max_length=MAX_ANSWER_FIELD_LENGTH)
    notes: str | None = Field(default=None, max_length=MAX_ANSWER_FIELD_LENGTH)

    @field_validator(*ANSWER_FIELDS)
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return _clean(value)

    @model_validator(mode="after")
    def _substantive_answer(self) -> InterviewAnswerInput:
        if not any(getattr(self, field) for field in ANSWER_BODY_FIELDS):
            raise ValueError("answer requires at least one non-empty response field")
        return self


class InterviewPracticeCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    career_pack_id: str
    question_key: str = Field(pattern=QUESTION_KEY_PATTERN)
    status: PracticeStatus
    answer: InterviewAnswerInput


class InterviewPracticeUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_updated_at: datetime
    status: PracticeStatus
    answer: InterviewAnswerInput

    @field_validator("expected_updated_at")
    @classmethod
    def _expected_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("expected_updated_at must include timezone")
        return value.astimezone(UTC)


def validate_answer_json(value: Any) -> dict[str, Any]:
    """Validate a stored answer object; raises ValueError on malformed data."""
    if not isinstance(value, dict):
        raise ValueError("stored answer is not an object")
    cleaned: dict[str, Any] = {}
    for field in ANSWER_FIELDS:
        raw = value.get(field)
        if raw is not None and not isinstance(raw, str):
            raise ValueError("stored answer field is not a string")
        text = raw.strip() if isinstance(raw, str) else ""
        if len(text) > MAX_ANSWER_FIELD_LENGTH:
            raise ValueError("stored answer field too long")
        cleaned[field] = text or None
    if not any(cleaned[field] for field in ANSWER_BODY_FIELDS):
        raise ValueError("stored answer has no substantive response")
    if set(value) - set(ANSWER_FIELDS):
        raise ValueError("stored answer has unknown fields")
    return cleaned
