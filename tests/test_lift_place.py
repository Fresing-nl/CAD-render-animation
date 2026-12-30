"""Task 0852o: the numbers beside the mouse (core/lift_place): the plan's own C1, the words, the reach search."""

import os

import numpy as np
import pytest

from fresing_render.core import lift_place, lifting
from fresing_render.core import lifting_library as LL
from fresing_render.core import lifting_path as P

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fresing_render", "data", "lifting")


def checks(name="AT-40", load_kg=4000.0, charts=None):
    item = LL.read_item(os.path.join(DATA, name, name + ".json"))
    plan = P.Plan(load_kg=load_kg, contingency=1.1, hook_block_kg=300.0, rigging_kg=100.0,
                  counterweight_kg=None)
    return item, P.Checks(item.data, LL.charts_of(item) if charts is None else charts, plan)


def pose(item, name="Set up"):
    return next(p["values"] for p in item.data["rig"]["poses"] if p["name"] == name)


def target(c, values, radius_m, height_m=3.0):
    centre = np.array(c.rig.slew_centre(values), float)
    return (centre[0] + radius_m * 1000.0, centre[1], height_m * 1000.0)


def test_numbers_are_the_plans_c1():
    item, c = checks()
    v = dict(pose(item))
    s = lift_place.at_point(c, v, target(c, v, 10.0))
    assert not s.why and s.radius == pytest.approx(10.0, abs=0.05)
    a = lift_place.LR.hook_to(c.rig, target(c, v, 10.0), v, c.charts, c.setup(v), load_kg=4400.0, hook_block_kg=300.0)
    c1 = next(r for r in c.at({**v, **a.values}) if r.id == "C1")
    assert s.use == pytest.approx(c1.use) and s.status == c1.status
    assert s.capacity > 4400.0
    text = [t for t, _ in lift_place.words(s)]
    assert text[0].startswith("Radius 10") and text[1].startswith("capacity") and text[2].startswith("use ")
    assert lift_place.words(s)[2][1] == s.status


def test_colour_follows_the_use():
    item, c = checks(load_kg=9000.0)
    v = dict(pose(item))
    near, far = (lift_place.at_point(c, v, target(c, v, r)) for r in (5.0, 16.0))
    assert near.status == lifting.OK and far.status == lifting.RED and far.use > near.use


def test_out_of_reach_and_no_chart():
    item, c = checks()
    v = dict(pose(item))
    s = lift_place.at_point(c, v, target(c, v, 90.0))
    assert s.why == lift_place.OUT and s.use is None
    assert [t for t, _ in lift_place.words(s)][-1] == "out of reach"
    item, bare = checks(charts=[])
    s = lift_place.at_point(bare, v, target(bare, v, 10.0))
    assert s.why == lift_place.NO_CHART and s.use is None
    assert lift_place.words(lift_place.Spot(why=lift_place.NO_LOAD)) == [("No load yet", "")]


def test_a_crane_just_placed_is_looked_at_with_its_outriggers_out():
    item, c = checks()
    travel: dict = {}
    values, note = lift_place.set_up(c, travel, pose(item))
    assert note == lift_place.OUT_NOTE and values["Outriggers"] == pose(item)["Outriggers"]
    assert lift_place.set_up(c, values, pose(item)) == (values, "")          # set up already: as it is
    assert lift_place.at_point(c, values, target(c, values, 10.0)).use is not None


@pytest.mark.parametrize("edge", [7.3, 19.99, 40.0])
def test_reach_finds_the_edge(edge):
    got = lift_place.reach(lambda r: 2.0 <= r <= edge, 40.0)
    assert got == pytest.approx(edge, abs=0.05)


def test_reach_none():
    assert lift_place.reach(lambda r: False, 40.0) is None
    assert lift_place.reach(lambda r: True, 0.0) is None
