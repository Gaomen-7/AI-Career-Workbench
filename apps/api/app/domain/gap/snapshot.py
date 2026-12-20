"""M3 input snapshot projection, schema validation and fingerprint (D03 §4.4, §5)."""

from __future__ import annotations

import re
import uuid
from typing import Any

from app.core.canonical import sha256_hex
from app.domain.gap.rules import GAP_CONSUMER_VERSION, M3_RULE_VERSION

M3_INPUT_SNAPSHOT_SCHEMA_VERSION = "m3.input_snapshot.v1"
M3_INPUT_SCHEMA_VERSION = "m3.input.v1"
P2_REFERENCE_STATES_SORTED_BY = [
    "profile_skill_id",
    "evidence_kind",
    "career_skill_evidence_id",
]
DATE_CONTEXT_SORTED_BY = ["record_type", "sort_order", "id"]
REQUIREMENTS_SORTED_BY = ["sort_order", "capability_key", "id"]
REQUIREMENTS_EVIDENCE_SORTED_BY = [
    "requirement_id",
    "segment_id",
    "start_offset",
    "end_offset",
]
RESOLUTION_SORTED_BY = ["jd.requirements stable order"]
REJECTED_SORTED_BY = [
    "requirement stable order",
    "skill_id NULLS FIRST",
    "match_method",
    "skill_key NULLS FIRST",
]

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


