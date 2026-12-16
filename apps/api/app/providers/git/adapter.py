"""Controlled read-only Git adapter (P2-T2; design §4.2, ADR-P2-002/004).

Security invariants (fail-closed on ANY doubt):
- argument-array execution, shell=False, fixed executable resolved ONCE per
  configured value for the process lifetime (lru_cache);
- command allowlist: ONLY read-only plumbing (cat-file, ls-tree, rev-parse,
  for-each-ref). No write command, no checkout, no submodule, no lfs, no
  fetch/push, no config writes, no hook-triggering porcelain;
- controlled environment built from a strict ALLOWLIST (R2.1-A): only minimal
  OS essentials pass through; every inherited GIT_*, HOME, USERPROFILE,
  XDG_CONFIG_HOME, PATH, etc. is dropped, so the repository/object store git
  actually reads cannot be redirected by the ambient environment; system/global
  git config isolated to os.devnull, terminal prompt disabled, optional locks
  disabled, replace objects disabled, protocol allow=never, pager disabled,
  locale pinned to C for deterministic diagnostics;
- command-line -c overrides neutralize repo-config execution surfaces
  (hooksPath, fsmonitor, external diff, attributesFile, sshCommand, pager);
  plumbing commands never invoke filters/textconv/hooks by design;
- STREAMING byte caps: stdout AND stderr are read incrementally with hard
  caps; exceeding either cap immediately kills the process TREE; timeout
  kills the tree as well. R2.1-B containment: Windows children are created
  suspended and assigned to a kill-on-close Job Object BEFORE resuming, so
  every descendant dies on termination even after the parent exits; POSIX
  uses its own session + killpg. A parent exit while descendants still hold
  the output pipes is detected and treated as a timeout (never a partial
  success);
- R2.2-A failure semantics: POSIX process-group kill failures (PermissionError)
  are NEVER treated as clean containment — at least one group member survived;
  the guard reports containment unconfirmed and the caller fails closed with
  git_unavailable (no partial output). stdout/stderr reader thread exceptions
  are recorded and propagated deterministically (kill tree + git_unavailable),
  never swallowed as EOF. A successful return requires BOTH reader threads to
  have completed cleanly, returncode == 0 and zero kill/limit/reader events;
  outputs missing either stream are never returned;
- full boundary proof BEFORE any object read: repository path, gitdir,
  common-dir, config include chain, object store directory, every reparse
  point inside the object store, and the recursive objects/info/alternates
  chain must all be provably INSIDE the fixed workspace root;
- full-SHA gates on commit/tree/blob identifiers; object-type checks;
  commit identity field length limits aligned with the Schema contract;
- repository content (messages, paths, config) is untrusted DATA only.

No repository code is ever executed. No refs/index/working tree/object
database modification is possible through this adapter.
"""

import base64
import ctypes
import os
import re
import shutil
import signal
import subprocess
import threading
from collections.abc import Iterator
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import IO, Any, Final

from app.domain.project.validators import is_path_within

# Read-only plumbing allowlist (design §4.2). Anything else is rejected
# BEFORE a process is spawned.
ALLOWED_COMMANDS: Final[frozenset[str]] = frozenset(
    {"cat-file", "ls-tree", "rev-parse", "for-each-ref"}
)

# BR-P2-005: fixed 10 MiB single-file content inspection limit (PO frozen).
MAX_FILE_CONTENT_BYTES: Final = 10 * 1024 * 1024

# Commit identity length limits — aligned with Schema R2 git_snapshots
# columns (author/committer name 500, email 320, encoding 50, tz 6).
MAX_GIT_NAME_LENGTH: Final = 500
MAX_GIT_EMAIL_LENGTH: Final = 320
MAX_ENCODING_LENGTH: Final = 50
MAX_TZ_LENGTH: Final = 6

# Boundary-proof recursion/scan caps (fail-closed when exceeded).
MAX_ALTERNATES_DEPTH: Final = 8
MAX_INCLUDE_DEPTH: Final = 8
MAX_OBJECT_STORE_SCAN_ENTRIES: Final = 100_000

_FULL_SHA: Final = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
_AUTHOR_LINE: Final = re.compile(
    r"^(author|committer) (?P<name>.*) <(?P<email>.*)> (?P<ts>-?\d+) (?P<tz>[+-]\d{4})$"
)
_INCLUDE_PATH: Final = re.compile(r"path\s*=\s*(.+)$", re.IGNORECASE)

