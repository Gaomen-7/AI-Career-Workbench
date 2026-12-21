"""D05 ID-level acceptance: G06 dates, year bounds, serialization and display."""

from __future__ import annotations

import copy
import uuid
from collections.abc import Iterator
from datetime import date
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.canonical import sha256_hex
from app.core.errors import AppError
from app.domain.gap.snapshot import input_fingerprint_from_snapshot
from app.domain.profile.date_rules import (
    DateValidationError,
    derive_date_order,
    interval,
    validate_record_dates,
)
from app.domain.profile.schemas import EducationRecordIn, RevisionCreate
from app.services import career_profiles as cp_service
from app.services.skill_catalog import SeedCatalogService
from tests.d05_support import (
    d05_client,
    db_scalar,
    expect_error,
    make_d05_evidence,
    new_key,
    note,
    record_db_env,
    rpc,
)
from tests.d05_web import run_web_probe
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded
from tests.test_p3_gap_api import (
    _confirm_gap,
    _create_active_mapping,
    _create_confirmed_profile,
    _generate_gap,
    _update_gap,
)

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def engine() -> Iterator[Engine]:
    url = ensure_test_database()
    upgrade_head_guarded(url)
    eng = create_engine(url, connect_args={"connect_timeout": 3})
    with Session(eng) as session:
        with session.begin():
            SeedCatalogService.import_seed(session)
    record_db_env(eng)
    yield eng
    eng.dispose()


@pytest.fixture(autouse=True)
def _d05_evidence(request: pytest.FixtureRequest) -> Iterator[None]:
    yield from make_d05_evidence(request)


def _owner(tag: str = "g06") -> str:
    return f"d05-{tag}-{uuid.uuid4().hex[:12]}"


def _edu(
    ref: str,
    start: str | None,
    sp: str | None,
    end: str | None,
    ep: str | None,
    cur: bool,
    sort: int = 0,
) -> dict[str, Any]:
    return {
        "client_ref": ref,
        "institution": "Synthetic University",
        "start_date": start,
        "start_date_precision": sp,
        "end_date": end,
        "end_date_precision": ep,
        "is_current": cur,
        "sort_order": sort,
    }


def _work(
    ref: str,
    start: str | None,
    sp: str | None,
    end: str | None,
    ep: str | None,
    cur: bool,
    sort: int = 0,
) -> dict[str, Any]:
    return {
        "client_ref": ref,
        "organization": "Synthetic Org",
        "role_title": "Engineer",
        "start_date": start,
        "start_date_precision": sp,
        "end_date": end,
        "end_date_precision": ep,
        "is_current": cur,
        "sort_order": sort,
    }


def _profile(client: TestClient, title: str = "G06 Profile") -> dict[str, Any]:
    r = client.post(
        "/api/v1/career-profiles", json={"title": title}, headers={"Idempotency-Key": new_key()}
    )
    assert r.status_code == 201, r.text
    return r.json()


def _post_revision(
    client: TestClient, profile_id: str, body: dict[str, Any], key: str | None = None
) -> Any:
    return client.post(
        f"/api/v1/career-profiles/{profile_id}/revisions",
        json=body,
        headers={"Idempotency-Key": key or new_key()},
    )


def _detail(client: TestClient, revision_id: str) -> dict[str, Any]:
    r = client.get(f"/api/v1/career-profile-revisions/{revision_id}")
    assert r.status_code == 200, r.text
    return r.json()


