"""No hose ends in the air (task 0891d, round 2): at both ends of every hose of a telehandler with a fixed cab something stands that it is put on, in every position of the boom."""
import numpy as np
import pytest

import bpy                                                       # noqa: F401  (mathutils)
from mathutils.bvhtree import BVHTree

from fresing_render.core.vehicles import machine_frame as F, modular as M

STARTS = ("compact_4m", "compact_6m", "farm_9m", "farm_old_6m", "heavy_23t")
NEAR = .012


def tree(parts):
    V, T, n = [], [], 0
    for p in parts:
        V.append(p.V)
        T.append(p.T + n)
        n += len(p.V)
    return BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(T).tolist())


def loose(start, more=None) -> list:
    """The ends of hoses that touch nothing: (hose, which end, how far the nearest thing is)."""
    lay = F.FRAME.layout({**F.starts()[start][1], **(more or {})})
    lines = {q.id: q for q in lay.rig.lines if q.shape == "hose"}
    pieces = lay.pieces()
    rest = tree([p for pc in pieces if pc.kind not in ("line", "cab", "wheel", "axle", "tool") for p in M.placed(M.model_of(pc, "near", True, F.BUDGET), pc).parts if len(p.T) and "HOSE" not in p.name])
    s = lay.state
    out = []
    for i, q in lines.items():
        P = [s.at(q.on, x) for x in np.asarray(q.path(s.at, s.p), float)]
        for e, x in (("start", P[0]), ("end", P[-1])):
            d = rest.find_nearest(tuple(map(float, x)))[3]
            if d is None or d > NEAR:
                out.append((i, e, None if d is None else round(d, 3)))
    return out


@pytest.mark.parametrize("start", STARTS)
@pytest.mark.parametrize("out", (0.0, .6))
def test_every_hose_ends_on_something(start, out):
    m = {q.id: q for q in F.FRAME.layout(F.starts()[start][1]).rig.moves}
    assert not loose(start, {"to_raise": m["raise"].share(.3 * out / .6), "to_extend": m["extend"].share(out)})
