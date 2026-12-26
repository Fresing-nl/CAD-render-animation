"""A vehicle rides over the ground (task 0847c), the sums: core/vehicle_ground.py (the ground under the wheels) and
core/vehicle_ride.py (body, springs, tyres). No Blender; in Blender: tests/test_vehicle_ride_app.py."""

from __future__ import annotations

import math
import os
import sys
import time
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

import steady  # noqa: E402
from fresing_render.core import vehicle_ground as VG  # noqa: E402
from fresing_render.core import vehicle_ride as R  # noqa: E402
from fresing_render.core import vehicle_rig as V  # noqa: E402


def vehicle(xs, half, r, suspension, travel=0.1, w=0.25, twin=(), steered=(0,)):
    axles = []
    for i, x in enumerate(xs):
        sides = {s: {"wheel": {"parts": [f"{i}{s}"], "at": [x, y, r], "r": r, "w": w, "axis": [0, 1, 0], "twin": i in twin}}
                 for s, y in (("L", half), ("R", -half))}
        axles.append({"name": f"Axle {i + 1}", "steered": i in steered, "suspension": suspension, "travel": [-travel, travel],
                      "sides": sides})
    return {"format": 1, "name": "Test", "axles": axles}


CAR = vehicle((0.0, -2.8), 0.8, 0.34, V.SIMPLE)
TRUCK = vehicle((0.0, -4.8), 1.0, 0.5, V.RIGID, 0.12, 0.3, twin=(1,))
CART = vehicle((0.0, -1.6), 0.5, 0.25, V.NONE)
CRANE = vehicle((0.0, -1.65, -4.4, -6.0), 1.15, 0.65, V.SIMPLE, 0.15, 0.4, steered=(0, 1))
ALL = {"car": CAR, "truck": TRUCK, "cart": CART, "crane": CRANE}


def level(x, y):
    return np.zeros(np.shape(x))


def way(speed, seconds, fps=25.0, bend=0.0, heading=0.0, fn=level, at=0.0, x0=0.0):
    """A drive: ``speed`` and ``bend`` (1 / R) numbers or functions of the time."""
    sub = 40
    t = np.arange(int(seconds * fps) * sub + 1) / fps / sub
    v, k = (np.array([q(a) for a in t]) if callable(q) else np.full(len(t), float(q)) for q in (speed, bend))

    def along(d):
        return np.r_[0.0, np.cumsum(d[1:] + d[:-1]) / 2 / fps / sub]
    h = heading + along(v * k)
    x, y = x0 + along(v * np.cos(h)), along(v * np.sin(h))
    x, y, h, v, k = (q[::sub] for q in (x, y, h, v, k))
    track = SimpleNamespace(u=v, v=0 * v, r=v * k, heading=h)
    return R.way_of(track, x, y, h, np.asarray(fn(x, y), float), at, fps)


def ride(spec, w, fn=level, **more):
    ground = more.pop("ground", None) or VG.Flat(fn)
    r = R.solve(spec, w, ground, **more)
    r.gap = R.planted(spec, r, ground, w) * 1000
    return r


def box(x0, y0, z0, x1, y1, z1):
    P = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    F = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4],
                  [1, 5, 7], [1, 7, 3]])
    return P, F


def line(x0, x1, z=0.0, n=300, y=0.0):
    return np.stack([np.linspace(x0, x1, n), np.full(n, y)], -1), np.full(n, z)


# ------------------------------------------------------------------------------------------------ the ground

