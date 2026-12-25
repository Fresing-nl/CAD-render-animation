"""Independent tests of ``core/carried.py`` (task 0898a), written from the brief and the hand-over note by someone who did not write
the solver. Each test is one promise. "FAILED" = it did when it was written (25 Dec 2026), with the numbers seen then: all mended."""

import json
import math
import pickle
import time

import numpy as np
import pytest

from tests import steady
from fresing_render.core import carried as C
from fresing_render.core import carried_marks as cm
from fresing_render.core import carried_shape as CS
from fresing_render.core import soil

F = C.Frame
OUTLINE = [(0.60, 1.05), (0.0, 1.05), (-0.55, 0.80), (-0.65, 0.35), (-0.38, 0.05), (0.65, 0.0)]


def at(x=0.0, y=0.0, z=0.0, pitch=0.0, yaw=0.0, roll=0.0):
    a, b, c = (math.radians(q) for q in (yaw, pitch, roll))
    Y = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    P = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    R = np.array([[1, 0, 0], [0, math.cos(c), -math.sin(c)], [0, math.sin(c), math.cos(c)]])
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = Y @ P @ R, (x, y, z)
    return M


@pytest.fixture(scope="module")
def skip_():
    return C.bed(3, 2, 1, gate=False)


@pytest.fixture(scope="module")
def tank():
    return C.turned([(0, .7), (.2, .95), (5.2, .95), (5.4, .7)])


def play(w, frames):
    for k, f in enumerate(frames):
        w.step(f, 0.04 if k else 0.0)
    return w


def inside(w):
    return sum(float(c.M.sum()) + sum(float(q.sum()) for q in c.coats.values()) for c in w.containers)


def on_floor(w):
    """Firm m3 in the heaps, counted here from their heights."""
    v = 0.0
    for h in w.heaps.values():
        f = h.f
        for (tx, ty), q in f.tiles.items():
            v += float((q[0].astype(float) - f.undug(tx, ty)).sum() - (1 - 1 / f.soil.swell) * q[1].astype(float).sum()) * f.cell ** 2
    return v


def outside(w):
    return on_floor(w) + w.away + float(w.air[:, C.MUCH].sum())


def books(w, share=0.005):
    """Nothing lost or won, nothing negative, nothing that is not a number - by adding up ourselves."""
    for c in w.containers:
        assert np.isfinite(c.M).all() and c.M.min() >= -1e-12, f"{c.name}: {c.M.min()}"
    assert np.isfinite(w.air).all()
    if w.ground is None:
        assert abs(inside(w) + outside(w) - w.given) <= share * max(w.given, 1e-9)
    assert abs(w.error()) <= share * max(w.given, w.lifted, 1e-9)


def quad(*p):
    return CS._sheets([list(p)])


def end(y0, y1, z0, z1):
    return quad((0, y0, z0), (0, y1, z0), (0, y1, z1), (0, y0, z1))


def open_bed():
    """A bed of 3 x 2 x 1 m without its rear."""
    return CS._sheets([[(0, -1, 0), (3, -1, 0), (3, 1, 0), (0, 1, 0)], [(3, -1, 0), (3, 1, 0), (3, 1, 1), (3, -1, 1)]]
                      + [[(0, s, 0), (3, s, 0), (3, s, 1), (0, s, 1)] for s in (-1, 1)])


# ---- the amount ------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("kind", ["Wet sand", "Water", "Fresh concrete"])
def test_turned_over_it_all_comes_out(skip_, kind):
    w = play(C.World([C.Container(skip_, kind, 0.8)]), [F([at(0, 0, 3, roll=min(180, 4 * k))]) for k in range(120)])
    books(w)
    assert inside(w) < 0.03 * w.given


def test_upside_down_from_the_first_picture_it_falls_out(skip_):
    # FAILED: all 4.86 of 4.86 m3 stay for ever, in columns that have no floor (Container.lay, "on its head")
    w = play(C.World([C.Container(skip_, "Wet sand", 0.8)]), [F([at(0, 0, 3, roll=180)])] * 80)
    books(w)
    assert inside(w) < 0.03 * w.given


def test_upside_down_at_the_start_then_turned_back(skip_):
    # FAILED: ValueError "cannot convert float NaN to integer" at the first turned picture
    w = play(C.World([C.Container(skip_, "Dry sand", 0.8)]), [F([at(0, 0, 3, roll=180 if k < 3 else 60)]) for k in range(20)])
    books(w)


@pytest.mark.parametrize("kind", ["Water", "Dry sand", "Rubble"])
def test_shaken_hard(skip_, kind):
    rng = np.random.default_rng(1)
    w = C.World([C.Container(skip_, kind, 0.8)])
    path = [F([at(0, 0, 3)])] + [F([at(*(rng.normal(0, .4, 3) + (0, 0, 3)), *rng.normal(0, 40, 3))]) for _ in range(80)]
    for k, f in enumerate(path):
        w.step(f, 0.04 if k else 0)
        books(w)


@pytest.mark.parametrize("kind", ["Dry sand", "Water"])
def test_two_doors_side_by_side(kind):
    # FAILED: the two lids share the row of columns where they meet: it goes out twice, columns under 0 (sand -0.04 m3, water -0.15)
    s = C.Shape(*open_bed(), lids=[end(-1, 0, 0, 1), end(0, 1, 0, 1)])
    w = C.World([C.Container(s, kind, 0.9, gates=[C.Gate("side")] * 2)])
    play(w, [F([at(0, 0, 2)], [[1, 1]])] * 60)
    books(w)


def test_a_tailgate_of_two_halves():
    # FAILED: water: more ran off (5.411) than there was (5.400); a column at -0.09 m3
    s = C.Shape(*open_bed(), lids=[end(-1, 1, 0, .5), end(-1, 1, .5, 1)])
    books(play(C.World([C.Container(s, "Water", 0.9)]), [F([at(0, 0, 2)], [[1, 1]])] * 90))


def test_two_lids_over_one_hole():
    # FAILED: 2.72 m3 out of 2.01 (+35 %): np "[cells] -= down" counts a column that is named twice only once
    f = CS._sheets([[(-1, -1, 1), (1, -1, 1), (.3, -.3, 0), (-.3, -.3, 0)], [(1, -1, 1), (1, 1, 1), (.3, .3, 0), (.3, -.3, 0)],
                    [(1, 1, 1), (-1, 1, 1), (-.3, .3, 0), (.3, .3, 0)], [(-1, 1, 1), (-1, -1, 1), (-.3, -.3, 0), (-.3, .3, 0)]])
    lid = [quad((-r, -r, 0), (r, -r, 0), (r, r, 0), (-r, r, 0)) for r in (.3, .2)]
    books(play(C.World([C.Container(C.Shape(*f, lids=lid), "Gravel", 0.9)]), [F([at(0, 0, 2)], [[1, 1]])] * 100))


def test_one_container_in_the_list_twice(skip_):
    # FAILED: 12.8 m3 where 6.4 were given (or refuse it in words)
    c = C.Container(skip_, "Gravel", 0.5)
    try:
        w = C.World([c, c])
    except ValueError:
        return
    books(play(w, [F([at(0, 0, 1), at(8, 0, 1)])] * 5))


def dig(kind, depth, down, along=30, digs=(0,)):
    s = C.trough(OUTLINE, 1.5, up=None)
    v, t = s.own
    g = C.Ground(soil.Field(kind, cell=.05), [soil.Tool(v, t, cell=.05)])
    w = C.World([C.Container(s, kind, digs=digs)], ground=g)
    path = [at(0, 0, 1.6 - (1.6 + depth) * k / (down - 1), pitch=12) for k in range(down)]
    path += [at(.08 * k, 0, -depth, pitch=12 - .5 * k) for k in range(along)]
    return play(w, [F([M], None, [M]) for M in path])


def test_what_the_bucket_has_the_ground_misses():
    w = dig("Wet sand", 0.4, 12)
    assert w.containers[0].firm() > 0.5
    assert -(w.ground.f.volume() + w.ground.packed) == pytest.approx(w.containers[0].firm(), rel=0.005)


def test_a_tool_named_twice_does_not_make_soil():
    # FAILED: the bucket has 0.70 m3, the ground misses 0.31 - and World.error() says 0 (or refuse it in words)
    try:
        w = dig("Wet sand", 0.4, 12, digs=(0, 0))
    except ValueError:
        return
    assert -(w.ground.f.volume() + w.ground.packed) == pytest.approx(w.containers[0].firm(), rel=0.005)


def test_a_bucket_never_takes_more_than_goes_in():
    # FAILED: 6.5 m3 of clay in a bucket for 1.87 (dry sand 5.9): room is asked before a picture's cut, not of what it cuts
    c = dig("Clay", 3.0, 30, along=5).containers[0]
    assert c.volume < 1.15 * c.holds


def test_poured_slowly_on_a_floor_high_up():
    # FAILED: +0.76 % on a floor given as a function at 800 m (0.5 l/s); as a number it is exact: World.heap's z0 is 0 there
    w = C.World([], [C.Source("Dry sand", .3)], floor=lambda x, y: 800 + 0 * x)
    books(play(w, [F([], None, [], [((0, 0, 801.), .0005)])] * 400))


# ---- where it is -------------------------------------------------------------------------------------------------------------


def test_nothing_leaves_a_closed_box():
    f = open_bed()
    f2 = CS._sheets([[(0, -1, 0), (0, 1, 0), (0, 1, 1), (0, -1, 1)], [(0, -1, 1), (3, -1, 1), (3, 1, 1), (0, 1, 1)]])
    s = C.Shape(np.concatenate([f[0], f2[0]]), np.concatenate([f[1], f2[1] + len(f[0])]))
    w = play(C.World([C.Container(s, "Water", .5)]), [F([at(0, 0, 8, 3.1 * k, 4.3 * k, 2.2 * k)]) for k in range(150)])
    books(w)
    assert outside(w) == 0


def test_nothing_leaves_a_closed_round_tank(tank):
    # FAILED: 0.1 of 4.5 m3 in 8 s, 0.35 in 40 s: every time it is seen from another side, what has no column there "falls out"
    w = play(C.World([C.Container(tank, "Water", .3)]), [F([at(0, 0, 8, 3.1 * k, 4.3 * k, 2.2 * k)]) for k in range(200)])
    books(w)
    assert outside(w) < 0.005 * w.given


def test_a_closed_tank_takes_no_more_than_it_holds(tank):
    # FAILED: 19.8 m3 in a tank for 15.0, up to 0.48 m over its roof
    w = C.World([C.Container(tank, "Water", 0.9)], [C.Source("Water", into=0)])
    play(w, [F([at(0, 0, 3)], None, [], [((0, 0, 0), 2)])] * 80)
    books(w)
    assert w.containers[0].volume < 1.01 * tank.level


def test_a_side_wall_stops_what_is_thrown_from_inside(skip_):
    # FAILED: all of it flies out through the wall, 0.3 m under its top (World._catch looks at walls on the way in only)
    w = C.World([C.Container(skip_, "Gravel")], [C.Source("Gravel", .3, 8.)])
    play(w, [F([at(0, 0, 1)], None, [], [(at(1.5, 0, 1.7, yaw=90), .5)])] * 60)
    books(w)
    assert inside(w) > 0.9 * w.given


def test_nothing_goes_through_a_tank_from_above(tank):
    # FAILED: it falls through the roof, the tank and its floor, and heaps up 1.0 m high INSIDE the tank
    w = C.World([C.Container(tank, "Gravel")], [C.Source("Gravel", .3)])
    play(w, [F([at(0, 0, 1.5)], None, [], [((2.7, 0, 5), .5)])] * 100)
    books(w)
    assert w.height(np.array([2.7]), np.array([0.]))[0] < 0.1


def test_nothing_goes_through_a_truck_from_the_side(skip_):
    # FAILED: thrown at the outside of its side wall, all of it lands under and behind the truck
    w = C.World([C.Container(skip_, "Gravel")], [C.Source("Gravel", .3, 8.)])
    play(w, [F([at(0, 0, 1.5)], None, [], [(at(1.5, -4, 2.7, yaw=90), .5)])] * 80)      # (2 m high at the wall; its floor is at 1.5)
    books(w)
    y = np.arange(0, 4, .1)                                                   # (the heap at the wall's foot, y = -1, is wider than 0.3 m)
    assert w.height(np.full(len(y), 1.5), y).max() < 0.1


def test_a_tank_fills_through_its_open_hatch():
    # FAILED: nothing goes in; it falls through the tank to the ground (a column with a roof takes nothing, whatever the lid)
    L, a, b, h = 4, 1.75, 2.25, 1.5
    f = [[(0, -1, 0), (L, -1, 0), (L, 1, 0), (0, 1, 0)]] + [[(0, s, 0), (L, s, 0), (L, s, h), (0, s, h)] for s in (-1, 1)]
    f += [[(x, -1, 0), (x, 1, 0), (x, 1, h), (x, -1, h)] for x in (0, L)]
    f += [[(0, -1, h), (a, -1, h), (a, 1, h), (0, 1, h)], [(b, -1, h), (L, -1, h), (L, 1, h), (b, 1, h)]]
    f += [[(a, s * .25, h), (b, s * .25, h), (b, s, h), (a, s, h)] for s in (-1, 1)]
    s = C.Shape(*CS._sheets(f), lids=[quad((a, -.25, h), (b, -.25, h), (b, .25, h), (a, .25, h))])
    w = C.World([C.Container(s, "Water")], [C.Source("Water", .2)])
    play(w, [F([at(0, 0, 1)], [[1]], [], [((2, 0, 4), .2)])] * 60)
    books(w)
    assert inside(w) > 0.5 * w.given


def test_a_hidden_truck_catches_nothing(skip_):
    # FAILED: all 0.70 m3 stop in the air at the place where the truck was last seen
    w = C.World([C.Container(skip_, "Gravel")], [C.Source("Gravel", .3)])
    play(w, [F([at(0, 0, 1) if k < 5 else None], None, [], [((1.5, 0, 4), .5 if k >= 5 else 0)]) for k in range(60)])
    books(w)
    assert inside(w) == 0


@pytest.mark.parametrize("first", [0, 1])
def test_a_box_standing_in_a_bed(first):
    # FAILED: [1] bed first in the list: the box stays empty, all falls through it. [0] box first: what runs over it goes out
    # through the bed's side walls (0.51 of 1.41 m3 on the floor, crossing at z 0.75 ... 1.24 m, wall top 2.2)
    bed, box = C.bed(5.4, 2.3, 1.2, gate=False), C.bed(1, .8, .5, gate=False)
    things = [(C.Container(box, "Gravel"), at(2.2, 0, 1.02)), (C.Container(bed, "Gravel"), at(0, 0, 1))]
    if first:
        things.reverse()
    w = C.World([c for c, _m in things], [C.Source("Gravel", .3)])
    play(w, [F([m for _c, m in things], None, [], [((2.7, 0, 4), .4 if k < 100 else 0)]) for k in range(130)])
    books(w)
    assert on_floor(w) < 0.01 * w.given
    assert things[first][0].firm() > 0.1


def test_it_lies_no_steeper_than_it_slides():
    for kind in ("Dry sand", "Gravel", "Mud", "Rubble"):
        s = C.bed(5.4, 2.3, 1.2, gate=False)
        w = C.World([C.Container(s, kind)], [C.Source(kind, .5)])
        play(w, [F([at(0, 0, 1)], None, [], [((2.7, 0, 4), .5 if k < 150 else 0)]) for k in range(260)])
        c, V = w.containers[0], w.containers[0].view
        h = np.where(V.what == C.IN, V.floor + (c.M + c._coat()) * c.loose / V.area, np.nan)
        free = c.M * c.loose / V.area
        d = np.abs(np.diff(h, axis=1))[(free[:, 1:] > .15) & (free[:, :-1] > .15)]
        assert math.degrees(math.atan(np.nanmax(d) / V.dx)) < c.kind.starts + 4.5
        books(w)


def test_water_leans_in_a_bend_and_comes_level():
    w = C.World([C.Container(C.bed(5.4, 2.3, 1.2, gate=False), "Water", .5)])

    def lean():
        c, V = w.containers[0], w.containers[0].view
        h = c.M / V.area
        return math.degrees(math.atan(np.polyfit(np.tile(V.y[:, None], (1, V.nx))[h > .003], h[h > .003], 1)[0]))

    y = v = 0.0
    for k in range(700):
        v += 0.04 * (2.0 if k < 150 else 0)
        y += 0.04 * v
        w.step(F([at(0, y, 1)]), 0.04 if k else 0)
        if k == 149:
            assert lean() == pytest.approx(-math.degrees(math.atan(2 / 9.81)), abs=3)
    assert abs(lean()) < 0.5
    books(w)


# ---- shapes --------------------------------------------------------------------------------------------------------------------


def test_a_bucket_drawn_leaning_is_found():
    # FAILED: NoInside at 20 deg (1.68 m3 at 0 deg): only 26 directions are tried, 45 deg apart
    v, t = C.trough(OUTLINE, 1.5, up=None).own
    assert C.Shape(v @ at(pitch=20)[:3, :3].T, t, up=None).level > 1.3


@pytest.mark.parametrize("what", ["flipped", "gap", "yaw 45", "1 km away", "3 cm", "30 m"])
def test_any_mesh_of_a_bed(what):
    v, t = C.bed(3, 2, 1, gate=False).own
    k = {"3 cm": .01, "30 m": 10}.get(what, 1)
    v = v * k
    if what == "flipped":
        t = np.where(np.arange(len(t))[:, None] % 2, t[:, ::-1], t)
    if what == "gap":
        v = np.where((v[:, 2] == 0)[:, None] & (np.arange(len(v)) > 3)[:, None], v + (0, 0, .02), v)
    if what == "yaw 45":
        v = v @ at(yaw=45)[:3, :3].T
    if what == "1 km away":
        v = v + (1000, -1000, 500)
    s = C.Shape(v, t)
    assert s.level == pytest.approx(6 * k ** 3, rel=.02)
    assert s.heaped == pytest.approx(7.17 * k ** 3, rel=.03)


def test_a_bed_of_two_skins():
    # FAILED: 1.02 m3 instead of 6: with 5 cm between two thin skins, open at the rim, the room between the two floors is taken for the
    # inside (View takes the lowest piece of a column). Closed at the rim it is right.
    v, t = C.bed(3, 2, 1, gate=False).own
    big = np.where(v == v.min(0), v - .05, np.where(v == v.max(0), v + (.05, .05, 0), v))
    s = C.Shape(np.concatenate([v, big]), np.concatenate([t, t + len(v)]))
    assert s.level == pytest.approx(6, rel=.15)


def test_a_bed_drawn_leaning_is_found():
    # FAILED: drawn 20 deg off, up=None finds a way up beside the true one: 4.2 m3 instead of 14.9
    v, t = C.bed(5.4, 2.3, 1.2, gate=False).own
    s = C.Shape(v @ at(pitch=20)[:3, :3].T, t, up=None)
    assert s.level == pytest.approx(14.9, rel=.15)


# ---- bad input -----------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("M", [np.full((4, 4), np.nan), np.full((4, 4), np.inf), np.eye(3), np.zeros((4, 4)), np.diag([1., 1, 0, 1])],
                         ids=["nan", "inf", "3x3", "zeros", "flat"])
def test_a_broken_matrix(skip_, M):
    # FAILED: zeros, flat (a part scaled to nothing): ValueError "cannot convert float NaN to integer"
    with np.errstate(all="ignore"):
        w = play(C.World([C.Container(skip_, "Wet sand", .8)]), [F([M if 3 < k < 8 else at(0, 0, 2)]) for k in range(15)])
    books(w)


@pytest.mark.parametrize("dt", [0, 1e-9, 1.0, 1e9, float("nan"), -1])
def test_odd_times(dt):
    w = C.World([C.Container(C.bed(3, 2, 1), "Wet sand", .8)], [C.Source("Gravel")])
    for k in range(20):
        w.step(F([at(.01 * k, 0, 2, pitch=-2 * k)], [[1]], [], [((1, 0, 5), .2)]), dt)
        books(w)


def test_odd_gates_and_rates():
    hop = C.hopper((2, 2), (.5, .5), 1, .4)
    for g in ([-3], [7], [float("nan")], [], [1, 1, 1], None, [None]):
        for rate in (0, -1, float("nan"), float("inf"), 50):
            w = C.World([C.Container(hop, "Gravel", .8)], [C.Source("Gravel")])
            books(play(w, [F([at(0, 0, 2)], [g], [], [((0, 0, 5), rate)])] * 6))


def test_a_drum_without_an_opening():
    # FAILED: IndexError in _screw at the first turn (also from a mark: DRUM with inside=("turned", {"profile": …}))
    try:
        w = C.World([C.Container(C.turned([(0, 1), (2, 1)]), "Fresh concrete", .5, drum=C.Drum())])
    except ValueError:
        return
    books(play(w, [F([at(0, 0, 2, roll=9 * k)]) for k in range(5)]))


def test_a_source_without_a_place_is_the_same_in_a_film(skip_):
    # FAILED: World.step pours nothing, a Film pours it out at the world's origin (0.34 m3)
    def world():
        return C.World([C.Container(skip_, "Gravel")], [C.Source("Gravel")])
    path = [F([at(0, 0, 1)], None, [], [(None, .5)])] * 10
    film = C.Film(world(), path)
    film.work(9)
    assert film.world.given == play(world(), path).given


def test_marks_round_trip_and_bad_ones():
    v, t = C.bed(3, 2, 1).own
    lid = cm.lid([(0, -1, 0), (0, 1, 0), (0, 1, 1), (0, -1, 1)], "bottom", by="Tailgate", full=45)
    text = cm.mark("BED", lids=[lid], name='Å "bed"\n')
    d = cm.read(text)
    assert cm.mark(d["kind"], d["lids"], d["up"], d["name"], d["usual"]) == text
    assert cm.container(text, v, t).shape.level == pytest.approx(6, rel=.01)
    for bad in ("", "null", "[]", "{}", None, 5, text[:-5], text.replace('"v":1', '"v":2'), text.replace("BED", "SHOE"),
                text.replace("Wet sand", "Tea"), text.replace('"bottom"', '"up"'), text.replace("[0.0,-1.0,0.0]", "[0,1]")):
        assert cm.read(bad) is None


@pytest.mark.parametrize("inside_", [["bed", {"length": 3}], ["bed", 5], ["turned", {"profile": []}],
                                     ["bed", {"length": 3, "width": 2, "height": 1, "name": "x"}]])
def test_a_mark_with_a_wrong_inside_says_so_in_words(inside_):
    # FAILED: TypeError / IndexError instead of the ValueError the note promises
    text = json.dumps({"v": 1, "kind": "BED", "inside": inside_})
    try:
        cm.container(text)
    except ValueError:
        pass


# ---- the same film -------------------------------------------------------------------------------------------------------------


def state(w):
    out = [w.air.tobytes(), w.away, w.given, w.lifted, w.t, [x.tobytes() for x in w.wet]]
    for c in w.containers:
        out += [c.M.tobytes(), c.side, c.loose, c.kind.name, [None if q is None else q.tobytes() for q in (c.vx, c.vy)],
                sorted((k, q.tobytes()) for k, q in c.coats.items()), c.push.tobytes(), c.turning]
    for f in [w.heaps[n].f for n in sorted(w.heaps)] + ([w.ground.f] if w.ground else []):
        out.append([(k, q[0].tobytes(), q[1].tobytes()) for k, q in sorted(f.tiles.items())])
    return pickle.dumps(out + [(s.source, s.at.tobytes(), s.thick.tobytes()) for s in w.streams()])


@pytest.mark.parametrize("live", [False, True])
def test_the_same_film_to_the_last_bit(live):
    scoop = C.trough(OUTLINE, 1.5, up=None)
    bed, drum, hop = C.bed(3, 2, 1), C.turned([(0, .5), (1, .8), (2, .4)], close=(True, False)), C.hopper((1.5, 1.5), (.4, .4), .7)

    def world():
        g = C.Ground(soil.Field("Clay", cell=.05), [soil.Tool(*scoop.own, cell=.05)]) if live else None
        return C.World([C.Container(bed, "Gravel", .3), C.Container(scoop, "Clay", 0 if live else .7, digs=(0,) if live else ()),
                        C.Container(drum, "Fresh concrete", .7, drum=C.Drum(per_turn=.1)), C.Container(hop, "Water", .8)],
                       [C.Source("Dry sand", .4, 1.), C.Source("Water", .2, 3.)], ground=g,
                       floor=lambda x, y: .1 * np.sin(x) + .05 * y)

    def path(more=0):
        out = []
        for k in range(80):
            B = at(0, 0, 1.6 - 2 * k / 12, pitch=12) if k < 12 else at(.08 * (k - 12), 0, -.4, pitch=12 - .5 * k) if k < 40 else (
                None if 55 < k < 62 else at(3 + .05 * (k - 40), 0, -.4 + .09 * (k - 40), pitch=-10 - 2 * (k - 40)))
            out.append(F([at(6 + .03 * k, 0, 1.2, pitch=-max(0, k - 30) + (more if k >= 50 else 0)), B,
                          at(-4, 0, 2, pitch=-10, roll=-14 * k if k > 20 else 9 * k), at(-8, 0, 1.5, yaw=k)],
                         [[max(0, min(1, (k - 30) / 30))], None, None, [1 if k % 40 > 20 else .3]], [B],
                         [(at(7, 0, 4, yaw=20), .6 if k % 30 < 20 else 0), ((-8., 0, 4.), .1)]))
        return out

    P, by_hand, want = path(), world(), []
    for k, p in enumerate(P):
        by_hand.step(p, 0.04 if k else 0)
        want.append(state(by_hand))
    jumps = C.Film(world(), P)
    few = C.Film(world(), P, every=3, limit_mb=0.01)
    other = C.Film(world(), path(5))
    other.work(70)
    assert other.change(P) == 50
    for film, ks in ((jumps, (57, 3, 79, 41, 40, 0, 79)), (few, (75, 20, 41, 79, 8)), (other, (79, 50, 49, 30))):
        for k in ks:
            while not film.work(k, 0.002):
                pass
            assert state(film.world) == want[k], k


# ---- cost ---------------------------------------------------------------------------------------------------------------------


def test_a_truck_filled_by_a_belt_takes_under_5_ms_a_picture():
    s = C.bed(5.4, 2.3, 1.2)
    frame = F([at(0, 0, 1)], None, [], [(at(1.5, 0, 3.5), .5)])

    def go():
        w = C.World([C.Container(s, "Wet sand")], [C.Source("Wet sand", .8, 2)])
        t = time.process_time()
        play(w, [frame] * 100)
        return (time.process_time() - t) * 10
    assert min(go() for _ in range(3)) * steady.Y_REF / min(steady.yard() for _ in range(3)) < 5


# ---- second round (25 Dec 2026): what the mending of the first round brought in ------------------------------------------------------


def sheets(*boxes):
    """Boxes as thin sheets: (low corner, high corner, closed on top?)."""
    f = []
    for (x0, y0, z0), (x1, y1, z1), shut in boxes:
        f += [[(a, b, z0), (c, d, z0), (c, d, z1), (a, b, z1)] for a, b, c, d in (
            (x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0))]
        f += [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in ((z0, z1) if shut else (z0,))]
    return CS._sheets(f)


def hatch_tank():
    """3 x 2 x 1 m, a hatch of 0.6 x 0.6 in the middle of its roof."""
    v, t = sheets(((0, 0, 0), (3, 2, 1), False))
    a, b, c, d = 1.0, 1.6, .7, 1.3
    w, s = CS._sheets([[(x0, y0, 1), (x1, y0, 1), (x1, y1, 1), (x0, y1, 1)] for x0, x1, y0, y1 in (
        (0, a, 0, 2), (b, 3, 0, 2), (a, b, 0, c), (a, b, d, 2))])
    lid = CS._sheets([[(a, c, 1), (b, c, 1), (b, d, 1), (a, d, 1)]])
    return C.Shape(np.concatenate([v, w]), np.concatenate([t, s + len(v)]), lids=[lid])


@pytest.mark.parametrize("way", ["ahead 2 m/s", "sideways 5 m/s", "ahead 20 m/s", "lifted 1 m/s", "tipping 90 deg/s"])
def test_nothing_gets_into_a_closed_tank_that_moves(tank, way):
    # FAILED: 0.9 - 1.2 m3 are in the closed tank when it drives, 5.8 tipping, 11.8 lifted (standing still: 0).
    w = C.World([C.Container(tank, "Water", 0.0)], [C.Source("Gravel", .4, 1.0)], floor=-8.0)
    speed = float(way.split()[1])

    def place(k):
        t = .04 * (k - 60)
        return {"a": at(-2.7 + speed * t, 0, 2), "s": at(-2.7, speed * t, 2), "l": at(-2.7, 0, 1 + speed * t),
                "t": at(-2.7, 0, 2, roll=speed * t)}[way[0]]

    play(w, [F([place(k)], sources=[(at(0, 0, 5, pitch=90), 4.0)]) for k in range(120)])
    assert w.given > 5
    assert inside(w) < 1e-6


@pytest.mark.parametrize("speed", [5, 20])
def test_a_truck_that_drives_under_a_stream_gets_what_falls_into_it(skip_, speed):
    # FAILED: 0.95 instead of 0.80 at 5 m/s, 0.36 instead of 0.20 at 20 m/s (what its front meets outside comes in too).
    w = C.World([C.Container(skip_, "Gravel", 0.0)], [C.Source("Gravel", .4, 1.0)], floor=-9.0)
    n = 30 + int(11 / (speed * .04))
    play(w, [F([at(-5.5 + speed * .04 * max(k - 30, 0), 0, 1)], sources=[(at(0, 0, 5, pitch=90), 1.5 if k < n else 0)])
             for k in range(n + 50)])
    assert inside(w) == pytest.approx(3 * 1.5 / speed / C.KINDS["Gravel"].swell, rel=.12)


@pytest.mark.parametrize("pitch,most", [(-30, 3.9), (-45, 3.3), (30, 4.7)])
def test_water_runs_out_of_a_hatch_that_lies_under_it(pitch, most):
    # FAILED: all 6.0 m3 stay in the leaning tank, its open hatch up to 1 m under water; from 50 - 60 deg on it runs out.
    w = play(C.World([C.Container(hatch_tank(), "Water", 1.0)]),
             [F([at(0, 0, 4, pitch=pitch * min(k / 20, 1))], [(1.0,)]) for k in range(400)])
    books(w)
    assert inside(w) < most


def test_a_closed_tank_is_not_overfilled_by_another_kind():
    # FAILED: 6.34 m3 loose in a tank of 6.00, 6 - 10 cm over its roof.
    s = C.Shape(*sheets(((0, 0, 0), (3, 2, 1), True)))
    w = play(C.World([C.Container(s, "Water", .45)], [C.Source("Rubble", into=0)]), [F([at()], sources=[(at(), 3.0)])] * 60)
    assert w.containers[0].volume < s.level * 1.01


@pytest.mark.parametrize("what", ["a canal round a bin", "a U round a bin"])
def test_a_room_that_goes_round_another_one_counts(what):
    # The canal FAILED: 7.0 of 12 m3, the outer room is taken for the hollow between two skins (12 before the mending). The U holds.
    if what[2] == "c":
        v, t = sheets(((0, 0, 0), (4, 3, 1), False), ((.4, .4, 0), (3.6, 2.6, 1), False))
    else:
        v, t = sheets(((0, 0, 0), (4, .5, 1), False), ((0, .5, 0), (.5, 3, 1), False), ((3.5, .5, 0), (4, 3, 1), False),
                      ((.5, .5, 0), (3.5, 3, 1), False))
        k = np.ones(len(t), bool)                                       # (no walls inside the U)
        for n, q in enumerate(v[t]):
            y = np.ptp(q[:, 1]) < 1e-9 and abs(q[0, 1] - .5) < 1e-9 and (q[:, 0].max() <= .5 or q[:, 0].min() >= 3.5)
            k[n] = not y
        t = t[k]
    assert C.Shape(v, t).level == pytest.approx(12, rel=.05)


@pytest.mark.parametrize("what", ["a round tank drawn leaning", "a pyramid"])
def test_a_closed_tank_of_any_form_is_a_tank(what):
    # FAILED: NoInside: each fills less than a fifth of its box. (A ring-shaped one is still refused: it looks like a bed without
    # its floor, tasks/0898/MATERIAL-API.md 5.)
    if what == "a pyramid":
        v = np.array([(0, 0, 0), (2, 0, 0), (1, 1.7, 0), (1, .6, 1.6)], float)
        t, true = np.array([(0, 1, 2), (0, 1, 3), (1, 2, 3), (2, 0, 3)]), 2 * 1.7 / 2 * 1.6 / 3
    else:
        v, t = C.turned([(0, 1), (10, 1)]).own
        v, true = v @ at(pitch=30, yaw=30)[:3, :3].T, 10 * math.pi
    assert C.Shape(v, t).level == pytest.approx(true, rel=.08)


def test_a_wide_roof_holds_what_falls_on_it():
    # FAILED: on a roof 16 m wide it is let through after 60 bounces, 0.5 m3 at once in the tank (up to 14 m wide: 0).
    s = C.Shape(*sheets(((-10, -8, 0), (10, 8, 2), True)))
    w, worst = C.World([C.Container(s, "Water", 0.0)], [C.Source("Gravel", .2, 1.0)], floor=-3.0), 0.0
    for k in range(230):
        w.step(F([at(0, 0, 1)], sources=[(at(0, .1, 5, pitch=90), 2.0 if k < 60 else 0)]), .04 if k else 0)
        p = w.air
        worst = max(worst, float(p[(abs(p[:, 0]) < 9.8) & (abs(p[:, 1]) < 7.8) & (p[:, 2] > 1) & (p[:, 2] < 2.9), C.MUCH].sum()))
    assert worst < 1e-6


def test_water_flows_in_very_slow_motion_too(skip_):
    # FAILED: at 1000 pictures a second it stays 1 deg leaning for good (from 500 a second down it flows): "lies still" is a
    # speed and a height per picture, not per second.
    c = C.Container(skip_, "Water", .5)
    w = C.World([c])
    w.step(F([at()]), 0)
    M = c.M.copy()
    for _ in range(300):
        w.step(F([at(pitch=-1)]), .001)
    assert np.abs(c.M - M).max() * c.loose / c.view.area > .002
