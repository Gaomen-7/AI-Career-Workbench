"""R2.3 Final Gate POSIX verification — runs the REAL adapter under WSL Ubuntu python3.

Same four scenarios as tests/test_git_process_tree.py (Windows Job Object):
parent-exit-child-holds-pipes / stdout cap / stderr cap / timeout, verifying
the POSIX start_new_session + killpg path kills parent AND child.
Synthetic fixed executable = test infrastructure, never repository code.
"""

import os
import subprocess
import sys
import time

sys.path.insert(0, "/mnt/d/Project/AI Career Workbench/apps/api")

from app.providers.git.adapter import (  # noqa: E402
    GIT_TIMEOUT,
    OUTPUT_LIMIT_EXCEEDED,
    STDERR_LIMIT_EXCEEDED,
    GitAdapterError,
    GitReadAdapter,
)

WORK = "/tmp/p2_r23_posix"
os.makedirs(WORK, exist_ok=True)


def write_pair(name: str, parent_body: str, child_body: str) -> tuple[str, str]:
    d = os.path.join(WORK, name)
    os.makedirs(d, exist_ok=True)
    child = os.path.join(d, "child.py")
    with open(child, "w") as fh:
        fh.write(child_body)
    pidfile = os.path.join(d, "pids.txt")
    parent = os.path.join(d, "parent.py")
    with open(parent, "w") as fh:
        fh.write(
            "import os, subprocess, sys, time\n"
            f"proc = subprocess.Popen([sys.executable, {child!r}])\n"
            f"with open({pidfile!r}, 'w') as fh:\n"
            "    fh.write(f'{os.getpid()} {proc.pid}')\n" + parent_body
        )
    exe = os.path.join(d, "fake_git")
    with open(exe, "w") as fh:
        fh.write(f"#!{sys.executable}\nimport runpy, sys\nrunpy.run_path({parent!r})\n")
    os.chmod(exe, 0o755)
    return exe, pidfile


def pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    # zombie check (reparented to init after parent death)
    try:
        with open(f"/proc/{pid}/stat") as fh:
            state = fh.read().rsplit(")", 1)[1].split()[0]
        return state != "Z"
    except OSError:
        return False


def wait_dead(pid: int, timeout: float = 8.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not pid_alive(pid):
            return True
        time.sleep(0.05)
    return not pid_alive(pid)


def pids(pidfile: str) -> tuple[int, int]:
    with open(pidfile) as fh:
        a, b = fh.read().split()
    return int(a), int(b)


SLEEP_CHILD = "import time\ntime.sleep(30)\n"
FAILURES = []


def scenario(name: str, exe: str, pidfile: str, expect: str, **kw) -> None:
    adapter = GitReadAdapter(executable=exe, **kw)
    started = time.monotonic()
    code = None
    try:
        adapter._run(__import__("pathlib").Path(WORK), ["cat-file", "-t", "a" * 40])
    except GitAdapterError as exc:
        code = exc.code
    elapsed = time.monotonic() - started
    parent_pid, child_pid = pids(pidfile)
    parent_dead = wait_dead(parent_pid)
    child_dead = wait_dead(child_pid)
    ok = code == expect and elapsed < 12 and parent_dead and child_dead
    print(
        f"{name}: code={code} expect={expect} elapsed={elapsed:.2f}s "
        f"parent_pid={parent_pid} child_pid={child_pid} "
        f"parent_dead={parent_dead} child_dead={child_dead} -> {'PASS' if ok else 'FAIL'}"
    )
    if not ok:
        FAILURES.append(name)


exe, pf = write_pair("hold", "", SLEEP_CHILD)
scenario("parent_exit_child_holds_pipes", exe, pf, GIT_TIMEOUT, timeout_seconds=30)

exe, pf = write_pair(
    "stdout",
    "sys.stdout.buffer.write(b'x' * (2 * 1024 * 1024))\nsys.stdout.buffer.flush()\n",
    SLEEP_CHILD,
)
scenario("stdout_cap_kills_tree", exe, pf, OUTPUT_LIMIT_EXCEEDED,
         max_output_bytes=64 * 1024, timeout_seconds=30)

exe, pf = write_pair(
    "stderr",
    "sys.stderr.buffer.write(b'y' * (2 * 1024 * 1024))\nsys.stderr.buffer.flush()\n",
    SLEEP_CHILD,
)
scenario("stderr_cap_kills_tree", exe, pf, STDERR_LIMIT_EXCEEDED,
         max_stderr_bytes=64 * 1024, timeout_seconds=30)

exe, pf = write_pair("timeout", "time.sleep(30)\n", SLEEP_CHILD)
scenario("timeout_kills_tree", exe, pf, GIT_TIMEOUT, timeout_seconds=0.5)

print("platform:", sys.platform, "| python:", sys.version.split()[0])
if FAILURES:
    print("FAILED:", FAILURES)
    sys.exit(1)
print("ALL POSIX SCENARIOS PASSED")