def test_a_mesh_is_read_to_the_node_and_across_tiles():
    n = 401
    q = np.linspace(-20, 20, n)
    X, Y = np.meshgrid(q, q, indexing="ij")

    def hills(x, y):
        return 0.2 * np.sin(0.8 * x) * np.cos(0.6 * y) + 0.05 * x
    P = np.stack([X.ravel(), Y.ravel(), hills(X, Y).ravel()], -1)
    i = (np.arange(n - 1)[:, None] * n + np.arange(n - 1)).ravel()
    F = np.r_[np.stack([i, i + n, i + n + 1], -1), np.stack([i, i + n + 1, i + 1], -1)]
    xy = np.stack([np.linspace(-18, 18, 300)] * 2, -1)
    g = VG.Fine([(xy, hills(*xy.T))], 1.5, 0.5)
    g.triangles(P, F[:, ::-1])                                         # drawn inside out: still the ground
    rng = np.random.default_rng(3)
    x = rng.uniform(-18, 18, 4000)
    y = x + rng.uniform(-1.4, 1.4, 4000)
    assert np.abs(g.height(x, y, hills(x, y)) - hills(x, y)).max() < 1e-3
    seam = g.x0 + g.size * np.round((x - g.x0) / g.size)               # both sides of every border between tiles
    a, b = (g.height(seam + e, seam + (y - x), hills(seam, seam)) for e in (-1e-7, 1e-7))
    assert np.abs(a - b).max() < 1e-5


def test_a_kerb_a_roof_and_a_bridge():
    g = VG.Fine([line(0, 40)], 1.5, 0.4)
    for b in (box(-5, -5, -1, 50, 5, 0), box(10, -0.5, 0, 11, 0.5, 0.1), box(20, -3, 2.5, 25, 3, 2.7), box(30, -3, 0.0, 31, 3, 1.5)):
        g.triangles(*b)
    x = np.array([9.9, 10.5, 11.1, 22.0, 30.5])
    assert np.allclose(g.height(x, 0 * x, 0 * x), [0, 0.1, 0, 0, 0], atol=1e-6)      # (a wall and a roof are no ground)
    # under a bridge first, over it later: one spot, two heights
    x = np.r_[np.linspace(-30, 30, 600), np.linspace(30, 0, 300), np.zeros(600)]
    y = np.r_[np.zeros(600), np.linspace(0, 30, 300), np.linspace(30, -30, 600)]
    z = np.r_[np.zeros(600), np.linspace(0, 5, 300), np.full(600, 5.0)]
    g = VG.Fine([(np.stack([x, y], -1), z)], 1.5, 0.4)
    g.triangles(*box(-40, -3, -1, 40, 3, 0))
    g.triangles(*box(-3, -40, 4.5, 3, 40, 5))
    assert np.allclose(g.height(np.zeros(2), np.zeros(2), np.array([0.0, 5.0])), [0.0, 5.0], atol=1e-6)
    lo, hi = np.array([[100.0, 0, 0], [-3, -40, 4.5]]), np.array([[101.0, 1, 1], [3, 40, 5]])
    assert g.touches(lo, hi).tolist() == [False, True]


def test_where_nothing_is_the_floor_counts():
    g = VG.Fine([line(0, 10)], 1.0, 0.4)
    g.triangles(*box(-2, -3, -1, 5, 3, 0))
    g.floor(-0.3)
    assert np.allclose(g.height(np.array([4.0, 8.0]), np.zeros(2), np.zeros(2)), [0.0, -0.3], atol=1e-6)


def test_the_terrain_and_a_deck_on_it():
    def hill(x, y):
        return 0.1 * x + 0.02 * y
    xy, _z = line(0, 20)
    g = VG.Fine([(xy, np.where(xy[:, 0] < 11, hill(*xy.T), 1.2))], 1.0, 0.4)
    g.function(hill, (-50, -50, 12, 50))
    g.triangles(*box(11, -3, 0.5, 30, 3, 1.2))
    x = np.array([3.0, 7.77, 15.0])
    assert np.allclose(g.height(x, x / 9, 0 * x), [hill(3, 1 / 3), hill(7.77, 7.77 / 9), 1.2], atol=1e-5)


def test_a_wheel_meets_a_kerb_before_its_middle_does():
    def kerb(x, y):
        return np.where(x >= 0, 0.1, 0.0)
    x = np.array([-1.0, -0.25, -0.1, 0.5])
    got = VG.rest(VG.Flat(kerb), x, 0 * x, 0 * x, 0 * x, 0.4, 0.2)
    assert np.allclose(got, [0.4, 0.1 + math.sqrt(0.16 - 0.0625), 0.1 + math.sqrt(0.15), 0.5], atol=6e-3)


