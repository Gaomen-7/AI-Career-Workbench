"""P2-T4 controlled upload content storage (API R2.3 §5.3, Schema R2.2 §10).

Responsibilities (all under the deployment-configured upload root):
- fail-closed root resolution + bidirectional isolation from workspace root;
- reparse-point (symlink/junction) rejection on every business path;
- OS-level whole-file locks (POSIX flock / Windows LockFileEx) for quota,
  maintenance and per-upload reservations;
- filesystem-derived quota (no additive ledger): committed = sum of final
  object files, reserved = active reservations x single-file cap;
- atomic temp write -> pending journal -> os.replace(final);
- append-only orphan journal and startup reconciliation (maintenance lock
  non-blocking; active uploads are never cleaned);
- single-buffer verified read (hash/size checked on the exact bytes returned).

Nothing here touches the database except reconciliation's read-only
engineering_evidence reference existence check.
"""

import hashlib
import json
import logging
import os
import stat
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.domain.project.validators import is_path_within, resolve_workspace_root

logger = logging.getLogger("acw.uploads")

LOCK_TIMEOUT_SECONDS: Final = 5.0
MAX_FILE_BYTES_ABSOLUTE: Final = 10 * 1024 * 1024
_JOURNAL_NAME: Final = "orphan-journal.log"
_HEX: Final = frozenset("0123456789abcdef")
_JOURNAL_COMMANDS: Final = frozenset(
    {
        "pending",
        "committed",
        "aborted",
        "orphan",
        "orphan_retry",
        "reconciled",
        "commit_uncertain",
    }
)
_JOURNAL_SUFFIXES: Final = frozenset({"recovered"})
_MAX_JOURNAL_LINE_BYTES: Final = 512


class UploadStorageUnavailableError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "upload_storage_unavailable", "Upload storage is unavailable", 503
        )


class UploadStorageFullError(AppError):
    def __init__(self) -> None:
        super().__init__("upload_storage_full", "Upload storage quota exceeded", 422)


class UploadIntegrityFailedError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "upload_integrity_failed",
            "Stored upload content failed integrity verification",
            503,
        )


class UploadCommitUncertainError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "upload_commit_uncertain",
            "Upload commit result is uncertain; retry with the same Idempotency-Key",
            503,
        )


# ---------------------------------------------------------------------------
# Path safety
# ---------------------------------------------------------------------------


def _is_reparse(path: Path) -> bool:
    """True for symlink / junction / Windows reparse point (never follow)."""
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    if stat.S_ISLNK(st.st_mode):
        return True
    if os.name == "nt":
        attrs = getattr(st, "st_file_attributes", 0)
        if attrs & 0x400:  # FILE_ATTRIBUTE_REPARSE_POINT
            return True
        try:
            if os.path.isjunction(path):
                return True
        except (OSError, AttributeError):
            return False
    return False


def _assert_safe_under(root: Path, target: Path) -> None:
    """Every component from root (exclusive) to target must not be a link."""
    try:
        rel = target.relative_to(root)
    except ValueError:
        raise UploadStorageUnavailableError() from None
    current = root
    for part in rel.parts:
        current = current / part
        if _is_reparse(current):
            raise UploadStorageUnavailableError()


def _ensure_safe_dir(root: Path, target: Path) -> None:
    try:
        rel = target.relative_to(root)
    except ValueError:
        raise UploadStorageUnavailableError() from None
    current = root
    for part in rel.parts:
        current = current / part
        if _is_reparse(current):
            raise UploadStorageUnavailableError()
        if not current.exists():
            try:
                os.mkdir(current, 0o700)
            except FileExistsError:
                pass
            except OSError:
                raise UploadStorageUnavailableError() from None
        if _is_reparse(current) or not current.is_dir():
            raise UploadStorageUnavailableError()


