"""Task 1017a: the room of a cab as numbers, the slots in it, and the parts that grow in them – over all sizes, driven from the left and from the right."""

SECS = 178      # until a run has recorded it (task 1022)
import os
import sys

import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core.vehicles import cab_kit as K, cab_room as R, kit, looks, modular
from fresing_render.core.vehicles.kit import Model, rbox

ALL = [(c.id, s.id) for c in K.cabs().values() for s in c.sizes]
BOTH = [(k, s, d) for k, s in ALL for d in ("left", "right")]


def shape(m, slot, kind, size, drive):
    v = R.values_at(m, R.places(R.room(kind, size, drive))[slot], R.room(kind, size, drive)).at("full", False)
    return m.make(v)


def test_there_are_nineteen_sizes_and_each_has_a_room():
    assert len(ALL) >= 19
    for k, s in ALL:
        assert R.room(k, s).says["floor"] > .5


@pytest.mark.parametrize("kind,size,drive", BOTH)
def test_numbers_of_a_room(kind, size, drive):
    """What a person needs in it: the head under the roof, the feet on the floor, the hands at the wheel, the eye behind the glass."""
    r = R.room(kind, size, drive)
    side = 1 if drive == "left" else -1
    assert r.hand == side and r.hip[1] * side > .3 and r.passenger[1] * side < -.3
    assert r.floor < r.hip[2] < r.eye[2] < float(r.above(r.eye[0], r.eye[1])) - .08                              # a head over the eye
    assert r.screen_low - .05 < r.eye[2] < r.screen_high + .05                                                    # looks out through the screen
    assert r.back < r.hip[0] - .15 and r.hip[0] + .3 < r.dash < float(r.ahead(0, r.dash_top))
    assert .3 < np.linalg.norm(np.subtract(r.wheel, r.shoulder)) < r.reach + .12
    assert abs(r.hip[1]) + .22 < float(r.across(r.hip[0], r.hip[2]))                                              # the hips between the walls
    assert r.tunnel_half < abs(r.hip[1]) + .3 and r.floor <= r.tunnel_top < r.hip[2] + .35
    assert r.inside(np.array([r.hip, r.eye, r.shoulder, r.passenger])).all()
    d = r.doors["door_fl"]
    assert d["low"] < r.hip[2] < d["high"] and d["rear"] < r.hip[0] + .45 < d["front"] + .3


@pytest.mark.parametrize("kind,size", ALL)
def test_right_is_the_mirror_of_left(kind, size):
    a, b = R.room(kind, size, "left"), R.room(kind, size, "right")
    for n in ("floor", "tunnel_top", "dash", "dash_top", "screen_low", "screen_high", "back", "bunk_z", "hip_high"):
        assert a.says.get(n) == b.says.get(n), n
    for n in ("hip", "eye", "wheel", "passenger", "shoulder"):
        assert np.allclose(np.multiply(a.says[n], (1, -1, 1)), b.says[n], atol=1e-6), n
    assert set(R.places(a)) == set(R.places(b))


