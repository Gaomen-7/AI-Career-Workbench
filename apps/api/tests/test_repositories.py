"""T1.5 repository tests (P1_T1_PLAN R3b §6 items 6/11).

Offline part: metadata normalization determinism, dual-dedup decision
matrix, operation naming, UNSET sentinel, domain exception payloads.
Integration part (workbench_test ONLY, guarded migrations): version
allocation + FOR UPDATE concurrency smoke, revision dedup matrix with
historical metadata snapshots, bundle atomicity, optimistic metadata
concurrency, run/analysis state primitives, idempotency uniqueness.
"""

import hashlib
import threading
from collections.abc import Iterator
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import Engine, create_engine, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.jd.entities import JdAnalysis, JobRevision, Requirement, RequirementEvidence
from app.domain.jd.enums import (
    AnalysisOrigin,
    AnalysisStatus,
    CapabilityCategory,
    Importance,
    JobStatus,
    RequirementType,
    RequirementTypeSource,
    RunStatus,
    SourceType,
)
from app.domain.jd.schemas import (
    AnalysisBundle,
    EvidenceIn,
    IdempotencyRecordIn,
    JobCreate,
    RequirementIn,
    RevisionCreate,
    RevisionMetadata,
    RunCreate,
)
from app.repositories import (
    UNSET,
    ActiveRunExistsError,
    DomainValidationError,
    VersionConflictError,
    _UnsetType,
    constraint_name,
)
from app.repositories import analyses as analyses_repo
from app.repositories import idempotency as idem_repo
from app.repositories import jobs as jobs_repo
from app.repositories import revisions as revisions_repo
from app.repositories import runs as runs_repo
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded

RAW_JD = "需要 Python 与 SQL。"


def _revision_input(raw: str = RAW_JD, **meta: str | None) -> RevisionCreate:
    return RevisionCreate(raw_jd=raw, metadata=RevisionMetadata(**meta))


def _requirement_input(
    key: str = "programming.python",
    *,
    requirement_type: RequirementType = RequirementType.REQUIRED,
    requirement_type_source: RequirementTypeSource = RequirementTypeSource.EXPLICIT,
    source_type: SourceType = SourceType.EXPLICIT,
    reasoning: str | None = None,
    evidence: list[EvidenceIn] | None = None,
) -> RequirementIn:
    if evidence is None:
        evidence = [
            EvidenceIn(segment_id="S001", source_quote="Python", start_offset=3, end_offset=9)
        ]
    return RequirementIn(
        capability_key=key,
        name="Python",
        category=CapabilityCategory.PROGRAMMING,
        description="Synthetic requirement.",
        technologies=["Python"],
        requirement_type=requirement_type,
        requirement_type_source=requirement_type_source,
        importance=Importance.HIGH,
        source_type=source_type,
        reasoning_summary=reasoning,
        sort_order=0,
        evidence=evidence,
    )


def _bundle(requirements: list[RequirementIn] | None = None) -> AnalysisBundle:
    return AnalysisBundle(
        origin=AnalysisOrigin.LLM,
        summary={"headline": "synthetic"},
        requirements=requirements if requirements is not None else [_requirement_input()],
        unknowns=[{"note": "synthetic unknown"}],
        provenance={"provider": "fixture"},
    )


# ---------------------------------------------------------------------------
# Offline: normalization / dedup decision / operation naming / sentinel
# ---------------------------------------------------------------------------


def test_normalize_metadata_deterministic() -> None:
    a = revisions_repo.normalize_metadata_json(
        {"title": "数据工程师", "company": "Acme", "source_url": "https://x.example/j"}
    )
    b = revisions_repo.normalize_metadata_json(
        {"source_url": "https://x.example/j", "company": "Acme", "title": "数据工程师"}
    )
    assert a == b  # key order irrelevant
    assert "数据工程师" in a  # ensure_ascii=False keeps literals
    assert ", " not in a and '": ' not in a  # compact separators
    empty = revisions_repo.normalize_metadata_json({})
    assert empty == '{"company":null,"source_url":null,"title":null}'
    padded = revisions_repo.normalize_metadata_json({"title": "  X  "})
    assert '"  X  "' in padded  # values verbatim, never trimmed


