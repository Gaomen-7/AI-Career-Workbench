"""D05 G07-B03: full data lifecycle matrix (phase 4, workbench_test only).

Covers M2-09 review {rows, summary} response/ledger with review_note, M3 snapshot
review_note copy retention/scope, runtime observation of no automatic cleanup,
and multi-owner controlled-clear hashes / M2 shared data / export-copy invariance.
Clear drills run in one rolled-back transaction; no production capability added.
"""

from __future__ import annotations

import copy
import json
import logging
import re
import time
import uuid
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from app.services.skill_catalog import SeedCatalogService
from tests.d05_support import (
    ROOT,
    d05_client,
    make_d05_evidence,
    new_key,
    note,
    record_db_env,
)
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded
from tests.test_p3_g07_lifecycle_drill import (
    NON_PERSONAL_HASH_TABLES,
    _all_zero,
    _build_personal_export,
    _clear_owner_p3,
    _owner,
    _owner_counts,
    _scalar,
    _table_state,
)
from tests.test_p3_gap_api import (
    _confirm_gap,
    _create_analysis,
    _create_confirmed_profile,
    _generate_gap,
)
from tests.test_p3_skills_api import _mapping_analysis_specs

pytestmark = pytest.mark.integration

CLEANUP_PATTERNS = re.compile(
    r"BackgroundTasks?|create_task|threading\.Timer|apscheduler|celery|crontab|"
    r"scheduler|auto[_-]?clean|autoclean|\bTTL\b|\bpurge\b",
    re.IGNORECASE,
)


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


def _gen_map(client: TestClient, analysis_id: str, key: str | None = None) -> Any:
    return client.post(
        f"/api/v1/jd-analyses/{analysis_id}/skill-mappings",
        json={},
        headers={"Idempotency-Key": key or new_key()},
    )


def _review(
    client: TestClient, set_id: str, row_id: str, body: dict[str, Any], key: str | None = None
) -> Any:
    return client.post(
        f"/api/v1/skill-mapping-sets/{set_id}/rows/{row_id}/review",
        json=body,
        headers={"Idempotency-Key": key or new_key()},
    )


def _confirm_map(client: TestClient, set_id: str) -> Any:
    return client.post(
        f"/api/v1/skill-mapping-sets/{set_id}/confirm",
        json={},
        headers={"Idempotency-Key": new_key()},
    )


def _ledger(engine: Engine, key: str) -> list[dict[str, Any]]:
    with engine.connect() as conn:
        rows = (
            conn.execute(
                text(
                    "SELECT operation, resource_type, resource_id, response_status, response_json "
                    "FROM idempotency_records WHERE idempotency_key = :k"
                ),
                {"k": key},
            )
            .mappings()
            .all()
        )
    return [dict(row) for row in rows]


def _fingerprint(conn: Any, owners: tuple[str, ...]) -> dict[str, Any]:
    return {
        "non_personal": {t: _table_state(conn, t) for t in NON_PERSONAL_HASH_TABLES},
        "owner_counts": {o: _owner_counts(conn, o) for o in owners},
        "idempotency_total": _scalar(conn, "select count(*) from idempotency_records"),
    }


def _m2_ledger(conn: Any, set_id: str) -> list[dict[str, Any]]:
    rows = (
        conn.execute(
            text(
                "select id, operation, idempotency_key, resource_type, resource_id, "
                "response_status, response_json from idempotency_records "
                "where resource_type = 'skill_mapping_set' and resource_id = :s order by id"
            ),
            {"s": uuid.UUID(set_id)},
        )
        .mappings()
        .all()
    )
    return [dict(row) for row in rows]


def _m2_rows(conn: Any, set_id: str) -> list[dict[str, Any]]:
    rows = (
        conn.execute(
            text(
                "select id, mapping_status, review_status, review_note "
                "from jd_requirement_skill_mappings where mapping_set_id = :s order by id"
            ),
            {"s": uuid.UUID(set_id)},
        )
        .mappings()
        .all()
    )
    return [dict(row) for row in rows]


