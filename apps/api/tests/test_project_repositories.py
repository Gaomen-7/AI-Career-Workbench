"""P2-T1 repository-layer integration tests (workbench_test ONLY).

Covers the R2 §8/§9 matrix at the persistence layer: project CRUD and
optimistic concurrency, registry identity idempotence, N:M sharing,
association idempotence, unlink preservation, project isolation, invalid
FK links, FK RESTRICT behavior (ORM + raw SQL), link/unlink not touching
projects.updated_at, and TWO-INDEPENDENT-SESSION concurrency for duplicate
registration and duplicate association (R2 §7.2).
"""

import threading
import time
from collections.abc import Iterator
from uuid import UUID, uuid4

import pytest
from sqlalchemy import Engine, create_engine, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.project.entities import GitRepository, Project, ProjectRepository
from app.domain.project.enums import AvailabilityStatus, ProjectStatus
from app.domain.project.schemas import ProjectCreate
from app.repositories import VersionConflictError
from app.repositories import git_repositories as git_repo
from app.repositories import project_repositories as assoc_repo
from app.repositories import projects as projects_repo
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded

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


def _project(session: Session, name: str = "合成项目") -> Project:
    return projects_repo.create_project(session, ProjectCreate(name=name))


def _repository(session: Session, path: str | None = None, name: str = "合成仓库") -> GitRepository:
    repository, _ = git_repo.register_repository(
        session, name=name, path_normalized=path or f"D:/synthetic/{uuid4()}"
    )
    return repository


def _expect_integrity_error(session: Session, obj: object) -> None:
    with pytest.raises(IntegrityError):
        with session.begin_nested():
            session.add(obj)
            session.flush()


class TestProjectsRepository:
    def test_create_defaults_and_get(self, session: Session) -> None:
        project = _project(session, "项目A")
        assert project.id is not None
        assert project.status == ProjectStatus.ACTIVE.value
        assert project.tech_stack == []
        assert project.goal is None and project.description is None
        assert projects_repo.get_project(session, project.id) is project

    def test_list_ordering_and_pagination(self, session: Session) -> None:
        created = [_project(session, f"列表-{i}") for i in range(3)]
        page = projects_repo.list_projects(session, limit=2, offset=0)
        assert len(page) == 2
        all_rows = projects_repo.list_projects(session, limit=50)
        ids = {p.id for p in created}
        assert ids <= {p.id for p in all_rows}
        # Stable ordering: created_at DESC, id ascending as tie-break.
        for a, b in zip(all_rows, all_rows[1:], strict=False):
            assert (a.created_at > b.created_at) or (
                a.created_at == b.created_at and a.id <= b.id
            )

    def test_metadata_optimistic_concurrency(self, session: Session) -> None:
        project = _project(session)
        expected = project.updated_at
        updated = projects_repo.update_project_metadata(
            session, project.id, expected, name="新名称", goal="目标"
        )
        assert updated.name == "新名称" and updated.goal == "目标"
        assert updated.updated_at != expected
        with pytest.raises(VersionConflictError):
            projects_repo.update_project_metadata(session, project.id, expected, name="过期")
        cleared = projects_repo.update_project_metadata(
            session, project.id, updated.updated_at, goal=None
        )
        assert cleared.goal is None
        assert cleared.name == "新名称"  # UNSET untouched

    def test_archive_reactivate_refreshes_updated_at(self, session: Session) -> None:
        project = _project(session)
        before = project.updated_at
        archived = projects_repo.update_project_metadata(
            session, project.id, before, status=ProjectStatus.ARCHIVED
        )
        assert archived.status == ProjectStatus.ARCHIVED.value
        assert archived.updated_at > before
        # Capture the timestamp VALUE: `archived` and the result of the next
        # update are the same identity-map instance, so reading its attribute
        # after the second flush would compare the value against itself.
        # No sleep needed: the monotonic version stamp (PO Final Fix)
        # guarantees strict increase even within one clock microsecond.
        archived_ts = archived.updated_at
        reactivated = projects_repo.update_project_metadata(
            session, project.id, archived_ts, status=ProjectStatus.ACTIVE
        )
        assert reactivated.status == ProjectStatus.ACTIVE.value
        assert reactivated.updated_at > archived_ts

    def test_missing_project_lookup_errors(self, session: Session) -> None:
        missing = uuid4()
        assert projects_repo.get_project(session, missing) is None
        assert projects_repo.lock_project_for_update(session, missing) is None
        with pytest.raises(LookupError):
            projects_repo.update_project_metadata(session, missing, None, name="x")  # type: ignore[arg-type]

    def test_invalid_status_rejected_by_check(self, session: Session) -> None:
        _expect_integrity_error(session, Project(name="坏状态", status="bogus"))