def test_d05_g06_p01_legal_date_shapes_and_derived_fields(engine: Engine) -> None:
    owner = _owner("p01")
    body = {
        "education_records": [
            _edu("edu-valid", "2020-09-01", "month", "2024-06-01", "month", False, 0),
            _edu("edu-open", "2021-01-01", "day", None, None, True, 1),
        ],
        "work_experience_records": [
            _work("work-missing-start", None, None, "2022-01-01", "day", False, 0),
            _work("work-end-unknown", "2021-01-01", "day", None, None, False, 1),
        ],
        "career_goals": [
            {
                "client_ref": "goal-1",
                "title": "Goal",
                "target_date": "2026-12-01",
                "target_date_precision": "month",
                "sort_order": 0,
            }
        ],
    }
    with d05_client(engine, owner) as client:
        p = _profile(client)
        rev = _post_revision(client, p["id"], body)
        assert rev.status_code == 201, rev.text
        rid = rev.json()["id"]
        d = _detail(client, rid)
        e0, e1 = d["education_records"]
        assert (
            e0["start_date"],
            e0["start_date_precision"],
            e0["end_date"],
            e0["end_date_precision"],
        ) == ("2020-09-01", "month", "2024-06-01", "month")
        assert e0["date_order_status"] == "definite_valid" and e0["date_order_reason"] is None
        assert (
            e1["date_order_status"] == "open_ended" and e1["date_order_reason"] == "current_no_end"
        )
        assert (
            e1["is_current"] is True and e1["end_date"] is None and e1["end_date_precision"] is None
        )
        w0, w1 = d["work_experience_records"]
        assert (
            w0["start_date"] is None
            and w0["start_date_precision"] is None
            and w0["end_date"] == "2022-01-01"
        )
        assert (
            w0["date_order_status"] == "not_comparable"
            and w0["date_order_reason"] == "missing_start"
        )
        assert (
            w1["date_order_status"] == "not_comparable" and w1["date_order_reason"] == "end_unknown"
        )
        goal = d["career_goals"][0]
        assert goal["target_date"] == "2026-12-01" and goal["target_date_precision"] == "month"
        assert "date_order_status" not in goal and "date_order_reason" not in goal
        with engine.connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT to_char(start_date,'YYYY-MM-DD') AS sd, start_date_precision AS sp, "
                    "to_char(end_date,'YYYY-MM-DD') AS ed, end_date_precision AS ep, is_current "
                    "FROM education_records WHERE revision_id = :r ORDER BY sort_order"
                ),
                {"r": uuid.UUID(rid)},
            ).all()
            assert (
                rows[0].sd == "2020-09-01" and rows[0].sp == "month" and rows[0].ed == "2024-06-01"
            )
            assert rows[1].is_current is True and rows[1].ed is None
        note("education", [e0["date_order_status"], e1["date_order_status"]])
        note("work", [w0["date_order_reason"], w1["date_order_reason"]])
        note("goal_fields", sorted(goal))


def test_d05_g06_p02_year_1000_and_9999_boundaries(engine: Engine) -> None:
    owner = _owner("p02")
    body = {
        "education_records": [
            _edu("edu-low", "1000-01-01", "day", None, None, True, 0),
            _edu("edu-month-max", "9999-12-01", "month", None, None, True, 1),
        ],
        "work_experience_records": [
            _work("work-max", "9999-12-31", "day", "9999-12-31", "day", False, 0)
        ],
        "career_goals": [
            {
                "client_ref": "goal-max",
                "title": "Goal Max",
                "target_date": "9999-12-31",
                "target_date_precision": "day",
                "sort_order": 0,
            }
        ],
    }
    with d05_client(engine, owner) as client:
        p = _profile(client)
        rev = _post_revision(client, p["id"], body)
        assert rev.status_code == 201, rev.text
        rid = rev.json()["id"]
        d = _detail(client, rid)
        e0, e1 = d["education_records"]
        assert e0["start_date"] == "1000-01-01" and e0["date_order_status"] == "open_ended"
        assert e1["start_date"] == "9999-12-01" and e1["start_date_precision"] == "month"
        w0 = d["work_experience_records"][0]
        assert w0["start_date"] == "9999-12-31" and w0["end_date"] == "9999-12-31"
        assert w0["date_order_status"] == "definite_valid"
        assert d["career_goals"][0]["target_date"] == "9999-12-31"
        stored = db_scalar(
            engine,
            "SELECT to_char(start_date,'YYYY-MM-DD') FROM work_experience_records WHERE "
            "revision_id = :r",
            r=uuid.UUID(rid),
        )
        assert stored == "9999-12-31"
        note("accepted_years", ["1000-01-01", "9999-12-01[month]", "9999-12-31"])


