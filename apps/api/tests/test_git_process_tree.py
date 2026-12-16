"""R2.1 blocker B — parent/child process-tree cleanup (real subprocesses).

Windows: the adapter assigns every child to a kill-on-close Job Object before
resuming it, so descendants die even after the parent exits. Scenarios:
1. parent exits while a child keeps stdout/stderr open -> no partial success,
   the whole tree is killed (GIT_TIMEOUT);
2. stdout hard cap -> parent AND child terminated;
3. stderr hard cap -> parent AND child terminated;
4. timeout -> whole tree terminated.

The synthetic fixed executable is TEST INFRASTRUCTURE (bat + python), never
imported repository code. POSIX counterparts (killpg path) are verified under
WSL with the same four scenarios — evidence in docs/dev-log/P2_LOG.md §12.
"""

import ctypes
import os
import sys
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

from app.providers.git import adapter as adapter_module
from app.providers.git.adapter import (
    GIT_TIMEOUT,
    OUTPUT_LIMIT_EXCEEDED,
    STDERR_LIMIT_EXCEEDED,
    GitAdapterError,
    GitReadAdapter,
)

pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows Job Object / bat fixtures")


@pytest.fixture(autouse=True)
def _clear_executable_cache() -> Iterator[None]:
    adapter_module._resolve_executable.cache_clear()
    yield
    adapter_module._resolve_executable.cache_clear()


def _write_pair(tmp_path: Path, *, parent_body: str, child_body: str) -> tuple[str, Path]:
    """bat -> python parent -> python child (child inherits stdout/stderr).
    The parent records BOTH pids before doing anything else."""
    child = tmp_path / "child.py"
    child.write_text(child_body, encoding="utf-8")
    pidfile = tmp_path / "pids.txt"
    parent = tmp_path / "parent.py"
    parent.write_text(
        "import os, subprocess, sys, time\n"
        f"proc = subprocess.Popen([sys.executable, {str(child)!r}])\n"
        f"with open({str(pidfile)!r}, 'w') as fh:\n"
        "    fh.write(f'{os.getpid()} {proc.pid}')\n" + parent_body,
        encoding="utf-8",
    )
    bat = tmp_path / "fake_git.bat"
    bat.write_text(f'@echo off\r\n"{sys.executable}" "{parent}" %*\r\n', encoding="ascii")
    return str(bat), pidfile


def _pid_alive(pid: int) -> bool:
    k = ctypes.windll.kernel32  # type: ignore[attr-defined]
    k.OpenProcess.restype = ctypes.c_void_p
    k.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
    handle = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return False
    code = ctypes.c_uint32()
    k.GetExitCodeProcess.restype = ctypes.c_int
    k.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
    ok = k.GetExitCodeProcess(handle, ctypes.byref(code))
    k.CloseHandle.restype = ctypes.c_int
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    k.CloseHandle(handle)
    return bool(ok) and code.value == 259  # STILL_ACTIVE


def _wait_dead(pid: int, timeout: float = 8.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not _pid_alive(pid):
            return True
        time.sleep(0.05)
    return not _pid_alive(pid)


def _pids(pidfile: Path) -> tuple[int, int]:
    parent_pid, child_pid = pidfile.read_text(encoding="ascii").split()
    return int(parent_pid), int(child_pid)


_SLEEP_CHILD = "import time\ntime.sleep(30)\n"


def test_parent_exit_child_holds_pipes_is_killed(tmp_path: Path) -> None:
    exe, pidfile = _write_pair(tmp_path, parent_body="", child_body=_SLEEP_CHILD)
    adapter = GitReadAdapter(executable=exe, timeout_seconds=30)
    started = time.monotonic()
    with pytest.raises(GitAdapterError) as exc:
        adapter._run(tmp_path, ["cat-file", "-t", "a" * 40])
    # Parent exited rc=0 but the child still holds the pipes: never a partial
    # success — detected after the reader grace period and killed.
    assert exc.value.code == GIT_TIMEOUT
    assert time.monotonic() - started < 12
    parent_pid, child_pid = _pids(pidfile)
    assert _wait_dead(parent_pid)
    assert _wait_dead(child_pid), "child holding pipes survived parent-exit cleanup"
    print(
        f"TREE_EVIDENCE scenario=parent_exit_child_holds_pipes parent_pid={parent_pid} "
        f"child_pid={child_pid} parent_dead=True child_dead=True code={exc.value.code}"
    )


def test_stdout_cap_kills_parent_and_child(tmp_path: Path) -> None:
    exe, pidfile = _write_pair(
        tmp_path,
        parent_body=(
            "sys.stdout.buffer.write(b'x' * (2 * 1024 * 1024))\n"
            "sys.stdout.buffer.flush()\n"
        ),
        child_body=_SLEEP_CHILD,
    )
    adapter = GitReadAdapter(executable=exe, max_output_bytes=64 * 1024, timeout_seconds=30)
    started = time.monotonic()
    with pytest.raises(GitAdapterError) as exc:
        adapter._run(tmp_path, ["cat-file", "-t", "a" * 40])
    assert exc.value.code == OUTPUT_LIMIT_EXCEEDED
    assert time.monotonic() - started < 8
    parent_pid, child_pid = _pids(pidfile)
    assert _wait_dead(parent_pid), "flooding parent survived stdout-cap kill"
    assert _wait_dead(child_pid), "sleeping child survived stdout-cap kill"
    print(
        f"TREE_EVIDENCE scenario=stdout_cap parent_pid={parent_pid} child_pid={child_pid} "
        f"parent_dead=True child_dead=True code={exc.value.code}"
    )


def test_stderr_cap_kills_parent_and_child(tmp_path: Path) -> None:
    exe, pidfile = _write_pair(
        tmp_path,
        parent_body=(
            "sys.stderr.buffer.write(b'y' * (2 * 1024 * 1024))\n"
            "sys.stderr.buffer.flush()\n"
        ),
        child_body=_SLEEP_CHILD,
    )
    adapter = GitReadAdapter(executable=exe, max_stderr_bytes=64 * 1024, timeout_seconds=30)
    started = time.monotonic()
    with pytest.raises(GitAdapterError) as exc:
        adapter._run(tmp_path, ["cat-file", "-t", "a" * 40])
    assert exc.value.code == STDERR_LIMIT_EXCEEDED
    assert time.monotonic() - started < 8
    parent_pid, child_pid = _pids(pidfile)
    assert _wait_dead(parent_pid), "flooding parent survived stderr-cap kill"
    assert _wait_dead(child_pid), "sleeping child survived stderr-cap kill"
    print(
        f"TREE_EVIDENCE scenario=stderr_cap parent_pid={parent_pid} child_pid={child_pid} "
        f"parent_dead=True child_dead=True code={exc.value.code}"
    )


def test_timeout_kills_parent_and_child(tmp_path: Path) -> None:
    exe, pidfile = _write_pair(
        tmp_path, parent_body="time.sleep(30)\n", child_body=_SLEEP_CHILD
    )
    adapter = GitReadAdapter(executable=exe, timeout_seconds=0.5)
    started = time.monotonic()
    with pytest.raises(GitAdapterError) as exc:
        adapter._run(tmp_path, ["cat-file", "-t", "a" * 40])
    assert exc.value.code == GIT_TIMEOUT
    assert time.monotonic() - started < 8
    parent_pid, child_pid = _pids(pidfile)
    assert _wait_dead(parent_pid), "sleeping parent survived timeout kill"
    assert _wait_dead(child_pid), "sleeping child survived timeout kill"
    print(
        f"TREE_EVIDENCE scenario=timeout parent_pid={parent_pid} child_pid={child_pid} "
        f"parent_dead=True child_dead=True code={exc.value.code}"
    )


def test_small_output_still_succeeds_under_job(tmp_path: Path) -> None:
    exe, pidfile = _write_pair(
        tmp_path,
        parent_body="sys.stdout.buffer.write(b'ok')\nsys.stdout.buffer.flush()\nproc.wait(timeout=10)\n",
        child_body="pass\n",
    )
    adapter = GitReadAdapter(executable=exe, timeout_seconds=15)
    assert adapter._run(tmp_path, ["cat-file", "-t", "a" * 40]) == b"ok"
    parent_pid, child_pid = _pids(pidfile)
    assert _wait_dead(parent_pid)
    assert _wait_dead(child_pid)
    print(
        f"TREE_EVIDENCE scenario=small_output_success parent_pid={parent_pid} "
        f"child_pid={child_pid} parent_dead=True child_dead=True"
    )