"""P2 final-acceptance remediation regression tests (F1/F2/F3).

Covers multipart byte fidelity + bounded parsing, DB commit three-state
isolation, journal anomaly protection, deterministic reconciliation, orphan
temp-file quota accounting and a real cross-process concurrency test.
"""

import hashlib
import json
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, select
from sqlalchemy.exc import IntegrityError, InvalidRequestError, OperationalError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.domain.p2.entities import EngineeringEvidence
from app.main import create_app
from app.services import upload_storage
from app.services import uploads as upload_service
from app.services.upload_storage import (
    UploadCommitUncertainError,
    UploadStorageFullError,
    UploadStorageUnavailableError,
    read_verified_content,
    reconcile_uploads,
    release_reservation,
    reserve_capacity,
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


def _create_project(client: TestClient, name: str = "修复回归项目") -> dict:
    resp = client.post(
        "/api/v1/projects", json={"name": name}, headers={"Idempotency-Key": _key()}
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _multipart(
    boundary: bytes,
    parts: list[tuple[bytes, bytes]],
    line_end: bytes = b"\r\n",
) -> bytes:
    out = bytearray()
    for headers, data in parts:
        out += b"--" + boundary + line_end
        out += headers + line_end + line_end
        out += data + line_end
    out += b"--" + boundary + b"--" + line_end
    return bytes(out)


def _upload_body(boundary: bytes, payload: bytes, line_end: bytes = b"\r\n") -> bytes:
    return _multipart(
        boundary,
        [
            (EVIDENCE_TYPE_HEADERS, b"design"),
            (TEXT_HEADERS, b"remediation"),
            (FILE_HEADERS, payload),
        ],
        line_end=line_end,
    )


def _final_files(upload_root: Path) -> list[Path]:
    found: list[Path] = []
    for entry in upload_root.iterdir():
        if entry.is_dir() and len(entry.name) == 2 and entry.name != "state":
            found.extend(p for p in entry.iterdir() if p.suffix == ".bin")
    return sorted(found)


def _journal(upload_root: Path) -> str:
    path = upload_root / "state" / "orphan-journal.log"
    return path.read_text(encoding="utf-8") if path.exists() else ""


# ---------------------------------------------------------------------------
# F1: multipart byte fidelity + bounded parsing
# ---------------------------------------------------------------------------


class TestMultipartFidelity:
    def test_parse_preserves_binary_bytes_and_trailing_newlines(self) -> None:
        boundary = b"FixedBoundary123"
        payloads = [
            bytes(range(256)) + b"\x00\x00",
            b"before\r\n--FixedBoundary123-not-a-delimiter\r\n--FixedBoundary123X\nend",
            b"line1\r\nline2\r\n",
            b"line1\nline2\n",
            b"trailing-cr\r",
            b"",
        ]
        for payload in payloads:
            body = _upload_body(boundary, payload)
            parsed = upload_service.parse_upload_body(
                body, "multipart/form-data; boundary=FixedBoundary123", 10 * 1024 * 1024
            )
            assert parsed.file_bytes == payload, payload[:40]
            assert parsed.title == "remediation"

    def test_parse_preserves_trailing_cr_with_lf_only_framing(self) -> None:
        boundary = b"LfBoundary"
        payload = b"data-ends-with-lf\n"
        body = _upload_body(boundary, payload, line_end=b"\n")
        parsed = upload_service.parse_upload_body(
            body, "multipart/form-data; boundary=LfBoundary", 10 * 1024 * 1024
        )
        assert parsed.file_bytes == payload

    def test_parse_rejects_unbounded_or_malformed_input(self) -> None:
        boundary = b"B"
        ct = "multipart/form-data; boundary=B"
        # oversized part header
        huge_headers = (
            b'Content-Disposition: form-data; name="file"; filename="a.bin"\r\n'
            + b"X-Pad: "
            + b"a" * (upload_service.MAX_PART_HEADER_BYTES + 16)
        )
        body = _multipart(boundary, [(huge_headers, b"x")])
        with pytest.raises(Exception) as exc:
            upload_service.parse_upload_body(body, ct, 10 * 1024 * 1024)
        assert getattr(exc.value, "code", None) == "validation_error"
        # too many parts
        many = [
            (b'Content-Disposition: form-data; name="x"', b"v")
            for _ in range(upload_service.MAX_MULTIPART_PARTS + 1)
        ]
        with pytest.raises(Exception) as exc2:
            upload_service.parse_upload_body(_multipart(boundary, many), ct, 10 * 1024 * 1024)
        assert getattr(exc2.value, "code", None) == "validation_error"
        # duplicate content-disposition / missing closing delimiter
        dup = _multipart(
            boundary,
            [
                (
                    b'Content-Disposition: form-data; name="a"\r\n'
                    b'Content-Disposition: form-data; name="b"',
                    b"v",
                )
            ],
        )
        with pytest.raises(Exception) as exc3:
            upload_service.parse_multipart_parts(dup, ct)
        assert getattr(exc3.value, "code", None) == "validation_error"
        unclosed = _upload_body(boundary, b"abc")[: -len(b"--B--\r\n")]
        with pytest.raises(Exception) as exc4:
            upload_service.parse_multipart_parts(unclosed, ct)
        assert getattr(exc4.value, "code", None) == "validation_error"
        # wrong media type prefix (must be exactly multipart/form-data)
        with pytest.raises(Exception) as exc5:
            upload_service.parse_multipart_parts(_upload_body(boundary, b"x"), ct + "x")
        assert getattr(exc5.value, "code", None) == "validation_error"

    def test_upload_api_keeps_bytes_verbatim(
        self, client: TestClient, upload_root: Path, settings: Settings
    ) -> None:
        project = _create_project(client)
        boundary = b"FixedBoundary123"
        payload = (
            bytes(range(256))
            + b"\r\n--FixedBoundary123-inline\r\n"
            + b"\x00\r\n\n"
            + b"\r\n"
        )
        body = _upload_body(boundary, payload)
        key = _key()
        resp = client.post(
            f"/api/v1/projects/{project['id']}/evidence/uploads",
            content=body,
            headers={
                "Content-Type": "multipart/form-data; boundary=FixedBoundary123",
                "Idempotency-Key": key,
            },
        )
        assert resp.status_code == 201, resp.text
        locator = resp.json()["locator_json"]
        assert locator["size_bytes"] == len(payload)
        assert locator["content_hash"] == hashlib.sha256(payload).hexdigest()
        sid = locator["storage_id"]
        stored = upload_root / sid[:2] / f"{sid}.bin"
        assert stored.read_bytes() == payload
        assert (
            read_verified_content(settings, sid, locator["size_bytes"], locator["content_hash"])
            == payload
        )
        # same-key replay must not create another file or Evidence row
        replay = client.post(
            f"/api/v1/projects/{project['id']}/evidence/uploads",
            content=body,
            headers={
                "Content-Type": "multipart/form-data; boundary=FixedBoundary123",
                "Idempotency-Key": key,
            },
        )
        assert replay.status_code == 201, replay.text
        assert replay.json()["id"] == resp.json()["id"]
        assert len(_final_files(upload_root)) == 1

    def test_raw_body_too_large_returns_upload_too_large(
        self, client: TestClient, upload_root: Path
    ) -> None:
        project = _create_project(client)
        boundary = b"BigBoundary"
        body = _upload_body(boundary, b"a" * (10 * 1024 * 1024 + 1024))
        resp = client.post(
            f"/api/v1/projects/{project['id']}/evidence/uploads",
            content=body,
            headers={
                "Content-Type": "multipart/form-data; boundary=BigBoundary",
                "Idempotency-Key": _key(),
            },
        )
        assert resp.status_code == 422, resp.text
        assert resp.json()["code"] == "upload_too_large"
        assert _final_files(upload_root) == []


# ---------------------------------------------------------------------------
# F2: commit three-state isolation + journal anomaly protection + recovery
# ---------------------------------------------------------------------------


class TestCommitIsolationAndRecovery:
    def _parsed(self, data: bytes) -> upload_service.ParsedUpload:
        return upload_service.ParsedUpload(
            evidence_type="design",
            title="commit-case",
            description=None,
            locator_json=None,
            file_bytes=data,
            raw_filename="c.bin",
            display_filename="c.bin",
        )

    def test_definite_commit_server_error_deletes_final_and_records_aborted(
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

        monkeypatch.setattr(Session, "commit", _raise_integrity)
        with pytest.raises(IntegrityError):
            upload_service.create_uploaded_evidence(
                engine,
                settings,
                UUID(project["id"]),
                self._parsed(b"definite-server"),
                request_hash="c" * 64,
                idempotency_key=_key(),
            )
        monkeypatch.undo()
        assert _final_files(upload_root) == []
        journal = _journal(upload_root)
        assert "pending " in journal and "aborted " in journal
        assert "commit_uncertain" not in journal
        with Session(engine) as session:
            rows = session.scalars(
                select(EngineeringEvidence).where(
                    EngineeringEvidence.project_id == UUID(project["id"])
                )
            ).all()
            assert rows == []

    def test_commit_session_error_before_send_is_definite(
        self,
        client: TestClient,
        engine: Engine,
        settings: Settings,
        upload_root: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        project = _create_project(client)

        def _raise_session(self: Session, *args: object, **kwargs: object) -> None:
            raise InvalidRequestError("COMMIT not sent")

        monkeypatch.setattr(Session, "commit", _raise_session)
        with pytest.raises(InvalidRequestError):
            upload_service.create_uploaded_evidence(
                engine,
                settings,
                UUID(project["id"]),
                self._parsed(b"definite-session"),
                request_hash="d" * 64,
                idempotency_key=_key(),
            )
        monkeypatch.undo()
        assert _final_files(upload_root) == []
        journal = _journal(upload_root)
        assert "aborted " in journal and "commit_uncertain" not in journal

    def test_commit_connection_loss_is_uncertain(
        self,
        client: TestClient,
        engine: Engine,
        settings: Settings,
        upload_root: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        project = _create_project(client)

        def _raise_lost(self: Session, *args: object, **kwargs: object) -> None:
            raise OperationalError(
                "COMMIT", {}, Exception("connection lost"), connection_invalidated=True
            )

        monkeypatch.setattr(Session, "commit", _raise_lost)
        with pytest.raises(UploadCommitUncertainError):
            upload_service.create_uploaded_evidence(
                engine,
                settings,
                UUID(project["id"]),
                self._parsed(b"uncertain-conn"),
                request_hash="e" * 64,
                idempotency_key=_key(),
            )
        monkeypatch.undo()
        finals = _final_files(upload_root)
        assert len(finals) == 1 and finals[0].read_bytes() == b"uncertain-conn"
        journal = _journal(upload_root)
        sid = finals[0].name[: -len(".bin")]
        assert f"pending {sid}" in journal
        assert f"commit_uncertain {sid}" in journal
        assert "aborted " not in journal

    def test_journal_rejects_invalid_records_and_protects_torn_tail(
        self, upload_root: Path
    ) -> None:
        sid = str(uuid4())
        assert upload_storage.append_journal(upload_root, "pending", sid)
        path = upload_root / "state" / "orphan-journal.log"
        with open(path, "ab") as handle:
            handle.write(b"pending 1234")  # torn trailing record, no newline
        sid2 = str(uuid4())
        assert upload_storage.append_journal(upload_root, "committed", sid2)
        data = path.read_bytes()
        assert data.endswith(f"\ncommitted {sid2}\n".encode())
        before = len(data)
        with pytest.raises(UploadStorageUnavailableError):
            upload_storage.append_journal(upload_root, "DROP", str(uuid4()))
        with pytest.raises(UploadStorageUnavailableError):
            upload_storage.append_journal(upload_root, "pending", "not-a-uuid")
        with pytest.raises(UploadStorageUnavailableError):
            upload_storage.append_journal(
                upload_root, "committed", str(uuid4()), suffix="bogus"
            )
        assert path.stat().st_size == before
        # malformed / overlong / torn lines are ignored deterministically
        sid3 = str(uuid4())
        with open(path, "ab") as handle:
            handle.write(b"garbage line\n")
            handle.write(b"pending " + b"a" * 600 + b"\n")
            handle.write(f"unknowncmd {sid3}\n".encode())
            handle.write(b"\xff\xfe\n")
            handle.write(f"pending {sid3}\n".encode())
            handle.write(b"partial-tail")
        states = upload_storage._read_journal_states(upload_root)
        assert states == {sid: "pending", sid2: "committed", sid3: "pending"}

    def test_reconcile_is_deterministic_and_retries_orphan(
        self,
        engine: Engine,
        settings: Settings,
        upload_root: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        sid = str(uuid4())
        shard = upload_root / sid[:2]
        shard.mkdir(parents=True)
        final = shard / f"{sid}.bin"
        final.write_bytes(b"orphan-1")
        upload_storage.append_journal(upload_root, "pending", sid)
        reconcile_uploads(engine, settings)
        assert not final.exists()
        journal_once = _journal(upload_root)
        assert f"reconciled {sid}" in journal_once
        reconcile_uploads(engine, settings)
        assert _journal(upload_root) == journal_once

        # delete failure -> orphan_retry, then success on next run
        sid2 = str(uuid4())
        shard2 = upload_root / sid2[:2]
        shard2.mkdir(parents=True)
        final2 = shard2 / f"{sid2}.bin"
        final2.write_bytes(b"orphan-2")
        upload_storage.append_journal(upload_root, "pending", sid2)
        original_delete = upload_storage.delete_final

        def _fail_delete(root: Path, storage_id: str) -> bool:
            return False

        monkeypatch.setattr(upload_storage, "delete_final", _fail_delete)
        reconcile_uploads(engine, settings)
        assert final2.exists()
        assert f"orphan_retry {sid2}" in _journal(upload_root)
        assert f"reconciled {sid2}" not in _journal(upload_root)
        monkeypatch.setattr(upload_storage, "delete_final", original_delete)
        reconcile_uploads(engine, settings)
        assert not final2.exists()
        assert f"reconciled {sid2}" in _journal(upload_root)

    def test_reconcile_fails_closed_on_unreadable_active_reservation(
        self, engine: Engine, settings: Settings, upload_root: Path
    ) -> None:
        upload_id = str(uuid4())
        reservation_sid = str(uuid4())
        reservation = reserve_capacity(settings, upload_root, upload_id, reservation_sid)
        lock_path = reservation.lock_path
        with open(lock_path, "r+b") as handle:
            handle.seek(1)
            handle.write(b"not-a-valid-uuid")
            handle.flush()
        sid = str(uuid4())
        shard = upload_root / sid[:2]
        shard.mkdir(exist_ok=True)
        final = shard / f"{sid}.bin"
        final.write_bytes(b"protected")
        upload_storage.append_journal(upload_root, "pending", sid)
        reconcile_uploads(engine, settings)
        assert final.exists()
        assert f"reconciled {sid}" not in _journal(upload_root)
        release_reservation(reservation)
        reconcile_uploads(engine, settings)
        assert not final.exists()
        assert f"reconciled {sid}" in _journal(upload_root)


# ---------------------------------------------------------------------------
# F3: orphan temp quota accounting + real cross-process concurrency
# ---------------------------------------------------------------------------


class TestOrphanTempQuotaAndCrossProcess:
    def test_orphan_temp_file_counts_against_quota(
        self, workspace: Path, upload_root: Path
    ) -> None:
        settings = Settings(
            _env_file=None,
            p2_workspace_root=str(workspace),
            p2_upload_root=str(upload_root),
            p2_upload_max_file_bytes=100,
            p2_upload_max_total_bytes=150,
        )
        orphan_upload_id = str(uuid4())
        orphan_sid = str(uuid4())
        shard = upload_root / orphan_sid[:2]
        shard.mkdir(parents=True)
        tmp = shard / f"tmp-{orphan_upload_id}.part"
        tmp.write_bytes(b"o" * 100)
        with pytest.raises(UploadStorageFullError):
            reserve_capacity(settings, upload_root, str(uuid4()), str(uuid4()))
        tmp.unlink()
        reservation = reserve_capacity(settings, upload_root, str(uuid4()), str(uuid4()))
        release_reservation(reservation)

    def test_active_temp_file_not_double_counted(
        self, workspace: Path, upload_root: Path
    ) -> None:
        settings = Settings(
            _env_file=None,
            p2_workspace_root=str(workspace),
            p2_upload_root=str(upload_root),
            p2_upload_max_file_bytes=100,
            p2_upload_max_total_bytes=200,
        )
        upload_id_a = str(uuid4())
        sid_a = str(uuid4())
        reservation_a = reserve_capacity(settings, upload_root, upload_id_a, sid_a)
        shard = upload_root / sid_a[:2]
        shard.mkdir(exist_ok=True)
        tmp = shard / f"tmp-{upload_id_a}.part"
        tmp.write_bytes(b"a" * 100)
        reservation_b = reserve_capacity(settings, upload_root, str(uuid4()), str(uuid4()))
        release_reservation(reservation_b)
        release_reservation(reservation_a)

    def test_real_cross_process_concurrency_respects_quota(
        self, workspace: Path, upload_root: Path
    ) -> None:
        max_file = 1024
        max_total = 3 * max_file
        worker_count = 4
        duration = 2.0
        hold = 0.05
        events_dir = upload_root.parent / "events"
        events_dir.mkdir()
        worker_code = CROSS_PROCESS_WORKER
        procs = []
        for index in range(worker_count):
            events_file = events_dir / f"events-{index}.jsonl"
            proc = subprocess.Popen(
                [
                    sys.executable,
                    "-c",
                    worker_code,
                    str(workspace),
                    str(upload_root),
                    str(max_file),
                    str(max_total),
                    str(duration),
                    str(hold),
                    str(events_file),
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            procs.append((proc, events_file))
        summaries = []
        for proc, _events_file in procs:
            out, err = proc.communicate(timeout=60)
            assert proc.returncode == 0, f"worker failed: {err}\n{out}"
            summaries.append(json.loads(out.strip().splitlines()[-1]))
        assert all(item["errors"] == 0 for item in summaries), summaries
        assert sum(item["successes"] for item in summaries) > 3, summaries
        assert sum(item["fulls"] for item in summaries) > 0, summaries

        # reconstruct overlap intervals: acquire must precede release per file
        intervals: list[tuple[int, int]] = []
        for _proc, events_file in procs:
            lines = [
                json.loads(line)
                for line in events_file.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            acquires = [e["t"] for e in lines if e["event"] == "acquire"]
            releases = [e["t"] for e in lines if e["event"] == "release"]
            assert len(acquires) == len(releases)
            intervals.extend(zip(acquires, releases, strict=True))
        points: list[tuple[int, int]] = []
        for start, end in intervals:
            points.append((start, 1))
            points.append((end, -1))
        points.sort()
        concurrent = 0
        peak = 0
        for _ts, delta in points:
            concurrent += delta
            peak = max(peak, concurrent)
        assert peak <= 3, f"quota oversold: peak concurrency {peak} > 3"
        assert peak >= 2, f"workers did not overlap concurrently (peak {peak})"

    def test_killed_process_releases_reservation_and_capacity(
        self, workspace: Path, upload_root: Path
    ) -> None:
        max_file = 1024
        settings = Settings(
            _env_file=None,
            p2_workspace_root=str(workspace),
            p2_upload_root=str(upload_root),
            p2_upload_max_file_bytes=max_file,
            p2_upload_max_total_bytes=max_file,
        )
        proc = subprocess.Popen(
            [sys.executable, "-c", CRASH_WORKER, str(workspace), str(upload_root)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        assert proc.stdout is not None
        line = proc.stdout.readline()
        assert "READY" in line, line
        proc.kill()
        proc.wait(timeout=30)
        reservation = reserve_capacity(settings, upload_root, str(uuid4()), str(uuid4()))
        release_reservation(reservation)


CROSS_PROCESS_WORKER = """
import json
import os
import sys
import time
import uuid
from pathlib import Path

from app.core.config import Settings
from app.services.upload_storage import (
    UploadStorageFullError,
    release_reservation,
    reserve_capacity,
)

workspace, root, max_file, max_total, duration, hold, events_file = sys.argv[1:8]
settings = Settings(
    _env_file=None,
    p2_workspace_root=workspace,
    p2_upload_root=root,
    p2_upload_max_file_bytes=int(max_file),
    p2_upload_max_total_bytes=int(max_total),
)
successes = 0
fulls = 0
errors = 0
events = open(events_file, "a", encoding="utf-8")
deadline = time.monotonic() + float(duration)
while time.monotonic() < deadline:
    uid = str(uuid.uuid4())
    sid = str(uuid.uuid4())
    try:
        reservation = reserve_capacity(settings, Path(root), uid, sid)
    except UploadStorageFullError:
        fulls += 1
        time.sleep(0.01)
        continue
    except Exception:
        errors += 1
        time.sleep(0.01)
        continue
    try:
        events.write(json.dumps({"event": "acquire", "t": time.time_ns()}) + chr(10))
        events.flush()
        time.sleep(float(hold))
        events.write(json.dumps({"event": "release", "t": time.time_ns()}) + chr(10))
        events.flush()
        successes += 1
    finally:
        release_reservation(reservation)
events.close()
print(json.dumps({"successes": successes, "fulls": fulls, "errors": errors}))
"""

CRASH_WORKER = """
import sys
import time
import uuid
from pathlib import Path

from app.core.config import Settings
from app.services.upload_storage import reserve_capacity

workspace, root = sys.argv[1], sys.argv[2]
max_file = 1024
settings = Settings(
    _env_file=None,
    p2_workspace_root=workspace,
    p2_upload_root=root,
    p2_upload_max_file_bytes=max_file,
    p2_upload_max_total_bytes=max_file,
)
reservation = reserve_capacity(settings, Path(root), str(uuid.uuid4()), str(uuid.uuid4()))
print("READY", flush=True)
time.sleep(60)
"""
