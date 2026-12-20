"""P3.1 WP3 M3 pure rule/snapshot/fingerprint unit tests (no DB)."""

from __future__ import annotations

import copy
import hashlib

import pytest

from app.core.canonical import sha256_hex
from app.domain.gap.rules import (
    GAP_CONSUMER_VERSION,
    M3_RULE_VERSION,
    classify_item,
    compute_summary,
    evaluate_evidence_summary,
    evaluate_levels,
    priority_for,
    thresholds_for,
    validate_summary,
)
from app.domain.gap.snapshot import (
    M3_INPUT_SCHEMA_VERSION,
    M3_INPUT_SNAPSHOT_SCHEMA_VERSION,
    build_snapshot_shell,
    digest_jd_analysis_content,
    fingerprint_object_from_snapshot,
    input_fingerprint_from_snapshot,
    validate_snapshot_schema,
)
from app.domain.profile.evidence_rules import derive_evidence_view


def test_thresholds_and_priority_tables() -> None:
    expected = {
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
    for requirement_type in ("required", "preferred"):
        for importance in ("critical", "high", "medium", "low", "unknown"):
            assert thresholds_for(requirement_type, importance) == expected[
                (requirement_type, importance)
            ]
    for importance in ("critical", "high", "medium", "low", "unknown"):
        assert thresholds_for("unspecified", importance) == (1, 1, "informational")
    assert priority_for("required", "critical") == "high"
    assert priority_for("required", "high") == "high"
    assert priority_for("required", "medium") == "medium"
    assert priority_for("required", "low") == "medium"
    assert priority_for("preferred", "critical") == "medium"
    assert priority_for("preferred", "high") == "medium"
    assert priority_for("preferred", "medium") == "low"
    assert priority_for("preferred", "unknown") == "low"
    assert priority_for("unspecified", "critical") == "low"


def test_level_priority_per_dimension_and_null_not_zero() -> None:
    assessments = [
        {"origin": "self_declared", "theory": 4, "practice": 4},
        {"origin": "rule_based", "theory": 2, "practice": None},
        {"origin": "manual_review", "theory": None, "practice": 1},
    ]
    result = evaluate_levels(
        has_profile_skill=True,
        assessments=assessments,
        self_assessed_theory=3,
        self_assessed_practice=3,
        required_theory=3,
        required_practice=2,
        profile_skill_id="ps-1",
    )
    assert result["profile_skill_ref"] == "ps-1"
    theory = result["theory"]
    assert theory["known_level"] == 2
    assert theory["level_source"] == "rule_based"
    assert theory["status"] == "below"
    practice = result["practice"]
    assert practice["known_level"] == 1
    assert practice["level_source"] == "manual_review"
    assert practice["status"] == "below"
    assert [c["source"] for c in theory["candidates"]] == [
        "manual_review",
        "rule_based",
        "self_declared",
        "self_assessed",
    ]
    assert [c["level"] for c in theory["candidates"]] == [None, 2, 4, 3]
    # NULL assessments do not become 0; fall back to self_assessed
    fallback = evaluate_levels(
        has_profile_skill=True,
        assessments=[{"origin": "rule_based", "theory": None, "practice": None}],
        self_assessed_theory=0,
        self_assessed_practice=None,
        required_theory=1,
        required_practice=1,
        profile_skill_id="ps-2",
    )
    assert fallback["theory"]["known_level"] == 0
    assert fallback["theory"]["level_source"] == "self_assessed"
    assert fallback["theory"]["status"] == "below"
    assert fallback["practice"]["known_level"] is None
    assert fallback["practice"]["status"] == "unknown"
    # no profile skill: no candidates, unknown
    missing = evaluate_levels(
        has_profile_skill=False,
        assessments=[],
        self_assessed_theory=None,
        self_assessed_practice=None,
        required_theory=1,
        required_practice=1,
        profile_skill_id=None,
    )
    assert missing["profile_skill_ref"] is None
    assert missing["theory"]["candidates"] == []
    assert missing["theory"]["status"] == "unknown"
    # manual_review wins over rule_based on practice
    manual = evaluate_levels(
        has_profile_skill=True,
        assessments=[
            {"origin": "rule_based", "theory": 4, "practice": 4},
            {"origin": "manual_review", "theory": 3, "practice": 3},
        ],
        self_assessed_theory=1,
        self_assessed_practice=1,
        required_theory=3,
        required_practice=3,
        profile_skill_id="ps-3",
    )
    assert manual["practice"]["known_level"] == 3
    assert manual["practice"]["level_source"] == "manual_review"
    assert manual["practice"]["status"] == "met"


def _evidence_state(
    evidence_kind: str,
    *,
    cse_id: str,
    support_role: str = "primary",
    p2_source_type: str | None = None,
    p2_verification_status: str | None = None,
    profile_skill_id: str = "ps-1",
) -> dict[str, object]:
    view = derive_evidence_view(
        evidence_kind=evidence_kind,
        support_role=support_role,
        p2_source_type=p2_source_type,
        p2_verification_status=p2_verification_status,
    )
    return {
        "career_skill_evidence_id": cse_id,
        "profile_skill_id": profile_skill_id,
        "evidence_kind": evidence_kind,
        "engineering_evidence_id": None,
        "project_contribution_id": None,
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


def test_evidence_summary_two_axes_counts_and_sorting() -> None:
    states = [
        _evidence_state(
            "engineering_evidence",
            cse_id="cse-b",
            p2_source_type="user_uploaded",
            p2_verification_status="unverified",
        ),
        _evidence_state(
            "engineering_evidence",
            cse_id="cse-a",
            p2_source_type="git_metadata",
            p2_verification_status="system_verified",
        ),
        _evidence_state(
            "project_contribution",
            cse_id="cse-c",
            p2_source_type="user_declared",
            p2_verification_status="not_applicable",
        ),
        _evidence_state("self_declaration", cse_id="cse-d", support_role="context"),
    ]
    summary = evaluate_evidence_summary(has_profile_skill=True, p2_reference_states=states)
    assert [i["career_skill_evidence_id"] for i in summary["evidence_items"]] == [
        "cse-a",
        "cse-b",
        "cse-c",
        "cse-d",
    ]
    assert summary["total_evidence_count"] == 4
    assert summary["supporting_count"] == 2  # user_uploaded + project_contribution
    assert summary["sufficient"] is True
    assert summary["fact_validity_counts"] == {
        "valid": 1,
        "unverified": 1,
        "rejected": 0,
        "stale": 0,
        "not_applicable": 2,
        "unknown": 0,
    }
    assert summary["attribution_qualified_counts"] == {"true": 3, "false": 1}
    assert summary["support_limit_reason_counts"]["context_only"] == 1
    assert summary["support_limit_reason_counts"]["git_metadata_no_user_attribution"] == 1
    git_item = summary["evidence_items"][0]
    assert git_item["fact_valid_for_support"] is True
    assert git_item["user_attribution_qualified"] is False
    assert git_item["counts_as_capability_support"] is False
    assert git_item["attribution_basis"] == "git_metadata_repository_fact_only"
    # unknown fact validity coexists with attribution true
    unknown = _evidence_state(
        "engineering_evidence",
        cse_id="cse-e",
        p2_source_type="user_uploaded",
        p2_verification_status="unknown_status_value",
    )
    summary_unknown = evaluate_evidence_summary(
        has_profile_skill=True, p2_reference_states=[unknown]
    )
    item = summary_unknown["evidence_items"][0]
    assert item["referenced_fact_validity"] == "unknown"
    assert item["fact_valid_for_support"] is False
    assert item["user_attribution_qualified"] is True
    assert item["attribution_basis"] == "user_uploaded"
    assert item["counts_as_capability_support"] is False
    assert item["support_limit_reason"] == "unknown_fact_validity"
    assert summary_unknown["supporting_count"] == 0
    assert summary_unknown["sufficient"] is False
    empty = evaluate_evidence_summary(has_profile_skill=False, p2_reference_states=[])
    assert empty["sufficient"] is False
    assert empty["total_evidence_count"] == 0


def test_item_classification_rules() -> None:
    missing = evaluate_levels(
        has_profile_skill=False,
        assessments=[],
        self_assessed_theory=None,
        self_assessed_practice=None,
        required_theory=1,
        required_practice=1,
        profile_skill_id=None,
    )
    empty_ev = evaluate_evidence_summary(has_profile_skill=False, p2_reference_states=[])
    assert classify_item(
        has_profile_skill=False, level_evaluation=missing, evidence_summary=empty_ev
    ) == ("info_unknown", "info_unknown_no_declaration")
    below = evaluate_levels(
        has_profile_skill=True,
        assessments=[],
        self_assessed_theory=2,
        self_assessed_practice=3,
        required_theory=3,
        required_practice=1,
        profile_skill_id="ps",
    )
    good_ev = evaluate_evidence_summary(
        has_profile_skill=True,
        p2_reference_states=[_evidence_state("self_declaration", cse_id="cse-1")],
    )
    assert classify_item(
        has_profile_skill=True, level_evaluation=below, evidence_summary=good_ev
    ) == ("skill_gap", "skill_gap_below_threshold")
    unknown = evaluate_levels(
        has_profile_skill=True,
        assessments=[],
        self_assessed_theory=3,
        self_assessed_practice=None,
        required_theory=3,
        required_practice=1,
        profile_skill_id="ps",
    )
    assert classify_item(
        has_profile_skill=True, level_evaluation=unknown, evidence_summary=good_ev
    ) == ("info_unknown", "info_unknown_level_missing")
    met = evaluate_levels(
        has_profile_skill=True,
        assessments=[],
        self_assessed_theory=3,
        self_assessed_practice=3,
        required_theory=3,
        required_practice=3,
        profile_skill_id="ps",
    )
    no_ev = evaluate_evidence_summary(has_profile_skill=True, p2_reference_states=[])
    assert classify_item(
        has_profile_skill=True, level_evaluation=met, evidence_summary=no_ev
    ) == ("evidence_gap", "evidence_gap_no_supporting_evidence")
    assert classify_item(
        has_profile_skill=True, level_evaluation=met, evidence_summary=good_ev
    ) == ("no_gap", "no_gap_sufficient")


def test_summary_identities_and_validation() -> None:
    resolutions = [
        {"requirement_id": "r1", "resolution_status": "matched"},
        {"requirement_id": "r2", "resolution_status": "unmapped"},
    ]
    items = [
        {"requirement_id": "r1", "item_kind": "no_gap"},
        {"requirement_id": "r1", "item_kind": "skill_gap"},
        {"requirement_id": "r2", "item_kind": "requirement_unresolved"},
    ]
    recs = [
        {"recommendation_kind": "develop_skill_and_evidence"},
        {"recommendation_kind": "complete_skill_mapping"},
    ]
    summary = compute_summary(
        requirement_count=2,
        resolutions=resolutions,
        items=items,
        recommendations=recs,
    )
    assert summary["matched_requirement_count"] == 1
    assert summary["unresolved_requirement_count"] == 1
    assert summary["item_total"] == 3
    assert summary["recommendation_total"] == 2
    assert summary["requirements_with_gap_item_count"] == 1
    validate_summary(summary)
    broken = dict(summary)
    broken["item_total"] = 99
    with pytest.raises(ValueError):
        validate_summary(broken)
    with pytest.raises((KeyError, ValueError)):
        compute_summary(
            requirement_count=2,
            resolutions=resolutions,
            items=[{"requirement_id": "r1", "item_kind": "bad"}],
            recommendations=[],
        )


def _minimal_snapshot() -> dict[str, object]:
    req_id = "11111111-1111-4111-8111-111111111111"
    career = {
        "career_profile_revision_id": "22222222-2222-4222-8222-222222222222",
        "profile_id": "33333333-3333-4333-8333-333333333333",
        "revision_version": 1,
        "content_fingerprint": "a" * 64,
        "m1_schema_version": "1.0",
        "reference_kind": "immutable_revision",
    }
    jd = {
        "job_revision_id": "44444444-4444-4444-8444-444444444444",
        "job_revision_version": 1,
        "job_revision_content_hash": "b" * 64,
        "jd_analysis_id": "55555555-5555-4555-8555-555555555555",
        "jd_analysis_version": 1,
        "jd_analysis_schema_version": "1.1",
        "jd_analysis_taxonomy_version": "1.0",
        "jd_analysis_content_digest": "c" * 64,
        "requirements": [
            {
                "id": req_id,
                "capability_key": "programming.python",
                "name": "Python",
                "category": "programming",
                "description": "d",
                "technologies": ["Python"],
                "requirement_type": "required",
                "requirement_type_source": "explicit",
                "importance": "high",
                "source_type": "explicit",
                "reasoning_summary": None,
                "sort_order": 0,
                "evidence": [
                    {
                        "segment_id": "S001",
                        "source_quote": "quote",
                        "start_offset": 0,
                        "end_offset": 5,
                    }
                ],
            }
        ],
        "requirements_sorted_by": ["sort_order", "capability_key", "id"],
        "requirements_evidence_sorted_by": [
            "requirement_id",
            "segment_id",
            "start_offset",
            "end_offset",
        ],
    }
    skill_id = "66666666-6666-4666-8666-666666666666"
    mapping = {
        "mapping_set_id": "77777777-7777-4777-8777-777777777777",
        "mapping_set_version": 1,
        "mapping_set_status": "active",
        "mapping_content_fingerprint": "d" * 64,
        "mapping_rule_version": "m2-rules-1.0",
        "skill_taxonomy_version": "1.0",
        "catalog_snapshot_hash": "e" * 64,
        "catalog_snapshot_schema_version": "m2.catalog_snapshot.v1",
        "catalog_snapshot_ref": {
            "mapping_set_id": "77777777-7777-4777-8777-777777777777",
            "mapping_set_version": 1,
            "catalog_snapshot_hash": "e" * 64,
        },
        "catalog_skills_consumed": [
            {
                "id": skill_id,
                "skill_key": "programming.python",
                "name": "Python 编程",
                "aliases": ["Python"],
                "aliases_normalized": ["python"],
                "category": "programming",
                "origin": "seed",
                "taxonomy_version": "1.0",
                "status": "active",
            }
        ],
        "requirements_resolution": [
            {
                "requirement_id": req_id,
                "resolution_status": "matched",
                "effective_mappings": [
                    {
                        "skill_id": skill_id,
                        "skill_key": "programming.python",
                        "name": "Python 编程",
                        "category": "programming",
                        "taxonomy_version": "1.0",
                        "match_method": "exact_key",
                        "confidence": "high",
                        "review_status": "not_required",
                    }
                ],
            }
        ],
        "rejected_candidates": [],
        "requirements_resolution_sorted_by": ["jd.requirements stable order"],
        "rejected_candidates_sorted_by": [
            "requirement stable order",
            "skill_id NULLS FIRST",
            "match_method",
            "skill_key NULLS FIRST",
        ],
    }
    return build_snapshot_shell(
        career_profile=career,
        jd=jd,
        mapping=mapping,
        p2_reference_states=[],
        date_context=[],
    )


def test_snapshot_schema_fingerprint_determinism() -> None:
    snapshot = _minimal_snapshot()
    assert snapshot["schema_version"] == M3_INPUT_SNAPSHOT_SCHEMA_VERSION
    validated = validate_snapshot_schema(snapshot)
    assert validated is snapshot
    fp1 = input_fingerprint_from_snapshot(snapshot)
    fp2 = input_fingerprint_from_snapshot(copy.deepcopy(snapshot))
    assert fp1 == fp2
    assert len(fp1) == 64 and fp1 == fp1.lower()
    assert fingerprint_object_from_snapshot(snapshot)["schema_version"] == M3_INPUT_SCHEMA_VERSION
    assert M3_RULE_VERSION == "m3-rules-1.0"
    assert GAP_CONSUMER_VERSION == "m3-input.v1"
    # rejected reviewed_at excluded, review_note included in fingerprint
    snap = copy.deepcopy(snapshot)
    snap["mapping"]["rejected_candidates"].append(
        {
            "requirement_id": "11111111-1111-4111-8111-111111111111",
            "resolution_status": "matched",
            "mapping_status": "ambiguous",
            "skill_id": None,
            "skill_key": None,
            "name": None,
            "match_method": "technology_candidate",
            "confidence": "low",
            "review_status": "rejected",
            "taxonomy_version": "1.0",
            "mapping_rule_version": "m2-rules-1.0",
            "candidates_json": [],
            "match_basis_json": {},
            "reviewed_at": "2026-01-01T00:00:00+00:00",
            "review_note": "n1",
        }
    )
    validate_snapshot_schema(snap)
    base_fp = input_fingerprint_from_snapshot(snap)
    snap2 = copy.deepcopy(snap)
    snap2["mapping"]["rejected_candidates"][0]["reviewed_at"] = "2027-01-01T00:00:00+00:00"
    assert input_fingerprint_from_snapshot(snap2) == base_fp
    snap3 = copy.deepcopy(snap)
    snap3["mapping"]["rejected_candidates"][0]["review_note"] = "n2"
    assert input_fingerprint_from_snapshot(snap3) != base_fp
    # date context change alters digest/fingerprint
    snap4 = copy.deepcopy(snapshot)
    snap4["date_context"] = [
        {
            "record_type": "career_goal",
            "record_id": "88888888-8888-4888-8888-888888888888",
            "sort_order": 0,
            "start_date": None,
            "start_date_precision": None,
            "end_date": None,
            "end_date_precision": None,
            "is_current": False,
            "target_date": "2026-01-01",
            "target_date_precision": "day",
            "date_order_status": None,
            "date_order_reason": None,
        }
    ]
    validate_snapshot_schema(snap4)
    assert input_fingerprint_from_snapshot(snap4) != fp1
    # strict schema rejects extra keys and invalid invariants
    bad = copy.deepcopy(snapshot)
    bad["extra"] = 1
    with pytest.raises(ValueError):
        validate_snapshot_schema(bad)
    bad_inner = copy.deepcopy(snapshot)
    bad_inner["mapping"]["extra"] = 1
    with pytest.raises(ValueError):
        validate_snapshot_schema(bad_inner)
    bad_p2 = copy.deepcopy(snapshot)
    bad_p2["p2_reference_states"] = [
        {
            "career_skill_evidence_id": "99999999-9999-4999-8999-999999999999",
            "profile_skill_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
            "evidence_kind": "engineering_evidence",
            "engineering_evidence_id": None,
            "project_contribution_id": None,
            "support_role": "context",
            "evidence_channel": "engineering_record",
            "p2_source_type": "user_uploaded",
            "referenced_fact_verification": "unverified",
            "referenced_fact_validity": "unverified",
            "fact_valid_for_support": True,
            "user_attribution_qualified": True,
            "attribution_basis": "user_uploaded",
            "counts_as_capability_support": True,
            "support_limit_reason": None,
        }
    ]
    with pytest.raises(ValueError):
        validate_snapshot_schema(bad_p2)


def test_jd_content_digest_and_canonical_hash() -> None:
    assert sha256_hex({"a": 1}) == hashlib.sha256(b'{"a":1}').hexdigest()
    requirements = [
        {
            "id": "r1",
            "capability_key": "k",
            "name": "n",
            "category": "c",
            "description": "d",
            "technologies": ["Python"],
            "requirement_type": "required",
            "requirement_type_source": "explicit",
            "importance": "high",
            "source_type": "explicit",
            "reasoning_summary": None,
            "sort_order": 0,
            "evidence": [],
        }
    ]
    digest = digest_jd_analysis_content(
        analysis_schema_version="1.1",
        analysis_taxonomy_version="1.0",
        summary_json={"a": 1},
        unknowns_json=[],
        requirements=requirements,
    )
    digest2 = digest_jd_analysis_content(
        analysis_schema_version="1.1",
        analysis_taxonomy_version="1.0",
        summary_json={"a": 2},
        unknowns_json=[],
        requirements=requirements,
    )
    assert digest != digest2
    req2 = copy.deepcopy(requirements)
    req2[0]["evidence"] = [
        {"segment_id": "S1", "source_quote": "q", "start_offset": 0, "end_offset": 1}
    ]
    digest3 = digest_jd_analysis_content(
        analysis_schema_version="1.1",
        analysis_taxonomy_version="1.0",
        summary_json={"a": 1},
        unknowns_json=[],
        requirements=req2,
    )
    assert digest3 != digest