@pytest.mark.parametrize("kind", ("town", "old_bonnet", "long_square"))
def test_the_number_is_where_the_lining_is(kind):
    """The numbers against the drawn cab: rays from its middle to the left meet the outside a little beyond the room's wall, the back wall and the roof too."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    size = K.cabs()[kind].sizes[-1].id
    r, ps = R.room(kind, size), K.cab(kind, size, "near").parts
    n = np.cumsum([0] + [len(p.V) for p in ps])
    tree = BVHTree.FromPolygons(np.concatenate([p.V for p in ps]).tolist(), np.concatenate([p.T + k for p, k in zip(ps, n)]).tolist(), all_triangles=True)

    def hits(at, way):
        out, at, way = [], Vector(at), Vector(way)
        while True:
            hit = tree.ray_cast(at, way)[0]
            if hit is None:
                return out
            out.append(hit)
            at = hit + way * 1e-4
    x = r.hip[0]
    for z in (r.floor + .5, r.floor + .9):
        out = hits((x, 0, z), (0, 1, 0))[-1].y
        assert .02 < out - float(r.across(x, z)) < .22, (z, out)
    up = hits((x, .1, r.eye[2]), (0, 0, 1))[-1].z
    assert .02 < up - float(r.above(x, .1)) < .45
    assert min(abs(q.z - r.floor) for q in hits((r.dash - .08, r.passenger[1], r.eye[2]), (0, 0, -1))) < .02


@pytest.mark.parametrize("kind,size", ALL)
def test_places_lie_in_the_cab(kind, size):
    r = R.room(kind, size)
    there = R.places(r)
    assert {"in_dashboard", "in_driver_seat", "in_wheel", "in_pedals", "in_floor", "in_linings", "in_roof", "behind_engine_wall", "behind_door"} <= set(there)
    assert ("in_bunk_low" in there) == bool(r.bunk)
    for i, p in there.items():
        assert p.slot == i and min(p.wide, p.deep, p.high) > .005, (i, p.wide, p.deep, p.high)
        assert set(p.says) <= set(R.ASKS), i
    lo, hi = np.array([[*r.hip]]) - 3, np.array([[*r.hip]]) + 3
    assert all((lo < p.at).all() and (hi > p.at).all() for p in there.values())


@pytest.mark.parametrize("kind,size,drive", BOTH)
def test_parts_stay_in_their_place(kind, size, drive):
    r = R.room(kind, size, drive)
    stands, refused = R.filled(r)
    assert not refused
    for st in stands:
        m = shape(st.part, st.place.slot, kind, size, drive)
        assert R.misplaced(st.part, st.place, r, model=m) == []
        for p in m.parts:
            assert not kit.loops(kit.weld(p.V, p.T)[1]), f"{st.part.id}: {p.name} is open"
            assert p.mat in looks.KEYS and p.name == p.name.upper()
        assert 0 < kit.triangles(m.parts) <= modular.FULL_MOST["inside"]


def test_a_part_grows_by_repeats_and_keeps_what_is_real():
    """The bunk in the narrowest and the widest cab: the slats keep their width, there are more of them."""
    slats = {}
    for k, s in ALL:
        r = R.room(k, s)
        p = R.places(r).get("in_bunk_low")
        if p is not None:
            m, _why = R.choose(p)
            ps = [q for q in m.make(R.values_at(m, p, r).at("full", False)).parts if "SLAT" in q.name]
            slats[round(p.wide, 2)] = {round(float(min(np.ptp(q.V, axis=0)[:2])), 3) for q in ps}, len(ps)
    assert len(slats) > 1
    assert len({min(w) for w, _n in slats.values()}) == 1, slats
    wide = sorted(slats)
    assert slats[wide[0]][1] <= slats[wide[-1]][1]


def test_spread_and_repeats():
    got = R.spread(2.0, [("CLUSTER", .5), ("RADIO", .2)], (.1, .4))
    assert got[0][1] == 0 and abs(got[-1][2] - 2.0) < 1e-6 and all(abs(a[2] - b[1]) < 1e-9 for a, b in zip(got, got[1:]))
    assert {n: round(b - a, 6) for n, a, b in got if n} == {"CLUSTER": .5, "RADIO": .2} and all(b - a <= .4 + 1e-9 for n, a, b in got if not n)
    with pytest.raises(ValueError, match="alone are 0.80 m wide, there are 0.70 m"):
        R.spread(.7, [("A", .5), ("B", .3)])
    n, gap = R.repeats(1.0, .2, .02)
    assert n * .2 + (n - 1) * gap <= 1.0 + 1e-9 and gap >= .02 and (n + 1) * .2 + n * .02 > 1.0


@pytest.fixture
def shelf():
    """Parts only this test has."""
    mine = []

    def add(id, slot, **kw):
        m = R.Inner(id, id.replace("_", " ").capitalize(), kw.pop("make", lambda v: Model([rbox("BOX", "trim", (.1, .1, .1), (0, 0, .1), .01, 1)])), slot=slot, **kw)
        R.SHELF.add(m)
        mine.append(m)
        return m
    yield add
    for m in mine:
        R.SHELF.drop(m.role, m.id)


def test_the_next_smaller_one_comes_or_a_sentence_says_why(shelf):
    shelf("big_box", "in_under_bunk", family="box", wide=(1.9, 9.0))
    shelf("small_box", "in_under_bunk", family="box", wide=(.5, 9.0))
    shelf("huge", "in_under_bunk", family="huge", wide=(5.0, 9.0))
    r = R.room("long_round", "high")
    p = R.places(r)["in_under_bunk"]
    assert R.choose(p, "box")[0].id == ("big_box" if p.wide >= 1.9 else "small_box")
    m, why = R.choose(p, "huge")
    assert m is None and why.startswith("Huge") and "5.00 m" in why and f"{p.wide:.2f} m" in why
    assert R.filled(r, {"in_under_bunk": "huge"})[1] == [("in_under_bunk", why)]


def test_a_day_cab_says_that_it_has_no_place(shelf):
    r = R.room("town", "day")
    assert R.filled(r, {"in_bunk_low": "plain_bunk"})[1] == [("in_bunk_low", f"{R.SLOTS['in_bunk_low']}: this cab has no place for it")]


def test_a_part_that_brings_the_neighbour(shelf):
    shelf("whole_front", "in_instruments", family="whole_front", takes=("in_dashboard",), weight=99)
    stands, _no = R.filled(R.room("long_round", "high"))
    assert "in_dashboard" not in {s.place.slot for s in stands}


def test_what_asks_for_an_unknown_number_is_refused(shelf):
    with pytest.raises(ValueError, match="no such fact"):
        shelf("odd", "in_floor", asks=("colour_of_the_sky",))


def test_refusals_of_a_room():
    with pytest.raises(ValueError, match="no cab"):
        R.room("nothing")
    with pytest.raises(ValueError, match="no size"):
        R.room("town", "extra_high")


@pytest.mark.parametrize("drive", ("left", "right"))
def test_what_stands_in_a_cab_keeps_out_of_each_other(drive):
    """Seat, wheel, dashboard and bunk of one cab: none stands in another one, and the seats stand beside the engine tunnel."""
    from mathutils.bvhtree import BVHTree
    for kind, size in ALL:
        r = R.room(kind, size, drive)
        there = {st.place.slot: [(p.V + st.place.at, p.T) for p in st.part.make(st.v.at("full", False)).parts] for st in R.filled(r)[0]}
        assert {"in_dashboard", "in_wheel", "in_driver_seat", "in_passenger_seat"} <= set(there)
        tree = {i: BVHTree.FromPolygons(np.concatenate([V for V, _T in q]).tolist(), np.concatenate([T + n for (_V, T), n in zip(q, np.cumsum([0] + [len(V) for V, _T in q]))]).tolist()) for i, q in there.items()}
        for seat in ("in_driver_seat", "in_passenger_seat"):
            for other in {"in_dashboard", "in_wheel", "in_bunk_low"} & set(tree):
                assert not tree[seat].overlap(tree[other]), (kind, size, seat, other)
        assert tree["in_wheel"].overlap(tree["in_dashboard"]), (kind, size, "the column ends in the air")


def test_the_room_does_not_ask_for_the_gap_behind_the_cab():
    """Before a truck's lengths are known: the first part chosen by hand in a cab that nobody measured yet."""
    from fresing_render.core.vehicles import spec as SP, truck_frame as F
    box = lambda v: Model([rbox("A BOX", "trim", (.1, .1, .1), (0, 0, .5), .005, 1)])                                      # noqa: E731
    m = R.Inner("test_seat_b", "Seat B", box, slot="in_driver_seat", family="test_seat_b", weight=.1)
    R.SHELF.add(m)
    try:
        for d in ("truck_long_round", "truck_long_square", "truck_electric", "truck_town"):
            R._OF.clear()
            F._clear()
            assert SP.change(SP.new("truck", design=d, seed=2), in_driver_seat="test_seat_b")["in_driver_seat"] == "test_seat_b"
    finally:
        R.SHELF.drop(m.role, m.id)