def test_d05_g06_p03_four_state_case_set_matches_d01(engine: Engine) -> None:
    cases = [
        ("definite_valid", date(2026, 9, 1), "month", date(2026, 10, 1), "month", False, None),
        (
            "indeterminate",
            date(2026, 9, 1),
            "month",
            date(2026, 9, 15),
            "day",
            False,
            "precision_overlap",
        ),
        ("open_ended", date(2026, 9, 1), "day", None, None, True, "current_no_end"),
        ("not_comparable", None, None, date(2026, 6, 1), "day", False, "missing_start"),
        ("not_comparable", date(2026, 9, 1), "day", None, None, False, "end_unknown"),
    ]
    pure = []
    for status, s, sp, e, ep, cur, reason in cases:
        order = derive_date_order(s, sp, e, ep, cur)
        assert (order.status, order.reason) == (status, reason), (s, e, order)
        pure.append([status, reason])
    owner = _owner("p03")
    body = {
        "education_records": [
            _edu("edu-valid", "2026-09-01", "month", "2026-10-01", "month", False, 0),
            _edu("edu-indet", "2026-09-01", "month", "2026-09-15", "day", False, 1),
            _edu("edu-open", "2026-09-01", "day", None, None, True, 2),
        ],
        "work_experience_records": [
            _work("work-missing", None, None, "2026-06-01", "day", False, 0),
            _work("work-unknown", "2026-09-01", "day", None, None, False, 1),
        ],
    }
    with d05_client(engine, owner) as client:
        p = _profile(client)
        rev = _post_revision(client, p["id"], body)
        assert rev.status_code == 201, rev.text
        d = _detail(client, rev.json()["id"])
        got = [(r["date_order_status"], r["date_order_reason"]) for r in d["education_records"]] + [
            (r["date_order_status"], r["date_order_reason"]) for r in d["work_experience_records"]
        ]
        assert got == [
            ("definite_valid", None),
            ("indeterminate", "precision_overlap"),
            ("open_ended", "current_no_end"),
            ("not_comparable", "missing_start"),
            ("not_comparable", "end_unknown"),
        ]
        note("pure_states", pure)
        note("api_states", [list(x) for x in got])


def test_d05_g06_n03_date_precision_and_current_pairs_rejected(engine: Engine) -> None:
    owner = _owner("n03")
    invalid_bodies = {
        "start_without_precision": {
            "education_records": [_edu("e", "2020-01-01", None, None, None, True)]
        },
        "precision_without_start": {
            "education_records": [_edu("e", None, "month", None, None, False)]
        },
        "end_without_precision": {
            "education_records": [_edu("e", "2020-01-01", "day", "2021-01-01", None, False)]
        },
        "current_with_end": {
            "education_records": [_edu("e", "2020-01-01", "day", "2021-01-01", "day", True)]
        },
        "goal_without_precision": {
            "career_goals": [
                {
                    "client_ref": "g",
                    "title": "G",
                    "target_date": "2026-01-01",
                    "target_date_precision": None,
                }
            ]
        },
    }
    with d05_client(engine, owner) as client:
        p = _profile(client)
        keys: list[str] = []
        for name, body in invalid_bodies.items():
            key = new_key()
            keys.append(key)
            resp = _post_revision(client, p["id"], body, key=key)
            expect_error(resp, 422, "validation_error")
            note(f"case_{name}", 422)
        assert (
            db_scalar(
                engine,
                "SELECT count(*) FROM career_profile_revisions WHERE profile_id = :p",
                p=uuid.UUID(p["id"]),
            )
            == 0
        )
        ledger = db_scalar(
            engine,
            "SELECT count(*) FROM idempotency_records WHERE idempotency_key = ANY(:keys)",
            keys=keys,
        )
        assert ledger == 0
        note("revisions_written", 0, "ledger_rows", 0)


def test_d05_g06_n04_definite_invalid_matrix_api_and_db_check(engine: Engine) -> None:
    combos = {
        "day_day": ("2021-02-01", "day", "2021-01-01", "day"),
        "month_month": ("2021-02-01", "month", "2021-01-01", "month"),
        "day_month": ("2021-02-01", "day", "2021-01-01", "month"),
        "month_day": ("2021-02-01", "month", "2021-01-15", "day"),
    }
    owner = _owner("n04")
    with d05_client(engine, owner) as client:
        p = _profile(client)
        for name, (s, sp, e, ep) in combos.items():
            resp = _post_revision(
                client, p["id"], {"education_records": [_edu("e", s, sp, e, ep, False)]}
            )
            body = rpc(resp)
            assert resp.status_code == 422 and body.get("code") == "date_order_invalid", (
                name,
                resp.status_code,
                body,
            )
            note(f"api_{name}", body["code"])
        assert (
            db_scalar(
                engine,
                "SELECT count(*) FROM career_profile_revisions WHERE profile_id = :p",
                p=uuid.UUID(p["id"]),
            )
            == 0
        )
        # DB CHECK rejects the same definite-invalid direct write bypassing the Service.
        valid = _post_revision(
            client,
            p["id"],
            {"education_records": [_edu("e", "2021-01-01", "day", "2021-02-01", "day", False)]},
        )
        assert valid.status_code == 201, valid.text
        rid = valid.json()["id"]
        edu_id = db_scalar(
            engine, "SELECT id FROM education_records WHERE revision_id = :r", r=uuid.UUID(rid)
        )
        with pytest.raises(IntegrityError) as ei:
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "UPDATE education_records SET start_date = DATE '2021-02-01', end_date = "
                        "DATE '2021-01-01' WHERE id = :id"
                    ),
                    {"id": edu_id},
                )
        assert "ck_education_records_dates_order" in str(ei.value)
        unchanged = db_scalar(
            engine,
            "SELECT to_char(start_date,'YYYY-MM-DD') || '/' || to_char(end_date,'YYYY-MM-DD') "
            "FROM education_records WHERE id = :id",
            id=edu_id,
        )
        assert unchanged == "2021-01-01/2021-02-01"
        note("db_check", "ck_education_records_dates_order rejected direct invalid update")
        note("row_unchanged", unchanged)


