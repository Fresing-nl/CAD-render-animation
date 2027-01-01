"""What is built on a chassis van (task 0887e): every choice draws at every level within its limits, is as large as it says, clears the cab, moves
on its hinge, and says where a load stands."""
from __future__ import annotations

SECS = 112      # until a run has recorded it (task 1022)

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                                # noqa: E402
from fresing_render.core.vehicles import kit, looks, modular, van_frame as F   # noqa: E402

LOW = ("low", "parcel")
BODIES = ("flat", "tipper", "box", "reefer", "low", "parcel", "curtain", "glass", "service", "cherry", "recovery", "beaver", "road_works", "refuse", "gritter", "food")
LEVELS = ("close", "near", "light")


def van(body, form=None, length=None, **own):
    form = form or ("platform" if body in LOW else "chassis")
    m = F.module("body", body)
    length = length or ("l4" if m.length[3] > 3.6 else "l3")
    sp = V.new("van", design="van_large", seed=3, form=form, length=length, body=body, drive="front" if form == "platform" else "twin")
    return V.change(sp, **{k if k.startswith("at_") else "body_" + k: x for k, x in own.items()}) if own else sp


def piece(sp, i=None):
    return next(p for p in F.FRAME.layout(sp).pieces() if (p.module.id == i if i else p.kind == "body"))


def states(i):
    fields = F.module("body", i).fields
    return [{}] + [{f.id: o.id} for f in fields if f.sort == "one" for o in f.options] + [{f.id: x} for f in fields if f.sort == "number" for x in (f.lo, f.hi)]


def model(sp, level="near", i=None):
    return modular.model_of(piece(sp, i), level, False, F.BUDGET)


def test_all_of_them_are_there():
    assert {m.id for m in F.modules("body")} == {*BODIES, "classic_bed"}


@pytest.mark.parametrize("i", BODIES)
def test_every_choice_draws_as_large_as_it_says(i):
    for own in states(i):
        sp = van(i, **own)
        assert V.problems(sp) == [], own
        lay, p, count = F.FRAME.layout(sp), piece(sp), []
        for level in LEVELS:
            m = modular.model_of(p, level, False, F.BUDGET)
            n = kit.triangles(m.parts)
            count.append(n)
            assert 0 < n <= F.BUDGET["body"][LEVELS.index(level)], (own, level, n)
            assert {q.mat for q in m.parts} <= set(looks.KEYS)
            P = np.concatenate([q.V for q in m.parts])
            assert np.isfinite(P).all()
            if level != "light":
                lo, hi = P.min(0), P.max(0)
                assert hi[2] <= p.module.high(p.v) + .03 and max(hi[1], -lo[1]) * 2 <= p.module.width(p.v) + .03, (own, level, hi, p.module.high(p.v), p.module.width(p.v))
                assert -lo[0] <= p.v.length + p.module.reach(p.v) + .09, (own, level, -lo[0] - p.v.length)
                assert lo[2] >= -lay.floor - .02, (own, "under the road", lo[2])
                for q in m.parts:                                         # what reaches forward goes over the cab, never through it
                    over = q.V[q.V[:, 0] > .035]
                    assert not len(over) or over[:, 2].min() + lay.floor > lay.roof.high + lay.up - .03, (own, q.name)
        assert count[0] >= count[1] >= count[2], (own, count)
        assert 12 * len(m.boxes) + sum(len(q.T) for q in m.far) <= F.FAR["body"], own


@pytest.mark.parametrize("i", BODIES)
def test_more_posts_on_a_longer_body_never_a_stretched_one(i):
    m, p = F.module("body", i), piece(van(i))
    if m.length[1] - m.length[0] < 1.5:
        return
    a, b = (len(m.make(modular.Values(m, {**p.v._got, "length": x, "bed": x}, "near")).parts) for x in m.length[:2])
    assert b > a


MOVES = (("flat", {"sides": "open"}, "side_l1"), ("tipper", {"pose": "rear"}, "tip"), ("tipper", {"pose": "left"}, "tip"), ("box", {"open": "rear"}, "rear_door_l"), ("service", {"open": "all"}, "rear_door_l"),
         ("cherry", {"pose": "up"}, "basket"), ("recovery", {"pose": "down"}, "bed"), ("beaver", {"ramps": "down"}, "ramp_l"), ("road_works", {"board": "up"}, "board"), ("refuse", {"pose": "tipped"}, "tip"))


