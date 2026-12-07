"""Helper processes for the realistic take-apart (task 0480i). No Blender data here.

The free ways (``core/freeways.py``) are pure calculation on arrays: for a big sub-assembly its ray tests are shared
out over the clash check's helpers (``core/clash_pool.Pool``, task 0474 – Blender's own program started empty, or this
Python with ``bpy`` in the tests). The master (Blender's main thread) reads the pieces' triangles once and sends them to
every helper once (``share``); each round of the take-apart is a few jobs (shards of the pieces still in place), which
the helpers and the master work. The master keeps the facts and decides the rounds, so the answer is the same with any
number of helpers. ``solve_steps`` is a generator: the window stays live between its steps, and closing it (Cancel, an
error) ends every helper at once.

Helpers only for work worth them (``wanted``): a helper costs about a second to start.
"""

from __future__ import annotations

import os

from . import clash_pool
from . import freeways as F

MIN_PIECES = 150            # fewer pieces: worked here (a few seconds at most)
MIN_TRIANGLES = 400_000     # … unless they hold this many triangles
WAIT = os.environ.get("FRESING_FREEWAYS_WAIT", "") == "1"   # the master waits for the helpers to come up (tests, the
                                                             # Heavy line: the helpers must do the work they measure)


def default_helpers() -> int:
    """``FRESING_FREEWAYS_HELPERS=<n>`` (tests, measuring; 0 = the master alone), else as the clash check's."""
    env = os.environ.get("FRESING_FREEWAYS_HELPERS", "").strip()
    if env.isdigit():
        return min(int(env), clash_pool.MAX_HELPERS)
    return clash_pool.default_helpers()


def triangles(pieces) -> int:
    return int(sum(len(p.tris) for p in pieces))


def wanted(pieces, helpers: int | None = None) -> bool:
    n = default_helpers() if helpers is None else helpers
    return n > 0 and (len(pieces) >= MIN_PIECES or triangles(pieces) >= MIN_TRIANGLES)


def solve_steps(pieces, spread: float = 1.0, helpers: int | None = None, blender: str | None = None,
                progress=lambda f: f, pool_out: dict | None = None):
    """The take-apart of ``pieces`` (``freeways.solve_steps``), with helpers when ``wanted``. Yields progress, returns
    the ``Result`` (its ``stats["helpers"]`` = helpers that worked). ``pool_out["pool"]`` holds the pool while it runs
    (Cancel closes it)."""
    n = default_helpers() if helpers is None else max(0, int(helpers))
    if not wanted(pieces, n):
        res = yield from F.solve_steps(pieces, spread, progress=progress)
        return res
    pool = clash_pool.Pool(n, blender=blender, master_waits=WAIT)
    if pool_out is not None:
        pool_out["pool"] = pool
    try:
        pool.start()
        shards = 2 * (pool.n + 1)                  # a few more shards than workers: the slow ones even out
        res = yield from F.solve_steps(pieces, spread, pool=pool, shards=shards, progress=progress)
        res.stats["helpers"] = pool.stats.get("helpers", 0)
        res.stats["by_helpers"] = pool.stats.get("by_helpers", 0)
        res.stats["pool_errors"] = list(pool.stats.get("errors", []))
        return res
    finally:
        pool.close()
        if pool_out is not None:
            pool_out.pop("pool", None)
