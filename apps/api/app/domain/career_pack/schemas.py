"""MVP Career Pack public request schemas."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.domain.career_pack.enums import MAX_BLOCK_CONTENT_LENGTH

BLOCK_ID_PATTERN = r"^(rf|kw|ip|pl)-[0-9]{3}$"


class CareerPackCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gap_analysis_id: UUID


class BlockEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    block_id: str = Field(min_length=6, max_length=6, pattern=BLOCK_ID_PATTERN)
    content: str = Field(max_length=MAX_BLOCK_CONTENT_LENGTH)

    @field_validator("content")
    @classmethod
    def _content_nonblank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("content must not be blank")
        return value


class CareerPackUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_updated_at: datetime
    edits: list[BlockEdit] = Field(min_length=1, max_length=200)

    @field_validator("expected_updated_at")
    @classmethod
    def _expected_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("expected_updated_at must include timezone")
        return value.astimezone(UTC)

    @model_validator(mode="after")
    def _unique_block_ids(self) -> CareerPackUpdate:
        ids = [edit.block_id for edit in self.edits]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate block_id in edits")
        return self


class CareerPackConfirm(BaseModel):
    model_config = ConfigDict(extra="forbid")
