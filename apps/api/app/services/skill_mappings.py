"""M2 skill mapping services (D02-R1.4 / D05 §3.5, §5.3, §6.5).

Deterministic rule mapping over a frozen active-catalog snapshot, strict
9-step advisory-lock/idempotency transaction order, review state machine
with R21 partial selection history, snapshot freshness checks and content
fingerprint recomputation.
"""

from __future__ import annotations

import copy
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.domain.jd.entities import Requirement
from app.domain.skills.entities import (
    JdRequirementSkillMapping,
    JdSkillMappingSet,
)
from app.domain.skills.enums import RULE_TUPLES
from app.domain.skills.fingerprints import (
    build_catalog_snapshot,
    catalog_snapshot_hash,
    content_fingerprint,
    input_fingerprint,
)
from app.domain.skills.normalization import TAXONOMY_VERSION, normalize_text
from app.domain.skills.rules import (
    CATALOG_SNAPSHOT_SCHEMA_VERSION,
    MAPPING_RULE_VERSION,
    MATCH_BASIS_SCHEMA_VERSION,
    RuleRow,
    SnapshotSkill,
    candidate_object_valid,
    has_integrity_anomaly,
    map_requirement,
    snapshot_skills_from_object,
)
from app.domain.skills.schemas import MappingConfirm, MappingReview
from app.repositories import skill_catalog as catalog_repo
from app.repositories import skill_mappings as repo
from app.services import p3_idempotency as idem

_MESSAGES = {
    "analysis_not_found": "Job analysis not found",
    "analysis_not_confirmed": "Job analysis is not confirmed",
    "analysis_superseded": "Job analysis was superseded",
    "skill_mapping_set_not_found": "Skill mapping set not found",
    "mapping_row_not_found": "Skill mapping row not found",
    "skill_not_found": "Skill not found",
    "skill_deprecated": "Skill is deprecated",
    "seed_skill_immutable": "Seed skills are read-only through public endpoints",
    "invalid_state_transition": "Current state does not allow this operation",
    "version_conflict": "Data was updated by another operation",
    "catalog_snapshot_stale": "Skill catalog changed; regenerate the mapping",
    "catalog_integrity_anomaly": "Skill catalog integrity anomaly detected",
    "mapping_review_incomplete": "Skill mapping still has rows needing review",
    "mapping_integrity_error": "Skill mapping integrity check failed",
    "idempotency_conflict": "Idempotency-Key was already used with a different request",
    "validation_error": "Request validation failed",
    "internal_error": "Internal server error",
}

_REQUEST_TOKEN = object()


def _err(code: str, status: int, details: dict[str, Any] | None = None) -> AppError:
    return AppError(code, _MESSAGES.get(code, "Request failed"), status, details=details)


def _now() -> datetime:
    return datetime.now(UTC)


def _ts(value: datetime) -> str:
    return value.astimezone(UTC).isoformat()


def _next_updated_at(old: datetime) -> datetime:
    return max(_now(), old + timedelta(microseconds=1))


def _lookup_replay(
    session: Session, *, operation: str, idempotency_key: str, request_hash_value: str
) -> tuple[int, dict[str, Any]] | None:
    existing = idem.lookup(session, operation=operation, idempotency_key=idempotency_key)
    if existing is None:
        return None
    return idem.replay(existing, request_hash_value=request_hash_value)


def _snapshot_by_id(snapshot_json: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(item["id"]): item for item in snapshot_json.get("skills", [])}


def _requirement_projection(requirement: Requirement) -> dict[str, Any]:
    return {
        "id": str(requirement.id),
        "capability_key": requirement.capability_key,
        "name": requirement.name,
        "category": requirement.category,
        "description": requirement.description,
        "technologies": list(requirement.technologies),
        "requirement_type": requirement.requirement_type,
        "requirement_type_source": requirement.requirement_type_source,
        "importance": requirement.importance,
        "source_type": requirement.source_type,
        "reasoning_summary": requirement.reasoning_summary,
        "sort_order": requirement.sort_order,
    }


def _rows_fp_input(rows: list[JdRequirementSkillMapping]) -> list[dict[str, Any]]:
    return [
        {
            "requirement_id": row.requirement_id,
            "skill_id": row.skill_id,
            "mapping_status": row.mapping_status,
            "match_method": row.match_method,
            "confidence": row.confidence,
            "review_status": row.review_status,
            "taxonomy_version": row.taxonomy_version,
            "mapping_rule_version": row.mapping_rule_version,
            "candidates_json": row.candidates_json,
            "match_basis_json": row.match_basis_json,
            "review_note": row.review_note,
        }
        for row in rows
    ]


def _compute_fingerprint(
    mapping_set: JdSkillMappingSet,
    rows: list[JdRequirementSkillMapping],
    version: int | None = None,
) -> str:
    return content_fingerprint(
        analysis_id=mapping_set.analysis_id,
        job_revision_id=mapping_set.job_revision_id,
        version=mapping_set.version if version is None else version,
        mapping_rule_version=mapping_set.mapping_rule_version,
        taxonomy_version=mapping_set.taxonomy_version,
        catalog_snapshot_hash_value=mapping_set.catalog_snapshot_hash,
        input_fingerprint_value=mapping_set.input_fingerprint,
        requirement_count=mapping_set.requirement_count,
        rows=_rows_fp_input(rows),
    )