@pytest.mark.parametrize("i,own,node", MOVES, ids=lambda x: str(x)[:20])
def test_what_moves_is_a_part_with_a_hinge(i, own, node):
    shut, open_ = (model(van(i, **o)) for o in ({}, own))
    nodes = {q.node for m in (shut, open_) for q in m.parts}
    assert node in nodes, (i, sorted(nodes))
    at = [np.concatenate([q.V for q in m.parts if q.node == node]).mean(0) for m in (shut, open_)]
    assert np.linalg.norm(at[1] - at[0]) > .3
    for q in open_.parts + shut.parts:
        assert q.node == "body" or q.node in {**shut.doors, **open_.doors} or i == "tipper", q.node


def test_the_basket_stays_level_and_goes_high():
    m = model(van("cherry", pose="up"), "close")
    floor = np.concatenate([q.V for q in m.parts if q.name == "BASKET FLOOR"])
    assert np.ptp(floor[:, 2]) < .035 and floor[:, 2].min() + .7 > 6.5          # a man on it works two metres higher
    legs = np.concatenate([q.V for q in m.parts if q.name == "LEG FOOT"])
    assert abs(legs[:, 2].min() + F.FRAME.layout(van("cherry", pose="up")).floor) < .05


def test_a_bed_and_ramps_come_down_to_the_road():
    for i, own, name in (("recovery", {"pose": "down"}, "BED TOE"), ("beaver", {"ramps": "down"}, "RAMP BEAM"), ("low", {"open": "rear", "ramp": "yes"}, "RAMP")):
        sp = van(i, **own)
        z = min(q.V[:, 2].min() for q in model(sp, "close").parts if q.name.startswith(name))
        assert abs(z + F.FRAME.layout(sp).floor) < .09, (i, z)


def test_the_bin_empties_into_the_tub():
    down, up = (model(van("refuse", pose=p), "close") for p in ("bin", "empty"))
    a, b = (np.concatenate([q.V for q in m.parts if q.name == "BIN RIM"]) for m in (down, up))
    e = min(q.V[:, 0].min() for q in up.parts if q.name == "TUB REAR")
    assert a[:, 0].max() < e and b[:, 0].mean() > e                              # its mouth is over the tub
    wheels = [np.concatenate([q.V for q in m.parts if q.name == "BIN WHEEL"])[:, 2].mean() for m in (down, up)]
    assert wheels[1] > b[:, 2].mean() and wheels[0] < a[:, 2].mean()


def test_a_van_at_work_is_no_van_on_the_road():
    for i, own in (("tipper", {"pose": "rear"}), ("cherry", {"pose": "up"}), ("recovery", {"pose": "down"}), ("refuse", {"pose": "empty"}), ("road_works", {"board": "up"})):
        a, b = F.FRAME.layout(van(i)), F.FRAME.layout(van(i, **own))
        assert not a.standing and b.standing
        assert b.size().height > a.size().height or b.size().rear < a.size().rear


def test_a_nose_over_the_cab_needs_its_height():
    with pytest.raises(ValueError, match="above the cab"):
        V.change(van("box", over="yes"), body_height=1.80, body_over="yes")


@pytest.mark.parametrize("i", ("flat", "glass", "recovery", "beaver", "road_works"))
def test_the_floor_says_where_a_load_stands(i):
    sp = van(i)
    lay, m = F.FRAME.layout(sp), model(van(i))
    f = lay.load_floor()
    assert f.front > f.rear and .7 < f.width < 2.4 and f.strong and f.each > 0
    assert all(f.rear <= x <= f.front and abs(y) < f.width / 2 for x, y in f.strong), i
    x, z = lay.body_front, lay.floor
    for a, b in f.strong[:4]:
        near = [q for q in m.parts if q.V[:, 0].min() + x - .4 <= a <= q.V[:, 0].max() + x + .4 and q.V[:, 1].min() - .1 <= b <= q.V[:, 1].max() + .1 and abs(q.V[:, 2].max() + z - f.z) < .06]
        assert near, (i, a, b, f.z)