def test_d05_g07_b03_data_lifecycle_matrix(
    engine: Engine, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    sentinel = f"SENTINEL_B03_REVIEW_{uuid.uuid4().hex[:8]}"
    owner_a, owner_b, owner_c, owner_d = _owner(), _owner(), _owner(), _owner()
    owners = (owner_a, owner_b, owner_c, owner_d)
    with d05_client(engine, owner_a) as ca:
        # ---- synthetic M2 fixture: M2-09 review with note in a rejected candidate ----
        analysis_id = _create_analysis(engine, _mapping_analysis_specs())
        ms = _gen_map(ca, analysis_id)
        assert ms.status_code == 201, ms.text
        set_id = ms.json()["id"]
        rows_resp = ca.get(f"/api/v1/skill-mapping-sets/{set_id}?limit=200")
        assert rows_resp.status_code == 200, rows_resp.text
        review_ledger: dict[str, Any] | None = None
        rejected_row_id: str | None = None
        for row in rows_resp.json()["rows"]:
            if row["review_status"] != "needs_review":
                continue
            if row["mapping_status"] == "ambiguous":
                body: dict[str, Any] = {"action": "reject"}
                if rejected_row_id is None:
                    body["note"] = sentinel
                rkey = new_key()
                rr = _review(ca, set_id, row["id"], body, rkey)
                assert rr.status_code == 200, rr.text
                if rejected_row_id is None:
                    data = rr.json()
                    assert set(data) == {"rows", "summary"}
                    noted = [r for r in data["rows"] if r["review_note"] == sentinel]
                    assert noted, data
                    assert set(data["summary"]) >= {
                        "matched_count",
                        "unresolved_count",
                        "rejected_count",
                        "ambiguous_count",
                        "unmapped_count",
                        "unresolved_requirement_ids",
                        "row_counts",
                    }
                    ledger = _ledger(engine, rkey)
                    assert len(ledger) == 1, ledger
                    assert ledger[0]["resource_type"] == "skill_mapping_set"
                    assert ledger[0]["response_status"] == 200
                    assert ledger[0]["response_json"] == data
                    assert set(ledger[0]["response_json"]) == {"rows", "summary"}
                    assert any(
                        r["review_note"] == sentinel for r in ledger[0]["response_json"]["rows"]
                    )
                    replay = _review(ca, set_id, row["id"], body, rkey)
                    assert replay.status_code == 200 and replay.json() == data
                    review_ledger = ledger[0]
                    rejected_row_id = row["id"]
            else:
                rr = _review(ca, set_id, row["id"], {"action": "approve"})
                assert rr.status_code == 200, rr.text
        assert rejected_row_id is not None and review_ledger is not None
        conf = _confirm_map(ca, set_id)
        assert conf.status_code == 200, conf.text
        assert sentinel not in conf.text
        # ---- M1/M3 fixtures for owners A (2 profiles), B, C; D stays empty ----
        p_a1, rev_a1 = _create_confirmed_profile(ca, engine)
        _p_a2, _rev_a2 = _create_confirmed_profile(ca, engine)
        g_a = _generate_gap(ca, rev_a1, analysis_id)
        assert g_a.status_code == 201, g_a.text
        gap_a_id = g_a.json()["id"]
        assert sentinel not in g_a.text
        gc_a = _confirm_gap(ca, gap_a_id)
        assert gc_a.status_code == 200, gc_a.text
        assert sentinel not in gc_a.text
        snap_resp = ca.get(f"/api/v1/gap-analyses/{gap_a_id}/snapshot")
        assert snap_resp.status_code == 200, snap_resp.text
        snap_json = snap_resp.json()["input_snapshot_json"]
        rejected = snap_json["mapping"]["rejected_candidates"]
        assert any(r["review_note"] == sentinel for r in rejected), rejected
        # scope: allowed reads expose the copy; other read/write paths do not echo it
        assert sentinel in ca.get(f"/api/v1/skill-mapping-sets/{set_id}?limit=200").text
        assert sentinel not in ca.get(f"/api/v1/gap-analyses/{gap_a_id}").text
        assert sentinel not in ca.get("/api/v1/gap-analyses?limit=200").text
        hist = ca.get(
            f"/api/v1/gap-analyses/{gap_a_id}/items?include_rejected_history=true&limit=200"
        )
        assert hist.status_code == 200 and sentinel in hist.text
        plain = ca.get(f"/api/v1/gap-analyses/{gap_a_id}/items?limit=200")
        assert plain.status_code == 200 and sentinel not in plain.text
        assert sentinel not in ca.get(f"/api/v1/career-profiles/{p_a1}").text
        assert sentinel not in ca.get(f"/api/v1/career-profile-revisions/{rev_a1}").text
    with d05_client(engine, owner_b) as cb:
        _p_b, rev_b = _create_confirmed_profile(cb, engine)
        g_b = _generate_gap(cb, rev_b, analysis_id)
        assert g_b.status_code == 201, g_b.text
        assert _confirm_gap(cb, g_b.json()["id"]).status_code == 200
    with d05_client(engine, owner_c) as cc:
        _create_confirmed_profile(cc, engine)

    # ---- runtime observation: startup reconcile + 3s window keep every row/hash ----
    with engine.connect() as conn:
        baseline = _fingerprint(conn, owners)
    for src in sorted((ROOT / "apps" / "api" / "app").rglob("*.py")):
        assert not CLEANUP_PATTERNS.search(src.read_text(encoding="utf-8")), src
    observed_seconds = 0
    with d05_client(engine, owner_a) as obs:
        with engine.connect() as conn:
            assert _fingerprint(conn, owners) == baseline
        for _ in range(3):
            time.sleep(1.0)
            observed_seconds += 1
            assert obs.get("/api/v1/health").status_code == 200
            assert obs.get(f"/api/v1/career-profiles/{p_a1}").status_code == 200
            assert obs.get(f"/api/v1/gap-analyses/{gap_a_id}").status_code == 200
            with engine.connect() as conn:
                assert _fingerprint(conn, owners) == baseline

    # ---- multi-owner controlled clear matrix, one transaction, always rolled back ----
    conn = engine.connect()
    trans = conn.begin()
    try:
        counts_before = {o: _owner_counts(conn, o) for o in owners}
        hashes_before = {t: _table_state(conn, t) for t in NON_PERSONAL_HASH_TABLES}
        export_before = _build_personal_export(conn, owner_a)
        export_copy = copy.deepcopy(export_before)
        dumped_export = json.dumps(export_before, ensure_ascii=False, default=str)
        assert sentinel in dumped_export
        m2_rows_before = _m2_rows(conn, set_id)
        assert any(r["review_note"] == sentinel for r in m2_rows_before)
        m2_ledger_before = _m2_ledger(conn, set_id)
        assert any(
            sentinel in json.dumps(r["response_json"], ensure_ascii=False) for r in m2_ledger_before
        )
        assert not _all_zero(counts_before[owner_a])
        assert not _all_zero(counts_before[owner_b])
        assert not _all_zero(counts_before[owner_c])
        assert _all_zero(counts_before[owner_d])
        deleted_a = _clear_owner_p3(conn, owner_a)
        assert deleted_a["career_profiles"] == 2
        assert deleted_a["gap_analyses"] == 1
        assert deleted_a["p3_idempotency"] > 0
        assert _all_zero(_owner_counts(conn, owner_a))
        assert _owner_counts(conn, owner_b) == counts_before[owner_b]
        assert _owner_counts(conn, owner_c) == counts_before[owner_c]
        assert (
            _scalar(
                conn,
                "select count(*) from gap_analyses where id = :g",
                g=uuid.UUID(gap_a_id),
            )
            == 0
        )
        # M2 shared rows and M2-09 full ledger survive the owner clear
        assert _m2_rows(conn, set_id) == m2_rows_before
        assert _m2_ledger(conn, set_id) == m2_ledger_before
        assert any(
            sentinel in json.dumps(r["response_json"], ensure_ascii=False)
            for r in _m2_ledger(conn, set_id)
        )
        # P1/P2/M2 source hashes + counts unchanged; export copy intact
        after_hashes = {t: _table_state(conn, t) for t in NON_PERSONAL_HASH_TABLES}
        assert after_hashes == hashes_before
        assert export_before == export_copy
        deleted_c = _clear_owner_p3(conn, owner_c)
        assert deleted_c["career_profiles"] == 1 and deleted_c["gap_analyses"] == 0
        assert _all_zero(_owner_counts(conn, owner_c))
        assert _owner_counts(conn, owner_b) == counts_before[owner_b]
        assert {t: _table_state(conn, t) for t in NON_PERSONAL_HASH_TABLES} == hashes_before
        assert export_before == export_copy
        trans.rollback()
    finally:
        if trans.is_active:
            trans.rollback()
        conn.close()

    # rollback restores every owner row and the M3 snapshot review_note copy
    with d05_client(engine, owner_a) as ca2:
        restored = ca2.get(f"/api/v1/gap-analyses/{gap_a_id}/snapshot")
        assert restored.status_code == 200, restored.text
        assert sentinel in restored.text
    with engine.connect() as conn:
        restored_counts = {o: _owner_counts(conn, o) for o in owners}
    assert restored_counts == counts_before
    assert sentinel not in caplog.text
    note(
        "m2_review_response_keys",
        ["rows", "summary"],
        "m2_review_ledger_full_match",
        True,
        "m2_review_replay_identical",
        True,
        "m3_snapshot_review_note_copy",
        True,
        "scope_allowed_paths_clean",
        True,
        "runtime_observation_seconds",
        observed_seconds,
        "auto_cleanup_primitives_in_app",
        False,
        "multi_owner_clear_matrix",
        True,
        "m2_shared_rows_and_ledger_survive_clear",
        True,
        "p1_p2_m2_hashes_unchanged",
        True,
        "export_copy_invariant",
        True,
        "clear_drill_rolled_back",
        True,
    )
