"""Cut from test_slots.py by task 0903b (pieces of at most 5 minutes): every part on every type that offers it, and the shape that is shown."""
from __future__ import annotations

import pytest

pytest.importorskip("bpy")

import re  # noqa: E402

from fresing_render.core import vehicles as V  # noqa: E402
from fresing_render.core.vehicles import assembly, bake, slots as SL  # noqa: E402
from plain_cab_parts import plain_parts  # noqa: E402, F401
from test_slots import FRAMES, TYPES, every, lay, new, typed, whole  # noqa: E402, F401

SPLIT_FROM = "test_slots"  # task 0903b: a lane run that picks that file picks this one too


@pytest.mark.parametrize("kind,i", TYPES)
def test_every_part_keeps_its_place_and_its_limits(kind, i):
    F, sp, bad, seen = FRAMES[kind], new(kind, i), [], 0
    t, v = typed(sp)
    for slot, part in every(kind, i):
        if part in (SL.STANDARD, SL.NONE) or kind == "truck" and part.startswith("plain_"):       # (the plain ones are not on the app's shelf any more)
            continue
        why = V.why_not(sp, slot, part)
        if why:
            assert re.match(r"^[A-Z].{8,}[^.]$", why), why
            continue
        a = lay(V.change(sp, **{slot: part}))
        f = a.parts.fits[slot]
        bad += [f"{slot} = {part}: {x}" for x in SL.check_part(f.part, f.slot, f.v, F.BUDGET, t.seam(v), getattr(a, "rear", None))]
        for g in a.parts:                                             # and the lamps another bumper brings
            if g is not f:
                bad += [f"{slot} = {part}, its {g.slot.id}: {x}" for x in SL.check_part(g.part, g.slot, g.v, F.BUDGET)]
        seen += 1
    assert bad == [] and seen >= 8


@pytest.mark.parametrize("kind,i", TYPES)
def test_the_shape_that_is_shown(kind, i):
    """From the pieces to one mesh: one thing with all its lamps, within its limits, no lamp inside the bodywork."""
    F, sp = FRAMES[kind], new(kind, i)
    q = sp
    for s, p in every(kind, i):
        if p.startswith("plain_") and not V.why_not(q, s, p) and q[s] == SL.STANDARD:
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