def _compute_summary(
    rows: list[JdRequirementSkillMapping],
    requirements: list[Requirement],
    snapshot_by_id: dict[str, dict[str, Any]],
    *,
    include_needs_review: bool,
) -> dict[str, Any]:
    matched_count = 0
    rejected_count = 0
    ambiguous_count = 0
    unmapped_count = 0
    unresolved_ids: list[str] = []
    needs_review_reqs = 0
    mapped_effective_rows = 0
    mapped_rejected_rows = 0
    ambiguous_rows = 0
    rejected_rows = 0
    unmapped_rows = 0
    needs_review_rows = 0

    for row in rows:
        if row.review_status == "rejected":
            rejected_rows += 1
        if row.mapping_status == "ambiguous":
            ambiguous_rows += 1
        if row.mapping_status == "unmapped":
            unmapped_rows += 1
        if row.review_status == "needs_review":
            needs_review_rows += 1
        if row.mapping_status == "mapped" and row.review_status == "rejected":
            mapped_rejected_rows += 1
        if (
            row.mapping_status == "mapped"
            and row.review_status in ("not_required", "approved")
            and row.skill_id is not None
            and str(row.skill_id) in snapshot_by_id
        ):
            mapped_effective_rows += 1

    for requirement in requirements:
        req_rows = [row for row in rows if row.requirement_id == requirement.id]
        if any(row.review_status == "needs_review" for row in req_rows):
            needs_review_reqs += 1
        effective = [
            row
            for row in req_rows
            if row.mapping_status == "mapped"
            and row.review_status in ("not_required", "approved")
            and row.skill_id is not None
            and str(row.skill_id) in snapshot_by_id
        ]
        has_mapped_rejected = any(
            row.mapping_status == "mapped" and row.review_status == "rejected" for row in req_rows
        )
        has_ambiguous = any(row.mapping_status == "ambiguous" for row in req_rows)
        has_unmapped = any(row.mapping_status == "unmapped" for row in req_rows)
        if effective:
            matched_count += 1
        elif has_mapped_rejected:
            rejected_count += 1
            unresolved_ids.append(str(requirement.id))
        elif has_ambiguous:
            ambiguous_count += 1
            unresolved_ids.append(str(requirement.id))
        elif has_unmapped:
            unmapped_count += 1
            unresolved_ids.append(str(requirement.id))
        else:
            # Draft-only defensive fallback (e.g. mapped/needs_review medium or
            # malformed coverage): classify as unresolved, never matched.
            ambiguous_count += 1
            unresolved_ids.append(str(requirement.id))

    summary: dict[str, Any] = {
        "matched_count": matched_count,
        "unresolved_count": len(unresolved_ids),
        "rejected_count": rejected_count,
        "ambiguous_count": ambiguous_count,
        "unmapped_count": unmapped_count,
        "unresolved_requirement_ids": unresolved_ids,
        "row_counts": {
            "mapped_effective": mapped_effective_rows,
            "mapped_rejected": mapped_rejected_rows,
            "ambiguous_rows": ambiguous_rows,
            "rejected_rows": rejected_rows,
            "unmapped_rows": unmapped_rows,
            "needs_review_rows": needs_review_rows,
        },
    }
    if include_needs_review:
        summary["needs_review_requirement_count"] = needs_review_reqs
    return summary


def _summary_for(
    mapping_set: JdSkillMappingSet,
    rows: list[JdRequirementSkillMapping],
    requirements: list[Requirement],
) -> dict[str, Any]:
    snapshot = _snapshot_by_id(mapping_set.catalog_snapshot_json)
    return _compute_summary(
        rows,
        requirements,
        snapshot,
        include_needs_review=mapping_set.status == "draft",
    )


def _mapping_set_dto(
    mapping_set: JdSkillMappingSet,
    rows: list[JdRequirementSkillMapping],
    requirements: list[Requirement],
) -> dict[str, Any]:
    return {
        "id": str(mapping_set.id),
        "analysis_id": str(mapping_set.analysis_id),
        "job_revision_id": str(mapping_set.job_revision_id),
        "version": mapping_set.version,
        "status": mapping_set.status,
        "mapping_rule_version": mapping_set.mapping_rule_version,
        "taxonomy_version": mapping_set.taxonomy_version,
        "catalog_snapshot_hash": mapping_set.catalog_snapshot_hash,
        "input_fingerprint": mapping_set.input_fingerprint,
        "content_fingerprint": mapping_set.content_fingerprint,
        "requirement_count": mapping_set.requirement_count,
        "summary": _summary_for(mapping_set, rows, requirements),
        "created_at": _ts(mapping_set.created_at),
        "updated_at": _ts(mapping_set.updated_at),
        "confirmed_at": _ts(mapping_set.confirmed_at) if mapping_set.confirmed_at else None,
    }


