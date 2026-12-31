"""Task 0745: speed checks that do not swing with the machine they run on.

A GitHub runner may be a slower processor than the web machine where a limit was set, and a test piece runs four
pytest workers (and their helper programs) on four cores, so the clock time of the same work swings by 2 x between
runs. A speed check here therefore:

* times **processor time of this process** (``time.process_time``: the time the work ran, not the time it waited for a
  core), never the clock;
* takes the **best of several tries** (a neighbour can only make a try slower, never faster);
* **scales by a yardstick** measured in the same test, interleaved with the tries: a fixed piece of plain Python and
  NumPy work (``yardstick``) that took ``Y_REF`` seconds on the machine the limits were written for (the 4-core web
  machine, 15 Dec 2026). ``scaled(t, y)`` = what ``t`` would have been there, so a limit keeps its meaning in seconds.

Use ``best(fn, tries)`` -> (best seconds of ``fn``, best seconds of the yardstick), then compare ``scaled(...)`` with
the limit. A real slow-down of the code is not hidden: the yardstick does not run the app's code.

Task 0745b: work that cannot run twice (it changes the scene) or takes seconds is timed once,
``mark = steady.start()`` … ``steady.since(mark) < limit`` (or ``with steady.Clock() as c: …`` then ``c.scaled``). For work in Blender: ``clock=time.thread_time`` (its worker
threads spin and count in ``process_time``), or ``clock=steady.own_cpu``, which adds the child programs that ended
inside the block (an import's reader) – their processor time counts once they have been waited for. A check that a
thing is *never waited for* (a slow folder, a hung helper) keeps the clock: there the wait is what it measures.

Task 1022: where the time is Python of the app itself, count it instead: ``steady.steps(fn)`` = the turns of its loops
and the calls it made, the same number on every machine. A limit at 1.5 x today's count turns red when the thing does
twice the work. What NumPy does inside one call is not in it: keep a wide limit in seconds (about 3 x) beside it.
"""

from __future__ import annotations

import os
import sys
import time

import numpy as np

Y_REF = 0.080          # s: the best of ``yardstick()`` on the 4-core web machine (15 Dec 2026, measured 0.079-0.081)


def yardstick() -> float:
    """A fixed mix of what the app's solvers do – small NumPy arrays in a Python loop, a few large ones, plain float
    arithmetic – timed in processor seconds."""
    rng = np.random.default_rng(745)
    big = rng.random(200_000)
    small = rng.random(64)
    t = time.process_time()
    acc = 0.0
    for k in range(6000):
        v = np.cumsum(small * (k % 7 + 1))
        acc += float(np.sqrt(v[-1]) + v.max())
        x = 0.0
        for i in range(40):
            x += (i * 0.5 + acc) % 3.0
        acc += x * 1e-9
    for _ in range(20):
        acc += float(np.sort(big)[100] + np.sin(big).sum())
    took = time.process_time() - t
    assert acc == acc
    return took


def own_cpu() -> float:
    """Processor seconds of this thread and of the child programs that have ended and been waited for (an import's
    reader). For Blender's scene work: its worker threads spin while idle and would count in ``process_time`` (a
    workshop made in 4.3 s on the clock read 13 s of processor time on an idle machine, less on a busy one)."""
    t = os.times()
    return time.thread_time() + t.children_user + t.children_system


def yard(tries: int = 3, clock=None) -> float:
    """The best of ``tries`` yardsticks: this machine's speed right now. ``clock=time.thread_time`` in the real app."""
    return min(timed(yardstick, clock) if clock else yardstick() for _ in range(tries))


def start(clock=time.process_time):
    """``mark = start()`` … ``since(mark)``: the block's processor seconds, scaled to the web machine (the yardstick
    measured when it ends) – a drop-in for ``t0 = time.perf_counter()`` … ``time.perf_counter() - t0``."""
    return clock, clock()


def since(mark) -> float:
    clock, t = mark
    took = clock() - t
    return scaled(took, yard())


def steps(fn, package: str = "fresing_render") -> tuple[int, object]:
    """(turns of a Python loop + calls in the app's own code while ``fn`` ran, what ``fn`` gave) – task 1022, the way
    task 1003 counts the joint search: the same on a slow, a fast and a busy machine."""
    mon, count = sys.monitoring, [0]

    def step(code, *_):
        if package not in code.co_filename.replace("\\", "/").split("/"):
            return mon.DISABLE
        count[0] += 1

    events = mon.events.JUMP | mon.events.PY_START
    mon.use_tool_id(mon.PROFILER_ID, "steady.steps")
    try:
        for ev in (mon.events.JUMP, mon.events.PY_START):
            mon.register_callback(mon.PROFILER_ID, ev, step)
        mon.set_events(mon.PROFILER_ID, events)
        got = fn()
    finally:
        mon.set_events(mon.PROFILER_ID, 0)
        for ev in (mon.events.JUMP, mon.events.PY_START):
            mon.register_callback(mon.PROFILER_ID, ev, None)
        mon.free_tool_id(mon.PROFILER_ID)
        mon.restart_events()                       # what was switched off per place, for the next one
    return count[0], got


class Clock:
    """``with Clock() as c: work`` – ``c.took`` = the block's processor seconds, ``c.y`` = the yardstick right after it,
    ``c.scaled`` = the block's seconds on the web machine (compare with the limit)."""

    def __init__(self, clock=time.process_time):
        self.clock = clock
        self.took = self.y = float("nan")

    def __enter__(self):
        self.t = self.clock()
        return self

    def __exit__(self, *exc):
        self.took = self.clock() - self.t
        self.y = yard()
        return False

    @property
    def scaled(self) -> float:
        return scaled(self.took, self.y)

    def __repr__(self):
        return f"{self.scaled:.3f} s scaled ({self.took:.3f} s, yardstick {self.y:.3f} s)"


def timed(fn, clock=time.process_time) -> float:
    t = clock()
    fn()
    return clock() - t


def best(fn, tries: int = 3, clock=time.process_time) -> tuple[float, float]:
    """(best processor seconds of ``fn`` over ``tries``, best seconds of the yardstick), the two interleaved so that
    both see the same machine. ``clock=time.thread_time`` inside Blender (task 0745b): its worker threads spin and
    count in ``process_time``, so only this thread's time is the work's."""
    t_best, y_best = float("inf"), float("inf")
    for _ in range(tries):
        y_best = min(y_best, yardstick())
        t_best = min(t_best, timed(fn, clock))
    y_best = min(y_best, yardstick())
    return t_best, y_best


def scaled(t: float, y: float) -> float:
    """``t`` as it would have been on the machine where the yardstick took ``Y_REF``."""
    return t * Y_REF / y
