"""R2.2-A remediation tests: POSIX group-kill PermissionError handling,
reader exception propagation, and never returning partial output.

Unit-level fakes only (no repository code executed). Real-process cleanup
scenarios live in test_git_process_tree.py / test_git_security_remediation.py.
"""

import shutil
import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from app.providers.git import adapter as adapter_module
from app.providers.git.adapter import (
    GIT_TIMEOUT,
    GIT_UNAVAILABLE,
    OUTPUT_LIMIT_EXCEEDED,
    GitAdapterError,
    GitReadAdapter,
    _kill_posix_group,
    _ProcessTreeGuard,
)


@pytest.fixture(autouse=True)
def _clear_executable_cache() -> Iterator[None]:
    adapter_module._resolve_executable.cache_clear()
    yield
    adapter_module._resolve_executable.cache_clear()


def _adapter(**kwargs: Any) -> GitReadAdapter:
    exe = shutil.which("git")
    assert exe is not None, "git must be installed for adapter construction"
    return GitReadAdapter(executable=exe, **kwargs)


class _FakeProc:
    """Minimal Popen stand-in for guard-level kill tests."""

    def __init__(self, waits: list[Any], pid: int = 4242) -> None:
        self.pid = pid
        self._waits = list(waits)
        self.kill_calls = 0
        self.wait_calls = 0

    def kill(self) -> None:
        self.kill_calls += 1

    def wait(self, timeout: float | None = None) -> int:
        self.wait_calls += 1
        result = self._waits.pop(0) if self._waits else 0
        if isinstance(result, BaseException):
            raise result
        return int(result)


def _bare_guard() -> _ProcessTreeGuard:
    """Guard with no Windows job (POSIX branch), built without __init__."""
    guard = object.__new__(_ProcessTreeGuard)
    guard._job = None
    return guard


# -- POSIX group kill: PermissionError must NOT look like clean containment --


def test_posix_group_permission_error_reports_uncontained(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[int, int]] = []

    def _deny(pid: int, sig: int) -> None:
        calls.append((pid, sig))
        raise PermissionError(1, "Operation not permitted")

    monkeypatch.setattr(adapter_module.os, "killpg", _deny, raising=False)
    proc = _FakeProc(waits=[0])
    assert _kill_posix_group(proc) is False  # type: ignore[arg-type]
    assert proc.kill_calls == 1, "direct kill is best-effort only"
    assert calls == [(4242, getattr(adapter_module.signal, "SIGKILL", 9))]
    calls.clear()
    # Guard level: containment unconfirmed despite the leader being reaped.
    assert _bare_guard().kill(proc) is False  # type: ignore[arg-type]
    assert proc.wait_calls == 1
    assert calls == [(4242, getattr(adapter_module.signal, "SIGKILL", 9))]


def test_posix_group_lookup_error_means_already_gone(monkeypatch: pytest.MonkeyPatch) -> None:
    def _missing(pid: int, sig: int) -> None:
        raise ProcessLookupError(3, "No such process")

    monkeypatch.setattr(adapter_module.os, "killpg", _missing, raising=False)
    proc = _FakeProc(waits=[0])
    assert _kill_posix_group(proc) is True  # type: ignore[arg-type]
    assert proc.kill_calls == 0
    assert _bare_guard().kill(proc) is True  # type: ignore[arg-type]


def test_posix_group_signal_success_is_confirmed(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[int, int]] = []

    def _ok(pid: int, sig: int) -> None:
        calls.append((pid, sig))

    monkeypatch.setattr(adapter_module.os, "killpg", _ok, raising=False)
    proc = _FakeProc(waits=[0])
    assert _kill_posix_group(proc) is True  # type: ignore[arg-type]
    assert proc.kill_calls == 0
    assert calls == [(4242, getattr(adapter_module.signal, "SIGKILL", 9))]
    calls.clear()
    assert _bare_guard().kill(proc) is True  # type: ignore[arg-type]
    assert calls == [(4242, getattr(adapter_module.signal, "SIGKILL", 9))]


def test_posix_group_missing_killpg_api_is_uncontained(monkeypatch: pytest.MonkeyPatch) -> None:
    if hasattr(adapter_module.os, "killpg"):
        monkeypatch.delattr(adapter_module.os, "killpg")
    proc = _FakeProc(waits=[0])
    assert _kill_posix_group(proc) is False  # type: ignore[arg-type]
    assert proc.kill_calls == 1


def test_group_wait_timeout_after_kill_is_uncontained(monkeypatch: pytest.MonkeyPatch) -> None:
    def _ok(pid: int, sig: int) -> None:
        return None

    monkeypatch.setattr(adapter_module.os, "killpg", _ok, raising=False)
    timeout = subprocess.TimeoutExpired(["git"], 5)
    proc = _FakeProc(waits=[timeout, timeout])
    assert _bare_guard().kill(proc) is False  # type: ignore[arg-type]
    assert proc.kill_calls == 1, "second wait timed out -> direct kill fallback"


# -- _run: reader exceptions and containment failures never return output ----


class _FakeStream:
    def __init__(self, chunks: list[bytes], exc: Exception | None = None) -> None:
        self._chunks = list(chunks)
        self._exc = exc

    def read(self, size: int) -> bytes:
        if self._chunks:
            return self._chunks.pop(0)
        if self._exc is not None:
            raise self._exc
        return b""