def _row_dto(
    row: JdRequirementSkillMapping,
    *,
    requirement_name: str,
    skill_key_by_id: dict[str, str],
) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "requirement_id": str(row.requirement_id),
        "requirement_name": requirement_name,
        "skill_id": str(row.skill_id) if row.skill_id is not None else None,
        "skill_key": skill_key_by_id.get(str(row.skill_id)) if row.skill_id is not None else None,
        "mapping_status": row.mapping_status,
        "match_method": row.match_method,
        "confidence": row.confidence,
        "review_status": row.review_status,
        "taxonomy_version": row.taxonomy_version,
        "mapping_rule_version": row.mapping_rule_version,
        "candidates": row.candidates_json,
        "match_basis": row.match_basis_json,
        "review_note": row.review_note,
        "reviewed_at": _ts(row.reviewed_at) if row.reviewed_at else None,
        "created_at": _ts(row.created_at),
        "updated_at": _ts(row.updated_at),
    }


def _skill_key_map(
    session: Session, snapshot: dict[str, Any], rows: list[JdRequirementSkillMapping]
) -> dict[str, str]:
    mapping = {str(item["id"]): str(item["skill_key"]) for item in snapshot.get("skills", [])}
    missing = {
        str(row.skill_id)
        for row in rows
        if row.skill_id is not None and str(row.skill_id) not in mapping
    }
    if missing:
        catalog = catalog_repo.skills_by_ids(session, [uuid.UUID(x) for x in missing])
        for skill_id, skill in catalog.items():
            mapping[str(skill_id)] = skill.skill_key
    return mapping


def _anomaly_scan(
    rows: list[JdRequirementSkillMapping],
) -> tuple[list[str], int]:
    anomaly_rows = [row for row in rows if has_integrity_anomaly(row.match_basis_json)]
    requirement_ids: list[str] = []
    for row in anomaly_rows:
        value = str(row.requirement_id)
        if value not in requirement_ids:
            requirement_ids.append(value)
    return requirement_ids, len(anomaly_rows)


def _validate_candidate_list(candidates: object) -> bool:
    if not isinstance(candidates, list):
        return False
    return all(candidate_object_valid(candidate) for candidate in candidates)


def _validate_basis(basis: object, row: JdRequirementSkillMapping) -> bool:
    if not isinstance(basis, dict):
        return False
    if basis.get("schema_version") != MATCH_BASIS_SCHEMA_VERSION:
        return False
    rule_id = basis.get("rule_id")
    if rule_id == "R1":
        if set(basis) != {"schema_version", "rule_id", "result", "input", "matched"}:
            return False
        return basis.get("result") == "unique"
    if rule_id in ("R2", "R3"):
        keys = {"schema_version", "rule_id", "result", "input", "matches"}
        if basis.get("integrity_anomaly") is True:
            keys.add("integrity_anomaly")
        if set(basis) != keys:
            return False
        result = basis.get("result")
        if result == "unique":
            return (
                basis.get("integrity_anomaly") is None
                and isinstance(basis.get("matches"), list)
                and len(basis["matches"]) == 1
            )
        if result == "multiple":
            return (
                basis.get("integrity_anomaly") is True
                and isinstance(basis.get("matches"), list)
                and len(basis["matches"]) > 1
            )
        return False
    if rule_id == "R4":
        if set(basis) != {"schema_version", "rule_id", "result", "input", "matches"}:
            return False
        return basis.get("result") == "candidate" and isinstance(basis.get("matches"), list)
    if rule_id == "R5":
        if set(basis) != {"schema_version", "rule_id", "reason"}:
            return False
        return basis.get("reason") == "no_active_candidate"
    if rule_id == "MANUAL":
        if set(basis) != {"schema_version", "rule_id", "action", "original", "selected"}:
            return False
        if basis.get("action") != "select":
            return False
        original = basis.get("original")
        selected = basis.get("selected")
        if not isinstance(original, dict) or not isinstance(selected, dict):
            return False
        if set(original) != {
            "mapping_status",
            "match_method",
            "confidence",
            "rule_id",
            "candidates_snapshot",
        }:
            return False
        if not _validate_candidate_list(original.get("candidates_snapshot")):
            return False
        if set(selected) != {"skill_ids", "requirement_id"}:
            return False
        if selected.get("requirement_id") != str(row.requirement_id):
            return False
        skill_ids = selected.get("skill_ids")
        if not isinstance(skill_ids, list) or not skill_ids:
            return False
        if not all(isinstance(value, str) for value in skill_ids):
            return False
        try:
            parsed = [str(uuid.UUID(value)) for value in skill_ids]
        except ValueError:
            return False
        return parsed == sorted(set(parsed)) and parsed == skill_ids
    return False


