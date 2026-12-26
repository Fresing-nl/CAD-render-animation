"""Cut from test_slots.py by task 0903b (pieces of at most 5 minutes): a type cut into its core and a slice per slot is the type, to the triangle."""
from __future__ import annotations

import pytest

pytest.importorskip("bpy")

from fresing_render.core.vehicles import modular, slots as SL  # noqa: E402
from plain_cab_parts import plain_parts  # noqa: E402, F401
from test_slots import FRAMES, TYPES, lay, new  # noqa: E402, F401

SPLIT_FROM = "test_slots"  # task 0903b: a lane run that picks that file picks this one too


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
