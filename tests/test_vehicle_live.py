"""Wheels that move while you drive (task 0916b): the sums, no Blender. ``core/vehicle_live.py`` goes from picture to picture and does not know
what comes; ``core/vehicle_ride.solve`` (Build) knows the whole way. Both must show the same."""

import numpy as np
import pytest

import test_vehicle_ride as T
from fresing_render.core import vehicle_ground as VG
from fresing_render.core import vehicle_live as L
from fresing_render.core import vehicle_ride as R
from fresing_render.core import vehicle_roll as VL
from fresing_render.core import vehicle_rig as V


def on_cells(fn):
    """The ground as ``Fine`` reads it: straight between the nodes of its cells."""
    c = VG.CELL

    def f(x, y):
        i, j = np.floor(np.asarray(x) / c), np.floor(np.asarray(y) / c)
        u, v = x / c - i, y / c - j
        a, b = ((1 - v) * fn((i + k) * c, j * c) + v * fn((i + k) * c, (j + 1) * c) for k in (0, 1))
        return (1 - u) * a + u * b
    return f


GROUND = {"flat": T.level,
          "rough": on_cells(lambda x, y: 0.05 * np.sin(1.3 * x) * np.cos(0.7 * y) + 0.02 * np.sin(5 * x + y)),
          "ramp": on_cells(lambda x, y: np.clip(x - 3.0, 0.0, 5.0) * 0.15),
          "kerb": on_cells(lambda x, y: np.where((x > 4.0) & (x < 7.0), 0.12, 0.0))}


def speed_of(t):
    return min(t, 1.5) * 3.0 if t < 5.0 else max(4.5 - (t - 5.0) * 4.0, 0.0)


def bend_of(t):
    return 0.05 * np.sin(t)


def driven(spec, w, fn, hz=60, back_at=None):
    """The way of ``w`` driven at ``hz``: (places, travels) at its pictures. ``back_at`` (s): there it goes on wildly for a while and back."""
    n, tt = len(w.x), np.arange(len(w.x)) / w.fps
    u = np.array([speed_of(t) for t in tt])
    k = np.array([bend_of(t) for t in tt])
    r = L.LiveRide(spec, VG.Flat(fn), at=w.at)
    r.start(0.0, w.x[0], w.y[0], w.heading[0], w.z[0], k[0])
    out, mark = [(r.place, r.travel)], None
    for t in np.unique(np.r_[np.arange(1, int(tt[-1] * hz) + 1) / hz, tt[1:]].round(9)):
        i = min(int(t * w.fps - 1e-6), n - 2)
        x, y, h, v, b = (float(np.interp(t, tt, a)) for a in (w.x, w.y, w.heading, u, k))
        r.go(t, x, y, h, v, 0.0, v * b, b, (u[i + 1] - u[i]) * w.fps, v * v * b)
        if back_at is not None and mark is None and t >= back_at:
            mark = r.mark()
            for q in range(1, 40):
                r.go(t + q / hz, x + 0.2 * q, y + 0.1 * q, h + 0.02 * q, 9.0, 1.0, 1.0, 0.1, -4.0, 3.0)
            r.back_to(mark)
        if abs(t * w.fps - round(t * w.fps)) < 1e-6:
            out.append((r.place, r.travel))
    return np.array([p for p, _t in out]), np.array([t for _p, t in out]).T


def hubs(spec, P, travel):
    c = np.array([V.centre(spec["axles"][w.axle]["sides"][w.side]) for w in R.Body(spec).wheels])
    return np.einsum("nij,wj->wni", P[:, :3, :3], c) + P[:, :3, 3] + P[:, :3, 2] * travel[:, :, None]


@pytest.mark.parametrize("ground", list(GROUND))
@pytest.mark.parametrize("name", ["car", "truck", "crane"])
def test_from_picture_to_picture_it_rides_as_build_has_it(name, ground):
    spec, fn = T.ALL[name], GROUND[ground]
    w = T.way(speed_of, 7.0, bend=bend_of, fn=fn)
    ref, n = R.solve(spec, w, VG.Flat(fn)), len(w.x)
    P, travel = driven(spec, w, fn)
    keys = [q.key for q in R.Body(spec).wheels]
    off = 1000.0 * np.linalg.norm(hubs(spec, P, travel) - hubs(spec, ref.place[:n], np.array([ref.travel[k][:n] for k in keys])), axis=-1).max(0)
    body = np.degrees(np.abs(P[:, 2, :2] - ref.place[:n, 2, :2])).max()
    print(name, ground, off.max(), np.percentile(off, 98), body)
    assert np.percentile(off, 98) < 5.0 and off.max() < (10.0 if ground == "kerb" else 5.0) and body < 0.3


def test_going_back_leaves_no_trace():
    spec, fn = T.ALL["truck"], GROUND["rough"]
    w = T.way(speed_of, 5.0, bend=bend_of, fn=fn)
    a, b = driven(spec, w, fn), driven(spec, w, fn, back_at=2.5)
    assert np.abs(a[0] - b[0]).max() < 1e-12 and np.abs(a[1] - b[1]).max() < 1e-12


def test_standing_still_it_stands_as_drawn_and_nothing_swings():
    spec = T.ALL["car"]
    r = L.LiveRide(spec, VG.Flat(T.level))
    r.start(0.0, 3.0, 2.0, 0.7, 0.0)
    was = r.place.copy()
    for i in range(200):
        r.go(0.02 * (i + 1), 3.0, 2.0, 0.7, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    assert np.abs(r.place - was).max() < 1e-6 and np.abs(r.travel).max() < 1e-4 and abs(r.place[2, 3]) < 1e-3


def test_a_long_wait_or_a_stall_does_not_throw_it():
    """The window stood still for 0.4 s, or nobody touched a key for a minute."""
    spec, fn = T.ALL["truck"], GROUND["ramp"]
    r = L.LiveRide(spec, VG.Flat(fn))
    r.start(0.0, 0.0, 0.0, 0.0, 0.0)
    t = x = 0.0
    for gap in (0.02,) * 50 + (0.4,) + (0.02,) * 20 + (0.4, 60.0) + (0.02,) * 50:
        v = 0.0 if gap > 1.0 else 3.0
        t, x = t + gap, x + v * gap
        r.go(t, x, 0.0, 0.0, v, 0.0, 0.0, 0.0, 0.0, 0.0)
        assert np.isfinite(r.place).all() and r.place[2, 2] > 0.95 and abs(r.travel).max() < 0.25


# ----------------------------------------------------------------------------------------------- the ground laid as it goes

def lumpy():
    x, y = np.meshgrid(np.arange(-20.0, 20.1, 0.5), np.arange(-20.0, 20.1, 0.5), indexing="ij")
    P = np.stack([x, y, 0.3 * np.sin(0.4 * x) + 0.2 * np.cos(0.6 * y)], -1).reshape(-1, 3)
    n = x.shape[0]
    i, j = (v.ravel() for v in np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="ij"))
    a = i * n + j
    return P, np.concatenate([np.stack([a, a + n, a + 1], -1), np.stack([a + 1, a + n, a + n + 1], -1)])


def test_the_triangles_near_a_place_are_all_that_reach_it():
    P, F = lumpy()
    s = VG.Shape(P, F)
    lo, hi = P[F].min(1)[:, :2], P[F].max(1)[:, :2]
    for a, b in (((-3.0, 2.0), (1.0, 4.5)), ((-30.0, -30.0), (-19.0, 30.0)), ((19.9, 19.9), (50.0, 50.0))):
        got = {tuple(f) for f in s.near(a, b).tolist()}
        want = {tuple(f) for f in F[(hi >= a).all(1) & (lo <= b).all(1)].tolist()}
        assert want and want <= got
    assert len(s.near((0.0, 0.0), (1.0, 1.0))) < len(F) / 10
    assert not len(s.near((100.0, 100.0), (110.0, 110.0)))


def test_ground_laid_a_tile_at_a_time_is_the_ground_and_old_tiles_are_forgotten():
    P, F = lumpy()
    s = VG.Shape(P, F)

    def make(ways, reach, climb, cells):
        g = VG.Fine(ways, reach, climb, cells=cells)
        for c, _z in ways:
            g.triangles(P, s.near(c[0] - 2.0, c[0] + 2.0), s.out)
        return g
    whole = VG.Fine([(np.array([[0.0, 0.0]]), np.zeros(1))], 12.0, 1.0)
    whole.triangles(P, F)
    q = np.random.default_rng(3).uniform(-8.0, 8.0, (4000, 2))
    z = np.zeros(len(q))
    for room in (6000, 256):
        g = VG.Growing(make, 1.0, room)
        g.need(q[:, 0], q[:, 1], z)
        assert not len(g.missing(q[:, 0], q[:, 1], z)[0])
        assert np.abs(g.height(q[:, 0], q[:, 1], z) - whole.height(q[:, 0], q[:, 1], z)).max() < 1e-4
    for k in range(40):                                                # far on: the room stays the same, the ground too
        x = np.linspace(-15.0, 15.0, 300)
        y = np.full(300, -15.0 + 0.75 * k)
        g.need(x, y, 0.0 * x)
        assert np.abs(g.height(x, y, 0.0 * x) - whole_at(P, F, x, y)).max() < 0.02
    assert len(g) <= 256


def whole_at(_P, _F, x, y):
    c = 0.5
    i, j = np.floor(x / c), np.floor(y / c)
    u, v = x / c - i, y / c - j
    h = lambda a, b: 0.3 * np.sin(0.4 * a * c) + 0.2 * np.cos(0.6 * b * c)  # noqa: E731
    lower = h(i, j) + u * (h(i + 1, j) - h(i, j)) + v * (h(i, j + 1) - h(i, j))
    upper = h(i + 1, j + 1) + (1 - u) * (h(i, j + 1) - h(i + 1, j + 1)) + (1 - v) * (h(i + 1, j) - h(i + 1, j + 1))
    return np.where(u + v <= 1.0, lower, upper)