def test_a_very_long_way_gets_coarser_cells_not_more_memory():
    xy, z = line(0, 30_000, n=20_000)
    g = VG.Fine([(xy, z)], 1.0, 0.4)
    assert len(g) <= VG.MOST_TILES and g.cell > VG.CELL


# ------------------------------------------------------------------------------------------------ the ride

@pytest.mark.parametrize("name", ALL)
def test_standing_still_nothing_moves(name):
    """Also on a slope and with a wheel on a stone: not a hair, from the first picture to the last."""
    for fn in (level, lambda x, y: 0.2 * x - 0.12 * y, lambda x, y: 0.1 * x + 0.05 * (np.hypot(x, y - 0.8) < 0.3)):
        r = ride(ALL[name], way(0.0, 4.0, heading=0.7, fn=fn), fn)
        assert np.ptp(r.place, axis=0).max() < 1e-9 and r.tail == 0
        assert max(np.ptp(v) for v in r.travel.values()) < 1e-9 and not r.notes


@pytest.mark.parametrize("name", ALL)
def test_on_the_flat_it_stands_as_drawn(name):
    r = ride(ALL[name], way(4.0, 3.0))
    want = np.eye(4) + np.zeros((len(r.place), 4, 4))
    want[:, 0, 3] = np.arange(len(r.place)) * 4 / 25
    assert np.abs(r.place - want).max() < 1e-6 and np.abs(np.stack(list(r.travel.values()))).max() < 1e-6


@pytest.mark.parametrize("name", ALL)
@pytest.mark.parametrize("slope", [(0.25, 0.0), (0.0, 0.15), (-0.2, 0.1)])
def test_a_slope_is_driven_like_the_flat(name, slope):
    """Any slope, any way over it: the wheels are on it, the body lies along it, and it climbs without swinging."""
    def fn(x, y):
        return slope[0] * x + slope[1] * y
    r = ride(ALL[name], way(5.0, 4.0, heading=0.4, fn=fn), fn)
    assert np.abs(r.gap).max() < 12.0 and np.ptp(r.pitch) < 1e-4 and np.ptp(r.roll) < 1e-4
    up = r.place[:, :3, 2]
    n = np.array([-slope[0], -slope[1], 1.0]) / math.sqrt(1 + slope[0] ** 2 + slope[1] ** 2)
    assert np.degrees(np.arccos(np.clip(up @ n, -1, 1))).max() < 2.0


def test_the_nose_dips_when_it_brakes_and_lifts_when_it_starts():
    def speed(t):
        return min(3.0 * t, 9.0) if t < 6 else max(9.0 - 4.0 * (t - 6), 0.0)
    for spec in (CAR, TRUCK):
        w = way(speed, 9.0)
        r = ride(spec, w)
        p = np.degrees(r.pitch[:len(w.x)])
        a = w.along
        start, brake = p[(a > 2.9)][5:].mean(), p[(a < -3.9)][5:].mean()
        c = R.CLASSES[R.class_of(spec)]
        assert start == pytest.approx(c.dive * 3.0 / 9.81, rel=0.15) and brake == pytest.approx(-c.dive * 4.0 / 9.81, rel=0.15)
        assert p[-1] == pytest.approx(0.0, abs=0.6) and p[int(6 * 25) - 5] == pytest.approx(0.0, abs=0.1)


def test_it_leans_out_of_a_bend():
    for spec in (CAR, TRUCK, CRANE):
        for side in (1.0, -1.0):                                       # + = to the left: its left side goes up
            r = ride(spec, way(8.0, 8.0, bend=lambda t, s=side: s * 0.04 * min(t, 1.0)))
            lean = np.degrees(r.roll[100:200].mean())
            assert lean == pytest.approx(side * R.CLASSES[R.class_of(spec)].lean * 64 * 0.04 / 9.81, rel=0.1)