def _validate_row_shape(
    row: JdRequirementSkillMapping,
    mapping_set: JdSkillMappingSet,
    snapshot_by_id: dict[str, dict[str, Any]],
) -> None:
    tup = (row.mapping_status, row.match_method, row.confidence, row.review_status)
    if tup not in RULE_TUPLES:
        raise _err("mapping_integrity_error", 422)
    if row.taxonomy_version != mapping_set.taxonomy_version or (
        row.mapping_rule_version != mapping_set.mapping_rule_version
    ):
        raise _err("mapping_integrity_error", 422)
    if row.review_note is not None and (
        not isinstance(row.review_note, str) or len(row.review_note) > 500
    ):
        raise _err("mapping_integrity_error", 422)
    if not _validate_candidate_list(row.candidates_json):
        raise _err("mapping_integrity_error", 422)
    if not _validate_basis(row.match_basis_json, row):
        raise _err("mapping_integrity_error", 422)
    if row.mapping_status == "ambiguous":
        if not row.candidates_json:
            raise _err("mapping_integrity_error", 422)
    elif row.candidates_json:
        raise _err("mapping_integrity_error", 422)
    if row.mapping_status == "mapped":
        if row.skill_id is None:
            raise _err("mapping_integrity_error", 422)
        skill = snapshot_by_id.get(str(row.skill_id))
        if skill is None or skill.get("status") != "active":
            raise _err("mapping_integrity_error", 422)
    else:
        if row.skill_id is not None:
            raise _err("mapping_integrity_error", 422)


def _validate_catalog_snapshot(snapshot: object, mapping_set: JdSkillMappingSet) -> dict[str, Any]:
    if not isinstance(snapshot, dict):
        raise _err("mapping_integrity_error", 422)
    if set(snapshot) != {"schema_version", "taxonomy_version", "skills"}:
        raise _err("mapping_integrity_error", 422)
    if snapshot.get("schema_version") != CATALOG_SNAPSHOT_SCHEMA_VERSION:
        raise _err("mapping_integrity_error", 422)
    if snapshot.get("taxonomy_version") != mapping_set.taxonomy_version:
        raise _err("mapping_integrity_error", 422)
    skills = snapshot.get("skills")
    if not isinstance(skills, list):
        raise _err("mapping_integrity_error", 422)
    required = {
        "id",
        "skill_key",
        "name",
        "aliases",
        "aliases_normalized",
        "category",
        "origin",
        "taxonomy_version",
        "status",
    }
    previous: tuple[str, str] | None = None
    seen_ids: set[str] = set()
    seen_tokens: set[str] = set()
    for item in skills:
        if not isinstance(item, dict) or set(item) != required:
            raise _err("mapping_integrity_error", 422)
        try:
            skill_uuid = str(uuid.UUID(str(item["id"])))
        except ValueError as exc:
            raise _err("mapping_integrity_error", 422) from exc
        if item["id"] != skill_uuid or skill_uuid in seen_ids:
            raise _err("mapping_integrity_error", 422)
        seen_ids.add(skill_uuid)
        if item["status"] != "active":
            raise _err("mapping_integrity_error", 422)
        if item["taxonomy_version"] != mapping_set.taxonomy_version:
            raise _err("mapping_integrity_error", 422)
        if item["origin"] not in ("seed", "user_created"):
            raise _err("mapping_integrity_error", 422)
        if not isinstance(item["aliases"], list) or not isinstance(
            item["aliases_normalized"], list
        ):
            raise _err("mapping_integrity_error", 422)
        key = (str(item["skill_key"]), skill_uuid)
        if previous is not None and key < previous:
            raise _err("mapping_integrity_error", 422)
        previous = key
        # full token namespace invariant for snapshots
        if not isinstance(item["name"], str) or not isinstance(item["skill_key"], str):
            raise _err("mapping_integrity_error", 422)
        tokens = {item["skill_key"], normalize_text(item["name"])}
        for alias in item["aliases"]:
            if not isinstance(alias, str):
                raise _err("mapping_integrity_error", 422)
            normalized = normalize_text(alias)
            if normalized:
                tokens.add(normalized)
        if tokens & seen_tokens:
            raise _err("mapping_integrity_error", 422)
        seen_tokens.update(tokens)
    if catalog_snapshot_hash(snapshot) != mapping_set.catalog_snapshot_hash:
        raise _err("mapping_integrity_error", 422)
    return snapshot


def _check_coverage_and_integrity(
    mapping_set: JdSkillMappingSet,
    rows: list[JdRequirementSkillMapping],
    requirements: list[Requirement],
) -> dict[str, Any]:
    snapshot = _validate_catalog_snapshot(mapping_set.catalog_snapshot_json, mapping_set)
    snapshot_by_id = _snapshot_by_id(snapshot)
    requirement_ids = [requirement.id for requirement in requirements]
    if mapping_set.requirement_count != len(requirements):
        raise _err("mapping_integrity_error", 422)
    allowed = set(requirement_ids)
    if any(row.requirement_id not in allowed for row in rows):
        raise _err("mapping_integrity_error", 422)
    for row in rows:
        _validate_row_shape(row, mapping_set, snapshot_by_id)
    for requirement_id in requirement_ids:
        req_rows = [row for row in rows if row.requirement_id == requirement_id]
        if not req_rows:
            raise _err("mapping_integrity_error", 422)
        null_rows = [row for row in req_rows if row.skill_id is None]
        if len(null_rows) > 1:
            raise _err("mapping_integrity_error", 422)
        mapped_rows = [row for row in req_rows if row.mapping_status == "mapped"]
        if mapped_rows:
            if any(
                row.mapping_status == "unmapped"
                or (row.mapping_status == "ambiguous" and row.review_status == "needs_review")
                for row in req_rows
            ):
                raise _err("mapping_integrity_error", 422)
            if sum(1 for row in req_rows if row.mapping_status == "ambiguous") > 1:
                raise _err("mapping_integrity_error", 422)
            if any(row.mapping_status not in ("mapped", "ambiguous") for row in req_rows):
                raise _err("mapping_integrity_error", 422)
        else:
            if len(req_rows) != 1:
                raise _err("mapping_integrity_error", 422)
            only = req_rows[0]
            if only.mapping_status == "unmapped":
                pass
            elif only.mapping_status == "ambiguous":
                pass
            else:
                raise _err("mapping_integrity_error", 422)
    return snapshot_by_id


