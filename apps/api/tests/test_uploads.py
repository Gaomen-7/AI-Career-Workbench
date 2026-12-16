"""P2-T4 Upload endpoint + controlled storage integration tests (workbench_test)."""

import hashlib
import json
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.db import build_engine
from app.domain.p2.entities import EngineeringEvidence
from app.main import create_app
from app.services import upload_storage
from app.services import uploads as upload_service
from app.services.evidence_rules import sanitize_display_filename
from app.services.upload_storage import (
    UploadCommitUncertainError,
    UploadIntegrityFailedError,
    read_verified_content,
    reconcile_uploads,
    release_reservation,
    reserve_capacity,
)
from tests.conftest import UNREACHABLE_DB_URL
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded
from tests.test_project_domain import _make_directory_link

pytestmark = pytest.mark.integration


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


def _key() -> str:
    return str(uuid4())


def _create_project(client: TestClient, name: str = "上传项目") -> dict:
    resp = client.post(
        "/api/v1/projects", json={"name": name}, headers={"Idempotency-Key": _key()}
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _upload(
    client: TestClient,
    project_id: str,
    *,
    key: str | None = None,
    file: tuple[str, bytes, str] = ("notes.txt", b"hello", "text/plain"),
    data: dict[str, str] | None = None,
    files: list | dict | None = None,
):
    form = {"evidence_type": "design", "title": "上传证据"}
    if data:
        form.update(data)
    if files is None:
        files = {"file": file}
    return client.post(
        f"/api/v1/projects/{project_id}/evidence/uploads",
        files=files,
        data=form,
        headers={"Idempotency-Key": key or _key()},
    )


def _final_files(upload_root: Path) -> list[Path]:
    found: list[Path] = []
    for entry in upload_root.iterdir():
        if entry.is_dir() and len(entry.name) == 2 and entry.name != "state":
            found.extend(p for p in entry.iterdir() if p.suffix == ".bin")
    return found


def _journal(upload_root: Path) -> str:
    path = upload_root / "state" / "orphan-journal.log"
    return path.read_text(encoding="utf-8") if path.exists() else ""


class TestUploadEndpoint:
    def test_upload_success_and_idempotency(
        self, client: TestClient, upload_root: Path, engine: Engine
    ) -> None:
        project = _create_project(client)
        key = _key()
        resp = _upload(
            client,
            project["id"],
            key=key,
            data={"description": "说明", "locator_json": '{"foo": "bar"}'},
        )
        assert resp.status_code == 201, resp.text
        ev = resp.json()
        digest = hashlib.sha256(b"hello").hexdigest()
        assert ev["source_type"] == "user_uploaded"
        assert ev["verification_status"] == "unverified"
        assert ev["content_hash"] == digest
        assert ev["created_by"] == "local_user"
        locator = ev["locator_json"]
        assert locator["foo"] == "bar"
        assert locator["display_filename"] == "notes.txt"
        assert locator["size_bytes"] == 5
        assert locator["content_hash"] == digest
        storage_id = locator["storage_id"]
        assert UUID(storage_id).version == 4
        assert ev["source_reference"] == storage_id
        stored = upload_root / storage_id[:2] / f"{storage_id}.bin"
        assert stored.read_bytes() == b"hello"
        files_before = len(_final_files(upload_root))
        # replay: same key + same bytes + same fields, DIFFERENT filename ->
        # same request identity; stored response (first filename) replayed,
        # no new file, no capacity consumed.
        replay = _upload(
            client,
            project["id"],
            key=key,
            file=("renamed.txt", b"hello", "text/plain"),
            data={"description": "说明", "locator_json": '{"foo": "bar"}'},
        )
        assert replay.status_code == 201
        assert replay.json() == ev
        assert len(_final_files(upload_root)) == files_before
        # same key + different bytes -> 409
        conflict = _upload(
            client,
            project["id"],
            key=key,
            file=("notes.txt", b"other", "text/plain"),
            data={"description": "说明", "locator_json": '{"foo": "bar"}'},
        )
        assert conflict.status_code == 409
        assert conflict.json()["code"] == "idempotency_conflict"
        # new key same bytes -> new evidence + new storage object
        again = _upload(client, project["id"])
        assert again.status_code == 201 and again.json()["id"] != ev["id"]
        assert len(_final_files(upload_root)) == files_before + 1
        with Session(engine) as session:
            rows = session.scalars(
                select(EngineeringEvidence).where(
                    EngineeringEvidence.project_id == UUID(project["id"])
                )
            ).all()
            assert {r.source_type for r in rows} == {"user_uploaded"}
            assert {r.verification_status for r in rows} == {"unverified"}

    def test_upload_validation_and_extension_rejection(
        self, client: TestClient, upload_root: Path
    ) -> None:
        project = _create_project(client)
        # unknown form field
        bad = _upload(client, project["id"], data={"unknown": "x"})
        assert bad.status_code == 422 and bad.json()["code"] == "validation_error"
        # extra storage field -> validation_error
        for field in ("storage_id", "storage_path", "content_hash", "source_type"):
            bad = _upload(client, project["id"], data={field: "x"})
            assert bad.status_code == 422 and bad.json()["code"] == "validation_error"
        # reserved locator keys (inner/nested included)
        for locator in ('{"storage_id":"x"}', '{"a":{"display_filename":"x"}}', "[]", "not-json"):
            bad = _upload(client, project["id"], data={"locator_json": locator})
            assert bad.status_code == 422 and bad.json()["code"] == "validation_error", locator
        # multiple file parts
        bad = _upload(
            client,
            project["id"],
            files=[
                ("file", ("a.txt", b"a", "text/plain")),
                ("file", ("b.txt", b"b", "text/plain")),
            ],
        )
        assert bad.status_code == 422 and bad.json()["code"] == "validation_error"
        # wrong file part name
        bad = _upload(client, project["id"], files={"other": ("a.txt", b"a", "text/plain")})
        assert bad.status_code == 422 and bad.json()["code"] == "validation_error"
        # raw multipart without any file part
        boundary = "----acwtest"
        raw = (
            f"--{boundary}\r\nContent-Disposition: form-data; "
            f"name=\"evidence_type\"\r\n\r\ndesign\r\n"
            f"--{boundary}\r\nContent-Disposition: form-data; "
            f"name=\"title\"\r\n\r\nT\r\n"
            f"--{boundary}--\r\n"
        ).encode()
        bad = client.post(
            f"/api/v1/projects/{project['id']}/evidence/uploads",
            content=raw,
            headers={
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "Idempotency-Key": _key(),
            },
        )
        assert bad.status_code == 422 and bad.json()["code"] == "validation_error"
        # extensions rejected before any disk write
        for name, code in (
            ("malware.exe", "rejected_binary"),
            ("lib.dll", "rejected_binary"),
            ("server.key", "rejected_sensitive"),
            ("id_rsa", "rejected_sensitive"),
            ("cert.pem", "rejected_sensitive"),
        ):
            bad = _upload(client, project["id"], file=(name, b"data", "application/octet-stream"))
            assert bad.status_code == 422, name
            assert bad.json()["code"] == code, name
        assert _final_files(upload_root) == []
        assert _journal(upload_root) == ""

    def test_display_filename_and_extension_rules(self, client: TestClient) -> None:
        assert sanitize_display_filename(None) == "unnamed"
        assert sanitize_display_filename("") == "unnamed"
        assert sanitize_display_filename("C:\\dir\\file.txt") == "file.txt"
        assert sanitize_display_filename("a/b/c.txt") == "c.txt"
        assert sanitize_display_filename("\x00\x07evil\x7f.txt") == "evil.txt"
        assert sanitize_display_filename("a\u202Eb\u2066c.txt") == "abc.txt"
        assert sanitize_display_filename("  name.txt...  ") == "name.txt"
        assert sanitize_display_filename("..") == "unnamed"
        assert sanitize_display_filename("   ") == "unnamed"
        assert sanitize_display_filename("e\u0301.txt") == "\u00e9.txt"
        assert len(sanitize_display_filename("x" * 300 + ".txt")) == 255
        # HTTP path: filename separators are stripped in display metadata
        project = _create_project(client)
        resp = _upload(
            client,
            project["id"],
            file=("C:\\tmp\\folder\\report.txt", b"ok", "text/plain"),
        )
        assert resp.status_code == 201, resp.text
        assert resp.json()["locator_json"]["display_filename"] == "report.txt"

    def test_upload_too_large_precedes_idempotency(self, engine: Engine, workspace: Path) -> None:
        upload_root = workspace.parent / "uploads_small"
        upload_root.mkdir()
        settings = Settings(
            _env_file=None,
            p2_workspace_root=str(workspace),
            p2_upload_root=str(upload_root),
            p2_upload_max_file_bytes=16,
        )
        with TestClient(create_app(settings=settings, engine=engine)) as client:
            project = _create_project(client)
            key = _key()
            ok = _upload(client, project["id"], key=key, file=("a.txt", b"x" * 16, "text/plain"))
            assert ok.status_code == 201, ok.text
            # same key, but validation (> max file) precedes idempotency lookup
            too_big = _upload(
                client, project["id"], key=key, file=("a.txt", b"x" * 17, "text/plain")
            )
            assert too_big.status_code == 422
            assert too_big.json()["code"] == "upload_too_large"
            assert len(_final_files(upload_root)) == 1

    def test_upload_archived_gate_and_replay(self, client: TestClient, upload_root: Path) -> None:
        project = _create_project(client)
        key = _key()
        first = _upload(client, project["id"], key=key)
        assert first.status_code == 201
        archived = client.patch(
            f"/api/v1/projects/{project['id']}",
            json={"expected_updated_at": project["updated_at"], "status": "archived"},
            headers={"Idempotency-Key": _key()},
        )
        assert archived.status_code == 200
        blocked = _upload(client, project["id"])
        assert blocked.status_code == 409 and blocked.json()["code"] == "project_archived"
        files_before = len(_final_files(upload_root))
        replay = _upload(client, project["id"], key=key)
        assert replay.status_code == 201 and replay.json() == first.json()
        assert len(_final_files(upload_root)) == files_before

    def test_upload_storage_root_fail_closed(
        self, engine: Engine, workspace: Path, tmp_path: Path
    ) -> None:
        project_settings = Settings(
            _env_file=None,
            p2_workspace_root=str(workspace),
            p2_upload_root=str(workspace / "inside"),
        )
        (workspace / "inside").mkdir()
        with TestClient(create_app(settings=project_settings, engine=engine)) as client:
            project = _create_project(client)
            resp = _upload(client, project["id"])
            assert resp.status_code == 503
            assert resp.json()["code"] == "upload_storage_unavailable"
        missing_settings = Settings(
            _env_file=None,
            p2_workspace_root=str(workspace),
            p2_upload_root=str(tmp_path / "does-not-exist"),
        )
        with TestClient(create_app(settings=missing_settings, engine=engine)) as client:
            resp = _upload(client, project["id"])
            assert resp.status_code == 503
            assert resp.json()["code"] == "upload_storage_unavailable"

    def test_upload_state_link_rejected(
        self, engine: Engine, workspace: Path, tmp_path: Path
    ) -> None:
        upload_root = tmp_path / "uploads_link"
        upload_root.mkdir()
        outside = tmp_path / "outside_state"
        outside.mkdir()
        if not _make_directory_link(upload_root / "state", outside):
            pytest.skip("symlink/junction creation unsupported on this host")
        settings = Settings(
            _env_file=None,
            p2_workspace_root=str(workspace),
            p2_upload_root=str(upload_root),
        )
        with TestClient(create_app(settings=settings, engine=engine)) as client:
            project = _create_project(client)
            resp = _upload(client, project["id"])
            assert resp.status_code == 503
            assert resp.json()["code"] == "upload_storage_unavailable"

    def test_quota_full_and_derived_usage(self, engine: Engine, workspace: Path) -> None:
        upload_root = workspace.parent / "uploads_quota"
        upload_root.mkdir()
        settings = Settings(
            _env_file=None,
            p2_workspace_root=str(workspace),
            p2_upload_root=str(upload_root),
            p2_upload_max_file_bytes=8,
            p2_upload_max_total_bytes=10,
        )
        with TestClient(create_app(settings=settings, engine=engine)) as client:
            project = _create_project(client)
            first = _upload(client, project["id"], file=("a.txt", b"1234", "text/plain"))
            assert first.status_code == 201, first.text
            assert len(_final_files(upload_root)) == 1
            second = _upload(client, project["id"], file=("b.txt", b"5678", "text/plain"))
            assert second.status_code == 422
            assert second.json()["code"] == "upload_storage_full"
            assert len(_final_files(upload_root)) == 1
            usage = json.loads((upload_root / "state" / "usage.json").read_text("utf-8"))
            assert usage == {"committed_bytes": 4}


class TestUploadReadAndReconcile:
    def test_verified_read_single_buffer_and_integrity(
        self, client: TestClient, settings: Settings, upload_root: Path
    ) -> None:
        project = _create_project(client)
        resp = _upload(client, project["id"], file=("a.txt", b"payload-1", "text/plain"))
        assert resp.status_code == 201
        locator = resp.json()["locator_json"]
        sid = locator["storage_id"]
        data = read_verified_content(settings, sid, locator["size_bytes"], locator["content_hash"])
        assert data == b"payload-1"
        # wrong hash / size / missing fields -> upload_integrity_failed
        for args in (
            (sid, locator["size_bytes"], "0" * 64),
            (sid, locator["size_bytes"] + 1, locator["content_hash"]),
            (sid, locator["size_bytes"], None),
            ("not-a-uuid", 1, locator["content_hash"]),
            (str(uuid4()), 1, locator["content_hash"]),
        ):
            with pytest.raises(UploadIntegrityFailedError):
                read_verified_content(settings, *args)
        # tamper stored bytes -> integrity failed
        path = upload_root / sid[:2] / f"{sid}.bin"
        path.write_bytes(b"payload-X")
        with pytest.raises(UploadIntegrityFailedError):
            read_verified_content(settings, sid, locator["size_bytes"], locator["content_hash"])

    def test_reconcile_pending_no_db_row_deletes_and_records(
        self, engine: Engine, settings: Settings, upload_root: Path
    ) -> None:
        sid = str(uuid4())
        shard = upload_root / sid[:2]
        shard.mkdir(exist_ok=True)
        final = shard / f"{sid}.bin"
        final.write_bytes(b"orphan")
        upload_storage.append_journal(upload_root, "pending", sid)
        reconcile_uploads(engine, settings)
        assert not final.exists()
        journal = _journal(upload_root)
        assert f"pending {sid}" in journal
        assert f"reconciled {sid}" in journal
        usage = json.loads((upload_root / "state" / "usage.json").read_text("utf-8"))
        assert isinstance(usage.get("committed_bytes"), int)

    def test_reconcile_keeps_file_when_db_row_exists(
        self, engine: Engine, settings: Settings, upload_root: Path, client: TestClient
    ) -> None:
        project = _create_project(client)
        sid = str(uuid4())
        shard = upload_root / sid[:2]
        shard.mkdir(exist_ok=True)
        final = shard / f"{sid}.bin"
        final.write_bytes(b"kept")
        upload_storage.append_journal(upload_root, "pending", sid)
        with Session(engine) as session:
            with session.begin():
                session.add(
                    EngineeringEvidence(
                        project_id=UUID(project["id"]),
                        source_type="user_uploaded",
                        evidence_type="design",
                        title="kept",
                        source_reference=sid,
                        locator_json={"storage_id": sid, "size_bytes": 4},
                        content_hash=hashlib.sha256(b"kept").hexdigest(),
                        verification_status="unverified",
                        created_by="local_user",
                    )
                )
        reconcile_uploads(engine, settings)
        assert final.exists()
        journal = _journal(upload_root)
        assert f"committed {sid} recovered" in journal

    def test_reconcile_active_upload_protected_and_tmp_cleanup(
        self, engine: Engine, settings: Settings, upload_root: Path
    ) -> None:
        upload_id = str(uuid4())
        sid = str(uuid4())
        reservation = reserve_capacity(settings, upload_root, upload_id, sid)
        shard = upload_root / sid[:2]
        shard.mkdir(parents=True, exist_ok=True)
        final = shard / f"{sid}.bin"
        final.write_bytes(b"active")
        tmp = shard / f"tmp-{upload_id}.part"
        tmp.write_bytes(b"partial")
        upload_storage.append_journal(upload_root, "pending", sid)
        journal_before = _journal(upload_root)
        reconcile_uploads(engine, settings)
        # Active reservation protects final + tmp; journal untouched.
        assert final.exists() and tmp.exists()
        assert _journal(upload_root) == journal_before
        release_reservation(reservation)
        reconcile_uploads(engine, settings)
        assert not final.exists() and not tmp.exists()
        assert f"reconciled {sid}" in _journal(upload_root)

    def test_reconcile_commit_uncertain_and_db_unreachable(
        self, engine: Engine, settings: Settings, upload_root: Path
    ) -> None:
        sid = str(uuid4())
        shard = upload_root / sid[:2]
        shard.mkdir(exist_ok=True)
        final = shard / f"{sid}.bin"
        final.write_bytes(b"uncertain")
        upload_storage.append_journal(upload_root, "pending", sid)
        upload_storage.append_journal(upload_root, "commit_uncertain", sid)
        # DB unreachable -> fail-closed: no deletion, no reconciled
        bad_engine = build_engine(UNREACHABLE_DB_URL, 1)
        try:
            reconcile_uploads(bad_engine, settings)
        finally:
            bad_engine.dispose()
        assert final.exists()
        assert f"reconciled {sid}" not in _journal(upload_root)
        # DB reachable and no referencing row -> delete + reconciled
        reconcile_uploads(engine, settings)
        assert not final.exists()
        assert f"reconciled {sid}" in _journal(upload_root)

    def test_uncertain_commit_keeps_final_and_journal(
        self,
        client: TestClient,
        engine: Engine,
        settings: Settings,
        upload_root: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        project = _create_project(client)
        parsed = upload_service.ParsedUpload(
            evidence_type="design",
            title="uncertain",
            description=None,
            locator_json=None,
            file_bytes=b"uncertain-bytes",
            raw_filename="u.txt",
            display_filename="u.txt",
        )
        request_hash = "a" * 64

        def _raise_commit(self: Session, *args: object, **kwargs: object) -> None:
            raise OperationalError("COMMIT", {}, Exception("connection lost"))

        monkeypatch.setattr(Session, "commit", _raise_commit)
        with pytest.raises(UploadCommitUncertainError) as exc:
            upload_service.create_uploaded_evidence(
                engine,
                settings,
                UUID(project["id"]),
                parsed,
                request_hash=request_hash,
                idempotency_key=_key(),
            )
        assert exc.value.code == "upload_commit_uncertain"
        monkeypatch.undo()
        finals = _final_files(upload_root)
        assert len(finals) == 1
        assert finals[0].read_bytes() == b"uncertain-bytes"
        journal = _journal(upload_root)
        sid = finals[0].name[: -len(".bin")]
        assert f"pending {sid}" in journal
        assert f"commit_uncertain {sid}" in journal
        assert f"aborted {sid}" not in journal
        with Session(engine) as session:
            rows = session.scalars(
                select(EngineeringEvidence).where(
                    EngineeringEvidence.project_id == UUID(project["id"])
                )
            ).all()
            assert rows == []

    def test_definite_db_failure_deletes_final_and_records_aborted(
        self,
        client: TestClient,
        engine: Engine,
        settings: Settings,
        upload_root: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        project = _create_project(client)
        parsed = upload_service.ParsedUpload(
            evidence_type="design",
            title="definite",
            description=None,
            locator_json=None,
            file_bytes=b"definite-bytes",
            raw_filename="d.txt",
            display_filename="d.txt",
        )

        def _archived_lock(session: Session, project_id: object) -> object:
            return SimpleNamespace(status="archived")

        monkeypatch.setattr(
            upload_service.projects_repo, "lock_project_for_update", _archived_lock
        )
        with pytest.raises(Exception) as exc:
            upload_service.create_uploaded_evidence(
                engine,
                settings,
                UUID(project["id"]),
                parsed,
                request_hash="b" * 64,
                idempotency_key=_key(),
            )
        assert getattr(exc.value, "code", None) == "project_archived"
        monkeypatch.undo()
        assert _final_files(upload_root) == []
        journal = _journal(upload_root)
        assert "pending " in journal and "aborted " in journal
        with Session(engine) as session:
            rows = session.scalars(
                select(EngineeringEvidence).where(
                    EngineeringEvidence.project_id == UUID(project["id"])
                )
            ).all()
            assert rows == []