def test_revision_is_duplicate_matrix() -> None:
    h = hashlib.sha256(RAW_JD.encode("utf-8")).hexdigest()
    m = revisions_repo.normalize_metadata_json({"title": "T"})
    assert revisions_repo.revision_is_duplicate(h, m, h, m) is True
    other_m = revisions_repo.normalize_metadata_json({"title": "T2"})
    assert revisions_repo.revision_is_duplicate(h, m, h, other_m) is False
    other_h = hashlib.sha256(b"different").hexdigest()
    assert revisions_repo.revision_is_duplicate(h, m, other_h, m) is False
    assert revisions_repo.revision_is_duplicate(None, None, h, m) is False


def test_normalize_operation_rules() -> None:
    rid = uuid4()
    assert idem_repo.normalize_operation(idem_repo.OP_JOBS_CREATE) == "jobs:create"
    with pytest.raises(ValueError):
        idem_repo.normalize_operation(idem_repo.OP_JOBS_CREATE, rid)
    assert idem_repo.normalize_operation(idem_repo.OP_JOBS_UPDATE, rid) == f"jobs.update:{rid}"
    assert (
        idem_repo.normalize_operation(idem_repo.OP_ANALYSES_CONFIRM, rid)
        == f"analyses.confirm:{rid}"
    )
    with pytest.raises(ValueError):
        idem_repo.normalize_operation(idem_repo.OP_RUNS_RETRY)
    with pytest.raises(ValueError):
        idem_repo.normalize_operation("jobs.delete", rid)


def test_unset_sentinel_distinct_from_none() -> None:
    assert UNSET is not None
    assert isinstance(UNSET, _UnsetType)
    assert not isinstance(None, _UnsetType)


def test_domain_validation_error_carries_codes() -> None:
    err = DomainValidationError(["a", "b"])
    assert err.codes == ("a", "b")
    assert "a; b" in str(err)


# ---------------------------------------------------------------------------
# Integration fixtures (guarded, workbench_test only)
# ---------------------------------------------------------------------------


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


@pytest.mark.integration
class TestJobsRepository:
    def test_create_get_list_and_status(self, session: Session) -> None:
        job = jobs_repo.create_job(session, JobCreate(title="角色A", company="Acme"))
        assert job.id is not None
        assert job.status == JobStatus.ACTIVE.value
        assert job.created_at is not None and job.updated_at is not None
        assert jobs_repo.get_job(session, job.id) is job
        jobs_repo.create_job(session, JobCreate(title="角色B"))
        jobs_repo.create_job(session, JobCreate(title="角色C"))
        page = jobs_repo.list_jobs(session, limit=2, offset=0)
        assert len(page) == 2
        archived = jobs_repo.set_job_status(session, job.id, JobStatus.ARCHIVED)
        assert archived.status == JobStatus.ARCHIVED.value
        active_only = jobs_repo.list_jobs(session, status=JobStatus.ACTIVE)
        assert job.id not in {j.id for j in active_only}
        restored = jobs_repo.set_job_status(session, job.id, JobStatus.ACTIVE)
        assert restored.status == JobStatus.ACTIVE.value

    def test_metadata_optimistic_concurrency(self, session: Session) -> None:
        job = jobs_repo.create_job(session, JobCreate(title="T0", company="C0"))
        expected = job.updated_at
        updated = jobs_repo.update_job_metadata(session, job.id, expected, title="T1")
        assert updated.title == "T1"
        assert updated.company == "C0"  # UNSET untouched
        assert updated.updated_at != expected  # refreshed by onupdate
        with pytest.raises(VersionConflictError):
            jobs_repo.update_job_metadata(session, job.id, expected, title="T2")
        cleared = jobs_repo.update_job_metadata(
            session, job.id, updated.updated_at, company=None
        )
        assert cleared.company is None  # explicit None clears
        assert cleared.title == "T1"

    def test_lock_helpers_and_missing_targets(self, session: Session) -> None:
        missing = uuid4()
        assert jobs_repo.lock_job_for_update(session, missing) is None
        assert analyses_repo.lock_revision_for_update(session, missing) is None
        with pytest.raises(LookupError):
            revisions_repo.create_revision(session, missing, _revision_input())
        with pytest.raises(LookupError):
            analyses_repo.create_analysis_bundle(session, missing, _bundle())
        with pytest.raises(LookupError):
            jobs_repo.update_job_metadata(session, missing, datetime.now(UTC), title="x")

    def test_optimistic_concurrency_stale_session_rejected(self, engine: Engine) -> None:
        """Two independent Sessions (review Issue 2): A reads the old timestamp,
        B modifies and commits, A's stale-timestamp update must conflict and
        B's data must survive. populate_existing refreshes A's identity map."""
        with Session(engine) as setup:
            job = jobs_repo.create_job(setup, JobCreate(title="T0", company="C0"))
            setup.commit()
            job_id = job.id
        with Session(engine) as sess_a:
            job_a = jobs_repo.get_job(sess_a, job_id)
            assert job_a is not None
            old_ts = job_a.updated_at  # A caches the old timestamp
            with Session(engine) as sess_b:
                job_b = jobs_repo.get_job(sess_b, job_id)
                assert job_b is not None
                jobs_repo.update_job_metadata(sess_b, job_id, job_b.updated_at, title="T-B")
                sess_b.commit()  # B wins and commits
            with pytest.raises(VersionConflictError):
                jobs_repo.update_job_metadata(sess_a, job_id, old_ts, title="T-A")
            sess_a.rollback()
        with Session(engine) as verify:
            final = jobs_repo.get_job(verify, job_id)
            assert final is not None
            assert final.title == "T-B"  # B's data preserved


