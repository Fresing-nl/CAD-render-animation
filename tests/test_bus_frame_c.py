"""Cut from test_bus_frame_b.py by task 0888b (pieces of at most 5 minutes): the shape seen from far (every part's limit of
triangles stands in test_bus_frame_d.py, where those shapes are drawn anyway)."""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                        # noqa: E402
from fresing_render.core.vehicles import assembly, bus_frame as F  # noqa: E402
from bus_shapes import drawn_once  # noqa: E402,F401

SPLIT_FROM = "test_bus_frame_b"                                      # a lane run that picks that file picks this one too


def bus(t, **choices):
    sp = V.new("bus", design="bus_" + t)
    return V.change(sp, **choices) if choices else sp


@pytest.mark.parametrize("t,rear", (("city", None), ("articulated", None), ("city", "bike_rack"), ("coach", "ski_box")))
def test_the_far_shape_is_as_large_as_the_bus(t, rear):
    far_as_large(t, rear)


def far_as_large(t, rear=None):
    lay = F.FRAME.layout(bus(t, **({"at_rear": [rear]} if rear else {})))
    w, z = assembly.put_together(lay.pieces(), lay.axle_list(), lay.size(), F.BUDGET, F.FAR), lay.size()
    P = w.far["V"]
    assert len(P) // 3 + len(w.far["lamp_T"]) <= 300
    lo, hi = P.min(0), P.max(0)
    assert np.allclose((lo[0], hi[0], hi[1] - lo[1], hi[2]), (z.rear, z.front, z.width, z.height), atol=.06), (lo, hi, z)
