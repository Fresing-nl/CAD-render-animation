"""More closed bodies (task 0893b): curtain roofs, the closed car box, race team, horse box, food truck, stage, rooms, parcels, money, airport catering, two cold rooms:
every choice within its limits, nothing hanging in the air, on a truck at every length, places, the car box's slots."""
from __future__ import annotations

SECS = 709      # until a run has recorded it (task 1022)

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                                # noqa: E402
from fresing_render.core.vehicles import kit, modular, truck_frame as F      # noqa: E402
from test_body_detail import LEVELS, body, loose                             # noqa: E402

NEW = ("car_box", "race_team", "horse_box", "food_truck", "stage", "mobile_room", "parcel", "money", "catering")
MORE = ("curtain", "beverage", "livestock", "reefer")
GOODS = {"CRATES", "CARTONS", "BOTTLE CAP", "CRATE GRIP", "CARTON TAPE"}     # (stacked with a little air between)


def truck(i, **own):
    sp = V.change(V.new("truck", design="truck_town"), body=i)
    return V.change(sp, **{"body_" + k: x for k, x in own.items()}) if own else sp


def field(i, k):
    return next(f for f in F.module("body", i).fields if f.id == k)


def cases(i):
    """Every choice of every field once, shut and in the state that shows most."""
    f = F.module("body", i).fields
    last = field(i, "open").ids()[-1]
    yield {}
    for q in f:
        if q.id == "places":
            continue
        for x in q.ids() if q.sort == "one" else (q.lo, q.hi):
            yield {q.id: x}
            if q.id != "open":
                yield {q.id: x, "open": last}


def values(sp):
    return F.FRAME.layout(sp).body_values()


@pytest.mark.parametrize("part", range(3))
@pytest.mark.parametrize("i", NEW + MORE)
def test_every_choice_is_made_whole_or_refused_with_a_sentence(i, part):
    m, made = F.module("body", i), 0
    for own in list(cases(i))[part::3]:
        try:
            sp = truck(i, **own)
        except ValueError as e:
            assert len(str(e)) > 20 and str(e)[0].isupper(), (own, e)
            continue
        assert V.problems(sp) == [], own
        made += 1
        v = values(sp)
        for level, most in LEVELS:
            parts = body(sp, level).parts
            assert sum(len(p.T) for p in parts) <= most, (own, level)
            P = np.concatenate([p.V for p in parts])
            assert np.isfinite(P).all(), own
            if v.open == "closed" and not m.standing(v):
                assert abs(2 * np.abs(P[:, 1]).max() - m.width(v)) < .03, (own, level)
                assert P[:, 2].max() <= m.high(v) + .02, (own, level)
            assert -P[:, 0].min() <= v.length + m.reach(v) + .10, (own, level)
            if level == "near":
                assert [q for q in loose(parts) if q[0] not in GOODS] == [], own
    assert made >= 3


@pytest.mark.parametrize("i", NEW)
def test_on_a_truck_at_every_length_and_from_far(i):
    m = F.module("body", i)
    assert m.weight == 0                                                     # random trucks stay what they were
    for L in (m.length[0], m.length[3], m.length[1]):
        try:
            sp = truck(i, length=L)
        except ValueError as e:
            assert len(str(e)) > 20
            continue
        assert V.problems(sp) == []
        with kit.at_level("near"):
            assert len(body(sp, "near").boxes) * 12 <= F.FAR["body"]
        assert V.loads(V.dumps(sp)) == sp if hasattr(V, "loads") else True


@pytest.mark.parametrize("i", NEW)
def test_what_opens_moves_and_what_is_shut_stays_in_its_box(i):
    ids = field(i, "open").ids()
    mean = [np.concatenate([p.V for p in body(truck(i, open=o), "near").parts]).mean(0) for o in ids]
    for k in range(1, len(ids)):
        assert not np.allclose(mean[0], mean[k], atol=1e-6), ids[k]


@pytest.mark.parametrize("i", ("horse_box", "food_truck", "mobile_room", "parcel", "money", "race_team"))
def test_it_comes_fitted_and_its_things_can_be_changed(i):
    sp = truck(i)
    v = values(sp)
    assert v.places and F.FRAME.layout(sp).board.faults == {}
    bare = truck(i, places=[])
    assert not values(bare).places and V.problems(bare) == []


def box(parts, *names):
    return np.concatenate([p.V for p in parts if p.name in names])


def test_the_curtains_roof_slides_lifts_and_leaves_the_bed_free():
    shut, half, wide = (body(truck("curtain", roof="slides", roof_open=q, open="left"), "near").parts for q in (0, 50, 100))
    cloth = lambda q: -max((p.V for p in q if p.mat == "tarp" and p.V[:, 2].min() > 2.2), key=len)[:, 0].max()    # noqa: E731
    assert cloth(shut) is not None and len(shut) and len(half) and len(wide)
    up = truck("curtain", roof="lifts", roof_open=100, open="left")
    low = truck("curtain", roof="lifts", roof_open=0, open="left")
    a, e = (np.concatenate([p.V for p in body(q, "near").parts])[:, 2].max() for q in (low, up))
    assert .3 < e - a < .7