@pytest.mark.integration
class TestRevisionsRepository:
    def test_dedup_matrix_and_snapshot_preservation(self, session: Session) -> None:
        job = jobs_repo.create_job(session, JobCreate())
        r1 = revisions_repo.create_revision(session, job.id, _revision_input())
        assert r1.version == 1
        assert r1.content_hash == hashlib.sha256(RAW_JD.encode("utf-8")).hexdigest()
        # same raw + same metadata -> reuse latest, no new row
        again = revisions_repo.create_revision(session, job.id, _revision_input())
        assert again.id == r1.id
        count = session.scalar(
            select(func.count()).select_from(JobRevision).where(JobRevision.job_id == job.id)
        )
        assert count == 1
        # same raw, each metadata field changed -> new revision, old snapshot intact
        r2 = revisions_repo.create_revision(session, job.id, _revision_input(title="新标题"))
        assert r2.version == 2 and r2.id != r1.id
        assert r2.content_hash == r1.content_hash  # hash covers raw_jd only
        assert r1.metadata_json == {"title": None, "company": None, "source_url": None}
        r3 = revisions_repo.create_revision(session, job.id, _revision_input(company="Acme"))
        assert r3.version == 3
        r4 = revisions_repo.create_revision(
            session, job.id, _revision_input(source_url="https://x.example/j")
        )
        assert r4.version == 4
        # different raw -> new revision
        r5 = revisions_repo.create_revision(session, job.id, _revision_input(raw="完全不同的 JD"))
        assert r5.version == 5 and r5.content_hash != r1.content_hash
        # reuse only against the LATEST revision
        latest_dup = revisions_repo.create_revision(
            session, job.id, _revision_input(raw="完全不同的 JD")
        )
        assert latest_dup.id == r5.id
        stale_dup = revisions_repo.create_revision(session, job.id, _revision_input())
        assert stale_dup.id != r1.id and stale_dup.version == 6
        assert revisions_repo.get_latest_revision(session, job.id).id == stale_dup.id
        assert [r.version for r in revisions_repo.list_revisions(session, job.id)] == [
            1, 2, 3, 4, 5, 6,
        ]
        assert revisions_repo.get_revision(session, r2.id).metadata_json["title"] == "新标题"

    def test_for_update_concurrency_smoke(self, engine: Engine) -> None:
        with Session(engine) as setup:
            job = jobs_repo.create_job(setup, JobCreate())
            revisions_repo.create_revision(setup, job.id, _revision_input())
            setup.commit()
            job_id = job.id
        versions: list[int] = []
        errors: list[Exception] = []

        def worker(raw: str) -> None:
            try:
                with Session(engine) as s:
                    rev = revisions_repo.create_revision(s, job_id, _revision_input(raw=raw))
                    s.commit()
                    versions.append(rev.version)
            except Exception as exc:  # surfaced to assertions below
                errors.append(exc)

        threads = [
            threading.Thread(target=worker, args=(f"并发 JD {i}",)) for i in range(2)
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)
        assert not any(t.is_alive() for t in threads)
        assert errors == []
        assert sorted(versions) == [2, 3]  # serialized by the jobs row lock