class TestGitRepositoriesRepository:
    def test_register_and_duplicate_identity(self, session: Session) -> None:
        path = f"D:/synthetic/{uuid4()}"
        first, created = git_repo.register_repository(session, name="R1", path_normalized=path)
        assert created is True
        again, created2 = git_repo.register_repository(session, name="R2", path_normalized=path)
        assert created2 is False
        assert again.id == first.id
        assert again.name == "R1"  # existing record untouched
        count = session.scalar(
            select(func.count())
            .select_from(GitRepository)
            .where(GitRepository.path_normalized == path)
        )
        assert count == 1

    def test_list_and_get_by_path(self, session: Session) -> None:
        repository = _repository(session)
        assert git_repo.get_repository(session, repository.id) is repository
        assert git_repo.get_repository_by_path(session, repository.path_normalized) is repository
        assert repository.id in {r.id for r in git_repo.list_repositories(session)}

    def test_availability_internal_primitive(self, session: Session) -> None:
        repository = _repository(session)
        assert repository.availability_status == AvailabilityStatus.AVAILABLE.value
        before = repository.updated_at
        marked = git_repo.set_availability_status(
            session, repository.id, AvailabilityStatus.UNAVAILABLE
        )
        assert marked.availability_status == AvailabilityStatus.UNAVAILABLE.value
        assert marked.updated_at != before
        restored = git_repo.set_availability_status(
            session, repository.id, AvailabilityStatus.AVAILABLE
        )
        assert restored.availability_status == AvailabilityStatus.AVAILABLE.value
        with pytest.raises(LookupError):
            git_repo.set_availability_status(session, uuid4(), AvailabilityStatus.UNAVAILABLE)

    def test_invalid_availability_rejected_by_check(self, session: Session) -> None:
        _expect_integrity_error(
            session,
            GitRepository(name="坏", path_normalized=f"D:/synthetic/{uuid4()}",
                          availability_status="bogus"),
        )


class TestAssociations:
    def test_link_idempotent_and_shared(self, session: Session) -> None:
        project_a = _project(session, "A")
        project_b = _project(session, "B")
        repo1 = _repository(session)
        repo2 = _repository(session)
        assoc, created = assoc_repo.link_repository(session, project_a.id, repo1.id)
        assert created is True
        again, created2 = assoc_repo.link_repository(session, project_a.id, repo1.id)
        assert created2 is False and again.id == assoc.id
        assoc_repo.link_repository(session, project_a.id, repo2.id)
        assoc_repo.link_repository(session, project_b.id, repo1.id)  # shared repository
        a_repos = {r.id for r in assoc_repo.list_repositories_for_project(session, project_a.id)}
        assert a_repos == {repo1.id, repo2.id}
        b_repos = {r.id for r in assoc_repo.list_repositories_for_project(session, project_b.id)}
        assert b_repos == {repo1.id}
        r1_projects = {p.id for p in assoc_repo.list_projects_for_repository(session, repo1.id)}
        assert r1_projects == {project_a.id, project_b.id}

    def test_unlink_preserves_repository_and_project(self, session: Session) -> None:
        project = _project(session)
        repository = _repository(session)
        assoc, _ = assoc_repo.link_repository(session, project.id, repository.id)
        assoc_repo.unlink_repository(session, project.id, repository.id)
        assert assoc_repo.get_association(session, project.id, repository.id) is None
        assert git_repo.get_repository(session, repository.id) is not None
        assert projects_repo.get_project(session, project.id) is not None
        relinked, created = assoc_repo.link_repository(session, project.id, repository.id)
        assert created is True
        assert relinked.id != assoc.id  # NEW row after re-link
        assert relinked.created_at >= assoc.created_at

    def test_unlink_missing_raises(self, session: Session) -> None:
        with pytest.raises(LookupError):
            assoc_repo.unlink_repository(session, uuid4(), uuid4())

    def test_invalid_link_fk_rejected(self, session: Session) -> None:
        project = _project(session)
        repository = _repository(session)
        with pytest.raises(IntegrityError):
            with session.begin_nested():
                session.add(ProjectRepository(project_id=uuid4(), repository_id=repository.id))
                session.flush()
        with pytest.raises(IntegrityError):
            with session.begin_nested():
                session.add(ProjectRepository(project_id=project.id, repository_id=uuid4()))
                session.flush()

    def test_link_unlink_do_not_touch_project_updated_at(self, session: Session) -> None:
        project = _project(session)
        repository = _repository(session)
        before = project.updated_at
        assoc_repo.link_repository(session, project.id, repository.id)
        session.refresh(project)
        assert project.updated_at == before
        assoc_repo.unlink_repository(session, project.id, repository.id)
        session.refresh(project)
        assert project.updated_at == before

    def test_project_isolation_on_shared_unlink(self, session: Session) -> None:
        project_a = _project(session, "隔离A")
        project_b = _project(session, "隔离B")
        shared = _repository(session)
        assoc_repo.link_repository(session, project_a.id, shared.id)
        assoc_repo.link_repository(session, project_b.id, shared.id)
        assoc_repo.unlink_repository(session, project_a.id, shared.id)
        assert assoc_repo.get_association(session, project_b.id, shared.id) is not None
        assert assoc_repo.list_repositories_for_project(session, project_a.id) == []
        assert git_repo.get_repository(session, shared.id) is not None


