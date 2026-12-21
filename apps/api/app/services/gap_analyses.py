"""M3 gap analysis service (D03 v1.0 / D05 §3.4, §5.4, §6.5, §9).

Implements generate/confirm/list/read endpoints with owner scoping,
advisory-lock + lock-order serialization, immutable input snapshot and
fingerprint, deterministic items/recommendations/summary, integrity
self-checks and non-destructive history/freshness.
"""

from __future__ import annotations

import copy
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, cast

from sqlalchemy.orm import Session

from app.core.canonical import SerializationError
from app.core.errors import AppError
from app.domain.gap.entities import (
    GapAnalysis,
    GapAnalysisItem,
    GapRecommendation,
)
from app.domain.gap.rules import (
    GAP_CONSUMER_VERSION,
    M3_RULE_VERSION,
    RECOMMENDATION_KINDS,
    classify_item,
    compute_summary,
    evaluate_evidence_summary,
    evaluate_levels,
    priority_for,
    rule_trace_for,
    thresholds_for,
)
from app.domain.gap.schemas import GapAnalysisCreate
from app.domain.gap.snapshot import (
    M3_INPUT_SNAPSHOT_SCHEMA_VERSION,
    REQUIREMENTS_EVIDENCE_SORTED_BY,
    REQUIREMENTS_SORTED_BY,
    build_snapshot_shell,
    digest_jd_analysis_content,
    input_fingerprint_from_snapshot,
    validate_snapshot_schema,
)
from app.domain.profile.date_rules import derive_date_order
from app.domain.profile.entities import CareerProfile, CareerProfileRevision
from app.domain.profile.evidence_rules import derive_evidence_view
from app.domain.skills.entities import JdSkillMappingSet
from app.domain.skills.enums import RULE_TUPLES
from app.domain.skills.fingerprints import (
    build_catalog_snapshot,
    catalog_snapshot_hash,
)
from app.domain.skills.rules import candidate_object_valid
from app.repositories import career_profiles as career_repo
from app.repositories import gap_analyses as repo
from app.repositories import skill_catalog as catalog_repo
from app.repositories import skill_mappings as mapping_repo
from app.services import p3_idempotency as idem

_MESSAGES = {
    "profile_revision_not_found": "Profile revision not found",
    "analysis_not_found": "Job analysis not found",
    "gap_analysis_not_found": "Gap analysis not found",
    "profile_archived": "Career profile is archived",
    "profile_revision_superseded": "Profile revision was superseded",
    "analysis_superseded": "Job analysis was superseded",
    "mapping_not_ready": "No active skill mapping version",
    "mapping_catalog_stale": "Skill catalog changed; regenerate the mapping",
    "analysis_input_not_confirmed": "Profile revision or job analysis is not confirmed",
    "analysis_input_stale": "Inputs changed; regenerate the gap analysis",
    "analysis_integrity_error": "Gap analysis integrity check failed",
    "invalid_state_transition": "Current state does not allow this operation",
    "idempotency_conflict": "Idempotency-Key was already used with a different request",
    "validation_error": "Request validation failed",
    "internal_error": "Internal server error",
}

_FRESHNESS_ORDER = [
    "profile_revision_status",
    "jd_analysis_status",
    "mapping_version",
    "catalog_snapshot",
    "p2_reference_states",
    "rule_version",
    "gap_consumer_version",
    "jd_analysis_content_digest",
]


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


def _integrity() -> AppError:
    return _err("analysis_integrity_error", 422)


# ---------------------------------------------------------------------------
# Snapshot input builders
# ---------------------------------------------------------------------------


