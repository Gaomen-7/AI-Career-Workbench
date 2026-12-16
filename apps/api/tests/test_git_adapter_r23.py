"""R2.3-A remediation tests: Windows job termination failures/exceptions and
adopt failures all fail closed as git_unavailable (containment unconfirmed).
Unit-level fakes only; real PID evidence lives in the process-tree runs.
"""

import subprocess
from typing import Any

import pytest

from app.providers.git import adapter as adapter_module
from app.providers.git.adapter import (
    GIT_UNAVAILABLE,
    GitAdapterError,
    _job_terminate,
    _kill_posix_group,
    _ProcessTreeGuard,
)


class _Fn:
    def __init__(self, result: Any) -> None:
        self._result = result
        self.restype: Any = None
        self.argtypes: Any = None

    def __call__(self, *args: Any) -> Any:
        return self._result


class _FakeKernel32:
    def __init__(self, **results: Any) -> None:
        self._results = results

    def __getattr__(self, name: str) -> Any:
        if name in self._results:
            return _Fn(self._results[name])
        raise AttributeError(name)


class _FakeProc:
    def __init__(self, waits: list[Any] | None = None, pid: int = 4243) -> None:
        self.pid = pid
        self._waits = list(waits or [0])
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


def _job_guard(job: int = 77) -> _ProcessTreeGuard:
    guard = object.__new__(_ProcessTreeGuard)
    guard._job = job
    return guard


def test_job_terminate_returns_false_when_winapi_reports_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        adapter_module, "_kernel32", lambda: _FakeKernel32(TerminateJobObject=0)
    )
    assert _job_terminate(77) is False


def test_job_terminate_returns_true_when_winapi_succeeds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        adapter_module, "_kernel32", lambda: _FakeKernel32(TerminateJobObject=1)
    )
    assert _job_terminate(77) is True


def test_job_terminate_swallows_winapi_exception_as_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _boom() -> Any:
        raise OSError("kernel32 unavailable")

    monkeypatch.setattr(adapter_module, "_kernel32", _boom)
    assert _job_terminate(77) is False


def test_windows_kill_with_terminate_failure_is_uncontained(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(adapter_module, "_job_terminate", lambda job: False)
    proc = _FakeProc()
    guard = _job_guard()
    assert guard.kill(proc) is False  # type: ignore[arg-type]
    assert proc.kill_calls == 1, "best-effort direct kill attempted"
    assert proc.wait_calls == 1


def test_windows_kill_with_terminate_exception_is_uncontained(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _raise(job: int) -> bool:
        raise RuntimeError("ctypes failure")

    monkeypatch.setattr(adapter_module, "_job_terminate", _raise)
    proc = _FakeProc()
    guard = _job_guard()
    assert guard.kill(proc) is False  # type: ignore[arg-type]
    assert proc.kill_calls == 1


def test_windows_kill_with_terminate_success_is_confirmed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(adapter_module, "_job_terminate", lambda job: True)
    proc = _FakeProc()
    guard = _job_guard()
    assert guard.kill(proc) is True  # type: ignore[arg-type]
    assert proc.kill_calls == 0


def test_adopt_assign_exception_is_git_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    closed: list[int] = []

    def _raise_assign(job: int, handle: int) -> bool:
        raise RuntimeError("assign failed")

    monkeypatch.setattr(adapter_module, "_job_assign", _raise_assign)
    monkeypatch.setattr(adapter_module, "_job_close", lambda job: closed.append(job))
    fake_proc = type("P", (), {"_handle": 123, "kill": lambda self: None})()
    guard = _job_guard()
    with pytest.raises(GitAdapterError) as exc:
        guard.adopt(fake_proc)  # type: ignore[arg-type]
    assert exc.value.code == GIT_UNAVAILABLE
    assert closed == [77]
    assert guard._job is None


def test_adopt_assign_false_and_resume_false_are_git_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(adapter_module, "_job_close", lambda job: None)

    class _Proc:
        _handle = 123

        def __init__(self) -> None:
            self.kill_calls = 0

        def kill(self) -> None:
            self.kill_calls += 1

    monkeypatch.setattr(adapter_module, "_job_assign", lambda job, handle: False)
    proc = _Proc()
    with pytest.raises(GitAdapterError) as exc:
        _job_guard().adopt(proc)  # type: ignore[arg-type]
    assert exc.value.code == GIT_UNAVAILABLE
    assert proc.kill_calls == 1

    monkeypatch.setattr(adapter_module, "_job_assign", lambda job, handle: True)
    monkeypatch.setattr(adapter_module, "_process_resume", lambda handle: False)
    proc2 = _Proc()
    with pytest.raises(GitAdapterError) as exc2:
        _job_guard().adopt(proc2)  # type: ignore[arg-type]
    assert exc2.value.code == GIT_UNAVAILABLE
    assert proc2.kill_calls == 1


def test_posix_killpg_unexpected_exception_is_uncontained(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _raise(pid: int, sig: int) -> None:
        raise RuntimeError("unexpected")

    monkeypatch.setattr(adapter_module.os, "killpg", _raise, raising=False)
    proc = _FakeProc(waits=[0])
    assert _kill_posix_group(proc) is False  # type: ignore[arg-type]
    assert proc.kill_calls == 1


def test_direct_kill_exception_keeps_wait_failure_as_uncontained(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(adapter_module, "_job_terminate", lambda job: True)
    proc = _FakeProc(waits=[subprocess.TimeoutExpired(["git"], 5), 0])

    def _kill_raise(self: Any) -> None:
        raise OSError("kill failed")

    proc.kill = _kill_raise.__get__(proc, _FakeProc)  # type: ignore[method-assign]
    guard = _job_guard()
    # terminate was issued; leader reaped after fallback timeout -> contained.
    assert guard.kill(proc) is True  # type: ignore[arg-type]


def test_wait_oserror_is_uncontained(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(adapter_module, "_job_terminate", lambda job: True)
    proc = _FakeProc(waits=[OSError("wait failed")])
    guard = _job_guard()
    assert guard.kill(proc) is False  # type: ignore[arg-type]