def _uuid_str(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        return str(uuid.UUID(value)) == value.lower()
    except ValueError:
        return False


def _hex64(value: object) -> bool:
    return isinstance(value, str) and bool(_HEX64_RE.match(value))


def _date_or_none(value: object) -> bool:
    if value is None:
        return True
    if not isinstance(value, str) or not _DATE_RE.match(value):
        return False
    try:
        from datetime import date

        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def _require_keys(obj: object, keys: set[str], label: str) -> dict[str, Any]:
    if not isinstance(obj, dict):
        raise ValueError(f"snapshot {label} must be object")
    if set(obj) != keys:
        raise ValueError(f"snapshot {label} keys")
    return obj


def digest_jd_analysis_content(
    *,
    analysis_schema_version: str,
    analysis_taxonomy_version: str,
    summary_json: object,
    unknowns_json: object,
    requirements: list[dict[str, Any]],
) -> str:
    obj = {
        "schema_version": analysis_schema_version,
        "taxonomy_version": analysis_taxonomy_version,
        "summary_json": summary_json,
        "unknowns_json": unknowns_json,
        "requirements": requirements,
        "requirements_sorted_by": list(REQUIREMENTS_SORTED_BY),
        "requirements_evidence_sorted_by": list(REQUIREMENTS_EVIDENCE_SORTED_BY),
    }
    return sha256_hex(obj)


def digest_rejected_candidates_projection(
    rejected_candidates: list[dict[str, Any]],
) -> str:
    projected = [
        {key: value for key, value in item.items() if key != "reviewed_at"}
        for item in rejected_candidates
    ]
    return sha256_hex(projected)


def fingerprint_object_from_snapshot(snapshot: dict[str, Any]) -> dict[str, Any]:
    career = snapshot["career_profile"]
    jd = snapshot["jd"]
    mapping = snapshot["mapping"]
    return {
        "schema_version": M3_INPUT_SCHEMA_VERSION,
        "gap_consumer_version": snapshot["gap_consumer_version"],
        "rule_version": snapshot["rule_version"],
        "career_profile": {
            "career_profile_revision_id": career["career_profile_revision_id"],
            "profile_id": career["profile_id"],
            "revision_version": career["revision_version"],
            "content_fingerprint": career["content_fingerprint"],
            "m1_schema_version": career["m1_schema_version"],
        },
        "jd": {
            "job_revision_id": jd["job_revision_id"],
            "job_revision_version": jd["job_revision_version"],
            "job_revision_content_hash": jd["job_revision_content_hash"],
            "jd_analysis_id": jd["jd_analysis_id"],
            "jd_analysis_version": jd["jd_analysis_version"],
            "jd_analysis_schema_version": jd["jd_analysis_schema_version"],
            "jd_analysis_taxonomy_version": jd["jd_analysis_taxonomy_version"],
            "jd_analysis_content_digest": jd["jd_analysis_content_digest"],
        },
        "mapping": {
            "mapping_set_id": mapping["mapping_set_id"],
            "mapping_set_version": mapping["mapping_set_version"],
            "mapping_set_status": mapping["mapping_set_status"],
            "mapping_content_fingerprint": mapping["mapping_content_fingerprint"],
            "mapping_rule_version": mapping["mapping_rule_version"],
            "skill_taxonomy_version": mapping["skill_taxonomy_version"],
            "catalog_snapshot_hash": mapping["catalog_snapshot_hash"],
            "catalog_snapshot_schema_version": mapping["catalog_snapshot_schema_version"],
            "catalog_skills_consumed_digest": sha256_hex(mapping["catalog_skills_consumed"]),
            "requirements_resolution_digest": sha256_hex(mapping["requirements_resolution"]),
            "rejected_candidates_digest": digest_rejected_candidates_projection(
                mapping["rejected_candidates"]
            ),
        },
        "p2_reference_states": snapshot["p2_reference_states"],
        "p2_reference_states_sorted_by": list(P2_REFERENCE_STATES_SORTED_BY),
        "date_context_digest": sha256_hex(snapshot["date_context"]),
    }


def input_fingerprint_from_snapshot(snapshot: dict[str, Any]) -> str:
    return sha256_hex(fingerprint_object_from_snapshot(snapshot))


def build_snapshot_shell(
    *,
    career_profile: dict[str, Any],
    jd: dict[str, Any],
    mapping: dict[str, Any],
    p2_reference_states: list[dict[str, Any]],
    date_context: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "schema_version": M3_INPUT_SNAPSHOT_SCHEMA_VERSION,
        "gap_consumer_version": GAP_CONSUMER_VERSION,
        "rule_version": M3_RULE_VERSION,
        "career_profile": career_profile,
        "jd": jd,
        "mapping": mapping,
        "p2_reference_states": p2_reference_states,
        "p2_reference_states_sorted_by": list(P2_REFERENCE_STATES_SORTED_BY),
        "date_context": date_context,
    }


def validate_snapshot_schema(snapshot: object) -> dict[str, Any]:
    """Strict fixed-key / fixed-ordering validation of m3.input_snapshot.v1."""
    if not isinstance(snapshot, dict):
        raise ValueError("snapshot must be object")
    _require_keys(
        snapshot,
        {
            "schema_version",
            "gap_consumer_version",
            "rule_version",
            "career_profile",
            "jd",
            "mapping",
            "p2_reference_states",
            "p2_reference_states_sorted_by",
            "date_context",
        },
        "root",
    )
    if snapshot["schema_version"] != M3_INPUT_SNAPSHOT_SCHEMA_VERSION:
        raise ValueError("snapshot schema_version")
    if snapshot["gap_consumer_version"] != GAP_CONSUMER_VERSION:
        raise ValueError("snapshot gap_consumer_version")
    if snapshot["rule_version"] != M3_RULE_VERSION:
        raise ValueError("snapshot rule_version")
    if snapshot["p2_reference_states_sorted_by"] != P2_REFERENCE_STATES_SORTED_BY:
        raise ValueError("snapshot p2 sorted_by")

    career = _require_keys(
        snapshot["career_profile"],
        {
            "career_profile_revision_id",
            "profile_id",
            "revision_version",
            "content_fingerprint",
            "m1_schema_version",
            "reference_kind",
        },
        "career_profile",
    )
    if not _uuid_str(career["career_profile_revision_id"]) or not _uuid_str(career["profile_id"]):
        raise ValueError("career_profile ids")
    if not isinstance(career["revision_version"], int) or isinstance(
        career["revision_version"], bool
    ):
        raise ValueError("career_profile revision_version")
    if not _hex64(career["content_fingerprint"]):
        raise ValueError("career_profile content_fingerprint")
    if career["reference_kind"] != "immutable_revision":
        raise ValueError("career_profile reference_kind")

    jd = _require_keys(
        snapshot["jd"],
        {
            "job_revision_id",
            "job_revision_version",
            "job_revision_content_hash",
            "jd_analysis_id",
            "jd_analysis_version",
            "jd_analysis_schema_version",
            "jd_analysis_taxonomy_version",
            "jd_analysis_content_digest",
            "requirements",
            "requirements_sorted_by",
            "requirements_evidence_sorted_by",
        },
        "jd",
    )
    if not _uuid_str(jd["job_revision_id"]) or not _uuid_str(jd["jd_analysis_id"]):
        raise ValueError("jd ids")
    if not _hex64(jd["job_revision_content_hash"]) or not _hex64(jd["jd_analysis_content_digest"]):
        raise ValueError("jd hashes")
    if jd["requirements_sorted_by"] != REQUIREMENTS_SORTED_BY:
        raise ValueError("jd requirements_sorted_by")
    if jd["requirements_evidence_sorted_by"] != REQUIREMENTS_EVIDENCE_SORTED_BY:
        raise ValueError("jd evidence sorted_by")
    requirements = jd["requirements"]
    if not isinstance(requirements, list):
        raise ValueError("jd requirements")
    req_ids: list[str] = []
    previous_req_key: tuple[int, str, str] | None = None
    for req in requirements:
        req = _require_keys(
            req,
            {
                "id",
                "capability_key",
                "name",
                "category",
                "description",
                "technologies",
                "requirement_type",
                "requirement_type_source",
                "importance",
                "source_type",
                "reasoning_summary",
                "sort_order",
                "evidence",
            },
            "requirement",
        )
        if not _uuid_str(req["id"]):
            raise ValueError("requirement id")
        if req["requirement_type"] not in ("required", "preferred", "unspecified"):
            raise ValueError("requirement type")
        if req["requirement_type_source"] not in ("explicit", "inferred"):
            raise ValueError("requirement type source")
        if req["importance"] not in ("critical", "high", "medium", "low", "unknown"):
            raise ValueError("requirement importance")
        if req["source_type"] not in ("explicit", "inferred"):
            raise ValueError("requirement source_type")
        if not isinstance(req["sort_order"], int) or isinstance(req["sort_order"], bool):
            raise ValueError("requirement sort_order")
        if not isinstance(req["technologies"], list) or not all(
            isinstance(t, str) for t in req["technologies"]
        ):
            raise ValueError("requirement technologies")
        if not isinstance(req["evidence"], list):
            raise ValueError("requirement evidence")
        prev_ev: tuple[str, int, int] | None = None
        for ev in req["evidence"]:
            ev = _require_keys(
                ev,
                {"segment_id", "source_quote", "start_offset", "end_offset"},
                "requirement evidence",
            )
            if not isinstance(ev["segment_id"], str) or not isinstance(ev["source_quote"], str):
                raise ValueError("evidence strings")
            if not isinstance(ev["start_offset"], int) or not isinstance(ev["end_offset"], int):
                raise ValueError("evidence offsets")
            ev_key = (ev["segment_id"], ev["start_offset"], ev["end_offset"])
            if prev_ev is not None and ev_key < prev_ev:
                raise ValueError("evidence ordering")
            prev_ev = ev_key
        req_key = (req["sort_order"], req["capability_key"], req["id"])
        if previous_req_key is not None and req_key < previous_req_key:
            raise ValueError("requirement ordering")
        previous_req_key = req_key
        req_ids.append(req["id"])
    if len(req_ids) != len(set(req_ids)):
        raise ValueError("duplicate requirement ids")

    mapping = _require_keys(
        snapshot["mapping"],
        {
            "mapping_set_id",
            "mapping_set_version",
            "mapping_set_status",
            "mapping_content_fingerprint",
            "mapping_rule_version",
            "skill_taxonomy_version",
            "catalog_snapshot_hash",
            "catalog_snapshot_schema_version",
            "catalog_snapshot_ref",
            "catalog_skills_consumed",
            "requirements_resolution",
            "rejected_candidates",
            "requirements_resolution_sorted_by",
            "rejected_candidates_sorted_by",
        },
        "mapping",
    )
    if not _uuid_str(mapping["mapping_set_id"]):
        raise ValueError("mapping set id")
    if mapping["mapping_set_status"] != "active":
        raise ValueError("mapping set status")
    if not _hex64(mapping["mapping_content_fingerprint"]) or not _hex64(
        mapping["catalog_snapshot_hash"]
    ):
        raise ValueError("mapping hashes")
    if mapping["catalog_snapshot_schema_version"] != "m2.catalog_snapshot.v1":
        raise ValueError("catalog schema_version")
    if mapping["requirements_resolution_sorted_by"] != RESOLUTION_SORTED_BY:
        raise ValueError("resolution sorted_by")
    if mapping["rejected_candidates_sorted_by"] != REJECTED_SORTED_BY:
        raise ValueError("rejected sorted_by")
    ref = _require_keys(
        mapping["catalog_snapshot_ref"],
        {"mapping_set_id", "mapping_set_version", "catalog_snapshot_hash"},
        "catalog_snapshot_ref",
    )
    if (
        ref["mapping_set_id"] != mapping["mapping_set_id"]
        or ref["mapping_set_version"] != mapping["mapping_set_version"]
        or ref["catalog_snapshot_hash"] != mapping["catalog_snapshot_hash"]
    ):
        raise ValueError("catalog_snapshot_ref mismatch")
    skills = mapping["catalog_skills_consumed"]
    if not isinstance(skills, list):
        raise ValueError("catalog_skills_consumed")
    skill_ids: set[str] = set()
    prev_skill_key: tuple[str, str] | None = None
    for skill in skills:
        skill = _require_keys(
            skill,
            {
                "id",
                "skill_key",
                "name",
                "aliases",
                "aliases_normalized",
                "category",
                "origin",
                "taxonomy_version",
                "status",
            },
            "catalog skill",
        )
        if not _uuid_str(skill["id"]):
            raise ValueError("catalog skill id")
        if not isinstance(skill["name"], str) or not isinstance(skill["skill_key"], str):
            raise ValueError("catalog skill strings")
        if not isinstance(skill["aliases"], list) or not isinstance(
            skill["aliases_normalized"], list
        ):
            raise ValueError("catalog skill aliases")
        if skill["origin"] not in ("seed", "user_created"):
            raise ValueError("catalog skill origin")
        if skill["status"] != "active":
            raise ValueError("catalog skill status")
        skill_key = (skill["skill_key"], skill["id"])
        if prev_skill_key is not None and skill_key < prev_skill_key:
            raise ValueError("catalog skill ordering")
        prev_skill_key = skill_key
        skill_ids.add(skill["id"])
    if len(skill_ids) != len(skills):
        raise ValueError("duplicate catalog skills")

    resolutions = mapping["requirements_resolution"]
    if not isinstance(resolutions, list) or len(resolutions) != len(req_ids):
        raise ValueError("requirements_resolution")
    req_order = {req_id: index for index, req_id in enumerate(req_ids)}
    seen_res: list[str] = []
    for res in resolutions:
        res = _require_keys(
            res,
            {"requirement_id", "resolution_status", "effective_mappings"},
            "resolution",
        )
        if res["requirement_id"] not in req_order:
            raise ValueError("resolution requirement ref")
        if res["resolution_status"] not in (
            "matched",
            "rejected_only",
            "ambiguous",
            "unmapped",
        ):
            raise ValueError("resolution status")
        if not isinstance(res["effective_mappings"], list):
            raise ValueError("effective_mappings")
        seen_res.append(res["requirement_id"])
        prev_eff: tuple[str, str] | None = None
        for eff in res["effective_mappings"]:
            eff = _require_keys(
                eff,
                {
                    "skill_id",
                    "skill_key",
                    "name",
                    "category",
                    "taxonomy_version",
                    "match_method",
                    "confidence",
                    "review_status",
                },
                "effective mapping",
            )
            if eff["skill_id"] not in skill_ids:
                raise ValueError("effective skill ref")
            if eff["review_status"] not in ("not_required", "approved"):
                raise ValueError("effective review_status")
            if eff["confidence"] not in ("high", "medium"):
                raise ValueError("effective confidence")
            eff_key = (eff["skill_key"], eff["skill_id"])
            if prev_eff is not None and eff_key < prev_eff:
                raise ValueError("effective mapping ordering")
            prev_eff = eff_key
        if res["resolution_status"] == "matched":
            if not res["effective_mappings"]:
                raise ValueError("matched without effective mappings")
        elif res["effective_mappings"]:
            raise ValueError("unresolved with effective mappings")
    if seen_res != req_ids:
        raise ValueError("resolution ordering")

    rejected_rows = mapping["rejected_candidates"]
    if not isinstance(rejected_rows, list):
        raise ValueError("rejected_candidates")
    prev_rej: tuple[int, int, str, str, int, str] | None = None
    for rej in rejected_rows:
        rej = _require_keys(
            rej,
            {
                "requirement_id",
                "resolution_status",
                "mapping_status",
                "skill_id",
                "skill_key",
                "name",
                "match_method",
                "confidence",
                "review_status",
                "taxonomy_version",
                "mapping_rule_version",
                "candidates_json",
                "match_basis_json",
                "reviewed_at",
                "review_note",
            },
            "rejected candidate",
        )
        if rej["requirement_id"] not in req_order or rej["resolution_status"] not in (
            "matched",
            "rejected_only",
            "ambiguous",
            "unmapped",
        ):
            raise ValueError("rejected requirement")
        if rej["mapping_status"] not in ("mapped", "ambiguous"):
            raise ValueError("rejected mapping_status")
        if rej["review_status"] != "rejected":
            raise ValueError("rejected review_status")
        if rej["confidence"] not in ("medium", "low"):
            raise ValueError("rejected confidence")
        if rej["skill_id"] is not None:
            if rej["skill_id"] not in skill_ids:
                raise ValueError("rejected skill ref")
            if rej["skill_key"] != next(
                (s["skill_key"] for s in skills if s["id"] == rej["skill_id"]), None
            ):
                raise ValueError("rejected skill key")
        if rej["mapping_status"] == "mapped" and rej["skill_id"] is None:
            raise ValueError("rejected mapped without skill")
        if rej["mapping_status"] == "ambiguous" and rej["skill_id"] is not None:
            raise ValueError("rejected ambiguous with skill")
        if not isinstance(rej["candidates_json"], list) or not isinstance(
            rej["match_basis_json"], dict
        ):
            raise ValueError("rejected json")
        if rej["review_note"] is not None and (
            not isinstance(rej["review_note"], str) or len(rej["review_note"]) > 500
        ):
            raise ValueError("rejected note")
        rej_key = (
            req_order[rej["requirement_id"]],
            0 if rej["skill_id"] is None else 1,
            rej["skill_id"] or "",
            rej["match_method"],
            0 if rej["skill_key"] is None else 1,
            rej["skill_key"] or "",
        )
        if prev_rej is not None and rej_key < prev_rej:
            raise ValueError("rejected ordering")
        prev_rej = rej_key

    p2_states = snapshot["p2_reference_states"]
    if not isinstance(p2_states, list):
        raise ValueError("p2_reference_states")
    prev_p2: tuple[str, str, str] | None = None
    for state in p2_states:
        state = _require_keys(
            state,
            {
                "career_skill_evidence_id",
                "profile_skill_id",
                "evidence_kind",
                "engineering_evidence_id",
                "project_contribution_id",
                "support_role",
                "evidence_channel",
                "p2_source_type",
                "referenced_fact_verification",
                "referenced_fact_validity",
                "fact_valid_for_support",
                "user_attribution_qualified",
                "attribution_basis",
                "counts_as_capability_support",
                "support_limit_reason",
            },
            "p2 state",
        )
        if not _uuid_str(state["career_skill_evidence_id"]) or not _uuid_str(
            state["profile_skill_id"]
        ):
            raise ValueError("p2 ids")
        if state["evidence_kind"] not in (
            "engineering_evidence",
            "project_contribution",
            "self_declaration",
            "education_record",
            "work_experience_record",
            "external_material",
        ):
            raise ValueError("p2 evidence_kind")
        if state["support_role"] not in ("primary", "supporting", "context"):
            raise ValueError("p2 support_role")
        for bool_key in (
            "fact_valid_for_support",
            "user_attribution_qualified",
            "counts_as_capability_support",
        ):
            if not isinstance(state[bool_key], bool):
                raise ValueError("p2 bool")
        if state["counts_as_capability_support"] != (
            state["support_role"] in ("primary", "supporting")
            and state["user_attribution_qualified"]
            and state["fact_valid_for_support"]
        ):
            raise ValueError("p2 support invariant")
        if state["counts_as_capability_support"] and state["support_limit_reason"] is not None:
            raise ValueError("p2 limit invariant")
        if not state["counts_as_capability_support"] and state["support_limit_reason"] is None:
            raise ValueError("p2 limit invariant")
        p2_key = (
            state["profile_skill_id"],
            state["evidence_kind"],
            state["career_skill_evidence_id"],
        )
        if prev_p2 is not None and p2_key < prev_p2:
            raise ValueError("p2 ordering")
        prev_p2 = p2_key

    date_context = snapshot["date_context"]
    if not isinstance(date_context, list):
        raise ValueError("date_context")
    prev_date: tuple[str, int, str] | None = None
    for entry in date_context:
        entry = _require_keys(
            entry,
            {
                "record_type",
                "record_id",
                "sort_order",
                "start_date",
                "start_date_precision",
                "end_date",
                "end_date_precision",
                "is_current",
                "target_date",
                "target_date_precision",
                "date_order_status",
                "date_order_reason",
            },
            "date_context entry",
        )
        if entry["record_type"] not in (
            "education_record",
            "work_experience_record",
            "career_goal",
        ):
            raise ValueError("date record_type")
        if not _uuid_str(entry["record_id"]) or not isinstance(entry["sort_order"], int):
            raise ValueError("date ids")
        if not isinstance(entry["is_current"], bool):
            raise ValueError("date is_current")
        for key in ("start_date", "end_date", "target_date"):
            if not _date_or_none(entry[key]):
                raise ValueError("date format")
        for key in (
            "start_date_precision",
            "end_date_precision",
            "target_date_precision",
        ):
            if entry[key] not in (None, "day", "month"):
                raise ValueError("date precision")
        if entry["date_order_status"] not in (
            None,
            "definite_valid",
            "indeterminate",
            "open_ended",
            "not_comparable",
        ):
            raise ValueError("date status")
        if entry["date_order_reason"] not in (
            None,
            "missing_start",
            "end_unknown",
            "current_no_end",
            "precision_overlap",
        ):
            raise ValueError("date reason")
        date_key = (entry["record_type"], entry["sort_order"], entry["record_id"])
        if prev_date is not None and date_key < prev_date:
            raise ValueError("date ordering")
        prev_date = date_key
    return snapshot