def test_a_place_that_does_not_exist_is_refused():
    for kw in ({"slot": "in_dashbord"}, {"slot": "in_things", "takes": ("in_nothing",)}):
        with pytest.raises(ValueError, match="there is no place"):
            R.Inner("x", "X", lambda v: None, **kw)
    with pytest.raises(ValueError, match="in_floor has no 'knee'"):
        R.values_at(R.Inner("x", "X", lambda v: None, slot="in_floor", asks=("knee",)), R.places(R.room("town"))["in_floor"], R.room("town"))


@pytest.mark.parametrize("stands", ("closed", "driver"))
def test_what_moves_in_a_part_goes_along_with_its_door(stands):
    """A latch in a door, a cap behind a lamp: left and right are two, each with a hinge of its own, and on an open door the latch is where the door is."""
    from fresing_render.core.vehicles import spec as SP, truck_frame as F

    def door(v):
        x = min(q for q, _z in v.outline) + .15
        return Model([rbox("TEST BEAM", "steel", (.10, .02, .06), (x, -.035, .75), .004, 1), rbox("TEST LATCH", "steel", (.05, .02, .05), (x, -.035, .95), .003, 1, "latch")],
                     doors={"latch": kit.Door((x, -.035, .95), "y", 25)})

    def lamp(v):
        return Model([rbox("TEST CAP", "black", (.01, .05, .05), (-.115, 0, v.high / 2), .002, 1, "cap")], doors={"cap": kit.Door((-.115, .025, v.high / 2), "z", 90)})
    mine = [R.Inner("test_latch", "Test latch", door, slot="behind_door", asks=("outline",), weight=9), R.Inner("test_cap", "Test cap", lamp, slot="behind_lamps", weight=9)]
    for m in mine:
        R.SHELF.add(m)
    try:
        m = F.make(SP.new("truck", design="truck_long_round", seed=2, quality="full", doors=stands), "full")
        latches, caps = [p for p in m.parts if p.name == "TEST LATCH"], [p for p in m.parts if p.name == "TEST CAP"]
        assert {p.node for p in latches} == {"behind_door.latch", "behind_door_r.latch"} and {p.node for p in caps} == {"behind_lamps.cap", "behind_lamps_r.cap"}
        assert m.doors["behind_door.latch"].on == "door_fl" and m.doors["behind_door_r.latch"].on == "door_fr"
        assert m.doors["behind_lamps.cap"].pivot[1] == pytest.approx(-m.doors["behind_lamps_r.cap"].pivot[1]) and m.doors["behind_lamps.cap"].far == -m.doors["behind_lamps_r.cap"].far
        for side in (1, -1):
            a, b = (next(p for p in m.parts if p.name == n and np.sign(p.V[:, 1].mean()) == side) for n in ("TEST BEAM", "TEST LATCH"))
            assert np.linalg.norm(a.V.mean(0) - b.V.mean(0)) == pytest.approx(.20, abs=.002)                               # together, wherever the door is
    finally:
        for m in mine:
            R.SHELF.drop(m.role, m.id)


def test_what_stands_in_a_cab_keeps_to_its_limit():
    """All of it together (each slot has a limit of its own, but 23 of those would be too much)."""
    for kind, size in ALL:
        n = {"in_": 0, "behind_": 0}
        for st in R.filled(R.room(kind, size))[0]:
            n["in_" if st.place.slot in R.INSIDE else "behind_"] += (2 if st.place.pair else 1) * kit.triangles(st.part.make(st.v.at("full", False)).parts)
        assert n["in_"] <= 350_000 and n["behind_"] <= 250_000, (kind, size, n)


if __name__ == "__main__":
    sys.exit(pytest.main([os.path.abspath(__file__), "-q"]))
