"""P2-T4 upload multipart parsing + controlled content ingestion.

HTTP layer asks for a bounded multipart body parse (stdlib parser; no new
dependency) and validated fields; the service layer performs idempotent
content admission/storage and single-transaction Evidence creation with
R2.3 three-state DB compensation.
"""

import hashlib
import json
import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from email.message import Message
from pathlib import Path
from typing import Any, Final
from uuid import UUID

from sqlalchemy import Engine, text
from sqlalchemy.exc import (
    DataError,
    DBAPIError,
    IntegrityError,
    InterfaceError,
    InternalError,
    OperationalError,
    ProgrammingError,
    SQLAlchemyError,
)
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.domain.p2.entities import EngineeringEvidence
from app.domain.p2.enums import EvidenceSourceType, EvidenceType, VerificationStatus
from app.domain.project.schemas import ProjectIdempotencyRecordIn
from app.repositories import constraint_name
from app.repositories import idempotency as idempotency_repo
from app.repositories import projects as projects_repo
from app.repositories.idempotency import OP_PROJECTS_CREATE_EVIDENCE, normalize_operation
from app.services.evidence_rules import (
    ensure_display_filename_allowed,
    evidence_payload,
    sanitize_display_filename,
    validate_locator_json,
    validation_error,
)
from app.services.projects import (
    IdempotencyConflictError,
    ProjectArchivedError,
    ProjectNotFoundError,
)
from app.services.upload_storage import (
    UploadCommitUncertainError,
    append_journal,
    delete_final,
    finalize_temp,
    release_reservation,
    reserve_capacity,
    resolve_upload_root,
    storage_transaction_advisory_key,
    write_temp_file,
)

MAX_MULTIPART_OVERHEAD: Final = 256 * 1024
MAX_MULTIPART_PARTS: Final = 32
MAX_PART_HEADER_BYTES: Final = 16 * 1024
MAX_PART_HEADER_LINES: Final = 64
_MAX_TRANSPORT_PADDING: Final = 64
_BOUNDARY_MAX_LENGTH: Final = 200
_ALLOWED_FORM_FIELDS: Final = frozenset(
    {"evidence_type", "title", "description", "locator_json"}
)
_EVIDENCE_TYPES: Final = frozenset(member.value for member in EvidenceType)
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MultipartPart:
    name: str
    filename: str | None
    data: bytes


@dataclass(frozen=True)
class ParsedUpload:
    evidence_type: str
    title: str
    description: str | None
    locator_json: dict[str, Any] | None
    file_bytes: bytes
    raw_filename: str | None
    display_filename: str


async def read_bounded_body(request: Any, max_total: int) -> bytes:
    declared = getattr(request, "headers", {}).get("content-length")
    if declared is not None:
        try:
            if int(declared) > max_total:
                raise AppError("upload_too_large", "Upload exceeds 10 MiB limit", 422)
        except ValueError:
            pass
    buffer = bytearray()
    async for chunk in request.stream():
        if len(buffer) + len(chunk) > max_total:
            raise AppError("upload_too_large", "Upload exceeds 10 MiB limit", 422)
        buffer.extend(chunk)
    return bytes(buffer)


def _extract_boundary(content_type: str | None) -> bytes:
    if not content_type:
        raise validation_error()
    media_type = content_type.split(";", 1)[0].strip().lower()
    if media_type != "multipart/form-data":
        raise validation_error()
    msg = Message()
    msg["content-type"] = content_type
    boundary = msg.get_param("boundary", header="content-type")
    if (
        not isinstance(boundary, str)
        or boundary == ""
        or len(boundary) > _BOUNDARY_MAX_LENGTH
    ):
        raise validation_error()
    try:
        return boundary.encode("latin-1")
    except UnicodeEncodeError:
        raise validation_error() from None


def _skip_transport_padding(body: bytes, pos: int) -> int | None:
    """Skip optional linear whitespace after a delimiter and consume the
    line ending. Returns the position after the line ending, or None."""
    start = pos
    while pos < len(body) and body[pos : pos + 1] in (b" ", b"\t"):
        pos += 1
    if pos - start > _MAX_TRANSPORT_PADDING:
        return None
    if body[pos : pos + 2] == b"\r\n":
        return pos + 2
    if body[pos : pos + 1] == b"\n":
        return pos + 1
    return None


