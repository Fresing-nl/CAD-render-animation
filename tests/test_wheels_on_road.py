"""Task 0888d: every wheel stands on the road at each level. At Far an eight-sided wheel hung 1 – 4 cm over it, at Traffic a ten-sided one 1 – 2 cm (second AI, 0976g)."""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                        # noqa: E402
from fresing_render.core.vehicles import far, kit, modular           # noqa: E402

KINDS = ("van", "bus", "truck", "semi_curtain", "semi_low", "semi_container", "semi_heavy", "trailer_car", "trailer_drawbar", "wheel_loader", "forklift", "telehandler", "scissor", "boom_lift")
SUNK = .013                                                          # a tyre is pressed in by up to 12 mm where it stands: it goes that far into the road


def wheels(kind):
    """One of every wheel of every ready vehicle of this kind that is put together from parts."""
    import sys
    seen = {}
    for d in V.designs_of(kind, False):
        if d.frame is not None:
            for p in d.frame.layout(V.new(kind, design=d.id)).pieces():
                if p.kind.startswith("wheel"):
                    seen.setdefault((p.key, round(float(p.at[2]), 4)), (d.id, p, sys.modules[type(d.frame).__module__].BUDGET))
    return list(seen.values())


@pytest.mark.parametrize("kind", KINDS)
def test_every_wheel_stands_on_the_road(kind):
    got = wheels(kind)
    assert got
    # Also check the lugged tread and solid tyres as drawn close up on the lifting machines.
    levels = ("close", "near", "light") if kind in ("telehandler", "scissor", "boom_lift") else ("near", "light")
    for name, p, budget in got:
        z = {level: min(q.V[:, 2].min() for q in modular.model_of(p, level, False, budget).parts) + p.at[2] for level in levels}
        z["far"] = far.shell(modular.model_of(p, "near", False, budget), far.LIMIT - 24, p.v.tyre_r)[0][..., 2].min() + p.at[2]
        assert all(-SUNK <= q <= .0005 for q in z.values()), (name, {k: round(1000 * float(q), 1) for k, q in z.items()})


def test_a_vehicle_drawn_whole_stands_on_the_road_too():
    m = kit.Model([], axles=[kit.Axle(3.0, .9, .48, .3, {}), kit.Axle(-3.0, .9, .48, .3, {})])
    P, _N = far.shell(m, far.LIMIT)
    for x in (3.0, -3.0):
        z = P[np.abs(P[..., 0] - x) < 1][:, 2]
        assert -SUNK <= z.min() <= 0 and z.max() <= 2 * .48


def test_a_round_thing_of_few_corners_has_one_at_the_bottom_in_traffic():
    for n in (8, 9, 10, 12, 24):
        with kit.at_level("light"):
            V_ = kit.revolve("TYRE", "rubber", [(.3, -.1), (.5, -.1), (.5, .1), (.3, .1)], n).V
        assert V_[:, 2].min() == pytest.approx(-.5, abs=1e-6), n