def resolve_upload_root(settings: Settings) -> Path:
    """Fail-closed normalization + bidirectional isolation of both roots."""
    workspace = resolve_workspace_root(settings.p2_workspace_root)
    if workspace is None:
        raise UploadStorageUnavailableError()
    configured = settings.upload_root_config
    try:
        real = os.path.realpath(configured)
        upload = Path(real)
    except (OSError, RuntimeError, ValueError):
        raise UploadStorageUnavailableError() from None
    if _is_reparse(upload) or not upload.is_dir():
        raise UploadStorageUnavailableError()
    if is_path_within(upload, workspace) or is_path_within(workspace, upload):
        raise UploadStorageUnavailableError()
    return upload


def ensure_state_dirs(upload_root: Path) -> Path:
    state = upload_root / "state"
    _ensure_safe_dir(upload_root, state)
    _ensure_safe_dir(upload_root, state / "reservations")
    return state


# ---------------------------------------------------------------------------
# OS whole-file locks (flock / LockFileEx)
# ---------------------------------------------------------------------------


if os.name == "nt":
    import ctypes

    class _WinOverlapped(ctypes.Structure):
        _fields_ = [
            ("Internal", ctypes.c_void_p),
            ("InternalHigh", ctypes.c_void_p),
            ("Offset", ctypes.c_ulong),
            ("OffsetHigh", ctypes.c_ulong),
            ("hEvent", ctypes.c_void_p),
        ]


_IN_PROCESS_GUARD = threading.Lock()
_IN_PROCESS_HELD: set[str] = set()


