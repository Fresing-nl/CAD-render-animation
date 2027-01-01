"""Material in a bed, bucket, hopper, drum or tank (task 0898a, ``core/carried.py``, ``carried_marks.py``) on invented shapes, no
Blender. The insides themselves: ``test_carried_shape.py``; the independent tester's: ``test_carried_breaks.py``."""

import math
import time

import numpy as np
import pytest

from fresing_render.core import carried, soil
from fresing_render.core import carried_marks as marks
from tests import steady

KINDS = list(carried.KINDS)
SOLID = [k for k in KINDS if k not in ("Mud", "Fresh concrete", "Water")]
BED = carried.bed(5.4, 2.3, 1.2)
BOX = carried.bed(2.6, 1.7, 0.8, gate=False, name="The skip")
BUCKET = carried.trough([(0.60, 1.05), (0.0, 1.05), (-0.55, 0.80), (-0.65, 0.35), (-0.38, 0.05), (0.65, 0.0)], 1.5, up=None)


def at(x=0.0, y=0.0, z=0.0, pitch=0.0, yaw=0.0, roll=0.0):
    a, b, c = (math.radians(q) for q in (yaw, pitch, roll))
    Y = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    P = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    R = np.array([[1, 0, 0], [0, math.cos(c), -math.sin(c)], [0, math.sin(c), math.cos(c)]])
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = Y @ P @ R, (x, y, z)
    return M


def run(w, frames, dt=0.04):
    for k, f in enumerate(frames):
        w.step(f, dt if k or w._begun else 0.0)
    return w


def ok(w, share=0.005):
    """The books, added up here again and not only by ``error``."""
    p = w.parts()
    assert all(np.isfinite(q) for q in p.values()), p
    assert abs(w.error()) <= max(share * max(w.given + w.lifted, 0), 1e-6), (w.error(), p)
    for c in w.containers:
        assert np.isfinite(c.M).all() and c.M.min() >= -1e-9
        assert not c.M[c.view.void].any()                                    # nothing in the walls
    return True


def steepest(c):
    """How steep its surface lies (degrees), looked at over 0.4 m, away from where it is thin."""
    V = c.view
    h = (c.M + c._coat()) * c.loose / V.area
    top, n = np.where(V.void, 0, V.floor) + h, max(1, round(0.4 / V.dx))
    deep = h > 0.05
    d = np.abs(top[:, n:] - top[:, :-n])[deep[:, n:] & deep[:, :-n]] / (n * V.dx)
    return math.degrees(math.atan(np.percentile(d, 98)))


# ---- in ------------------------------------------------------------------------------------------------------------------------


def poured(kind, much=1.6):
    c = carried.Container(BOX, kind)
    w = carried.World([c], [carried.Source(kind, 0.3)])
    n = 100
    run(w, [carried.Frame([at()], None, [], [((1.3, 0.0, 2.2), much / (n * 0.04))]) for _ in range(n + 1)])
    run(w, [carried.Frame([at()])] * (400 if kind == "Water" else 100))
    return w, c


@pytest.mark.parametrize("kind", KINDS)
def test_poured_at_a_point_it_comes_to_rest_at_its_slope(kind):
    w, c = poured(kind)
    ok(w)
    assert abs(c.volume - 1.6) < 0.01
    slope = carried.KINDS[kind].slope
    assert steepest(c) < slope + 5
    top = np.where(c.view.void, -9, c.view.floor + c.M * c.loose / c.view.area)
    if kind in SOLID:                                                         # a heap where it was poured
        assert steepest(c) > slope - 8
        j, i = np.unravel_index(top.argmax(), top.shape)
        assert math.hypot(c.view.x[i] - 1.3, c.view.y[j]) < 0.25
    else:                                                                     # it runs out level
        assert np.ptp(top[~c.view.void]) < (0.02 if kind == "Water" else 0.25)