def _mapping_aggregate(
    session: Session, mapping_set: JdSkillMappingSet, requirements: list[Any]
) -> dict[str, Any]:
    snapshot = mapping_set.catalog_snapshot_json
    try:
        if not isinstance(snapshot, dict):
            raise ValueError("snapshot")
        if set(snapshot) != {"schema_version", "taxonomy_version", "skills"}:
            raise ValueError("snapshot_keys")
        if snapshot.get("schema_version") != "m2.catalog_snapshot.v1":
            raise ValueError("schema_version")
        if snapshot.get("taxonomy_version") != mapping_set.taxonomy_version:
            raise ValueError("taxonomy")
        skills_raw = snapshot.get("skills")
        if not isinstance(skills_raw, list):
            raise ValueError("skills")
        by_id: dict[str, dict[str, Any]] = {}
        for item in skills_raw:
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
            if not isinstance(item, dict) or set(item) != required:
                raise ValueError("skill_keys")
            if item["status"] != "active":
                raise ValueError("skill_status")
            if item["taxonomy_version"] != mapping_set.taxonomy_version:
                raise ValueError("skill_taxonomy")
            uuid.UUID(str(item["id"]))
            by_id[str(item["id"])] = item
        if catalog_snapshot_hash(snapshot) != mapping_set.catalog_snapshot_hash:
            raise ValueError("hash")
    except (KeyError, TypeError, ValueError, SerializationError) as exc:
        raise _integrity() from exc

    if mapping_set.requirement_count != len(requirements):
        raise _integrity()
    rows = mapping_repo.rows_for_set(session, mapping_set.id)
    requirement_order = {str(req.id): index for index, req in enumerate(requirements)}
    if any(str(row.requirement_id) not in requirement_order for row in rows):
        raise _integrity()

    rows_by_req: dict[str, list[Any]] = {str(req.id): [] for req in requirements}
    for row in rows:
        rows_by_req[str(row.requirement_id)].append(row)
        if (
            row.mapping_status,
            row.match_method,
            row.confidence,
            row.review_status,
        ) not in RULE_TUPLES:
            raise _integrity()
        if row.taxonomy_version != mapping_set.taxonomy_version:
            raise _integrity()
        if row.mapping_rule_version != mapping_set.mapping_rule_version:
            raise _integrity()
        if not isinstance(row.candidates_json, list):
            raise _integrity()
        if not all(candidate_object_valid(c) for c in row.candidates_json):
            raise _integrity()
        if (
            not isinstance(row.match_basis_json, dict)
            or row.match_basis_json.get("schema_version") != "m2.match_basis.v1"
        ):
            raise _integrity()
        if row.review_note is not None and (
            not isinstance(row.review_note, str) or len(row.review_note) > 500
        ):
            raise _integrity()
        if row.mapping_status == "mapped":
            if row.skill_id is None or str(row.skill_id) not in by_id:
                raise _integrity()
        elif row.skill_id is not None:
            raise _integrity()
        if row.mapping_status == "ambiguous":
            if not row.candidates_json:
                raise _integrity()
        elif row.candidates_json:
            raise _integrity()

    resolutions: list[dict[str, Any]] = []
    resolution_by_req: dict[str, str] = {}
    for req in requirements:
        req_id = str(req.id)
        req_rows = rows_by_req[req_id]
        if not req_rows:
            raise _integrity()
        if any(row.review_status == "needs_review" for row in req_rows):
            raise _integrity()
        mapped_rows = [row for row in req_rows if row.mapping_status == "mapped"]
        if mapped_rows:
            if any(row.mapping_status == "unmapped" for row in req_rows):
                raise _integrity()
            if any(
                row.mapping_status == "ambiguous" and row.review_status != "rejected"
                for row in req_rows
            ):
                raise _integrity()
            if sum(1 for row in req_rows if row.mapping_status == "ambiguous") > 1:
                raise _integrity()
            if any(row.mapping_status not in ("mapped", "ambiguous") for row in req_rows):
                raise _integrity()
            if any(
                row.mapping_status == "mapped" and row.review_status == "needs_review"
                for row in req_rows
            ):
                raise _integrity()
        else:
            if len(req_rows) != 1:
                raise _integrity()
            only = req_rows[0]
            if only.mapping_status == "ambiguous":
                if only.review_status != "rejected":
                    raise _integrity()
            elif only.mapping_status == "unmapped":
                if only.review_status != "not_required":
                    raise _integrity()
            else:
                raise _integrity()
        effective = [
            row
            for row in mapped_rows
            if row.review_status in ("not_required", "approved")
            and row.skill_id is not None
            and str(row.skill_id) in by_id
            and by_id[str(row.skill_id)]["status"] == "active"
        ]
        if effective:
            status = "matched"
            mappings = []
            for row in effective:
                skill = by_id[str(row.skill_id)]
                mappings.append(
                    {
                        "skill_id": str(row.skill_id),
                        "skill_key": skill["skill_key"],
                        "name": skill["name"],
                        "category": skill["category"],
                        "taxonomy_version": skill["taxonomy_version"],
                        "match_method": row.match_method,
                        "confidence": row.confidence,
                        "review_status": row.review_status,
                    }
                )
            mappings.sort(key=lambda m: (m["skill_key"], m["skill_id"]))
        elif any(
            row.mapping_status == "mapped" and row.review_status == "rejected" for row in req_rows
        ):
            status = "rejected_only"
            mappings = []
        elif any(row.mapping_status == "ambiguous" for row in req_rows):
            status = "ambiguous"
            mappings = []
        elif any(row.mapping_status == "unmapped" for row in req_rows):
            status = "unmapped"
            mappings = []
        else:
            raise _integrity()
        resolutions.append(
            {
                "requirement_id": req_id,
                "resolution_status": status,
                "effective_mappings": mappings,
            }
        )
        resolution_by_req[req_id] = status

    rejected_candidates: list[dict[str, Any]] = []
    for row in rows:
        if row.review_status != "rejected":
            continue
        req_id = str(row.requirement_id)
        rejected_skill = by_id.get(str(row.skill_id)) if row.skill_id is not None else None
        rejected_candidates.append(
            {
                "requirement_id": req_id,
                "resolution_status": resolution_by_req[req_id],
                "mapping_status": row.mapping_status,
                "skill_id": str(row.skill_id) if row.skill_id is not None else None,
                "skill_key": rejected_skill["skill_key"] if rejected_skill else None,
                "name": rejected_skill["name"] if rejected_skill else None,
                "match_method": row.match_method,
                "confidence": row.confidence,
                "review_status": row.review_status,
                "taxonomy_version": row.taxonomy_version,
                "mapping_rule_version": row.mapping_rule_version,
                "candidates_json": copy.deepcopy(row.candidates_json),
                "match_basis_json": copy.deepcopy(row.match_basis_json),
                "review_note": row.review_note,
                "reviewed_at": _ts(row.reviewed_at) if row.reviewed_at else None,
                "__sort_id": str(row.id),
            }
        )
    rejected_candidates.sort(
        key=lambda item: (
            requirement_order[item["requirement_id"]],
            0 if item["skill_id"] is None else 1,
            item["skill_id"] or "",
            item["match_method"],
            0 if item["skill_key"] is None else 1,
            item["skill_key"] or "",
            item["__sort_id"],
        )
    )
    for item in rejected_candidates:
        item.pop("__sort_id", None)

    referenced: set[str] = set()
    for res in resolutions:
        for mapping in res["effective_mappings"]:
            referenced.add(mapping["skill_id"])
    for rejected in rejected_candidates:
        if rejected["skill_id"] is not None:
            referenced.add(rejected["skill_id"])
        for candidate in rejected["candidates_json"]:
            referenced.add(str(candidate["skill_id"]))
    consumed: list[dict[str, Any]] = []
    for skill_id in referenced:
        consumed_skill = by_id.get(skill_id)
        if consumed_skill is None:
            raise _integrity()
        consumed.append(copy.deepcopy(consumed_skill))
    consumed.sort(key=lambda item: (item["skill_key"], item["id"]))

    return {
        "mapping_set_id": str(mapping_set.id),
        "mapping_set_version": mapping_set.version,
        "mapping_set_status": "active",
        "mapping_content_fingerprint": mapping_set.content_fingerprint,
        "mapping_rule_version": mapping_set.mapping_rule_version,
        "skill_taxonomy_version": mapping_set.taxonomy_version,
        "catalog_snapshot_hash": mapping_set.catalog_snapshot_hash,
        "catalog_snapshot_schema_version": "m2.catalog_snapshot.v1",
        "catalog_snapshot_ref": {
            "mapping_set_id": str(mapping_set.id),
            "mapping_set_version": mapping_set.version,
            "catalog_snapshot_hash": mapping_set.catalog_snapshot_hash,
        },
        "catalog_skills_consumed": consumed,
        "requirements_resolution": resolutions,
        "rejected_candidates": rejected_candidates,
        "requirements_resolution_sorted_by": ["jd.requirements stable order"],
        "rejected_candidates_sorted_by": [
            "requirement stable order",
            "skill_id NULLS FIRST",
            "match_method",
            "skill_key NULLS FIRST",
        ],
    }


def _jd_requirements_and_digest(
    analysis: Any,
    requirements: list[Any],
    evidence_rows: list[Any],
) -> tuple[list[dict[str, Any]], str]:
    evidence_by_req: dict[str, list[Any]] = {}
    for row in evidence_rows:
        evidence_by_req.setdefault(str(row.requirement_id), []).append(row)
    projected: list[dict[str, Any]] = []
    for req in requirements:
        evs = sorted(
            evidence_by_req.get(str(req.id), []),
            key=lambda e: (str(e.segment_id), int(e.start_offset), int(e.end_offset), str(e.id)),
        )
        projection = {
            "id": str(req.id),
            "capability_key": req.capability_key,
            "name": req.name,
            "category": req.category,
            "description": req.description,
            "technologies": [str(t) for t in req.technologies],
            "requirement_type": req.requirement_type,
            "requirement_type_source": req.requirement_type_source,
            "importance": req.importance,
            "source_type": req.source_type,
            "reasoning_summary": req.reasoning_summary,
            "sort_order": req.sort_order,
            "evidence": [
                {
                    "segment_id": str(e.segment_id),
                    "source_quote": str(e.source_quote),
                    "start_offset": int(e.start_offset),
                    "end_offset": int(e.end_offset),
                }
                for e in evs
            ],
        }
        projected.append(projection)
    try:
        digest = digest_jd_analysis_content(
            analysis_schema_version=analysis.schema_version,
            analysis_taxonomy_version=analysis.taxonomy_version,
            summary_json=analysis.summary_json,
            unknowns_json=analysis.unknowns_json,
            requirements=projected,
        )
    except (SerializationError, TypeError, ValueError) as exc:
        raise _integrity() from exc
    return projected, digest


