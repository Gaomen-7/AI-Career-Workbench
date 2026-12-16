"""P2 final targeted remediation F1-R / F2-R regression tests.

F1-R: strict multipart closing-delimiter line validation (valid frames keep
bytes verbatim; malformed closing frames return 422 with no partial success).
F2-R: transaction outcome isolation and recovery (committed or uncertain
files are never wrongly deleted; reconciliation may delete only after the
original ingestion transaction is proven terminated).
"""

import hashlib
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, insert, select, text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.domain.p2.entities import EngineeringEvidence
from app.main import create_app
from app.services import upload_storage
from app.services import uploads as upload_service
from app.services.upload_storage import (
    UploadCommitUncertainError,
    UploadStorageUnavailableError,
    append_journal,
    reconcile_uploads,
    storage_transaction_advisory_key,
)
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded

pytestmark = pytest.mark.integration

FILE_HEADERS = (
    b'Content-Disposition: form-data; name="file"; filename="blob.dat"\r\n'
    b"Content-Type: application/octet-stream"
)
TEXT_HEADERS = b'Content-Disposition: form-data; name="title"'
EVIDENCE_TYPE_HEADERS = b'Content-Disposition: form-data; name="evidence_type"'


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


def _create_project(client: TestClient, name: str = "R2 定向修复项目") -> dict[str, Any]:
    resp = client.post(
        "/api/v1/projects", json={"name": name}, headers={"Idempotency-Key": _key()}
    )
    assert resp.status_code == 201, resp.text
    result: dict[str, Any] = resp.json()
    return result


def _final_files(upload_root: Path) -> list[Path]:
    found: list[Path] = []
    for entry in upload_root.iterdir():
        if entry.is_dir() and len(entry.name) == 2 and entry.name != "state":
            found.extend(p for p in entry.iterdir() if p.suffix == ".bin")
    return sorted(found)


def _journal(upload_root: Path) -> str:
    path = upload_root / "state" / "orphan-journal.log"
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _evidence_rows(engine: Engine, project_id: str) -> list[EngineeringEvidence]:
    with Session(engine) as session:
        rows = session.scalars(
            select(EngineeringEvidence).where(
                EngineeringEvidence.project_id == UUID(project_id)
            )
        ).all()
        return list(rows)


def _evidence_insert(project_id: str, sid: str, payload: bytes) -> Any:
    return insert(EngineeringEvidence).values(
        project_id=UUID(project_id),
        source_type="user_uploaded",
        evidence_type="design",
        title="late-committed",
        source_reference=sid,
        locator_json={"storage_id": sid, "size_bytes": len(payload)},
        content_hash=hashlib.sha256(payload).hexdigest(),
        verification_status="unverified",
        created_by="local_user",
    )


# ---------------------------------------------------------------------------
# F1-R: multipart closing-delimiter line validation
# ---------------------------------------------------------------------------