@pytest.mark.parametrize("full", [0.25, 0.5, 1.0])
@pytest.mark.parametrize("kind", ["Dry sand", "Clay", "Water"])
def test_put_in_full_half_or_a_quarter_it_stays(full, kind):
    c = carried.Container(BED, kind, full)
    w = run(carried.World([c]), [carried.Frame([at()])] * 60)
    ok(w)
    assert abs(c.volume - full * c.holds) < 0.03 * c.holds + 1e-9
    if kind == "Water":
        assert abs(c.holds - BED.level) < 0.01


def test_too_much_runs_over_and_lands_on_the_floor():
    c = carried.Container(BOX, "Gravel", m3=6.0)
    w = run(carried.World([c]), [carried.Frame([at(z=0.05)])] * 100)
    ok(w)
    assert c.volume < 5.0 and w.heaps["Gravel"].f.volume() > 0.7


# ---- carried -------------------------------------------------------------------------------------------------------------------


def drive(c, brake, n=60):
    """25 pictures at speed, then ``brake`` m/s2 for a second."""
    x, v, path = 0.0, 8.0, []
    for k in range(n):
        v = max(0.0, v - 0.04 * brake * (25 < k <= 50))
        x += v * 0.04
        path.append(carried.Frame([at(x, z=1.0)]))
    return path


def test_water_swings_when_it_brakes_and_comes_level_again():
    c = carried.Container(BED, "Water", 0.4)
    w, high = carried.World([c]), []
    path = drive(c, 3.0)
    for k, f in enumerate(path + [path[-1]] * 400):
        w.step(f, 0.04 if k else 0)
        h = c.M * c.loose / c.view.area
        high.append(h[:, -8:].mean() - h[:, :8].mean())                       # front - rear
    ok(w)
    assert abs(high[24]) < 0.02                                               # a film that begins at full speed: no jolt
    assert max(high[26:60]) > 0.25                                            # it runs to the front
    assert max(np.abs(high[-20:])) < 0.03
    assert abs(c.volume - 0.4 * BED.level) < 1e-6                             # and none went over the edge


def test_it_shakes_down_a_little_when_carried():
    c = carried.Container(BED, "Dry sand", 0.6)
    w = carried.World([c])
    w.step(carried.Frame([at()]), 0)
    before = c.volume
    run(w, [carried.Frame([at(0.3 * k)]) for k in range(1, 700)])
    ok(w)
    assert 0.95 < c.volume / before < 0.985


def test_filled_above_the_edge_it_spills_when_it_brakes_hard():
    c = carried.Container(BED, "Water", 1.0)
    w = run(carried.World([c]), drive(c, 5.0))
    ok(w)
    assert w.away > 0.5 and c.volume < BED.level - 0.5


# ---- out -----------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("kind", ["Dry sand", "Clay", "Gravel", "Fresh concrete"])
def test_a_tipper_empties_onto_a_floor(kind):
    c = carried.Container(BED, kind, m3=6.0)
    w = carried.World([c])
    slope, angle, left = carried.KINDS[kind].slope, 0.0, None
    for k in range(400):
        a = min(k * 0.35, 55)
        w.step(carried.Frame([at(0.02 * max(0, min(k - 150, 150)), z=1.2, pitch=-a)], [[min(k / 20, 1)]]), 0.04 if k else 0)
        if left is None and w.heaps and w.heaps[kind].f.volume() > 0.3:
            left, angle = k, a
    ok(w)
    assert c.volume < 0.05 * 6 + 5.4 * 2.3 * 2 * carried.KINDS[kind].sticks
    assert w.heaps[kind].f.volume() * carried.KINDS[kind].swell > 5.0
    if kind == "Gravel":
        assert slope - 22 < angle < slope + 12                                # it goes at its angle, not at once
    s = w.heap(carried.KINDS[kind])
    x, y = np.meshgrid(np.arange(-5, 5, 0.1), np.arange(-4, 4, 0.1))
    z = s.height(x, y)
    assert z.max() > (0.15 if kind == "Fresh concrete" else 0.7)
    assert abs((x * z).sum() / z.sum()) < 2.5                                 # behind the truck, not somewhere else


