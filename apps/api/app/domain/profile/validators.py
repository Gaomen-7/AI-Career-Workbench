"""M1 cross-row validators (D05 §3.3.3, §7.2 M1-05; D01 §12).

Raises ProfileValidationError(code) or DateValidationError(code); the service
maps them to P3 AppError responses. No DB, no catalog state.
"""

from __future__ import annotations

from app.domain.profile.date_rules import (
    validate_record_dates,
    validate_target_date,
)
from app.domain.profile.schemas import EvidenceIn, ProfileSkillIn, RevisionCreate


class ProfileValidationError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def validate_evidence_target(evidence: EvidenceIn, edu_refs: set[str], work_refs: set[str]) -> None:
    kind = evidence.evidence_kind
    edu = evidence.education_record_ref
    work = evidence.work_experience_record_ref
    eng = evidence.engineering_evidence_id
    contrib = evidence.project_contribution_id
    source = evidence.source_reference
    if kind == "self_declaration":
        if not (evidence.note is not None and evidence.note.strip()):
            raise ProfileValidationError("validation_error")
        if any(v is not None for v in (edu, work, eng, contrib, source)):
            raise ProfileValidationError("validation_error")
    elif kind == "education_record":
        if edu is None or edu not in edu_refs:
            raise ProfileValidationError("cross_revision_reference")
        if any(v is not None for v in (work, eng, contrib, source)):
            raise ProfileValidationError("validation_error")
    elif kind == "work_experience_record":
        if work is None or work not in work_refs:
            raise ProfileValidationError("cross_revision_reference")
        if any(v is not None for v in (edu, eng, contrib, source)):
            raise ProfileValidationError("validation_error")
    elif kind == "external_material":
        if source is None or not source.strip():
            raise ProfileValidationError("validation_error")
        if any(v is not None for v in (edu, work, eng, contrib)):
            raise ProfileValidationError("validation_error")
    elif kind == "engineering_evidence":
        if eng is None:
            raise ProfileValidationError("validation_error")
        if any(v is not None for v in (edu, work, contrib, source)):
            raise ProfileValidationError("validation_error")
    elif kind == "project_contribution":
        if contrib is None:
            raise ProfileValidationError("validation_error")
        if any(v is not None for v in (edu, work, eng, source)):
            raise ProfileValidationError("validation_error")
    else:  # pragma: no cover - Literal guards this
        raise ProfileValidationError("validation_error")


def validate_profile_skill(skill: ProfileSkillIn, edu_refs: set[str], work_refs: set[str]) -> None:
    for evidence in skill.evidence:
        validate_evidence_target(evidence, edu_refs, work_refs)


def validate_revision_payload(payload: RevisionCreate) -> None:
    """D05 M1-05 L0/L4 checks in order: client refs, dates, skill duplicates,
    evidence target mutex/refs. Skill catalog existence is checked later
    under FOR SHARE by the service."""
    edu_refs = {item.client_ref for item in payload.education_records}
    work_refs = {item.client_ref for item in payload.work_experience_records}
    for edu_item in payload.education_records:
        validate_record_dates(
            start_date=edu_item.start_date,
            start_date_precision=edu_item.start_date_precision,
            end_date=edu_item.end_date,
            end_date_precision=edu_item.end_date_precision,
            is_current=edu_item.is_current,
        )
    for work_item in payload.work_experience_records:
        validate_record_dates(
            start_date=work_item.start_date,
            start_date_precision=work_item.start_date_precision,
            end_date=work_item.end_date,
            end_date_precision=work_item.end_date_precision,
            is_current=work_item.is_current,
        )
    for goal_item in payload.career_goals:
        validate_target_date(goal_item.target_date, goal_item.target_date_precision)
    seen_skill_ids = set()
    for skill in payload.profile_skills:
        if skill.skill_id in seen_skill_ids:
            raise ProfileValidationError("duplicate_skill_declaration")
        seen_skill_ids.add(skill.skill_id)
        validate_profile_skill(skill, edu_refs, work_refs)
