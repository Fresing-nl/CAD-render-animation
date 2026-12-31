"""Task 0791: wait for a queue started by a test – and when it stands still, say where.

A piece's job on GitHub ends after 15 minutes. Two tests waited up to 600 s each for the renderer (a background Blender):
when it stood still (21 Dec 2026, run 50888730066) GitHub ended the job before either could fail, and nothing was left
to read. ``LIMIT`` is over twice the slowest such render measured on GitHub (132 s, tools/ci_layout_times.json) and fits
the job; past it the renderer is ended with a signal that makes Python write where every thread is into the queue's log,
so the test's own message (``queue.log_tail``) shows it.

Task 0888d: beside four heavy test files the same render took 262 s, then twice over 300 s, while it was still drawing.
So ``LIMIT`` counts from the last thing the renderer wrote (its log, a picture, its state), and ``MOST`` is the end of it all.
"""

import os
import signal
import sys
import time

LIMIT = 300.0
MOST = 540.0


def _wrote(folder: str) -> float:
    """When anything in the queue's folder was last written (0.0: there is none)."""
    last = 0.0
    for d, _dirs, files in os.walk(folder) if folder else ():
        for f in files:
            try:
                last = max(last, os.stat(os.path.join(d, f)).st_mtime_ns / 1e9)
            except OSError:                                         # taken away meanwhile
                pass
    return last


def start(queue, context) -> str:
    """``queue.start`` with a renderer that can say where it stands."""
    before = os.environ.get("PYTHONFAULTHANDLER")
    os.environ["PYTHONFAULTHANDLER"] = "1"
    try:
        return queue.start(context)
    finally:
        if before is None:
            os.environ.pop("PYTHONFAULTHANDLER", None)
        else:
            os.environ["PYTHONFAULTHANDLER"] = before


def until_done(queue, scene, limit: float = LIMIT, each=None) -> bool:
    """True when the queue ended by itself. ``each``: called every second (a refresh of the rows)."""
    pid, folder = queue.current(scene)
    begun = t0 = time.monotonic()
    seen = _wrote(folder)
    while queue.is_running(scene):
        now, last = time.monotonic(), _wrote(folder)
        if last != seen:
            seen, t0 = last, now
        if now - t0 > limit or now - begun > max(limit, MOST):
            if pid and sys.platform != "win32":
                os.kill(pid, signal.SIGABRT)
                queue._PROCS[pid].wait(timeout=30)
            else:
                queue.kill(scene)
            print(f"the renderer stood still: ended after {now - begun:.0f} s, nothing new for {now - t0:.0f} s")
            return False
        time.sleep(1.0)
        if each is not None:
            each()
    return True