def test_a_shut_tailgate_holds_and_its_opening_sets_how_much_runs():
    left = []
    for o in (0.0, 0.05, 1.0):
        c = carried.Container(BED, "Grain", m3=4.0)
        w = run(carried.World([c]), [carried.Frame([at(z=1.2, pitch=-min(k, 40))], [[o]]) for k in range(110)])
        ok(w)
        left.append(c.volume)
    assert left[0] > 3.97 and left[0] > left[1] + 0.5 and left[1] > left[2] + 1.0, left


def test_a_hopper_runs_out_below_and_into_the_next():
    top = carried.Container(carried.hopper((2, 2), (0.5, 0.5), 1.2, box=0.4, name="The silo"), "Grain", 0.8)
    skip = carried.Container(BOX, "Grain")
    w = carried.World([top, skip])
    path = [carried.Frame([at(1.3, z=1.4), at()], [[1.0 if 10 < k < 60 else 0.0]]) for k in range(140)]
    run(w, path[:40])
    s = [q for q in w.streams() if q.source == 0]
    assert len(s) == 1 and 0.2 < s[0].wide.mean() < 0.7 and (np.diff(s[0].at[:, 2]) < 0).any() and s[0].speed.max() > 1.5
    run(w, path[40:])
    ok(w)
    assert skip.volume > 0.5 and not w.heaps
    assert abs(w.parts()["containers"] - w.given) < 1e-6 and not len(w.streams())     # shut again: nothing in the air


def test_a_drum_empties_one_way_and_mixes_the_other():
    line = [(0, 0.55), (0.3, 0.85), (1.3, 1.15), (2.5, 1.15), (4.2, 0.55)]
    left = []
    for way in (1, -1):
        c = carried.Container(carried.turned(line, close=(True, False)), "Fresh concrete", m3=5, drum=carried.Drum(per_turn=0.05))
        w = carried.World([c])
        run(w, [carried.Frame([at(z=1.75, pitch=-13) @ at(roll=way * k * 5)]) for k in range(200)])
        ok(w)
        assert c.place[2, 2] > 0.9                                            # the material does not go round with it
        left.append(c.volume)
    assert left[0] < 4.5 and left[1] > 4.95


def test_what_sticks_stays_by_kind():
    left = {}
    for kind in ("Dry sand", "Clay"):
        c = carried.Container(BUCKET, kind, 0.8)
        w = run(carried.World([c]), [carried.Frame([at(z=3, pitch=-90 + min(k * 4, 160))]) for k in range(150)])
        ok(w)
        left[kind] = c.volume
    assert left["Dry sand"] < 0.002 < 0.04 < left["Clay"] < 0.2


# ---- the ground ----------------------------------------------------------------------------------------------------------------


def shovel(kind, digs=True):
    """An excavator's bucket goes through the live ground once and lifts."""
    v, t = BUCKET.own
    live = carried.Ground(soil.Field(kind, cell=0.05), [soil.Tool(v, t, cell=0.05)])
    c = carried.Container(BUCKET, kind, digs=(0,) if digs else ())
    w = carried.World([c], ground=live)
    keys = [(0, 0.0, 1.6, 20), (12, 0.0, -0.38, 12), (48, 3.0, -0.52, -20), (62, 3.4, 0.5, -70), (80, 4.0, 3.0, -82)]
    way = [at(*(float(np.interp(k, [q[0] for q in keys], [q[n] for q in keys])) for n in (1,)), 0.0,
              *(float(np.interp(k, [q[0] for q in keys], [q[n] for q in keys])) for n in (2, 3))) for k in range(90)]
    return w, c, [carried.Frame([M], None, [M]) for M in way]


@pytest.mark.parametrize("kind", list(soil.SOILS))
def test_a_bucket_takes_what_the_ground_misses(kind):
    w, c, path = shovel(kind)
    before = w.ground.amount()
    run(w, path)
    ok(w)
    assert abs(w.parts()["ground"] + c.firm() + w.parts()["air"]) < 1e-5       # what the ground misses is in the bucket
    assert abs(w.lifted - c.firm() - w.parts()["air"] - (w.ground.amount() - before)) < 1e-5      # (some fell back onto it)
    if kind != "Mud":
        assert 0.5 < c.volume <= c.holds * 1.1
    assert abs(w.lifted - c.firm()) < 0.02 + w.parts()["air"] + (0.5 if kind == "Mud" else 0.05)


def test_five_buckets_a_truck_and_a_heap_the_same_amount():
    v, t = BUCKET.own
    live = carried.Ground(soil.Field("Wet sand", cell=0.1), [soil.Tool(v, t, cell=0.1)])
    truck, scoop = carried.Container(BED, "Wet sand"), carried.Container(BUCKET, "Wet sand", digs=(0,))
    w = carried.World([scoop, truck], ground=live)
    keys = [(0, 0.0, 1.6, 20), (8, 0.0, -0.38, 12), (32, 3.0, -0.52, -20), (42, 3.4, 0.5, -70), (54, 4.0, 3.9, -82), (66, 9.7, 4.3, -82),
            (92, 10.0, 4.4, 65), (102, 10.0, 4.4, 65), (118, 0.0, 1.6, 20)]
    for n in range(5):
        for k in range(119):
            M = at(*(float(np.interp(k, [q[0] for q in keys], [q[1] for q in keys])),), (0.0, 1.2, -1.2, 0.5, -0.5)[n] * (k < 54 or k > 102),
                   *(float(np.interp(k, [q[0] for q in keys], [q[m] for q in keys])) for m in (2, 3)))
            w.step(carried.Frame([M, at(7.5, z=1.3)], None, [M]), 0.04 if k or n else 0)
    ok(w)
    full = truck.volume
    assert full > 3.5 and abs(truck.firm() + scoop.firm() - w.lifted) < 0.03 * w.lifted      # (a little falls off on the way)
    for k in range(230):
        w.step(carried.Frame([None, at(7.5 + 8, z=1.3, pitch=-min(k / 2, 50))], [None, [min(k / 40, 1)]], [None]), 0.04)
    ok(w)
    assert truck.volume < 0.4
    assert w.ground.height(np.array([15.0]), np.array([0.0]))[0] > 0.5        # the heap behind it


# ---- the same film --------------------------------------------------------------------------------------------------------------


def state(w):
    out = [w.air, np.array([w.given, w.away, w.lifted, w.t])]
    for c in w.containers:
        out += [c.M, np.array([c.loose, *c.push]), *[c.coats[k] for k in sorted(c.coats)]]
    for k in sorted(w.heaps):
        f = w.heaps[k].f
        out += [f.read(-60, -60, 160, 120)[0]]
    if w.ground:
        out.append(w.ground.f.read(-40, -40, 160, 80)[0])
    return out


def equal(a, b):
    return len(a) == len(b) and all(np.array_equal(p, q) for p, q in zip(a, b))


def film(limit=150, every=5):
    a = carried.Container(BED, "Gravel", 0.5)
    b = carried.Container(carried.turned([(0, 0.7), (0.2, 0.95), (5.2, 0.95), (5.4, 0.7)]), "Water", 0.5)
    w = carried.World([a, b], [carried.Source("Clay", 0.4)])
    path = [carried.Frame([at(0.1 * k, z=1.2, pitch=-min(max(k - 40, 0), 50)), at(0, 0.004 * k * k, 1.5)], [[min(k / 60, 1)]], [],
                          [((0.1 * k + 2, 0, 3.2), 1.0 if k < 50 else 0)]) for k in range(140)]
    return carried.Film(w, path, limit_mb=limit, every=every)


def test_played_jumped_gone_back_or_in_small_steps_the_same_film():
    f = film()
    at_ = {}
    for k in range(140):
        f.work(k)
        if k in (33, 77, 101, 139):
            at_[k] = state(f.world)
    ok(f.world)
    for k in (77, 33, 139, 101):                                              # there and back in the one that played
        assert f.work(k) and equal(state(f.world), at_[k]), k
    g = film(limit=0.5, every=3)                                              # straight into the middle, most states thrown away
    for k in (101, 33, 77):
        assert g.work(k) and equal(state(g.world), at_[k]), k
    h = film()
    while not h.work(77, 0.0):                                                # a step at a time
        pass
    assert equal(state(h.world), at_[77])


def test_another_movement_keeps_what_came_before_it():
    f = film()
    f.work(100)
    path = list(f.path)
    for k in range(60, 140):
        p = path[k]
        path[k] = carried.Frame([at(6.0, 0.02 * (k - 60), 1.2), p.bodies[1]], p.gates, [], p.sources)
    assert f.change(path) == 60
    assert f.change(path) == 140                                              # the same again: nothing to work out anew
    f.work(100)
    w = film().world
    g = carried.Film(w, path)
    g.work(100)
    assert equal(state(f.world), state(g.world))


# ---- how quick ------------------------------------------------------------------------------------------------------------------


def test_a_truck_being_filled_takes_5_ms_a_picture():
    """Measured on the 4-core web machine: about 2.5 ms a picture."""
    def once():
        c = carried.Container(BED, "Dry sand", 0.3)
        w = carried.World([c], [carried.Source("Dry sand", 0.5)])
        f = carried.Frame([at(z=1.2)], None, [], [((2.7, 0, 3.4), 2.5)])
        w.step(f, 0)
        for _ in range(60):
            w.step(f, 0.04)
        assert c.volume > 0.3 * c.holds + 4

    t, y = steady.best(once, 4)
    assert steady.scaled(t, y) / 60 < 0.005


def test_a_budget_is_kept():
    f = film()
    f.work(5)
    t = time.perf_counter()
    done = f.work(139, 0.02)
    assert not done and time.perf_counter() - t < 1.0


# ---- drawing --------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("closed", [False, True])
def test_the_surface_lies_in_the_container_and_holds_its_amount(closed):
    w, c = poured("Dry sand")
    p, f, high = c.surface(closed)
    assert f.max() < len(p) and len(high) == len(p) and np.isfinite(p).all()
    assert (p.min(0) > (-0.001, -0.851, -0.02)).all() and (p.max(0) < (2.601, 0.851, 1.5)).all()
    a, b, d, e = (p[f[:, n]] for n in range(4))
    n = np.cross(d - a, e - b) / 2
    if closed:
        edges = np.sort(np.concatenate([f[:, (0, 1)], f[:, (1, 2)], f[:, (2, 3)], f[:, (3, 0)]]), axis=1)
        _u, many = np.unique(edges, axis=0, return_counts=True)
        assert (many % 2 == 0).all()                                          # shut all round
        assert abs((n * (a + b + d + e) / 4).sum() / 3 - 1.6) < 0.1           # outwards, and as much as lies in it
    else:
        assert (n[:, 2] > 0).all()


def test_nothing_in_it_nothing_to_draw():
    c = carried.Container(BED)
    carried.World([c]).step(carried.Frame([at()]), 0)
    assert c.surface() is None


# ---- what is refused, in words --------------------------------------------------------------------------------------------------


def test_what_cannot_be_is_said():
    with pytest.raises(ValueError, match="No material is called 'Cheese'"):
        carried.Container(BED, "Cheese")
    with pytest.raises(ValueError, match="how full"):
        carried.Container(BED, "Clay", 1.4)
    with pytest.raises(ValueError, match="lids"):
        carried.Container(BED, "Clay", gates=[])
    with pytest.raises(ValueError, match="digs with a tool"):
        carried.World([carried.Container(BED, digs=(0,))])
    with pytest.raises(ValueError, match="fills container 3"):
        carried.World([carried.Container(BED)], [carried.Source("Water", into=3)])


# ---- marks: how a vehicle names it ----------------------------------------------------------------------------------------------


GATE = [(0, -1.15, 0), (0, 1.15, 0), (0, 1.15, 1.2), (0, -1.15, 1.2)]


def test_a_marked_bed_is_the_same_container():
    text = marks.mark("BED", [marks.lid(GATE, "bottom", by="Tailgate", full=45)], usual="Gravel", name="Bed of the test truck")
    d = marks.read(text)
    assert d["lids"][0]["by"] == "Tailgate" and d["lids"][0]["full"] == 45
    assert marks.mark(d["kind"], d["lids"], d["up"], d["name"], d["usual"]) == text        # there and back
    c = marks.container(text, *BED.own, full=0.5)
    assert c.name == "Bed of the test truck" and c.kind.name == "Gravel"
    assert abs(c.shape.level - BED.level) < 0.02 and c.gates == (carried.Gate("bottom"),)
    q = marks.container(marks.mark("BED", inside=("bed", dict(length=5.4, width=2.3, height=1.2))))
    assert abs(q.shape.level - 5.4 * 2.3 * 1.2) < 0.02


def test_a_marked_drum_empties_the_same_way_whichever_way_its_axis_points():
    line = [(0, 0.55), (0.3, 0.85), (1.3, 1.15), (2.5, 1.15), (4.2, 0.55)]
    v, t = carried.turned(line, close=(True, False)).own
    for axis, out in (((1, 0, 0), 1), ((-1, 0, 0), -1)):                       # both: right-handed about +x brings it out
        c = marks.container(marks.mark("DRUM", axis=axis, mouth=(4.2, 0, 0), out=out, per_turn=0.05), v, t, m3=5)
        w = run(carried.World([c]), [carried.Frame([at(z=1.75, pitch=-13) @ at(roll=k * 5)]) for k in range(100)])
        ok(w)
        assert c.volume < 4.8


@pytest.mark.parametrize("text", [None, "", "x", "{}", "[]", '{"v":2,"kind":"BED"}', '{"v":1,"kind":"DRUM"}', '{"v":1,"kind":"BED","lids":[{}]}',
                                  '{"v":1,"kind":"BED","up":[0,0]}', '{"v":1,"kind":"BED","up":[NaN,0,1]}', '{"v":1,"kind":"BED","usual":7e9}'])
def test_a_text_that_cannot_be_read_is_none(text):
    assert marks.read(text) is None
    with pytest.raises(ValueError):
        marks.container(text)


def test_marks_refuse_in_words():
    with pytest.raises(ValueError, match="Nothing that carries"):
        marks.mark("BAG")
    with pytest.raises(ValueError, match="axis it turns about"):
        marks.mark("DRUM")
    with pytest.raises(ValueError, match="No inside is made by"):
        marks.mark("BED", inside=("egg", {}))
    with pytest.raises(ValueError, match="three corners"):
        marks.lid(GATE[:2])


@pytest.mark.parametrize("kind", ["Wet sand", "Gravel"])
def test_impact_sheds_a_smaller_piece_downhill_and_finishes(kind):
    w = carried.World(floor=lambda x, y: -0.5 * x)
    a = w.air = np.zeros((1, 14))
    a[:, carried.KIND] = w._number(carried.KINDS[kind])
    a[:, carried.MUCH], a[:, carried.WIDE] = 0.002, 0.08
    a[:, carried.Z], a[:, carried.VZ] = 0.05, -3
    w.given = 0.002
    w.step(carried.Frame([]), 0.04)
    assert 0 < w.parts()["air"] < w.given
    assert w.air[0, carried.VX] > 0
    for _ in range(50):
        w.step(carried.Frame([]), 0.04)
        assert abs(w.error()) < 1e-6
    assert w.parts()["air"] == 0
