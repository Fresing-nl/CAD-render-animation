"""Task 0836e2: the pickups and SUVs – each is a sound shape, as large as the real ones it was drawn from, and stands on its wheels."""
import bpy  # noqa: F401 – brings mathutils
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import kit, looks

REAL = {"pickup_leisure": (5.350, 1.910, 1.884, 3.270), "pickup_work": (5.350, 1.910, 1.751, 3.270), "pickup_old": (4.725, 1.650, 1.555, 2.850), "pickup_electric": (5.911, 2.032, 1.989, 3.696),
        "suv_small": (4.131, 1.760, 1.573, 2.551), "suv_large": (4.878, 1.984, 1.702, 2.904), "suv_electric": (4.584, 1.852, 1.636, 2.765), "suv_square": (4.685, 1.790, 2.021, 2.794)}
LIMIT = {"near": (60000, 48500), "light": (12000, 9000)}                                       # triangles: all of it, without its wheels


@pytest.mark.parametrize("level", ["near", "light"])
@pytest.mark.parametrize("name", REAL)
def test_a_design_is_sound(name, level):
    d = V.design(name)
    sp = V.new(d.kind, design=name, seed=1)
    with kit.at_level(level):
        m = d.make(sp, level)
    for p in m.parts:
        assert np.isfinite(p.V).all() and np.isfinite(p.N).all() and p.T.max() < len(p.V), p.name
        assert p.mat in looks.KEYS, (p.name, p.mat)
    most, body = LIMIT[level]
    assert kit.triangles(m.parts) <= most and kit.triangles([p for p in m.parts if not p.node.startswith("wheel")]) <= body
    long, wide, high, base = REAL[name]
    paint = np.concatenate([p.V[np.unique(p.T)] for p in m.parts if p.mat == "body" and "MIRROR" not in p.name])
    every = np.concatenate([p.V for p in m.parts if not p.name.startswith(("AERIAL", "ROOF RACK", "HEADBOARD", "MIRROR", "SPARE"))])
    assert abs(np.ptp(every[:, 0]) - long) < .02 * long
    assert abs(np.ptp(paint[:, 1]) - wide) < .02 * wide or name == "suv_square"                # (its width is its black arches)
    assert abs(every[:, 2].max() - high) < max(.030, .02 * high) + (.02 if name == "suv_square" else 0)
    assert every[:, 2].min() > -.01
    assert abs(m.axles[0].x - m.axles[1].x - base) < .01
    size = d.size(sp)
    assert size.length >= np.ptp(every[:, 0]) - .06
    assert {"dipped", "indicator", "tail", "stop"} <= {p.kind for p in m.lamps}


def test_not_offered_until_picked():
    assert not [d.id for k in ("pickup", "suv") for d in V.designs_of(k)]
    assert {d.id for k in ("pickup", "suv") for d in V.designs_of(k, offered=False)} == set(REAL)