@pytest.mark.parametrize("i", ("flat", "tipper", "box", "reefer", "low", "curtain"))
def test_loads_lie_inside(i):
    half = F.module("body", i).width(piece(van(i)).v) / 2
    for o in {f.id: f for f in F.module("body", i).fields}["cargo"].options:
        p = piece(van(i, cargo=o.id))
        for q in modular.model_of(p, "near", False, F.BUDGET).parts:
            if q.name.startswith(("LOAD S", "LOAD G", "LOAD A", "PALLET", "GOODS", "PIPE")) and q.name not in ("LOAD STRAP",):
                assert q.V[:, 0].min() >= -p.v.length - .02 and q.V[:, 0].max() <= .01 and np.abs(q.V[:, 1]).max() <= half, (i, o.id, q.name)


def test_a_tail_lift_and_a_plough_go_with_the_body():
    for i in ("box", "curtain", "flat", "low"):
        sp = van(i, at_rear=["tail_lift"])
        assert V.problems(sp) == [] and sp["body"] == i
        lift = model(sp, "close", "tail_lift")
        assert min(q.V[:, 2].min() for q in lift.parts) > (.10 if i != "low" else -.03)
    flat = V.change(van("box", at_rear=["tail_lift"]), at_rear=[["tail_lift", {"pose": "ground"}]])
    P = np.concatenate([q.V for q in model(flat, "close", "tail_lift").parts if q.name.startswith("LIFT PLATFORM")])
    assert P[:, 2].min() < .08 and F.FRAME.layout(flat).size().rear < F.FRAME.layout(van("box")).size().rear - 1.3
    with pytest.raises(ValueError, match="low floor"):
        van("low", at_rear=["tail_lift_under"])
    for pose, z in (("up", .30), ("down", .0)):
        sp = van("gritter", at_front=[["plough", {"pose": pose}]])
        p = piece(sp, "plough")
        low = min(q.V[:, 2].min() for q in modular.model_of(p, "close", False, F.BUDGET).parts) + p.at[2]
        assert abs(low - z) < .09, (pose, low)
        assert F.FRAME.layout(sp).size().width >= 2.2


def test_a_crew_cab_takes_the_shorter_bed():
    a, b = (F.FRAME.layout(van("flat", form=f)) for f in ("chassis", "chassis_crew"))
    assert b.bed < a.bed - .2 and b.body_front < a.body_front


def test_a_truck_bodys_own_size_did_not_change():
    from fresing_render.core.vehicles import truck_frame as T
    for i, w in (("box", 2.55), ("reefer", 2.60), ("drop_side", 2.55)):
        sp = V.change(V.new("truck", design="truck_long_round", seed=3), body=i)
        p = next(p for p in T.FRAME.layout(sp).pieces() if p.kind == "body")
        assert abs(p.module.width(p.v) - w) < .06, i


@pytest.mark.parametrize("i,own", (("flat", {"sides": "open"}), ("tipper", {"pose": "left"}), ("tipper", {"pose": "right"})))
def test_a_side_that_hangs_down_clears_the_twin_tyres(i, own):
    for w in (2.0, 2.10):
        sp = van(i, width=w, **own)
        lay, wheels = F.FRAME.layout(sp), [(q.V + np.array(p.at)) for p in F.FRAME.layout(sp).pieces() if p.kind == "wheel" for q in modular.model_of(p, "near", False, F.BUDGET).parts if q.name == "TYRE"]
        tyre, top = max(q[:, 1].max() for q in wheels), max(q[:, 2].max() for q in wheels)
        side = [np.abs(q.V[q.V[:, 2] + lay.floor < top + .1][:, 1]).min() for q in model(sp).parts if q.name == "DROP SIDE" and np.ptp(q.V[:, 1]) < .5 and q.V[:, 2].min() + lay.floor < top + .1]
        assert side and min(side) >= tyre, (w, min(side), tyre)


@pytest.mark.parametrize("i", ("box", "reefer"))
def test_the_step_of_a_side_door_clears_the_rear_wheels(i):
    for length in ("l3", "l4"):
        sp = van(i, length=length, side_door="both")
        front = max((q.V[:, 0] + p.at[0]).max() for p in F.FRAME.layout(sp).pieces() if p.kind == "wheel" and p.at[0] < -1 for q in modular.model_of(p, "near", False, F.BUDGET).parts)
        step = min((q.V[:, 0] + piece(sp).at[0]).min() for q in model(sp).parts if q.name in ("DOOR STEP", "STEP SIDE"))
        assert step > front + .05, (length, step, front)
