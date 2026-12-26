"""Task 0791: wait for a queue started by a test – and when it stands still, say where.

A piece's job on GitHub ends after 15 minutes. Two tests waited up to 600 s each for the renderer (a background Blender):
when it stood still (21 Dec 2026, run 50888730066) GitHub ended the job before either could fail, and nothing was left
to read. ``LIMIT`` is over twice the slowest such render measured on GitHub (132 s, tools/ci_layout_times.json) and fits
the job; past it the renderer is ended with a signal that makes Python write where every thread is into the queue's log,
so the test's own message (``queue.log_tail``) shows it."""

import os
import signal
import sys
import time

LIMIT = 300.0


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
    pid = queue.current(scene)[0]
    t0 = time.monotonic()
    while queue.is_running(scene):
        if time.monotonic() - t0 > limit:
            if pid and sys.platform != "win32":
                os.kill(pid, signal.SIGABRT)
                queue._PROCS[pid].wait(timeout=30)
            else:
                queue.kill(scene)
            print(f"the renderer stood still: ended after {limit:.0f} s")
            return False
        time.sleep(1.0)
        if each is not None:
            each()
    return True
