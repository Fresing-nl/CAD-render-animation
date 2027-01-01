"""The first two Full interiors. Measures refer to the placed geometry in metres."""
import bpy  # noqa: F401
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import bus_frame as F, modular, spec


def layout(kind, **more):
    sp = V.new("bus", design="bus_" + kind, seed=3)
    return F.FRAME.layout(V.change(sp, quality="full", **more))


def model(p):
    return modular.model_of(p, "full", False, F.BUDGET)


@pytest.mark.parametrize("kind", ["city", "coach"])
def test_full_interior(kind):
    q = layout(kind)
    assert spec.is_full(q.sp)
    assert all(not p.module.full for p in q.pieces() if p.kind in ("inside", "seat"))
    ps = q.full_pieces()
    seats = [p for p in ps if p.kind == "seat" and p.v.stand >= 0]
    m = model(seats[0])
    assert {"BEARER", "SEAT SEAM", "STITCH", "SEAT SHELL"} <= {p.name for p in m.parts}
    assert all(np.isfinite(p.V).all() for p in m.parts)
    if kind == "coach":
        rack = next(p for p in ps if p.module.id == "rack")
        assert min(a.V[:, 2].min() for a in model(rack).parts) - (q.level.floor + q.level.seats) > 1.43
