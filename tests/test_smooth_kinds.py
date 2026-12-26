"""Every kind of vehicle, machine, boat and ship is drawn smooth (task 0910): so many uneven places its first design may have, seen from 5 to 25 metres.

Numbers only. A place counts by how far it is over the limit of ``tools/smooth_check.py`` (just over it = 1). ``python3 tests/test_smooth_kinds.py`` prints what each has now; the
places themselves: ``~/venv/bin/python tools/smooth_all.py --designs <design> --vary - --level near``. When a new kind is over ``ANY``, draw it better (``tasks/0885/SMOOTH.md``); a line of
its own here only for less, or for one that is known and written down."""
import os
import sys

import bpy  # noqa: F401 – brings mathutils
import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import smooth_all as A  # noqa: E402
import smooth_check as C  # noqa: E402

BIG = .30                    # metres: smaller pieces are left to the whole check by hand
ANY = 60                     # a kind that has no line of its own
MOST = {"van": 420}          # its own thinning (``van_kit.Stairs``) bends the shine still: lower it when that is mended (tasks/0910/FOUND.md)
LARGE, ENOUGH = 6.0, 30.0    # square metres: how light turns is looked at on every piece; cuts (which take time) on the largest up to LARGE each, ENOUGH in all


def first(M, k):
    """The design a user gets first; where none is offered yet, the first draft."""
    kind = getattr(k, "id", k)
    ds = M.designs_of(kind) or M.designs_of(kind, False)
    return ds[0] if ds else None


KINDS = {getattr(k, "id", k): (M, first(M, k)) for M in A.groups() for k in M.kinds() if first(M, k)}


def uneven(M, d):
    """(how uneven its big pieces are, the worst places in words)."""
    sp = M.new(d.kind, design=d.id, seed=3)
    parts = A.parts_of(M.__name__, {**sp, "dirt": 0.0} if "dirt" in sp else sp, "near")
    new = {A.same(p): i for i, p in enumerate(parts) if not C.why(p) and np.ptp(p.V, axis=0).max() > BIG}
    left, faults = ENOUGH, []
    for m2, i in sorted(((C.area(parts[i]), i) for i in new.values()), reverse=True):
        cuts = m2 < min(LARGE, left)
        left -= m2 if cuts else 0
        faults += C.look(parts[i], index=i, cuts=cuts)
    faults = sorted((f for f, h in zip(faults, C._hidden(parts, faults)) if not h), key=lambda f: -f.score)
    return sum(f.score for f in faults), [f.text() for f in faults[:8]]


@pytest.mark.parametrize("kind", KINDS)
def test_a_kind_is_drawn_smooth(kind):
    M, d = KINDS[kind]
    n, worst = uneven(M, d)
    assert n <= MOST.get(kind, ANY), "\n".join([f"{d.id}: {n:.0f}", *worst])


if __name__ == "__main__":
    import time
    for q, (m, e) in KINDS.items():
        t = time.time()
        r = uneven(m, e)
        print(q, e.id, round(r[0], 1), f"{time.time() - t:.1f} s", r[1][:1], flush=True)
