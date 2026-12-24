"""The pre-scan of a big STEP file in a helper process (task 0340): the import settings window opens at once and fills
its colour rows when the scan is done. Reading 80 MB of STEP text takes about a second in pure Python, which would hold
the app's screen; a helper process keeps it free. Small files are scanned in the app itself (``SMALL``)."""

from __future__ import annotations

import json
import os
import subprocess
import threading
import time

from . import packed, step_meta

SMALL = 16 * 1024 * 1024        # bytes: scanned in the app's own process (about 0.2 s)


class ScanJob:
    """``step_meta.scan`` of one file, in a helper process or (small files, or ``inline``) right away."""

    def __init__(self, path: str, inline: bool | None = None):
        self.path = path
        self.result: dict | None = None
        self.error = ""
        self.started = time.time()
        self.seconds = 0.0
        self.proc: subprocess.Popen | None = None
        self._thread: threading.Thread | None = None
        try:
            size = os.path.getsize(packed.on_disk(path))
        except OSError as exc:
            self.error = str(exc)
            return
        if inline if inline is not None else size <= SMALL:
            self._run_inline()
        else:
            self._start()

    @property
    def done(self) -> bool:
        return self.result is not None or bool(self.error)

    def _run_inline(self) -> None:
        try:
            self.result = step_meta.scan(self.path)
        except Exception as exc:               # noqa: BLE001
            self.error = f"{type(exc).__name__}: {exc}"
        self.seconds = round(time.time() - self.started, 3)

    def _start(self) -> None:
        from .runner import python_executable
        env = dict(os.environ)
        for var in ("PYTHONHOME", "PYTHONSTARTUP", "PYTHONUSERBASE", "PYTHONPATH"):
            env.pop(var, None)
        flags = 0x08000000 if os.name == "nt" else 0          # CREATE_NO_WINDOW
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "step_meta.py")
        try:
            self.proc = subprocess.Popen([python_executable(), "-I", script, "--scan", self.path],
                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, creationflags=flags)
        except OSError as exc:
            self.error = str(exc)
            return
        self._thread = threading.Thread(target=self._wait, daemon=True)
        self._thread.start()

    def _wait(self) -> None:
        proc = self.proc
        try:
            out, err = proc.communicate()
        except Exception as exc:               # noqa: BLE001
            self.error = str(exc)
            return
        self.seconds = round(time.time() - self.started, 3)
        if proc.returncode != 0:
            lines = (err or b"").decode("utf-8", "replace").strip().splitlines()
            self.error = lines[-1] if lines else "the scan stopped"
            return
        try:
            data = json.loads((out or b"").decode("utf-8", "replace") or "{}")
        except ValueError as exc:
            self.error = f"the scan's answer could not be read ({exc})"
            return
        if data.get("error"):
            self.error = data["error"]
        else:
            self.result = data

    def cancel(self) -> None:
        if self.proc is not None and self.proc.poll() is None:
            try:
                self.proc.kill()
            except OSError:
                pass
        if not self.done:
            self.error = "cancelled"