def test_d05_g06_n05_m3_snapshot_date_context_tamper_rejected(engine: Engine) -> None:
    owner = _owner("n05")
    with d05_client(engine, owner) as client:
        _, rid = _create_confirmed_profile(client, engine)
        analysis_id, _ = _create_active_mapping(client, engine)
        g = _generate_gap(client, rid, analysis_id)
        assert g.status_code == 201, g.text
        gid = g.json()["id"]
        snap = client.get(f"/api/v1/gap-analyses/{gid}/snapshot")
        assert snap.status_code == 200, snap.text
        base = snap.json()["input_snapshot_json"]
        assert len(base["date_context"]) >= 2
        ctx = base["date_context"]
        m_order = copy.deepcopy(base)
        m_order["date_context"] = list(reversed(ctx))
        m_status = copy.deepcopy(base)
        m_status["date_context"][0]["date_order_status"] = (
            "indeterminate" if ctx[0]["date_order_status"] != "indeterminate" else "definite_valid"
        )
        m_date = copy.deepcopy(base)
        m_date["date_context"][0]["end_date"] = "2001-01-01"
        m_date["date_context"][0]["end_date_precision"] = "day"
        results = {}
        for name, mutated in (("order", m_order), ("status", m_status), ("date", m_date)):
            _update_gap(engine, gid, input_snapshot_json=mutated)
            ledger0 = db_scalar(engine, "SELECT count(*) FROM idempotency_records")
            resp = _confirm_gap(client, gid)
            body = expect_error(resp, 422, "analysis_integrity_error")
            assert (
                db_scalar(
                    engine, "SELECT status FROM gap_analyses WHERE id = :id", id=uuid.UUID(gid)
                )
                == "draft"
            )
            assert db_scalar(engine, "SELECT count(*) FROM idempotency_records") == ledger0
            results[name] = body["code"]
        # restore the authentic snapshot and confirm succeeds -> tamper was the cause
        _update_gap(engine, gid, input_snapshot_json=base)
        ok = _confirm_gap(client, gid)
        assert ok.status_code == 200, ok.text
        assert ok.json()["status"] == "confirmed"
        note("tamper_results", results, "restored_confirm", 200)


