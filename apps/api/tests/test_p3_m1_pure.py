"""P3.1 pure-function tests: M1 dates, strict canonical, M1 fingerprint, RuleAssessmentService.

Covers D05 G02 P01/P06/N01/N02/N09/N10/B01/B03 (pure parts), G05 P03/B01/B02
(pure rule parts), G06 P02/P03/N01-N04/B01-B06 (pure date parts).
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import StrEnum
from types import SimpleNamespace
from typing import Any

import pytest

from app.core.canonical import (
    SerializationError,
    canonical_json_strict,
    sha256_hex,
    validate_json_tree,
)
from app.domain.profile.date_rules import (
    DateValidationError,
    derive_date_order,
    parse_date_input,
    validate_date_precision_pair,
    validate_record_dates,
    validate_target_date,
)
from app.domain.profile.fingerprints import (
    build_m1_fingerprint_object,
    m1_content_fingerprint,
)
from app.services.rule_assessment_service import (
    InvalidRuleAssessmentInput,
    RuleAssessmentService,
)

# ---------------------------------------------------------------------------
# G06: date validation & order states
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("1000-01-01", date(1000, 1, 1)),
        ("9999-12-31", date(9999, 12, 31)),
        ("2024-02-29", date(2024, 2, 29)),
        ("2026-12-19", date(2026, 12, 19)),
    ],
)
def test_parse_date_valid(value: str, expected: date) -> None:
    assert parse_date_input(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "0000-01-01",
        "0999-12-31",
        "0000-13-01",
        "0999-02-30",
    ],
)
def test_parse_date_year_out_of_range_first(value: str) -> None:
    with pytest.raises(DateValidationError) as exc:
        parse_date_input(value)
    assert exc.value.code == "date_year_out_of_range"


@pytest.mark.parametrize(
    "value",
    [
        "10000-01-01",
        "10000-13-01",
        "２０２６-０１-０１",
        "٢٠٢٦-٠١-٠١",
        "+2026-01-01",
        "2026-1-1",
        "026-01-01",
        "2026-01",
        "2026/01/01",
        "2026-01-01T00:00:00",
        "2026-01-01\n",
        "2026-01-01\r\n",
        "\n2026-01-01",
        " 2026-01-01",
        "2026-01-01 ",
        "2026-02-30",
        "2025-02-29",
        "2026-13-01",
        "2026-00-10",
        "2026-01-00",
    ],
)
def test_parse_date_format_or_calendar_rejected_without_strip(value: str) -> None:
    with pytest.raises(DateValidationError) as exc:
        parse_date_input(value)
    assert exc.value.code == "validation_error"


def test_date_precision_pair_and_month_first_day() -> None:
    assert validate_date_precision_pair(None, None) == (None, None)
    assert validate_date_precision_pair("2026-09-01", "month") == (date(2026, 9, 1), "month")
    for value, precision in (
        ("2026-09-02", "month"),
        ("2026-09-01", None),
        (None, "day"),
        ("2026-09-01", "year"),
    ):
        with pytest.raises(DateValidationError) as exc:
            validate_date_precision_pair(value, precision)
        assert exc.value.code == "validation_error"


@pytest.mark.parametrize(
    ("start", "sp", "end", "ep", "current", "expected"),
    [
        # four states / reasons from D05 §9.3
        (date(2020, 1, 1), "day", date(2021, 1, 1), "day", False, ("definite_valid", None)),
        (
            date(2020, 1, 1),
            "month",
            date(2020, 1, 15),
            "day",
            False,
            ("indeterminate", "precision_overlap"),
        ),
        (
            date(2020, 1, 15),
            "day",
            date(2020, 1, 1),
            "month",
            False,
            ("indeterminate", "precision_overlap"),
        ),
        (
            date(2020, 1, 1),
            "month",
            date(2020, 1, 1),
            "month",
            False,
            ("indeterminate", "precision_overlap"),
        ),
        (date(2020, 9, 1), "month", date(2021, 2, 1), "month", False, ("definite_valid", None)),
        (date(2020, 1, 1), "day", None, None, True, ("open_ended", "current_no_end")),
        (None, None, None, None, False, ("not_comparable", "missing_start")),
        (None, None, date(2020, 1, 1), "day", True, ("not_comparable", "missing_start")),
        (date(2020, 1, 1), "day", None, None, False, ("not_comparable", "end_unknown")),
        (None, None, None, None, True, ("not_comparable", "missing_start")),
        (date(2020, 1, 1), "day", date(2019, 12, 31), "day", False, ("definite_invalid", None)),
    ],
)
def test_derive_date_order_states(
    start: date | None,
    sp: str | None,
    end: date | None,
    ep: str | None,
    current: bool,
    expected: tuple[str, str | None],
) -> None:
    order = derive_date_order(start, sp, end, ep, current)
    assert (order.status, order.reason) == expected


def test_validate_record_dates_matrix() -> None:
    ok = validate_record_dates(
        start_date="2020-09-01",
        start_date_precision="month",
        end_date="2021-02-01",
        end_date_precision="month",
        is_current=False,
    )
    assert ok.date_order_status == "definite_valid"
    assert ok.date_order_reason is None
    ok_current = validate_record_dates(
        start_date="2020-01-01",
        start_date_precision="day",
        end_date=None,
        end_date_precision=None,
        is_current=True,
    )
    assert (ok_current.date_order_status, ok_current.date_order_reason) == (
        "open_ended",
        "current_no_end",
    )
    # is_current with end -> validation_error
    with pytest.raises(DateValidationError) as exc:
        validate_record_dates(
            start_date="2020-01-01",
            start_date_precision="day",
            end_date="2021-01-01",
            end_date_precision="day",
            is_current=True,
        )
    assert exc.value.code == "validation_error"
    # definite invalid -> date_order_invalid
    for start, sp, end, ep in (
        ("2021-02-01", "day", "2021-01-31", "day"),
        ("2021-03-01", "day", "2021-02-01", "month"),
        ("2020-02-01", "month", "2020-01-15", "day"),
    ):
        with pytest.raises(DateValidationError) as exc:
            validate_record_dates(
                start_date=start,
                start_date_precision=sp,
                end_date=end,
                end_date_precision=ep,
                is_current=False,
            )
        assert exc.value.code == "date_order_invalid"
    # year out of range beats ordering / invalid calendar
    with pytest.raises(DateValidationError) as exc:
        validate_record_dates(
            start_date="0999-12-31",
            start_date_precision="day",
            end_date="0001-01-01",
            end_date_precision="day",
            is_current=False,
        )
    assert exc.value.code == "date_year_out_of_range"
    # month precision not first day
    with pytest.raises(DateValidationError) as exc:
        validate_record_dates(
            start_date="2020-09-02",
            start_date_precision="month",
            end_date=None,
            end_date_precision=None,
            is_current=True,
        )
    assert exc.value.code == "validation_error"


def test_target_date_rules() -> None:
    assert validate_target_date(None, None) == (None, None)
    assert validate_target_date("9999-12-01", "month") == (date(9999, 12, 1), "month")
    for value, precision, code in (
        ("0999-12-31", "day", "date_year_out_of_range"),
        ("2026-02-30", "day", "validation_error"),
        ("2026-01-02", "month", "validation_error"),
        (None, "day", "validation_error"),
    ):
        with pytest.raises(DateValidationError) as exc:
            validate_target_date(value, precision)
        assert exc.value.code == code


# ---------------------------------------------------------------------------
# G02: strict canonical / hashing
# ---------------------------------------------------------------------------


class _Color(StrEnum):
    RED = "red"


def test_canonical_json_strict_bytes_and_stability() -> None:
    obj = {
        "b": [1, True, None, "中文😀", {"z": 2, "a": 1}],
        "a": {"k": "v"},
    }
    first = canonical_json_strict(obj)
    assert first == canonical_json_strict(obj)
    assert first.decode("utf-8") == ('{"a":{"k":"v"},"b":[1,true,null,"中文😀",{"a":1,"z":2}]}')
    assert sha256_hex(obj) == sha256_hex({"a": {"k": "v"}, "b": obj["b"]})
    assert len(sha256_hex(obj)) == 64
    assert sha256_hex(obj) == sha256_hex(obj).lower()


@pytest.mark.parametrize(
    "bad",
    [
        1.5,
        float("nan"),
        float("inf"),
        Decimal("1.0"),
        b"bytes",
        {1, 2},
        (1, 2),
        uuid.uuid4(),
        date(2026, 1, 1),
        datetime(2026, 1, 1, tzinfo=UTC),
        _Color.RED,
        object(),
        {"k": float("nan")},
        [Decimal("1")],
        {1: "non-str-key"},
    ],
)
def test_canonical_rejects_unauthorized_types_fail_closed(bad: object) -> None:
    with pytest.raises(SerializationError):
        canonical_json_strict(bad if not isinstance(bad, dict) else {"wrap": bad})
    with pytest.raises(SerializationError):
        validate_json_tree(bad)


def test_canonical_accepts_task_result_and_none_values() -> None:
    obj = {"a": None, "b": [], "c": {}, "d": "", "e": 0, "f": False}
    validate_json_tree(obj)
    assert canonical_json_strict(obj) == b'{"a":null,"b":[],"c":{},"d":"","e":0,"f":false}'


# ---------------------------------------------------------------------------
# G02: M1 fingerprint projection
# ---------------------------------------------------------------------------


def _m1_rows() -> dict[str, Any]:
    profile_id = uuid.UUID("11111111-1111-4111-8111-111111111111")
    revision_parent = uuid.UUID("22222222-2222-4222-8222-222222222222")
    edu_a = SimpleNamespace(
        id=uuid.UUID("33333333-3333-4333-8333-333333333331"),
        institution="Uni",
        degree=None,
        field_of_study=None,
        start_date=date(2020, 9, 1),
        start_date_precision="month",
        end_date=None,
        end_date_precision=None,
        is_current=True,
        description=None,
        highlights_json=["a", "b"],
        sort_order=1,
    )
    edu_b = SimpleNamespace(
        id=uuid.UUID("33333333-3333-4333-8333-333333333332"),
        institution="College",
        degree="BSc",
        field_of_study="CS",
        start_date=date(2016, 9, 1),
        start_date_precision="month",
        end_date=date(2020, 6, 1),
        end_date_precision="month",
        is_current=False,
        description="d",
        highlights_json=[],
        sort_order=0,
    )
    work = SimpleNamespace(
        id=uuid.UUID("44444444-4444-4444-8444-444444444441"),
        organization="Org",
        role_title="Dev",
        employment_type="full_time",
        start_date=date(2021, 1, 1),
        start_date_precision="day",
        end_date=None,
        end_date_precision=None,
        is_current=True,
        description=None,
        highlights_json=["x"],
        sort_order=0,
    )
    goal = SimpleNamespace(
        id=uuid.UUID("55555555-5555-4555-8555-555555555551"),
        title="Goal",
        target_role=None,
        target_industry=None,
        description=None,
        target_date=date(2027, 1, 1),
        target_date_precision="day",
        target_job_id=None,
        sort_order=0,
    )
    skill_a = uuid.UUID("66666666-6666-4666-8666-666666666661")
    skill_b = uuid.UUID("66666666-6666-4666-8666-666666666662")
    ps_a = SimpleNamespace(
        id=uuid.UUID("77777777-7777-4777-8777-777777777771"),
        skill_id=skill_b,
        self_assessed_theory_level=2,
        self_assessed_practice_level=None,
        declaration_note=None,
    )
    ps_b = SimpleNamespace(
        id=uuid.UUID("77777777-7777-4777-8777-777777777772"),
        skill_id=skill_a,
        self_assessed_theory_level=0,
        self_assessed_practice_level=4,
        declaration_note="note",
    )
    ass_self = SimpleNamespace(
        id=uuid.UUID("88888888-8888-4888-8888-888888888881"),
        profile_skill_id=ps_b.id,
        assessment_origin="self_declared",
        rule_version=None,
        assessed_theory_level=0,
        assessed_practice_level=4,
        summary=None,
    )
    ass_rule = SimpleNamespace(
        id=uuid.UUID("88888888-8888-4888-8888-888888888882"),
        profile_skill_id=ps_b.id,
        assessment_origin="rule_based",
        rule_version="m1-assessments-1.0",
        assessed_theory_level=0,
        assessed_practice_level=4,
        summary=None,
    )
    ev = SimpleNamespace(
        id=uuid.UUID("99999999-9999-4999-8999-999999999991"),
        profile_skill_id=ps_b.id,
        assessment_id=None,
        evidence_kind="self_declaration",
        education_record_id=edu_b.id,
        work_experience_record_id=None,
        engineering_evidence_id=None,
        project_contribution_id=None,
        source_reference=None,
        note="note",
        support_role="primary",
    )
    return {
        "profile_id": profile_id,
        "version": 1,
        "parent_revision_id": revision_parent,
        "headline": "Headline",
        "summary": "Summary",
        "education_records": [edu_a, edu_b],
        "work_experience_records": [work],
        "career_goals": [goal],
        "profile_skills": [ps_a, ps_b],
        "skill_assessments": [ass_self, ass_rule],
        "career_skill_evidence": [ev],
    }


def test_m1_fingerprint_object_and_stability() -> None:
    rows = _m1_rows()
    obj = build_m1_fingerprint_object(**rows)
    assert obj["schema_version"] == "1.0"
    assert obj["profile_id"] == "11111111-1111-4111-8111-111111111111"
    assert obj["parent_revision_id"] == "22222222-2222-4222-8222-222222222222"
    # arrays are sorted per D05 §5.2
    assert [r["id"] for r in obj["education_records"]] == [
        "33333333-3333-4333-8333-333333333332",
        "33333333-3333-4333-8333-333333333331",
    ]
    assert [r["skill_id"] for r in obj["profile_skills"]] == [
        "66666666-6666-4666-8666-666666666661",
        "66666666-6666-4666-8666-666666666662",
    ]
    # assessments sorted by (profile_skill_id, origin, id)
    assert [r["assessment_origin"] for r in obj["skill_assessments"]] == [
        "rule_based",
        "self_declared",
    ]
    # explicit nulls are present, not dropped
    assert obj["education_records"][0]["end_date"] == "2020-06-01"
    assert obj["education_records"][1]["end_date"] is None
    assert obj["skill_assessments"][0]["summary"] is None
    assert obj["career_skill_evidence"][0]["assessment_id"] is None
    fp1 = m1_content_fingerprint(**rows)
    fp2 = m1_content_fingerprint(**rows)
    assert fp1 == fp2 and len(fp1) == 64 and fp1 == fp1.lower()
    # input list order does not change fingerprint
    reversed_rows = dict(rows)
    reversed_rows["education_records"] = list(reversed(rows["education_records"]))
    reversed_rows["profile_skills"] = list(reversed(rows["profile_skills"]))
    reversed_rows["skill_assessments"] = list(reversed(rows["skill_assessments"]))
    assert m1_content_fingerprint(**reversed_rows) == fp1


def test_m1_fingerprint_sensitivity_and_exclusions() -> None:
    rows = _m1_rows()
    base = m1_content_fingerprint(**rows)
    variations: list[dict[str, Any]] = []
    for field, value in (
        ("headline", "Other"),
        ("summary", None),
        ("version", 2),
        ("parent_revision_id", None),
    ):
        changed = dict(rows)
        changed[field] = value
        variations.append(changed)
    changed = dict(rows)
    changed["education_records"] = [
        SimpleNamespace(**{**vars(rows["education_records"][0]), "start_date": date(2020, 9, 2)})
    ]
    variations.append(changed)
    changed = dict(rows)
    changed["work_experience_records"] = [
        SimpleNamespace(**{**vars(rows["work_experience_records"][0]), "sort_order": 3})
    ]
    variations.append(changed)
    changed = dict(rows)
    changed["skill_assessments"] = [rows["skill_assessments"][0]]
    variations.append(changed)
    changed = dict(rows)
    changed["career_skill_evidence"] = [
        SimpleNamespace(**{**vars(rows["career_skill_evidence"][0]), "note": "changed"})
    ]
    variations.append(changed)
    fingerprints = {m1_content_fingerprint(**v) for v in variations}
    assert len(fingerprints) == len(variations)
    assert base not in fingerprints
    # Excluded inputs (change_summary/status/timestamps/owner/catalog) are not
    # parameters of the projection at all: same rows -> identical fingerprint.
    assert m1_content_fingerprint(**rows) == base


def test_m1_fingerprint_rejects_unprojected_runtime_types() -> None:
    rows = _m1_rows()
    changed = dict(rows)
    changed["education_records"] = [
        SimpleNamespace(**{**vars(rows["education_records"][0]), "start_date": "2020-09-01"})
    ]
    with pytest.raises(SerializationError):
        m1_content_fingerprint(**changed)
    changed = dict(rows)
    changed["profile_skills"] = [
        SimpleNamespace(**{**vars(rows["profile_skills"][0]), "skill_id": str(uuid.uuid4())})
    ]
    with pytest.raises(SerializationError):
        m1_content_fingerprint(**changed)


# ---------------------------------------------------------------------------
# G05 pure: RuleAssessmentService
# ---------------------------------------------------------------------------


def test_rule_assessment_service_m1_rule_identity_matrix() -> None:
    svc = RuleAssessmentService()
    assert svc.RULE_VERSION == "m1-assessments-1.0"
    for theory in (None, 0, 1, 2, 3, 4):
        for practice in (None, 0, 1, 2, 3, 4):
            assert svc.evaluate(
                self_assessed_theory_level=theory,
                self_assessed_practice_level=practice,
            ) == (theory, practice)
    # (None, None) stays (None, None); 0 is preserved (not NULL)
    assert svc.evaluate(self_assessed_theory_level=None, self_assessed_practice_level=None) == (
        None,
        None,
    )
    assert svc.evaluate(self_assessed_theory_level=0, self_assessed_practice_level=4) == (0, 4)


def test_rule_assessment_service_rejects_invalid_inputs() -> None:
    svc = RuleAssessmentService()
    for bad in (-1, 5, True, 1.0, "1"):
        with pytest.raises(InvalidRuleAssessmentInput):
            svc.evaluate(
                self_assessed_theory_level=bad,  # type: ignore[arg-type]
                self_assessed_practice_level=None,
            )
    with pytest.raises(InvalidRuleAssessmentInput):
        svc.evaluate(
            self_assessed_theory_level=None,
            self_assessed_practice_level=False,  # type: ignore[arg-type]
        )
