"""T1.4 schema introspection + constraint behavior tests (workbench_test only).

Verifies the ACTUAL database structure created by 0002 against the frozen
design (P1_DESIGN 1.3 §5, P1_T1_PLAN R3b §2.3/§2.4, plan §6 items 9/10):
tables, column types/nullability, FK RESTRICT, unique constraints, indexes
(including partial unique predicates via pg_indexes), CHECK constraints —
then exercises constraint BEHAVIOR with real inserts (never inferred from
introspection alone). All migrations go through the same-connection guard.
"""

from collections.abc import Iterator
from uuid import UUID

import pytest
from sqlalchemy import Engine, SmallInteger, create_engine, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.jd.entities import (
    IdempotencyRecord,
    JdAnalysis,
    Job,
    JobRevision,
    Requirement,
    RequirementEvidence,
    Run,
)
from tests.test_migration_0002 import (
    P1_TABLES,
    P2_TABLES,
    ensure_test_database,
    upgrade_head_guarded,
)

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def engine() -> Iterator[Engine]:
    url = ensure_test_database()
    upgrade_head_guarded(url)
    eng = create_engine(url, connect_args={"connect_timeout": 3})
    yield eng
    eng.dispose()


@pytest.fixture()
def session(engine: Engine) -> Iterator[Session]:
    with Session(engine) as s:
        yield s
        s.rollback()


# ---------------------------------------------------------------------------
# Row builders (synthetic data only)
# ---------------------------------------------------------------------------


def _job(session: Session) -> Job:
    job = Job(title="Synthetic role")
    session.add(job)
    session.flush()
    return job


def _revision(session: Session, job: Job, version: int = 1) -> JobRevision:
    rev = JobRevision(
        job_id=job.id,
        version=version,
        raw_jd="Synthetic JD text.",
        content_hash="a" * 64,
        metadata_json={"title": None, "company": None, "source_url": None},
    )
    session.add(rev)
    session.flush()
    return rev


def _run(session: Session, rev: JobRevision, status: str = "queued") -> Run:
    run = Run(job_revision_id=rev.id, workflow="jd_intelligence", status=status)
    session.add(run)
    session.flush()
    return run


def _analysis(
    session: Session,
    rev: JobRevision,
    version: int = 1,
    status: str = "draft",
    run_id: UUID | None = None,
) -> JdAnalysis:
    analysis = JdAnalysis(
        job_revision_id=rev.id,
        run_id=run_id,
        version=version,
        status=status,
        origin="llm",
        schema_version="1.1",
        taxonomy_version="1.0",
        summary_json={},
        unknowns_json=[],
        provenance_json={},
    )
    session.add(analysis)
    session.flush()
    return analysis


def _requirement(session: Session, analysis: JdAnalysis, key: str = "cap.a") -> Requirement:
    req = Requirement(
        analysis_id=analysis.id,
        capability_key=key,
        name="Synthetic capability",
        category="backend",
        description="Synthetic description.",
        technologies=[],
        requirement_type="unspecified",
        requirement_type_source="inferred",
        importance="medium",
        source_type="explicit",
        sort_order=0,
    )
    session.add(req)
    session.flush()
    return req


def _evidence(
    session: Session, req: Requirement, start: int = 0, end: int = 1
) -> RequirementEvidence:
    ev = RequirementEvidence(
        requirement_id=req.id,
        segment_id="S001",
        source_quote="S",
        start_offset=start,
        end_offset=end,
    )
    session.add(ev)
    session.flush()
    return ev


def _idempotency(
    session: Session, status: int = 201, operation: str = "jobs:create"
) -> IdempotencyRecord:
    rec = IdempotencyRecord(
        operation=operation,
        idempotency_key="key-1",
        request_hash="b" * 64,
        resource_type="job",
        resource_id=UUID(int=1),
        response_status=status,
        response_json={},
    )
    session.add(rec)
    session.flush()
    return rec


def _expect_integrity_error(session: Session, obj: object) -> None:
    with pytest.raises(IntegrityError):
        with session.begin_nested():
            session.add(obj)
            session.flush()


# ---------------------------------------------------------------------------
# Introspection: structure (plan §6 item 9)
# ---------------------------------------------------------------------------

