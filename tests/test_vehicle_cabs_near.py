"""Task 0883b, part 2: every size at Normal – its limit, no slit beside a pane, room for the steered wheels."""
import numpy as np
import pytest

from test_vehicle_cabs import ALL, cab, cab_kit, triangles  # its cabs, each made once

import cab_outline  # noqa: E402  (tools/)

SPLIT_FROM = "test_vehicle_cabs"  # a lane run that picks that file picks this one too


@pytest.mark.parametrize("kind,size", ALL)
def test_every_size_keeps_the_limit(kind, size):
    assert triangles(cab(kind, size, "near").parts) <= cab_kit.NEAR == 25000


@pytest.mark.parametrize("kind,size", ALL)
def test_no_slit_beside_a_pane(kind, size):
    """At Normal nobody looks past the glass into the cab (a pane lost a corner when it was thinned: a dark wedge beside it)."""
    got = cab_outline.slits(cab(kind, size, "near"))
    assert len(got) <= 4, got[:10]


@pytest.mark.parametrize("kind,size", ALL)
def test_the_steered_wheel_has_its_room(kind, size):
    """On the truck itself, 50 degrees each way, with every tyre it may have: nothing but the wheel house comes near."""
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import truck_frame as F
    m = cab(kind, size, "near")
    w = np.array([(i, j, 4 - i - j) for i in range(5) for j in range(5 - i)]) / 4
    P = {}
    for p in m.parts:
        q = np.concatenate([p.V, np.einsum("kv,tvc->tkc", w, p.V[p.T]).reshape(-1, 3)])
        P.setdefault(p.name, []).append(q[(q[:, 0] > -.95) & (q[:, 2] < 1.35) & (q[:, 1] > 0)])
    for tyre in {"long_round": ("315/70R22.5", "385/55R22.5"), "town": ("245/70R17.5",)}.get(kind, ("315/80R22.5", "385/65R22.5")):
        sp, _said = V.change_said(V.new("truck", design="truck_" + kind, seed=3), tyre=tyre)
        assert sp["tyre"] == tyre
        lay = F.FRAME.layout(sp)
        a = lay.axle_list()[0]
        pin = a.y - .2
        for d in range(-50, 51, 5):
            c, s = np.cos(np.radians(d)), np.sin(np.radians(d))
            for name, qs in P.items():
                if name == "WHEEL HOUSE":
                    continue
                for q in qs:
                    x, y, z = q[:, 0], q[:, 1] - pin, q[:, 2] + lay.drop - lay.wheel_z(0)
                    deep = np.minimum(a.r - np.hypot(c * x + s * y, z), a.w / 2 - np.abs(-s * x + c * y - .2))
                    assert not len(deep) or deep.max() < .004, (tyre, d, name, round(float(deep.max()), 3))
