"""Cut from test_slots.py by task 0915 (pieces of at most 7 minutes): a type in slices is the type, and the one mesh that is shown."""
from __future__ import annotations

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core.vehicles import assembly, bake, modular, slots as SL  # noqa: E402
from fresing_render.core import vehicles as V  # noqa: E402
from test_slots import FRAMES, REAL, TYPES, every, lay, new, whole  # noqa: E402

SPLIT_FROM = "test_slots"


@pytest.mark.parametrize("level,split", [("near", False), ("near", True), *((n, False) for n in ("light", "distant") if n in modular.LEVELS)])
@pytest.mark.parametrize("kind,i", TYPES)
def test_core_and_slices_are_the_type_to_the_triangle(kind, i, level, split):
    F, sp = FRAMES[kind], new(kind, i)
    one = lay(sp).pieces()[0]
    t = one.module
    m = modular.model_of(one, level, split, F.BUDGET)
    cut = [modular.model_of(SL._cut(one, s), level, split, F.BUDGET) for s in ("", *(s.id for s in t.slots if s.drawn))]
    faces = lambda parts: sorted((p.name, p.mat, p.node, p.lamp, p.zone, p.V.tobytes(), p.T.tobytes()) for p in parts)      # noqa: E731
    assert faces(p for c in cut for p in c.parts) == faces(m.parts)
    assert sorted(q.name for c in cut for q in c.lamps) == sorted(q.name for q in m.lamps)
    for c in cut:                                                     # a lamp is where its glass is
        assert {p.lamp.rpartition(":")[0] for p in c.parts if p.lamp} <= {q.name for q in c.lamps}
    assert cut[0].skin is not None and all(c.skin is None and not c.boxes for c in cut[1:])


@pytest.mark.parametrize("kind,i", TYPES)
def test_the_shape_that_is_shown(kind, i):
    """From the pieces to one mesh: one thing with all its lamps, within its limits, no lamp inside the bodywork."""
    F, sp = FRAMES[kind], new(kind, i)
    q = sp
    for s, p in every(kind, i):
        if p.startswith("plain_" if i not in REAL else "") and p != SL.NONE and not V.why_not(q, s, p) and q[s] == SL.STANDARD:
            q = V.change(q, **{s: p})
    a, b = whole(sp), whole(q)
    kinds = lambda m: sorted({l.kind for l in m.lamps} - {"daytime", "front_fog"})                          # noqa: E731
    assert kinds(a) == kinds(b)
    lit = {p.lamp.rpartition(":")[0] for p in b.parts if p.lamp}
    assert {l.name for l in b.lamps} == lit
    for p in lay(q).pieces():
        if p.kind in ("cab", "part"):
            got = bake.cached_piece(p, F.BUDGET, F.FAR[p.kind], levels=("light",))
            assert len(got["light"]["T"]) <= F.BUDGET[p.kind][2] if "T" in got["light"] else True
    a = lay(q)
    w = assembly.put_together(a.pieces(), a.axle_list(), a.size(), F.BUDGET, F.FAR)
    assert w.lamps
