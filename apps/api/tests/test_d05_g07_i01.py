"""D05 G07-I01: phase-5 full-chain drill (workbench_test only).

Synthetic-data migration head verification + seed import + offline export
manifest consistency + controlled-clear approval/audit/validation chain with
logical snapshot restore and deterministic replay from the clear archive.
The whole clear/restore/replay drill runs inside one rolled-back transaction
and adds no production export/clear/backup/audit capability.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, Engine, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.services.skill_catalog import SeedCatalogService
from tests.d05_support import (
    d05_client,
    make_d05_evidence,
    new_key,
    note,
    record_db_env,
)
from tests.test_migration_0002 import (
    P3_HEAD_VERSION,
    ensure_test_database,
    upgrade_head_guarded,
)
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


@pytest.fixture(scope="module")
def engine() -> Iterator[Engine]:
    url = ensure_test_database()
    assert make_url(url).database == "workbench_test"
    upgrade_head_guarded(url)
    eng = create_engine(url, connect_args={"connect_timeout": 3})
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


def _m2_ledger(conn: Connection, set_id: str) -> list[dict[str, Any]]:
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
    return [dict(r) for r in rows]


def _m2_rows(conn: Connection, set_id: str) -> list[dict[str, Any]]:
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
    return [dict(r) for r in rows]


def _canon(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


def _export_digest(export: dict[str, Any]) -> str:
    manifest = export["manifest"]
    material = {
        "format_version": manifest["format_version"],
        "source_schema_revision": manifest["source_schema_revision"],
        "table_counts": manifest["table_counts"],
        "tables": manifest["tables"],
    }
    return hashlib.sha256(_canon(material).encode("utf-8")).hexdigest()


def _assert_export_manifest_consistent(export: dict[str, Any], owner: str) -> None:
    tables = export["tables"]
    manifest = export["manifest"]
    assert manifest["format_version"] == "p3.personal_export.v1"
    assert manifest["source_schema_revision"] == P3_HEAD_VERSION
    assert manifest["owner_id"] == owner
    assert manifest["table_counts"] == {name: len(rows) for name, rows in tables.items()}
    for name, rows in tables.items():
        payload = _canon(rows).encode("utf-8")
        entry = manifest["tables"][name]
        assert entry["row_count"] == len(rows), name
        assert entry["sha256"] == hashlib.sha256(payload).hexdigest(), name
    idem = tables["idempotency_records"]
    assert all("idempotency_key_sha256" in item for item in idem)
    assert all("idempotency_key" not in item for item in idem)


REQUIRED_APPROVAL_FIELDS = (
    "approval_id",
    "drill",
    "owner_id",
    "scope",
    "approved_by",
    "approval_ref",
    "window",
    "synthetic_only",
)
REQUIRED_AUDIT_KEYS = ("seq", "event", "approval_id", "owner_id")
CLEAR_EVENTS = [
    "clear_requested",
    "approval_verified",
    "pre_clear_verified",
    "cleared",
    "post_clear_verified",
    "archived",
]


def _validate_approval(approval: dict[str, Any], expected_owner: str) -> None:
    for key in REQUIRED_APPROVAL_FIELDS:
        assert key in approval and approval[key] not in (None, ""), key
    assert approval["owner_id"] == expected_owner
    assert approval["scope"] == "full_p3_owner_personal_data_set"
    assert approval["synthetic_only"] is True


def _validate_audit_chain(
    audit: list[dict[str, Any]], approval: dict[str, Any], expected_events: list[str]
) -> None:
    assert [e["event"] for e in audit] == expected_events
    assert [e["seq"] for e in audit] == list(range(1, len(audit) + 1))
    for event in audit:
        for key in REQUIRED_AUDIT_KEYS:
            assert key in event, key
        assert event["approval_id"] == approval["approval_id"]
        assert event["owner_id"] == approval["owner_id"]


def test_d05_g07_i01_full_chain_drill(engine: Engine) -> None:
    # ---- 1) guarded migration head + idempotent seed import on workbench_test ----
    url = ensure_test_database()
    assert make_url(url).database == "workbench_test"
    upgrade_head_guarded(url)
    with engine.connect() as conn:
        db_name = conn.execute(text("SELECT current_database()")).scalar_one()
        assert db_name == "workbench_test"
        version = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        assert version == P3_HEAD_VERSION == "0010"
    with Session(engine) as session:
        with session.begin():
            SeedCatalogService.import_seed(session)
    with engine.connect() as conn:
        seeded_state = _table_state(conn, "skill_catalog")
        seeded_count = _scalar(conn, "select count(*) from skill_catalog")
    assert seeded_count > 0
    with Session(engine) as session:
        with session.begin():
            SeedCatalogService.import_seed(session)
    with engine.connect() as conn:
        assert _table_state(conn, "skill_catalog") == seeded_state

    # ---- 2) synthetic fixtures: M2 set with review_note + M1/M3 owners ----
    sentinel = f"SENTINEL_I01_REVIEW_{uuid.uuid4().hex[:8]}"
    owner_a, owner_b = _owner(), _owner()
    owners = (owner_a, owner_b)
    with d05_client(engine, owner_a) as ca:
        analysis_id = _create_analysis(engine, _mapping_analysis_specs())
        ms = _gen_map(ca, analysis_id)
        assert ms.status_code == 201, ms.text
        set_id = ms.json()["id"]
        rows_resp = ca.get(f"/api/v1/skill-mapping-sets/{set_id}?limit=200")
        assert rows_resp.status_code == 200, rows_resp.text
        noted = False
        for row in rows_resp.json()["rows"]:
            if row["review_status"] != "needs_review":
                continue
            if row["mapping_status"] == "ambiguous":
                body: dict[str, Any] = {"action": "reject"}
                if not noted:
                    body["note"] = sentinel
                    noted = True
                rr = _review(ca, set_id, row["id"], body)
                assert rr.status_code == 200, rr.text
            else:
                rr = _review(ca, set_id, row["id"], {"action": "approve"})
                assert rr.status_code == 200, rr.text
        assert noted
        conf = ca.post(
            f"/api/v1/skill-mapping-sets/{set_id}/confirm",
            json={},
            headers={"Idempotency-Key": new_key()},
        )
        assert conf.status_code == 200, conf.text
        _p_a, rev_a = _create_confirmed_profile(ca, engine)
        g_a = _generate_gap(ca, rev_a, analysis_id)
        assert g_a.status_code == 201, g_a.text
        gap_a_id = g_a.json()["id"]
        assert _confirm_gap(ca, gap_a_id).status_code == 200
    with d05_client(engine, owner_b) as cb:
        _p_b, rev_b = _create_confirmed_profile(cb, engine)
        g_b = _generate_gap(cb, rev_b, analysis_id)
        assert g_b.status_code == 201, g_b.text
        assert _confirm_gap(cb, g_b.json()["id"]).status_code == 200
    with d05_client(engine, owner_a) as ca2:
        snap = ca2.get(f"/api/v1/gap-analyses/{gap_a_id}/snapshot")
        assert snap.status_code == 200, snap.text
        rejected = snap.json()["input_snapshot_json"]["mapping"]["rejected_candidates"]
        assert any(r["review_note"] == sentinel for r in rejected), rejected

    # ---- 3) offline export design drill: manifest hash/count consistency ----
    with engine.connect() as conn:
        export_1 = _build_personal_export(conn, owner_a)
        export_2 = _build_personal_export(conn, owner_a)
    _assert_export_manifest_consistent(export_1, owner_a)
    _assert_export_manifest_consistent(export_2, owner_a)
    assert export_1["tables"] == export_2["tables"]
    assert export_1["manifest"]["tables"] == export_2["manifest"]["tables"]
    assert export_1["manifest"]["table_counts"] == export_2["manifest"]["table_counts"]
    digest_1 = _export_digest(export_1)
    assert digest_1 == _export_digest(export_2)
    assert sentinel in _canon(export_1["tables"])
    assert sentinel not in _canon(export_1["manifest"])

    # ---- 4) approval/audit/validation chain + restore/replay design drill ----
    approval: dict[str, Any] = {
        "approval_id": "phase5-i01-drill-" + uuid.uuid4().hex[:8],
        "drill": "T-D05-G07-I01",
        "owner_id": owner_a,
        "scope": "full_p3_owner_personal_data_set",
        "approved_by": "本会话用户（项目负责人）",
        "approval_ref": "docs/p3/evidence/P3_1_v1.2/phase5_approval.md",
        "window": "本会话一次性演练（单事务内执行并回滚）",
        "synthetic_only": True,
    }
    _validate_approval(approval, owner_a)
    audit: list[dict[str, Any]] = []

    def audit_add(event: str, **payload: Any) -> None:
        audit.append(
            {
                "seq": len(audit) + 1,
                "event": event,
                "approval_id": approval["approval_id"],
                "owner_id": approval["owner_id"],
                "synthetic_only": True,
                **payload,
            }
        )

    conn = engine.connect()
    outer = conn.begin()
    try:
        counts_before = {o: _owner_counts(conn, o) for o in owners}
        assert not _all_zero(counts_before[owner_a])
        assert not _all_zero(counts_before[owner_b])
        non_personal_before = {t: _table_state(conn, t) for t in NON_PERSONAL_HASH_TABLES}
        m2_rows_before = _m2_rows(conn, set_id)
        m2_ledger_before = _m2_ledger(conn, set_id)
        assert any(r["review_note"] == sentinel for r in m2_rows_before)
        assert any(sentinel in _canon(r["response_json"]) for r in m2_ledger_before)
        export_tables_before = _build_personal_export(conn, owner_a)["tables"]
        backup_blob = _canon(export_tables_before)

        audit_add("clear_requested", scope=approval["scope"], approval_ref=approval["approval_ref"])
        audit_add("approval_verified", approved_by=approval["approved_by"])
        audit_add(
            "pre_clear_verified",
            owner_counts=counts_before[owner_a],
            p1_p2_m2_table_digest=hashlib.sha256(_canon(non_personal_before).encode()).hexdigest(),
            export_digest=digest_1,
        )
        sp_clear = conn.begin_nested()
        deleted_1 = _clear_owner_p3(conn, owner_a)
        assert _all_zero(_owner_counts(conn, owner_a))
        assert _owner_counts(conn, owner_b) == counts_before[owner_b]
        assert {t: _table_state(conn, t) for t in NON_PERSONAL_HASH_TABLES} == non_personal_before
        assert _m2_rows(conn, set_id) == m2_rows_before
        assert _m2_ledger(conn, set_id) == m2_ledger_before
        audit_add("cleared", deleted_counts=dict(deleted_1))
        audit_add(
            "post_clear_verified",
            owner_a_all_zero=_all_zero(_owner_counts(conn, owner_a)),
            owner_b_unchanged=_owner_counts(conn, owner_b) == counts_before[owner_b],
            m2_shared_rows_and_ledger_unchanged=True,
            p1_p2_m2_hashes_unchanged=True,
        )
        archive_digest = hashlib.sha256(
            _canon({"approval": approval, "audit": audit}).encode("utf-8")
        ).hexdigest()
        audit_add("archived", archive_digest=archive_digest)
        archive = {
            "archive_version": "p3.clear_archive.v1",
            "approval": approval,
            "audit": list(audit),
            "synthetic_only": True,
        }
        _validate_audit_chain(audit, approval, CLEAR_EVENTS)
        assert not any(sentinel in _canon(e) for e in audit)

        # simulated logical restore: rollback to pre-clear savepoint
        sp_clear.rollback()
        assert {o: _owner_counts(conn, o) for o in owners} == counts_before
        restored_export = _build_personal_export(conn, owner_a)["tables"]
        assert _canon(restored_export) == backup_blob
        assert {t: _table_state(conn, t) for t in NON_PERSONAL_HASH_TABLES} == non_personal_before
        assert _m2_rows(conn, set_id) == m2_rows_before
        assert _m2_ledger(conn, set_id) == m2_ledger_before

        # replay from the recorded clear archive: same owner/plan reproduces the result
        _validate_approval(archive["approval"], owner_a)
        _validate_audit_chain(archive["audit"], archive["approval"], CLEAR_EVENTS)
        archived_cleared = next(e for e in archive["audit"] if e["event"] == "cleared")
        sp_replay = conn.begin_nested()
        deleted_2 = _clear_owner_p3(conn, archive["approval"]["owner_id"])
        assert deleted_2 == archived_cleared["deleted_counts"] == deleted_1
        assert _all_zero(_owner_counts(conn, owner_a))
        assert _owner_counts(conn, owner_b) == counts_before[owner_b]
        assert {t: _table_state(conn, t) for t in NON_PERSONAL_HASH_TABLES} == non_personal_before
        assert _m2_rows(conn, set_id) == m2_rows_before
        assert _m2_ledger(conn, set_id) == m2_ledger_before
        sp_replay.rollback()
        assert {o: _owner_counts(conn, o) for o in owners} == counts_before
        outer.rollback()
    finally:
        if outer.is_active:
            outer.rollback()
        conn.close()

    # all drill mutations rolled back: committed baseline unchanged
    with engine.connect() as conn:
        assert {o: _owner_counts(conn, o) for o in owners} == counts_before
        assert _m2_rows(conn, set_id) == m2_rows_before
    with d05_client(engine, owner_a) as ca3:
        restored_snap = ca3.get(f"/api/v1/gap-analyses/{gap_a_id}/snapshot")
        assert restored_snap.status_code == 200
        assert sentinel in restored_snap.text

    note("migration_head_version", version)
    note("migration_workbench_test_only", db_name == "workbench_test")
    note("seed_import_idempotent", True)
    note("export_manifest_hash_counts_consistent", True)
    note("export_repeat_deterministic", True)
    note("export_digest", digest_1)
    note("approval_chain_complete", True)
    note("audit_events", CLEAR_EVENTS)
    note("audit_no_personal_body", True)
    note("clear_deleted_counts", deleted_1)
    note("multi_owner_isolated", True)
    note("m2_shared_rows_and_ledger_survive_clear", True)
    note("p1_p2_m2_hashes_unchanged", True)
    note("restore_via_savepoint_rollback", True)
    note("replay_from_archive_counts_equal", True)
    note("replay_cleared_state_equal", True)
    note("outer_transaction_rolled_back", True)
    note("synthetic_only", True)