# token -> (type family, length or None)
EXPECTED_COLUMNS: dict[str, dict[str, tuple[str, int | None, bool]]] = {
    "jobs": {
        "id": ("uuid", None, False),
        "title": ("str", 200, True),
        "company": ("str", 200, True),
        "source_url": ("text", None, True),
        "status": ("str", 20, False),
        "created_at": ("ts", None, False),
        "updated_at": ("ts", None, False),
    },
    "job_revisions": {
        "id": ("uuid", None, False),
        "job_id": ("uuid", None, False),
        "version": ("int", None, False),
        "raw_jd": ("text", None, False),
        "content_hash": ("char", 64, False),
        "metadata_json": ("jsonb", None, False),
        "created_at": ("ts", None, False),
    },
    "runs": {
        "id": ("uuid", None, False),
        "job_revision_id": ("uuid", None, False),
        "workflow": ("str", 100, False),
        "status": ("str", 20, False),
        "provider": ("str", 100, True),
        "model": ("str", 150, True),
        "prompt_version": ("str", 30, True),
        "attempt_count": ("int", None, False),
        "checkpoint_json": ("jsonb", None, True),
        "error_json": ("jsonb", None, True),
        "usage_json": ("jsonb", None, True),
        "retry_of_run_id": ("uuid", None, True),
        "cancel_requested_at": ("ts", None, True),
        "started_at": ("ts", None, True),
        "finished_at": ("ts", None, True),
        "created_at": ("ts", None, False),
        "updated_at": ("ts", None, False),
    },
    "jd_analyses": {
        "id": ("uuid", None, False),
        "job_revision_id": ("uuid", None, False),
        "run_id": ("uuid", None, True),
        "parent_analysis_id": ("uuid", None, True),
        "version": ("int", None, False),
        "status": ("str", 20, False),
        "origin": ("str", 20, False),
        "schema_version": ("str", 30, False),
        "taxonomy_version": ("str", 30, False),
        "summary_json": ("jsonb", None, False),
        "unknowns_json": ("jsonb", None, False),
        "provenance_json": ("jsonb", None, False),
        "created_at": ("ts", None, False),
        "updated_at": ("ts", None, False),
        "confirmed_at": ("ts", None, True),
    },
    "requirements": {
        "id": ("uuid", None, False),
        "analysis_id": ("uuid", None, False),
        "capability_key": ("str", 150, False),
        "name": ("str", 200, False),
        "category": ("str", 50, False),
        "description": ("text", None, False),
        "technologies": ("jsonb", None, False),
        "requirement_type": ("str", 30, False),
        "requirement_type_source": ("str", 20, False),
        "importance": ("str", 20, False),
        "source_type": ("str", 20, False),
        "reasoning_summary": ("text", None, True),
        "sort_order": ("int", None, False),
        "created_at": ("ts", None, False),
    },
    "requirement_evidence": {
        "id": ("uuid", None, False),
        "requirement_id": ("uuid", None, False),
        "segment_id": ("str", 30, False),
        "source_quote": ("text", None, False),
        "start_offset": ("int", None, False),
        "end_offset": ("int", None, False),
        "created_at": ("ts", None, False),
    },
    "idempotency_records": {
        "id": ("uuid", None, False),
        "operation": ("str", 200, False),
        "idempotency_key": ("str", 128, False),
        "request_hash": ("char", 64, False),
        "resource_type": ("str", 50, False),
        "resource_id": ("uuid", None, False),
        "response_status": ("smallint", None, False),
        "response_json": ("jsonb", None, False),
        "created_at": ("ts", None, False),
    },
}


def _type_matches(col_type: object, token: str, length: int | None) -> bool:
    from sqlalchemy import CHAR, DateTime, Integer, String, Text, Uuid
    from sqlalchemy.dialects.postgresql import JSONB

    if token == "uuid":
        return isinstance(col_type, Uuid)
    if token == "str":
        return isinstance(col_type, String) and col_type.length == length
    if token == "char":
        return isinstance(col_type, CHAR) and col_type.length == length
    if token == "text":
        return isinstance(col_type, Text)
    if token == "int":
        return isinstance(col_type, Integer) and not isinstance(col_type, SmallInteger)
    if token == "smallint":
        return isinstance(col_type, SmallInteger)
    if token == "ts":
        return isinstance(col_type, DateTime) and col_type.timezone is True
    if token == "jsonb":
        return isinstance(col_type, JSONB)
    return False