def _build_manual_basis(
    row: JdRequirementSkillMapping,
    selected_skill_ids: list[str],
) -> dict[str, Any]:
    basis = row.match_basis_json if isinstance(row.match_basis_json, dict) else {}
    original_rule = basis.get("rule_id")
    if original_rule not in ("R3", "R4", "R5"):
        if row.mapping_status == "unmapped":
            original_rule = "R5"
        elif row.mapping_status == "ambiguous":
            original_rule = "R4"
        else:
            original_rule = "R3"
    return {
        "schema_version": MATCH_BASIS_SCHEMA_VERSION,
        "rule_id": "MANUAL",
        "action": "select",
        "original": {
            "mapping_status": row.mapping_status,
            "match_method": row.match_method,
            "confidence": row.confidence,
            "rule_id": original_rule,
            "candidates_snapshot": copy.deepcopy(list(row.candidates_json)),
        },
        "selected": {
            "skill_ids": list(selected_skill_ids),
            "requirement_id": str(row.requirement_id),
        },
    }


def _requirements(session: Session, analysis_id: uuid.UUID) -> list[Requirement]:
    return repo.requirements_for_analysis(session, analysis_id)


def generate_mapping(
    session: Session,
    *,
    analysis_id: uuid.UUID,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = f"skill_mappings.generate:{analysis_id}"
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    catalog_repo.acquire_catalog_advisory_lock(session)
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    analysis = repo.lock_analysis(session, analysis_id)
    if analysis is None:
        raise _err("analysis_not_found", 404)
    existing_sets = repo.lock_mapping_sets_for_analysis(session, analysis_id)
    repo.lock_rows_for_analysis(session, analysis_id)
    if analysis.status == "draft":
        raise _err("analysis_not_confirmed", 409)
    if analysis.status == "superseded":
        raise _err("analysis_superseded", 409)
    if analysis.status != "confirmed":
        raise _err("analysis_not_confirmed", 409)
    job_revision = repo.get_job_revision(session, analysis.job_revision_id)
    if job_revision is None:
        raise _err("mapping_integrity_error", 422)
    requirements = _requirements(session, analysis_id)
    active_skills = repo.active_skills_ordered(session)
    snapshot = build_catalog_snapshot(active_skills)
    snapshot_hash = catalog_snapshot_hash(snapshot)
    snapshot_skills: list[SnapshotSkill] = snapshot_skills_from_object(snapshot)
    input_fp = input_fingerprint(
        analysis_id=analysis.id,
        job_revision_id=job_revision.id,
        job_revision_version=job_revision.version,
        job_revision_content_hash=str(job_revision.content_hash),
        analysis_version=analysis.version,
        analysis_schema_version=analysis.schema_version,
        analysis_taxonomy_version=analysis.taxonomy_version,
        requirements=[_requirement_projection(requirement) for requirement in requirements],
        catalog_snapshot_hash_value=snapshot_hash,
        skill_taxonomy_version=TAXONOMY_VERSION,
        mapping_rule_version=MAPPING_RULE_VERSION,
    )
    from app.domain.skills.rules import RequirementInput

    rule_rows: list[tuple[Requirement, RuleRow]] = []
    for requirement in requirements:
        result = map_requirement(
            RequirementInput(
                requirement_id=str(requirement.id),
                capability_key=requirement.capability_key,
                name=requirement.name,
                technologies=tuple(str(t) for t in requirement.technologies),
            ),
            snapshot_skills,
        )
        rule_rows.append((requirement, result))
    version = max((item.version for item in existing_sets), default=0) + 1
    now = _now()
    mapping_set_id = uuid.uuid4()
    tmp_rows = [
        {
            "requirement_id": requirement.id,
            "skill_id": uuid.UUID(result.skill_id) if result.skill_id else None,
            "mapping_status": result.mapping_status,
            "match_method": result.match_method,
            "confidence": result.confidence,
            "review_status": result.review_status,
            "taxonomy_version": TAXONOMY_VERSION,
            "mapping_rule_version": MAPPING_RULE_VERSION,
            "candidates_json": result.candidates_json,
            "match_basis_json": result.match_basis_json,
            "review_note": None,
        }
        for requirement, result in rule_rows
    ]
    content_fp = content_fingerprint(
        analysis_id=analysis.id,
        job_revision_id=analysis.job_revision_id,
        version=version,
        mapping_rule_version=MAPPING_RULE_VERSION,
        taxonomy_version=TAXONOMY_VERSION,
        catalog_snapshot_hash_value=snapshot_hash,
        input_fingerprint_value=input_fp,
        requirement_count=len(requirements),
        rows=tmp_rows,
    )
    for old_set in existing_sets:
        if old_set.status == "draft":
            old_set.status = "superseded"
            old_set.updated_at = _next_updated_at(old_set.updated_at)
    if existing_sets:
        session.flush()
    mapping_set = JdSkillMappingSet(
        id=mapping_set_id,
        analysis_id=analysis.id,
        job_revision_id=analysis.job_revision_id,
        version=version,
        status="draft",
        mapping_rule_version=MAPPING_RULE_VERSION,
        taxonomy_version=TAXONOMY_VERSION,
        catalog_snapshot_hash=snapshot_hash,
        catalog_snapshot_json=snapshot,
        input_fingerprint=input_fp,
        content_fingerprint=content_fp,
        requirement_count=len(requirements),
        created_at=now,
        updated_at=now,
        confirmed_at=None,
    )
    repo.insert_set(session, mapping_set)
    row_objects = [
        JdRequirementSkillMapping(
            id=uuid.uuid4(),
            mapping_set_id=mapping_set_id,
            requirement_id=row["requirement_id"],
            skill_id=row["skill_id"],
            mapping_status=row["mapping_status"],
            match_method=row["match_method"],
            confidence=row["confidence"],
            review_status=row["review_status"],
            taxonomy_version=row["taxonomy_version"],
            mapping_rule_version=row["mapping_rule_version"],
            candidates_json=row["candidates_json"],
            match_basis_json=row["match_basis_json"],
            review_note=None,
            reviewed_at=None,
            created_at=now,
            updated_at=now,
        )
        for row in tmp_rows
    ]
    repo.insert_rows(session, row_objects)
    persisted_rows = repo.rows_for_set(session, mapping_set.id)
    if _compute_fingerprint(mapping_set, persisted_rows) != mapping_set.content_fingerprint:
        raise _err("mapping_integrity_error", 422)
    response = _mapping_set_dto(mapping_set, persisted_rows, requirements)
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="skill_mapping_set",
        resource_id=mapping_set.id,
        response_status=201,
        response_json=response,
    )
    return 201, response


