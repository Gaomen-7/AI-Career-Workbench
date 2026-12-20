"""M3 deterministic gap rules (D03 §6, m3-rules-1.0).

Pure functions over snapshot projections: requirement thresholds, level
priority per dimension, evidence sufficiency two-axis summary, item
classification, recommendation mapping and summary aggregation. No LLM,
no numeric confidence, no time-order dependence.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

M3_RULE_VERSION = "m3-rules-1.0"
GAP_CONSUMER_VERSION = "m3-input.v1"
SUMMARY_SCHEMA_VERSION = "m3.summary.v1"

ITEM_KINDS: tuple[str, ...] = (
    "no_gap",
    "skill_gap",
    "evidence_gap",
    "info_unknown",
    "requirement_unresolved",
)
RESOLUTION_STATUSES: tuple[str, ...] = ("matched", "rejected_only", "ambiguous", "unmapped")
FACT_VALIDITY_KEYS: tuple[str, ...] = (
    "valid",
    "unverified",
    "rejected",
    "stale",
    "not_applicable",
    "unknown",
)
SUPPORT_LIMIT_KEYS: tuple[str, ...] = (
    "context_only",
    "agent_reported_not_user_attribution",
    "git_metadata_no_user_attribution",
    "system_verified_fact_only",
    "unknown_source_not_attributed",
    "evidence_rejected",
    "evidence_stale",
    "unknown_fact_validity",
)
RECOMMENDATION_KINDS: dict[str, str] = {
    "skill_gap": "develop_skill_and_evidence",
    "evidence_gap": "provide_supporting_evidence",
    "info_unknown": "declare_or_assess_skill",
    "requirement_unresolved": "complete_skill_mapping",
}
RECOMMENDATION_KIND_VALUES: tuple[str, ...] = (
    "develop_skill_and_evidence",
    "provide_supporting_evidence",
    "declare_or_assess_skill",
    "complete_skill_mapping",
)
LEVEL_SOURCES: tuple[str, ...] = (
    "manual_review",
    "rule_based",
    "self_declared",
    "self_assessed",
)

_THRESHOLDS: dict[tuple[str, str], tuple[int, int, str]] = {
    ("required", "critical"): (3, 4, "hard"),
    ("required", "high"): (3, 3, "hard"),
    ("required", "medium"): (2, 2, "hard"),
    ("required", "low"): (1, 1, "hard"),
    ("required", "unknown"): (2, 2, "hard"),
    ("preferred", "critical"): (2, 3, "soft"),
    ("preferred", "high"): (2, 2, "soft"),
    ("preferred", "medium"): (1, 1, "soft"),
    ("preferred", "low"): (1, 1, "soft"),
    ("preferred", "unknown"): (1, 1, "soft"),
}


def thresholds_for(requirement_type: str, importance: str) -> tuple[int, int, str]:
    if requirement_type == "unspecified":
        return (1, 1, "informational")
    return _THRESHOLDS[(requirement_type, importance)]


def priority_for(requirement_type: str, importance: str) -> str:
    if requirement_type == "required":
        if importance in ("critical", "high"):
            return "high"
        return "medium"
    if requirement_type == "preferred":
        if importance in ("critical", "high"):
            return "medium"
    return "low"


def _dimension_evaluation(
    *,
    required_level: int,
    candidate_levels: dict[str, int | None],
    has_profile_skill: bool,
) -> dict[str, Any]:
    known_level: int | None = None
    level_source: str | None = None
    for source in LEVEL_SOURCES:
        value = candidate_levels.get(source)
        if value is not None:
            known_level = value
            level_source = source
            break
    if known_level is None:
        status = "unknown"
    elif known_level < required_level:
        status = "below"
    else:
        status = "met"
    candidates = (
        [{"source": source, "level": candidate_levels.get(source)} for source in LEVEL_SOURCES]
        if has_profile_skill
        else []
    )
    return {
        "known_level": known_level,
        "level_source": level_source,
        "required_level": required_level,
        "status": status,
        "candidates": candidates,
    }


def evaluate_levels(
    *,
    has_profile_skill: bool,
    assessments: Sequence[dict[str, Any]],
    self_assessed_theory: int | None,
    self_assessed_practice: int | None,
    required_theory: int,
    required_practice: int,
    profile_skill_id: str | None,
) -> dict[str, Any]:
    """assessments items: {origin, theory, practice}; origin in three values."""
    by_origin: dict[str, dict[str, Any] | None] = {
        "manual_review": None,
        "rule_based": None,
        "self_declared": None,
    }
    for item in assessments:
        origin = item.get("origin")
        if origin not in by_origin:
            continue
        by_origin[origin] = item

    def levels(dimension: str, profile_attr: int | None) -> dict[str, int | None]:
        result: dict[str, int | None] = {}
        for origin in ("manual_review", "rule_based", "self_declared"):
            item = by_origin.get(origin)
            result[origin] = item.get(dimension) if isinstance(item, dict) else None
        result["self_assessed"] = profile_attr if has_profile_skill else None
        return result

    if not has_profile_skill:
        return {
            "theory": _dimension_evaluation(
                required_level=required_theory,
                candidate_levels={source: None for source in LEVEL_SOURCES},
                has_profile_skill=False,
            ),
            "practice": _dimension_evaluation(
                required_level=required_practice,
                candidate_levels={source: None for source in LEVEL_SOURCES},
                has_profile_skill=False,
            ),
            "profile_skill_ref": None,
        }
    return {
        "theory": _dimension_evaluation(
            required_level=required_theory,
            candidate_levels=levels("theory", self_assessed_theory),
            has_profile_skill=True,
        ),
        "practice": _dimension_evaluation(
            required_level=required_practice,
            candidate_levels=levels("practice", self_assessed_practice),
            has_profile_skill=True,
        ),
        "profile_skill_ref": profile_skill_id,
    }


def empty_evidence_summary() -> dict[str, Any]:
    return {
        "supporting_count": 0,
        "total_evidence_count": 0,
        "sufficient": False,
        "fact_validity_counts": {key: 0 for key in FACT_VALIDITY_KEYS},
        "attribution_qualified_counts": {"true": 0, "false": 0},
        "support_limit_reason_counts": {key: 0 for key in SUPPORT_LIMIT_KEYS},
        "evidence_items": [],
    }


def evaluate_evidence_summary(
    *, has_profile_skill: bool, p2_reference_states: Sequence[dict[str, Any]]
) -> dict[str, Any]:
    if not has_profile_skill:
        return empty_evidence_summary()
    ordered = sorted(
        p2_reference_states,
        key=lambda item: (str(item["evidence_kind"]), str(item["career_skill_evidence_id"])),
    )
    summary = empty_evidence_summary()
    items: list[dict[str, Any]] = []
    for state in ordered:
        item = {
            "career_skill_evidence_id": str(state["career_skill_evidence_id"]),
            "evidence_kind": state["evidence_kind"],
            "evidence_channel": state["evidence_channel"],
            "engineering_evidence_id": state["engineering_evidence_id"],
            "project_contribution_id": state["project_contribution_id"],
            "support_role": state["support_role"],
            "p2_source_type": state["p2_source_type"],
            "referenced_fact_verification": state["referenced_fact_verification"],
            "referenced_fact_validity": state["referenced_fact_validity"],
            "fact_valid_for_support": bool(state["fact_valid_for_support"]),
            "user_attribution_qualified": bool(state["user_attribution_qualified"]),
            "attribution_basis": state["attribution_basis"],
            "counts_as_capability_support": bool(state["counts_as_capability_support"]),
            "support_limit_reason": state["support_limit_reason"],
        }
        items.append(item)
        if item["counts_as_capability_support"]:
            summary["supporting_count"] += 1
        summary["fact_validity_counts"][item["referenced_fact_validity"]] += 1
        summary["attribution_qualified_counts"][
            "true" if item["user_attribution_qualified"] else "false"
        ] += 1
        reason = item["support_limit_reason"]
        if reason is not None:
            summary["support_limit_reason_counts"][reason] += 1
    summary["total_evidence_count"] = len(items)
    summary["sufficient"] = summary["supporting_count"] >= 1
    summary["evidence_items"] = items
    return summary


def classify_item(
    *,
    has_profile_skill: bool,
    level_evaluation: dict[str, Any],
    evidence_summary: dict[str, Any],
) -> tuple[str, str]:
    if not has_profile_skill:
        return "info_unknown", "info_unknown_no_declaration"
    theory = level_evaluation["theory"]["status"]
    practice = level_evaluation["practice"]["status"]
    if theory == "below" or practice == "below":
        return "skill_gap", "skill_gap_below_threshold"
    if theory == "unknown" or practice == "unknown":
        return "info_unknown", "info_unknown_level_missing"
    if not evidence_summary["sufficient"]:
        return "evidence_gap", "evidence_gap_no_supporting_evidence"
    return "no_gap", "no_gap_sufficient"


def rule_trace_for(item_kind: str) -> list[str]:
    step = {
        "info_unknown": "STEP-1",
        "skill_gap": "STEP-2",
        "evidence_gap": "STEP-4",
        "no_gap": "STEP-5",
        "requirement_unresolved": "UNRESOLVED",
    }[item_kind]
    return [f"{M3_RULE_VERSION}/ITEM-CLASS/{step}"]


def compute_summary(
    *,
    requirement_count: int,
    resolutions: Sequence[dict[str, Any]],
    items: Sequence[dict[str, Any]],
    recommendations: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    matched = sum(1 for r in resolutions if r["resolution_status"] == "matched")
    rejected_only = sum(1 for r in resolutions if r["resolution_status"] == "rejected_only")
    ambiguous = sum(1 for r in resolutions if r["resolution_status"] == "ambiguous")
    unmapped = sum(1 for r in resolutions if r["resolution_status"] == "unmapped")
    unresolved = rejected_only + ambiguous + unmapped
    item_counts = {kind: 0 for kind in ITEM_KINDS}
    gap_requirements: set[str] = set()
    for item in items:
        item_counts[item["item_kind"]] += 1
        if item["item_kind"] in ("skill_gap", "evidence_gap", "info_unknown"):
            gap_requirements.add(str(item["requirement_id"]))
    recommendation_counts = {kind: 0 for kind in RECOMMENDATION_KIND_VALUES}
    for rec in recommendations:
        recommendation_counts[rec["recommendation_kind"]] += 1
    summary = {
        "schema_version": SUMMARY_SCHEMA_VERSION,
        "requirement_count": requirement_count,
        "matched_requirement_count": matched,
        "unresolved_requirement_count": unresolved,
        "rejected_only_count": rejected_only,
        "ambiguous_count": ambiguous,
        "unmapped_count": unmapped,
        "item_counts": item_counts,
        "item_total": len(items),
        "recommendation_counts": recommendation_counts,
        "recommendation_total": len(recommendations),
        "requirements_with_gap_item_count": len(gap_requirements),
    }
    validate_summary(summary)
    return summary


def validate_summary(summary: dict[str, Any]) -> None:
    requirement_count = int(summary["requirement_count"])
    matched = int(summary["matched_requirement_count"])
    unresolved = int(summary["unresolved_requirement_count"])
    item_counts = summary["item_counts"]
    recommendation_counts = summary["recommendation_counts"]
    if matched + unresolved != requirement_count:
        raise ValueError("summary_identity_matched")
    if unresolved != int(summary["rejected_only_count"]) + int(summary["ambiguous_count"]) + int(
        summary["unmapped_count"]
    ):
        raise ValueError("summary_identity_unresolved")
    if int(item_counts["requirement_unresolved"]) != unresolved:
        raise ValueError("summary_identity_items_unresolved")
    if int(summary["item_total"]) != sum(int(v) for v in item_counts.values()):
        raise ValueError("summary_identity_item_total")
    if int(summary["recommendation_total"]) != sum(int(v) for v in recommendation_counts.values()):
        raise ValueError("summary_identity_recommendation_total")
    if int(summary["recommendation_total"]) != int(summary["item_total"]) - int(
        item_counts["no_gap"]
    ):
        raise ValueError("summary_identity_recommendation_coverage")