def test_d05_g06_b02_leap_year_and_month_end_interval(engine: Engine) -> None:
    ok = validate_record_dates(
        start_date="2024-02-29",
        start_date_precision="day",
        end_date=None,
        end_date_precision=None,
        is_current=True,
    )
    assert ok.start_date == date(2024, 2, 29)
    with pytest.raises(DateValidationError) as ei:
        validate_record_dates(
            start_date="2025-02-29",
            start_date_precision="day",
            end_date=None,
            end_date_precision=None,
            is_current=True,
        )
    assert ei.value.code == "validation_error"
    assert interval(date(2026, 9, 1), "month") == (date(2026, 9, 1), date(2026, 9, 30))
    assert interval(date(2024, 2, 1), "month") == (date(2024, 2, 1), date(2024, 2, 29))
    assert interval(date(2025, 2, 1), "month") == (date(2025, 2, 1), date(2025, 2, 28))
    # same month+day boundary: month start to month-end day is definite_valid; to day 1 is
    # indeterminate; backwards is invalid
    v = derive_date_order(date(2026, 9, 1), "month", date(2026, 9, 30), "day", False)
    assert (v.status, v.reason) == ("definite_valid", None)
    ind = derive_date_order(date(2026, 9, 1), "month", date(2026, 9, 1), "day", False)
    assert (ind.status, ind.reason) == ("indeterminate", "precision_overlap")
    inv = derive_date_order(date(2026, 9, 1), "month", date(2026, 8, 31), "day", False)
    assert inv.status == "definite_invalid"
    owner = _owner("b02")
    with d05_client(engine, owner) as client:
        p = _profile(client)
        r1 = _post_revision(
            client,
            p["id"],
            {"education_records": [_edu("leap", "2024-02-29", "day", None, None, True)]},
        )
        assert r1.status_code == 201, r1.text
        r2 = _post_revision(
            client,
            p["id"],
            {"education_records": [_edu("bad", "2025-02-29", "day", None, None, True)]},
        )
        expect_error(r2, 422, "validation_error")
        r3 = _post_revision(
            client,
            p["id"],
            {
                "education_records": [
                    _edu("month-end", "2026-09-01", "month", "2026-09-30", "day", False)
                ]
            },
        )
        assert r3.status_code == 201, r3.text
        d = _detail(client, r3.json()["id"])
        assert d["education_records"][0]["date_order_status"] == "definite_valid"
        r4 = _post_revision(
            client,
            p["id"],
            {
                "education_records": [
                    _edu("bad-order", "2026-09-01", "month", "2026-08-31", "day", False)
                ]
            },
        )
        expect_error(r4, 422, "date_order_invalid")
        note("leap_2024", "accepted", "leap_2025", "rejected", "interval_sep", "09-01..09-30")


def test_d05_g06_b03_missing_start_priority_and_no_inference(engine: Engine) -> None:
    combos = [
        ("nc_nc_current_false", None, None, None, None, False, "missing_start"),
        ("nc_end_current_false", None, None, date(2026, 6, 1), "day", False, "missing_start"),
        ("nc_nc_current_true", None, None, None, None, True, "missing_start"),
        ("start_end_unknown", date(2026, 9, 1), "day", None, None, False, "end_unknown"),
        ("start_open", date(2026, 9, 1), "day", None, None, True, "current_no_end"),
        (
            "nc_end_current_true_pure_priority",
            None,
            None,
            date(2026, 6, 1),
            "day",
            True,
            "missing_start",
        ),
    ]
    for name, s, sp, e, ep, cur, expected in combos:
        if isinstance(s, str):
            s = date.fromisoformat(s)
        if isinstance(e, str):
            e = date.fromisoformat(e)
        order = derive_date_order(s, sp, e, ep, cur)
        assert order.reason == expected, (name, order)
        assert order.status in ("not_comparable", "open_ended")
    owner = _owner("b03")
    with d05_client(engine, owner) as client:
        p = _profile(client)
        rev = _post_revision(
            client,
            p["id"],
            {
                "education_records": [
                    _edu("e1", None, None, None, None, False, 0),
                    _edu("e2", None, None, None, None, True, 1),
                ],
                "work_experience_records": [_work("w1", None, None, "2022-01-01", "day", False, 0)],
            },
        )
        assert rev.status_code == 201, rev.text
        rid = rev.json()["id"]
        d = _detail(client, rid)
        for row in d["education_records"] + d["work_experience_records"]:
            assert row["date_order_status"] == "not_comparable"
            assert row["date_order_reason"] == "missing_start"
            assert row["start_date"] is None and row["start_date_precision"] is None
        # start_date missing + is_current=true + end present is rejected at L0 (current/end combo)
        bad = _post_revision(
            client,
            p["id"],
            {"education_records": [_edu("bad", None, None, "2022-01-01", "day", True)]},
        )
        expect_error(bad, 422, "validation_error")
        stored_missing = db_scalar(
            engine,
            "SELECT count(*) FROM education_records WHERE revision_id = :r AND start_date IS NULL",
            r=uuid.UUID(rid),
        )
        assert stored_missing == 2
        note(
            "pure_reasons",
            [c[0] for c in combos],
            "api_missing_start",
            True,
            "no_inferred_start",
            True,
        )


