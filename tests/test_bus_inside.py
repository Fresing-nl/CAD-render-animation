"""The inside of a bus (task 0888e): four kinds of seats people really fit on, who is in it, what hangs from the ceiling, what a coach has."""
from __future__ import annotations

SECS = 36      # until a run has recorded it (task 1022)

import bpy  # noqa: F401  (before mathutils)
import numpy as np
import pytest

from fresing_render.core import props_detail as P, vehicles as V
from fresing_render.core.vehicles import bus_frame as F, kit, modular
from fresing_render.core.vehicles.bus_inside import people as Q
from fresing_render.core.vehicles.bus_inside.cab import WHEEL
from fresing_render.core.vehicles.bus_inside.seats import Y

TYPES = ("articulated", "city", "coach", "double_city", "double_coach", "old_city", "old_coach", "regional")


def lay(t, **choices):
    sp = V.new("bus", design="bus_" + t, seed=3)
    return F.FRAME.layout(V.change(sp, **choices) if choices else sp)


def of(pieces, *ids):
    return [p for p in pieces if p.module.id in ids]


def body(who, n=10):
    """Its points, the soles, the middle of its hands."""
    got = Q.figure(who, n)
    pose, k, hip = Q.bones(who)
    sk, hands = P.skeleton(pose), []
    pts = np.concatenate([r.reshape(-1, 3) for _m, r in got])
    raw = sk["l_foot"][0][2] * k
    up = pts[:, 2].min() - (raw - P.ANKLE_H * k) if hip is None else hip[1] - .91 * k
    for s in "lr":
        h = (np.array(sk[s + "_hand"][0]) * .4 + np.array(sk[s + "_hand"][2]) * .6) * k
        hands.append(np.array([-h[1] + (hip[0] if hip else 0), h[0], h[2] + up]))
    return pts, min(r[..., 2].min() for m, r in got if m.startswith("shoes")), hands


def test_every_bus_has_the_seats_that_suit_it():
    usual = {t: lay(t).seat.id for t in TYPES}
    assert usual == {"articulated": "city", "city": "city", "double_city": "city", "regional": "regional", "coach": "travel", "double_coach": "travel", "old_city": "bench", "old_coach": "bench"}
    assert {m.id for m in F.modules("seat")} == {"city", "regional", "travel", "bench"}
    assert "bench" not in [o.id for o in F.FRAME.field({"design": "bus_city"}, "seat").options]


@pytest.mark.parametrize("who", range(Q.SEATED))
def test_who_sits_sits_on_the_seat_with_both_feet_on_the_floor(who):
    pts, sole, hands = body(who)
    assert abs(sole) < .006 and pts[:, 2].min() > -.006
    under = pts[(pts[:, 0] < -.30) & (abs(pts[:, 1]) < .2)]           # the cushion is .45 high, the back's hollow at x = -.56 (a little pressed in)
    assert .40 < under[:, 2].min() < .47 and -.68 < pts[:, 0].min() < -.55
    assert pts[:, 0].max() < .26 and np.abs(pts[:, 1]).max() < .245   # not through the row before, not into the neighbour
    assert all(.55 < h[2] < 1.15 for h in hands)


def test_who_stands_reaches_the_rail_and_the_driver_the_wheel():
    for who in range(10, 10 + Q.STANDING):
        pts, sole, hands = body(who)
        assert abs(sole) < .02 and hands[0][2] > 1.70 and .28 < hands[0][1] < .42
    pts, _sole, hands = body(Q.DRIVER)
    for h, y in zip(hands, (.225, -.225)):
        assert np.linalg.norm(h - [WHEEL[0] - .01, y, WHEEL[2]]) < .06


def test_who_is_in_it():
    n = {p: len(of(lay("city", people=p).pieces(), "person")) for p in ("none", "driver", "some", "half", "full")}
    seats = 2 * len(lay("city").rows)
    assert n["none"] == 0 and n["driver"] == 1 and 1 < n["some"] < n["half"] < seats < n["full"] - 1
    a, b = (([(p.v.who, p.at) for p in of(lay("city", people="half").pieces(), "person")]) for _ in "ab")
    assert a == b                                                     # the same people in the same bus
    assert not [p for p in of(lay("coach", people="full").pieces(), "person") if 10 <= p.v.who < 20]          # nobody stands in a coach
    for t in TYPES:
        q = lay(t, people="full")
        who = of(q.pieces(), "person")
        places = {(round(r.x, 3), round(r.side * y, 3), r.z) for r in q.rows for y in Y}
        assert len([p for p in who if p.v.who < Q.SEATED]) == len(places)
        assert sum(p.v.who == Q.DRIVER for p in who) == 1


