"""P2 final-acceptance remediation regression tests (F4: dossier caps/truncation)."""

import json
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.domain.p2.entities import (
    EngineeringEvidence,
    GitSnapshot,
    ProjectAudit,
    ProjectContribution,
)
from app.domain.project.entities import GitRepository, Project, ProjectRepository
from app.main import create_app
from app.services import dossier as dossier_service
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded

pytestmark = pytest.mark.integration

BASE = datetime(2026, 1, 1, tzinfo=UTC)


@pytest.fixture(scope="module")
def engine() -> Iterator[Engine]:
    url = ensure_test_database()
    upgrade_head_guarded(url)
    eng = create_engine(url, connect_args={"connect_timeout": 3})
    yield eng
    eng.dispose()


@pytest.fixture()
def workspace(tmp_path: Path) -> Path:
    root = tmp_path / "workspace"
    root.mkdir()
    return root


@pytest.fixture()
def upload_root(tmp_path: Path) -> Path:
    root = tmp_path / "uploads"
    root.mkdir()
    return root


@pytest.fixture()
def settings(workspace: Path, upload_root: Path) -> Settings:
    return Settings(
        _env_file=None,
        p2_workspace_root=str(workspace),
        p2_upload_root=str(upload_root),
    )


@pytest.fixture()
def client(engine: Engine, settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings=settings, engine=engine)) as c:
        yield c


def _insert_project(session: Session, name: str) -> UUID:
    project = Project(
        name=name, status="active", tech_stack=[], created_at=BASE, updated_at=BASE
    )
    session.add(project)
    session.flush()
    return project.id


def _insert_repositories(session: Session, project_id: UUID, count: int) -> list[GitRepository]:
    repos: list[GitRepository] = []
    for i in range(count):
        ts = BASE + timedelta(seconds=i)
        repo = GitRepository(
            name=f"repo-{i:03d}",
            path_normalized=f"/synthetic/remediation/{uuid4().hex}",
            availability_status="available",
            created_at=ts,
            updated_at=ts,
        )
        session.add(repo)
        session.flush()
        session.add(
            ProjectRepository(
                project_id=project_id,
                repository_id=repo.id,
                created_at=ts,
            )
        )
        repos.append(repo)
    return repos


def _insert_snapshot(session: Session, repository_id: UUID, index: int, ts: datetime) -> None:
    session.add(
        GitSnapshot(
            repository_id=repository_id,
            commit_sha=f"{index + 1:040x}",
            tree_sha=f"{index + 1:040x}",
            parent_commit_shas=[],
            author_name="A",
            author_email="a@e",
            committer_name="C",
            committer_email="c@e",
            author_timestamp=index,
            committer_timestamp=index,
            author_tz="+0000",
            committer_tz="+0000",
            commit_message="m",
            commit_message_raw_b64="bQ==",
            commit_encoding=None,
            imported_at=ts,
            snapshot_status="available",
            integrity_status="verified",
            last_verified_at=ts,
            file_count=0,
            metadata_bytes=0,
            importer_version="p2-t3-1.0",
            created_at=ts,
            updated_at=ts,
        )
    )


def _insert_audits(session: Session, project_id: UUID) -> None:
    for i in range(1, 3):
        ts = BASE + timedelta(seconds=100 + i)
        confirmed = i == 2
        session.add(
            ProjectAudit(
                project_id=project_id,
                version_number=i,
                parent_audit_id=None,
                status="confirmed" if confirmed else "failed",
                provider_name="fixture",
                provider_version="fixture-1.0.0",
                template_version="p2-audit-template-1.0.0",
                input_manifest_json={},
                input_fingerprint="a" * 64,
                output_json={} if confirmed else None,
                generated_at=ts if confirmed else None,
                confirmed_at=ts if confirmed else None,
                created_at=ts,
                updated_at=ts,
            )
        )


def _insert_contributions(session: Session, project_id: UUID) -> None:
    for i in range(1, 3):
        ts = BASE + timedelta(seconds=200 + i)
        session.add(
            ProjectContribution(
                project_id=project_id,
                version_number=i,
                parent_contribution_id=None,
                responsibility_area="area",
                claimed_tasks=[],
                claimed_design_decisions=[],
                claimed_implementation=[],
                claimed_testing=[],
                claimed_reviews=[],
                ai_assistance_level="none",
                self_assessed_proficiency=None,
                notes=None,
                related_evidence_ids=[],
                created_at=ts,
                updated_at=ts,
            )
        )


def _insert_evidence(session: Session, project_id: UUID) -> None:
    for i in range(2):
        ts = BASE + timedelta(seconds=300 + i)
        session.add(
            EngineeringEvidence(
                project_id=project_id,
                source_type="user_declared",
                evidence_type="design",
                title=f"evidence-{i}",
                description=None,
                source_reference=f"ref/{i}",
                locator_json={},
                content_hash=None,
                verification_status="unverified",
                verification_json=None,
                created_by="local_user",
                created_at=ts,
                updated_at=ts,
            )
        )


def _seed_small(engine: Engine, name: str) -> UUID:
    with Session(engine) as session:
        with session.begin():
            pid = _insert_project(session, name)
            repos = _insert_repositories(session, pid, 2)
            for i in range(2):
                ts = BASE + timedelta(seconds=10 + i)
                _insert_snapshot(session, repos[0].id, i, ts)
            _insert_audits(session, pid)
            _insert_contributions(session, pid)
            _insert_evidence(session, pid)
    return pid


