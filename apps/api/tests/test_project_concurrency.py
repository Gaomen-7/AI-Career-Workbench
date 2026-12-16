"""P2-T1 remediation Issue A: archived ↔ link/unlink row-lock serialization.

Two INDEPENDENT Sessions on real PostgreSQL (workbench_test ONLY). Archive
and link/unlink must serialize on the SAME projects row lock (SELECT FOR
UPDATE + populate_existing): an archive committed first rejects any later
association write; an association write committed first still allows the
archive afterwards. Lock contention is OBSERVED via pg_stat_activity
(wait_event_type = 'Lock'), not assumed from sleeps — without the row lock
in the service link/unlink path these tests fail on the contention check.
"""

import hashlib
import threading
import time
from collections.abc import Iterator
from datetime import datetime
from uuid import UUID, uuid4

import pytest
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from app.domain.project.enums import ProjectStatus
from app.domain.project.schemas import ProjectCreate
from app.repositories import git_repositories as git_repo
from app.repositories import project_repositories as assoc_repo
from app.repositories import projects as projects_repo
from app.services import projects as service
from tests.test_migration_0002 import (
    EXPECTED_TEST_DB,
    ensure_test_database,
    upgrade_head_guarded,
)

pytestmark = pytest.mark.integration


def _hash() -> str:
    """Synthetic 64-char SHA-256 hex (the strict ledger schema requires it)."""
    return hashlib.sha256(uuid4().bytes).hexdigest()


@pytest.fixture(scope="module")
def engine() -> Iterator[Engine]:
    url = ensure_test_database()
    upgrade_head_guarded(url)
    eng = create_engine(url, connect_args={"connect_timeout": 3})
    yield eng
    eng.dispose()


def _setup(engine: Engine, *, linked: bool = False) -> tuple[UUID, UUID, datetime]:
    """Committed baseline: project + repository (+ association when linked).
    Returns (project_id, repository_id, expected_updated_at)."""
    with Session(engine) as s:
        project = projects_repo.create_project(s, ProjectCreate(name="并发归档项目"))
        repository, _ = git_repo.register_repository(
            s, name="并发仓库", path_normalized=f"D:/synthetic/{uuid4()}"
        )
        if linked:
            assoc_repo.link_repository(s, project.id, repository.id)
        s.commit()
        return project.id, repository.id, project.updated_at


