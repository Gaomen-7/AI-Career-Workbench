"""P2-T1 Final Fix: deterministic monotonic updated_at protection tests.

Real PostgreSQL (workbench_test ONLY) with the repository module clock
FROZEN via monkeypatch — no sleeps or artificial delays. Covers: fixed-clock
consecutive updates (exact +1µs steps), stale-token conflicts vs latest-token
success, system-clock rollback, archive/reactivation timestamp increase under
the same rule, link/unlink preserving updated_at, and the forward-clock branch
of max(now, old + 1µs).
"""

from collections.abc import Iterator
from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.domain.project.entities import Project
from app.domain.project.enums import ProjectStatus
from app.domain.project.schemas import ProjectCreate
from app.repositories import VersionConflictError
from app.repositories import git_repositories as git_repo
from app.repositories import project_repositories as assoc_repo
from app.repositories import projects as projects_repo
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded

pytestmark = pytest.mark.integration

ONE_MICROSECOND = timedelta(microseconds=1)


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


def _freeze_clock(monkeypatch: pytest.MonkeyPatch, moment: datetime) -> None:
    """Freeze ONLY the repository module's datetime.now (entity defaults and
    the rest of the process keep the real clock). Deterministic: the frozen
    value drives every max(now, old + 1µs) decision under test."""

    class _FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz=None):  # noqa: ANN001, ANN202 - test double of datetime.now
            return moment if tz is None else moment.astimezone(tz)

    monkeypatch.setattr(projects_repo, "datetime", _FrozenDateTime)


def _project(session: Session) -> tuple[Project, datetime]:
    project = projects_repo.create_project(session, ProjectCreate(name="单调时钟项目"))
    return project, project.updated_at


class TestFixedClock:
    def test_consecutive_updates_increase_exactly_one_microsecond(
        self, session: Session, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        project, t0 = _project(session)
        _freeze_clock(monkeypatch, t0)  # clock frozen AT the current stamp
        first = projects_repo.update_project_metadata(session, project.id, t0, name="一")
        t1 = first.updated_at
        assert t1 == t0 + ONE_MICROSECOND
        second = projects_repo.update_project_metadata(session, project.id, t1, name="二")
        t2 = second.updated_at
        assert t2 == t0 + timedelta(microseconds=2)
        session.refresh(project)
        assert project.updated_at == t2  # persisted, not just in-memory

    def test_stale_tokens_conflict_latest_token_succeeds(
        self, session: Session, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        project, t0 = _project(session)
        _freeze_clock(monkeypatch, t0)
        first = projects_repo.update_project_metadata(session, project.id, t0, name="一")
        t1 = first.updated_at
        second = projects_repo.update_project_metadata(session, project.id, t1, name="二")
        t2 = second.updated_at
        # Every older token must conflict after consecutive updates.
        with pytest.raises(VersionConflictError):
            projects_repo.update_project_metadata(session, project.id, t0, name="过期0")
        with pytest.raises(VersionConflictError):
            projects_repo.update_project_metadata(session, project.id, t1, name="过期1")
        session.refresh(project)
        assert project.updated_at == t2  # rejected attempts changed nothing
        # The latest token succeeds.
        third = projects_repo.update_project_metadata(session, project.id, t2, name="三")
        assert third.updated_at == t0 + timedelta(microseconds=3)

    def test_forward_clock_uses_wall_time(
        self, session: Session, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        project, t0 = _project(session)
        ahead = t0 + timedelta(hours=1)
        _freeze_clock(monkeypatch, ahead)
        updated = projects_repo.update_project_metadata(session, project.id, t0, name="前进")
        assert updated.updated_at == ahead  # max() picks the wall clock when ahead


class TestClockRollback:
    def test_rollback_still_strictly_increases(
        self, session: Session, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        project, t0 = _project(session)
        _freeze_clock(monkeypatch, t0 - timedelta(hours=1))  # system clock rolled BACK
        first = projects_repo.update_project_metadata(session, project.id, t0, goal="回拨1")
        assert first.updated_at == t0 + ONE_MICROSECOND
        assert first.updated_at > t0
        second = projects_repo.update_project_metadata(
            session, project.id, first.updated_at, goal="回拨2"
        )
        assert second.updated_at == t0 + timedelta(microseconds=2)
        session.refresh(project)
        assert project.updated_at == t0 + timedelta(microseconds=2)


class TestArchiveReactivationMonotonic:
    def test_archive_timestamp_increases(
        self, session: Session, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        project, t0 = _project(session)
        _freeze_clock(monkeypatch, t0)
        archived = projects_repo.update_project_metadata(
            session, project.id, t0, status=ProjectStatus.ARCHIVED
        )
        assert archived.status == ProjectStatus.ARCHIVED.value
        assert archived.updated_at == t0 + ONE_MICROSECOND

    def test_reactivate_timestamp_increases(
        self, session: Session, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        project, t0 = _project(session)
        _freeze_clock(monkeypatch, t0)
        archived = projects_repo.update_project_metadata(
            session, project.id, t0, status=ProjectStatus.ARCHIVED
        )
        archived_ts = archived.updated_at
        reactivated = projects_repo.update_project_metadata(
            session, project.id, archived_ts, status=ProjectStatus.ACTIVE
        )
        assert reactivated.status == ProjectStatus.ACTIVE.value
        assert reactivated.updated_at == t0 + timedelta(microseconds=2)
        assert reactivated.updated_at > archived_ts


class TestLinkUnlinkPreserveVersion:
    def test_link_unlink_do_not_change_updated_at(
        self, session: Session, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        project, t0 = _project(session)
        repository, _ = git_repo.register_repository(
            session, name="单调仓库", path_normalized=f"D:/synthetic/{uuid4()}"
        )
        _freeze_clock(monkeypatch, t0)
        assoc_repo.link_repository(session, project.id, repository.id)
        session.refresh(project)
        assert project.updated_at == t0
        assoc_repo.unlink_repository(session, project.id, repository.id)
        session.refresh(project)
        assert project.updated_at == t0