def _classify_delimiter_line(
    body: bytes, idx: int, dash_boundary: bytes
) -> tuple[str, int] | None:
    """Classify a line-start occurrence of `--boundary` at `idx`.

    - ("open", next_pos): part delimiter line `--boundary` + optional linear
      whitespace (<= transport padding limit) + CRLF/LF.
    - ("close", end): closing delimiter line `--boundary--` + optional linear
      whitespace + CRLF/LF/EOF, and it MUST be the final bytes of the body.
      Any trailing epilogue/extra data after the closing line is a malformed
      frame (validation_error).
    - None: the occurrence is not a delimiter line (ordinary payload bytes).
    - validation_error is raised for a malformed closing delimiter line
      (`--boundary--` prefix not terminated as a valid terminal closing line)
      so a malformed frame can never be parsed partially.
    """
    after = idx + len(dash_boundary)
    if body[after : after + 2] == b"--":
        p = after + 2
        pad_start = p
        while p < len(body) and body[p : p + 1] in (b" ", b"\t"):
            p += 1
        if p - pad_start > _MAX_TRANSPORT_PADDING:
            raise validation_error()
        if body[p : p + 2] == b"\r\n":
            line_end = p + 2
        elif body[p : p + 1] == b"\n":
            line_end = p + 1
        elif p == len(body):
            line_end = p
        else:
            raise validation_error()
        if line_end != len(body):
            raise validation_error()
        return ("close", line_end)
    next_pos = _skip_transport_padding(body, after)
    if next_pos is None:
        return None
    return ("open", next_pos)


def _is_line_start(body: bytes, idx: int) -> bool:
    return (
        idx == 0
        or body[idx - 2 : idx] == b"\r\n"
        or (idx >= 1 and body[idx - 1 : idx] == b"\n")
    )


def _find_initial_delimiter(body: bytes, dash_boundary: bytes) -> tuple[str, int]:
    """First delimiter at body start or at the beginning of a line."""
    search = 0
    while True:
        idx = body.find(dash_boundary, search)
        if idx < 0:
            raise validation_error()
        if _is_line_start(body, idx):
            classified = _classify_delimiter_line(body, idx, dash_boundary)
            if classified is not None:
                return classified
        search = idx + 1


def _parse_part_headers(header_block: bytes) -> tuple[str, str | None]:
    if b"\x00" in header_block:
        raise validation_error()
    normalized = header_block.replace(b"\r\n", b"\n")
    lines = normalized.split(b"\n")
    if len(lines) > MAX_PART_HEADER_LINES:
        raise validation_error()
    disposition_value: bytes | None = None
    for raw_line in lines:
        if raw_line == b"":
            raise validation_error()
        colon = raw_line.find(b":")
        if colon <= 0:
            raise validation_error()
        key = raw_line[:colon].strip().lower()
        value = raw_line[colon + 1 :].strip()
        if key == b"content-disposition":
            if disposition_value is not None:
                raise validation_error()
            disposition_value = value
    if disposition_value is None:
        raise validation_error()
    try:
        disposition_text = disposition_value.decode("utf-8")
    except UnicodeDecodeError:
        disposition_text = disposition_value.decode("latin-1")
    try:
        disp = Message()
        disp["content-disposition"] = disposition_text
        name = disp.get_param("name", header="content-disposition")
        filename = disp.get_filename()
    except (TypeError, ValueError, IndexError):
        raise validation_error() from None
    if not isinstance(name, str) or name == "":
        raise validation_error()
    return name, filename if filename != "" else None