def test_p1_and_p2_business_tables_exist(engine: Engine) -> None:
    # Remediation Issue C (PO authorized): exact expected set = alembic_version
    # + P1 seven + P2 three; exact set comparison preserved, all other P1
    # constraint tests below are untouched.
    names = set(inspect(engine).get_table_names())
    assert P1_TABLES <= names
    # P3.1 adds migrations 0007-0009 (14 P3 tables, frozen D05/D03 schema);
    # the exact-set assertion is extended, not weakened.
    p3_tables = {
        "career_profiles",
        "career_profile_revisions",
        "education_records",
        "work_experience_records",
        "career_goals",
        "skill_catalog",
        "profile_skills",
        "skill_assessments",
        "career_skill_evidence",
        "jd_skill_mapping_sets",
        "jd_requirement_skill_mappings",
        "gap_analyses",
        "gap_analysis_items",
        "gap_recommendations",
    }
    # MVP Career Pack adds migration 0010 (one new table career_packs).
    mvp_cp_tables = {"career_packs"}
    # MVP Application Ready adds 0011 (resumes) and 0012 (interview_practices).
    mvp_ar_tables = {"resumes", "interview_practices"}
    assert (
        names - P1_TABLES
        == {"alembic_version"} | P2_TABLES | p3_tables | mvp_cp_tables | mvp_ar_tables
    )


def test_column_types_and_nullability(engine: Engine) -> None:
    insp = inspect(engine)
    for table, expected in EXPECTED_COLUMNS.items():
        actual = {c["name"]: c for c in insp.get_columns(table)}
        assert set(actual) == set(expected), table
        for name, (token, length, nullable) in expected.items():
            col = actual[name]
            assert _type_matches(col["type"], token, length), f"{table}.{name} type"
            assert col["nullable"] is nullable, f"{table}.{name} nullable"


EXPECTED_FKS: dict[str, set[tuple[str, str]]] = {
    "jobs": set(),
    "job_revisions": {("job_id", "jobs")},
    "runs": {("job_revision_id", "job_revisions"), ("retry_of_run_id", "runs")},
    "jd_analyses": {
        ("job_revision_id", "job_revisions"),
        ("run_id", "runs"),
        ("parent_analysis_id", "jd_analyses"),
    },
    "requirements": {("analysis_id", "jd_analyses")},
    "requirement_evidence": {("requirement_id", "requirements")},
    "idempotency_records": set(),
}


def test_foreign_keys_all_restrict(engine: Engine) -> None:
    insp = inspect(engine)
    for table, expected in EXPECTED_FKS.items():
        fks = insp.get_foreign_keys(table)
        actual = {(fk["constrained_columns"][0], fk["referred_table"]) for fk in fks}
        assert actual == expected, table
        for fk in fks:
            assert fk["options"].get("ondelete") == "RESTRICT", f"{table}.{fk['name']}"


EXPECTED_UNIQUES: dict[str, set[str]] = {
    "job_revisions": {"uq_job_revisions_job_version"},
    "jd_analyses": {"uq_jd_analyses_revision_version"},
    "requirements": {"uq_requirements_analysis_capability"},
    "idempotency_records": {"uq_idempotency_operation_key"},
}


def test_unique_constraints(engine: Engine) -> None:
    insp = inspect(engine)
    for table, expected in EXPECTED_UNIQUES.items():
        names = {c["name"] for c in insp.get_unique_constraints(table)}
        assert expected <= names, table


EXPECTED_INDEXES: dict[str, set[str]] = {
    "jobs": {"ix_jobs_status_created_id"},
    "runs": {
        "ix_runs_revision_status_created",
        "uq_runs_active_per_revision",
        "ix_runs_retry_of_run_id",
    },
    "jd_analyses": {
        "uq_jd_analyses_run_id",
        "uq_jd_analyses_draft_per_revision",
        "uq_jd_analyses_confirmed_per_revision",
        "ix_jd_analyses_parent_analysis_id",
    },
    "requirement_evidence": {"ix_requirement_evidence_requirement"},
}


def test_indexes_present_with_unique_flags(engine: Engine) -> None:
    insp = inspect(engine)
    unique_expected = {
        "uq_runs_active_per_revision",
        "uq_jd_analyses_run_id",
        "uq_jd_analyses_draft_per_revision",
        "uq_jd_analyses_confirmed_per_revision",
    }
    for table, expected in EXPECTED_INDEXES.items():
        indexes = {ix["name"]: ix for ix in insp.get_indexes(table)}
        assert expected <= set(indexes), table
        for name in expected:
            assert bool(indexes[name]["unique"]) is (name in unique_expected), name