def test_the_settings_do_what_they_say():
    def lean(**f):
        return abs(np.degrees(ride(TRUCK, way(8.0, 8.0, bend=0.03), feel=R.Feel(**f)).roll[120:200].mean()))
    plain = lean()
    assert lean(lean=2.0) == pytest.approx(2 * plain, rel=0.02) and lean(lean=0.0) < 1e-6
    assert lean(load=1.0) > 1.7 * plain and lean(firm=1.0) < 0.75 * plain and lean(firm=0.0) > 1.3 * plain
    assert lean(stabiliser=0.0) > 1.2 * plain > plain > 1.2 * lean(stabiliser=2.0)       # the number that puts a truck right
    z = {q: ride(TRUCK, way(0.0, 1.0), feel=R.Feel(load=q)) for q in (0.0, 0.5, 1.0)}
    assert z[0.0].place[0, 2, 3] == pytest.approx(0.0, abs=1e-9)
    down = [min(z[q].travel[k][0] for k in z[q].travel) for q in (0.5, 1.0)]
    assert 0.015 < down[0] < down[1] <= 0.6 * 0.12 + 1e-3               # it stands lower, and keeps room to spring


def test_a_bump_is_rolled_over():
    def hump(x, y):
        return 0.075 * np.clip(1 - ((x - 15) / 1.85) ** 2, 0, None)
    for spec in (CAR, TRUCK):
        r = ride(spec, way(4.0, 8.0, fn=hump), hump)
        assert np.percentile(np.abs(r.gap), 95) < 8.0 and np.abs(r.gap).max() < 20.0
        t = r.travel["1L"]
        assert 0.01 < t.max() < 0.075 and np.abs(t[-1]) < 2e-3        # the spring takes a part, and it settles
        one = ride(spec, way(4.0, 8.0, fn=hump), lambda x, y: hump(x, y) * (y > 0))
        assert np.degrees(one.roll.min()) < -0.2 or np.degrees(one.roll.max()) > 0.2


def test_over_a_crest_it_flies_as_a_stone_does():
    """The carrying plane's own speeding up is counted: with no wheel on the ground the middle of the weight falls."""
    def hill(x, y):
        return 2.0 * np.exp(-((x - 60) / 9) ** 2)
    for spec in (CAR, TRUCK):
        w = way(14.0, 8.0, fps=100.0, fn=hill)
        r = ride(spec, w, hill)
        n = len(w.x)
        z = (r.place[:n] @ [R.Body(spec).mid, 0, 0, 1.0])[:, 2]
        free = np.nonzero(r.air[:, :n].all(0))[0][3:-3]
        fall = np.gradient(np.gradient(z, 0.01), 0.01)[free]
        assert len(free) > 4 and np.abs(fall + 9.81).max() < 0.8 and "leave the ground at" in r.notes[0]
        slow = ride(spec, way(7.0, 14.0, fn=hill), hill)
        assert not slow.air.any() and not slow.notes and np.abs(slow.gap).max() < 20.0
        assert ride(spec, w, hill, crest=False).air[:, :n].all(0).sum() == 0     # (what the study left out)


def test_a_hard_landing_does_not_sink_in():
    def hill(x, y):
        return 1.5 * np.exp(-((x - 60) / 7) ** 2)
    for spec in (CAR, TRUCK):
        w = way(18.0, 7.0, fn=hill)
        r = ride(spec, w, hill)
        assert r.gap.min() > -130.0 and np.isfinite(r.place).all()
        for i, s, _d in V.stations(spec):
            assert np.abs(r.travel[V.key(i, s)]).max() <= V.travel_of(spec["axles"][i], s)[1] + 1e-9


def test_it_comes_to_rest_after_the_drive_and_a_second_drive_goes_on_from_there():
    stop = way(lambda t: max(8.0 - 4.0 * t, 0.0), 2.0)
    r = ride(CAR, stop)
    n = len(stop.x)
    assert 5 < r.tail < 60 and len(r.place) == n + r.tail == len(r.state[1]) + n - 1
    assert abs(r.pitch[n - 1]) > math.radians(0.3) and abs(r.pitch[-1]) < math.radians(0.02)
    step = np.abs(np.diff(r.pitch))
    assert step[n - 1:].max() < math.radians(0.25)                     # no jump where the drive ends
    on = way(lambda t: 2.0 * t, 2.0, x0=float(stop.x[-1]))
    r2 = ride(CAR, on, state=(r.state[0], r.state[1][3]))
    assert np.abs(r2.place[0] - r.place[n - 1 + 3]).max() < 1e-4
    away = ride(CAR, way(1.0, 1.0, x0=500.0), state=(r.state[0], r.state[1][3]))      # it starts elsewhere: at rest
    assert abs(away.pitch[0]) < 1e-9


