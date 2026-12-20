"""M3 public request schemas (D05 §3.4 / D03 §4.1, §9.1)."""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, ConfigDict


class GapAnalysisCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    career_profile_revision_id: UUID
    jd_analysis_id: UUID


class GapConfirm(BaseModel):
    model_config = ConfigDict(extra="forbid")