def parse_multipart_parts(body: bytes, content_type: str | None) -> list[MultipartPart]:
    boundary = _extract_boundary(content_type)
    dash_boundary = b"--" + boundary
    if not body:
        raise validation_error()
    kind, pos = _find_initial_delimiter(body, dash_boundary)
    parts: list[MultipartPart] = []
    while True:
        if kind == "close":
            # The strict classifier guarantees the closing delimiter line is
            # exact and terminal; anything else already raised validation_error.
            return parts
        header_start = pos
        # Bound the header scan: never search the whole body for a terminator.
        header_limit = min(len(body), header_start + MAX_PART_HEADER_BYTES)
        crlf_end = body.find(b"\r\n\r\n", header_start, header_limit)
        lf_end = body.find(b"\n\n", header_start, header_limit)
        if crlf_end >= 0 and (lf_end < 0 or crlf_end <= lf_end):
            header_end, sep_len = crlf_end, 4
        elif lf_end >= 0:
            header_end, sep_len = lf_end, 2
        else:
            raise validation_error()
        name, filename = _parse_part_headers(body[header_start:header_end])
        data_start = header_end + sep_len
        # Locate the next boundary line; candidate delimiters inside binary
        # payload bytes are only honoured when framed as a real delimiter
        # line (preceded by CRLF/LF and followed by CRLF/LF or "--"). The
        # line ending before the delimiter belongs to the delimiter and is
        # not part of the part body; all other bytes are preserved verbatim.
        search = data_start
        next_pos = -1
        data_end = -1
        next_kind = ""
        while True:
            idx = body.find(dash_boundary, search)
            if idx < 0:
                raise validation_error()
            if idx >= data_start + 2 and body[idx - 2 : idx] == b"\r\n":
                candidate_end = idx - 2
            elif idx >= data_start + 1 and body[idx - 1 : idx] == b"\n":
                candidate_end = idx - 1
            else:
                search = idx + 1
                continue
            classified = _classify_delimiter_line(body, idx, dash_boundary)
            if classified is None:
                search = idx + 1
                continue
            next_kind, next_pos = classified
            data_end = candidate_end
            break
        parts.append(
            MultipartPart(
                name=name,
                filename=filename,
                data=body[data_start:data_end],
            )
        )
        if len(parts) > MAX_MULTIPART_PARTS:
            raise validation_error()
        kind = next_kind
        pos = next_pos


def parse_upload_body(
    body: bytes, content_type: str | None, max_file_bytes: int
) -> ParsedUpload:
    parts = parse_multipart_parts(body, content_type)
    file_parts: list[MultipartPart] = []
    fields: dict[str, str] = {}
    for part in parts:
        if part.name == "file":
            file_parts.append(part)
        elif part.name in _ALLOWED_FORM_FIELDS:
            if part.filename is not None:
                raise validation_error()
            if part.name in fields:
                raise validation_error()
            try:
                fields[part.name] = part.data.decode("utf-8")
            except UnicodeDecodeError:
                raise validation_error() from None
        else:
            raise validation_error()
    if len(file_parts) != 1:
        raise validation_error()
    file_part = file_parts[0]
    if len(file_part.data) > max_file_bytes:
        raise AppError("upload_too_large", "Upload exceeds 10 MiB limit", 422)
    evidence_type = fields.get("evidence_type")
    if evidence_type is None or evidence_type not in _EVIDENCE_TYPES:
        raise validation_error()
    title = fields.get("title")
    if title is None or not (1 <= len(title) <= 300):
        raise validation_error()
    description = fields.get("description")
    locator_json: dict[str, Any] | None = None
    if "locator_json" in fields:
        try:
            decoded = json.loads(fields["locator_json"])
        except (json.JSONDecodeError, ValueError):
            raise validation_error() from None
        locator_json = validate_locator_json(decoded)
    display_filename = sanitize_display_filename(file_part.filename)
    ensure_display_filename_allowed(display_filename)
    return ParsedUpload(
        evidence_type=evidence_type,
        title=title,
        description=description,
        locator_json=locator_json,
        file_bytes=file_part.data,
        raw_filename=file_part.filename,
        display_filename=display_filename,
    )


def _cleanup_temp(upload_root: Path, tmp: Path | None) -> None:
    if tmp is None:
        return
    try:
        tmp.unlink()
    except OSError:
        pass


def _compensate_failure(
    upload_root: Path,
    storage_id: str,
    *,
    final_placed: bool,
    pending_written: bool,
    tmp: Path | None,
) -> None:
    _cleanup_temp(upload_root, tmp)
    if final_placed:
        if delete_final(upload_root, storage_id):
            append_journal(upload_root, "aborted", storage_id, ignore_errors=True)
        else:
            append_journal(upload_root, "orphan", storage_id, ignore_errors=True)
    elif pending_written:
        append_journal(upload_root, "aborted", storage_id, ignore_errors=True)


def _safe_rollback(session: Session) -> bool:
    """Rollback must never mask the original error. Returns True only when
    the rollback completed, i.e. the transaction is proven terminated;
    False means the transaction outcome is unknown and the caller must NOT
    delete any stored file."""
    try:
        session.rollback()
        return True
    except Exception:
        try:
            session.close()
        except Exception:
            pass
        return False


def _close_quietly(session: Session) -> None:
    try:
        session.close()
    except Exception:
        pass