# Stable error codes (HTTP mapping frozen in the API contract; messages
# never carry local absolute paths or repository content).
GIT_UNAVAILABLE: Final = "git_unavailable"
REPOSITORY_NOT_GIT: Final = "repository_not_git"
GITDIR_OUTSIDE_WORKSPACE: Final = "gitdir_outside_workspace"
BOUNDARY_UNVERIFIABLE: Final = "boundary_unverifiable"
OBJECT_STORE_OUTSIDE_WORKSPACE: Final = "object_store_outside_workspace"
CONFIG_INCLUDE_OUTSIDE_WORKSPACE: Final = "config_include_outside_workspace"
COMMIT_INVALID: Final = "commit_invalid"
COMMIT_NOT_FOUND: Final = "commit_not_found"
OBJECT_CORRUPT: Final = "object_corrupt"
OBJECT_SHA_INVALID: Final = "object_sha_invalid"
OBJECT_TYPE_INVALID: Final = "object_type_invalid"
METADATA_TOO_LONG: Final = "metadata_too_long"
GIT_TIMEOUT: Final = "git_timeout"
OUTPUT_LIMIT_EXCEEDED: Final = "output_limit_exceeded"
STDERR_LIMIT_EXCEEDED: Final = "stderr_limit_exceeded"
OBJECT_LIMIT_EXCEEDED: Final = "object_limit_exceeded"
FILE_TOO_LARGE: Final = "file_too_large"
GIT_COMMAND_FAILED: Final = "git_command_failed"