@pytest.mark.integration
class TestAnalysesRepository:
    def test_bundle_atomic_write_and_readback(self, session: Session) -> None:
        job = jobs_repo.create_job(session, JobCreate())
        rev = revisions_repo.create_revision(session, job.id, _revision_input())
        bundle = _bundle(
            [
                _requirement_input(),
                # legal dual-source combination (ADR-P1-006): inferred capability
                # + required necessity with explicit classification source
                _requirement_input(
                    key="backend.fastapi",
                    source_type=SourceType.INFERRED,
                    reasoning="Synthetic reasoning.",
                    evidence=[
                        EvidenceIn(
                            segment_id="S001", source_quote="SQL", start_offset=12, end_offset=15
                        )
                    ],
                ),
                _requirement_input(
                    key="other.unspecified",
                    requirement_type=RequirementType.UNSPECIFIED,
                    requirement_type_source=RequirementTypeSource.INFERRED,
                    evidence=[],
                ),
            ]
        )
        analysis = analyses_repo.create_analysis_bundle(session, rev.id, bundle)
        assert analysis.version == 1
        assert analysis.status == AnalysisStatus.DRAFT.value
        reqs = list(
            session.scalars(
                select(Requirement).where(Requirement.analysis_id == analysis.id)
            )
        )
        assert len(reqs) == 3
        evs = list(
            session.scalars(
                select(RequirementEvidence).where(
                    RequirementEvidence.requirement_id.in_([r.id for r in reqs])
                )
            )
        )
        assert len(evs) == 2
        assert analyses_repo.get_latest_analysis(session, rev.id).id == analysis.id
        assert analyses_repo.get_analysis(session, analysis.id) is analysis

    def test_validation_failure_writes_nothing(self, session: Session) -> None:
        job = jobs_repo.create_job(session, JobCreate())
        rev = revisions_repo.create_revision(session, job.id, _revision_input())
        bad_bundles = [
            _bundle([_requirement_input(), _requirement_input()]),  # duplicate key
            _bundle(
                [
                    _requirement_input(
                        evidence=[
                            EvidenceIn(
                                segment_id="S001", source_quote="Python",
                                start_offset=0, end_offset=6,
                            )
                        ]
                    )
                ]
            ),  # slice mismatch
            _bundle(
                [
                    _requirement_input(
                        requirement_type_source=RequirementTypeSource.INFERRED
                    )
                ]
            ),  # required + inferred classification source
        ]
        for bundle in bad_bundles:
            with pytest.raises(DomainValidationError):
                analyses_repo.create_analysis_bundle(session, rev.id, bundle)
        assert session.scalar(
            select(func.count()).select_from(JdAnalysis).where(JdAnalysis.job_revision_id == rev.id)
        ) == 0
        # workbench_test is shared across test modules; scope the no-write
        # assertion to this revision's analyses (Requirement rows are immutable
        # and FK-linked to an analysis, so any write would be visible here).
        analysis_ids = select(JdAnalysis.id).where(JdAnalysis.job_revision_id == rev.id)
        assert (
            session.scalar(
                select(func.count())
                .select_from(Requirement)
                .where(Requirement.analysis_id.in_(analysis_ids))
            )
            == 0
        )
        requirement_ids = select(Requirement.id).where(
            Requirement.analysis_id.in_(analysis_ids)
        )
        assert (
            session.scalar(
                select(func.count())
                .select_from(RequirementEvidence)
                .where(RequirementEvidence.requirement_id.in_(requirement_ids))
            )
            == 0
        )

    def test_midwrite_failure_rolls_back_whole_bundle(
        self, session: Session, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        job = jobs_repo.create_job(session, JobCreate())
        rev = revisions_repo.create_revision(session, job.id, _revision_input())
        original_flush = session.flush
        calls = {"n": 0}

        def failing_flush(*args: object, **kwargs: object) -> None:
            calls["n"] += 1
            if calls["n"] >= 3:  # analysis + first requirement flushed, then fail
                raise RuntimeError("simulated mid-write failure")
            original_flush(*args, **kwargs)

        monkeypatch.setattr(session, "flush", failing_flush)
        with pytest.raises(RuntimeError):
            analyses_repo.create_analysis_bundle(session, rev.id, _bundle())
        monkeypatch.undo()
        session.rollback()  # caller owns the transaction boundary
        assert session.scalar(
            select(func.count()).select_from(JdAnalysis).where(JdAnalysis.job_revision_id == rev.id)
        ) == 0
        analysis_ids = select(JdAnalysis.id).where(JdAnalysis.job_revision_id == rev.id)
        assert (
            session.scalar(
                select(func.count())
                .select_from(Requirement)
                .where(Requirement.analysis_id.in_(analysis_ids))
            )
            == 0
        )
        requirement_ids = select(Requirement.id).where(
            Requirement.analysis_id.in_(analysis_ids)
        )
        assert (
            session.scalar(
                select(func.count())
                .select_from(RequirementEvidence)
                .where(RequirementEvidence.requirement_id.in_(requirement_ids))
            )
            == 0
        )

    def test_state_primitives(self, session: Session) -> None:
        job = jobs_repo.create_job(session, JobCreate())
        rev = revisions_repo.create_revision(session, job.id, _revision_input())
        a1 = analyses_repo.create_analysis_bundle(session, rev.id, _bundle())
        superseded = analyses_repo.supersede_draft(session, a1.id)
        assert superseded.status == AnalysisStatus.SUPERSEDED.value
        a2 = analyses_repo.create_analysis_bundle(session, rev.id, _bundle())
        assert a2.version == 2
        confirmed = analyses_repo.confirm(session, a2.id)
        assert confirmed.status == AnalysisStatus.CONFIRMED.value
        assert confirmed.confirmed_at is not None
        old_confirmed = analyses_repo.supersede_confirmed(session, a2.id)
        assert old_confirmed.status == AnalysisStatus.SUPERSEDED.value


@pytest.mark.integration
class TestRunsRepository:
    def test_lifecycle_primitives_and_active_rule(self, session: Session) -> None:
        job = jobs_repo.create_job(session, JobCreate())
        rev = revisions_repo.create_revision(session, job.id, _revision_input())
        run = runs_repo.create_run(session, RunCreate(job_revision_id=rev.id))
        assert run.status == RunStatus.QUEUED.value
        assert runs_repo.active_run_exists(session, rev.id) is True
        with pytest.raises(ActiveRunExistsError):
            runs_repo.create_run(session, RunCreate(job_revision_id=rev.id))
        started = datetime.now(UTC)
        running = runs_repo.update_run_status(
            session, run.id, RunStatus.RUNNING, started_at=started,
            provider="fixture", model="jd_fixture", prompt_version="v1",
        )
        assert running.started_at == started
        assert running.provider == "fixture"
        # UNSET leaves nullable fields untouched; explicit None clears
        updated = runs_repo.update_run_status(
            session, run.id, RunStatus.RUNNING, usage_json={"tokens": 1}
        )
        assert updated.started_at == started
        assert updated.usage_json == {"tokens": 1}
        cleared = runs_repo.update_run_status(session, run.id, RunStatus.RUNNING, usage_json=None)
        assert cleared.usage_json is None
        finished = runs_repo.update_run_status(
            session, run.id, RunStatus.SUCCEEDED, finished_at=datetime.now(UTC), attempt_count=2
        )
        assert finished.attempt_count == 2
        assert runs_repo.active_run_exists(session, rev.id) is False
        retry = runs_repo.create_run(
            session, RunCreate(job_revision_id=rev.id, retry_of_run_id=run.id)
        )
        assert retry.retry_of_run_id == run.id
        cancelled_req = runs_repo.set_cancel_requested(session, retry.id)
        assert cancelled_req.cancel_requested_at is not None
        assert runs_repo.get_run(session, run.id) is run


@pytest.mark.integration
class TestIdempotencyRepository:
    def test_insert_lookup_and_unique_conflict(self, session: Session) -> None:
        rid = uuid4()
        data = IdempotencyRecordIn(
            operation="jobs:create",
            idempotency_key="k1",
            request_hash="f" * 64,
            resource_type="job",
            resource_id=rid,
            response_status=201,
            response_json={"id": str(rid)},
        )
        record = idem_repo.insert_record(session, data)
        found = idem_repo.get_record(session, "jobs:create", "k1")
        assert found is not None and found.id == record.id
        assert idem_repo.get_record(session, "jobs.update", "k1") is None
        # same key under a different operation never conflicts
        other = data.model_copy(update={"operation": f"jobs.update:{rid}"})
        idem_repo.insert_record(session, other)
        # duplicate (operation, key) surfaces as plain IntegrityError (plan §4)
        with pytest.raises(IntegrityError) as excinfo:
            with session.begin_nested():
                idem_repo.insert_record(session, data)
        assert constraint_name(excinfo.value) == "uq_idempotency_operation_key"