def _wait_for_row_lock_wait(engine: Engine, timeout: float = 10.0) -> None:
    """Block until a backend is OBSERVED waiting on a row lock in the test
    database. Fails the test if no lock contention materializes — this is
    what makes the suite a real regression test for the FOR UPDATE fix."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with engine.connect() as conn:
            waiting = conn.execute(
                text(
                    "SELECT count(*) FROM pg_stat_activity "
                    "WHERE datname = :db AND wait_event_type = 'Lock' "
                    "AND state = 'active' AND pid <> pg_backend_pid()"
                ),
                {"db": EXPECTED_TEST_DB},
            ).scalar_one()
        if waiting >= 1:
            return
        time.sleep(0.05)
    raise AssertionError(
        "expected a backend blocked on the projects row lock; none observed "
        "within timeout (link/unlink must take SELECT FOR UPDATE)"
    )


class TestArchivedAssociationConcurrency:
    def test_archive_commits_first_link_rejected(self, engine: Engine) -> None:
        pid, rid, expected = _setup(engine)
        a_locked = threading.Event()
        a_release = threading.Event()
        errors: list[BaseException] = []
        outcome: dict[str, object] = {}

        def archiver() -> None:  # Session A: hold the row lock, then archive
            try:
                with Session(engine) as s:
                    assert projects_repo.lock_project_for_update(s, pid) is not None
                    a_locked.set()
                    assert a_release.wait(timeout=20)
                    status, _ = service.update_project(
                        s,
                        pid,
                        expected_updated_at=expected,
                        idempotency_key=f"conc-{uuid4()}",
                        request_hash=_hash(),
                        status=ProjectStatus.ARCHIVED,
                    )
                    s.commit()
                    outcome["archive"] = status
            except BaseException as exc:  # noqa: BLE001 - report any thread failure
                errors.append(exc)

        def linker() -> None:  # Session B: link must block, then be rejected
            try:
                assert a_locked.wait(timeout=10)
                with Session(engine) as s:
                    try:
                        service.link_repository(
                            s,
                            pid,
                            rid,
                            idempotency_key=f"conc-{uuid4()}",
                            request_hash=_hash(),
                        )
                    except service.ProjectArchivedError:
                        outcome["link"] = "rejected"
                    else:
                        outcome["link"] = "accepted"
                    s.rollback()
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)

        ta, tb = threading.Thread(target=archiver), threading.Thread(target=linker)
        ta.start()
        assert a_locked.wait(timeout=10)
        tb.start()
        _wait_for_row_lock_wait(engine)  # B is provably blocked on A's row lock
        a_release.set()
        ta.join(timeout=30)
        tb.join(timeout=30)
        assert not errors, errors
        assert outcome == {"archive": 200, "link": "rejected"}
        with Session(engine) as verify:
            project = projects_repo.get_project(verify, pid)
            assert project is not None
            assert project.status == ProjectStatus.ARCHIVED.value
            assert assoc_repo.get_association(verify, pid, rid) is None

    def test_archive_commits_first_unlink_rejected(self, engine: Engine) -> None:
        pid, rid, expected = _setup(engine, linked=True)
        a_locked = threading.Event()
        a_release = threading.Event()
        errors: list[BaseException] = []
        outcome: dict[str, object] = {}

        def archiver() -> None:
            try:
                with Session(engine) as s:
                    assert projects_repo.lock_project_for_update(s, pid) is not None
                    a_locked.set()
                    assert a_release.wait(timeout=20)
                    status, _ = service.update_project(
                        s,
                        pid,
                        expected_updated_at=expected,
                        idempotency_key=f"conc-{uuid4()}",
                        request_hash=_hash(),
                        status=ProjectStatus.ARCHIVED,
                    )
                    s.commit()
                    outcome["archive"] = status
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)

        def unlinker() -> None:
            try:
                assert a_locked.wait(timeout=10)
                with Session(engine) as s:
                    try:
                        service.unlink_repository(
                            s,
                            pid,
                            rid,
                            idempotency_key=f"conc-{uuid4()}",
                            request_hash=_hash(),
                        )
                    except service.ProjectArchivedError:
                        outcome["unlink"] = "rejected"
                    else:
                        outcome["unlink"] = "accepted"
                    s.rollback()
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)

        ta, tb = threading.Thread(target=archiver), threading.Thread(target=unlinker)
        ta.start()
        assert a_locked.wait(timeout=10)
        tb.start()
        _wait_for_row_lock_wait(engine)
        a_release.set()
        ta.join(timeout=30)
        tb.join(timeout=30)
        assert not errors, errors
        assert outcome == {"archive": 200, "unlink": "rejected"}
        with Session(engine) as verify:
            project = projects_repo.get_project(verify, pid)
            assert project is not None
            assert project.status == ProjectStatus.ARCHIVED.value
            # The pre-existing association survives the rejected unlink.
            assert assoc_repo.get_association(verify, pid, rid) is not None

    def test_link_commits_first_archive_succeeds(self, engine: Engine) -> None:
        pid, rid, expected = _setup(engine)
        a_locked = threading.Event()
        a_release = threading.Event()
        errors: list[BaseException] = []
        outcome: dict[str, object] = {}

        def linker() -> None:  # Session A: link, HOLD the open transaction
            try:
                with Session(engine) as s:
                    status, _ = service.link_repository(
                        s,
                        pid,
                        rid,
                        idempotency_key=f"conc-{uuid4()}",
                        request_hash=_hash(),
                    )
                    outcome["link"] = status
                    a_locked.set()
                    assert a_release.wait(timeout=20)
                    s.commit()
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)

        def archiver() -> None:  # Session B: archive must block, then succeed
            try:
                assert a_locked.wait(timeout=10)
                with Session(engine) as s:
                    status, _ = service.update_project(
                        s,
                        pid,
                        expected_updated_at=expected,
                        idempotency_key=f"conc-{uuid4()}",
                        request_hash=_hash(),
                        status=ProjectStatus.ARCHIVED,
                    )
                    s.commit()
                    outcome["archive"] = status
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)

        ta, tb = threading.Thread(target=linker), threading.Thread(target=archiver)
        ta.start()
        assert a_locked.wait(timeout=10)
        tb.start()
        _wait_for_row_lock_wait(engine)  # B provably blocked on A's row lock
        a_release.set()
        ta.join(timeout=30)
        tb.join(timeout=30)
        assert not errors, errors
        # link 201 (new association); archive 200 with the PRE-LINK
        # expected_updated_at — proving link never touched projects.updated_at.
        assert outcome == {"link": 201, "archive": 200}
        with Session(engine) as verify:
            project = projects_repo.get_project(verify, pid)
            assert project is not None
            assert project.status == ProjectStatus.ARCHIVED.value
            assert assoc_repo.get_association(verify, pid, rid) is not None

    def test_unlink_commits_first_archive_succeeds(self, engine: Engine) -> None:
        pid, rid, expected = _setup(engine, linked=True)
        a_locked = threading.Event()
        a_release = threading.Event()
        errors: list[BaseException] = []
        outcome: dict[str, object] = {}

        def unlinker() -> None:  # Session A: unlink, HOLD the open transaction
            try:
                with Session(engine) as s:
                    status, _ = service.unlink_repository(
                        s,
                        pid,
                        rid,
                        idempotency_key=f"conc-{uuid4()}",
                        request_hash=_hash(),
                    )
                    outcome["unlink"] = status
                    a_locked.set()
                    assert a_release.wait(timeout=20)
                    s.commit()
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)

        def archiver() -> None:
            try:
                assert a_locked.wait(timeout=10)
                with Session(engine) as s:
                    status, _ = service.update_project(
                        s,
                        pid,
                        expected_updated_at=expected,
                        idempotency_key=f"conc-{uuid4()}",
                        request_hash=_hash(),
                        status=ProjectStatus.ARCHIVED,
                    )
                    s.commit()
                    outcome["archive"] = status
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)

        ta, tb = threading.Thread(target=unlinker), threading.Thread(target=archiver)
        ta.start()
        assert a_locked.wait(timeout=10)
        tb.start()
        _wait_for_row_lock_wait(engine)
        a_release.set()
        ta.join(timeout=30)
        tb.join(timeout=30)
        assert not errors, errors
        assert outcome == {"unlink": 204, "archive": 200}
        with Session(engine) as verify:
            project = projects_repo.get_project(verify, pid)
            assert project is not None
            assert project.status == ProjectStatus.ARCHIVED.value
            assert assoc_repo.get_association(verify, pid, rid) is None