def test_backwards_and_the_metres_each_wheel_rolled():
    r = ride(CAR, way(-3.0, 4.0))
    assert all(v[-1] == pytest.approx(-12.0, abs=1e-6) for v in r.rolled.values())
    r = ride(CAR, way(3.0, 4.0, bend=0.1, at=-2.8))                    # round the rear axle, 10 m, to the left
    assert r.rolled["2L"][-1] == pytest.approx(12 * 0.92, abs=0.02) and r.rolled["2R"][-1] == pytest.approx(12 * 1.08, abs=0.02)
    assert r.rolled["1L"][-1] == pytest.approx(12 * math.hypot(0.92, 0.28), abs=0.03)


def test_pictures_per_second_do_not_change_the_ride():
    def fn(x, y):
        return 0.03 * np.sin(1.3 * x) * np.cos(0.9 * y + 0.4)
    a = ride(CAR, way(5.0, 6.0, fps=24.0, fn=fn), fn)
    b = ride(CAR, way(5.0, 6.0, fps=60.0, fn=fn), fn)
    k = min(6 * 24, len(a.pitch) - 1)
    pa, pb = a.pitch[:k + 1:2], b.pitch[:int(k * 2.5) + 1:5]
    assert np.degrees(np.abs(pa[5:] - pb[5:len(pa)])).max() < 0.12


@pytest.mark.parametrize("bad", ["ride", {"load": "x", "firm": None}, {"load": float("nan"), "lean": 1e9, "class": "BOAT"}, [], 3])
def test_a_damaged_text_rides_plainly(bad):
    f = R.feel_of(dict(CAR, ride=bad))
    assert f.load == 0.0 and f.firm == 0.5 and f.lean in (1.0, 3.0)
    ride(dict(CAR, ride=bad if isinstance(bad, dict) else {}), way(1.0, 0.5))


def test_which_kind_of_vehicle():
    assert [R.class_of(ALL[n]) for n in ALL] == ["CAR", "TRUCK", "FORKLIFT", "TRUCK"]
    assert R.class_of(CAR, "truck") == "TRUCK" and R.class_of(dict(TRUCK, ride={"class": "car"}), "truck") == "CAR"
    three = {"format": 1, "axles": [CART["axles"][0], {"suspension": V.NONE, "sides": {
        "M": {"wheel": {"parts": ["m"], "at": [-1.4, 0, 0.2], "r": 0.2, "w": 0.1}}}}]}
    r = ride(three, way(2.0, 3.0, fn=lambda x, y: 0.05 * x), lambda x, y: 0.05 * x)
    assert np.abs(r.gap).max() < 8.0
    for n in (1, 2):                                                   # one frame, two frames
        assert len(ride(CAR, way(1.0, (n - 1) / 25)).pitch) >= n


def rough(seed=4):
    rng = np.random.default_rng(seed)
    a = [(rng.uniform(0.3, 6), rng.uniform(0, 6.3), rng.uniform(0, 6.3)) for _ in range(24)]
    return lambda x, y: sum(0.012 / np.sqrt(1 + k * k) * np.sin(k * (x * math.cos(q) + y * math.sin(q)) + p) for k, q, p in a)


def test_a_kilometre_in_time():
    fn = rough()
    w = way(10.0, 100.0, bend=lambda t: 0.02 * math.sin(t / 9), fn=fn)

    def one():
        g = VG.Fine([(np.stack([w.x + math.cos(1) * 0, w.y], -1), w.z)], 4.2, 0.5)
        g.function(fn)
        one.r = ride(CAR, w, ground=g)
    t, y = steady.best(one, 2, clock=time.thread_time)
    assert steady.scaled(t, y) < 11.0, (t, y)
    g = one.r.gap
    assert -15.0 < np.percentile(g, 5) and np.percentile(g, 95) < 15.0 and np.abs(g).max() < 70.0


# ------------------------------------------------------------------------------ what the independent tester broke (task 0847c)