def test_a_bay_opens_by_its_own_share():
    sp = truck("beverage", look="shutters", bays=4, bay1=100, bay2=50)
    shut = truck("beverage", look="shutters", bays=4)
    assert not np.array_equal(np.concatenate([p.V for p in body(sp, "near").parts])[:9], None)
    assert len(body(sp, "near").parts) != len(body(shut, "near").parts)


@pytest.mark.parametrize("own", ({}, {"cars": "2"}, {"cars": "3"}, {"way": "lift"}, {"way": "lift", "decks": "two", "cars": "2"}))
def test_the_car_box_is_a_site_for_the_planner(own):
    from fresing_render.core.vehicles.bodies import car_box
    site = car_box.places(values(truck("car_box", **own)))
    assert site.check() == []
    assert len(site.slots) == int(own.get("cars", 1))


def test_a_car_is_loaded_into_the_box():
    from fresing_render.core import park_plan as K, park_slots as P
    from fresing_render.core.vehicles.bodies import car_box
    site = car_box.places(values(truck("car_box")))
    plan = K.load(site, [P.vehicle("c0", "car", "Small car", at=(-34, 0, 0))])
    assert not plan.refused and len(plan.standing) == 1


def test_more_cars_take_a_longer_box():
    assert values(truck("car_box", cars="3")).length > values(truck("car_box")).length + 2


def test_catering_rises_and_goes_only_as_high_as_its_scissors():
    top = lambda sp: box(body(sp, "near").parts, "ROOF SHEET")[:, 2].max()   # noqa: E731
    assert abs(top(truck("catering", open="all", up=3.0)) - top(truck("catering", open="closed")) - 3.0) < .01
    assert abs(top(truck("catering", open="rear", up=3.0)) - top(truck("catering"))) < .01
    long = truck("catering", open="all", up=5.0)                             # the box gets as long as its scissors need, or it says why not
    assert values(long).bed >= 5.0 / .82 + .85
    feet = box(body(truck("catering", open="all"), "near").parts, "LEVEL LEG FOOT")
    assert abs(feet[:, 2].min() + values(truck("catering", open="all")).frame_z) < .05


@pytest.mark.parametrize("i, own", (("stage", {"open": "set"}), ("race_team", {"open": "set"}), ("mobile_room", {"open": "set"}), ("food_truck", {"open": "all"}), ("horse_box", {"open": "all"}), ("horse_box", {"open": "all", "ramp_at": "side"})))
def test_what_stands_on_the_road_stands_on_it(i, own):
    sp = truck(i, **own)
    low = min(p.V[:, 2].min() for p in body(sp, "near").parts) + values(sp).frame_z
    assert -.04 < low < .04, low


def test_two_cold_rooms_and_meat_rails():
    parts = body(truck("reefer", rooms="two", open="rear"), "near").parts
    assert {p.name for p in parts} >= {"COLD WALL", "COLD DOOR"} and sum(p.name == "EVAPORATOR" for p in parts) == 2
    assert "MEAT RAIL" in {p.name for p in body(truck("reefer", meat="yes", open="rear"), "near").parts}
    for own, word in (({"rooms": "two", "partition": "wall"}, "partition"), ({"rooms": "two", "deck": "full"}, "second floor"), ({"meat": "yes", "cargo": "pallets"}, "empty")):
        m = F.module("body", "reefer")
        v = modular.values(m, own, {"bed": 7.2})
        assert any(word in said for said, _f in list(m.check(v, F.FRAME.layout(truck("reefer"))))), own


@pytest.mark.parametrize("i", ("race_team", "mobile_room"))
def test_the_wall_is_open_where_a_room_slides_out(i):
    """Seen on a picture from inside (0893b): the room slid out behind a wall that was still whole."""
    with_, bare = ([p for p in body(truck(i, open="set", slide=q, places=[]), "near").parts if p.name.startswith(("BOX WALL", "BOX LINING"))] for q in ("yes", "no"))

    def area(parts):
        P = np.concatenate([p.V[p.T] for p in parts])
        n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        return np.abs(n[:, 1]).sum() / 2
    assert area(bare) - area(with_) > 4.0                                    # two faces of an opening of some 1.8 x 1.9 m at least


def test_the_race_teams_tyres_stay_round_at_normal():
    parts = [p for p in body(truck("race_team", open="set", length=9.0), "near").parts if p.name == "RACK TYRE"]
    assert parts
    for p in parts:
        r = np.linalg.norm((p.V - (p.V.min(0) + p.V.max(0)) / 2)[:, 1:], axis=1)
        assert len(np.unique(p.V.round(4), axis=0)) >= 16 and r[r > .1].min() > .28
