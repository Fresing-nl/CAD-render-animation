"""What must work as an engineer sees it on the closed bodies (task 0893b, round 2): the catering bridge clear of the cab at every lift, sides that fold up, the stage in its order,
ramps an animal can walk, loads and shelves that do not stand in a wall or a post."""
from __future__ import annotations

SECS = 34      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core.vehicles import truck_frame as F                    # noqa: E402
from fresing_render.core.vehicles.bodies import _places as S, catering, livestock, stage     # noqa: E402
from test_body_detail import body                                            # noqa: E402
from test_closed_more import truck, values                                   # noqa: E402


def points(parts, *names):
    P = [p.V for p in parts if p.name in names]
    assert P, names
    return np.concatenate(P)


def spans(parts, name, axis):
    return [(p.V[:, axis].min(), p.V[:, axis].max()) for p in parts if p.name == name]


@pytest.mark.parametrize("up", (0.1, .4, .8, 1.1, 1.3, 1.5, 2.0, 3.0))
def test_the_bridge_comes_down_only_above_the_cab(up):
    sp = truck("catering", open="all", up=up, bridge="yes")
    v, parts = values(sp), body(sp, "near").parts
    P = np.concatenate([p.V for p in parts if p.name.startswith("BRIDGE")])
    if up < catering.bridge_clears(v):
        assert P[:, 0].max() < .20                                           # upright, in the air between the body and the cab
    else:
        assert P[:, 0].max() > .9
        over = P[P[:, 0] > .20]
        assert over[:, 2].min() > v.cab_roof - v.frame_z + .02               # over the cab and what stands on it


def test_the_bridge_can_be_drawn_in():
    far = lambda out: max(p.V[:, 0].max() for p in body(truck("catering", open="all", up=2.0, bridge="yes", bridge_out=out), "near").parts if p.name == "BRIDGE BUMPER")     # noqa: E731
    assert far(100) - far(0) > .7


PANELS = ("BOX WALL", "SWING WALL", "SIDE PANEL")


@pytest.mark.parametrize("swing", range(0, 101, 10))
def test_a_side_that_folds_up_stays_out_of_the_roof_and_the_load(swing):
    sp = truck("beverage", look="swing", open="all", swing=swing, rear="wall", cargo="crates")
    parts = body(sp, "near").parts
    load = max(np.abs(p.V[:, 1]).max() for p in parts if p.name == "CRATES")
    for p in parts:
        if p.name in PANELS and np.ptp(p.V[:, 0]) > 3:
            assert np.abs(p.V[:, 1]).min() > load - .01, (swing, p.node)


def test_the_stage_opens_roof_then_floor_then_leaf():
    f = lambda p: stage.shares(values(truck("stage", open="set", set_by=p)))                                              # noqa: E731
    way = [f(p) for p in range(0, 101, 5)]
    assert way[0] == (0, 0, 0) and way[-1] == (1, 1, 1)
    for roof, floor, leaf in way:
        assert (floor == 0 or roof == 1) and (leaf == 0 or floor == 1)
    assert stage.shares(values(truck("stage"))) == (0, 0, 0)


@pytest.mark.parametrize("deep", ("one", "two"))
def test_the_stage_stands_on_its_legs_and_its_things_on_the_boards(deep):
    parts = body(truck("stage", open="set", deep=deep), "close").parts
    legs = max(e for _a, e in spans(parts, "STAGE LEG", 2))
    under = [p.V[:, 2].min() for p in parts if p.name.startswith(("STAGE FLOOR", "STAGE LEAF", "STAGE FRAME")) and np.ptp(p.V[:, 2]) < .2]
    assert min(abs(legs - z) for z in under) < .012
    top = max(e for _a, e in spans(parts, "STAGE PODIUM", 2))
    assert abs(points(parts, "MONITOR")[:, 2].min() - top) < .006


@pytest.mark.parametrize("i, own", (("livestock", dict(open="rear")), ("horse_box", dict(open="ramp")), ("horse_box", dict(open="ramp", ramp_at="side"))))
def test_a_ramp_is_no_steeper_than_twenty_degrees(i, own):
    sp = truck(i, **own)
    v, parts = values(sp), body(sp, "near").parts
    lip, ax = points(parts, "RAMP TOE LIP"), 1 if own.get("ramp_at") == "side" else 0
    assert abs(lip[:, 2].min() + v.frame_z) < .02                            # its end lies on the road
    F_ = points(parts, "RAMP FLOOR")
    lo, hi = F_[F_[:, 2].argmin()], F_[F_[:, 2].argmax()]
    assert math.degrees(math.atan2(hi[2] - lo[2], abs(hi[ax] - lo[ax]))) < 20.5
    assert livestock.reach(v) > 2 if i == "livestock" else True


@pytest.mark.parametrize("cargo", ("cages", "pallets"))
def test_a_load_does_not_stand_in_the_wall_between_two_rooms(cargo):
    parts = body(truck("reefer", open="rear", rooms="two", cargo=cargo, length=7.2), "near").parts
    a, e = min(q[0] for q in spans(parts, "COLD WALL", 0)), max(q[1] for q in spans(parts, "COLD WALL", 0))
    name = "CAGE BASE" if cargo == "cages" else "CARTONS"
    got = spans(parts, name, 0)
    assert len(got) >= 3 and all(p > e or q < a for p, q in got)


def test_parcels_lie_between_the_posts():
    parts = body(truck("parcel", open="all"), "close").parts
    posts = [(p.V.min(0), p.V.max(0)) for p in parts if p.name == "SHELF POST"]
    for q in (p for p in parts if p.name in ("PARCELS", "TOTE")):
        lo, hi = q.V.min(0), q.V.max(0)
        assert not any((np.minimum(hi, b) - np.maximum(lo, a) > .003).all() for a, b in posts)


def test_what_is_left_of_a_rail_ends_where_the_rail_ends():
    assert S.spans(.1, 1.6, [(2.4, 3.0, 0, 1)], 0, 1) == [(.1, 1.6)]         # (an opening further on made it longer)
    assert S.spans(.1, 1.6, [(1.0, 3.0, 0, 1)], 0, 1) == [(.1, .94)]


@pytest.mark.parametrize("use", ("food", "market"))
def test_the_customers_stand_at_the_right_height(use):
    sp = truck("food_truck", open="all", kind=use)
    v, parts = values(sp), body(sp, "near").parts
    stand = points(parts, "LANDING")[:, 2].max()
    assert .35 < stand + v.frame_z < .50
    assert 1.05 < points(parts, "ORDER SHELF")[:, 2].max() - stand < 1.15


def test_every_body_still_has_its_version():
    got = {i: F.module("body", i).version for i in ("curtain", "beverage", "livestock", "reefer", "catering", "stage")}
    assert got == {"curtain": 4, "beverage": 4, "livestock": 4, "reefer": 3, "catering": 1, "stage": 1}
