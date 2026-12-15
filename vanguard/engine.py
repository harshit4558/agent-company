"""Starting, stopping and checking the background engine, so one `hq` is all you need."""

from __future__ import annotations

import fcntl
import os
import signal
import subprocess
import sys
import time

from . import paths


def running_pid() -> int | None:
    """The engine's pid if it is running (it holds an exclusive lock on engine.lock)."""
    lock = paths.engine_lock()
    if not lock.exists():
        return None
    with open(lock, "a+") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            f.seek(0)
            txt = f.read().strip()
            return int(txt) if txt.isdigit() else -1
        fcntl.flock(f, fcntl.LOCK_UN)
    return None


def start(concurrency: int = 1, model: str | None = None) -> tuple[bool, int | None]:
    """Start the engine in the background. Returns (started_now, pid)."""
    pid = running_pid()
    if pid:
        return False, pid
    paths.ensure()
    cmd = [sys.executable, "-m", "vanguard.cli", "engine", "--concurrency", str(concurrency)]
    if model:
        cmd += ["--model", model]
    log = open(paths.engine_log(), "a")
    log.write(f"\n--- engine starting {time.strftime('%Y-%m-%d %H:%M:%S')} ---\n")
    log.flush()
    p = subprocess.Popen(cmd, stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True,
                         env={**os.environ})
    for _ in range(50):  # wait up to 5 s for it to take the lock
        time.sleep(0.1)
        if running_pid():
            return True, p.pid
        if p.poll() is not None:
            break
    return False, None


def stop(timeout: float = 15.0) -> bool:
    pid = running_pid()
    if not pid or pid < 0:
        return False
    def send(sig):
        # a background engine leads its own process group (so its agent runs stop too);
        # one started by hand in a terminal does not, so only that process is signalled
        if os.getpgid(pid) == pid:
            os.killpg(pid, sig)
        else:
            os.kill(pid, sig)

    try:
        send(signal.SIGTERM)
    except ProcessLookupError:
        return False
    deadline = time.time() + timeout
    while time.time() < deadline:
        if not running_pid():
            return True
        time.sleep(0.2)
    try:
        send(signal.SIGKILL)
    except ProcessLookupError:
        pass
    return True