def test_the_driver_sits_on_the_other_side_where_traffic_drives_on_the_left():
    for t, y in (("right", 1), ("left", -1)):
        p, = of(lay("city", traffic=t, people="driver").pieces(), "person")
        assert p.at[1] * y > .5


def test_what_a_coach_has_and_a_city_bus_not():
    a, b = {p.module.id for p in lay("coach").pieces()}, {p.module.id for p in lay("city").pieces()}
    assert {"rack", "curtain", "screens"} <= a and not {"pole", "shield"} & a
    assert {"pole", "shield", "screens"} <= b and not {"rack", "curtain", "step"} & b
    assert "curtain" not in {p.module.id for p in lay("coach", curtains="none").pieces()}
    assert {p.v.what for p in of(lay("city").pieces(), "pole")} == {"reader", "button"}


def test_a_table_corner_has_two_rows_that_look_at_one_another():
    one, two = lay("coach", inside=("toilet",)), lay("coach", inside=("toilet", "table"))
    assert not two.clashes
    rows = [r for r in two.rows if r.thing]
    assert [r.way for r in rows] == [-1, 1] and one.seats - 6 <= two.seats <= one.seats
    put = next(p for p in two.puts if p.thing.id == "table")
    for r in rows:
        a, b = sorted((r.x, r.x - r.way * .76))
        assert put.at[0] - put.length - 1e-3 <= a and b <= put.at[0] + 1e-3
    assert abs(rows[0].x - rows[1].x) > .40                           # room for eight feet


@pytest.mark.parametrize("t", TYPES)
def test_nothing_is_inside_out_and_the_head_room_stays(t):
    """A plate drawn the wrong way round or in the wrong plane is not seen: the cab's wall, the toilet (both happened)."""
    q, seen = lay(t, people="none"), set()
    for p in q.pieces():
        if p.kind not in ("inside", "seat") or p.key in seen:
            continue
        seen.add(p.key)
        for part in modular.model_of(p, "close", False, F.BUDGET).parts:
            X = part.V[part.T]
            c, n = X - part.V.mean(0), np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0])
            assert np.abs(n.sum(0)).max() > 1e-5 or np.einsum("ij,ij->", c[:, 0], np.cross(c[:, 1], c[:, 2])) > -1e-9, (p.module.id, part.name)
        if p.module.id in ("rack", "screens", "aisle") and p.v.style != "coach":
            low = [part.V[np.abs(part.V[:, 1]) < .30][:, 2] for part in modular.model_of(p, "close", False, F.BUDGET).parts]
            low = [z.min() for z in low if len(z)]
            assert not low or min(low) - p.v.floor_z > min(1.75, p.v.ceiling - .06), p.module.id


def test_the_ceiling_is_a_lamp_in_every_section_and_level():
    for lv in ("close", "near", "light"):
        for p in of(lay("double_city").pieces(), "aisle"):
            m = modular.model_of(p, lv, False, F.BUDGET)
            assert [q.name for q in m.lamps] == ["inside"] and {q.lamp for q in m.parts if q.name == "CEILING LIGHT"} == {"inside:face"}
    q = lay("double_city")
    assert {round(p.v.floor_z, 2) for p in of(q.pieces(), "aisle")} == {q.level.floor, q.level.upper}


def test_rest_is_clamped_to_both_posts_and_every_bottle_has_a_pipe_union():
    for power in ("gas", "hydrogen"):
        q = lay("city", power=power)
        for key, name, count in (("wheelchair", "REST CLAMP", 4), ("bottle_room", "PIPE UNION", 5)):
            piece = of(q.pieces(True), key)[0]
            m = modular.model_of(piece, "close", False, F.BUDGET)
            mounts = [p for p in m.parts if p.name == name]
            assert len(mounts) == count
            for contact in (("GRAB POLE", "WHEELCHAIR REST PANEL") if key == "wheelchair" else ("GAS PIPE", "BOTTLE VALVE")):
                assert all(any(np.all(a.V.min(0) <= b.V.max(0)) and np.all(a.V.max(0) >= b.V.min(0))
                               for b in m.parts if b.name == contact) for a in mounts)
