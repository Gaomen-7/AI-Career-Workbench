"""P3.1 D05 G07 lifecycle / governance drill tests (workbench_test only).

Covers T-D05-G07-P07, P08/P09, N04-N07, N08-N12, B01-B03 and N13 with synthetic
data. Export and controlled-clear drills execute inside rolled-back transactions;
no public export/clear endpoint and no repository delete primitive is added.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import Engine, bindparam, create_engine, text
from sqlalchemy.engine import Connection
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import app.services.gap_analyses as gap_service
from app.core.errors import AppError
from app.services.skill_catalog import SeedCatalogService
from tests.test_migration_0002 import (
    P3_HEAD_VERSION,
    _reset_public_schema,
    ensure_test_database,
    upgrade_head_guarded,
)
from tests.test_p3_gap_api import (
    _confirm_gap,
    _create_active_mapping,
    _create_confirmed_profile,
    _generate_gap,
)
from tests.test_p3_profiles_api import _client

pytestmark = pytest.mark.integration

REPO_ROOT = Path(__file__).resolve().parents[3]
P3_MIGRATIONS = [
    REPO_ROOT / "apps/api/migrations/versions/0007_p3_career_profile.py",
    REPO_ROOT / "apps/api/migrations/versions/0008_p3_skill_mapping.py",
    REPO_ROOT / "apps/api/migrations/versions/0009_p3_gap_analysis.py",
]
P3_APP_FILES = [
    "apps/api/app/api/career_profiles.py",
    "apps/api/app/api/skills.py",
    "apps/api/app/api/skill_mappings.py",
    "apps/api/app/api/gap_analyses.py",
    "apps/api/app/repositories/career_profiles.py",
    "apps/api/app/repositories/skill_catalog.py",
    "apps/api/app/repositories/skill_mappings.py",
    "apps/api/app/repositories/gap_analyses.py",
    "apps/api/app/services/career_profiles.py",
    "apps/api/app/services/skill_catalog.py",
    "apps/api/app/services/skill_mappings.py",
    "apps/api/app/services/gap_analyses.py",
    "apps/api/app/services/p3_idempotency.py",
]
NON_PERSONAL_HASH_TABLES = [
    "jobs",
    "job_revisions",
    "runs",
    "jd_analyses",
    "requirements",
    "requirement_evidence",
    "projects",
    "git_repositories",
    "project_repositories",
    "git_snapshots",
    "git_snapshot_files",
    "engineering_evidence",
    "project_audits",
    "audit_evidence_links",
    "project_contributions",
    "skill_catalog",
    "jd_skill_mapping_sets",
    "jd_requirement_skill_mappings",
]


@pytest.fixture(scope="module")
def engine() -> Iterator[Engine]:
    url = ensure_test_database()
    upgrade_head_guarded(url)
    eng = create_engine(url, connect_args={"connect_timeout": 3})
    with Session(eng) as session:
        with session.begin():
            SeedCatalogService.import_seed(session)
    yield eng
    eng.dispose()


def _owner() -> str:
    return "g07-" + uuid.uuid4().hex[:10]


def _table_state(conn: Connection, table: str) -> tuple[int, str]:
    row = conn.execute(
        text(
            "select count(*), coalesce(md5(string_agg(h, '' order by h)), 'empty') "
            f"from (select md5(row_to_json(t)::text) as h from {table} t) s"
        )
    ).one()
    return int(row[0]), str(row[1])


def _scalar(conn: Connection, sql: str, **params: Any) -> int:
    return int(conn.execute(text(sql), params).scalar_one())


OWNER_COUNT_QUERIES: dict[str, str] = {
    "career_profiles": "select count(*) from career_profiles where owner_id = :o",
    "career_profile_revisions": (
        "select count(*) from career_profile_revisions r "
        "join career_profiles p on p.id = r.profile_id where p.owner_id = :o"
    ),
    "education_records": (
        "select count(*) from education_records c join career_profile_revisions r "
        "on r.id = c.revision_id join career_profiles p on p.id = r.profile_id "
        "where p.owner_id = :o"
    ),
    "work_experience_records": (
        "select count(*) from work_experience_records c join career_profile_revisions r "
        "on r.id = c.revision_id join career_profiles p on p.id = r.profile_id "
        "where p.owner_id = :o"
    ),
    "career_goals": (
        "select count(*) from career_goals c join career_profile_revisions r "
        "on r.id = c.revision_id join career_profiles p on p.id = r.profile_id "
        "where p.owner_id = :o"
    ),
    "profile_skills": (
        "select count(*) from profile_skills c join career_profile_revisions r "
        "on r.id = c.revision_id join career_profiles p on p.id = r.profile_id "
        "where p.owner_id = :o"
    ),
    "skill_assessments": (
        "select count(*) from skill_assessments a join profile_skills ps "
        "on ps.id = a.profile_skill_id join career_profile_revisions r "
        "on r.id = ps.revision_id join career_profiles p on p.id = r.profile_id "
        "where p.owner_id = :o"
    ),
    "career_skill_evidence": (
        "select count(*) from career_skill_evidence e join profile_skills ps "
        "on ps.id = e.profile_skill_id join career_profile_revisions r "
        "on r.id = ps.revision_id join career_profiles p on p.id = r.profile_id "
        "where p.owner_id = :o"
    ),
    "gap_analyses": (
        "select count(*) from gap_analyses g join career_profile_revisions r "
        "on r.id = g.career_profile_revision_id join career_profiles p "
        "on p.id = r.profile_id where p.owner_id = :o"
    ),
    "gap_analysis_items": (
        "select count(*) from gap_analysis_items i join gap_analyses g "
        "on g.id = i.analysis_id join career_profile_revisions r "
        "on r.id = g.career_profile_revision_id join career_profiles p "
        "on p.id = r.profile_id where p.owner_id = :o"
    ),
    "gap_recommendations": (
        "select count(*) from gap_recommendations rc join gap_analyses g "
        "on g.id = rc.analysis_id join career_profile_revisions r "
        "on r.id = g.career_profile_revision_id join career_profiles p "
        "on p.id = r.profile_id where p.owner_id = :o"
    ),
    "p3_idempotency": (
        "select count(*) from idempotency_records where "
        "(resource_type = 'career_profile' and resource_id in "
        "(select id from career_profiles where owner_id = :o)) or "
        "(resource_type = 'profile_revision' and resource_id in "
        "(select r.id from career_profile_revisions r join career_profiles p "
        "on p.id = r.profile_id where p.owner_id = :o)) or "
        "(resource_type = 'gap_analysis' and resource_id in "
        "(select g.id from gap_analyses g join career_profile_revisions r "
        "on r.id = g.career_profile_revision_id join career_profiles p "
        "on p.id = r.profile_id where p.owner_id = :o))"
    ),
}


def _owner_counts(conn: Connection, owner: str) -> dict[str, int]:
    return {name: _scalar(conn, sql, o=owner) for name, sql in OWNER_COUNT_QUERIES.items()}


def _all_zero(counts: dict[str, int]) -> bool:
    return all(value == 0 for value in counts.values())


def _expanding(sql: str, **lists: list[Any]) -> Any:
    stmt = text(sql)
    for name in lists:
        stmt = stmt.bindparams(bindparam(name, expanding=True))
    return stmt


def _ids(conn: Connection, sql: str, **params: Any) -> list[Any]:
    stmt = _expanding(sql, **{k: v for k, v in params.items() if isinstance(v, list)})
    return [row[0] for row in conn.execute(stmt, params).all()]


def _clear_owner_p3(conn: Connection, owner: str) -> dict[str, int]:
    """Explicit D05 10.8 order (no cascade/truncate), all inside caller transaction."""
    profile_ids = _ids(
        conn, "select id from career_profiles where owner_id = :o", o=owner
    )
    deleted: dict[str, int] = {}
    if not profile_ids:
        for table in (
            "gap_recommendations",
            "gap_analysis_items",
            "gap_analyses",
            "p3_idempotency",
            "career_skill_evidence",
            "skill_assessments",
            "profile_skills",
            "education_records",
            "work_experience_records",
            "career_goals",
            "career_profile_revisions",
            "career_profiles",
        ):
            deleted[table] = 0
        return deleted
    revision_ids = _ids(
        conn,
        "select id from career_profile_revisions where profile_id in :ids",
        ids=profile_ids,
    )
    gap_ids = [
        row[0]
        for row in conn.execute(
            _expanding(
                "select id from gap_analyses where career_profile_revision_id in :ids",
                ids=revision_ids,
            ),
            {"ids": revision_ids},
        ).all()
    ]
    by_revisions = (
        "(select id from career_profile_revisions where profile_id in "
        "(select id from career_profiles where owner_id = :o))"
    )
    by_gaps = f"(select id from gap_analyses where career_profile_revision_id in {by_revisions})"
    by_profile_skills = f"(select id from profile_skills where revision_id in {by_revisions})"
    steps: list[tuple[str, str]] = [
        ("gap_recommendations", f"delete from gap_recommendations where analysis_id in {by_gaps}"),
        ("gap_analysis_items", f"delete from gap_analysis_items where analysis_id in {by_gaps}"),
        (
            "gap_analyses",
            f"delete from gap_analyses where career_profile_revision_id in {by_revisions}",
        ),
    ]
    for table, sql in steps:
        deleted[table] = conn.execute(text(sql), {"o": owner}).rowcount
    idem_deleted = 0
    for resource_type, ids in (
        ("career_profile", profile_ids),
        ("profile_revision", revision_ids),
        ("gap_analysis", gap_ids),
    ):
        if ids:
            idem_deleted += conn.execute(
                _expanding(
                    "delete from idempotency_records where resource_type = :rt "
                    "and resource_id in :ids",
                    ids=ids,
                ),
                {"rt": resource_type, "ids": ids},
            ).rowcount
    deleted["p3_idempotency"] = idem_deleted
    steps2: list[tuple[str, str]] = [
        (
            "career_skill_evidence",
            "delete from career_skill_evidence where profile_skill_id in " + by_profile_skills,
        ),
        (
            "skill_assessments",
            "delete from skill_assessments where profile_skill_id in " + by_profile_skills,
        ),
        ("profile_skills", "delete from profile_skills where revision_id in " + by_revisions),
        ("education_records", "delete from education_records where revision_id in " + by_revisions),
        (
            "work_experience_records",
            "delete from work_experience_records where revision_id in " + by_revisions,
        ),
        ("career_goals", "delete from career_goals where revision_id in " + by_revisions),
        (
            "career_profile_revisions",
            "delete from career_profile_revisions where profile_id in "
            "(select id from career_profiles where owner_id = :o)",
        ),
        ("career_profiles", "delete from career_profiles where owner_id = :o"),
    ]
    for table, sql in steps2:
        deleted[table] = conn.execute(text(sql), {"o": owner}).rowcount
    return deleted


def _rows(conn: Connection, sql: str, **params: Any) -> list[dict[str, Any]]:
    stmt = _expanding(sql, **{k: v for k, v in params.items() if isinstance(v, list)})
    return [dict(row) for row in conn.execute(stmt, params).mappings().all()]


def _build_personal_export(conn: Connection, owner: str) -> dict[str, Any]:
    """Offline export-scope design drill (D05 10.6), read-only, synthetic data only."""
    tables: dict[str, list[dict[str, Any]]] = {}
    tables["career_profiles"] = _rows(
        conn, "select * from career_profiles where owner_id = :o order by id", o=owner
    )
    rev_join = (
        "join career_profile_revisions r on r.id = {col} "
        "join career_profiles p on p.id = r.profile_id where p.owner_id = :o"
    )
    tables["career_profile_revisions"] = _rows(
        conn,
        "select r.* from career_profile_revisions r join career_profiles p "
        "on p.id = r.profile_id where p.owner_id = :o order by r.id",
        o=owner,
    )
    for child in ("education_records", "work_experience_records", "career_goals", "profile_skills"):
        tables[child] = _rows(
            conn,
            f"select c.* from {child} c " + rev_join.format(col="c.revision_id") + " order by c.id",
            o=owner,
        )
    for child in ("skill_assessments", "career_skill_evidence"):
        tables[child] = _rows(
            conn,
            f"select c.* from {child} c join profile_skills ps on ps.id = c.profile_skill_id "
            "join career_profile_revisions r on r.id = ps.revision_id "
            "join career_profiles p on p.id = r.profile_id where p.owner_id = :o order by c.id",
            o=owner,
        )
    gap_join = (
        "join career_profile_revisions r on r.id = g.career_profile_revision_id "
        "join career_profiles p on p.id = r.profile_id where p.owner_id = :o"
    )
    tables["gap_analyses"] = _rows(
        conn,
        "select g.* from gap_analyses g " + gap_join + " order by g.id",
        o=owner,
    )
    for child, col in (
        ("gap_analysis_items", "analysis_id"),
        ("gap_recommendations", "analysis_id"),
    ):
        tables[child] = _rows(
            conn,
            f"select c.* from {child} c join gap_analyses g on g.id = c.{col} "
            + gap_join
            + " order by c.id",
            o=owner,
        )
    skill_ids = sorted(
        {str(row["skill_id"]) for row in tables["profile_skills"]}
        | {
            str(row["target_skill_id"])
            for row in tables["gap_analysis_items"]
            if row["target_skill_id"] is not None
        }
    )
    mapping_ids = sorted({str(row["mapping_set_id"]) for row in tables["gap_analyses"]})
    jd_ids = sorted({str(row["jd_analysis_id"]) for row in tables["gap_analyses"]})
    job_rev_ids = sorted({str(row["job_revision_id"]) for row in tables["gap_analyses"]})
    tables["jd_skill_mapping_sets"] = (
        _rows(
            conn,
            "select * from jd_skill_mapping_sets where id in :ids order by id",
            ids=mapping_ids,
        )
        if mapping_ids
        else []
    )
    tables["jd_requirement_skill_mappings"] = (
        _rows(
            conn,
            "select * from jd_requirement_skill_mappings where mapping_set_id in :ids order by id",
            ids=mapping_ids,
        )
        if mapping_ids
        else []
    )
    usable_skills = sorted(
        set(skill_ids)
        | {
            str(row["skill_id"])
            for row in tables["jd_requirement_skill_mappings"]
            if row.get("skill_id") is not None
        }
    )
    tables["skill_catalog"] = (
        _rows(conn, "select * from skill_catalog where id in :ids order by id", ids=usable_skills)
        if usable_skills
        else []
    )
    tables["jd_analyses"] = (
        _rows(conn, "select * from jd_analyses where id in :ids order by id", ids=jd_ids)
        if jd_ids
        else []
    )
    req_ids = [
        row[0]
        for row in conn.execute(
            _expanding("select id from requirements where analysis_id in :ids", ids=jd_ids),
            {"ids": jd_ids},
        ).all()
    ] if jd_ids else []
    tables["requirements"] = (
        _rows(
            conn,
            "select * from requirements where analysis_id in :ids order by id",
            ids=jd_ids,
        )
        if jd_ids
        else []
    )
    tables["requirement_evidence"] = (
        _rows(
            conn,
            "select * from requirement_evidence where requirement_id in :ids order by id",
            ids=req_ids,
        )
        if req_ids
        else []
    )
    tables["job_revisions"] = (
        _rows(conn, "select * from job_revisions where id in :ids order by id", ids=job_rev_ids)
        if job_rev_ids
        else []
    )
    job_ids = [str(row["job_id"]) for row in tables["job_revisions"]]
    tables["jobs"] = (
        _rows(conn, "select * from jobs where id in :ids order by id", ids=job_ids)
        if job_ids
        else []
    )
    # P2 only as ID references (no P2 content, files or verification data).
    p2_refs = {
        "engineering_evidence_ids": sorted(
            {
                str(row["engineering_evidence_id"])
                for row in tables["career_skill_evidence"]
                if row["engineering_evidence_id"] is not None
            }
        ),
        "project_contribution_ids": sorted(
            {
                str(row["project_contribution_id"])
                for row in tables["career_skill_evidence"]
                if row["project_contribution_id"] is not None
            }
        ),
    }
    profile_ids = sorted({str(row["id"]) for row in tables["career_profiles"]})
    revision_ids = sorted({str(row["id"]) for row in tables["career_profile_revisions"]})
    gap_ids = sorted({str(row["id"]) for row in tables["gap_analyses"]})
    idem_sql_parts: list[str] = []
    idem_params: dict[str, Any] = {}
    for idx, (rt, ids) in enumerate(
        (
            ("career_profile", profile_ids),
            ("profile_revision", revision_ids),
            ("skill_mapping_set", mapping_ids),
            ("gap_analysis", gap_ids),
        )
    ):
        if ids:
            key = f"ids{idx}"
            idem_sql_parts.append(f"(resource_type = :rt{idx} and resource_id in :{key})")
            idem_params[f"rt{idx}"] = rt
            idem_params[key] = ids
    idem_rows: list[dict[str, Any]] = []
    if idem_sql_parts:
        idem_stmt = _expanding(
            "select id, operation, idempotency_key, request_hash, resource_type, resource_id, "
            "response_status, response_json, created_at from idempotency_records where "
            + " or ".join(idem_sql_parts)
            + " order by id",
            **{k: v for k, v in idem_params.items() if isinstance(v, list)},
        )
        for row in conn.execute(idem_stmt, idem_params).mappings().all():
            item = dict(row)
            raw_key = str(item.pop("idempotency_key"))
            item["idempotency_key_sha256"] = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
            idem_rows.append(item)
    tables["idempotency_records"] = idem_rows
    manifest_tables: dict[str, dict[str, Any]] = {}
    for name, rows in tables.items():
        payload = json.dumps(rows, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")
        manifest_tables[name] = {
            "row_count": len(rows),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }
    manifest = {
        "format_version": "p3.personal_export.v1",
        "generated_at": datetime.now(UTC).isoformat(),
        "owner_id": owner,
        "source_schema_revision": P3_HEAD_VERSION,
        "table_counts": {name: len(rows) for name, rows in tables.items()},
        "tables": manifest_tables,
        "p2_refs": p2_refs,
        "exclusions": [
            "other_owner_personal_data",
            "unrelated_catalog_and_mapping_data",
            "secrets_and_environment",
            "upload_file_bytes_and_paths",
            "original_idempotency_key",
            "p2_content",
        ],
    }
    return {"tables": tables, "manifest": manifest, "p2_refs": p2_refs}


def test_g07_p08_p09_n08_n12_service_level_matrix(
    engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = _owner()
    with _client(engine, owner) as client:
        _profile_id, revision_id = _create_confirmed_profile(client, engine)
        analysis_id, _set_id = _create_active_mapping(client, engine)
        ok = _generate_gap(client, revision_id, analysis_id)
        assert ok.status_code == 201, ok.text
        gap_id = ok.json()["id"]
        items = client.get(f"/api/v1/gap-analyses/{gap_id}/items?limit=200").json()["items"]
        by_kind = {item["item_kind"] for item in items}
        assert "requirement_unresolved" in by_kind and len(by_kind) >= 2
        for item in items:
            if item["item_kind"] == "requirement_unresolved":
                assert item["required_theory_level"] is None
                assert item["required_practice_level"] is None
            else:
                assert item["required_theory_level"] in (1, 2, 3, 4)
                assert item["required_practice_level"] in (1, 2, 3, 4)
        def counts() -> tuple[int, int]:
            with engine.connect() as conn:
                return (
                    _scalar(conn, "select count(*) from gap_analyses"),
                    _scalar(conn, "select count(*) from idempotency_records"),
                )
        original_thresholds = gap_service.thresholds_for
        invalid_pairs: list[tuple[int | None, int | None]] = [
            (0, 3),
            (3, 0),
            (5, 3),
            (3, 5),
            (0, 0),
            (5, 5),
            (None, 3),
            (3, None),
            (None, None),
        ]
        for pair in invalid_pairs:
            monkeypatch.setattr(
                gap_service,
                "thresholds_for",
                lambda rt, imp, p=pair: (p[0], p[1], "hard"),
            )
            before = counts()
            resp = _generate_gap(client, revision_id, analysis_id)
            assert resp.status_code == 422, (pair, resp.text)
            assert resp.json()["code"] == "analysis_integrity_error"
            assert counts() == before
        monkeypatch.setattr(gap_service, "thresholds_for", original_thresholds)
        for pair in ((1, 4), (4, 1)):
            monkeypatch.setattr(
                gap_service,
                "thresholds_for",
                lambda rt, imp, p=pair: (p[0], p[1], "hard"),
            )
            resp = _generate_gap(client, revision_id, analysis_id)
            assert resp.status_code == 201, (pair, resp.text)
            detail_id = resp.json()["id"]
            detail_items = client.get(
                f"/api/v1/gap-analyses/{detail_id}/items?limit=200"
            ).json()["items"]
            for item in detail_items:
                if item["item_kind"] != "requirement_unresolved":
                    assert (
                        item["required_theory_level"],
                        item["required_practice_level"],
                    ) == pair
        monkeypatch.setattr(gap_service, "thresholds_for", original_thresholds)
        original_builder = gap_service._build_items_and_recommendations
        for pair in ((3, None), (None, 3), (3, 3)):
            def patched(
                snapshot: dict[str, Any],
                children: dict[str, list[Any]],
                p: tuple[int | None, int | None] = pair,
            ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
                item_dicts, rec_dicts, summary = original_builder(snapshot, children)
                for item in item_dicts:
                    if item["item_kind"] == "requirement_unresolved":
                        item["required_theory_level"] = p[0]
                        item["required_practice_level"] = p[1]
                        break
                return item_dicts, rec_dicts, summary
            monkeypatch.setattr(gap_service, "_build_items_and_recommendations", patched)
            before = counts()
            resp = _generate_gap(client, revision_id, analysis_id)
            assert resp.status_code == 422, (pair, resp.text)
            assert resp.json()["code"] == "analysis_integrity_error"
            assert counts() == before
        monkeypatch.setattr(gap_service, "_build_items_and_recommendations", original_builder)


def test_g07_n13_static_cross_reference(engine: Engine) -> None:
    plan = (REPO_ROOT / "docs/p3/P3_IMPLEMENTATION_PLAN_R1.4.md").read_text(encoding="utf-8")
    i01 = next(line for line in plan.splitlines() if line.startswith("| I-01 |"))
    for phrase in (
        "默认不物理删除",
        "受控清除",
        "§10.8",
        "M2 工作区共享数据",
        "不属于该清除范围",
        "ON DELETE RESTRICT",
        "显式删除",
        "不依赖级联",
    ):
        assert phrase in i01, phrase
    assert "默认不设置 TTL" in plan and "不执行自动删除" in plan
    assert "禁止静默级联删除" in plan
    for rel in P3_APP_FILES:
        src = (REPO_ROOT / rel).read_text(encoding="utf-8")
        lower = src.lower()
        assert "on delete cascade" not in lower, rel
        assert "truncate" not in lower, rel
        assert "delete(" not in src, rel
        assert "delete_from" not in src, rel
        assert "@router.delete" not in src, rel
    for path in P3_MIGRATIONS:
        src = path.read_text(encoding="utf-8")
        assert not re.search(r"ON DELETE CASCADE", src, re.IGNORECASE), path
        assert "TRUNCATE" not in src, path
        fk_count = src.count("sa.ForeignKeyConstraint(")
        restrict_count = src.count("ondelete=\"RESTRICT\"")
        assert fk_count == restrict_count and fk_count > 0, (path, fk_count, restrict_count)
    for rel in ("apps/api/app/main.py", "apps/api/app/api/career_profiles.py"):
        assert "apscheduler" not in (REPO_ROOT / rel).read_text(encoding="utf-8").lower()
    with _client(engine) as client:
        paths = client.app.openapi()["paths"]
        p3_prefixes = (
            "/api/v1/career-profiles",
            "/api/v1/career-profile-revisions",
            "/api/v1/skills",
            "/api/v1/skill-mapping-sets",
            "/api/v1/gap-analyses",
        )
        for path, ops in paths.items():
            if path.startswith(p3_prefixes):
                assert "delete" not in ops, path
                assert not any(
                    token in path for token in ("export", "erase", "purge", "clear")
                ), path


def test_g07_n05_no_public_export_or_clear_endpoints(engine: Engine) -> None:
    with _client(engine) as client:
        paths = set(client.app.openapi()["paths"])
        # MVP Career Pack adds one owner-scoped, confirmed+fresh gated Markdown
        # export route; MVP Application Ready adds the resume Markdown export
        # route (same confirmed+fresh gate). Every other export/erase/purge/GDPR
        # route stays absent.
        approved_export_paths = {
            "/api/v1/career-packs/{pack_id}/export",
            "/api/v1/resumes/{resume_id}/export",
        }
        assert not any(
            token in path.lower()
            for path in paths
            if path not in approved_export_paths
            for token in ("/export", "/erase", "/purge", "/gdpr", "personal-data")
        )
        career_pack_paths = [p for p in paths if p.startswith("/api/v1/career-packs")]
        assert career_pack_paths
        assert all(
            "delete" not in client.app.openapi()["paths"][path] for path in career_pack_paths
        )
        some_uuid = str(uuid.uuid4())
        probes = [
            ("POST", "/api/v1/export", {}),
            ("GET", "/api/v1/exports", {}),
            ("POST", f"/api/v1/projects/{some_uuid}/export", {}),
            ("POST", "/api/v1/career-profiles/export", {}),
            ("POST", f"/api/v1/career-profiles/{some_uuid}/erase", {}),
            ("DELETE", f"/api/v1/career-profiles/{some_uuid}", {}),
            ("POST", f"/api/v1/gap-analyses/{some_uuid}/purge", {}),
            ("POST", "/api/v1/admin/clear-owner", {}),
        ]
        for method, path, kwargs in probes:
            resp = client.request(method, path, json=kwargs)
            assert resp.status_code in (404, 405), (method, path, resp.status_code)


def test_g07_n06_n07_b01_b02_b03_export_and_clear_drill(engine: Engine) -> None:
    owner_a, owner_b, owner_c, owner_d = _owner(), _owner(), _owner(), _owner()
    with _client(engine, owner_a) as ca, _client(engine, owner_b) as cb:
        _p_a1, rev_a1 = _create_confirmed_profile(ca, engine)
        _p_a2, _rev_a2 = _create_confirmed_profile(ca, engine)
        analysis_id, mapping_set_id = _create_active_mapping(ca, engine)
        gap_a = _generate_gap(ca, rev_a1, analysis_id)
        assert gap_a.status_code == 201, gap_a.text
        assert _confirm_gap(ca, gap_a.json()["id"]).status_code == 200
        _p_b, rev_b = _create_confirmed_profile(cb, engine)
        gap_b = _generate_gap(cb, rev_b, analysis_id)
        assert gap_b.status_code == 201, gap_b.text
        assert _confirm_gap(cb, gap_b.json()["id"]).status_code == 200
        gap_b_id = gap_b.json()["id"]
        # Unrelated mapping set (different analysis) that must never be exported.
        other_analysis_id, other_set_id = _create_active_mapping(ca, engine)
    with _client(engine, owner_c) as cc:
        _p_c, _rev_c = _create_confirmed_profile(cc, engine)
    with engine.connect() as conn:
        profile_a_ids = _ids(
            conn, "select id from career_profiles where owner_id = :o", o=owner_a
        )
        assert len(profile_a_ids) == 2
        gap_b_row = conn.execute(
            text("select career_profile_revision_id from gap_analyses where id = :g"),
            {"g": gap_b_id},
        ).one()
        rev_b_id = str(gap_b_row[0])
        export = _build_personal_export(conn, owner_a)
        export_before = copy.deepcopy(export)
        tables = export["tables"]
        manifest = export["manifest"]
        assert manifest["format_version"] == "p3.personal_export.v1"
        assert (
            manifest["owner_id"] == owner_a
            and manifest["source_schema_revision"] == P3_HEAD_VERSION
        )
        assert "p2_refs" in manifest and "exclusions" in manifest
        for name, rows in tables.items():
            assert manifest["tables"][name]["row_count"] == len(rows)
            payload = json.dumps(
                rows, ensure_ascii=False, sort_keys=True, default=str
            ).encode("utf-8")
            assert manifest["tables"][name]["sha256"] == hashlib.sha256(payload).hexdigest()
        assert {row["owner_id"] for row in tables["career_profiles"]} == {owner_a}
        dumped = json.dumps(export, ensure_ascii=False, default=str)
        assert str(gap_b_id) not in dumped and str(rev_b_id) not in dumped
        assert other_set_id not in dumped
        exported_catalog_ids = {str(row["id"]) for row in tables["skill_catalog"]}
        with engine.connect() as c2:
            unreferenced = _ids(
                c2,
                "select id from skill_catalog where id not in :ids limit 5",
                ids=sorted(uuid.UUID(x) for x in exported_catalog_ids),
            )
        assert unreferenced and all(str(x) not in exported_catalog_ids for x in unreferenced)
        assert "engineering_evidence" not in tables and "project_contributions" not in tables
        for row in tables["idempotency_records"]:
            assert "idempotency_key" not in row
            assert len(row["idempotency_key_sha256"]) == 64
        for secret_token in ("DATABASE_URL", "postgresql+psycopg"):
            assert secret_token not in dumped
        assert mapping_set_id in {str(row["id"]) for row in tables["jd_skill_mapping_sets"]}
        assert other_set_id not in {str(row["id"]) for row in tables["jd_skill_mapping_sets"]}
        assert len(tables["gap_analyses"]) >= 1
        assert all(str(r["id"]) != gap_b_id for r in tables["gap_analyses"])
        assert tables["idempotency_records"], "expected P3 idempotency rows in export"
        # ---- controlled clear drill inside one rolled-back transaction ----
        conn.rollback()
        trans = conn.begin()
        try:
            counts_before = {
                owner: _owner_counts(conn, owner) for owner in (owner_a, owner_b, owner_c, owner_d)
            }
            hashes_before = {t: _table_state(conn, t) for t in NON_PERSONAL_HASH_TABLES}
            m2_ledger_before = _scalar(
                conn,
                "select count(*) from idempotency_records "
                "where resource_type = 'skill_mapping_set'",
            )
            assert m2_ledger_before > 0
            assert not _all_zero(counts_before[owner_a])
            assert not _all_zero(counts_before[owner_b])
            assert not _all_zero(counts_before[owner_c])
            assert _all_zero(counts_before[owner_d])
            wrong_order = [
                "delete from career_profiles where owner_id = :o",
                (
                    "delete from gap_analyses where career_profile_revision_id in "
                    "(select r.id from career_profile_revisions r join career_profiles p "
                    "on p.id = r.profile_id where p.owner_id = :o)"
                ),
                "delete from jd_skill_mapping_sets where id = :set_id",
                "delete from jd_analyses where id = :aid",
                "delete from jobs where id = (select job_id from job_revisions where id = "
                "(select job_revision_id from gap_analyses where id = :gap_id limit 1))",
                "delete from skill_catalog where id = (select skill_id from profile_skills "
                "where revision_id = (select id from career_profile_revisions where "
                "profile_id = (select id from career_profiles where owner_id = :o limit 1)) "
                "limit 1)",
            ]
            params: dict[str, Any] = {
                "o": owner_a,
                "set_id": mapping_set_id,
                "aid": analysis_id,
                "gap_id": gap_a.json()["id"],
            }
            for idx, sql in enumerate(wrong_order):
                raised = False
                try:
                    with conn.begin_nested():
                        conn.execute(text(sql), params)
                except IntegrityError:
                    raised = True
                assert raised, f"wrong-order delete {idx} did not raise: {sql}"
            assert {
                owner: _owner_counts(conn, owner) for owner in (owner_a, owner_b, owner_c, owner_d)
            } == counts_before
            # N07: injected mid-clear failure rolls back the whole nested transaction.
            with pytest.raises(RuntimeError):
                with conn.begin_nested():
                    conn.execute(
                        text(
                            "delete from gap_recommendations where analysis_id in "
                            "(select id from gap_analyses where career_profile_revision_id in "
                            "(select r.id from career_profile_revisions r join career_profiles p "
                            "on p.id = r.profile_id where p.owner_id = :o))"
                        ),
                        {"o": owner_a},
                    )
                    raise RuntimeError("injected clear failure")
            assert _owner_counts(conn, owner_a) == counts_before[owner_a]
            deleted_a = _clear_owner_p3(conn, owner_a)
            assert deleted_a["career_profiles"] == 2 and deleted_a["gap_analyses"] >= 1
            assert deleted_a["p3_idempotency"] > 0
            assert _all_zero(_owner_counts(conn, owner_a))
            assert _owner_counts(conn, owner_b) == counts_before[owner_b]
            assert _owner_counts(conn, owner_c) == counts_before[owner_c]
            assert _all_zero(_clear_owner_p3(conn, owner_d))
            deleted_c = _clear_owner_p3(conn, owner_c)
            assert deleted_c["career_profiles"] == 1 and deleted_c["gap_analyses"] == 0
            assert _all_zero(_owner_counts(conn, owner_c))
            assert _owner_counts(conn, owner_b) == counts_before[owner_b]
            hashes_after = {t: _table_state(conn, t) for t in NON_PERSONAL_HASH_TABLES}
            assert hashes_after == hashes_before
            # M2 shared mapping ledger stays intact after owner clear.
            assert (
                _scalar(
                    conn,
                    "select count(*) from idempotency_records "
                    "where resource_type = 'skill_mapping_set'",
                )
                == m2_ledger_before
            )
            # Export copy is unaffected by the clear drill (B03).
            assert export == export_before
            trans.rollback()
        finally:
            if trans.is_active:
                trans.rollback()
        restored = {owner: _owner_counts(conn, owner) for owner in (owner_a, owner_b, owner_c)}
        assert restored[owner_a] == counts_before[owner_a]
        assert restored[owner_b] == counts_before[owner_b]
        assert restored[owner_c] == counts_before[owner_c]


def test_g07_p07_seed_import_and_empty_catalog_boundary() -> None:
    url = ensure_test_database()
    _reset_public_schema(url)
    upgrade_head_guarded(url)
    eng = create_engine(url, connect_args={"connect_timeout": 3})
    try:
        with eng.connect() as conn:
            assert _scalar(conn, "select count(*) from skill_catalog") == 0
        with Session(eng) as session:
            with session.begin():
                status, first = SeedCatalogService.import_seed(session)
            assert status == 201 and first["seed_version"] == "1.0"
        with Session(eng) as session:
            with session.begin():
                status2, replay = SeedCatalogService.import_seed(session)
            assert status2 == 201 and replay == first
        pkg = SeedCatalogService.load_package().model_dump(mode="json")
        pkg["skills"][0]["description"] = "changed " + uuid.uuid4().hex[:6]
        with Session(eng) as session:
            with pytest.raises(AppError) as excinfo:
                with session.begin():
                    SeedCatalogService.import_seed(session, package=pkg)
            exc = excinfo.value
            assert getattr(exc, "status_code", None) == 409
            assert getattr(exc, "code", None) == "idempotency_conflict"
            assert getattr(exc, "details", None) == {"reason": "seed_version_conflict"}
    finally:
        eng.dispose()
