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
"""

from __future__ import annotations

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


def timed(fn) -> float:
    t = time.process_time()
    fn()
    return time.process_time() - t


def best(fn, tries: int = 3) -> tuple[float, float]:
    """(best processor seconds of ``fn`` over ``tries``, best seconds of the yardstick), the two interleaved so that
    both see the same machine."""
    t_best, y_best = float("inf"), float("inf")
    for _ in range(tries):
        y_best = min(y_best, yardstick())
        t_best = min(t_best, timed(fn))
    y_best = min(y_best, yardstick())
    return t_best, y_best


def scaled(t: float, y: float) -> float:
    """``t`` as it would have been on the machine where the yardstick took ``Y_REF``."""
    return t * Y_REF / y
