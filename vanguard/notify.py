"""Desktop notifications (macOS) for things that need you. Off with VANGUARD_NOTIFY=0."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys


def enabled() -> bool:
    return os.environ.get("VANGUARD_NOTIFY", "1") != "0" and sys.platform == "darwin" and bool(shutil.which("osascript"))


def _quote(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"')[:220] + '"'


def send(title: str, message: str, sound: bool = False) -> None:
    if not enabled():
        return
    script = f"display notification {_quote(message)} with title {_quote('Vanguard · ' + title)}"
    if sound:
        script += ' sound name "Glass"'
    try:
        subprocess.Popen(["osascript", "-e", script], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass
