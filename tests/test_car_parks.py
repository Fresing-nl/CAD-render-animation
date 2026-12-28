"""Car parks worked out (task 0895c): bays, lanes, what stands in the way, and that cars really get into them. No Blender."""

import math
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from fresing_render.core import car_park_cars as V, car_park_shapes as S, car_parks as C, park_plan as K, park_slots as P  # noqa: E402

FLAT = {
    "square": {}, "slanted 60": {"angle": 60, "length": 70, "width": 36}, "slanted 45": {"angle": 45, "length": 60, "width": 14},
    "along": {"angle": 0, "length": 70, "width": 9}, "vans": {"use": "van"}, "lorries": {"use": "truck", "angle": 45, "length": 110, "width": 70},
    "buses": {"use": "bus", "angle": 60, "length": 90, "width": 70}, "no barrier": {"barriers": False}, "bare": {"trees": False, "lamps": False, "barriers": False},
    "five corners": C.from_outline([(0, 0), (70, 10), (75, 50), (30, 62), (-5, 35)]),
    "own": {"kind": "own", "length": 60, "width": 17, "holes": [[[0, 5], [3, 5], [3, 8], [0, 8]]]},
}
HIGH = {"straight": {"kind": "storeys"}, "round": {"kind": "storeys", "ramp": "round"}, "one lane": {"kind": "storeys", "modules": 1, "floors": 2},
        "six": {"kind": "storeys", "floors": 6, "modules": 3, "length": 90}}


def drive(p, bay, kind="car", preset="Car"):
    lane = next(q for q in p.site.lanes if q.id == "way in")
    a, b = (np.array(q[:2]) for q in lane.points[:2])
    u = (b - a) / np.hypot(*(b - a))
    at = (*(a - u * (12 if kind == "truck" else 4)), math.atan2(u[1], u[0]))
    return K.load(p.site, [P.vehicle("it", kind, preset, at=tuple(map(float, at)))], {"it": K.Wish(bay)}).refused


@pytest.mark.parametrize("name", [*FLAT, *HIGH])
def test_the_places_are_sound(name):
    p = C.plan({**FLAT, **HIGH}[name])
    assert p.bays and p.site.check() == []
    lanes = {q.id for q in p.site.lanes}
    assert all(b.slot.lane in lanes for b in p.bays)
    assert len({b.slot.id for b in p.bays}) == len(p.bays)


@pytest.mark.parametrize("name", list(FLAT))
def test_nothing_lies_on_anything_else(name):
    """No bay over another, over a lane, an island or the edge."""
    p = C.plan(FLAT[name])
    q = [b.corners for b in p.bays]
    mids = np.array([np.mean(c, 0) for c in q])
    for i in range(len(q)):
        assert C.inside(p.outline, q[i]).all(), p.bays[i].slot.id
        for j in np.flatnonzero(np.hypot(*(mids - mids[i]).T) < 26.0):
            assert j <= i or not C.overlap(q[i], q[j], 0.03), (p.bays[i].slot.id, p.bays[j].slot.id)
        assert not any(C.overlap(q[i], e, 0.03) for e in p.islands)
        for ln in p.site.lanes:
            if ln.id.startswith(("lane", "cross")):
                assert not C.overlap(q[i], C.band(ln.points[0], ln.points[-1], ln.width / 2), 0.05), (p.bays[i].slot.id, ln.id)


@pytest.mark.parametrize("name,bays", [("square", ("A10", "D20")), ("slanted 60", ("B8", "D3")), ("slanted 45", ("A6",)), ("along", ("B6",)),
                                       ("five corners", ("A8", "D6")), ("own", ("B9",)), ("no barrier", ("C5",))])
def test_a_car_gets_in(name, bays):
    p = C.plan(FLAT[name])
    for b in bays:
        assert not drive(p, b), (name, b)


def test_a_lorry_gets_in():
    p = C.plan(FLAT["lorries"])
    assert not drive(p, p.bays[5].slot.id, "truck", "Truck, two axles")


@pytest.mark.parametrize("name,bays", [("straight", ("0A5", "2D4")), ("round", ("1C7", "2B4"))])
def test_a_car_gets_to_the_top(name, bays):
    p = C.plan(HIGH[name])
    for b in bays:
        assert not drive(p, b), (name, b)


def test_a_van_is_too_high_for_the_bar():
    assert "it" in drive(C.plan(HIGH["straight"]), "0A5", "car", "Van")


def test_sizes():
    p = C.plan({})
    b = next(b for b in p.bays if b.what == "normal").slot
    assert (b.length, b.width) == (5.0, 2.5) and next(q for q in p.site.lanes if q.id == "lane 1").width == 6.0
    assert next(b for b in p.bays if b.what == "accessible").slot.width == 3.5
    assert p.count("accessible") == 2 and p.count("charging") == 4
    for f in C.plan(HIGH["straight"]).build["ramps"]:
        q = np.array(f["line"])
        rise = np.diff(q[:, 2]) / np.hypot(*np.diff(q[:, :2], axis=0).T)
        assert rise.max() <= 0.15 + 0.005


def test_along_a_kerb_no_narrow_wheelchair_bays():
    assert C.plan(FLAT["along"]).count("accessible") == 0


@pytest.mark.parametrize("spec,word", [({"width": 8}, "Too narrow"), ({"kind": "storeys", "ramp": "round", "modules": 1}, "two lanes"),
                                       ({"outline": [[0, 0], [10, 10], [10, 0], [0, 10]]}, "crosses itself"), ({"length": "x"}, "not a number"),
                                       ({"outline": [[0, 0], [1, 0], [1, 1]]}, "room inside"), ({"use": "tank"}, "no use")])
def test_refused_in_words(spec, word):
    with pytest.raises(C.ParkError, match=word):
        C.plan(spec)


def test_any_outline_gives_a_car_park_or_a_sentence():
    import random
    r = random.Random(895)
    made = 0
    for _ in range(40):
        n = r.randint(3, 8)
        pts = [(r.uniform(12, 60) * math.cos(a), r.uniform(12, 60) * math.sin(a)) for a in sorted(r.uniform(0, 2 * math.pi) for _ in range(n))]
        try:
            p = C.plan(C.from_outline(pts, angle=r.choice(C.ANGLES), use=r.choice(list(C.USES)), gate=r.choice((None, tuple(np.mean(pts[:2], 0))))))
        except C.ParkError:
            continue
        made += 1
        assert p.site.check() == [] and len(S.mesh(p).sizes) > 5
    assert made > 20


def test_filling_only_adds():
    p = C.plan({})
    few, many = ({b.slot.id: r for b, r, _k in C.standing(p, f)} for f in (0.3, 0.7))
    assert len(few) == round(0.3 * len(p.bays)) and all(many[k] == v for k, v in few.items())
    assert {b.slot.id for b, _r, _k in C.standing(p, 0.3, 2)} != set(few)
    free = C.plan({"taken": ["A10", "B12"], "fill": 1.0})
    assert not {"A10", "B12"} & {b.slot.id for b, _r, _k in C.standing(free)}


def test_the_same_choices_the_same_car_park():
    a, b = C.plan({"trees": True}), C.plan({"trees": True})
    assert a.site.to_data() == b.site.to_data() and a.plants == b.plants
    assert C.read(C.write([a.spec])) == [a.spec] and C.read("nonsense") == [] and C.read('[{"use": "tank"}]') == []


def plate(z=lambda x, y: 0.0, hole=None, n=10, size=(40.0, 20.0)):
    X, Y = np.linspace(0, size[0], n + 1), np.linspace(0, size[1], n + 1)
    pts = [(x, y, z(x, y)) for x in X for y in Y]
    tris = []
    for i in range(n):
        for j in range(n):
            if hole and hole(X[i], Y[j]):
                continue
            a, b, c, d = i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1
            tris += [(a, b, c), (a, c, d)]
    return np.array(pts), np.array(tris)


