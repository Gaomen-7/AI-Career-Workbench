"""M1 revision content fingerprint object (D05 §5.2, schema m1.revision.v1).

Pure explicit projection: no ORM column order, no time/UUID implicit str().
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from app.core.canonical import SerializationError, sha256_hex

M1_FINGERPRINT_SCHEMA_VERSION = "1.0"


def _uuid_text(value: object) -> str:
    if not isinstance(value, uuid.UUID):
        raise SerializationError("UUID instance required in M1 fingerprint projection")
    return str(value).lower()


def _opt_uuid(value: object) -> str | None:
    if value is None:
        return None
    return _uuid_text(value)


def _opt_date(value: object) -> str | None:
    if value is None:
        return None
    if type(value) is not date:
        raise SerializationError("business date instance required in M1 fingerprint projection")
    return value.isoformat()


def _opt_text(value: object) -> str | None:
    if value is None:
        return None
    if type(value) is not str:
        raise SerializationError("str required in M1 fingerprint projection")
    return value


def _education(row: Any) -> dict[str, object]:
    return {
        "id": _uuid_text(row.id),
        "institution": row.institution,
        "degree": _opt_text(row.degree),
        "field_of_study": _opt_text(row.field_of_study),
        "start_date": _opt_date(row.start_date),
        "start_date_precision": _opt_text(row.start_date_precision),
        "end_date": _opt_date(row.end_date),
        "end_date_precision": _opt_text(row.end_date_precision),
        "is_current": row.is_current,
        "description": _opt_text(row.description),
        "highlights_json": row.highlights_json,
        "sort_order": row.sort_order,
    }


def _work(row: Any) -> dict[str, object]:
    return {
        "id": _uuid_text(row.id),
        "organization": row.organization,
        "role_title": row.role_title,
        "employment_type": _opt_text(row.employment_type),
        "start_date": _opt_date(row.start_date),
        "start_date_precision": _opt_text(row.start_date_precision),
        "end_date": _opt_date(row.end_date),
        "end_date_precision": _opt_text(row.end_date_precision),
        "is_current": row.is_current,
        "description": _opt_text(row.description),
        "highlights_json": row.highlights_json,
        "sort_order": row.sort_order,
    }


def _goal(row: Any) -> dict[str, object]:
    return {
        "id": _uuid_text(row.id),
        "title": row.title,
        "target_role": _opt_text(row.target_role),
        "target_industry": _opt_text(row.target_industry),
        "description": _opt_text(row.description),
        "target_date": _opt_date(row.target_date),
        "target_date_precision": _opt_text(row.target_date_precision),
        "target_job_id": _opt_uuid(row.target_job_id),
        "sort_order": row.sort_order,
    }


def _profile_skill(row: Any) -> dict[str, object]:
    return {
        "id": _uuid_text(row.id),
        "skill_id": _uuid_text(row.skill_id),
        "self_assessed_theory_level": row.self_assessed_theory_level,
        "self_assessed_practice_level": row.self_assessed_practice_level,
        "declaration_note": _opt_text(row.declaration_note),
    }


def _assessment(row: Any) -> dict[str, object]:
    return {
        "id": _uuid_text(row.id),
        "profile_skill_id": _uuid_text(row.profile_skill_id),
        "assessment_origin": row.assessment_origin,
        "rule_version": _opt_text(row.rule_version),
        "assessed_theory_level": row.assessed_theory_level,
        "assessed_practice_level": row.assessed_practice_level,
        "summary": _opt_text(row.summary),
    }


def _evidence(row: Any) -> dict[str, object]:
    return {
        "id": _uuid_text(row.id),
        "profile_skill_id": _uuid_text(row.profile_skill_id),
        "assessment_id": _opt_uuid(row.assessment_id),
        "evidence_kind": row.evidence_kind,
        "education_record_id": _opt_uuid(row.education_record_id),
        "work_experience_record_id": _opt_uuid(row.work_experience_record_id),
        "engineering_evidence_id": _opt_uuid(row.engineering_evidence_id),
        "project_contribution_id": _opt_uuid(row.project_contribution_id),
        "source_reference": _opt_text(row.source_reference),
        "note": _opt_text(row.note),
        "support_role": row.support_role,
    }


def build_m1_fingerprint_object(
    *,
    profile_id: uuid.UUID,
    version: int,
    parent_revision_id: uuid.UUID | None,
    headline: str | None,
    summary: str | None,
    education_records: list[Any],
    work_experience_records: list[Any],
    career_goals: list[Any],
    profile_skills: list[Any],
    skill_assessments: list[Any],
    career_skill_evidence: list[Any],
) -> dict[str, object]:
    """Explicit m1.revision.v1 projection; arrays sorted per D05 §5.2."""
    return {
        "schema_version": M1_FINGERPRINT_SCHEMA_VERSION,
        "profile_id": _uuid_text(profile_id),
        "version": version,
        "parent_revision_id": _opt_uuid(parent_revision_id),
        "headline": _opt_text(headline),
        "summary": _opt_text(summary),
        "education_records": [
            _education(row)
            for row in sorted(education_records, key=lambda r: (r.sort_order, _uuid_text(r.id)))
        ],
        "work_experience_records": [
            _work(row)
            for row in sorted(
                work_experience_records, key=lambda r: (r.sort_order, _uuid_text(r.id))
            )
        ],
        "career_goals": [
            _goal(row)
            for row in sorted(career_goals, key=lambda r: (r.sort_order, _uuid_text(r.id)))
        ],
        "profile_skills": [
            _profile_skill(row)
            for row in sorted(profile_skills, key=lambda r: _uuid_text(r.skill_id))
        ],
        "skill_assessments": [
            _assessment(row)
            for row in sorted(
                skill_assessments,
                key=lambda r: (
                    _uuid_text(r.profile_skill_id),
                    r.assessment_origin,
                    _uuid_text(r.id),
                ),
            )
        ],
        "career_skill_evidence": [
            _evidence(row)
            for row in sorted(
                career_skill_evidence,
                key=lambda r: (
                    _uuid_text(r.profile_skill_id),
                    _opt_uuid(r.assessment_id) or "",
                    r.evidence_kind,
                    _uuid_text(r.id),
                ),
            )
        ],
    }


def m1_content_fingerprint(**kwargs: Any) -> str:
    return sha256_hex(build_m1_fingerprint_object(**kwargs))
