"""MVP-JD-CORE HTTP request schemas (ADR-MVP-001).

Public request models for the minimal Jobs / JobRevisions / manual JdAnalysis
slice. Server-assigned fields (ids, version, status, content_hash, origin,
schema_version, taxonomy_version, run_id, sort_order) are never accepted:
``extra="forbid"`` rejects them with 422 validation_error.

The frozen entity-level schemas in ``app/domain/jd/schemas.py`` are reused
unchanged underneath: services translate these HTTP models into
``JobCreate`` / ``RevisionCreate`` / ``AnalysisBundle`` before calling the
existing repositories.
"""

from __future__ import annotations

import unicodedata
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    StrictStr,
    field_validator,
    model_validator,
)

MAX_RAW_JD_LENGTH = 30000
MAX_TECHNOLOGIES = 20
MAX_TECHNOLOGY_LENGTH = 100
MAX_DESCRIPTION_LENGTH = 5000
MAX_REASONING_LENGTH = 2000

CategoryValue = Literal[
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
RequirementTypeValue = Literal["required", "preferred", "unspecified"]
ImportanceValue = Literal["critical", "high", "medium", "low", "unknown"]
SourceValue = Literal["explicit", "inferred"]


def _nonblank(value: str, field: str) -> str:
    if not value.strip():
        raise ValueError(f"{field} must not be blank")
    return value


def validate_raw_jd(value: str) -> str:
    """raw_jd is stored verbatim; only length/blank bounds are checked on the
    stripped view (1..30000 Unicode code points)."""
    stripped = value.strip()
    if not stripped:
        raise ValueError("raw_jd must not be blank")
    if len(stripped) > MAX_RAW_JD_LENGTH:
        raise ValueError(f"raw_jd exceeds {MAX_RAW_JD_LENGTH} characters")
    return value


def derive_capability_key(name: str) -> str:
    """Controlled capability_key derivation from the user-visible name.

    NFKC -> casefold -> runs of non-alphanumeric (Unicode ``isalnum``) folded
    to "_" -> strip leading/trailing "_" -> truncate to 150. Never renames
    the user-visible requirement name. Empty results are rejected later by
    the frozen capability_key validator (422 validation_error).
    """
    folded = unicodedata.normalize("NFKC", name).casefold()
    out: list[str] = []
    pending_sep = False
    for ch in folded:
        if ch.isalnum():
            if pending_sep and out:
                out.append("_")
            pending_sep = False
            out.append(ch)
        else:
            pending_sep = True
    key = "".join(out).strip("_")
    return key[:150].strip("_")


class _JdHttpModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class JobMetadataIn(_JdHttpModel):
    title: Annotated[StrictStr, Field(max_length=200)] | None = None
    company: Annotated[StrictStr, Field(max_length=200)] | None = None
    source_url: StrictStr | None = None

    @field_validator("title", "company")
    @classmethod
    def _nonblank_metadata(cls, value: str | None) -> str | None:
        if value is not None:
            _nonblank(value, "metadata")
        return value

    @field_validator("source_url")
    @classmethod
    def _nonblank_source_url(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("source_url must not be blank")
        return value


class JobCreateRequest(_JdHttpModel):
    title: Annotated[StrictStr, Field(min_length=1, max_length=200)]
    company: Annotated[StrictStr, Field(max_length=200)] | None = None
    source_url: StrictStr | None = None
    raw_jd: StrictStr | None = None

    @field_validator("title")
    @classmethod
    def _title_nonblank(cls, value: str) -> str:
        return _nonblank(value, "title")

    @field_validator("company")
    @classmethod
    def _company_nonblank(cls, value: str | None) -> str | None:
        if value is not None:
            _nonblank(value, "company")
        return value

    @field_validator("source_url")
    @classmethod
    def _source_url_nonblank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("source_url must not be blank")
        return value

    @field_validator("raw_jd")
    @classmethod
    def _raw_jd_valid(cls, value: str | None) -> str | None:
        if value is not None:
            validate_raw_jd(value)
        return value


class RevisionCreateRequest(_JdHttpModel):
    raw_jd: Annotated[StrictStr, Field(min_length=1)]
    metadata: JobMetadataIn | None = None

    @field_validator("raw_jd")
    @classmethod
    def _raw_jd_valid(cls, value: str) -> str:
        return validate_raw_jd(value)


class EvidenceInRequest(_JdHttpModel):
    segment_id: Annotated[StrictStr, Field(min_length=1, max_length=30)] = "manual"
    source_quote: Annotated[StrictStr, Field(min_length=1)]
    start_offset: Annotated[StrictInt, Field(ge=0)] | None = None
    end_offset: StrictInt | None = None

    @field_validator("source_quote")
    @classmethod
    def _quote_nonblank(cls, value: str) -> str:
        return _nonblank(value, "source_quote")

    @model_validator(mode="after")
    def _offsets_paired(self) -> EvidenceInRequest:
        if (self.start_offset is None) != (self.end_offset is None):
            raise ValueError("start_offset and end_offset must be provided together")
        return self


class RequirementInRequest(_JdHttpModel):
    name: Annotated[StrictStr, Field(min_length=1, max_length=200)]
    capability_key: Annotated[StrictStr, Field(min_length=1, max_length=150)] | None = None
    category: CategoryValue = "other"
    description: Annotated[StrictStr, Field(max_length=MAX_DESCRIPTION_LENGTH)] = ""
    technologies: Annotated[
        list[Annotated[StrictStr, Field(min_length=1, max_length=MAX_TECHNOLOGY_LENGTH)]],
        Field(default_factory=list, max_length=MAX_TECHNOLOGIES),
    ]
    requirement_type: RequirementTypeValue = "unspecified"
    requirement_type_source: SourceValue | None = None
    importance: ImportanceValue = "unknown"
    source_type: SourceValue = "explicit"
    reasoning_summary: Annotated[StrictStr, Field(max_length=MAX_REASONING_LENGTH)] | None = None
    evidence: list[EvidenceInRequest] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def _name_nonblank(cls, value: str) -> str:
        return _nonblank(value, "name")

    @field_validator("capability_key")
    @classmethod
    def _key_nonblank(cls, value: str | None) -> str | None:
        if value is not None:
            _nonblank(value, "capability_key")
        return value

    @field_validator("technologies")
    @classmethod
    def _normalize_technologies(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        seen: set[str] = set()
        for raw in value:
            item = raw.strip()
            if not item:
                raise ValueError("technologies must not contain blank values")
            if item not in seen:
                seen.add(item)
                cleaned.append(item)
        return cleaned


class JdAnalysisCreateRequest(_JdHttpModel):
    requirements: Annotated[list[RequirementInRequest], Field(min_length=1, max_length=100)]
    summary: dict[str, Any] | None = None
    unknowns: list[Any] = Field(default_factory=list, max_length=50)
