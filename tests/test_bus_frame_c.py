"""Cut from test_bus_frame_b.py by task 0888b (pieces of at most 5 minutes): the levels – every part's limit of triangles, and the shape seen from far."""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                        # noqa: E402
from fresing_render.core.vehicles import assembly, bus_frame as F, modular  # noqa: E402

SPLIT_FROM = "test_bus_frame_b"                                      # a lane run that picks that file picks this one too
TYPES = [d.id for d in V.designs_of("bus", False)]


def bus(t, **choices):
    sp = V.new("bus", design="bus_" + t)
    return V.change(sp, **choices) if choices else sp


def test_every_part_keeps_its_limit():
    most, kinds = {}, dict(zip(modular.LEVELS, range(3)))
    for t in TYPES:
        for i in {s.id for s in F.module("bus", t[4:]).steps[:1]}:
            for p in F.FRAME.layout(V.new("bus", design=t, length=i)).pieces():
                if p.kind != "hull":
                    for level, n in kinds.items():
                        q = modular.model_of(p, level, False, F.BUDGET) if (p.key, level) not in most else None
                        if q is not None:
                            most[p.key, level] = (sum(len(x.T) for x in q.parts) - 60 * len(q.lamps) - F.BUDGET[p.kind][n], p.module.id, t)
    assert [(k[1], v) for k, v in most.items() if v[0] > 0] == []


@pytest.mark.parametrize("t,rear", (("city", None), ("articulated", None), ("double_coach", None), ("city", "bike_rack"), ("coach", "ski_box")))
def test_the_far_shape_is_as_large_as_the_bus(t, rear):
    lay = F.FRAME.layout(bus(t, **({"at_rear": [rear]} if rear else {})))
    w, z = assembly.put_together(lay.pieces(), lay.axle_list(), lay.size(), F.BUDGET, F.FAR), lay.size()
    P = w.far["V"]
    assert len(P) // 3 + len(w.far["lamp_T"]) <= 300
    lo, hi = P.min(0), P.max(0)
    assert np.allclose((lo[0], hi[0], hi[1] - lo[1], hi[2]), (z.rear, z.front, z.width, z.height), atol=.06), (lo, hi, z)