class TestForeignKeyRestrict:
    def test_delete_project_with_association_restricted(self, session: Session) -> None:
        project = _project(session)
        repository = _repository(session)
        assoc_repo.link_repository(session, project.id, repository.id)
        with pytest.raises(IntegrityError):
            with session.begin_nested():
                session.delete(project)
                session.flush()
        with pytest.raises(IntegrityError):
            with session.begin_nested():
                session.execute(
                    text("DELETE FROM projects WHERE id = :pid"), {"pid": str(project.id)}
                )
                session.flush()

    def test_delete_repository_with_association_restricted(self, session: Session) -> None:
        project = _project(session)
        repository = _repository(session)
        assoc_repo.link_repository(session, project.id, repository.id)
        with pytest.raises(IntegrityError):
            with session.begin_nested():
                session.delete(repository)
                session.flush()
        with pytest.raises(IntegrityError):
            with session.begin_nested():
                session.execute(
                    text("DELETE FROM git_repositories WHERE id = :rid"),
                    {"rid": str(repository.id)},
                )
                session.flush()


class TestDualSessionConcurrency:
    """R2 §7.2: two independent Sessions; the unique constraint backs
    concurrent duplicates and the loser returns the committed winner."""

    def test_concurrent_duplicate_registration(self, engine: Engine) -> None:
        path = f"D:/synthetic/concurrent-{uuid4()}"
        results: list[tuple[UUID, bool]] = []
        errors: list[BaseException] = []
        a_flushed = threading.Event()

        def worker_a() -> None:
            try:
                with Session(engine) as s:
                    repository, created = git_repo.register_repository(
                        s, name="A", path_normalized=path
                    )
                    a_flushed.set()
                    time.sleep(0.5)  # hold the uncommitted unique insert
                    s.commit()
                    results.append((repository.id, created))
            except BaseException as exc:  # noqa: BLE001 - report any thread failure
                errors.append(exc)

        def worker_b() -> None:
            try:
                assert a_flushed.wait(timeout=10)
                with Session(engine) as s:
                    repository, created = git_repo.register_repository(
                        s, name="B", path_normalized=path
                    )
                    s.commit()
                    results.append((repository.id, created))
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)

        threads = [threading.Thread(target=w) for w in (worker_a, worker_b)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)
        assert not errors, errors
        assert len(results) == 2
        assert len({rid for rid, _ in results}) == 1
        assert sum(created for _, created in results) == 1
        with Session(engine) as verify:
            count = verify.scalar(
                select(func.count())
                .select_from(GitRepository)
                .where(GitRepository.path_normalized == path)
            )
        assert count == 1

    def test_concurrent_duplicate_link(self, engine: Engine) -> None:
        with Session(engine) as setup:
            project = _project(setup, "并发项目")
            repository = _repository(setup)
            setup.commit()
            project_id, repository_id = project.id, repository.id
        results: list[tuple[UUID, bool]] = []
        errors: list[BaseException] = []
        a_flushed = threading.Event()

        def worker_a() -> None:
            try:
                with Session(engine) as s:
                    assoc, created = assoc_repo.link_repository(s, project_id, repository_id)
                    a_flushed.set()
                    time.sleep(0.5)
                    s.commit()
                    results.append((assoc.id, created))
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)

        def worker_b() -> None:
            try:
                assert a_flushed.wait(timeout=10)
                with Session(engine) as s:
                    assoc, created = assoc_repo.link_repository(s, project_id, repository_id)
                    s.commit()
                    results.append((assoc.id, created))
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)

        threads = [threading.Thread(target=w) for w in (worker_a, worker_b)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)
        assert not errors, errors
        assert len(results) == 2
        assert len({aid for aid, _ in results}) == 1
        assert sum(created for _, created in results) == 1
        with Session(engine) as verify:
            count = verify.scalar(
                select(func.count())
                .select_from(ProjectRepository)
                .where(
                    ProjectRepository.project_id == project_id,
                    ProjectRepository.repository_id == repository_id,
                )
            )
        assert count == 1