def _p2_reference_states(rows: list[Any]) -> list[dict[str, Any]]:
    states: list[dict[str, Any]] = []
    for row in rows:
        (
            cse_id,
            profile_skill_id,
            evidence_kind,
            engineering_evidence_id,
            project_contribution_id,
            support_role,
            ee_id,
            ee_source_type,
            ee_verification_status,
            pc_id,
        ) = row
        p2_source_type: str | None = None
        p2_verification_status: str | None = None
        if evidence_kind == "engineering_evidence":
            if engineering_evidence_id is None or ee_id is None or ee_id != engineering_evidence_id:
                raise _integrity()
            p2_source_type = ee_source_type
            p2_verification_status = ee_verification_status
        elif evidence_kind == "project_contribution":
            if project_contribution_id is None or pc_id is None or pc_id != project_contribution_id:
                raise _integrity()
        view = derive_evidence_view(
            evidence_kind=evidence_kind,
            support_role=support_role,
            p2_source_type=p2_source_type,
            p2_verification_status=p2_verification_status,
        )
        states.append(
            {
                "career_skill_evidence_id": str(cse_id),
                "profile_skill_id": str(profile_skill_id),
                "evidence_kind": evidence_kind,
                "engineering_evidence_id": (
                    str(engineering_evidence_id) if engineering_evidence_id is not None else None
                ),
                "project_contribution_id": (
                    str(project_contribution_id) if project_contribution_id is not None else None
                ),
                "support_role": support_role,
                "evidence_channel": view["evidence_channel"],
                "p2_source_type": view["p2_source_type"],
                "referenced_fact_verification": view["referenced_fact_verification"],
                "referenced_fact_validity": view["referenced_fact_validity"],
                "fact_valid_for_support": view["fact_valid_for_support"],
                "user_attribution_qualified": view["user_attribution_qualified"],
                "attribution_basis": view["attribution_basis"],
                "counts_as_capability_support": view["counts_as_capability_support"],
                "support_limit_reason": view["support_limit_reason"],
            }
        )
    states.sort(
        key=lambda item: (
            str(item["profile_skill_id"]),
            str(item["evidence_kind"]),
            str(item["career_skill_evidence_id"]),
        )
    )
    return states


