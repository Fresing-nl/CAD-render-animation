"""1023h. The KB elbow in the main arm's frame. Slewing and raising the main arm
apply the same rigid transform to both pins, the ram and both sides of the hinge.
"""

import math

import numpy as np
import pytest

from fresing_render.lifting_model import classes as C


def pins(c, layout, angle):
    p = np.array(layout.pts["p2"])
    ram = layout.cylinders[1]
    b = np.array(ram["barrel_pin"]["point"])
    turn = C.about(p, C.LUFF_AXIS, angle - c.knuckle_cad)
    q = (turn @ np.r_[ram["rod_pin"]["point"], 1.0])[:3]
    return p, b, q, turn


@pytest.mark.parametrize("name", C.names("KB"))
def test_fold_and_pull(name):
    c = C.CLASSES[name]
    layout = C.layout(c)
    fit = layout.cylinders[1]["fit"]
    lengths, arms = [], []
    for angle in np.linspace(*c.knuckle_range, 901):
        p, b, q, _ = pins(c, layout, angle)
        length = np.linalg.norm(q - b)
        pull = (b - q) / length
        lengths.append(length)
        arms.append(np.cross(q - p, pull) @ C.LUFF_AXIS)
        # Bound the entire ram, including the piston and oil pipe, by
        # a capsule. The winch and sliding boxes start beyond the foot.
        envelope = 1.17 * fit["barrel_r"] + 4
        forward = C.boom_dir(c.main_cad + angle)
        up = C.boom_up(c.main_cad)
        front = max((q - p) @ forward, (b - p) @ forward)
        bottom = min((q - p) @ up, (b - p) @ up)
        assert front + envelope < -0.55 * c.boom_h, angle
        assert bottom - envelope > 0.5 * c.boom_h, angle
    assert np.all(np.diff(lengths) < 0)
    assert (min(lengths), max(lengths)) == pytest.approx((fit["dmin"], fit["dmax"]))
    assert fit["barrel_len"] + fit["rod_len"] - max(lengths) >= 2 * fit["barrel_r"] - 1e-6
    assert min(lengths) - fit["rod_len"] > 1.5 * fit["barrel_r"]

    # Every chart row is capped at the class moment about the column. The
    # elbow is closer to the load. Even put all moving weight at maximum reach.
    reach = (c.outer_len + c.extensions * c.ext_stroke) / 1000
    demand = (c.moment + (c.mass_outer + c.hook_mass) * reach) * 9.80665e6  # N mm
    assert fit["rod_r"] < fit["bore_r"] < 0.93 * fit["barrel_r"]
    force = math.pi * (fit["bore_r"]**2 - fit["rod_r"]**2) * 32  # 320 bar, pulling
    assert min(arms) * force > demand


@pytest.mark.parametrize("name", C.names("KB"))
def test_steel_at_the_elbow(name):
    pytest.importorskip("OCP")
    from fresing_render.demo_model import geom as g
    from fresing_render.lifting_model import knuckle as K

    c = C.CLASSES[name]
    layout = C.layout(c)
    boom = K.Boom(c, layout, {cy["name"]: cy for cy in layout.cylinders}, light=True)
    main = K._main_boom(g.Asm("COLUMN"), boom)
    K._outer_boom(main, boom)
    shapes = {part.name: g.xform(part.shape, matrix)
              for part, _, matrix, *_ in g.walk(main) if part.name in ("MAIN BOOM", "OUTER BOOM")}
    # The joint values -45.97 and -50 in the two witnesses include
    # a -40° CAD offset. Check both and the rest of the 90° fold.
    for angle in (-90, -85.97, -75, -60, -45, -30, -15, 0):
        _, b, q, turn = pins(c, layout, angle)
        outer = g.xform(shapes["OUTER BOOM"], turn)
        barrel, rod = K._cylinder("barrel", "rod", b, q, boom.kc["fit"], boom.nm, light=True)
        for a, other in ((rod.shape, outer), (barrel.shape, outer), (barrel.shape, shapes["MAIN BOOM"]),
                         (rod.shape, barrel.shape), (outer, shapes["MAIN BOOM"])):
            assert g.volume(g.common(a, other)) < 0.01, (name, angle)
