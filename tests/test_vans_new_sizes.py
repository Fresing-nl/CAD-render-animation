"""Task 0887b: the large van in all its sizes and builds (cut from test_vans_new.py, which has the set-up)."""
import bpy  # noqa: F401 – brings mathutils
import numpy as np
import pytest

from test_vans_new import SHEET, body, van
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import bake, van_kit as K

SPLIT_FROM = "test_vans_new"


@pytest.mark.parametrize("size,wheelbase,long,high", (("l3 low", 3.640, 5.986, 2.305), ("l3 high", 3.640, 5.986, 2.525), ("l4 high", 4.490, 6.836, 2.525), ("l4 extra_high", 4.490, 6.836, 2.733),
                                                     ("l5 high", 4.490, 7.391, 2.525), ("l5 extra_high", 4.490, 7.391, 2.733)))
def test_every_size_is_made_from_numbers(size, wheelbase, long, high):
    """Longer and higher in steps as sold (the roofs as drawn, half loaded); doors, screen and lamps stay the same pieces."""
    m, one = van(size), van()
    P = body(m)
    assert abs(np.ptp(P[:, 0]) - long) < .03 and abs(m.axles[0].x - m.axles[1].x - wheelbase) < 1e-6
    assert abs(max(p.V[:, 2].max() for p in m.parts if p.name in ("BODY", "ROOF")) - high) < .025
    box = lambda v, n: np.concatenate([[p.V.min(0), p.V.max(0)] for p in v.parts if p.name == n]).round(2)       # noqa: E731
    for n in ("WINDSCREEN", "DOOR GLASS", "HEAD LAMP COVER"):
        assert np.abs(box(m, n) - box(one, n)).max() < .02, n


@pytest.mark.parametrize("more", ("l3 crew", "l4 high half", "l4 high glazed side_door=both", "l3 chassis", "l4 chassis_crew twin", "l4 platform", "l3 side_door=none rear_doors=wide wall=none",
                                  "l3 rear_doors=doors wall=window battery"))
def test_every_build_is_made(more):
    """Every form, doors and walls: in Traffic, within the limit, nothing in the air behind a cab."""
    sp = SHEET.spec_of("large", more)
    m = bake.model(sp, "light")
    assert 3000 < K.triangles(m.parts) <= 12000
    if "chassis" in more:
        assert body(van(more)).min() > -9


def test_a_build_that_is_not_sold_is_said():
    with pytest.raises(ValueError, match="is not made with a low roof"):
        V.change(V.new("van", design="van_large"), length="l4", roof="low")