class GitAdapterError(RuntimeError):
    """Deterministic adapter failure with a stable code (fail-closed)."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class CommitMetadata:
    """Parsed commit object metadata (untrusted content, data only)."""

    commit_sha: str
    tree_sha: str
    parent_shas: tuple[str, ...]
    author_name: str
    author_email: str
    author_timestamp: int
    author_tz: str
    committer_name: str
    committer_email: str
    committer_timestamp: int
    committer_tz: str
    message_display: str
    message_raw_b64: str
    encoding: str | None
    # Raw commit object byte length (cat-file commit output), used by the
    # snapshot metadata_bytes formula (Schema R2.2 §2.1).
    raw_object_size: int


@dataclass(frozen=True)
class TreeEntry:
    """One recursive tree entry (with -t: directory nodes included);
    raw path bytes preserved reversibly."""

    path_raw_b64: str
    path_display: str
    mode: str
    object_type: str
    object_sha: str
    size_bytes: int | None
    is_symlink: bool
    is_submodule: bool


# R2.1-A: environment ALLOWLIST. Nothing is inherited except minimal OS
# essentials; every GIT_* / HOME / USERPROFILE / XDG_* / PATH influence is
# dropped, then the controlled GIT_* isolation values are set explicitly.
_ENV_PASSTHROUGH_NT: Final[tuple[str, ...]] = ("SYSTEMROOT", "WINDIR", "TEMP", "TMP")
_ENV_PASSTHROUGH_POSIX: Final[tuple[str, ...]] = ()

_CONTROLLED_GIT_ENV: Final[dict[str, str]] = {
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_CONFIG_SYSTEM": os.devnull,
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_TERMINAL_PROMPT": "0",
    "GIT_OPTIONAL_LOCKS": "0",
    "GIT_ATTR_NOSYSTEM": "1",
    "GIT_NO_REPLACE_OBJECTS": "1",
    "GIT_PAGER": "cat",
    "GIT_ALLOW_PROTOCOL": "",
    "GIT_FLUSH": "1",
}


def _controlled_env() -> dict[str, str]:
    """Allowlist-built environment: ambient GIT_*/config-location variables
    can never redirect the repository, object store or config git reads."""
    passthrough = _ENV_PASSTHROUGH_NT if os.name == "nt" else _ENV_PASSTHROUGH_POSIX
    env = {key: os.environ[key] for key in passthrough if key in os.environ}
    env.update(_CONTROLLED_GIT_ENV)
    env.update({"LC_ALL": "C", "LANG": "C", "TERM": "dumb", "TZ": "UTC"})
    return env


def _hardening_args() -> list[str]:
    """Command-line -c overrides beat repo config for execution surfaces."""
    return [
        "--no-pager",
        "-c",
        f"core.hooksPath={os.devnull}",
        "-c",
        "core.fsmonitor=false",
        "-c",
        "diff.external=",
        "-c",
        "core.pager=cat",
        "-c",
        f"core.attributesFile={os.devnull}",
        "-c",
        "core.sshCommand=",
        "-c",
        "protocol.allow=never",
    ]


@lru_cache(maxsize=16)
def _resolve_executable(candidate: str | None) -> str:
    """Resolve and FIX the git executable once per configured value for the
    process lifetime (architecture review §2.4: no per-request resolution)."""
    which = candidate if candidate else shutil.which("git")
    if which is None:
        raise GitAdapterError(GIT_UNAVAILABLE, "git executable not found")
    try:
        resolved = Path(which).resolve()
    except (OSError, RuntimeError, ValueError):
        raise GitAdapterError(GIT_UNAVAILABLE, "git executable unresolvable") from None
    if not resolved.is_file():
        raise GitAdapterError(GIT_UNAVAILABLE, "git executable not a file")
    return str(resolved)


# --- R2.1-B: Windows Job Object containment (kill-on-close) ----------------
# taskkill /T enumerates by parent PID and MISSES descendants whose parent
# already exited. A Job Object with JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE owns
# every descendant for its lifetime: TerminateJobObject/CloseHandle kills the
# whole tree regardless of parent exit. The child is created SUSPENDED and
# assigned BEFORE resuming, so no descendant can escape the job.

_JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE: Final = 0x2000
_JOB_OBJECT_EXTENDED_LIMIT_INFORMATION: Final = 9


class _IoCounters(ctypes.Structure):
    _fields_ = [
        ("ReadOperationCount", ctypes.c_uint64),
        ("WriteOperationCount", ctypes.c_uint64),
        ("OtherOperationCount", ctypes.c_uint64),
        ("ReadTransferCount", ctypes.c_uint64),
        ("WriteTransferCount", ctypes.c_uint64),
        ("OtherTransferCount", ctypes.c_uint64),
    ]


class _JobObjectBasicLimitInformation(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", ctypes.c_int64),
        ("PerJobUserTimeLimit", ctypes.c_int64),
        ("LimitFlags", ctypes.c_uint32),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", ctypes.c_uint32),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", ctypes.c_uint32),
        ("SchedulingClass", ctypes.c_uint32),
    ]


class _JobObjectExtendedLimitInformation(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", _JobObjectBasicLimitInformation),
        ("IoInfo", _IoCounters),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


def _kernel32() -> Any:
    return ctypes.windll.kernel32


def _job_create() -> int | None:
    k = _kernel32()
    k.CreateJobObjectW.restype = ctypes.c_void_p
    k.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
    job = k.CreateJobObjectW(None, None)
    if not job:
        return None
    info = _JobObjectExtendedLimitInformation()
    info.BasicLimitInformation.LimitFlags = _JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    k.SetInformationJobObject.restype = ctypes.c_int
    k.SetInformationJobObject.argtypes = [
        ctypes.c_void_p,
        ctypes.c_int,
        ctypes.c_void_p,
        ctypes.c_uint32,
    ]
    if not k.SetInformationJobObject(
        job, _JOB_OBJECT_EXTENDED_LIMIT_INFORMATION, ctypes.byref(info), ctypes.sizeof(info)
    ):
        k.CloseHandle.restype = ctypes.c_int
        k.CloseHandle.argtypes = [ctypes.c_void_p]
        k.CloseHandle(job)
        return None
    return int(job)


def _job_assign(job: int, process_handle: int) -> bool:
    k = _kernel32()
    k.AssignProcessToJobObject.restype = ctypes.c_int
    k.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    return bool(k.AssignProcessToJobObject(job, process_handle))


def _process_resume(process_handle: int) -> bool:
    # CPython's Popen closes the main-thread handle, so resume the whole
    # (suspended, single-threaded) process via ntdll instead of ResumeThread.
    nt = ctypes.WinDLL("ntdll")
    nt.NtResumeProcess.restype = ctypes.c_long
    nt.NtResumeProcess.argtypes = [ctypes.c_void_p]
    return int(nt.NtResumeProcess(process_handle)) >= 0


def _job_terminate(job: int) -> bool:
    """Terminate every process in the job. Returns False on ANY failure
    (WinAPI returning 0 or a ctypes/OS exception) — never assumes success."""
    try:
        k = _kernel32()
        k.TerminateJobObject.restype = ctypes.c_int
        k.TerminateJobObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        return bool(k.TerminateJobObject(job, 1))
    except Exception:
        return False


def _job_close(job: int) -> None:
    """Close the job handle; a closing failure must never mask the real
    error raised in the finally block (handle flush still fails closed)."""
    try:
        k = _kernel32()
        k.CloseHandle.restype = ctypes.c_int
        k.CloseHandle.argtypes = [ctypes.c_void_p]
        k.CloseHandle(job)
    except Exception:
        pass


def _safe_kill_direct(proc: "subprocess.Popen[bytes]") -> None:
    """Best-effort direct kill of the leader. ANY exception is swallowed:
    the caller already treats the tree as UNCONTAINED (fails closed)."""
    try:
        proc.kill()
    except Exception:
        pass


def _kill_posix_group(proc: "subprocess.Popen[bytes]") -> bool:
    """Kill the child's own process group (start_new_session => pgid == pid).

    Returns True iff containment is CONFIRMED: the whole group was signaled
    or no longer exists (ProcessLookupError). PermissionError means at least
    one group member could not be signaled: best-effort direct kill of the
    leader only, and containment is reported as NOT confirmed (R2.2-A). The
    caller fails closed; the tree is never assumed dead.
    """
    killpg = getattr(os, "killpg", None)
    if killpg is None:
        _safe_kill_direct(proc)
        return False
    try:
        killpg(proc.pid, getattr(signal, "SIGKILL", 9))
        return True
    except ProcessLookupError:
        return True
    except Exception:
        # PermissionError or any other killpg failure: the group is NOT
        # confirmed dead; best-effort direct kill only, fail closed.
        _safe_kill_direct(proc)
        return False


class _ProcessTreeGuard:
    """Owns the child process TREE; kill() reaches every descendant.

    Windows: kill-on-close Job Object (fail-closed if unavailable). POSIX:
    the child starts its own session, killpg reaches the group. close() is
    the kill-on-close backstop and must run in finally.
    """

    def __init__(self) -> None:
        self._job: int | None = None
        if os.name == "nt":
            try:
                self._job = _job_create()
            except Exception:
                self._job = None
            if self._job is None:
                raise GitAdapterError(GIT_UNAVAILABLE, "process containment unavailable")

    def adopt(self, proc: "subprocess.Popen[bytes]") -> None:
        """Assign the suspended child to the job, then resume it. Any WinAPI
        failure OR exception (ctypes/OS) fails closed as git_unavailable."""
        if self._job is None:
            return
        handle = getattr(proc, "_handle", None)
        assigned = False
        resumed = False
        if handle is not None:
            try:
                assigned = _job_assign(self._job, int(handle))
                resumed = assigned and _process_resume(int(handle))
            except Exception:
                assigned = False
                resumed = False
        if not (assigned and resumed):
            _safe_kill_direct(proc)
            self.close()
            raise GitAdapterError(GIT_UNAVAILABLE, "process containment failed")

    def kill(self, proc: "subprocess.Popen[bytes]") -> bool:
        """Terminate the whole process tree.

        Returns True iff containment is CONFIRMED (Windows: job termination
        issued and leader reaped; POSIX: group signaled or already gone AND
        leader reaped). PermissionError on the POSIX group kill is NOT
        collapsed into a clean result (R2.2-A).
        """
        if self._job is not None:
            try:
                contained = _job_terminate(self._job)
            except Exception:
                contained = False
        else:
            try:
                contained = _kill_posix_group(proc)
            except Exception:
                contained = False
        if not contained:
            _safe_kill_direct(proc)
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            _safe_kill_direct(proc)
            try:
                proc.wait(timeout=5)
            except Exception:
                contained = False
        except Exception:
            contained = False
        return contained

    def close(self) -> None:
        if self._job is not None:
            _job_close(self._job)
            self._job = None


def _is_reparse(path: Path) -> bool:
    """Symlink OR Windows junction (islink alone misses junctions)."""
    return os.path.islink(path) or os.path.isjunction(path)


def _records(data: bytes) -> Iterator[bytes]:
    """Incremental NUL-delimited record scan — no full intermediate list."""
    start = 0
    while start < len(data):
        idx = data.find(b"\0", start)
        if idx == -1:
            yield data[start:]
            return
        yield data[start:idx]
        start = idx + 1


class GitReadAdapter:
    """Fixed-executable, allowlisted, streaming-bounded read-only Git."""

    def __init__(
        self,
        *,
        executable: str | None = None,
        timeout_seconds: float = 10.0,
        max_output_bytes: int = 16 * 1024 * 1024,
        max_stderr_bytes: int = 1024 * 1024,
        max_tree_entries: int = 50_000,
    ) -> None:
        self._executable = _resolve_executable(executable)
        self._timeout = timeout_seconds
        self._max_output = max_output_bytes
        self._max_stderr = max_stderr_bytes
        self._max_tree_entries = max_tree_entries

    # -- process control (streaming hard caps) ------------------------------

    def _run(self, repo: Path, args: list[str]) -> bytes:
        if not args or args[0] not in ALLOWED_COMMANDS:
            raise GitAdapterError(GIT_COMMAND_FAILED, "command not in read-only allowlist")
        argv = [self._executable, *_hardening_args(), *args]
        extra: dict[str, Any] = {}
        if os.name == "nt":
            # Suspended start: the child cannot spawn descendants before it
            # is assigned to the kill-on-close job (R2.1-B).
            extra["creationflags"] = getattr(subprocess, "CREATE_SUSPENDED", 0x00000004)
        else:
            extra["start_new_session"] = True
        guard = _ProcessTreeGuard()
        try:
            try:
                proc = subprocess.Popen(
                    argv,
                    cwd=str(repo),
                    env=_controlled_env(),
                    shell=False,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    **extra,
                )
            except OSError:
                raise GitAdapterError(GIT_UNAVAILABLE, "git process could not start") from None
            guard.adopt(proc)
            assert proc.stdout is not None and proc.stderr is not None
            outputs: dict[str, bytes] = {}
            exceeded: dict[str, bool] = {}
            reader_errors: dict[str, Exception] = {}
            kill_lock = threading.Lock()
            kill_state = {"issued": False, "contained": True}

            def _kill_tree() -> bool:
                """Idempotent: the process tree is signaled at most once. The
                flag relies on proc.wait() having returned (leader reaped) so a
                re-signal cannot hit a recycled pid (R2.2-A)."""
                with kill_lock:
                    if not kill_state["issued"]:
                        kill_state["issued"] = True
                        kill_state["contained"] = guard.kill(proc)
                    return bool(kill_state["contained"])

            def _reader(stream: IO[bytes], cap: int, kind: str) -> None:
                buf = bytearray()
                try:
                    while True:
                        chunk = stream.read(65536)
                        if not chunk:
                            break
                        if len(buf) + len(chunk) > cap:
                            # HARD cap reached mid-stream: stop reading, kill tree.
                            exceeded[kind] = True
                            _kill_tree()
                            return
                        buf.extend(chunk)
                except Exception as exc:  # R2.2-A: never swallow as EOF/partial
                    reader_errors[kind] = exc
                    _kill_tree()
                    return
                outputs[kind] = bytes(buf)

            t_out = threading.Thread(
                target=_reader, args=(proc.stdout, self._max_output, "stdout"), daemon=True
            )
            t_err = threading.Thread(
                target=_reader, args=(proc.stderr, self._max_stderr, "stderr"), daemon=True
            )
            t_out.start()
            t_err.start()

            def _join_readers() -> bool:
                t_out.join(5)
                t_err.join(5)
                return not (t_out.is_alive() or t_err.is_alive())

            try:
                proc.wait(timeout=self._timeout)
            except subprocess.TimeoutExpired:
                contained = _kill_tree()
                readers_done = _join_readers()
                if not contained or not readers_done:
                    raise GitAdapterError(
                        GIT_UNAVAILABLE, "git process tree could not be terminated"
                    ) from None
                raise GitAdapterError(GIT_TIMEOUT, "git command exceeded time limit") from None
            if not _join_readers():
                # Parent exited but descendants still hold the output pipes:
                # never return partial output as success — kill the tree.
                contained = _kill_tree()
                readers_done = _join_readers()
                if not contained or not readers_done:
                    raise GitAdapterError(
                        GIT_UNAVAILABLE, "git process tree could not be terminated"
                    ) from None
                raise GitAdapterError(GIT_TIMEOUT, "git descendants retained output pipes")
            if kill_state["issued"] and not kill_state["contained"]:
                raise GitAdapterError(GIT_UNAVAILABLE, "git process tree could not be terminated")
            if reader_errors:
                raise GitAdapterError(GIT_UNAVAILABLE, "git output stream failed")
            if exceeded.get("stdout"):
                raise GitAdapterError(OUTPUT_LIMIT_EXCEEDED, "git stdout exceeded byte limit")
            if exceeded.get("stderr"):
                raise GitAdapterError(STDERR_LIMIT_EXCEEDED, "git stderr exceeded byte limit")
            if proc.returncode != 0:
                self._classify_failure(outputs.get("stderr", b""))
            if set(outputs) != {"stdout", "stderr"}:
                raise GitAdapterError(GIT_UNAVAILABLE, "git output stream incomplete")
            return outputs["stdout"]
        finally:
            guard.close()

    @staticmethod
    def _classify_failure(stderr: bytes) -> None:
        text = stderr.decode("utf-8", errors="replace").lower()
        if (
            "not a valid object name" in text
            or "unknown revision" in text
            or "could not get object info" in text
        ):
            raise GitAdapterError(COMMIT_NOT_FOUND, "commit object not found")
        if "corrupt" in text or "hash mismatch" in text or "bad file" in text:
            raise GitAdapterError(OBJECT_CORRUPT, "git object integrity failure")
        if "not a git repository" in text:
            raise GitAdapterError(REPOSITORY_NOT_GIT, "not a git repository")
        raise GitAdapterError(GIT_COMMAND_FAILED, "git command failed")

    # -- boundary proof -----------------------------------------------------

    def verify_repository_layout(self, repo: Path, root: Path) -> Path:
        """Prove repository, gitdir/common-dir, config include chain and the
        FULL object store (links + recursive alternates) sit inside root.
        Runs BEFORE any Git object read; anything unverifiable fails closed.
        """
        try:
            repo_resolved = repo.resolve()
        except (OSError, RuntimeError, ValueError):
            raise GitAdapterError(BOUNDARY_UNVERIFIABLE, "repository path unresolvable") from None
        if not is_path_within(repo_resolved, root):
            raise GitAdapterError(GITDIR_OUTSIDE_WORKSPACE, "repository outside workspace")
        dotgit = repo_resolved / ".git"
        common: Path | None = None
        if dotgit.is_dir():
            gitdir = dotgit.resolve()
        elif dotgit.is_file():
            try:
                text = dotgit.read_text(encoding="utf-8")
            except (OSError, UnicodeError):
                raise GitAdapterError(BOUNDARY_UNVERIFIABLE, "gitdir pointer unreadable") from None
            if not text.startswith("gitdir: "):
                raise GitAdapterError(BOUNDARY_UNVERIFIABLE, "gitdir pointer malformed")
            raw = text[len("gitdir: ") :].strip()
            if not raw:
                raise GitAdapterError(BOUNDARY_UNVERIFIABLE, "gitdir pointer empty")
            pointer = Path(raw)
            gitdir = (pointer if pointer.is_absolute() else repo_resolved / pointer).resolve()
            commondir_file = gitdir / "commondir"
            if commondir_file.is_file():
                try:
                    common_raw = commondir_file.read_text(encoding="utf-8").strip()
                except (OSError, UnicodeError):
                    raise GitAdapterError(
                        BOUNDARY_UNVERIFIABLE, "commondir pointer unreadable"
                    ) from None
                if not common_raw:
                    raise GitAdapterError(BOUNDARY_UNVERIFIABLE, "commondir pointer empty")
                common_pointer = Path(common_raw)
                common = (
                    common_pointer if common_pointer.is_absolute() else gitdir / common_pointer
                ).resolve()
        else:
            raise GitAdapterError(REPOSITORY_NOT_GIT, "no .git entry")
        if not is_path_within(gitdir, root):
            raise GitAdapterError(GITDIR_OUTSIDE_WORKSPACE, "gitdir outside workspace")
        if common is not None and not is_path_within(common, root):
            raise GitAdapterError(GITDIR_OUTSIDE_WORKSPACE, "common-dir outside workspace")
        head_holder = common if common is not None else gitdir
        if not (head_holder / "HEAD").is_file():
            raise GitAdapterError(REPOSITORY_NOT_GIT, "git layout missing HEAD")
        # Config read boundary: include chains must stay inside root.
        include_visited: set[Path] = set()
        self._verify_config_includes(gitdir / "config", root, 0, include_visited)
        if common is not None and common != gitdir:
            self._verify_config_includes(common / "config", root, 0, include_visited)
        # Object store boundary: physical tree, no reparse points, alternates
        # recursively proven. Worktrees keep objects in the common dir.
        stores: list[Path] = []
        if os.path.lexists(gitdir / "objects"):
            stores.append(gitdir / "objects")
        if common is not None and common != gitdir and os.path.lexists(common / "objects"):
            stores.append(common / "objects")
        if not stores:
            raise GitAdapterError(REPOSITORY_NOT_GIT, "git layout missing object store")
        store_visited: set[Path] = set()
        for store in stores:
            self._verify_object_store(store, root, 0, store_visited)
        return gitdir

    def _verify_config_includes(
        self, config_path: Path, root: Path, depth: int, visited: set[Path]
    ) -> None:
        """Fail-closed proof that git's config READS stay inside root.

        git always reads $GIT_DIR/config; include.path is honored by git
        itself, so the chain is verified here BEFORE any command runs.
        includeIf.* conditions cannot be statically proven -> rejected.
        """
        if not os.path.lexists(config_path):
            return
        try:
            resolved = config_path.resolve()
        except (OSError, RuntimeError, ValueError):
            raise GitAdapterError(BOUNDARY_UNVERIFIABLE, "config path unresolvable") from None
        if not is_path_within(resolved, root):
            raise GitAdapterError(
                CONFIG_INCLUDE_OUTSIDE_WORKSPACE, "config file outside workspace"
            )
        if resolved in visited:
            return
        visited.add(resolved)
        if depth > MAX_INCLUDE_DEPTH:
            raise GitAdapterError(BOUNDARY_UNVERIFIABLE, "config include chain too deep")
        if not config_path.is_file():
            raise GitAdapterError(BOUNDARY_UNVERIFIABLE, "config entry not a file")
        try:
            text = config_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            raise GitAdapterError(BOUNDARY_UNVERIFIABLE, "config unreadable") from None
        section = ""
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if line.startswith("["):
                section = line.lower()
                if section.startswith("[includeif"):
                    raise GitAdapterError(
                        BOUNDARY_UNVERIFIABLE, "conditional config include unverifiable"
                    )
                continue
            if section.startswith("[include]"):
                match = _INCLUDE_PATH.match(line)
                if match is None:
                    continue
                value = match.group(1).strip().strip('"')
                if not value or "://" in value:
                    raise GitAdapterError(BOUNDARY_UNVERIFIABLE, "config include unverifiable")
                pointer = Path(value)
                target = (
                    pointer if pointer.is_absolute() else config_path.parent / pointer
                ).resolve()
                if not is_path_within(target, root):
                    raise GitAdapterError(
                        CONFIG_INCLUDE_OUTSIDE_WORKSPACE, "config include outside workspace"
                    )
                if not target.is_file():
                    raise GitAdapterError(BOUNDARY_UNVERIFIABLE, "config include missing")
                self._verify_config_includes(target, root, depth + 1, visited)

    def _verify_object_store(
        self, objects_dir: Path, root: Path, depth: int, visited: set[Path]
    ) -> None:
        """The object store must be a plain physical tree inside root.

        - the objects directory itself may not be a symlink/junction;
        - NO reparse point anywhere inside (pack/info/fanout) is accepted —
          outside targets are object_store_outside_workspace, inside links
          are boundary_unverifiable (fail-closed superset);
        - objects/info/alternates entries are resolved (relative to the
          containing objects dir), must be inside root, and are verified
          RECURSIVELY (depth cap + cycle guard); URLs/quoted/unreadable
          references are rejected.
        """
        if _is_reparse(objects_dir):
            try:
                resolved = objects_dir.resolve()
            except (OSError, RuntimeError, ValueError):
                raise GitAdapterError(BOUNDARY_UNVERIFIABLE, "object store unresolvable") from None
            if not is_path_within(resolved, root):
                raise GitAdapterError(
                    OBJECT_STORE_OUTSIDE_WORKSPACE, "object store outside workspace"
                )
            raise GitAdapterError(BOUNDARY_UNVERIFIABLE, "object store is a link")
        if not objects_dir.is_dir():
            raise GitAdapterError(REPOSITORY_NOT_GIT, "object store missing")
        resolved_dir = objects_dir.resolve()
        if not is_path_within(resolved_dir, root):
            raise GitAdapterError(OBJECT_STORE_OUTSIDE_WORKSPACE, "object store outside workspace")
        if resolved_dir in visited:
            return
        visited.add(resolved_dir)
        if depth > MAX_ALTERNATES_DEPTH:
            raise GitAdapterError(BOUNDARY_UNVERIFIABLE, "alternates chain too deep")
        scanned = 0
        for dirpath, dirnames, filenames in os.walk(objects_dir, followlinks=False):
            for name in [*dirnames, *filenames]:
                scanned += 1
                if scanned > MAX_OBJECT_STORE_SCAN_ENTRIES:
                    raise GitAdapterError(BOUNDARY_UNVERIFIABLE, "object store scan limit")
                entry = Path(dirpath) / name
                if _is_reparse(entry):
                    try:
                        target = entry.resolve()
                    except (OSError, RuntimeError, ValueError):
                        raise GitAdapterError(
                            BOUNDARY_UNVERIFIABLE, "object store link unresolvable"
                        ) from None
                    if not is_path_within(target, root):
                        raise GitAdapterError(
                            OBJECT_STORE_OUTSIDE_WORKSPACE, "object store link outside workspace"
                        )
                    raise GitAdapterError(BOUNDARY_UNVERIFIABLE, "object store contains a link")
        alternates = objects_dir / "info" / "alternates"
        if os.path.lexists(alternates):
            if _is_reparse(alternates) or not alternates.is_file():
                raise GitAdapterError(BOUNDARY_UNVERIFIABLE, "alternates entry unverifiable")
            try:
                text = alternates.read_text(encoding="utf-8")
            except (OSError, UnicodeError):
                raise GitAdapterError(BOUNDARY_UNVERIFIABLE, "alternates unreadable") from None
            for raw_line in text.splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#"):
                    continue
                if "://" in line or line.startswith('"'):
                    raise GitAdapterError(
                        BOUNDARY_UNVERIFIABLE, "alternates reference unverifiable"
                    )
                pointer = Path(line)
                target = (pointer if pointer.is_absolute() else objects_dir / pointer).resolve()
                if not is_path_within(target, root):
                    raise GitAdapterError(
                        OBJECT_STORE_OUTSIDE_WORKSPACE, "alternates object store outside workspace"
                    )
                if not target.is_dir():
                    raise GitAdapterError(BOUNDARY_UNVERIFIABLE, "alternates target missing")
                self._verify_object_store(target, root, depth + 1, visited)

    # -- commit / tree reads ------------------------------------------------

    def resolve_commit(self, repo: Path, commit_sha: str) -> str:
        """BR-P2-003: ONLY a full lowercase hex object id is accepted; the
        object must exist AND be a commit. Branch/tag/short SHA are rejected
        as final identity (no silent resolution)."""
        if _FULL_SHA.match(commit_sha) is None:
            raise GitAdapterError(COMMIT_INVALID, "commit_sha must be a full lowercase object id")
        out = self._run(repo, ["cat-file", "-t", commit_sha])
        if out.strip() != b"commit":
            raise GitAdapterError(COMMIT_INVALID, "object is not a commit")
        return commit_sha

    def read_commit_metadata(self, repo: Path, commit_sha: str) -> CommitMetadata:
        self.resolve_commit(repo, commit_sha)
        raw = self._run(repo, ["cat-file", "commit", commit_sha])
        header_blob, _, message = raw.partition(b"\n\n")
        tree_sha = ""
        parents: list[str] = []
        ident: dict[str, tuple[str, str, int, str]] = {}
        encoding: str | None = None
        for line in header_blob.decode("utf-8", errors="surrogateescape").split("\n"):
            if line.startswith("tree "):
                tree_sha = line[5:].strip()
            elif line.startswith("parent "):
                parents.append(line[7:].strip())
            elif line.startswith("encoding "):
                encoding = line[9:].strip()
            elif line.startswith(("author ", "committer ")):
                match = _AUTHOR_LINE.match(line)
                if match is None:
                    raise GitAdapterError(OBJECT_CORRUPT, "malformed commit identity line")
                ident[match.group(1)] = (
                    match.group("name"),
                    match.group("email"),
                    int(match.group("ts")),
                    match.group("tz"),
                )
            # gpgsig / continuation lines are ignored (never executed).
        if not tree_sha or "author" not in ident or "committer" not in ident:
            raise GitAdapterError(OBJECT_CORRUPT, "commit header incomplete")
        # Full-SHA gates on tree and EVERY parent (review §2.4).
        if _FULL_SHA.match(tree_sha) is None:
            raise GitAdapterError(OBJECT_CORRUPT, "commit tree_sha is not a full object id")
        for parent in parents:
            if _FULL_SHA.match(parent) is None:
                raise GitAdapterError(OBJECT_CORRUPT, "commit parent is not a full object id")
        author = ident["author"]
        committer = ident["committer"]
        # Length limits aligned with Schema R2 columns (reject before DB).
        for name, email, _ts, tz in (author, committer):
            if (
                len(name) > MAX_GIT_NAME_LENGTH
                or len(email) > MAX_GIT_EMAIL_LENGTH
                or len(tz) > MAX_TZ_LENGTH
            ):
                raise GitAdapterError(METADATA_TOO_LONG, "commit identity exceeds field limits")
        if encoding is not None and len(encoding) > MAX_ENCODING_LENGTH:
            raise GitAdapterError(METADATA_TOO_LONG, "commit encoding exceeds field limit")
        return CommitMetadata(
            commit_sha=commit_sha,
            tree_sha=tree_sha,
            parent_shas=tuple(parents),
            author_name=author[0],
            author_email=author[1],
            author_timestamp=author[2],
            author_tz=author[3],
            committer_name=committer[0],
            committer_email=committer[1],
            committer_timestamp=committer[2],
            committer_tz=committer[3],
            message_display=message.decode("utf-8", errors="replace"),
            message_raw_b64=base64.b64encode(message).decode("ascii"),
            encoding=encoding,
            raw_object_size=len(raw),
        )

    def list_tree_entries(self, repo: Path, tree_sha: str) -> list[TreeEntry]:
        """Recursive metadata-only listing of the GIVEN tree (not HEAD).

        -r -t: file entries AND directory tree nodes (Schema R2 manifest).
        Raw NUL-delimited bytes preserve non-UTF-8 paths reversibly; symlinks
        and gitlinks are recorded, never followed or initialized. Records are
        parsed incrementally; the entry cap is enforced DURING the scan.
        Stable deterministic order: raw path bytes ascending.
        """
        if _FULL_SHA.match(tree_sha) is None:
            raise GitAdapterError(OBJECT_SHA_INVALID, "tree_sha must be a full lowercase object id")
        kind = self._run(repo, ["cat-file", "-t", tree_sha])
        if kind.strip() != b"tree":
            raise GitAdapterError(OBJECT_TYPE_INVALID, "object is not a tree")
        out = self._run(repo, ["ls-tree", "-r", "-t", "-z", "-l", "--full-tree", tree_sha])
        entries: list[TreeEntry] = []
        for record in _records(out):
            if not record:
                continue
            if len(entries) >= self._max_tree_entries:
                raise GitAdapterError(OBJECT_LIMIT_EXCEEDED, "tree entry limit exceeded")
            meta, _, path_raw = record.partition(b"\t")
            parts = meta.decode("ascii").split()
            if len(parts) != 4:
                raise GitAdapterError(OBJECT_CORRUPT, "malformed ls-tree record")
            mode, object_type, object_sha, size_token = parts
            if _FULL_SHA.match(object_sha) is None:
                raise GitAdapterError(OBJECT_CORRUPT, "tree entry object id malformed")
            entries.append(
                TreeEntry(
                    path_raw_b64=base64.b64encode(path_raw).decode("ascii"),
                    path_display=path_raw.decode("utf-8", errors="replace"),
                    mode=mode,
                    object_type=object_type,
                    object_sha=object_sha,
                    size_bytes=None if size_token == "-" else int(size_token),
                    is_symlink=mode == "120000",
                    is_submodule=mode == "160000",
                )
            )
        entries.sort(key=lambda entry: base64.b64decode(entry.path_raw_b64))
        return entries

    def blob_size(self, repo: Path, blob_sha: str) -> int:
        if _FULL_SHA.match(blob_sha) is None:
            raise GitAdapterError(OBJECT_SHA_INVALID, "blob_sha must be a full lowercase object id")
        out = self._run(repo, ["cat-file", "-s", blob_sha])
        return int(out.strip())

    def read_file_content(self, repo: Path, blob_sha: str) -> bytes:
        """BR-P2-004/005: transient capped content read; NEVER persisted as a
        snapshot blob. SHA gate + object-type gate + size check BEFORE read;
        oversized files keep their metadata but their content is refused."""
        if _FULL_SHA.match(blob_sha) is None:
            raise GitAdapterError(OBJECT_SHA_INVALID, "blob_sha must be a full lowercase object id")
        kind = self._run(repo, ["cat-file", "-t", blob_sha])
        if kind.strip() != b"blob":
            raise GitAdapterError(OBJECT_TYPE_INVALID, "object is not a blob")
        size = self.blob_size(repo, blob_sha)
        if size > MAX_FILE_CONTENT_BYTES:
            raise GitAdapterError(FILE_TOO_LARGE, "file exceeds 10 MiB content limit")
        return self._run(repo, ["cat-file", "blob", blob_sha])

    def head_commit(self, repo: Path) -> str:
        out = self._run(repo, ["rev-parse", "--verify", "HEAD"])
        return out.strip().decode("ascii")