# ----------------------------------------------------------------------------------------------- how far the wheels turned

def test_rolled_from_picture_to_picture_is_what_build_counts():
    spec = T.vehicle([4.0, 0.0], 1.0, 0.5, V.SIMPLE)
    plan = V.plan(spec)
    st = [(V.key(i, s, "roll"), V.radius(d)) for i, s, d in V.stations(spec)]
    n = 200
    t = np.arange(n) / 25.0
    h = 0.4 * np.sin(0.5 * t)
    P = np.tile(np.eye(4), (n, 1, 1))
    P[:, 0, 0], P[:, 0, 1], P[:, 1, 0], P[:, 1, 1] = np.cos(h), -np.sin(h), np.sin(h), np.cos(h)
    P[:, 0, 3], P[:, 1, 3], P[:, 2, 3] = 2.0 * t, np.sin(0.3 * t), 0.05 * np.sin(2.0 * t)
    steer = 0.3 * np.sin(0.8 * t)
    roll = L.LiveRoll(plan, [k for k, _r in st], [r for _k, r in st])
    roll.start(P[0], {"steer": steer[0]})
    for i in range(1, n):                                              # (three moments between two pictures; the second ends on the picture)
        for e in (0.4, 1.0):
            roll.go(P[i - 1] + (P[i] - P[i - 1]) * e, {"steer": steer[i - 1] + (steer[i] - steer[i - 1]) * e}, (1.0,) if e == 1.0 else ())
    for k, (key, r) in enumerate(st):
        assert roll.turned[k] == pytest.approx(VL.rolled(P, plan, key, {"steer": steer}, r)[-1], abs=1e-9), key


# ----------------------------------------------------------------------------------------------- wheels turned over at a stop

def rows_of(*parts):
    """(s, speed, bend, crab) every 0.02 s from (seconds, speed, bend at its end)."""
    out, t, b = [(0.0, 0.0, 0.0, 0.0)], 0.0, 0.0
    for sec, v, to in parts:
        n = int(round(sec / 0.02))
        for i in range(1, n + 1):
            out.append((t + i * 0.02, v, b + (to - b) * i / n, 0.0))
        t, b = t + sec, to
    return np.array(out)


def test_a_stop_is_kept_as_it_was_and_read_again():
    a = rows_of((1.0, 0.0, 0.1), (2.0, 3.0, 0.0), (1.0, 0.0, 0.0), (1.0, 0.0, -0.1), (1.0, 0.0, 0.05), (2.0, 3.0, 0.0), (1.0, 0.0, 0.0))
    got = L.stands(a)
    assert len(got) == 2 and all(len(q) <= 8 for q in got)
    plain = np.where(np.abs(a[:, 1]) > 0, a[:, 2], 0.0)
    plain[(a[:, 0] > 3.0) & (a[:, 0] < 6.0)] = 0.03
    bend, _crab = L.stood({"stands": got}, a[:, 0], a[:, 1], plain, 0.0 * plain, 0.15)
    assert np.abs(bend - a[:, 2]).max() < 1e-3
    b = rows_of((1.0, 0.0, 0.0), (2.0, 3.0, 0.1))
    b[:, 2] = 0.03
    assert L.stands(b) == []


def test_an_edited_path_leaves_the_stop_to_build():
    a = rows_of((1.0, 3.0, 0.0), (1.0, 0.0, 0.1), (1.0, 3.0, 0.1))
    got = {"stands": L.stands(a)}
    other = np.where(a[:, 0] > 1.0, -0.1, 0.0)
    assert (L.stood(got, a[:, 0], a[:, 1], other, 0.0 * other, 0.15)[0] == other).all()


@pytest.mark.parametrize("bad", [None, 3, "x", [], [[1, 2]], [["a", 0, 0], [1, 0, 0]], [[[0, 0, 0]]], [[[1, 0, 0], [0, 0, 0]]], [[[0, float("nan"), 0], [1, 0, 0]]], [None]])
def test_a_damaged_text_changes_nothing(bad):
    b = np.linspace(0.0, 0.1, 50)
    t = np.arange(50) * 0.02
    assert L.stands_of({"stands": bad}) == []
    assert (L.stood({"stands": bad}, t, 0.0 * t, b, b, 0.15)[0] == b).all()


def test_stops_of_a_stretch_driven_again():
    old = [[[0.0, 0.0, 0.0], [1.0, 0.1, 0.0]], [[5.0, 0.0, 0.0], [6.0, 0.1, 0.0]], [[12.0, 0.0, 0.0], [13.0, 0.1, 0.0]]]
    new = [[[2.0, 0.0, 0.0], [2.5, -0.1, 0.0]]]
    got = L.stands_spliced(old, new, 4.0, 5.0, 1.5)
    assert [q[0][0] for q in got] == [0.0, 6.0, 13.5] and got[1][1] == [6.5, -0.1, 0.0]
    assert [q[0][0] for q in L.stands_spliced(old, new, 4.0, 5.0, None)] == [0.0, 6.0]