def _date_context(children: dict[str, list[Any]]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for row in children["education_records"]:
        order = derive_date_order(
            row.start_date,
            row.start_date_precision,
            row.end_date,
            row.end_date_precision,
            row.is_current,
        )
        if order.status == "definite_invalid":
            raise _integrity()
        entries.append(
            {
                "record_type": "education_record",
                "record_id": str(row.id),
                "sort_order": row.sort_order,
                "start_date": row.start_date.isoformat() if row.start_date else None,
                "start_date_precision": row.start_date_precision,
                "end_date": row.end_date.isoformat() if row.end_date else None,
                "end_date_precision": row.end_date_precision,
                "is_current": bool(row.is_current),
                "target_date": None,
                "target_date_precision": None,
                "date_order_status": order.status,
                "date_order_reason": order.reason,
            }
        )
    for row in children["work_experience_records"]:
        order = derive_date_order(
            row.start_date,
            row.start_date_precision,
            row.end_date,
            row.end_date_precision,
            row.is_current,
        )
        if order.status == "definite_invalid":
            raise _integrity()
        entries.append(
            {
                "record_type": "work_experience_record",
                "record_id": str(row.id),
                "sort_order": row.sort_order,
                "start_date": row.start_date.isoformat() if row.start_date else None,
                "start_date_precision": row.start_date_precision,
                "end_date": row.end_date.isoformat() if row.end_date else None,
                "end_date_precision": row.end_date_precision,
                "is_current": bool(row.is_current),
                "target_date": None,
                "target_date_precision": None,
                "date_order_status": order.status,
                "date_order_reason": order.reason,
            }
        )
    for row in children["career_goals"]:
        entries.append(
            {
                "record_type": "career_goal",
                "record_id": str(row.id),
                "sort_order": row.sort_order,
                "start_date": None,
                "start_date_precision": None,
                "end_date": None,
                "end_date_precision": None,
                "is_current": False,
                "target_date": row.target_date.isoformat() if row.target_date else None,
                "target_date_precision": row.target_date_precision,
                "date_order_status": None,
                "date_order_reason": None,
            }
        )
    entries.sort(key=lambda item: (item["record_type"], item["sort_order"], item["record_id"]))
    return entries


def _assessment_dicts(children: dict[str, list[Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    seen_origins: set[tuple[str, str]] = set()
    for row in children["skill_assessments"]:
        key = (str(row.profile_skill_id), str(row.assessment_origin))
        # D05 G05-N04: bypassed duplicate rows (same profile_skill + origin) are an
        # integrity defect; fail closed instead of silently collapsing them.
        if key in seen_origins:
            raise _integrity()
        seen_origins.add(key)
        grouped.setdefault(str(row.profile_skill_id), []).append(
            {
                "origin": row.assessment_origin,
                "theory": row.assessed_theory_level,
                "practice": row.assessed_practice_level,
            }
        )
    return grouped


def _build_items_and_recommendations(
    snapshot: dict[str, Any],
    children: dict[str, list[Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    mapping = snapshot["mapping"]
    jd = snapshot["jd"]
    p2_states = snapshot["p2_reference_states"]
    resolutions = mapping["requirements_resolution"]
    res_by_req = {str(item["requirement_id"]): item for item in resolutions}
    catalog_by_id = {str(skill["id"]): skill for skill in mapping["catalog_skills_consumed"]}
    profile_skills = children["profile_skills"]
    ps_by_skill = {str(ps.skill_id): ps for ps in profile_skills}
    assessments_by_ps = _assessment_dicts(children)
    rejected_by_req: dict[str, int] = {}
    for rejected in mapping["rejected_candidates"]:
        rid = str(rejected["requirement_id"])
        rejected_by_req[rid] = rejected_by_req.get(rid, 0) + 1

    item_dicts: list[dict[str, Any]] = []
    rec_dicts: list[dict[str, Any]] = []
    for requirement in jd["requirements"]:
        req_id = str(requirement["id"])
        req_type = requirement["requirement_type"]
        importance = requirement["importance"]
        required_theory, required_practice, applicability = thresholds_for(req_type, importance)
        if not (
            isinstance(required_theory, int)
            and not isinstance(required_theory, bool)
            and 1 <= required_theory <= 4
            and isinstance(required_practice, int)
            and not isinstance(required_practice, bool)
            and 1 <= required_practice <= 4
        ):
            raise _integrity()
        resolution = res_by_req[req_id]
        if resolution["resolution_status"] != "matched":
            item_id = uuid.uuid4()
            detail = {
                "reason_code": "requirement_unresolved",
                "profile_skill_id": None,
                "thresholds": None,
                "rule_applicability": applicability,
                "level_evaluation": {},
                "mapping_resolution_status": resolution["resolution_status"],
                "rule_trace": rule_trace_for("requirement_unresolved"),
                "date_context_ref": {"snapshot_path": "date_context"},
                "rejected_candidates_ref": {
                    "snapshot_path": "mapping.rejected_candidates",
                    "requirement_id": req_id,
                    "rejected_count": rejected_by_req.get(req_id, 0),
                },
            }
            item_dicts.append(
                {
                    "id": item_id,
                    "requirement_id": uuid.UUID(req_id),
                    "target_skill_id": None,
                    "item_kind": "requirement_unresolved",
                    "requirement_type": req_type,
                    "importance": importance,
                    "required_theory_level": None,
                    "required_practice_level": None,
                    "profile_skill_id": None,
                    "mapping_resolution_status": resolution["resolution_status"],
                    "level_evaluation_json": {},
                    "evidence_summary_json": {},
                    "detail_json": detail,
                    "rule_version": M3_RULE_VERSION,
                }
            )
            rec_dicts.append(
                {
                    "id": uuid.uuid4(),
                    "item_id": item_id,
                    "requirement_id": uuid.UUID(req_id),
                    "target_skill_id": None,
                    "recommendation_kind": RECOMMENDATION_KINDS["requirement_unresolved"],
                    "reason_code": "requirement_unresolved",
                    "priority": priority_for(req_type, importance),
                    "rule_version": M3_RULE_VERSION,
                }
            )
            continue
        if not resolution["effective_mappings"]:
            raise _integrity()
        for effective in resolution["effective_mappings"]:
            target_skill_id = str(effective["skill_id"])
            if target_skill_id not in catalog_by_id:
                raise _integrity()
            ps = ps_by_skill.get(target_skill_id)
            has_profile_skill = ps is not None
            profile_skill_id_str = str(ps.id) if ps is not None else None
            levels = evaluate_levels(
                has_profile_skill=has_profile_skill,
                assessments=assessments_by_ps.get(profile_skill_id_str or "", []),
                self_assessed_theory=(ps.self_assessed_theory_level if ps is not None else None),
                self_assessed_practice=(
                    ps.self_assessed_practice_level if ps is not None else None
                ),
                required_theory=required_theory,
                required_practice=required_practice,
                profile_skill_id=profile_skill_id_str,
            )
            p2_for_ps = (
                [
                    state
                    for state in p2_states
                    if str(state["profile_skill_id"]) == profile_skill_id_str
                ]
                if profile_skill_id_str is not None
                else []
            )
            evidence_summary = evaluate_evidence_summary(
                has_profile_skill=has_profile_skill,
                p2_reference_states=p2_for_ps,
            )
            item_kind, reason = classify_item(
                has_profile_skill=has_profile_skill,
                level_evaluation=levels,
                evidence_summary=evidence_summary,
            )
            item_id = uuid.uuid4()
            detail = {
                "reason_code": reason,
                "profile_skill_id": profile_skill_id_str,
                "thresholds": {"theory": required_theory, "practice": required_practice},
                "rule_applicability": applicability,
                "level_evaluation": levels,
                "mapping_resolution_status": "matched",
                "rule_trace": rule_trace_for(item_kind),
                "date_context_ref": {"snapshot_path": "date_context"},
            }
            item_dicts.append(
                {
                    "id": item_id,
                    "requirement_id": uuid.UUID(req_id),
                    "target_skill_id": uuid.UUID(target_skill_id),
                    "item_kind": item_kind,
                    "requirement_type": req_type,
                    "importance": importance,
                    "required_theory_level": required_theory,
                    "required_practice_level": required_practice,
                    "profile_skill_id": ps.id if ps is not None else None,
                    "mapping_resolution_status": "matched",
                    "level_evaluation_json": levels,
                    "evidence_summary_json": evidence_summary,
                    "detail_json": detail,
                    "rule_version": M3_RULE_VERSION,
                }
            )
            if item_kind != "no_gap":
                rec_dicts.append(
                    {
                        "id": uuid.uuid4(),
                        "item_id": item_id,
                        "requirement_id": uuid.UUID(req_id),
                        "target_skill_id": uuid.UUID(target_skill_id),
                        "recommendation_kind": RECOMMENDATION_KINDS[item_kind],
                        "reason_code": item_kind,
                        "priority": priority_for(req_type, importance),
                        "rule_version": M3_RULE_VERSION,
                    }
                )
    try:
        summary = compute_summary(
            requirement_count=len(resolutions),
            resolutions=resolutions,
            items=item_dicts,
            recommendations=rec_dicts,
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise _integrity() from exc
    return item_dicts, rec_dicts, summary


def _validate_generated_item_levels(item_dicts: list[dict[str, Any]]) -> None:
    """Service self-check (D05 G07 C1/R1.2): non-unresolved items carry required
    levels in 1..4 and requirement_unresolved items carry (NULL, NULL). Any other
    shape is an integrity failure before persistence (422, no ledger)."""
    for item in item_dicts:
        theory = item["required_theory_level"]
        practice = item["required_practice_level"]
        if item["item_kind"] == "requirement_unresolved":
            if theory is not None or practice is not None:
                raise _integrity()
            continue
        if (
            not isinstance(theory, int)
            or isinstance(theory, bool)
            or not 1 <= theory <= 4
            or not isinstance(practice, int)
            or isinstance(practice, bool)
            or not 1 <= practice <= 4
        ):
            raise _integrity()


# ---------------------------------------------------------------------------
# Integrity validation
# ---------------------------------------------------------------------------


def _validate_analysis_integrity(
    analysis: GapAnalysis,
    snapshot: dict[str, Any],
    items: list[Any],
    recommendations: list[Any],
    *,
    jd_analysis: Any,
    profile_skills_by_id: dict[str, Any] | None = None,
) -> None:
    try:
        validate_snapshot_schema(snapshot)
        if snapshot["schema_version"] != M3_INPUT_SNAPSHOT_SCHEMA_VERSION:
            raise ValueError("schema_version")
        if snapshot["rule_version"] != analysis.rule_version:
            raise ValueError("rule_version")
        if snapshot["gap_consumer_version"] != analysis.gap_consumer_version:
            raise ValueError("consumer_version")
        career = snapshot["career_profile"]
        jd = snapshot["jd"]
        mapping = snapshot["mapping"]
        if career["career_profile_revision_id"] != str(analysis.career_profile_revision_id):
            raise ValueError("career_ref")
        if jd["jd_analysis_id"] != str(analysis.jd_analysis_id):
            raise ValueError("jd_ref")
        if jd["job_revision_id"] != str(analysis.job_revision_id):
            raise ValueError("job_revision_ref")
        if mapping["mapping_set_id"] != str(analysis.mapping_set_id):
            raise ValueError("mapping_ref")
        if mapping["mapping_set_status"] != "active":
            raise ValueError("mapping_status")
        if input_fingerprint_from_snapshot(snapshot) != analysis.input_fingerprint:
            raise ValueError("fingerprint")
        requirements = jd["requirements"]
        resolutions = mapping["requirements_resolution"]
        if not isinstance(requirements, list) or not isinstance(resolutions, list):
            raise ValueError("lists")
        # D05 G02-N07: the snapshot jd section digest must be recomputable from
        # the snapshot's own jd content (requirements) plus the persisted analysis
        # projection; a tampered requirement field changes the digest and fails closed.
        recomputed_jd = digest_jd_analysis_content(
            analysis_schema_version=jd["jd_analysis_schema_version"],
            analysis_taxonomy_version=jd["jd_analysis_taxonomy_version"],
            summary_json=jd_analysis.summary_json,
            unknowns_json=jd_analysis.unknowns_json,
            requirements=requirements,
        )
        if recomputed_jd != jd["jd_analysis_content_digest"]:
            raise ValueError("jd_content_digest")
        if (
            len(requirements) != analysis.requirement_count
            or len(resolutions) != analysis.requirement_count
        ):
            raise ValueError("requirement_count")
        req_by_id = {str(req["id"]): req for req in requirements}
        res_by_req = {str(res["requirement_id"]): res for res in resolutions}
        if set(req_by_id) != set(res_by_req):
            raise ValueError("resolution_coverage")
        if len(req_by_id) != len(requirements) or len(res_by_req) != len(resolutions):
            raise ValueError("duplicate_requirements")
        catalog_by_id = {str(skill["id"]): skill for skill in mapping["catalog_skills_consumed"]}
        items_by_req: dict[str, list[Any]] = {req_id: [] for req_id in req_by_id}
        items_by_id: dict[str, Any] = {}
        for item in items:
            req_id = str(item.requirement_id)
            if req_id not in items_by_req:
                raise ValueError("item_requirement")
            items_by_req[req_id].append(item)
            items_by_id[str(item.id)] = item
            if item.rule_version != analysis.rule_version:
                raise ValueError("item_rule")
            requirement = req_by_id[req_id]
            if item.requirement_type != requirement["requirement_type"] or (
                item.importance != requirement["importance"]
            ):
                raise ValueError("item_requirement_fields")
            resolution = res_by_req[req_id]
            if item.mapping_resolution_status != resolution["resolution_status"]:
                raise ValueError("item_resolution")
            reason = (
                item.detail_json.get("reason_code") if isinstance(item.detail_json, dict) else None
            )
            if item.item_kind == "requirement_unresolved":
                if resolution["resolution_status"] == "matched":
                    raise ValueError("unresolved_on_matched")
                if item.target_skill_id is not None or item.profile_skill_id is not None:
                    raise ValueError("unresolved_refs")
                if (
                    item.required_theory_level is not None
                    or item.required_practice_level is not None
                ):
                    raise ValueError("unresolved_levels")
                if item.level_evaluation_json != {} or item.evidence_summary_json != {}:
                    raise ValueError("unresolved_json")
                if reason != "requirement_unresolved":
                    raise ValueError("unresolved_reason")
                if (
                    item.detail_json.get("mapping_resolution_status")
                    != resolution["resolution_status"]
                ):
                    raise ValueError("unresolved_detail")
                if item.detail_json.get("thresholds") is not None:
                    raise ValueError("unresolved_thresholds")
            else:
                if resolution["resolution_status"] != "matched":
                    raise ValueError("skill_item_on_unresolved")
                if item.item_kind not in ("no_gap", "skill_gap", "evidence_gap", "info_unknown"):
                    raise ValueError("item_kind")
                if item.target_skill_id is None or str(item.target_skill_id) not in catalog_by_id:
                    raise ValueError("item_target")
                desired_theory, desired_practice, _ = thresholds_for(
                    item.requirement_type, item.importance
                )
                if (
                    not isinstance(desired_theory, int)
                    or isinstance(desired_theory, bool)
                    or not 1 <= desired_theory <= 4
                    or not isinstance(desired_practice, int)
                    or isinstance(desired_practice, bool)
                    or not 1 <= desired_practice <= 4
                ):
                    raise ValueError("item_levels_range")
                if (
                    item.required_theory_level != desired_theory
                    or item.required_practice_level != desired_practice
                ):
                    raise ValueError("item_levels")
                if item.profile_skill_id is not None and profile_skills_by_id is not None:
                    ps = profile_skills_by_id.get(str(item.profile_skill_id))
                    if ps is None or str(ps.skill_id) != str(item.target_skill_id):
                        raise ValueError("item_profile_skill_mismatch")
                allowed_reasons = {
                    "no_gap": {"no_gap_sufficient"},
                    "skill_gap": {"skill_gap_below_threshold"},
                    "evidence_gap": {"evidence_gap_no_supporting_evidence"},
                    "info_unknown": {
                        "info_unknown_no_declaration",
                        "info_unknown_level_missing",
                    },
                }[item.item_kind]
                if reason not in allowed_reasons:
                    raise ValueError("item_reason")
                if not isinstance(item.level_evaluation_json, dict) or not isinstance(
                    item.evidence_summary_json, dict
                ):
                    raise ValueError("item_json")
                for dim in ("theory", "practice"):
                    dimension = item.level_evaluation_json.get(dim)
                    if not isinstance(dimension, dict) or not {
                        "known_level",
                        "level_source",
                        "required_level",
                        "status",
                        "candidates",
                    } <= set(dimension):
                        raise ValueError("level_dimension")
                    if dimension["required_level"] != (
                        desired_theory if dim == "theory" else desired_practice
                    ):
                        raise ValueError("level_required")
                evidence_summary = item.evidence_summary_json
                for key in (
                    "supporting_count",
                    "total_evidence_count",
                    "sufficient",
                    "fact_validity_counts",
                    "attribution_qualified_counts",
                    "support_limit_reason_counts",
                    "evidence_items",
                ):
                    if key not in evidence_summary:
                        raise ValueError("evidence_keys")
                if int(evidence_summary["total_evidence_count"]) != len(
                    evidence_summary["evidence_items"]
                ):
                    raise ValueError("evidence_total")
                if int(evidence_summary["supporting_count"]) != sum(
                    1
                    for evidence in evidence_summary["evidence_items"]
                    if evidence.get("counts_as_capability_support") is True
                ):
                    raise ValueError("evidence_support_count")
                if bool(evidence_summary["sufficient"]) != (
                    int(evidence_summary["supporting_count"]) >= 1
                ):
                    raise ValueError("evidence_sufficient")
                if item.item_kind == "no_gap" and not evidence_summary["sufficient"]:
                    raise ValueError("no_gap_evidence")
                if item.item_kind == "evidence_gap" and evidence_summary["sufficient"]:
                    raise ValueError("evidence_gap_evidence")
                if not isinstance(item.detail_json, dict):
                    raise ValueError("detail")
                detail = item.detail_json
                for key in (
                    "reason_code",
                    "profile_skill_id",
                    "thresholds",
                    "rule_applicability",
                    "level_evaluation",
                    "mapping_resolution_status",
                    "rule_trace",
                    "date_context_ref",
                ):
                    if key not in detail:
                        raise ValueError("detail_keys")
                if detail["mapping_resolution_status"] != "matched":
                    raise ValueError("detail_resolution")
        for req_id, resolution in res_by_req.items():
            req_items = items_by_req[req_id]
            if resolution["resolution_status"] == "matched":
                expected_ids = {str(m["skill_id"]) for m in resolution["effective_mappings"]}
                actual_ids = [str(item.target_skill_id) for item in req_items]
                if len(actual_ids) != len(set(actual_ids)):
                    raise ValueError("duplicate_target_items")
                if set(actual_ids) != expected_ids or len(actual_ids) != len(expected_ids):
                    raise ValueError("matched_coverage")
            else:
                if len(req_items) != 1 or req_items[0].item_kind != "requirement_unresolved":
                    raise ValueError("unresolved_coverage")
        recs_by_item: dict[str, list[Any]] = {item_id: [] for item_id in items_by_id}
        for rec in recommendations:
            item_id = str(rec.item_id)
            if item_id not in recs_by_item:
                raise ValueError("recommendation_item")
            recs_by_item[item_id].append(rec)
        for item_id, item in items_by_id.items():
            recs = recs_by_item[item_id]
            if item.item_kind == "no_gap":
                if recs:
                    raise ValueError("no_gap_recommendation")
                continue
            if len(recs) != 1:
                raise ValueError("recommendation_coverage")
            rec = recs[0]
            if rec.rule_version != analysis.rule_version:
                raise ValueError("rec_rule")
            if (
                rec.recommendation_kind != RECOMMENDATION_KINDS[item.item_kind]
                or rec.reason_code != item.item_kind
                or str(rec.requirement_id) != str(item.requirement_id)
                or ((rec.target_skill_id or None) != (item.target_skill_id or None))
                or rec.priority != priority_for(item.requirement_type, item.importance)
            ):
                raise ValueError("rec_fields")
        recomputed = compute_summary(
            requirement_count=len(resolutions),
            resolutions=[
                {
                    "requirement_id": str(r["requirement_id"]),
                    "resolution_status": r["resolution_status"],
                }
                for r in resolutions
            ],
            items=[
                {"requirement_id": str(item.requirement_id), "item_kind": item.item_kind}
                for item in items
            ],
            recommendations=[
                {"recommendation_kind": rec.recommendation_kind} for rec in recommendations
            ],
        )
        if recomputed != analysis.summary_json:
            raise ValueError("summary")
    except AppError:
        raise
    except (KeyError, TypeError, ValueError, SerializationError) as exc:
        raise _integrity() from exc


# ---------------------------------------------------------------------------
# Response DTOs
# ---------------------------------------------------------------------------


def _summary_dto(analysis: GapAnalysis) -> dict[str, Any]:
    return {
        "id": str(analysis.id),
        "career_profile_revision_id": str(analysis.career_profile_revision_id),
        "job_revision_id": str(analysis.job_revision_id),
        "jd_analysis_id": str(analysis.jd_analysis_id),
        "mapping_set_id": str(analysis.mapping_set_id),
        "version": analysis.version,
        "status": analysis.status,
        "rule_version": analysis.rule_version,
        "gap_consumer_version": analysis.gap_consumer_version,
        "requirement_count": analysis.requirement_count,
        "input_fingerprint": analysis.input_fingerprint,
        "summary": analysis.summary_json,
        "created_at": _ts(analysis.created_at),
        "updated_at": _ts(analysis.updated_at),
        "confirmed_at": _ts(analysis.confirmed_at) if analysis.confirmed_at else None,
    }


def _item_dto(item: GapAnalysisItem) -> dict[str, Any]:
    return {
        "id": str(item.id),
        "requirement_id": str(item.requirement_id),
        "target_skill_id": str(item.target_skill_id) if item.target_skill_id else None,
        "item_kind": item.item_kind,
        "requirement_type": item.requirement_type,
        "importance": item.importance,
        "required_theory_level": item.required_theory_level,
        "required_practice_level": item.required_practice_level,
        "profile_skill_id": str(item.profile_skill_id) if item.profile_skill_id else None,
        "mapping_resolution_status": item.mapping_resolution_status,
        "level_evaluation": item.level_evaluation_json,
        "evidence_summary": item.evidence_summary_json,
        "detail": item.detail_json,
        "rule_version": item.rule_version,
    }


def _recommendation_dto(rec: GapRecommendation) -> dict[str, Any]:
    return {
        "id": str(rec.id),
        "item_id": str(rec.item_id),
        "requirement_id": str(rec.requirement_id),
        "target_skill_id": str(rec.target_skill_id) if rec.target_skill_id else None,
        "recommendation_kind": rec.recommendation_kind,
        "reason_code": rec.reason_code,
        "priority": rec.priority,
        "rule_version": rec.rule_version,
    }


# ---------------------------------------------------------------------------
# Generation
# ---------------------------------------------------------------------------


def generate_gap_analysis(
    session: Session,
    *,
    owner_id: str,
    payload: GapAnalysisCreate,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = "gap_analyses:create"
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
    revision_probe = repo.get_revision_for_owner(
        session, owner_id=owner_id, revision_id=payload.career_profile_revision_id
    )
    if revision_probe is None:
        raise _err("profile_revision_not_found", 404)
    profile = repo.lock_profile_for_share(
        session, owner_id=owner_id, profile_id=revision_probe.profile_id
    )
    if profile is None:
        raise _err("profile_revision_not_found", 404)
    revision = repo.lock_revision_for_share(session, payload.career_profile_revision_id)
    if revision is None or revision.profile_id != profile.id:
        raise _err("profile_revision_not_found", 404)
    analysis = repo.lock_analysis_for_share(session, payload.jd_analysis_id)
    if analysis is None:
        raise _err("analysis_not_found", 404)
    sets = repo.lock_mapping_sets_for_share(session, analysis.id)
    scope_rows = repo.lock_gap_analyses_scope(
        session,
        career_profile_revision_id=revision.id,
        jd_analysis_id=analysis.id,
    )

    if profile.status == "archived":
        raise _err("profile_archived", 409)
    if revision.status == "superseded":
        raise _err("profile_revision_superseded", 409)
    if revision.status not in ("draft", "confirmed"):
        raise _integrity()
    if analysis.status == "superseded":
        raise _err("analysis_superseded", 409)
    active_sets = [item for item in sets if item.status == "active"]
    if len(active_sets) > 1:
        raise _integrity()
    if not active_sets:
        raise _err("mapping_not_ready", 409)
    mapping_set = active_sets[0]
    if (
        mapping_set.analysis_id != analysis.id
        or mapping_set.job_revision_id != analysis.job_revision_id
    ):
        raise _integrity()
    job_revision = mapping_repo.get_job_revision(session, analysis.job_revision_id)
    if job_revision is None or job_revision.id != mapping_set.job_revision_id:
        raise _integrity()
    requirements = mapping_repo.requirements_for_analysis(session, analysis.id)
    mapping_section = _mapping_aggregate(session, mapping_set, requirements)
    active_skills = mapping_repo.active_skills_ordered(session)
    current_snapshot = build_catalog_snapshot(active_skills)
    try:
        current_hash = catalog_snapshot_hash(current_snapshot)
    except SerializationError as exc:
        raise _integrity() from exc
    if current_hash != mapping_set.catalog_snapshot_hash:
        raise _err(
            "mapping_catalog_stale",
            409,
            details={
                "expected_catalog_snapshot_hash": mapping_set.catalog_snapshot_hash,
                "current_catalog_snapshot_hash": current_hash,
            },
        )
    evidence_rows = repo.requirement_evidence_for_analysis(session, analysis.id)
    jd_requirements, jd_digest = _jd_requirements_and_digest(analysis, requirements, evidence_rows)
    p2_rows = repo.p2_reference_rows_for_revision(session, revision.id)
    p2_states = _p2_reference_states(p2_rows)
    children = career_repo.revision_children(session, revision.id)
    date_context = _date_context(children)
    career_section = {
        "career_profile_revision_id": str(revision.id),
        "profile_id": str(profile.id),
        "revision_version": revision.version,
        "content_fingerprint": revision.content_fingerprint,
        "m1_schema_version": revision.schema_version,
        "reference_kind": "immutable_revision",
    }
    jd_section = {
        "job_revision_id": str(job_revision.id),
        "job_revision_version": job_revision.version,
        "job_revision_content_hash": str(job_revision.content_hash),
        "jd_analysis_id": str(analysis.id),
        "jd_analysis_version": analysis.version,
        "jd_analysis_schema_version": analysis.schema_version,
        "jd_analysis_taxonomy_version": analysis.taxonomy_version,
        "jd_analysis_content_digest": jd_digest,
        "requirements": jd_requirements,
        "requirements_sorted_by": list(REQUIREMENTS_SORTED_BY),
        "requirements_evidence_sorted_by": list(REQUIREMENTS_EVIDENCE_SORTED_BY),
    }
    snapshot = build_snapshot_shell(
        career_profile=career_section,
        jd=jd_section,
        mapping=mapping_section,
        p2_reference_states=p2_states,
        date_context=date_context,
    )
    try:
        input_fp = input_fingerprint_from_snapshot(snapshot)
    except (SerializationError, KeyError, TypeError) as exc:
        raise _integrity() from exc
    item_dicts, rec_dicts, summary = _build_items_and_recommendations(snapshot, children)
    _validate_generated_item_levels(item_dicts)
    version = max((row.version for row in scope_rows), default=0) + 1
    now = _now()
    if scope_rows:
        for old in scope_rows:
            if old.status == "draft":
                old.status = "superseded"
                old.updated_at = _next_updated_at(old.updated_at)
        session.flush()
    new_analysis = GapAnalysis(
        id=uuid.uuid4(),
        career_profile_revision_id=revision.id,
        job_revision_id=analysis.job_revision_id,
        jd_analysis_id=analysis.id,
        mapping_set_id=mapping_set.id,
        version=version,
        status="draft",
        rule_version=M3_RULE_VERSION,
        gap_consumer_version=GAP_CONSUMER_VERSION,
        requirement_count=len(requirements),
        input_fingerprint=input_fp,
        input_snapshot_json=snapshot,
        summary_json=summary,
        created_at=now,
        updated_at=now,
        confirmed_at=None,
    )
    repo.insert_gap_analysis(session, new_analysis)
    item_models = [GapAnalysisItem(analysis_id=new_analysis.id, **item) for item in item_dicts]
    repo.insert_items(session, item_models)
    rec_models = [GapRecommendation(analysis_id=new_analysis.id, **rec) for rec in rec_dicts]
    repo.insert_recommendations(session, rec_models)
    persisted_items = repo.items_for_analysis(session, new_analysis.id)
    persisted_recs = repo.recommendations_for_analysis(session, new_analysis.id)
    profile_skills_by_id = {str(ps.id): ps for ps in children["profile_skills"]}
    _validate_analysis_integrity(
        new_analysis,
        new_analysis.input_snapshot_json,
        persisted_items,
        persisted_recs,
        jd_analysis=analysis,
        profile_skills_by_id=profile_skills_by_id,
    )
    response = _summary_dto(new_analysis)
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="gap_analysis",
        resource_id=new_analysis.id,
        response_status=201,
        response_json=response,
    )
    return 201, response


# ---------------------------------------------------------------------------
# Confirm
# ---------------------------------------------------------------------------


def confirm_gap_analysis(
    session: Session,
    *,
    owner_id: str,
    gap_analysis_id: uuid.UUID,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = f"gap_analyses.confirm:{gap_analysis_id}"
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
    probe = repo.get_gap_analysis_for_owner(
        session, owner_id=owner_id, gap_analysis_id=gap_analysis_id
    )
    if probe is None:
        raise _err("gap_analysis_not_found", 404)
    revision_probe = session.get(CareerProfileRevision, probe.career_profile_revision_id)
    if revision_probe is None:
        raise _err("gap_analysis_not_found", 404)
    profile = repo.lock_profile_for_share(
        session, owner_id=owner_id, profile_id=revision_probe.profile_id
    )
    if profile is None:
        raise _err("gap_analysis_not_found", 404)
    revision = repo.lock_revision_for_share(session, probe.career_profile_revision_id)
    if revision is None or revision.profile_id != profile.id:
        raise _err("gap_analysis_not_found", 404)
    analysis_inputs = repo.lock_analysis_for_share(session, probe.jd_analysis_id)
    if analysis_inputs is None:
        raise _err("gap_analysis_not_found", 404)
    sets = repo.lock_mapping_sets_for_share(session, probe.jd_analysis_id)
    scope_rows = repo.lock_gap_analyses_scope(
        session,
        career_profile_revision_id=probe.career_profile_revision_id,
        jd_analysis_id=probe.jd_analysis_id,
    )
    target = next((row for row in scope_rows if row.id == gap_analysis_id), None)
    if target is None:
        raise _err("gap_analysis_not_found", 404)
    if target.status != "draft":
        raise _err("invalid_state_transition", 409)
    if profile.status == "archived":
        raise _err("profile_archived", 409)
    if revision.status == "draft":
        raise _err("analysis_input_not_confirmed", 409)
    if revision.status != "confirmed":
        raise _err(
            "analysis_input_stale", 409, details={"changed_inputs": ["profile_revision_status"]}
        )
    if analysis_inputs.status == "draft":
        raise _err("analysis_input_not_confirmed", 409)
    if analysis_inputs.status != "confirmed":
        raise _err("analysis_input_stale", 409, details={"changed_inputs": ["jd_analysis_status"]})
    active_sets = [item for item in sets if item.status == "active"]
    if len(active_sets) > 1:
        raise _integrity()
    if not active_sets:
        raise _err("mapping_not_ready", 409)
    active_set = active_sets[0]
    snapshot_obj = target.input_snapshot_json
    if not isinstance(snapshot_obj, dict):
        raise _integrity()
    snapshot = cast(dict[str, Any], snapshot_obj)
    try:
        mapping_obj = snapshot["mapping"]
        jd_obj = snapshot["jd"]
        if not isinstance(mapping_obj, dict) or not isinstance(jd_obj, dict):
            raise ValueError("snapshot")
        snapshot_mapping_fp = mapping_obj["mapping_content_fingerprint"]
        snapshot_catalog_hash = mapping_obj["catalog_snapshot_hash"]
        snapshot_jd_digest = jd_obj["jd_analysis_content_digest"]
        snapshot_rule = snapshot["rule_version"]
        snapshot_consumer = snapshot["gap_consumer_version"]
        snapshot_p2 = snapshot["p2_reference_states"]
    except (KeyError, TypeError) as exc:
        raise _integrity() from exc
    if (
        active_set.id != target.mapping_set_id
        or active_set.content_fingerprint != snapshot_mapping_fp
    ):
        raise _err("analysis_input_stale", 409, details={"changed_inputs": ["mapping_version"]})
    active_skills = mapping_repo.active_skills_ordered(session)
    current_snapshot = build_catalog_snapshot(active_skills)
    try:
        current_hash = catalog_snapshot_hash(current_snapshot)
    except SerializationError as exc:
        raise _integrity() from exc
    if current_hash != snapshot_catalog_hash:
        raise _err(
            "mapping_catalog_stale",
            409,
            details={
                "expected_catalog_snapshot_hash": snapshot_catalog_hash,
                "current_catalog_snapshot_hash": current_hash,
            },
        )
    changed: list[str] = []
    p2_rows = repo.p2_reference_rows_for_revision(session, revision.id)
    current_p2 = _p2_reference_states(p2_rows)
    if current_p2 != snapshot_p2:
        changed.append("p2_reference_states")
    requirements = mapping_repo.requirements_for_analysis(session, analysis_inputs.id)
    evidence_rows = repo.requirement_evidence_for_analysis(session, analysis_inputs.id)
    _, current_jd_digest = _jd_requirements_and_digest(analysis_inputs, requirements, evidence_rows)
    if current_jd_digest != snapshot_jd_digest:
        changed.append("jd_analysis_content_digest")
    if snapshot_rule != M3_RULE_VERSION:
        changed.append("rule_version")
    if snapshot_consumer != GAP_CONSUMER_VERSION:
        changed.append("gap_consumer_version")
    if changed:
        changed.sort(key=_FRESHNESS_ORDER.index)
        raise _err("analysis_input_stale", 409, details={"changed_inputs": changed})
    items = repo.items_for_analysis(session, target.id)
    recs = repo.recommendations_for_analysis(session, target.id)
    children = career_repo.revision_children(session, revision.id)
    profile_skills_by_id = {str(ps.id): ps for ps in children["profile_skills"]}
    _validate_analysis_integrity(
        target,
        snapshot,
        items,
        recs,
        jd_analysis=analysis_inputs,
        profile_skills_by_id=profile_skills_by_id,
    )
    now = _now()
    old_confirmed = [row for row in scope_rows if row.id != target.id and row.status == "confirmed"]
    for old in old_confirmed:
        old.status = "superseded"
        old.updated_at = _next_updated_at(old.updated_at)
    if old_confirmed:
        session.flush()
    target.status = "confirmed"
    target.confirmed_at = now
    target.updated_at = _next_updated_at(target.updated_at)
    session.flush()
    response = _summary_dto(target)
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="gap_analysis",
        resource_id=target.id,
        response_status=200,
        response_json=response,
    )
    return 200, response


# ---------------------------------------------------------------------------
# Reads
# ---------------------------------------------------------------------------


def _owner_analysis(session: Session, *, owner_id: str, gap_analysis_id: uuid.UUID) -> GapAnalysis:
    analysis = repo.get_gap_analysis_for_owner(
        session, owner_id=owner_id, gap_analysis_id=gap_analysis_id
    )
    if analysis is None:
        raise _err("gap_analysis_not_found", 404)
    return analysis


def _compute_freshness(
    session: Session, analysis: GapAnalysis, snapshot: dict[str, Any]
) -> dict[str, Any]:
    changed: list[str] = []
    revision = session.get(CareerProfileRevision, analysis.career_profile_revision_id)
    profile = session.get(CareerProfile, revision.profile_id) if revision is not None else None
    analysis_inputs = mapping_repo.get_analysis(session, analysis.jd_analysis_id)
    if (
        revision is None
        or profile is None
        or revision.status != "confirmed"
        or profile.status != "active"
    ):
        changed.append("profile_revision_status")
    if analysis_inputs is None or analysis_inputs.status != "confirmed":
        changed.append("jd_analysis_status")
    try:
        sets = mapping_repo.sets_for_analysis(session, analysis.jd_analysis_id)
        active = [item for item in sets if item.status == "active"]
        if (
            len(active) != 1
            or active[0].id != analysis.mapping_set_id
            or active[0].content_fingerprint != snapshot["mapping"]["mapping_content_fingerprint"]
        ):
            changed.append("mapping_version")
    except (KeyError, TypeError):
        changed.append("mapping_version")
    try:
        active_skills = mapping_repo.active_skills_ordered(session)
        current_hash = catalog_snapshot_hash(build_catalog_snapshot(active_skills))
        if current_hash != snapshot["mapping"]["catalog_snapshot_hash"]:
            changed.append("catalog_snapshot")
    except (KeyError, TypeError, SerializationError):
        changed.append("catalog_snapshot")
    if revision is not None:
        try:
            p2_rows = repo.p2_reference_rows_for_revision(session, revision.id)
            if _p2_reference_states(p2_rows) != snapshot["p2_reference_states"]:
                changed.append("p2_reference_states")
        except (AppError, KeyError, TypeError):
            changed.append("p2_reference_states")
    else:
        changed.append("p2_reference_states")
    if snapshot.get("rule_version") != M3_RULE_VERSION:
        changed.append("rule_version")
    if snapshot.get("gap_consumer_version") != GAP_CONSUMER_VERSION:
        changed.append("gap_consumer_version")
    if analysis_inputs is not None:
        try:
            requirements = mapping_repo.requirements_for_analysis(session, analysis_inputs.id)
            evidence_rows = repo.requirement_evidence_for_analysis(session, analysis_inputs.id)
            _, digest = _jd_requirements_and_digest(analysis_inputs, requirements, evidence_rows)
            if digest != snapshot["jd"]["jd_analysis_content_digest"]:
                changed.append("jd_analysis_content_digest")
        except (AppError, KeyError, TypeError):
            changed.append("jd_analysis_content_digest")
    else:
        changed.append("jd_analysis_content_digest")
    changed = sorted(set(changed), key=_FRESHNESS_ORDER.index)
    return {"matches_current_inputs": len(changed) == 0, "changed_inputs": changed}


def compute_gap_freshness(session: Session, analysis: GapAnalysis) -> dict[str, Any]:
    """Public wrapper (MVP CP reuse) over the M3 freshness computation."""
    snapshot_obj = analysis.input_snapshot_json
    if not isinstance(snapshot_obj, dict):
        raise _integrity()
    return _compute_freshness(session, analysis, cast(dict[str, Any], snapshot_obj))


def list_gap_analyses(
    session: Session,
    *,
    owner_id: str,
    career_profile_revision_id: uuid.UUID | None,
    jd_analysis_id: uuid.UUID | None,
    status: str | None,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    rows = repo.list_gap_analyses(
        session,
        owner_id=owner_id,
        career_profile_revision_id=career_profile_revision_id,
        jd_analysis_id=jd_analysis_id,
        status=status,
        limit=limit,
        offset=offset,
    )
    return {"items": [_summary_dto(row) for row in rows], "limit": limit, "offset": offset}


def get_gap_analysis_detail(
    session: Session,
    *,
    owner_id: str,
    gap_analysis_id: uuid.UUID,
    include_freshness: bool,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    analysis = _owner_analysis(session, owner_id=owner_id, gap_analysis_id=gap_analysis_id)
    all_items = repo.items_for_analysis(session, analysis.id)
    all_recommendations = repo.recommendations_for_analysis(session, analysis.id)
    page_items = all_items[offset : offset + limit]
    page_ids = {item.id for item in page_items}
    page_recommendations = [rec for rec in all_recommendations if rec.item_id in page_ids]
    result: dict[str, Any] = {
        "analysis": _summary_dto(analysis),
        "summary": analysis.summary_json,
        "items": [_item_dto(item) for item in page_items],
        "recommendations": [_recommendation_dto(rec) for rec in page_recommendations],
        "limit": limit,
        "offset": offset,
    }
    if include_freshness:
        result["freshness"] = _compute_freshness(session, analysis, analysis.input_snapshot_json)
    return result


def list_gap_items(
    session: Session,
    *,
    owner_id: str,
    gap_analysis_id: uuid.UUID,
    item_kind: str | None,
    requirement_id: uuid.UUID | None,
    include_rejected_history: bool,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    analysis = _owner_analysis(session, owner_id=owner_id, gap_analysis_id=gap_analysis_id)
    items = repo.items_for_analysis(session, analysis.id)
    if item_kind is not None:
        items = [item for item in items if item.item_kind == item_kind]
    if requirement_id is not None:
        items = [item for item in items if item.requirement_id == requirement_id]
    page = items[offset : offset + limit]
    rejected_by_req: dict[str, list[dict[str, Any]]] = {}
    if include_rejected_history:
        snapshot_obj = analysis.input_snapshot_json
        if not isinstance(snapshot_obj, dict):
            raise _integrity()
        snapshot = cast(dict[str, Any], snapshot_obj)
        mapping_obj = snapshot["mapping"]
        if not isinstance(mapping_obj, dict):
            raise _integrity()
        rejected_rows = mapping_obj["rejected_candidates"]
        if not isinstance(rejected_rows, list):
            raise _integrity()
        for rejected in rejected_rows:
            rejected_by_req.setdefault(str(rejected["requirement_id"]), []).append(rejected)
    dtos = []
    for item in page:
        dto = _item_dto(item)
        if include_rejected_history:
            dto["rejected_candidates"] = rejected_by_req.get(str(item.requirement_id), [])
        dtos.append(dto)
    return {"items": dtos, "limit": limit, "offset": offset}


def list_gap_recommendations(
    session: Session,
    *,
    owner_id: str,
    gap_analysis_id: uuid.UUID,
    recommendation_kind: str | None,
    priority: str | None,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    analysis = _owner_analysis(session, owner_id=owner_id, gap_analysis_id=gap_analysis_id)
    recs = repo.recommendations_for_analysis(session, analysis.id)
    if recommendation_kind is not None:
        recs = [rec for rec in recs if rec.recommendation_kind == recommendation_kind]
    if priority is not None:
        recs = [rec for rec in recs if rec.priority == priority]
    page = recs[offset : offset + limit]
    return {
        "items": [_recommendation_dto(rec) for rec in page],
        "limit": limit,
        "offset": offset,
    }


def get_gap_snapshot(
    session: Session,
    *,
    owner_id: str,
    gap_analysis_id: uuid.UUID,
) -> dict[str, Any]:
    analysis = _owner_analysis(session, owner_id=owner_id, gap_analysis_id=gap_analysis_id)
    return {
        "gap_analysis_id": str(analysis.id),
        "input_fingerprint": analysis.input_fingerprint,
        "input_snapshot_json": analysis.input_snapshot_json,
    }
