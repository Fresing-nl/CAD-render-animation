"""Cut from test_machine_tools.py by task 0908e (files of at most 5 minutes): nothing of a tool hangs in the air, no two of its sheets lie in one plane."""
import bpy                                                       # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core.vehicles import machine_frame as F, modular as M
from machine_hits import loose
from test_machine_tools import PAIRS, SEEN, choices, with_tool

SPLIT_FROM = "test_machine_tools"


def twins(m, level="near") -> dict:
    """{(part, part): share} of faces that lie in one plane with another part's, looking the same way: they come out black in a picture."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    rng, out = np.random.default_rng(1), {}
    P = [p for p in m.parts if len(p.T)]
    box = [(p.V.min(0) - 1e-3, p.V.max(0) + 1e-3) for p in P]
    trees = {}
    for i, p in enumerate(P):
        near = [j for j in range(len(P)) if j != i and (box[i][0] < box[j][1]).all() and (box[j][0] < box[i][1]).all()]
        if not near:
            continue
        A, B, C = (p.V[p.T[:, k]] for k in range(3))
        n = np.cross(B - A, C - A)
        size = np.linalg.norm(n, axis=1)
        pick = np.nonzero(size > 4e-4)[0]
        if not len(pick):
            continue
        pick = rng.choice(pick, 120, p=size[pick] / size[pick].sum())
        w = rng.dirichlet((1, 1, 1), 120)
        Q, N = A[pick] * w[:, :1] + B[pick] * w[:, 1:2] + C[pick] * w[:, 2:], n[pick] / size[pick][:, None]
        for j in near:
            if j not in trees:
                trees[j] = BVHTree.FromPolygons(P[j].V.tolist(), P[j].T.tolist())
            k = 0
            for q, d in zip(Q, N):
                hit = trees[j].ray_cast(Vector(q + d * 2e-4), Vector(-d), 4e-4)
                k += hit[0] is not None and hit[1].dot(Vector(d)) > .999
            if k > 1:
                out[(p.name, P[j].name)] = max(out.get((p.name, P[j].name), 0), k / 120)
    return out


@pytest.mark.parametrize("machine,tool", PAIRS)
def test_no_two_sheets_lie_in_one_plane(machine, tool):
    bad = {}
    for what, s in [("as it is", with_tool(machine, tool)), *choices(with_tool(machine, tool))]:
        for pc in F.FRAME.layout(s).pieces():
            if pc.kind != "tool" and pc.module.id not in ("quick", "hitch"):
                continue
            k = ("twins", pc.module.id, pc.v.key())
            if k not in SEEN:
                SEEN[k] = twins(M.model_of(pc, "near", False, F.BUDGET))
            bad.update({(pc.module.id, *q): round(x, 2) for q, x in SEEN[k].items()})
    assert not bad


FINE = {"BEACON FOOT / BEACON", "MAST CROSS / CHAIN WHEEL", "MAST RAIL / CHAIN WHEEL", "MAST CROSS / CYLINDER PORT"}      # (as in test_machine_frame.py: not of a tool)


@pytest.mark.parametrize("machine,tool", PAIRS)
def test_nothing_of_a_tool_hangs_in_the_air(machine, tool):
    assert {n: d for n, d in loose(F.FRAME.layout(with_tool(machine, tool))) if n not in FINE} == {}