@pytest.mark.parametrize("load, lean", ((0.0, 1.0), (1.0, 1.0), (1.0, 3.0)))
def test_it_never_tips_over_on_flat_ground(load, lean):
    long = vehicle((0, -16.0), 1.0, 0.5, V.RIGID, 0.12, 0.3, twin=(1,))
    cart = vehicle((0, -1.6), 0.5, 0.25, V.NONE)
    for spec in (CAR, TRUCK, long, cart):
        feel = R.Feel(load, 0.5, lean)
        brakes = R.solve(spec, way(lambda t: max(12.0 - 9.0 * max(t - 1.0, 0.0), 0.0), 3.0), VG.Flat(lambda x, y: 0.0 * x), feel)
        bends = R.solve(spec, way(10.0, 3.0, bend=lambda t: 0.06 * min(t, 1.0)), VG.Flat(lambda x, y: 0.0 * x), feel)
        most = 8.0 + 4.0 * lean                                        # (three times as real leans further, and stays up)
        assert np.degrees(np.abs(brakes.pitch).max()) < most and np.degrees(np.abs(bends.roll).max()) < most
        assert np.degrees(abs(brakes.pitch[-1])) < 2.0


def test_a_box_or_a_hole_in_the_way_does_not_throw_it():
    flat = lambda x, y: 0.0 * np.asarray(x, float)                     # noqa: E731
    for spec in (CAR, TRUCK):
        for h, most in ((0.7, 0.8), (-0.5, 0.9), (-3.0, 0.9)):
            fn = lambda x, y, h=h: np.where((np.abs(x - 6.0) < 0.5) & (y > (0.3 if h > 0 else -9.0)), h, 0.0)      # noqa: E731
            r = R.solve(spec, way(1.5, 8.0, fn=flat), VG.Flat(fn))
            assert r.place[:, 2, 3].max() < most and np.degrees(np.abs(r.pitch).max()) < 20.0
            if spec is CAR or h > 0:                                   # (a truck's wheel spans most of the hole)
                assert "too steep to drive over" in r.notes[0] and " m: lead the path round" in r.notes[0]
            assert np.abs(r.pitch[-1]) < 1e-3


def test_a_load_does_not_press_the_tyres_into_the_ground_and_falls_as_fast():
    for spec in (CAR, TRUCK, vehicle((0, -1.6), 0.5, 0.25, V.NONE)):
        ground = VG.Flat(lambda x, y: 0.0 * x)
        w = way(2.0, 1.0)
        assert np.abs(R.planted(spec, R.solve(spec, w, ground, R.Feel(1.0)), ground, w)).max() < 1e-3
    hill = lambda x, y: 2.0 * np.exp(-((np.asarray(x, float) - 60.0) / 9.0) ** 2)      # noqa: E731
    w = way(14.0, 8.0, fps=100.0, fn=hill)
    r = R.solve(TRUCK, w, VG.Flat(hill), R.Feel(1.0))
    n = len(w.x)
    z = (r.place[:n] @ [R.Body(TRUCK, R.Feel(1.0)).mid, 0.0, 0.0, 1.0])[:, 2]
    up = np.nonzero(r.air[:, :n].all(0))[0][4:-4]
    assert len(up) > 5 and np.abs(np.gradient(np.gradient(z, 0.01), 0.01)[up] + 9.81).max() < 0.8


def test_standing_beside_a_hole_with_every_setting_at_its_end():
    fn = lambda x, y: 0.4 * x - 0.3 * y - 0.4 * (np.hypot(x, y - 0.8) < 0.8)             # noqa: E731
    r = R.solve(TRUCK, way(0.0, 3.0, fn=fn), VG.Flat(fn), R.Feel(1.0, 0.0, 3.0))
    assert np.ptp(r.place, axis=0).max() < 1e-3


def test_what_cannot_stand_by_itself_is_said():
    one = {**CAR, "axles": CAR["axles"][:1]}
    assert R.why_not(one) == "has one axle only" and R.why_not(CAR) == "" == R.why_not(TRUCK)
    with pytest.raises(ValueError, match="one axle"):
        R.Body(one)
    for bad in ("ride", 7, None, [1]):
        assert R.class_of({**CAR, "ride": bad}) == "CAR"