class OSFileLock:
    """Exclusive whole-file OS lock. POSIX: flock; Windows: LockFileEx.

    Windows byte-range locks do not reliably conflict across handles of the
    same process, so an in-process guard also serializes locks on the same
    normalized path. Together this makes quota/maintenance/reservation locks
    mutually exclusive both across processes and across threads/requests.
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        self._fd: int | None = None
        self._overlapped: Any = None
        self._key: str | None = None

    @property
    def held(self) -> bool:
        return self._fd is not None

    def _try_lock(self, fd: int) -> bool:
        if os.name == "nt":
            import ctypes
            import msvcrt

            kernel32: Any = ctypes.WinDLL("kernel32", use_last_error=True)
            handle = msvcrt.get_osfhandle(fd)
            ov = _WinOverlapped()
            res = kernel32.LockFileEx(
                ctypes.c_void_p(handle),
                0x00000001 | 0x00000002,  # EXCLUSIVE | FAIL_IMMEDIATELY
                0,
                1,
                0,
                ctypes.byref(ov),
            )
            if res:
                self._overlapped = ov
                return True
            return False
        import importlib

        fcntl: Any = importlib.import_module("fcntl")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            return False

    def _release_local(self, key: str) -> None:
        with _IN_PROCESS_GUARD:
            _IN_PROCESS_HELD.discard(key)

    def acquire(self, *, blocking: bool = True, timeout: float = LOCK_TIMEOUT_SECONDS) -> bool:
        if self._fd is not None:
            return True
        if _is_reparse(self.path):
            raise UploadStorageUnavailableError()
        key = os.path.abspath(str(self.path))
        deadline = time.monotonic() + timeout
        while True:
            with _IN_PROCESS_GUARD:
                if key in _IN_PROCESS_HELD:
                    got_local = False
                else:
                    _IN_PROCESS_HELD.add(key)
                    got_local = True
            if not got_local:
                if not blocking or time.monotonic() >= deadline:
                    return False
                time.sleep(0.01)
                continue
            if _is_reparse(self.path):
                self._release_local(key)
                raise UploadStorageUnavailableError()
            try:
                fd = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o600)
            except OSError:
                self._release_local(key)
                if not blocking or time.monotonic() >= deadline:
                    return False
                time.sleep(0.01)
                continue
            if self._try_lock(fd):
                self._fd = fd
                self._key = key
                return True
            os.close(fd)
            self._release_local(key)
            if not blocking or time.monotonic() >= deadline:
                return False
            time.sleep(0.01)

    def release(self) -> None:
        fd, self._fd = self._fd, None
        key, self._key = self._key, None
        if key is not None:
            self._release_local(key)
        if fd is None:
            return
        if os.name == "nt":
            import ctypes
            import msvcrt

            kernel32: Any = ctypes.WinDLL("kernel32", use_last_error=True)
            try:
                handle = msvcrt.get_osfhandle(fd)
                ov = _WinOverlapped()
                kernel32.UnlockFileEx(ctypes.c_void_p(handle), 0, 1, 0, ctypes.byref(ov))
            except Exception:
                logger.warning("failed to unlock %s", self.path)
        else:
            import importlib

            fcntl: Any = importlib.import_module("fcntl")
            try:
                fcntl.flock(fd, fcntl.LOCK_UN)
            except OSError:
                logger.warning("failed to unlock %s", self.path)
        try:
            os.close(fd)
        except OSError:
            pass
        self._overlapped = None


# ---------------------------------------------------------------------------
# Quota derivation
# ---------------------------------------------------------------------------


@dataclass
class Reservation:
    upload_id: str
    storage_id: str
    lock_path: Path
    lock: OSFileLock


def _valid_storage_id(name: str) -> str | None:
    if not name.endswith(".bin"):
        return None
    stem = name[: -len(".bin")]
    try:
        parsed = uuid.UUID(stem)
    except ValueError:
        return None
    return stem if str(parsed) == stem else None


def _iter_final_files(
    upload_root: Path, active_upload_ids: set[str]
) -> tuple[int, int]:
    """Return (committed_bytes, ignored_count). Never follows links; any
    link/reparse under business paths -> fail-closed. Orphan temp files
    (tmp-<upload_id>.part with no live reservation holder) are counted in
    committed_bytes so crashed uploads cannot leak disk outside quota;
    temp files owned by an active reservation stay covered by reserved_bytes
    (not double counted)."""
    committed = 0
    ignored = 0
    try:
        top = sorted(upload_root.iterdir(), key=lambda p: p.name)
    except OSError:
        raise UploadStorageUnavailableError() from None
    for entry in top:
        if entry.name == "state":
            continue
        if _is_reparse(entry):
            raise UploadStorageUnavailableError()
        if not entry.is_dir():
            ignored += 1
            continue
        is_shard = len(entry.name) == 2 and all(c in _HEX for c in entry.name)
        if not is_shard:
            ignored += 1
            continue
        try:
            children = sorted(entry.iterdir(), key=lambda p: p.name)
        except OSError:
            raise UploadStorageUnavailableError() from None
        for child in children:
            if _is_reparse(child):
                raise UploadStorageUnavailableError()
            if not child.is_file():
                ignored += 1
                continue
            if child.name.startswith("tmp-") and child.name.endswith(".part"):
                upload_id = child.name[4:-5]
                try:
                    parsed_upload = uuid.UUID(upload_id)
                except ValueError:
                    ignored += 1
                    continue
                if str(parsed_upload) != upload_id:
                    ignored += 1
                    continue
                if upload_id in active_upload_ids:
                    continue
                try:
                    tmp_st = child.lstat()
                except OSError:
                    raise UploadStorageUnavailableError() from None
                if not stat.S_ISREG(tmp_st.st_mode):
                    ignored += 1
                    continue
                committed += tmp_st.st_size
                continue
            sid = _valid_storage_id(child.name)
            if sid is None or sid[:2] != entry.name:
                ignored += 1
                continue
            try:
                st = child.lstat()
            except OSError:
                raise UploadStorageUnavailableError() from None
            if not stat.S_ISREG(st.st_mode):
                ignored += 1
                continue
            committed += st.st_size
    if ignored:
        logger.warning("upload quota scan ignored %d non-object entries", ignored)
    return committed, ignored


def _iter_reservations(upload_root: Path) -> list[Path]:
    res_dir = upload_root / "state" / "reservations"
    _assert_safe_under(upload_root, res_dir)
    try:
        entries = sorted(res_dir.iterdir(), key=lambda p: p.name)
    except FileNotFoundError:
        return []
    except OSError:
        raise UploadStorageUnavailableError() from None
    result: list[Path] = []
    for entry in entries:
        if _is_reparse(entry):
            raise UploadStorageUnavailableError()
        if not entry.is_file():
            continue
        if entry.suffix != ".lock":
            continue
        result.append(entry)
    return result


def _derive_usage_locked(upload_root: Path, max_file_bytes: int) -> tuple[int, int]:
    """Called only while holding state/quota.lock. Returns (committed, reserved).
    Removes stale reservations whose lock can be acquired non-blockingly."""
    reserved = 0
    active_upload_ids: set[str] = set()
    for lock_path in _iter_reservations(upload_root):
        lock = OSFileLock(lock_path)
        if lock.acquire(blocking=False):
            lock.release()
            try:
                lock_path.unlink()
            except OSError:
                logger.warning("failed to remove stale reservation %s", lock_path.name)
        else:
            reserved += max_file_bytes
            active_upload_ids.add(lock_path.stem)
    committed, _ignored = _iter_final_files(upload_root, active_upload_ids)
    return committed, reserved


def _write_usage_best_effort(state: Path, committed: int) -> None:
    target = state / "usage.json"
    tmp = state / "usage.json.tmp"
    try:
        if _is_reparse(target) or _is_reparse(tmp):
            return
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            os.write(fd, json.dumps({"committed_bytes": committed}).encode("utf-8"))
            os.fsync(fd)
        finally:
            os.close(fd)
        os.replace(tmp, target)
    except OSError:
        logger.warning("failed to update upload usage.json diagnostic cache")


def reserve_capacity(
    settings: Settings, upload_root: Path, upload_id: str, storage_id: str
) -> Reservation:
    """Atomic admission under quota.lock using filesystem-derived usage."""
    state = ensure_state_dirs(upload_root)
    quota_path = state / "quota.lock"
    _assert_safe_under(upload_root, quota_path)
    quota = OSFileLock(quota_path)
    if not quota.acquire(blocking=True):
        raise UploadStorageUnavailableError()
    try:
        committed, reserved = _derive_usage_locked(upload_root, settings.p2_upload_max_file_bytes)
        _write_usage_best_effort(state, committed)
        if (
            committed + reserved + settings.p2_upload_max_file_bytes
            > settings.p2_upload_max_total_bytes
        ):
            raise UploadStorageFullError()
        lock_path = state / "reservations" / f"{upload_id}.lock"
        _assert_safe_under(upload_root, lock_path)
        flags = os.O_RDWR | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
        try:
            fd = os.open(lock_path, flags, 0o600)
        except OSError:
            raise UploadStorageUnavailableError() from None
        try:
            # Lock range starts at byte 0; storage_id starts at byte 1 so
            # other processes can read it even while the lock is held.
            os.write(fd, b" " + storage_id.encode("ascii"))
            os.fsync(fd)
        finally:
            os.close(fd)
        lock = OSFileLock(lock_path)
        if not lock.acquire(blocking=True):
            try:
                lock_path.unlink()
            except OSError:
                pass
            raise UploadStorageUnavailableError()
        return Reservation(
            upload_id=upload_id, storage_id=storage_id, lock_path=lock_path, lock=lock
        )
    finally:
        quota.release()


def release_reservation(reservation: Reservation) -> None:
    reservation.lock.release()
    try:
        reservation.lock_path.unlink()
    except FileNotFoundError:
        pass
    except OSError:
        logger.warning("failed to remove reservation %s", reservation.lock_path.name)


# ---------------------------------------------------------------------------
# Write path primitives + journal
# ---------------------------------------------------------------------------


def write_temp_file(
    upload_root: Path, upload_id: str, storage_id: str, data: bytes
) -> Path:
    shard = upload_root / storage_id[:2]
    _ensure_safe_dir(upload_root, shard)
    tmp = shard / f"tmp-{upload_id}.part"
    _assert_safe_under(upload_root, tmp)
    flags = (
        os.O_WRONLY
        | os.O_CREAT
        | os.O_EXCL
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    try:
        fd = os.open(tmp, flags, 0o600)
    except OSError:
        raise UploadStorageUnavailableError() from None
    try:
        with os.fdopen(fd, "wb", closefd=True) as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise UploadStorageUnavailableError() from None
    return tmp


def finalize_temp(upload_root: Path, tmp: Path, storage_id: str) -> Path:
    final_path = upload_root / storage_id[:2] / f"{storage_id}.bin"
    _assert_safe_under(upload_root, final_path)
    if _is_reparse(final_path):
        raise UploadStorageUnavailableError()
    try:
        os.replace(tmp, final_path)
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise UploadStorageUnavailableError() from None
    if os.name != "nt":
        try:
            dir_fd = os.open(final_path.parent, os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except OSError:
            pass
    return final_path


def append_journal(
    upload_root: Path,
    command: str,
    storage_id: str,
    *,
    ignore_errors: bool = False,
    suffix: str | None = None,
) -> bool:
    """Append one append-only journal record (fsync'd). Invalid commands,
    invalid storage ids and unknown suffixes are rejected before any byte
    is written (ledger anomaly protection). If the existing file ends with a
    torn partial record, a newline is prepended so the new record starts on
    its own line; the torn line itself is ignored by the reader."""
    if command not in _JOURNAL_COMMANDS:
        raise UploadStorageUnavailableError()
    if suffix is not None and suffix not in _JOURNAL_SUFFIXES:
        raise UploadStorageUnavailableError()
    try:
        parsed_storage = uuid.UUID(storage_id)
    except (ValueError, TypeError):
        raise UploadStorageUnavailableError() from None
    if str(parsed_storage) != storage_id:
        raise UploadStorageUnavailableError()
    state = ensure_state_dirs(upload_root)
    path = state / _JOURNAL_NAME
    _assert_safe_under(upload_root, path)
    flags = (
        os.O_RDWR
        | os.O_CREAT
        | os.O_APPEND
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    suffix_text = f" {suffix}" if suffix is not None else ""
    payload = f"{command} {storage_id}{suffix_text}\n".encode("ascii")
    try:
        fd = os.open(path, flags, 0o600)
    except OSError:
        logger.warning("failed to append upload journal: %s %s", command, storage_id)
        if ignore_errors:
            return False
        raise UploadStorageUnavailableError() from None
    try:
        try:
            st = os.fstat(fd)
            if not stat.S_ISREG(st.st_mode):
                raise UploadStorageUnavailableError()
            if st.st_size > 0:
                os.lseek(fd, -1, os.SEEK_END)
                last = os.read(fd, 1)
                if last not in (b"\n", b""):
                    payload = b"\n" + payload
            os.write(fd, payload)
            os.fsync(fd)
        except UploadStorageUnavailableError:
            logger.warning("failed to append upload journal: %s %s", command, storage_id)
            if ignore_errors:
                return False
            raise
        except OSError:
            logger.warning("failed to append upload journal: %s %s", command, storage_id)
            if ignore_errors:
                return False
            raise UploadStorageUnavailableError() from None
    finally:
        try:
            os.close(fd)
        except OSError:
            pass
    return True


def delete_final(upload_root: Path, storage_id: str) -> bool:
    try:
        parsed = uuid.UUID(storage_id)
    except ValueError:
        return False
    if str(parsed) != storage_id:
        return False
    final_path = upload_root / storage_id[:2] / f"{storage_id}.bin"
    try:
        _assert_safe_under(upload_root, final_path)
        final_path.unlink()
        return True
    except FileNotFoundError:
        return True
    except (OSError, UploadStorageUnavailableError):
        return False


def read_verified_content(
    settings: Settings,
    storage_id: str,
    expected_size: object,
    expected_hash: object,
) -> bytes:
    """R2.3-C4: read into ONE bounded buffer, verify type/size/SHA-256 on
    that same buffer, return that exact buffer (never re-open disk)."""
    upload_root = resolve_upload_root(settings)
    try:
        parsed = uuid.UUID(storage_id)
    except (ValueError, TypeError):
        raise UploadIntegrityFailedError() from None
    if str(parsed) != storage_id or parsed.version != 4:
        raise UploadIntegrityFailedError()
    if not isinstance(expected_size, int) or isinstance(expected_size, bool):
        raise UploadIntegrityFailedError()
    if not isinstance(expected_hash, str) or len(expected_hash) != 64:
        raise UploadIntegrityFailedError()
    if expected_size < 0 or expected_size > MAX_FILE_BYTES_ABSOLUTE:
        raise UploadIntegrityFailedError()
    path = upload_root / storage_id[:2] / f"{storage_id}.bin"
    _assert_safe_under(upload_root, path)
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except FileNotFoundError:
        raise UploadIntegrityFailedError() from None
    except OSError:
        raise UploadStorageUnavailableError() from None
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size != expected_size:
            raise UploadIntegrityFailedError()
        with os.fdopen(fd, "rb", closefd=True) as handle:
            fd = -1
            data = handle.read(expected_size + 1)
    except OSError:
        raise UploadStorageUnavailableError() from None
    finally:
        if fd >= 0:
            try:
                os.close(fd)
            except OSError:
                pass
    if len(data) != expected_size:
        raise UploadIntegrityFailedError()
    if hashlib.sha256(data).hexdigest() != expected_hash:
        raise UploadIntegrityFailedError()
    return data


# ---------------------------------------------------------------------------
# Startup reconciliation (under non-blocking maintenance.lock)
# ---------------------------------------------------------------------------


def storage_transaction_advisory_key(storage_id: str) -> int:
    """Deterministic signed 64-bit PostgreSQL advisory lock key for one
    storage object. The ingestion transaction holds this key as a
    transaction-scoped lock until it ends; reconciliation can only acquire
    it once that transaction has terminated."""
    parsed = uuid.UUID(storage_id)
    return int.from_bytes(parsed.bytes[:8], "big", signed=True)


def _read_journal_states(upload_root: Path) -> dict[str, str]:
    state = upload_root / "state"
    path = state / _JOURNAL_NAME
    _assert_safe_under(upload_root, path)
    states: dict[str, str] = {}
    try:
        handle = open(path, "rb")
    except FileNotFoundError:
        return states
    except OSError:
        raise UploadStorageUnavailableError() from None
    # Stream line-by-line with a hard per-line bound so an append-only
    # journal of any size is parsed with bounded memory and malformed /
    # torn records are skipped deterministically.
    with handle:
        while True:
            try:
                line = handle.readline(_MAX_JOURNAL_LINE_BYTES + 1)
            except OSError:
                raise UploadStorageUnavailableError() from None
            if not line:
                break
            if len(line) > _MAX_JOURNAL_LINE_BYTES:
                logger.warning("upload journal: ignoring overlong record")
                if not line.endswith(b"\n"):
                    while True:
                        try:
                            chunk = handle.readline(_MAX_JOURNAL_LINE_BYTES + 1)
                        except OSError:
                            raise UploadStorageUnavailableError() from None
                        if not chunk or chunk.endswith(b"\n"):
                            break
                continue
            if not line.endswith(b"\n"):
                logger.warning("upload journal: ignoring torn trailing record")
                continue
            try:
                text = line.decode("ascii")
            except UnicodeDecodeError:
                logger.warning("upload journal: ignoring non-ascii record")
                continue
            tokens = text.strip().split()
            if len(tokens) not in (2, 3):
                logger.warning("upload journal: ignoring malformed record")
                continue
            command, storage_id = tokens[0], tokens[1]
            if command not in _JOURNAL_COMMANDS:
                logger.warning("upload journal: ignoring unknown command")
                continue
            if len(tokens) == 3 and tokens[2] not in _JOURNAL_SUFFIXES:
                logger.warning("upload journal: ignoring unknown suffix")
                continue
            try:
                parsed = uuid.UUID(storage_id)
            except ValueError:
                logger.warning("upload journal: ignoring malformed storage id")
                continue
            if str(parsed) != storage_id:
                logger.warning("upload journal: ignoring non-canonical storage id")
                continue
            states[storage_id] = command
    return states


def _active_reservation_storage_ids(upload_root: Path) -> tuple[set[str], bool]:
    """Return (storage_ids with a live reservation lock, unreadable_flag).
    Any held reservation whose upload_id or storage_id metadata cannot be
    validated makes the caller fail closed (never delete while unsure)."""
    active: set[str] = set()
    unreadable = False
    for lock_path in _iter_reservations(upload_root):
        try:
            parsed_upload_posix = uuid.UUID(lock_path.stem)
        except ValueError:
            parsed_upload_posix = None
        if parsed_upload_posix is None or str(parsed_upload_posix) != lock_path.stem:
            logger.warning(
                "upload reconciliation: invalid reservation file name %s",
                lock_path.name,
            )
            unreadable = True
        lock = OSFileLock(lock_path)
        if lock.acquire(blocking=False):
            lock.release()
            continue
        try:
            # Byte 0 is the OS lock range; start reading at byte 1 so the
            # active holder's byte-range lock does not block this metadata read.
            with open(lock_path, "rb") as handle:
                handle.seek(1)
                content = handle.read(127).decode("ascii").strip()
        except (OSError, UnicodeDecodeError):
            logger.warning(
                "upload reconciliation: unreadable active reservation %s",
                lock_path.name,
            )
            unreadable = True
            continue
        try:
            parsed_storage = uuid.UUID(content)
        except ValueError:
            parsed_storage = None
        if parsed_storage is None or str(parsed_storage) != content:
            logger.warning(
                "upload reconciliation: invalid active reservation id %s",
                lock_path.name,
            )
            unreadable = True
            continue
        active.add(content)
    return active, unreadable


def _cleanup_tmp_files(upload_root: Path) -> None:
    state = upload_root / "state"
    res_dir = state / "reservations"
    for entry in sorted(upload_root.iterdir(), key=lambda p: p.name):
        if entry.name == "state" or _is_reparse(entry) or not entry.is_dir():
            continue
        if len(entry.name) != 2 or not all(c in _HEX for c in entry.name):
            continue
        try:
            children = list(entry.iterdir())
        except OSError:
            continue
        for child in children:
            if _is_reparse(child):
                raise UploadStorageUnavailableError()
            name = child.name
            if not (name.startswith("tmp-") and name.endswith(".part")):
                continue
            upload_id = name[4:-5]
            try:
                parsed = uuid.UUID(upload_id)
            except ValueError:
                continue
            if str(parsed) != upload_id:
                continue
            reservation = res_dir / f"{upload_id}.lock"
            if _is_reparse(reservation):
                raise UploadStorageUnavailableError()
            active = False
            if reservation.exists():
                lock = OSFileLock(reservation)
                if lock.acquire(blocking=False):
                    lock.release()
                else:
                    active = True
            if active:
                continue
            try:
                child.unlink()
            except OSError:
                logger.warning("failed to clean temp upload file %s", name)


def _reconcile_candidate(
    engine: Engine, upload_root: Path, storage_id: str
) -> str | None:
    """Reconcile one journal candidate under the transaction-termination proof.

    PostgreSQL transaction-scoped advisory locks are released only when the
    holding transaction ends (COMMIT, ROLLBACK, or backend termination).
    Acquiring the key non-blockingly therefore proves that any ingestion
    transaction for this storage_id has terminated; only then may the
    referenced-row lookup be trusted and the final file deleted. If the lock
    cannot be acquired the original transaction is still alive/in doubt:
    the candidate is skipped without any deletion or journal write, and a
    later reconciliation decides. The lock is held until this transaction
    ends, so the row check + deletion decision are isolated from any late
    commit.

    Returns the action taken, or None when skipped for an active transaction.
    Raises SQLAlchemyError when the database is unreachable.
    """
    key = storage_transaction_advisory_key(storage_id)
    with Session(engine) as session:
        with session.begin():
            proven = session.execute(
                text("SELECT pg_try_advisory_xact_lock(:key)"), {"key": key}
            ).scalar_one()
            if not proven:
                logger.warning(
                    "upload reconciliation deferred: transaction for %s not yet terminated",
                    storage_id,
                )
                return None
            row = session.execute(
                text(
                    "SELECT 1 FROM engineering_evidence "
                    "WHERE locator_json->>'storage_id' = :sid LIMIT 1"
                ),
                {"sid": storage_id},
            ).first()
            if row is not None:
                append_journal(
                    upload_root,
                    "committed",
                    storage_id,
                    suffix="recovered",
                    ignore_errors=True,
                )
                return "committed_recovered"
            if delete_final(upload_root, storage_id):
                append_journal(upload_root, "reconciled", storage_id, ignore_errors=True)
                return "reconciled"
            append_journal(upload_root, "orphan_retry", storage_id, ignore_errors=True)
            return "orphan_retry"


def _reconcile_journal(engine: Engine, upload_root: Path) -> None:
    states = _read_journal_states(upload_root)
    candidates = {
        sid: state
        for sid, state in states.items()
        if state in ("pending", "commit_uncertain", "orphan", "orphan_retry")
    }
    if not candidates:
        return
    active, unreadable_active = _active_reservation_storage_ids(upload_root)
    if unreadable_active:
        logger.warning(
            "upload reconciliation skipped: active reservation metadata unreadable; fail-closed"
        )
        return
    db_reachable = True
    for storage_id in sorted(candidates):
        if storage_id in active:
            continue
        if not db_reachable:
            continue
        try:
            _reconcile_candidate(engine, upload_root, storage_id)
        except SQLAlchemyError:
            logger.warning("upload reconciliation: database unreachable; fail-closed")
            db_reachable = False
            continue


def reconcile_uploads(engine: Engine, settings: Settings) -> None:
    """Startup reconciliation; never raises to the application startup."""
    try:
        upload_root = resolve_upload_root(settings)
        state = ensure_state_dirs(upload_root)
        maintenance_path = state / "maintenance.lock"
        _assert_safe_under(upload_root, maintenance_path)
        maintenance = OSFileLock(maintenance_path)
        if not maintenance.acquire(blocking=False):
            logger.info("upload reconciliation skipped: another process holds maintenance lock")
            return
        try:
            quota_path = state / "quota.lock"
            _assert_safe_under(upload_root, quota_path)
            quota = OSFileLock(quota_path)
            if not quota.acquire(blocking=True):
                logger.warning("upload reconciliation skipped: quota lock unavailable")
                return
            try:
                committed, _reserved = _derive_usage_locked(
                    upload_root, settings.p2_upload_max_file_bytes
                )
                _write_usage_best_effort(state, committed)
            finally:
                quota.release()
            _cleanup_tmp_files(upload_root)
            _reconcile_journal(engine, upload_root)
        finally:
            maintenance.release()
    except Exception:
        logger.exception("upload reconciliation failed; application startup continues")