def _partition_state(doc: dict) -> dict[str, object]:
    return {
        "snapshots": sum(len(group["items"]) for group in doc["snapshots"]),
        "contributions_history": len(doc["contributions"]["history"]),
        "audit_history": len(doc["audit"]["history"]),
        "evidence": len(doc["evidence"]["items"]),
        "contribution_latest": doc["contributions"]["latest"] is not None,
        "audit_latest": doc["audit"]["latest_confirmed"] is not None,
        "repositories": len(doc["repositories"]),
    }


class TestDossierHardCapAndTruncation:
    def test_repository_aggregation_hard_cap_and_bounded_queries(
        self, engine: Engine, client: TestClient
    ) -> None:
        limit = dossier_service.REPOSITORY_LIMIT
        with Session(engine) as session:
            with session.begin():
                pid = _insert_project(session, f"cap-{uuid4().hex[:8]}")
                _insert_repositories(session, pid, limit + 5)
        statements: list[str] = []

        def _capture(
            conn: object,
            cursor: object,
            statement: str,
            parameters: object,
            context: object,
            executemany: object,
        ) -> None:
            statements.append(statement)

        event.listen(engine, "before_cursor_execute", _capture)
        try:
            resp = client.get(f"/api/v1/projects/{pid}/dossier")
            assert resp.status_code == 200, resp.text
            first_count = len([sql for sql in statements if "FROM git_snapshots" in sql])
            statements.clear()
            resp2 = client.get(f"/api/v1/projects/{pid}/dossier")
            assert resp2.status_code == 200, resp2.text
            second_count = len(
                [sql for sql in statements if "FROM git_snapshots" in sql]
            )
        finally:
            event.remove(engine, "before_cursor_execute", _capture)
        assert resp.content == resp2.content
        data = json.loads(resp.content)
        assert len(data["repositories"]) == limit
        assert data["truncation"]["repositories"] is True
        assert data["truncation"]["policy"] == "p2-dossier-truncation-v1"
        names = [item["name"] for item in data["repositories"]]
        assert names == [f"repo-{i:03d}" for i in range(limit)]
        assert len(data["snapshots"]) == limit
        assert [group["repository_id"] for group in data["snapshots"]] == [
            item["id"] for item in data["repositories"]
        ]
        # only the capped repositories were aggregated: two bounded statements
        # per included repository (page + total count)
        assert first_count == 2 * limit
        assert second_count == 2 * limit

    def test_truncation_follows_fixed_priority_order_and_is_deterministic(
        self, engine: Engine, settings: Settings
    ) -> None:
        pid = _seed_small(engine, f"trunc-{uuid4().hex[:8]}")
        kwargs: dict[str, object] = {
            "_env_file": None,
            "p2_workspace_root": settings.p2_workspace_root,
            "p2_upload_root": settings.p2_upload_root,
        }
        with Session(engine) as session:
            full = dossier_service.build_dossier(
                session, Settings(**kwargs, p2_dossier_max_bytes=2 * 1024 * 1024), pid
            )
            current = full
            priorities: list[int] = []
            guard = 0
            while True:
                guard += 1
                assert guard < 200, "truncation loop did not converge"
                next_budget = len(current) - 1
                settings_next = Settings(**kwargs, p2_dossier_max_bytes=next_budget)
                next_bytes = dossier_service.build_dossier(session, settings_next, pid)
                assert len(next_bytes) <= next_budget
                repeat = dossier_service.build_dossier(session, settings_next, pid)
                assert repeat == next_bytes
                prev_doc = json.loads(current)
                cur_doc = json.loads(next_bytes)
                prev_state = _partition_state(prev_doc)
                cur_state = _partition_state(cur_doc)
                removed: list[int] = []
                snap_removed = int(prev_state["snapshots"]) - int(cur_state["snapshots"])
                removed += [1] * snap_removed
                contrib_removed = int(prev_state["contributions_history"]) - int(
                    cur_state["contributions_history"]
                )
                removed += [2] * contrib_removed
                audit_removed = int(prev_state["audit_history"]) - int(
                    cur_state["audit_history"]
                )
                removed += [3] * audit_removed
                evidence_removed = int(prev_state["evidence"]) - int(cur_state["evidence"])
                removed += [4] * evidence_removed
                if prev_state["contribution_latest"] is True and (
                    cur_state["contribution_latest"] is False
                ):
                    removed.append(5)
                if prev_state["audit_latest"] is True and cur_state["audit_latest"] is False:
                    removed.append(6)
                repo_removed = int(prev_state["repositories"]) - int(
                    cur_state["repositories"]
                )
                removed += [7] * repo_removed
                assert removed, "budget step removed nothing"
                assert removed == sorted(removed), f"priority order violated: {removed}"
                priorities.extend(removed)
                current = next_bytes
                if (
                    all(not group["items"] for group in cur_doc["snapshots"])
                    and not cur_doc["contributions"]["history"]
                    and not cur_doc["audit"]["history"]
                    and not cur_doc["evidence"]["items"]
                    and cur_doc["contributions"]["latest"] is None
                    and cur_doc["audit"]["latest_confirmed"] is None
                    and not cur_doc["repositories"]
                ):
                    break
        assert set(priorities) == {1, 2, 3, 4, 5, 6, 7}
        assert priorities == sorted(priorities)
        final_doc = json.loads(current)
        assert final_doc["truncation"] == {
            "snapshots": True,
            "evidence": True,
            "audit": True,
            "contributions": True,
            "repositories": True,
            "policy": "p2-dossier-truncation-v1",
        }
        assert final_doc["evidence"]["total_count"] == 2
        assert final_doc["snapshots"][1]["total_count"] == 0
        assert final_doc["project"]["id"] == str(pid)
        with Session(engine) as session:
            with pytest.raises(AppError) as exc:
                dossier_service.build_dossier(
                    session, Settings(**kwargs, p2_dossier_max_bytes=10), pid
                )
        assert exc.value.code == "internal_error"