class _FakeProcRun:
    def __init__(
        self,
        stdout: _FakeStream,
        stderr: _FakeStream,
        *,
        wait_exc: Exception | None = None,
    ) -> None:
        self.stdout = stdout
        self.stderr = stderr
        self.pid = 999
        self.returncode: int | None = None
        self._wait_exc = wait_exc
        self.kill_calls = 0

    def wait(self, timeout: float | None = None) -> int:
        if self._wait_exc is not None:
            raise self._wait_exc
        if self.returncode is None:
            self.returncode = 0
        return self.returncode

    def kill(self) -> None:
        self.kill_calls += 1


class _FakeGuard:
    kill_result = True
    instances: list["_FakeGuard"] = []

    def __init__(self) -> None:
        self.kill_calls = 0
        self.closed = False
        type(self).instances.append(self)

    def adopt(self, proc: Any) -> None:
        return None

    def kill(self, proc: Any) -> bool:
        self.kill_calls += 1
        return type(self).kill_result

    def close(self) -> None:
        self.closed = True


def _install_fakes(
    monkeypatch: pytest.MonkeyPatch,
    proc: _FakeProcRun,
    *,
    kill_result: bool = True,
) -> None:
    _FakeGuard.kill_result = kill_result
    _FakeGuard.instances = []
    monkeypatch.setattr(adapter_module, "_ProcessTreeGuard", _FakeGuard)
    monkeypatch.setattr(adapter_module.subprocess, "Popen", lambda *a, **kw: proc)


def test_reader_exception_is_propagated_and_tree_killed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    proc = _FakeProcRun(
        _FakeStream([b"partial-output"], exc=OSError("pipe broke")),
        _FakeStream([]),
    )
    _install_fakes(monkeypatch, proc, kill_result=True)
    adapter = _adapter()
    with pytest.raises(GitAdapterError) as exc:
        adapter._run(tmp_path, ["cat-file", "-t", "a" * 40])
    assert exc.value.code == GIT_UNAVAILABLE
    assert _FakeGuard.instances[0].kill_calls == 1
    assert _FakeGuard.instances[0].closed is True


def test_stderr_reader_exception_is_propagated_without_partial_output(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    proc = _FakeProcRun(
        _FakeStream([b"partial-stdout"]),
        _FakeStream([b"partial-stderr"], exc=ValueError("closed stream")),
    )
    _install_fakes(monkeypatch, proc, kill_result=True)
    adapter = _adapter()
    with pytest.raises(GitAdapterError) as exc:
        adapter._run(tmp_path, ["cat-file", "-t", "a" * 40])
    assert exc.value.code == GIT_UNAVAILABLE
    assert _FakeGuard.instances[0].kill_calls == 1


def test_timeout_with_unconfirmed_containment_fails_closed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    proc = _FakeProcRun(
        _FakeStream([]),
        _FakeStream([]),
        wait_exc=subprocess.TimeoutExpired(["git"], 0.1),
    )
    _install_fakes(monkeypatch, proc, kill_result=False)
    adapter = _adapter(timeout_seconds=0.1)
    with pytest.raises(GitAdapterError) as exc:
        adapter._run(tmp_path, ["cat-file", "-t", "a" * 40])
    assert exc.value.code == GIT_UNAVAILABLE
    assert _FakeGuard.instances[0].kill_calls == 1
    assert _FakeGuard.instances[0].closed is True


def test_timeout_with_confirmed_containment_reports_timeout(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    proc = _FakeProcRun(
        _FakeStream([]),
        _FakeStream([]),
        wait_exc=subprocess.TimeoutExpired(["git"], 0.1),
    )
    _install_fakes(monkeypatch, proc, kill_result=True)
    adapter = _adapter(timeout_seconds=0.1)
    with pytest.raises(GitAdapterError) as exc:
        adapter._run(tmp_path, ["cat-file", "-t", "a" * 40])
    assert exc.value.code == GIT_TIMEOUT
    assert _FakeGuard.instances[0].kill_calls == 1


def test_stdout_limit_with_unconfirmed_containment_fails_closed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    proc = _FakeProcRun(_FakeStream([b"x" * 2048]), _FakeStream([]))
    _install_fakes(monkeypatch, proc, kill_result=False)
    adapter = _adapter(max_output_bytes=1024)
    with pytest.raises(GitAdapterError) as exc:
        adapter._run(tmp_path, ["cat-file", "-t", "a" * 40])
    assert exc.value.code == GIT_UNAVAILABLE


def test_stdout_limit_with_confirmed_containment_reports_limit(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    proc = _FakeProcRun(_FakeStream([b"x" * 2048]), _FakeStream([]))
    _install_fakes(monkeypatch, proc, kill_result=True)
    adapter = _adapter(max_output_bytes=1024)
    with pytest.raises(GitAdapterError) as exc:
        adapter._run(tmp_path, ["cat-file", "-t", "a" * 40])
    assert exc.value.code == OUTPUT_LIMIT_EXCEEDED


def test_success_requires_both_streams_and_returns_bytes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    proc = _FakeProcRun(_FakeStream([b"ok"]), _FakeStream([]))
    _install_fakes(monkeypatch, proc, kill_result=True)
    adapter = _adapter()
    assert adapter._run(tmp_path, ["cat-file", "-t", "a" * 40]) == b"ok"
    assert _FakeGuard.instances[0].kill_calls == 0