def test_d05_g06_b06_full_string_match_matrix_api_and_service(engine: Engine) -> None:
    values = [
        "2026-01-01",
        "2026-01-01\n",
        "2026-01-01\r\n",
        "\n2026-01-01",
        " 2026-01-01",
        "2026-01-01 ",
    ]
    owner = _owner("b06")
    api_results: dict[str, Any] = {}
    service_results: dict[str, Any] = {}
    with d05_client(engine, owner) as client:
        for index, value in enumerate(values):
            p = _profile(client, f"B06 api {index}")
            key = new_key()
            resp = _post_revision(
                client,
                p["id"],
                {"education_records": [_edu("e", value, "day", None, None, True)]},
                key=key,
            )
            accepted = index == 0
            if accepted:
                assert resp.status_code == 201, resp.text
                api_results[repr(value)] = 201
            else:
                expect_error(resp, 422, "validation_error")
                api_results[repr(value)] = 422
            # Service direct path (bypass FastAPI): separate profile, same payload -> same
            # validation outcome
            p_svc = _profile(client, f"B06 svc {index}")
            payload = RevisionCreate(
                education_records=[
                    EducationRecordIn(
                        client_ref="e",
                        institution="Synthetic University",
                        start_date=value,
                        start_date_precision="day",
                        is_current=True,
                        sort_order=0,
                    )
                ]
            )
            with Session(engine) as session:
                try:
                    with session.begin():
                        cp_service.create_revision(
                            session,
                            owner_id=owner,
                            profile_id=uuid.UUID(p_svc["id"]),
                            payload=payload,
                            idempotency_key=new_key(),
                            request_hash_value=sha256_hex({"b06": value}),
                        )
                    service_results[repr(value)] = "accepted"
                except AppError as exc:
                    service_results[repr(value)] = exc.code
                    assert exc.code == "validation_error", (value, exc.code)
            assert (service_results[repr(value)] == "accepted") == accepted, value
            # rejected key must not have ledger; accepted must have exactly one ledger for the
            # revision create
            ledger_for_key = db_scalar(
                engine, "SELECT count(*) FROM idempotency_records WHERE idempotency_key = :k", k=key
            )
            assert ledger_for_key == (1 if accepted else 0), (value, ledger_for_key)
            api_revs = db_scalar(
                engine,
                "SELECT count(*) FROM career_profile_revisions WHERE profile_id = :p",
                p=uuid.UUID(p["id"]),
            )
            svc_revs = db_scalar(
                engine,
                "SELECT count(*) FROM career_profile_revisions WHERE profile_id = :p",
                p=uuid.UUID(p_svc["id"]),
            )
            assert api_revs == (1 if accepted else 0), (value, "api", api_revs)
            assert svc_revs == (1 if accepted else 0), (value, "svc", svc_revs)
            note(
                f"value_{index}",
                {
                    "value": value,
                    "api": api_results[repr(value)],
                    "service": service_results[repr(value)],
                },
            )
        # only the single accepted value created a revision per path (api + service = 2)
        total_revs = db_scalar(
            engine,
            "SELECT count(*) FROM career_profile_revisions r JOIN career_profiles p ON p.id = "
            "r.profile_id WHERE p.owner_id = :o",
            o=owner,
        )
        assert total_revs == 2, total_revs
        note("api_results", api_results)
        note("service_results", service_results)
        note("total_revisions", total_revs)


