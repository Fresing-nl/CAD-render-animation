"""Shared bits of piece T's scripts: the seas, the headings, the timing rule."""
import math
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))

from fresing_render.core import sea as S, sea_types as T  # noqa: E402

RESULTS = os.path.join(HERE, "results")
IMG = os.path.join(HERE, "img")
WORK = os.path.join(HERE, "work")
MACHINE = ("Claude Code web machine, 4 cores, no graphics card, SHARED with other agents (one rendering on cores "
           "2-3); timed runs pinned to core 1 (taskset -c 1)")
# where the sea comes from, seen from the bow: the type's "Waves from" stays 0 (its wind sea runs towards +x), the
# vessel turns: bow direction psi = pi - beta
HEADINGS = (("head", 0.0), ("bow quarter", 45.0), ("beam", 90.0), ("stern quarter", 135.0), ("following", 180.0))
TYPES = ("NORTH_SEA", "ATLANTIC", "STORM")


def rows(tid, from_deg=0.0):
    v = T.type_values(tid)
    v["from_deg"] = from_deg
    return S.sines(T.spec_of(v))


def psi_of(beta_deg):
    return math.pi - math.radians(beta_deg)


def timed(fn, repeats=5):
    out = []
    for _ in range(repeats):
        t = time.perf_counter()
        fn()
        out.append(time.perf_counter() - t)
    return statistics.median(out)