def list_versions(
    session: Session,
    *,
    analysis_id: uuid.UUID,
    status: str | None,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    analysis = repo.get_analysis(session, analysis_id)
    if analysis is None:
        raise _err("analysis_not_found", 404)
    sets = repo.sets_for_analysis(session, analysis_id)
    if status is not None:
        sets = [item for item in sets if item.status == status]
    sets = sorted(sets, key=lambda item: item.version, reverse=True)
    requirements = _requirements(session, analysis_id)
    page = sets[offset : offset + limit]
    items = []
    for mapping_set in page:
        rows = repo.rows_for_set(session, mapping_set.id)
        items.append(_mapping_set_dto(mapping_set, rows, requirements))
    return {"items": items, "limit": limit, "offset": offset}


def get_set_detail(
    session: Session,
    *,
    set_id: uuid.UUID,
    row_status: str | None,
    review_status: str | None,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    mapping_set = repo.get_set(session, set_id)
    if mapping_set is None:
        raise _err("skill_mapping_set_not_found", 404)
    rows = repo.rows_for_set(session, mapping_set.id)
    requirements = _requirements(session, mapping_set.analysis_id)
    for requirement in requirements:
        _ = requirement
    req_names = {str(item.id): item.name for item in requirements}
    snapshot = mapping_set.catalog_snapshot_json
    skill_key_by_id = _skill_key_map(session, snapshot, rows)
    filtered = rows
    if row_status is not None:
        filtered = [row for row in filtered if row.mapping_status == row_status]
    if review_status is not None:
        filtered = [row for row in filtered if row.review_status == review_status]
    page = filtered[offset : offset + limit]
    base = _mapping_set_dto(mapping_set, rows, requirements)
    base["rows"] = [
        _row_dto(
            row,
            requirement_name=req_names.get(str(row.requirement_id), ""),
            skill_key_by_id=skill_key_by_id,
        )
        for row in page
    ]
    base["limit"] = limit
    base["offset"] = offset
    return base


def _load_rows_for_requirement(
    session: Session, set_id: uuid.UUID, requirement_id: uuid.UUID
) -> list[JdRequirementSkillMapping]:
    all_rows = repo.rows_for_set(session, set_id)
    return [row for row in all_rows if row.requirement_id == requirement_id]


def review_row(
    session: Session,
    *,
    set_id: uuid.UUID,
    row_id: uuid.UUID,
    payload: MappingReview,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = f"skill_mappings.review:{set_id}:{row_id}"
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    catalog_repo.acquire_catalog_advisory_lock(session)
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    probe = repo.get_set(session, set_id)
    if probe is None:
        raise _err("skill_mapping_set_not_found", 404)
    analysis = repo.lock_analysis(session, probe.analysis_id)
    if analysis is None:
        raise _err("skill_mapping_set_not_found", 404)
    sets = repo.lock_mapping_sets_for_analysis(session, probe.analysis_id)
    repo.lock_rows_for_analysis(session, probe.analysis_id)
    mapping_set = next((item for item in sets if item.id == set_id), None)
    if mapping_set is None:
        raise _err("skill_mapping_set_not_found", 404)
    if mapping_set.status != "draft":
        raise _err("invalid_state_transition", 409)
    rows = repo.rows_for_set(session, mapping_set.id)
    anomaly_ids, anomaly_count = _anomaly_scan(rows)
    if anomaly_count > 0:
        raise _err(
            "catalog_integrity_anomaly",
            409,
            details={
                "anomaly_requirement_ids": anomaly_ids,
                "anomaly_row_count": anomaly_count,
            },
        )
    target = next((row for row in rows if row.id == row_id), None)
    if target is None or target.mapping_set_id != mapping_set.id:
        raise _err("mapping_row_not_found", 404)
    if payload.expected_updated_at is not None:
        if payload.expected_updated_at.astimezone(UTC) != mapping_set.updated_at.astimezone(UTC):
            raise _err("version_conflict", 409)
    now = _now()
    note = payload.note
    action = payload.action
    selected_ids: list[uuid.UUID] = []
    if action == "select":
        raw_ids = payload.skill_ids or []
        selected_ids = sorted(set(raw_ids), key=lambda value: str(value))
        catalog_rows = catalog_repo.skills_by_ids(session, selected_ids)
        for skill_uuid in selected_ids:
            skill = catalog_rows.get(skill_uuid)
            if skill is None:
                raise _err("skill_not_found", 404)
            if skill.status != "active":
                raise _err("skill_deprecated", 422)
    if action == "approve":
        if target.review_status != "needs_review" or target.mapping_status != "mapped":
            raise _err("invalid_state_transition", 409)
        target.review_status = "approved"
        target.review_note = note
        target.reviewed_at = now
        target.updated_at = _next_updated_at(target.updated_at)
    elif action == "reject":
        if target.review_status != "needs_review" or target.mapping_status not in (
            "mapped",
            "ambiguous",
        ):
            raise _err("invalid_state_transition", 409)
        target.review_status = "rejected"
        target.review_note = note
        target.reviewed_at = now
        target.updated_at = _next_updated_at(target.updated_at)
    else:
        allowed = target.review_status == "needs_review" or (
            target.mapping_status == "unmapped" and target.review_status == "not_required"
        )
        if not allowed:
            raise _err("invalid_state_transition", 409)
        selected_str = [str(value) for value in selected_ids]
        original_basis = _build_manual_basis(target, selected_str)
        original_candidates = copy.deepcopy(list(target.candidates_json))
        was_ambiguous = target.mapping_status == "ambiguous"
        unselected_candidates: list[dict[str, Any]] = []
        if was_ambiguous:
            for candidate in original_candidates:
                if str(candidate.get("skill_id")) not in selected_str:
                    unselected_candidates.append(copy.deepcopy(candidate))
        original_row_rule_version = target.mapping_rule_version
        original_row_taxonomy_version = target.taxonomy_version
        original_row_requirement_id = target.requirement_id
        original_row_basis = copy.deepcopy(target.match_basis_json)
        # Ensure all selected skills are in current catalog and active, then
        # update the target row to the first selected skill and add the rest.
        target.mapping_status = "mapped"
        target.skill_id = selected_ids[0]
        target.match_method = "manual_selection"
        target.confidence = "high"
        target.review_status = "approved"
        target.candidates_json = []
        target.match_basis_json = original_basis
        target.review_note = note
        target.reviewed_at = now
        target.updated_at = _next_updated_at(target.updated_at)
        session.flush()
        new_rows = []
        for skill_uuid in selected_ids[1:]:
            new_rows.append(
                JdRequirementSkillMapping(
                    id=uuid.uuid4(),
                    mapping_set_id=mapping_set.id,
                    requirement_id=original_row_requirement_id,
                    skill_id=skill_uuid,
                    mapping_status="mapped",
                    match_method="manual_selection",
                    confidence="high",
                    review_status="approved",
                    taxonomy_version=original_row_taxonomy_version,
                    mapping_rule_version=original_row_rule_version,
                    candidates_json=[],
                    match_basis_json=copy.deepcopy(original_basis),
                    review_note=note,
                    reviewed_at=now,
                    created_at=now,
                    updated_at=now,
                )
            )
        if was_ambiguous and unselected_candidates:
            new_rows.append(
                JdRequirementSkillMapping(
                    id=uuid.uuid4(),
                    mapping_set_id=mapping_set.id,
                    requirement_id=original_row_requirement_id,
                    skill_id=None,
                    mapping_status="ambiguous",
                    match_method="technology_candidate",
                    confidence="low",
                    review_status="rejected",
                    taxonomy_version=original_row_taxonomy_version,
                    mapping_rule_version=original_row_rule_version,
                    candidates_json=unselected_candidates,
                    match_basis_json=copy.deepcopy(original_row_basis),
                    review_note=note,
                    reviewed_at=now,
                    created_at=now,
                    updated_at=now,
                )
            )
        repo.insert_rows(session, new_rows)
    session.flush()
    all_rows = repo.rows_for_set(session, mapping_set.id)
    recomputed = _compute_fingerprint(mapping_set, all_rows)
    mapping_set.content_fingerprint = recomputed
    mapping_set.updated_at = _next_updated_at(mapping_set.updated_at)
    session.flush()
    persisted = repo.rows_for_set(session, mapping_set.id)
    if _compute_fingerprint(mapping_set, persisted) != mapping_set.content_fingerprint:
        raise _err("mapping_integrity_error", 422)
    requirements = _requirements(session, mapping_set.analysis_id)
    req_names = {str(item.id): item.name for item in requirements}
    skill_key_by_id = _skill_key_map(session, mapping_set.catalog_snapshot_json, persisted)
    affected_req_id = None
    if action == "select":
        affected_req_id = original_row_requirement_id
    else:
        # target may have been updated; find by id
        target_row = next((row for row in persisted if row.id == row_id), None)
        affected_req_id = target_row.requirement_id if target_row else None
    affected_rows = [
        _row_dto(
            row,
            requirement_name=req_names.get(str(row.requirement_id), ""),
            skill_key_by_id=skill_key_by_id,
        )
        for row in persisted
        if row.requirement_id == affected_req_id
    ]
    summary = _summary_for(mapping_set, persisted, requirements)
    response = {"rows": affected_rows, "summary": summary}
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="skill_mapping_set",
        resource_id=mapping_set.id,
        response_status=200,
        response_json=response,
    )
    return 200, response


def confirm_mapping(
    session: Session,
    *,
    set_id: uuid.UUID,
    payload: MappingConfirm,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = f"skill_mappings.confirm:{set_id}"
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    catalog_repo.acquire_catalog_advisory_lock(session)
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    probe = repo.get_set(session, set_id)
    if probe is None:
        raise _err("skill_mapping_set_not_found", 404)
    analysis = repo.lock_analysis(session, probe.analysis_id)
    if analysis is None:
        raise _err("skill_mapping_set_not_found", 404)
    sets = repo.lock_mapping_sets_for_analysis(session, probe.analysis_id)
    repo.lock_rows_for_analysis(session, probe.analysis_id)
    mapping_set = next((item for item in sets if item.id == set_id), None)
    if mapping_set is None:
        raise _err("skill_mapping_set_not_found", 404)
    if mapping_set.status != "draft":
        raise _err("invalid_state_transition", 409)
    if payload.expected_updated_at is not None:
        if payload.expected_updated_at.astimezone(UTC) != mapping_set.updated_at.astimezone(UTC):
            raise _err("version_conflict", 409)
    rows = repo.rows_for_set(session, mapping_set.id)
    anomaly_ids, anomaly_count = _anomaly_scan(rows)
    if anomaly_count > 0:
        raise _err(
            "catalog_integrity_anomaly",
            409,
            details={
                "anomaly_requirement_ids": anomaly_ids,
                "anomaly_row_count": anomaly_count,
            },
        )
    if any(row.review_status == "needs_review" for row in rows):
        raise _err("mapping_review_incomplete", 422)
    requirements = _requirements(session, mapping_set.analysis_id)
    _check_coverage_and_integrity(mapping_set, rows, requirements)
    active_skills = repo.active_skills_ordered(session)
    current_snapshot = build_catalog_snapshot(active_skills)
    current_hash = catalog_snapshot_hash(current_snapshot)
    if current_hash != mapping_set.catalog_snapshot_hash:
        raise _err(
            "catalog_snapshot_stale",
            409,
            details={
                "expected_catalog_snapshot_hash": mapping_set.catalog_snapshot_hash,
                "current_catalog_snapshot_hash": current_hash,
            },
        )
    active_ids = {str(row.id) for row in active_skills}
    for row in rows:
        if row.mapping_status == "mapped" and str(row.skill_id) not in active_ids:
            raise _err("mapping_integrity_error", 422)
    if _compute_fingerprint(mapping_set, rows) != mapping_set.content_fingerprint:
        raise _err("version_conflict", 409)
    now = _now()
    for old_active in sets:
        if old_active.id != mapping_set.id and old_active.status == "active":
            old_active.status = "superseded"
            old_active.updated_at = _next_updated_at(old_active.updated_at)
    if any(old.id != mapping_set.id and old.status == "superseded" for old in sets):
        session.flush()
    mapping_set.status = "active"
    mapping_set.confirmed_at = now
    mapping_set.updated_at = _next_updated_at(mapping_set.updated_at)
    session.flush()
    persisted_rows = repo.rows_for_set(session, mapping_set.id)
    response = _mapping_set_dto(mapping_set, persisted_rows, requirements)
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="skill_mapping_set",
        resource_id=mapping_set.id,
        response_status=200,
        response_json=response,
    )
    return 200, response