def _append_outcome_best_effort(upload_root: Path, command: str, storage_id: str) -> None:
    """Append a post-decision journal outcome without ever raising.

    Once a transaction outcome is decided (committed or uncertain), a ledger
    failure must not escape into failure compensation and delete a stored
    file. All ordinary exceptions from the ledger call are swallowed and
    logged; reconciliation remains able to recover from the earlier
    pending/commit_uncertain state.
    """
    try:
        append_journal(upload_root, command, storage_id, ignore_errors=True)
    except Exception:
        logger.warning(
            "failed to append upload outcome journal: %s %s",
            command,
            storage_id,
            exc_info=True,
        )


def _mark_commit_uncertain(upload_root: Path, storage_id: str) -> None:
    _append_outcome_best_effort(upload_root, "commit_uncertain", storage_id)


def _acquire_transaction_marker(session: Session, storage_id: str) -> None:
    """Transaction-scoped PostgreSQL advisory lock held until this
    transaction ends (COMMIT/ROLLBACK or backend termination). Reconciliation
    requires acquiring the same key before deleting anything, which proves
    that the ingestion transaction for this storage_id has terminated."""
    session.execute(
        text("SELECT pg_advisory_xact_lock(:key)"),
        {"key": storage_transaction_advisory_key(storage_id)},
    )


def _commit_outcome_is_uncertain(exc: BaseException) -> bool:
    """Three-state isolation for session.commit() failures.

    Only true when COMMIT may have reached the database without a confirmed
    response (timeout / network drop / driver disconnect / connection lost).
    Server-side SQL errors (constraint, data, programming, internal) and
    session errors raised before COMMIT was sent are definite failures.
    Unknown exceptions default to uncertain (fail-safe: never delete a file
    whose evidence row might exist; startup reconciliation decides later).
    """
    if isinstance(exc, (IntegrityError, DataError, ProgrammingError, InternalError)):
        return False
    if isinstance(exc, (OperationalError, InterfaceError, OSError, TimeoutError)):
        return True
    if isinstance(exc, DBAPIError):
        return bool(getattr(exc, "connection_invalidated", False))
    if isinstance(exc, SQLAlchemyError):
        return False
    return True