class TestMultipartClosingDelimiter:
    boundary = b"CloseBoundary"
    content_type = "multipart/form-data; boundary=CloseBoundary"

    def _frame(self, payload: bytes, closing: bytes) -> bytes:
        out = bytearray()
        for headers, data in (
            (EVIDENCE_TYPE_HEADERS, b"design"),
            (TEXT_HEADERS, b"r2-closing"),
            (FILE_HEADERS, payload),
        ):
            out += b"--" + self.boundary + b"\r\n" + headers + b"\r\n\r\n" + data + b"\r\n"
        out += closing
        return bytes(out)

    def _upload(
        self, client: TestClient, project_id: str, body: bytes, key: str | None = None
    ) -> Any:
        return client.post(
            f"/api/v1/projects/{project_id}/evidence/uploads",
            content=body,
            headers={
                "Content-Type": "multipart/form-data; boundary=CloseBoundary",
                "Idempotency-Key": key or _key(),
            },
        )

    def test_valid_closing_delimiter_lines_preserve_bytes_verbatim(self) -> None:
        payloads = [
            b"",
            b"plain-bytes",
            bytes(range(256)) + b"\x00",
            b"line1\r\nline2\r\n",
            b"trailing-cr\r",
            b"\r\n\r\n",
        ]
        closing_lines = [
            b"--CloseBoundary--\r\n",
            b"--CloseBoundary--\n",
            b"--CloseBoundary--",
            b"--CloseBoundary--   \t\r\n",
        ]
        for payload in payloads:
            for closing in closing_lines:
                body = self._frame(payload, closing)
                parsed = upload_service.parse_upload_body(body, self.content_type, 10 * 1024 * 1024)
                assert parsed.file_bytes == payload, (payload[:20], closing)
                assert parsed.title == "r2-closing"

    @pytest.mark.parametrize(
        "closing",
        [
            b"--CloseBoundary--junk\r\n",  # same-line garbage after closing delimiter
            b"--CloseBoundary---\r\n",  # extra dash after closing delimiter
            b"--CloseBoundary--\r\nepilogue",  # trailing epilogue bytes
            b"--CloseBoundary--\r\n--CloseBoundary--\r\n",  # extra frame after closing line
            b"--CloseBoundary--" + b" " * 65 + b"\r\n",  # transport padding overflow
            b"--CloseBoundary-",  # truncated closing delimiter
            b"",  # missing closing delimiter entirely
            b"garbage\r\n",  # non-delimiter trailing bytes
        ],
    )
    def test_malformed_closing_delimiter_returns_validation_error(
        self, closing: bytes
    ) -> None:
        body = self._frame(b"payload-bytes", closing)
        with pytest.raises(AppError) as exc:
            upload_service.parse_upload_body(body, self.content_type, 10 * 1024 * 1024)
        assert exc.value.code == "validation_error"

    def test_malformed_closing_prefix_inside_payload_is_rejected_not_truncated(self) -> None:
        payload = b"prefix\r\n--CloseBoundary--oops\r\nrest-of-payload"
        body = self._frame(payload, b"--CloseBoundary--\r\n")
        with pytest.raises(AppError) as exc:
            upload_service.parse_upload_body(body, self.content_type, 10 * 1024 * 1024)
        assert exc.value.code == "validation_error"

    def test_boundary_like_non_delimiter_bytes_still_preserved(self) -> None:
        payload = (
            b"a\r\n--CloseBoundary-not-a-delimiter\r\n"
            b"--CloseBoundaryX\n"
            b"--CloseBoundary \tnot-line-end\r\n"
            b"end"
        )
        body = self._frame(payload, b"--CloseBoundary--\r\n")
        parsed = upload_service.parse_upload_body(body, self.content_type, 10 * 1024 * 1024)
        assert parsed.file_bytes == payload

    def test_api_valid_closing_without_trailing_newline_keeps_bytes(
        self, client: TestClient, upload_root: Path
    ) -> None:
        project = _create_project(client)
        payload = bytes(range(256)) + b"\r\ntrailing\r\n"
        body = self._frame(payload, b"--CloseBoundary--")
        resp = self._upload(client, project["id"], body)
        assert resp.status_code == 201, resp.text
        locator = resp.json()["locator_json"]
        sid = locator["storage_id"]
        stored = upload_root / sid[:2] / f"{sid}.bin"
        assert stored.read_bytes() == payload
        assert locator["size_bytes"] == len(payload)
        assert locator["content_hash"] == hashlib.sha256(payload).hexdigest()

    def test_api_invalid_closing_frame_422_and_no_partial_success(
        self, client: TestClient, engine: Engine, upload_root: Path
    ) -> None:
        project = _create_project(client)
        for closing in (
            b"--CloseBoundary--junk\r\n",
            b"--CloseBoundary---\r\n",
            b"--CloseBoundary--\r\n--CloseBoundary--\r\n",
            b"--CloseBoundary--\r\njunk",
            b"--CloseBoundary-",
        ):
            body = self._frame(b"never-partially-stored", closing)
            resp = self._upload(client, project["id"], body)
            assert resp.status_code == 422, (closing, resp.text)
            assert resp.json()["code"] == "validation_error"
        assert _final_files(upload_root) == []
        assert "pending " not in _journal(upload_root)
        assert _evidence_rows(engine, project["id"]) == []