def test_partial_unique_index_predicates(engine: Engine) -> None:
    checks = {
        "uq_runs_active_per_revision": ("queued", "running"),
        "uq_jd_analyses_run_id": ("run_id IS NOT NULL",),
        "uq_jd_analyses_draft_per_revision": ("draft",),
        "uq_jd_analyses_confirmed_per_revision": ("confirmed",),
    }
    with engine.connect() as conn:
        for name, tokens in checks.items():
            indexdef = conn.execute(
                text("SELECT indexdef FROM pg_indexes WHERE indexname = :n"), {"n": name}
            ).scalar_one()
            assert "UNIQUE" in indexdef, name
            assert "WHERE" in indexdef, name
            for token in tokens:
                assert token in indexdef, f"{name}: missing {token}"
        desc_def = conn.execute(
            text("SELECT indexdef FROM pg_indexes WHERE indexname = 'ix_jobs_status_created_id'")
        ).scalar_one()
        assert "created_at DESC" in desc_def


EXPECTED_CHECKS: dict[str, set[str]] = {
    "jobs": {"ck_jobs_status"},
    "job_revisions": {"ck_job_revisions_version_positive"},
    "runs": {"ck_runs_status", "ck_runs_attempt_count_non_negative"},
    "jd_analyses": {
        "ck_jd_analyses_version_positive",
        "ck_jd_analyses_status",
        "ck_jd_analyses_origin",
    },
    "requirements": {
        "ck_requirements_category",
        "ck_requirements_requirement_type",
        "ck_requirements_requirement_type_source",
        "ck_requirements_importance",
        "ck_requirements_source_type",
        "ck_requirements_sort_order_non_negative",
    },
    "requirement_evidence": {"ck_requirement_evidence_offsets"},
    "idempotency_records": {"ck_idempotency_records_response_status"},
}


def test_check_constraints_present(engine: Engine) -> None:
    with engine.connect() as conn:
        for table, expected in EXPECTED_CHECKS.items():
            rows = conn.execute(
                text(
                    "SELECT conname FROM pg_constraint "
                    "WHERE conrelid = CAST(:t AS regclass) AND contype = 'c'"
                ),
                {"t": f"public.{table}"},
            ).scalars()
            assert expected <= set(rows), table


# ---------------------------------------------------------------------------
# Constraint behavior (plan §6 item 10) — real inserts, real rejections
# ---------------------------------------------------------------------------


def test_duplicate_revision_version_rejected(session: Session) -> None:
    job = _job(session)
    _revision(session, job, version=1)
    dup = JobRevision(
        job_id=job.id,
        version=1,
        raw_jd="Other text.",
        content_hash="c" * 64,
        metadata_json={},
    )
    _expect_integrity_error(session, dup)


def test_second_active_run_rejected_then_allowed_after_success(session: Session) -> None:
    rev = _revision(session, _job(session))
    run1 = _run(session, rev, "queued")
    _expect_integrity_error(session, Run(job_revision_id=rev.id, workflow="jd_intelligence"))
    run1.status = "succeeded"
    session.flush()
    run2 = _run(session, rev, "queued")  # allowed after terminal state
    _expect_integrity_error(
        session, Run(job_revision_id=rev.id, workflow="jd_intelligence", status="running")
    )
    assert run2.status == "queued"


def test_draft_confirmed_uniqueness_superseded_unlimited(session: Session) -> None:
    rev = _revision(session, _job(session))
    a1 = _analysis(session, rev, version=1, status="draft")
    _expect_integrity_error(
        session,
        JdAnalysis(
            job_revision_id=rev.id, version=2, status="draft", origin="llm",
            schema_version="1.1", taxonomy_version="1.0",
            summary_json={}, unknowns_json=[], provenance_json={},
        ),
    )
    a1.status = "superseded"
    session.flush()
    a2 = _analysis(session, rev, version=2, status="draft")
    a2.status = "confirmed"
    session.flush()
    _expect_integrity_error(
        session,
        JdAnalysis(
            job_revision_id=rev.id, version=3, status="confirmed", origin="manual",
            schema_version="1.1", taxonomy_version="1.0",
            summary_json={}, unknowns_json=[], provenance_json={},
        ),
    )
    _analysis(session, rev, version=3, status="superseded")
    _analysis(session, rev, version=4, status="superseded")  # unlimited history


def test_run_id_unique_and_multiple_null_allowed(session: Session) -> None:
    job = _job(session)
    rev1 = _revision(session, job, version=1)
    rev2 = _revision(session, job, version=2)
    rev3 = _revision(session, job, version=3)
    run = _run(session, rev1)
    _analysis(session, rev1, run_id=run.id)
    _expect_integrity_error(
        session,
        JdAnalysis(
            job_revision_id=rev2.id, version=1, status="draft", origin="llm",
            schema_version="1.1", taxonomy_version="1.0", run_id=run.id,
            summary_json={}, unknowns_json=[], provenance_json={},
        ),
    )
    _analysis(session, rev2, run_id=None)  # manual, NULL allowed
    _analysis(session, rev3, run_id=None)  # multiple NULLs allowed