def test_d05_g06_i01_four_state_m1_to_m3_confirm_snapshot_reproducible(engine: Engine) -> None:
    owner = _owner("i01")
    body = {
        "education_records": [
            _edu("edu-valid", "2020-09-01", "month", "2024-06-01", "month", False, 0),
            _edu("edu-indet", "2026-09-01", "month", "2026-09-15", "day", False, 1),
            _edu("edu-open", "2024-07-01", "day", None, None, True, 2),
            _edu("edu-missing", None, None, "2022-01-01", "day", False, 3),
        ],
        "work_experience_records": [
            _work("work-end-unknown", "2021-01-01", "day", None, None, False, 0)
        ],
        "career_goals": [
            {
                "client_ref": "goal-1",
                "title": "Goal",
                "target_date": "2026-12-01",
                "target_date_precision": "month",
                "sort_order": 0,
            }
        ],
    }
    with d05_client(engine, owner) as client:
        p = _profile(client, "G06 I01")
        rev = _post_revision(client, p["id"], body)
        assert rev.status_code == 201, rev.text
        rid = rev.json()["id"]
        conf = client.post(
            f"/api/v1/career-profile-revisions/{rid}/confirm",
            json={},
            headers={"Idempotency-Key": new_key()},
        )
        assert conf.status_code == 200, conf.text
        analysis_id, _ = _create_active_mapping(client, engine)
        g = _generate_gap(client, rid, analysis_id)
        assert g.status_code == 201, g.text
        gid = g.json()["id"]
        snap1 = client.get(f"/api/v1/gap-analyses/{gid}/snapshot")
        assert snap1.status_code == 200, snap1.text
        s1 = snap1.json()
        snapshot = s1["input_snapshot_json"]
        ctx = snapshot["date_context"]
        by_type: dict[str, list[tuple[Any, Any]]] = {}
        for entry in ctx:
            by_type.setdefault(entry["record_type"], []).append(
                (entry["date_order_status"], entry["date_order_reason"])
            )
        assert by_type["education_record"] == [
            ("definite_valid", None),
            ("indeterminate", "precision_overlap"),
            ("open_ended", "current_no_end"),
            ("not_comparable", "missing_start"),
        ]
        assert by_type["work_experience_record"] == [("not_comparable", "end_unknown")]
        assert by_type["career_goal"] == [(None, None)]
        assert ctx == sorted(ctx, key=lambda i: (i["record_type"], i["sort_order"], i["record_id"]))
        # fingerprint equals recomputation from the persisted snapshot and covers date_context
        fp = input_fingerprint_from_snapshot(snapshot)
        assert fp == s1["input_fingerprint"] == g.json()["input_fingerprint"]
        mutated = copy.deepcopy(snapshot)
        mutated["date_context"][0]["date_order_status"] = "indeterminate"
        assert input_fingerprint_from_snapshot(mutated) != fp
        conf_gap = _confirm_gap(client, gid)
        assert conf_gap.status_code == 200, conf_gap.text
        snap2 = client.get(f"/api/v1/gap-analyses/{gid}/snapshot")
        assert snap2.status_code == 200
        assert snap2.json()["input_snapshot_json"] == snapshot
        assert snap2.json()["input_fingerprint"] == fp
        note(
            "date_context_states",
            sorted({(c["date_order_status"], c["date_order_reason"]) for c in ctx}, key=str),
        )
        note(
            "fingerprint_equal",
            True,
            "date_context_covers_fingerprint",
            True,
            "history_reproducible",
            True,
        )


def test_d05_g06_i02_d04_web_formatting_for_dates_and_four_states(engine: Engine) -> None:
    result = run_web_probe(
        {
            "ranges": [
                ["2026-09-01", "month", "2026-10-01", "month", False],
                ["2026-09-01", "month", "2026-09-15", "day", False],
                ["2026-09-01", "day", None, None, True],
                ["2026-09-01", "day", None, None, False],
                [None, None, "2026-06-01", "day", False],
                ["1000-01-01", "day", "9999-12-31", "day", False],
            ],
            "errors": [],
            "enums": [
                ["dateOrderStatus", "definite_valid"],
                ["dateOrderStatus", "indeterminate"],
                ["dateOrderStatus", "open_ended"],
                ["dateOrderStatus", "not_comparable"],
                ["dateOrderReason", "end_unknown"],
                ["dateOrderReason", "missing_start"],
                ["dateOrderReason", "current_no_end"],
                ["dateOrderReason", "precision_overlap"],
            ],
            "dates": [
                ["1000-01-01", "day"],
                ["9999-12-31", "day"],
                ["9999-12-01", "month"],
                ["2024-02-29", "day"],
            ],
        }
    )
    r = result["ranges"]
    assert r[0] == "2026/09 至 2026/10"
    assert r[1] == "2026/09 至 2026/09/15"
    assert r[2] == "2026/09/01 至今"
    assert r[3] == "2026/09/01 至 结束日期未填写"
    assert r[4] == "开始日期未填写 至 2026/06/01"
    assert r[5] == "1000/01/01 至 9999/12/31"
    e = result["enums"]
    assert e[0] == "顺序确定" and e[1] == "精度不足无法确定"
    assert e[2] == "至今" and e[3] == "无法比较"
    assert e[4] == "结束日期未填写"
    assert e[5] == "开始日期未填写" and e[6] == "至今"
    assert e[7] == "精度重叠"
    d = result["dates"]
    assert (
        d[0] == "1000/01/01" and d[1] == "9999/12/31" and d[2] == "9999/12" and d[3] == "2024/02/29"
    )
    # indeterminate is shown by its uncertainty label, never as a definite ordering
    assert "顺序确定" not in e[1]
    note("formatted_ranges", r, "enum_labels", e, "formatted_dates", d)