# ---------------------------------------------------------------------------
# F2-R: transaction outcome isolation and proven-termination recovery
# ---------------------------------------------------------------------------


class TestTransactionOutcomeIsolationAndRecovery:
    def _parsed(self, data: bytes) -> upload_service.ParsedUpload:
        return upload_service.ParsedUpload(
            evidence_type="design",
            title="r2-tx-case",
            description=None,
            locator_json=None,
            file_bytes=data,
            raw_filename="r2.bin",
            display_filename="r2.bin",
        )

    def _plant_pending(self, upload_root: Path, payload: bytes) -> tuple[str, Path]:
        sid = str(uuid4())
        shard = upload_root / sid[:2]
        shard.mkdir(parents=True, exist_ok=True)
        final = shard / f"{sid}.bin"
        final.write_bytes(payload)
        append_journal(upload_root, "pending", sid)
        return sid, final

    def test_committed_file_with_lost_journal_marker_is_recovered_not_deleted(
        self,
        client: TestClient,
        engine: Engine,
        settings: Settings,
        upload_root: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        project = _create_project(client)
        original_append = upload_service.append_journal

        def _drop_committed(root: Path, command: str, storage_id: str, **kwargs: Any) -> bool:
            if command == "committed":
                return True  # simulate lost journal marker after a committed tx
            result: bool = original_append(root, command, storage_id, **kwargs)
            return result

        monkeypatch.setattr(upload_service, "append_journal", _drop_committed)
        resp = client.post(
            f"/api/v1/projects/{project['id']}/evidence/uploads",
            files={"file": ("r2.txt", b"committed-lost-marker", "text/plain")},
            data={"evidence_type": "design", "title": "committed-lost"},
            headers={"Idempotency-Key": _key()},
        )
        monkeypatch.undo()
        assert resp.status_code == 201, resp.text
        sid = resp.json()["locator_json"]["storage_id"]
        final = upload_root / sid[:2] / f"{sid}.bin"
        assert final.read_bytes() == b"committed-lost-marker"
        assert f"committed {sid}" not in _journal(upload_root)
        reconcile_uploads(engine, settings)
        assert final.exists() and final.read_bytes() == b"committed-lost-marker"
        assert f"committed {sid} recovered" in _journal(upload_root)
        assert f"reconciled {sid}" not in _journal(upload_root)
        assert len(_evidence_rows(engine, project["id"])) == 1

    def test_reconcile_defers_deletion_until_original_transaction_terminates(
        self,
        client: TestClient,
        engine: Engine,
        settings: Settings,
        upload_root: Path,
    ) -> None:
        project = _create_project(client)
        sid, final = self._plant_pending(upload_root, b"in-flight")
        append_journal(upload_root, "commit_uncertain", sid)
        key = storage_transaction_advisory_key(sid)
        conn = engine.connect()
        tx = conn.begin()
        try:
            held = conn.execute(
                text("SELECT pg_try_advisory_xact_lock(:key)"), {"key": key}
            ).scalar_one()
            assert held is True
            journal_before = _journal(upload_root)
            # Original transaction still alive -> deletion must not happen and
            # no journal decision may be written.
            reconcile_uploads(engine, settings)
            assert final.exists()
            assert _journal(upload_root) == journal_before
            # The in-flight transaction finally commits with the evidence row
            # (late COMMIT landing after uncertainty was reported).
            conn.execute(_evidence_insert(project["id"], sid, b"in-flight"))
            tx.commit()
        except Exception:
            tx.rollback()
            raise
        finally:
            conn.close()
        # Terminated + committed -> file must be kept and recovered.
        reconcile_uploads(engine, settings)
        assert final.exists() and final.read_bytes() == b"in-flight"
        assert f"committed {sid} recovered" in _journal(upload_root)
        assert f"reconciled {sid}" not in _journal(upload_root)
        assert len(_evidence_rows(engine, project["id"])) == 1

    def test_reconcile_deletes_after_original_transaction_rolls_back(
        self,
        engine: Engine,
        settings: Settings,
        upload_root: Path,
    ) -> None:
        sid, final = self._plant_pending(upload_root, b"aborted-in-flight")
        append_journal(upload_root, "commit_uncertain", sid)
        key = storage_transaction_advisory_key(sid)
        conn = engine.connect()
        tx = conn.begin()
        try:
            held = conn.execute(
                text("SELECT pg_try_advisory_xact_lock(:key)"), {"key": key}
            ).scalar_one()
            assert held is True
            reconcile_uploads(engine, settings)
            assert final.exists()
            assert f"reconciled {sid}" not in _journal(upload_root)
            tx.rollback()
        finally:
            conn.close()
        # Transaction terminated without commit -> deletion now proven safe.
        reconcile_uploads(engine, settings)
        assert not final.exists()
        assert f"reconciled {sid}" in _journal(upload_root)

    def test_ingestion_transaction_holds_termination_marker(
        self,
        client: TestClient,
        engine: Engine,
        upload_root: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        project = _create_project(client)
        observed: dict[str, bool] = {}
        original_commit = Session.commit

        def _checking_commit(self: Session) -> None:
            finals = _final_files(upload_root)
            assert len(finals) == 1
            sid = finals[0].name[: -len(".bin")]
            key = storage_transaction_advisory_key(sid)
            with engine.connect() as probe:
                with probe.begin():
                    observed["try_lock"] = bool(
                        probe.execute(
                            text("SELECT pg_try_advisory_xact_lock(:key)"), {"key": key}
                        ).scalar_one()
                    )
            original_commit(self)

        monkeypatch.setattr(Session, "commit", _checking_commit)
        resp = client.post(
            f"/api/v1/projects/{project['id']}/evidence/uploads",
            files={"file": ("r2.txt", b"marker", "text/plain")},
            data={"evidence_type": "design", "title": "marker"},
            headers={"Idempotency-Key": _key()},
        )
        monkeypatch.undo()
        assert resp.status_code == 201, resp.text
        # While the ingestion transaction was alive the marker lock could not
        # be acquired by anyone else (proves termination proof is meaningful).
        assert observed.get("try_lock") is False

    def test_failed_rollback_keeps_final_as_uncertain_then_reconcile_recovers(
        self,
        client: TestClient,
        engine: Engine,
        settings: Settings,
        upload_root: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        project = _create_project(client)

        def _raise_integrity(self: Session, *args: object, **kwargs: object) -> None:
            raise IntegrityError("COMMIT", {}, Exception("server rejected"))

        def _broken_rollback(self: Session, *args: object, **kwargs: object) -> None:
            raise RuntimeError("rollback failed")

        monkeypatch.setattr(Session, "commit", _raise_integrity)
        monkeypatch.setattr(Session, "rollback", _broken_rollback)
        with pytest.raises(UploadCommitUncertainError):
            upload_service.create_uploaded_evidence(
                engine,
                settings,
                UUID(project["id"]),
                self._parsed(b"rollback-broken"),
                request_hash="f" * 64,
                idempotency_key=_key(),
            )
        monkeypatch.undo()
        # Rollback could not prove termination -> the final file is kept and
        # marked uncertain, never deleted or marked aborted in-process.
        finals = _final_files(upload_root)
        assert len(finals) == 1 and finals[0].read_bytes() == b"rollback-broken"
        sid = finals[0].name[: -len(".bin")]
        journal = _journal(upload_root)
        assert f"pending {sid}" in journal
        assert f"commit_uncertain {sid}" in journal
        assert f"aborted {sid}" not in journal
        assert _evidence_rows(engine, project["id"]) == []
        # Simulate termination of the broken connection's backend session.
        engine.dispose()
        reconcile_uploads(engine, settings)
        assert not finals[0].exists()
        assert f"reconciled {sid}" in _journal(upload_root)

    def test_db_unreachable_fails_closed_without_deletion(
        self,
        workspace: Path,
        upload_root: Path,
    ) -> None:
        from app.core.db import build_engine
        from tests.conftest import UNREACHABLE_DB_URL

        settings = Settings(
            _env_file=None,
            p2_workspace_root=str(workspace),
            p2_upload_root=str(upload_root),
        )
        sid, final = self._plant_pending(upload_root, b"db-down")
        append_journal(upload_root, "commit_uncertain", sid)
        bad_engine = build_engine(UNREACHABLE_DB_URL, 1)
        try:
            reconcile_uploads(bad_engine, settings)
        finally:
            bad_engine.dispose()
        assert final.exists()
        assert f"reconciled {sid}" not in _journal(upload_root)

    def test_uncertain_commit_error_is_not_treated_as_definite(self) -> None:
        assert upload_service._commit_outcome_is_uncertain(
            OperationalError("COMMIT", {}, Exception("lost"), connection_invalidated=True)
        )
        assert not upload_service._commit_outcome_is_uncertain(
            IntegrityError("COMMIT", {}, Exception("rejected"))
        )
        _ = upload_storage  # module import kept for clarity of tested surface

    def test_committed_ledger_append_failure_returns_201_and_keeps_evidence_and_file(
        self,
        client: TestClient,
        engine: Engine,
        upload_root: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        project = _create_project(client)
        payload = b"committed-ledger-fault-payload" * 4
        original_append = upload_service.append_journal
        seen: list[str] = []

        def _faulty_append(root: Path, command: str, storage_id: str, **kwargs: Any) -> bool:
            seen.append(command)
            if command == "committed":
                # Direct fault injection: ledger append raises instead of returning.
                raise UploadStorageUnavailableError()
            return original_append(root, command, storage_id, **kwargs)

        monkeypatch.setattr(upload_service, "append_journal", _faulty_append)
        resp = client.post(
            f"/api/v1/projects/{project['id']}/evidence/uploads",
            files={"file": ("ledger-fault.txt", payload, "text/plain")},
            data={"evidence_type": "design", "title": "committed-ledger-fault"},
            headers={"Idempotency-Key": _key()},
        )
        monkeypatch.undo()
        assert resp.status_code == 201, resp.text
        assert "committed" in seen
        sid = resp.json()["locator_json"]["storage_id"]
        final = upload_root / sid[:2] / f"{sid}.bin"
        assert final.exists() and final.read_bytes() == payload
        rows = _evidence_rows(engine, project["id"])
        assert len(rows) == 1
        assert rows[0].source_reference == sid
        journal = _journal(upload_root)
        assert f"pending {sid}" in journal
        assert f"committed {sid}" not in journal
        assert f"aborted {sid}" not in journal

    def test_commit_uncertain_ledger_append_failure_returns_503_and_keeps_file(
        self,
        client: TestClient,
        engine: Engine,
        upload_root: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        project = _create_project(client)
        payload = b"uncertain-ledger-fault-payload" * 4
        original_append = upload_service.append_journal
        seen: list[str] = []

        def _lost_commit(self: Session, *args: object, **kwargs: object) -> None:
            raise OperationalError(
                "COMMIT", {}, Exception("connection lost"), connection_invalidated=True
            )

        def _faulty_append(root: Path, command: str, storage_id: str, **kwargs: Any) -> bool:
            seen.append(command)
            if command == "commit_uncertain":
                # Direct fault injection: ledger append raises instead of returning.
                raise UploadStorageUnavailableError()
            return original_append(root, command, storage_id, **kwargs)

        monkeypatch.setattr(Session, "commit", _lost_commit)
        monkeypatch.setattr(upload_service, "append_journal", _faulty_append)
        resp = client.post(
            f"/api/v1/projects/{project['id']}/evidence/uploads",
            files={"file": ("ledger-fault.txt", payload, "text/plain")},
            data={"evidence_type": "design", "title": "uncertain-ledger-fault"},
            headers={"Idempotency-Key": _key()},
        )
        monkeypatch.undo()
        assert resp.status_code == 503, resp.text
        assert resp.json()["code"] == "upload_commit_uncertain"
        assert "commit_uncertain" in seen
        finals = _final_files(upload_root)
        assert len(finals) == 1 and finals[0].read_bytes() == payload
        sid = finals[0].name[: -len(".bin")]
        assert _evidence_rows(engine, project["id"]) == []
        journal = _journal(upload_root)
        assert f"pending {sid}" in journal
        assert f"commit_uncertain {sid}" not in journal
        assert f"aborted {sid}" not in journal