def test_duplicate_capability_key_rejected(session: Session) -> None:
    analysis = _analysis(session, _revision(session, _job(session)))
    _requirement(session, analysis, key="cap.a")
    dup = Requirement(
        analysis_id=analysis.id,
        capability_key="cap.a",
        name="Other",
        category="backend",
        description="d",
        technologies=[],
        requirement_type="unspecified",
        requirement_type_source="inferred",
        importance="low",
        source_type="explicit",
        sort_order=1,
    )
    _expect_integrity_error(session, dup)


def test_invalid_enum_values_rejected(session: Session) -> None:
    job = _job(session)
    rev = _revision(session, job)
    analysis = _analysis(session, rev)
    req = _requirement(session, analysis)
    _expect_integrity_error(session, Job(status="bogus"))
    _expect_integrity_error(
        session, Run(job_revision_id=rev.id, workflow="jd_intelligence", status="bogus")
    )
    _expect_integrity_error(
        session,
        JdAnalysis(
            job_revision_id=rev.id, version=9, status="superseded", origin="bogus",
            schema_version="1.1", taxonomy_version="1.0",
            summary_json={}, unknowns_json=[], provenance_json={},
        ),
    )
    bad_req = Requirement(
        analysis_id=analysis.id, capability_key="cap.bad", name="n", category="backend",
        description="d", technologies=[], requirement_type="unspecified",
        requirement_type_source="bogus", importance="low", source_type="explicit", sort_order=0,
    )
    _expect_integrity_error(session, bad_req)
    bad_cat = Requirement(
        analysis_id=analysis.id, capability_key="cap.bad2", name="n", category="bogus",
        description="d", technologies=[], requirement_type="unspecified",
        requirement_type_source="inferred", importance="low", source_type="explicit", sort_order=0,
    )
    _expect_integrity_error(session, bad_cat)
    assert req.id is not None


def test_non_positive_versions_rejected(session: Session) -> None:
    job = _job(session)
    _expect_integrity_error(
        session,
        JobRevision(
            job_id=job.id, version=0, raw_jd="x", content_hash="d" * 64, metadata_json={}
        ),
    )
    rev = _revision(session, job)
    _expect_integrity_error(
        session,
        JdAnalysis(
            job_revision_id=rev.id, version=0, status="draft", origin="llm",
            schema_version="1.1", taxonomy_version="1.0",
            summary_json={}, unknowns_json=[], provenance_json={},
        ),
    )


def test_invalid_evidence_offsets_rejected(session: Session) -> None:
    req = _requirement(session, _analysis(session, _revision(session, _job(session))))
    _expect_integrity_error(
        session,
        RequirementEvidence(
            requirement_id=req.id, segment_id="S001", source_quote="q",
            start_offset=-1, end_offset=2,
        ),
    )
    _expect_integrity_error(
        session,
        RequirementEvidence(
            requirement_id=req.id, segment_id="S001", source_quote="q",
            start_offset=1, end_offset=1,
        ),
    )
    _evidence(session, req, start=0, end=1)  # valid boundary passes


def test_response_status_out_of_range_rejected(session: Session) -> None:
    _expect_integrity_error(session, _idempotency_obj(session, status=99))
    _expect_integrity_error(session, _idempotency_obj(session, status=600))
    _idempotency(session, status=201)


def _idempotency_obj(session: Session, status: int) -> IdempotencyRecord:
    return IdempotencyRecord(
        operation="jobs:create",
        idempotency_key=f"key-{status}",
        request_hash="e" * 64,
        resource_type="job",
        resource_id=UUID(int=2),
        response_status=status,
        response_json={},
    )


def test_negative_counters_rejected(session: Session) -> None:
    rev = _revision(session, _job(session))
    _expect_integrity_error(
        session,
        Run(job_revision_id=rev.id, workflow="jd_intelligence", attempt_count=-1),
    )
    analysis = _analysis(session, rev)
    _expect_integrity_error(
        session,
        Requirement(
            analysis_id=analysis.id, capability_key="cap.neg", name="n", category="backend",
            description="d", technologies=[], requirement_type="unspecified",
            requirement_type_source="inferred", importance="low", source_type="explicit",
            sort_order=-1,
        ),
    )