def store_evidence_content(
    engine: Engine,
    settings: Settings,
    project_id: UUID,
    data: bytes,
    *,
    evidence_type: str,
    title: str,
    description: str | None,
    locator_client: dict[str, Any] | None,
    display_filename: str,
    locator_extra: dict[str, Any],
    source_type: str,
    verification_status: str,
    verification_json: dict[str, Any] | None,
    created_by: str,
    idempotency_key: str | None,
    request_hash: str | None,
) -> tuple[int, dict[str, Any]]:
    """Admission -> temp/final storage -> single-transaction Evidence write.

    Public uploads pass idempotency_key/request_hash; internal Agent reports
    omit them (no public idempotency ledger entry). DB result compensation
    follows R2.3 §5.3 step 9 three-state semantics.
    """
    content_hash = hashlib.sha256(data).hexdigest()
    size_bytes = len(data)
    normalized: str | None = None
    if idempotency_key is not None:
        normalized = normalize_operation(OP_PROJECTS_CREATE_EVIDENCE, project_id)
        with Session(engine) as session:
            record = idempotency_repo.get_record(session, normalized, idempotency_key)
            if record is not None:
                if record.request_hash != request_hash:
                    raise IdempotencyConflictError()
                return record.response_status, record.response_json
    with Session(engine) as session:
        project = projects_repo.get_project(session, project_id)
        if project is None:
            raise ProjectNotFoundError()
        if project.status == "archived":
            raise ProjectArchivedError()

    upload_root = resolve_upload_root(settings)
    upload_id = str(uuid.uuid4())
    storage_id = str(uuid.uuid4())
    reservation = reserve_capacity(settings, upload_root, upload_id, storage_id)
    final_placed = False
    pending_written = False
    tmp: Path | None = None
    try:
        try:
            tmp = write_temp_file(upload_root, upload_id, storage_id, data)
            append_journal(upload_root, "pending", storage_id)
            pending_written = True
            finalize_temp(upload_root, tmp, storage_id)
            tmp = None
            final_placed = True
        except Exception:
            _cleanup_temp(upload_root, tmp)
            if pending_written:
                append_journal(upload_root, "aborted", storage_id, ignore_errors=True)
            raise

        server_locator: dict[str, Any] = {
            "storage_id": storage_id,
            "display_filename": display_filename,
            "size_bytes": size_bytes,
            "content_hash": content_hash,
            **locator_extra,
        }
        merged_locator: dict[str, Any] = {
            **(locator_client or {}),
            **server_locator,
        }
        now = datetime.now(UTC)
        session = Session(engine)
        try:
            _acquire_transaction_marker(session, storage_id)
            project = projects_repo.lock_project_for_update(session, project_id)
            if project is None:
                raise ProjectNotFoundError()
            if project.status == "archived":
                raise ProjectArchivedError()
            evidence = EngineeringEvidence(
                project_id=project_id,
                source_type=source_type,
                evidence_type=evidence_type,
                title=title,
                description=description,
                source_reference=storage_id,
                locator_json=merged_locator,
                content_hash=content_hash,
                verification_status=verification_status,
                verification_json=verification_json,
                created_by=created_by,
                created_at=now,
                updated_at=now,
            )
            session.add(evidence)
            session.flush()
            payload = evidence_payload(evidence)
            if idempotency_key is not None and normalized is not None:
                idempotency_repo.insert_record(
                    session,
                    ProjectIdempotencyRecordIn(
                        operation=normalized,
                        idempotency_key=idempotency_key,
                        request_hash=request_hash or "",
                        resource_type="project",
                        resource_id=project_id,
                        response_status=201,
                        response_json=payload,
                    ),
                )
                session.flush()
            # Flush once more so session.commit() only sends COMMIT: any
            # flush error surfaces here as a definite pre-commit failure.
            session.flush()
            try:
                session.commit()
            except Exception as exc:
                if _commit_outcome_is_uncertain(exc) or not _safe_rollback(session):
                    # COMMIT sent but not acknowledged, or rollback could not
                    # prove termination: keep final + pending, append
                    # commit_uncertain, never delete or write aborted.
                    _close_quietly(session)
                    _mark_commit_uncertain(upload_root, storage_id)
                    raise UploadCommitUncertainError() from exc
                # Definite failure with a proven rollback: outer handlers
                # delete the final file via compensation.
                raise
        except UploadCommitUncertainError:
            raise
        except IntegrityError as exc:
            if not _safe_rollback(session):
                _close_quietly(session)
                _mark_commit_uncertain(upload_root, storage_id)
                raise UploadCommitUncertainError() from exc
            _compensate_failure(
                upload_root,
                storage_id,
                final_placed=final_placed,
                pending_written=pending_written,
                tmp=tmp,
            )
            if (
                constraint_name(exc) == "uq_idempotency_operation_key"
                and idempotency_key is not None
                and normalized is not None
            ):
                with Session(engine) as reader:
                    winner = idempotency_repo.get_record(reader, normalized, idempotency_key)
                if winner is not None:
                    if winner.request_hash != request_hash:
                        raise IdempotencyConflictError() from exc
                    return winner.response_status, winner.response_json
            raise
        except Exception as exc:
            if not _safe_rollback(session):
                # Rollback failed: transaction termination cannot be proven,
                # so the stored file is kept and marked uncertain instead of
                # being deleted here; reconciliation decides under the
                # transaction-termination proof.
                _close_quietly(session)
                _mark_commit_uncertain(upload_root, storage_id)
                raise UploadCommitUncertainError() from exc
            _compensate_failure(
                upload_root,
                storage_id,
                final_placed=final_placed,
                pending_written=pending_written,
                tmp=tmp,
            )
            raise
        else:
            _append_outcome_best_effort(upload_root, "committed", storage_id)
            return 201, payload
        finally:
            try:
                session.close()
            except Exception:
                pass
    finally:
        release_reservation(reservation)


def create_uploaded_evidence(
    engine: Engine,
    settings: Settings,
    project_id: UUID,
    parsed: ParsedUpload,
    *,
    request_hash: str,
    idempotency_key: str,
) -> tuple[int, dict[str, Any]]:
    return store_evidence_content(
        engine,
        settings,
        project_id,
        parsed.file_bytes,
        evidence_type=parsed.evidence_type,
        title=parsed.title,
        description=parsed.description,
        locator_client=parsed.locator_json,
        display_filename=parsed.display_filename,
        locator_extra={},
        source_type=EvidenceSourceType.USER_UPLOADED.value,
        verification_status=VerificationStatus.UNVERIFIED.value,
        verification_json=None,
        created_by="local_user",
        idempotency_key=idempotency_key,
        request_hash=request_hash,
    )