def test_a_surface_with_a_hole():
    pts, tris = plate(hole=lambda x, y: 11 < x < 19 and 5 < y < 11)
    m, out, holes = C.surface(pts, tris, 0)
    assert abs(C.area(out)) == pytest.approx(800.0) and len(out) == 4 and len(holes) == 1
    back = [(m @ [*p, 0, 1])[:3] for p in holes[0]]
    assert min(p[0] for p in back) == pytest.approx(12.0) and max(p[1] for p in back) == pytest.approx(12.0)


def test_a_surface_stops_at_a_step_and_a_steep_one_is_refused():
    pts, tris = plate(z=lambda x, y: 0.0 if x < 21 else 0.5)
    assert abs(C.area(C.surface(pts, tris, 0)[1])) == pytest.approx(400.0)
    with pytest.raises(C.ParkError, match="too steep"):
        C.surface(*plate(z=lambda x, y: x), 0)


def test_what_stands_on_a_surface():
    pts, tris = plate()
    m, out, _h = C.surface(pts, tris, 0)
    box = np.array([(x, y, z) for x in (10, 14) for y in (5, 8) for z in (0, 1.0)], float)
    hullf = [(0, 1, 3), (0, 3, 2), (4, 5, 7), (4, 7, 6), (0, 1, 5), (0, 5, 4), (2, 3, 7), (2, 7, 6), (1, 3, 7), (1, 7, 5)]
    got = C.standing_on(m, out, [(box, np.array(hullf)), (box + [0, 0, 5.0], np.array(hullf)), (box * [1, 1, 0.03], np.array(hullf))])
    q = np.array([(m @ [*p, 0, 1])[:2] for h in got for p in h])
    assert len(got) and np.allclose(q.min(0), (10, 5), atol=0.25) and np.allclose(q.max(0), (14, 8), atol=0.25)


def test_on_a_leaning_surface_the_places_lean():
    a = math.radians(4)
    m = np.eye(4)
    m[:3, :3] = [[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]
    m[:3, 3] = (5, 6, 7)
    p = C.plan({"kind": "own", "length": 40, "width": 17})
    s = C.on_plane(p.site, m)
    assert s.check() == []
    q = next(q for q in s.lanes if q.id == "lane 1")
    assert (q.points[0][2] - q.points[-1][2]) / abs(q.points[0][0] - q.points[-1][0]) == pytest.approx(math.tan(a), rel=1e-3)
    m[:3, :3] = [[0, 0, 1], [0, 1, 0], [-1, 0, 0]]
    with pytest.raises(C.ParkError):
        C.on_plane(p.site, m)


@pytest.mark.parametrize("kind", list(V.SIZES))
@pytest.mark.parametrize("near", [True, False])
def test_the_vehicles_are_as_big_as_they_say(kind, near):
    a = V.shape(kind, near).arrays()
    lo, hi = a["co"].min(0), a["co"].max(0)
    L, W, H = V.SIZES[kind]
    assert abs(lo[2]) < 0.02 and abs(hi[0] - lo[0] - L) < 0.35 and hi[1] - lo[1] < W + 0.55 and abs(hi[2] - H) < 0.3
    assert len(V.shape(kind, False).sizes) < 0.4 * len(V.shape(kind, True).sizes)


def test_what_stands_in_a_multi_storey_fits_under_the_bar():
    assert all(V.SIZES[k][2] < C.CLEAR for k, _w in V.MIX["low"])


@pytest.mark.parametrize("name", list(HIGH))
def test_the_floors_look_up(name):
    a = S.mesh(C.plan(HIGH[name])).arrays()
    start = np.r_[0, np.cumsum(a["sizes"])[:-1]]
    P0, P1, P2 = (a["co"][a["loops"][start + k]] for k in range(3))
    n = np.cross(P1 - P0, P2 - P0)
    deck = a["mat"] == S.KINDS.index("deck")
    assert deck.any() and (n[deck, 2] > 0).all()
    assert np.isfinite(a["co"]).all()
