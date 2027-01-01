"""Trains on the tracks (task 0905e), tried by somebody who did not write them: every test is a promise of ``tasks/0905/DRIVE-API.md``, measured
against the net's own tracks (``Where.left_rail`` / ``right_rail``, ``Worked.move``), not against the lines the trains use. Nets made up."""

import json
import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

import bpy  # noqa: F401  (the vehicles' core takes its mathutils)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import rail_nets as R  # noqa: E402
from fresing_render.core import drive as V  # noqa: E402
from fresing_render.core import rail_drive as D  # noqa: E402
from fresing_render.core import rail_hand as H  # noqa: E402
from fresing_render.core import rail_make as M  # noqa: E402
from fresing_render.core import rail_net as N  # noqa: E402
from fresing_render.core.rail_net import Place  # noqa: E402
from fresing_render.core.vehicles import consist as C  # noqa: E402

G, T = D.Goal, N.Track
GOODS = C.write(C.new("electric", ("container_60", 4)))         # 98 m
LOCO = C.write(C.new("electric"))
SHORT = C.write(C.new("shunter_three"))


# --------------------------------------------------------------------------------------------------------------------
# nets
# --------------------------------------------------------------------------------------------------------------------

def line(use="side", **k):
    return N.Net("NL", (T("t", ((0, 0), (3000, 0)), use=use, **k),))


def bendy():
    """S-bends without a straight, canted, up and down."""
    return N.Net("NL", (T("t", ((0, 0), (300, 0), (560, 170), (860, 170), (1120, -30), (1500, -30)), radii=(300,) * 4, use="side",
                          heights=((0, 0), (300, 0), (800, 8), (1300, 1), (1500, 1))),))


def tram():
    return N.Net("NL", (T("t", ((0, 0), (80, 0), (80, 80), (160, 80), (160, 0), (300, 0)), radii=(25,) * 4, use="tram"),))


def joined():
    """Three tracks end to end (the last one drawn the other way round), and one beside the middle one."""
    return N.Net("NL", (T("s", ((-400, -60), (-200, 0), (0, 0)), radii=(400,), use="side"),
                        T("a", ((300, 0), (600, 150), (900, 150)), radii=(500, 500), use="side", start="s.end"),
                        T("b", beside=("a", 4.0), use="side"),
                        T("c", ((1300, 80), (1100, 150)), radii=(400,), use="side", end="a.end")))


def balloon():
    """A stub, and a loop that leaves it by one leg of a turnout and comes back by the other."""
    return N.Net("NL", (T("a", ((-500, 0), (0, 0)), use="yard"),
                        T("l", ((160, 18), (420, 190), (720, 0), (420, -190), (160, -18)), start="w1:left", end="w1:right", use="yard")),
                 (N.Points("w1", "wye 1:9", "a"),))


def ring():
    return N.Net("NL", (T("t", ((0, 0), (400, 0), (400, 400), (0, 400)), radii=(120,) * 4, closed=True, use="side"),))


def yard():
    n = N.Net("NL", (T("t1", ((0, 0), (1500, 0)), use="side"),))
    return M.yard(n, "t1", 300, 3, 250)[0]


def pair():
    """Two tracks beside each other: over to the other one at 300 m, back at 700 m."""
    n = N.Net("NL", (T("a", ((0, 0), (1500, 0)), use="side"), T("b", beside=("a", 4.0))))
    return M.crossover(M.crossover(n, "a", "b", 300, 1)[0], "b", "a", 700, 1)[0]


def threes():
    """A three-way turnout whose three ways come together again at another one."""
    return N.Net("NL", (T("a", ((0, 0), (900, 0))), T("l", ((350, 17), (550, 17)), start="w1:left", end="w2:right"),
                        T("r", ((350, -17), (550, -17)), start="w1:right", end="w2:left")),
                 (N.Points("w1", "three-way", "a", 200.0, way=1), N.Points("w2", "three-way", "a", 700.0, way=-1)))


def quick(row, run):
    """A branch off a straight track a train goes fast on."""
    n, x = float(row.split(":")[1]), 12.0 * float(row.split(":")[1]) + 40.0
    a = N.Net("NL", (T("a", ((0, 0), (9000, 0)), use="main"),))
    return M.branch(a, "a", 5000.0, [(5000 + x, x / n), (5000 + x + run, (x + run) / n)], row=row, way=1, use="main")[0]


WORKED = {}


def work(make, *a):
    if (make, a) not in WORKED:
        WORKED[make, a] = N.work(make(*a))
    return WORKED[make, a]


# --------------------------------------------------------------------------------------------------------------------
# measuring
# --------------------------------------------------------------------------------------------------------------------

def sets_of(v):
    for u in v.unders:
        for q in (u, *u.kids):
            yield from zip(q.sets, q.r)


def nearest(w, xy, m0=None):
    """The metres of the track nearest to points; ``m0`` = other places of it than these."""
    m = np.linspace(0.0, w.length, int(w.length / 0.5) + 2)
    c = w.at(m).mid[:, :2]
    d = ((xy[:, None] - c[None]) ** 2).sum(2)
    if m0 is not None:
        d = np.where(np.abs(m[None] - m0[:, None]) < 20.0, 1e18, d)
    best = m[d.argmin(1)]
    for _ in range(6):
        a = w.at(best)
        best = best + ((xy - a.mid[:, :2]) * a.ahead[:, :2]).sum(1) / (a.ahead[:, :2] ** 2).sum(1)
        best = best % w.length if w.closed else best.clip(0.0, w.length)
    return best


def beside(ride, times):
    """mm the worst wheel stands beside its rail, and above or below it."""
    f, worst = ride.on(times), [0.0, 0.0]
    still = np.array([not any(q.move and q.t0 <= t <= q.t1 for q in ride.stretches) for t in f.t])
    tracks = {g[0] for q in ride.stretches if q.move is None for g in q.line.legs}
    for k, v in enumerate(ride.train.vehicles):
        under = f.under(k)
        for name, r in sets_of(v):
            p, A = under[name]
            low, best = p - r * A[..., 2], np.full((2, len(p)), np.inf)
            for t in tracks:
                w = ride.worked.tracks[t]
                m = nearest(w, low[:, :2])
                for m in (m, *([nearest(w, low[:, :2], m)] if w.length > 45.0 else [])):      # (a loop's two ends lie near each other)
                    a = w.at(m)
                    same = (a.ahead * A[..., 0]).sum(1) > 0.0
                    side = up = 0.0
                    for s, one, two in ((1, a.left_rail, a.right_rail), (-1, a.right_rail, a.left_rail)):
                        x = low + 0.5 * s * w.apart * A[..., 1] - np.where(same[:, None], one, two)
                        z = (x * a.up).sum(1)
                        x -= (x * a.ahead).sum(1)[:, None] * a.ahead      # (a wheel of a turned axle is a little ahead: not beside)
                        side, up = np.maximum(side, np.linalg.norm(x - z[:, None] * a.up, axis=1)), np.maximum(up, np.abs(z))
                    near = side < best[0]
                    best[0, near], best[1, near] = side[near], up[near]
            worst = [max(worst[i], float(best[i][still].max())) for i in (0, 1)]
    return 1000.0 * worst[0], 1000.0 * worst[1]


def jumps(ride, dt=0.05):
    """What moves farther in a step than its speed allows, in words."""
    f, bad = ride.on(np.arange(0.0, ride.seconds, dt)), []
    v = np.maximum(np.abs(f.v[1:]), np.abs(f.v[:-1]))
    table = np.zeros(len(v), bool)
    for q in ride.stretches:
        if q.move:
            table |= (f.t[1:] >= q.t0) & (f.t[:-1] <= q.t1)
    if np.abs(np.diff(f.s) - 0.5 * (f.v[1:] + f.v[:-1]) * dt).max() > 3e-3 or np.abs(f.a).max() > 2.0:
        bad.append(f"the metre or its speed (most {np.abs(f.a).max():.1f} m/s2)")
    for k, veh in enumerate(ride.train.vehicles):
        under, roll = f.under(k), f.roll(k)
        for name, (p, A) in {"body": f.body(k), **under}.items():
            step = np.linalg.norm(np.diff(p, axis=0), axis=1) - (1.15 * v + 0.05) * dt - 0.005 - 8.0 * dt * table
            turn = np.linalg.norm(np.diff(A, axis=0), axis=1).max(1) - 0.05 * v * dt - 0.006 - dt * table
            bad += [f"{k} {name}"] * bool(step.max() > 0.0 or turn.max() > 0.0 or not np.isfinite(A).all())
        for name, r in sets_of(veh):
            p, A = under[name]
            gone = (np.diff(p - r * A[..., 2], axis=0) * A[1:, :, 0]).sum(1)
            off = np.where(table, 0.0, np.abs(np.diff(roll[name]) * r - gone))
            bad += [f"{k} {name} rolls {off.max():.4f} m otherwise than it goes"] * bool(off.max() > 1e-3 + 0.004 * np.abs(gone).max())
    return bad


def standing(ride, n=60):
    """Where the blades do not lie as the train stands on them, or move under it: walked by the net itself."""
    w, L, bad = ride.worked, ride.train.length, []
    for t in np.linspace(0.0, ride.seconds, n):
        q = next(q for q in reversed(ride.stretches) if q.t0 <= t + 1e-9)
        if q.move or ride.bridges:
            continue
        s = float(ride.motion([t])[0][0])
        p, _left, wrong = w.move(q.line.place(s - 1e-3), -0.97 * L, {**w.stands(), **ride.stand(float(t))})
        b = q.line.place(s - 1e-3 - 0.97 * L)
        far = np.linalg.norm(w.tracks[p.track].at(np.array([p.m])).mid - w.tracks[b.track].at(np.array([b.m])).mid)
        bad += [(round(float(t), 1), b, p, wrong)] * bool(wrong or far > 0.02)
    for a, b, node, drive, pos in ride.passes:
        keys = ride.blades[node, drive]
        bad += [(node, "moves under it", a, b)] * any(p != q and x < b - 1e-6 and y > a + 1e-6 for (x, p), (y, q) in zip(keys, keys[1:]))
        bad += [(node, "lies wrong", a, b)] * bool(abs(ride.stand(0.5 * (a + b))[node, drive] - pos) > 1e-6)
    return bad


def nose(ride, t):
    """The world place of the train's front face."""
    p, A = ride.on([t]).body(0, sway=False)
    v = ride.train.vehicles[0]
    return p[0] + 0.5 * v.way * v.length * A[0][:, 0]


def tail(ride, t):
    n = len(ride.train.vehicles) - 1
    p, A = ride.on([t]).body(n, sway=False)
    v = ride.train.vehicles[n]
    return p[0] - 0.5 * v.way * v.length * A[0][:, 0]


def words(call):
    """"" when it works, the sentence when it is refused; anything else fails the test."""
    try:
        call()
    except ValueError as e:
        s = str(e)
        assert s[:1].isupper() or s[:1] in "'0123456789", f"no sentence for a user: {s}"
        assert not any(q in s for q in ("float", "integer", "size exceeded", "array")), f"no sentence for a user: {s}"
        return s
    return ""


# --------------------------------------------------------------------------------------------------------------------
# trips
# --------------------------------------------------------------------------------------------------------------------

TRIPS = {
    "s-bends, canted, climbing": (bendy, GOODS, Place("t", 120.0), (G("t", 1450.0), G("t", 40.0))),
    "tight tram bends": (tram, C.write(C.new("tram_end", "tram_mid", "tram_end")), Place("t", 60.0), (G("t", 250.0), G("t", 5.0))),
    "joined tracks": (joined, GOODS, Place("s", 150.0), (G("a", 700.0), G("c", 50.0, wait=4.0), G("s", 20.0))),
    "beside a track": (joined, GOODS, Place("b", 150.0), (G("b", 700.0), G("b", 250.0))),
    "out and back round a balloon loop": (balloon, GOODS, Place("a", 200.0), (G("l", 900.0, 1), G("a", 100.0))),
    "three rounds of a ring, over its beginning": (ring, GOODS, Place("t", 20.0), (G("t", 700.0, 1, through=True), G("t", 1200.0, 1), G("t", 500.0, 1),
                                                                               G("t", 1200.0, 1), G("t", 600.0, -1))),
    "a yard, turning back, a turned engine": (yard, C.write(C.turn(C.read(GOODS), 0)) if hasattr(C, "turn") else GOODS, Place("t2", 150.0),
                                             (G("t3", 200.0), G("t1", 120.0), G("t4", 200.0))),
    "a double slip": (lambda: R.crossed("double slip 1:9"), LOCO, Place("a", 40.0), (G("b", 190.0), G("a", 20.0), G("a", 190.0))),
    "a turntable": (lambda: R.table("turntable", 5), SHORT, Place("t1", 30.0, -1), (G("t3", 30.0), G("t1", 30.0), G("t0", 40.0))),
    "a traverser": (lambda: R.table("traverser", 5), SHORT, Place("t1", 30.0, -1), (G("t3", 30.0), G("t0", 40.0), G("t4", 40.0))),
}


@pytest.mark.parametrize("name", TRIPS)
def test_a_trip(name):
    """Wheels on the rails, nothing jumps, blades right under it, it stops where it should, one moment = the film."""
    make, train, at, goals = TRIPS[name]
    w = N.work(make())
    trip = D.Trip(train, at, goals)
    assert D.from_text(D.to_text(trip)) == trip
    ride = D.drive(w, trip)
    side, over = beside(ride, np.linspace(0.0, ride.seconds, 60))
    assert side < 3.0 and over < 3.0, (side, over)
    assert jumps(ride) == []
    assert standing(ride) == []
    last = goals[-1]
    want = w.tracks[last.track].at(np.array([last.m]))                       # (along the track: in a bend a face swings out)
    assert min(abs((q(ride, ride.seconds) - want.mid[0]) @ want.ahead[0]) + 1e3 * (np.linalg.norm(q(ride, ride.seconds) - want.mid[0]) > 1.0)
               for q in (nose, tail)) < 0.01
    times = np.linspace(0.0, ride.seconds, 25)
    order = np.random.default_rng(3).permutation(25)
    film, mixed = ride.on(times), ride.on(times[order])
    for k in {0, len(ride.train.vehicles) - 1}:
        for j, i in enumerate(order):
            assert np.abs(mixed.body(k)[0][j] - film.body(k)[0][i]).max() < 1e-6 and np.abs(mixed.body(k)[1][j] - film.body(k)[1][i]).max() < 1e-7
        one = ride.on([times[11]])
        assert np.abs(one.body(k)[1][0] - film.body(k)[1][11]).max() < 1e-7
        assert all(abs(q[0] - film.roll(k)[n][11]) < 1e-6 for n, q in one.roll(k).items())
        assert all(np.abs(q[0][0] - film.under(k)[n][0][11]).max() < 1e-6 for n, q in one.under(k).items())
        if k:
            a, b = one.coupling(k - 1), film.coupling(k - 1)
            for q in a:
                pairs = zip(a[q], b[q]) if isinstance(a[q], tuple) else [(a[q], b[q])]
                assert all(np.abs(x[0] - y[11]).max() < 1e-6 for x, y in pairs), q


def test_when_it_is_where():
    """``over``, ``place`` and ``forward`` against the front and the rear as they stand in the world."""
    w = work(yard)
    ride = D.drive(w, D.Trip(GOODS, Place("t1", 150.0), (G("t1", 1000.0, wait=5.0), G("t1", 200.0))))
    times = np.arange(0.0, ride.seconds, 0.25)
    x = np.array([[nose(ride, t)[0], tail(ride, t)[0]] for t in times[::8]])
    there = (x[:, 0] > 600.0) & (x[:, 1] < 610.0)
    spans = ride.over("t1", 600.0, 610.0)
    assert len(spans) == 2
    for t, q, (a, _b) in zip(times[::8], there, x):
        assert q == any(p <= t <= e for p, e in spans) or min(abs(t - e) for p in spans for e in p) < 0.1
        assert abs(ride.place(t).m - a) < 0.01
    v = ride.motion(times)[1]
    f = ride.forward(times)
    assert set(f[v > 0.1]) == {1} and set(f[v < -0.1]) == {-1}


@pytest.mark.parametrize("row", ["NL 1:9", "NL 1:15"])
def test_never_faster_than_a_branch(row):
    """FAULT (small): the softened speed curve brings a train over the branch 0.05 - 0.25 km/h above its speed (``rail_drive._run`` keeps 10 m
    before the train, ``Run`` spreads the braking over ``soft`` s = 17 - 40 m at these speeds)."""
    w = work(quick, row, 1200.0)
    b = next(t for t in w.tracks if t != "a" and "/" not in t)
    ride = D.drive(w, D.Trip(LOCO, Place("a", 3000.0), (G(b, w.tracks[b].length - 10.0),)))
    on = [(p[0], p[1]) for p in ride.passes if p[4]]
    assert on
    fast = max(3.6 * np.abs(ride.motion(np.linspace(a, e, 400))[1]).max() for a, e in on)
    assert fast <= w.nodes["w1"].speed + 0.01


def test_a_through_goals_speed_is_for_the_way_there():
    """FAULT: ``Goal.speed`` = "km/h at most on the way there", but the lowest speed of all goals up to the next stop holds for the whole way
    (``_Planner.go``: ``top = min(...)``): 10 km/h to a point 250 m on makes the 4.6 km after it take 29 minutes, not 4."""
    w = work(line, "main")
    ride = D.drive(w, D.Trip(LOCO, Place("t", 50.0), (G("t", 300.0, speed=10.0, through=True), G("t", 2900.0))))
    v = 3.6 * ride.motion(np.linspace(0.0, ride.seconds, 2000))[1]
    s = ride.motion(np.linspace(0.0, ride.seconds, 2000))[0]
    assert v[s < 249.0].max() <= 10.01
    assert v.max() > 60.0


def test_a_goal_behind_the_front_of_a_train_on_a_ring():
    """FAULT (small): asked to come from its own side (``way`` 1) the train could go round to a place just under it; it is refused – while the
    same place written one round further (m + length) is driven to."""
    w = work(ring)
    long = w.tracks["t"].length
    a = D.drive(w, D.Trip(GOODS, Place("t", 300.0), (G("t", 280.0 + long, 1),)))
    b = D.drive(w, D.Trip(GOODS, Place("t", 300.0), (G("t", 280.0, 1),)))
    assert a.seconds == pytest.approx(b.seconds)


def test_a_through_goal_and_then_where_the_train_stood():
    """FAULT: the place where it stops is held against where the train stands NOW, not where it is after the goals it runs through
    (``_Planner.go``): out round the loop and back to where it began is refused with a through goal, and driven with a stop there. The words
    name the first goal, not the one meant."""
    w = work(balloon)
    for through in (False, True):
        ride = D.drive(w, D.Trip(GOODS, Place("a", 200.0), (G("l", 900.0, 1, through=through), G("a", 150.0))))
        assert ride.place(ride.seconds).track == "a"


def test_blades_for_several_trains():
    """FAULT: the first change of a turnout with less time than its blades need throws away how it stood before: the turnout lies wrong under the
    first train from second 0 (``blades``: ``if a - free < need and not keys`` – also when something was on it already, ``free`` > 0)."""
    w = work(yard)
    keys = D.blades(w, [(0.0, 10.0, "w1", 0, 0), (12.0, 20.0, "w1", 0, 1)], w.stands())["w1", 0]
    assert keys[0][1] == 0.0 and np.interp([5.0, 10.0, 16.0], *zip(*keys)).tolist() == [0.0, 0.0, 1.0]


# --------------------------------------------------------------------------------------------------------------------
# another way
# --------------------------------------------------------------------------------------------------------------------

def test_another_way_and_back():
    w = work(pair)
    trip = D.Trip(LOCO, Place("a", 150.0), (G("a", 1400.0),))
    other = D.other_way(w, trip, "w1")
    assert {p[4] for p in D.drive(w, other).passes if p[2] == "w1"} == {1}
    assert D.other_way(w, other, "w1") == trip


def way_at(ride, node):
    """Which way a ride takes at a three-way turnout: "l", "a" (straight on) or "r"."""
    lies = {p[3]: p[4] for p in ride.passes if p[2] == node}
    return "l" if lies.get(0) else "r" if lies.get(1) else "a"


def test_another_way_at_three_ways():
    """FAULT: the way to the right of a three-way turnout is never offered. Its two pairs of blades lie 6 m apart (exits at 200 and 206 m), so ``fork``
    finds the left way and straight on, and the right one only as a second fork behind it; ``other_way`` stops at the first."""
    w = work(threes)
    trip, seen = D.Trip(LOCO, Place("a", 60.0), (G("a", 850.0),)), []
    for _ in range(3):
        seen.append(way_at(D.drive(w, trip), "w1"))
        trip = D.other_way(w, trip, "w1")
    assert seen == ["a", "r", "l"] and way_at(D.drive(w, trip), "w1") == "a"


@pytest.mark.parametrize("key, way", [(1.0, "l"), (-1.0, "r")])
def test_three_ways_by_hand(key, way):
    """FAULT: the same: Left before a three-way turnout takes the left way, Right does nothing at all (only a press in the last 6 m counts)."""
    w = work(threes)
    d = H.Driver(w, LOCO, Place("a", 60.0))
    rec = V.Recorder(d, d.begin())
    for i in range(1800):
        rec.tick(V.Controls(go=1.0, steer=key if 30 < i < 40 else 0.0), 1 / 30)
    assert way_at(H.ride_of(w, H.take(d, rec)), "w1") == way


def test_another_way_is_never_the_same_trip():
    """FAULT: when the train goes over the turnout both ways (it turns back behind it), the click gives the very same trip and no word
    (``other_way``: the try without a place on the way IS the trip, and ``_takes_way`` finds the other position in the ride's first pass). About one
    click in six on random trips."""
    w = work(yard)
    trip = D.Trip(LOCO, Place("t1", 1163.3), (G("t2", 201.3, 1),))
    try:
        other = D.other_way(w, trip, "w1")
    except ValueError:
        return
    assert other != trip


def test_another_way_twice_is_the_first_trip():
    """FAULT (rare): where the first trip turned back behind the turnout, "again = back" gives a third trip (round the loop the other way)."""
    w = work(balloon)
    trip = D.Trip(LOCO, Place("a", 232.8, -1), (G("a", 453.4, -1), G("l", 292.7)))
    other = D.other_way(w, trip, "w1")
    assert other != trip and D.other_way(w, other, "w1") == trip


# --------------------------------------------------------------------------------------------------------------------
# refusals
# --------------------------------------------------------------------------------------------------------------------

def test_refusals_of_trips():
    w, nan, inf = work(yard), math.nan, math.inf
    at = Place("t1", 150.0)
    for bad in (Place("t1", nan), Place("t1", inf), Place("t1", -50.0), Place("t1", 5000.0), Place("x", 5.0), Place("t1", 5.0), Place("t1", 150.0, 0)):
        assert words(lambda bad=bad: D.drive(w, D.Trip(LOCO, bad, (G("t1", 900.0),))))
    for bad in (G("t1", nan), G("t1", -inf), G("t1", 1e8), G("x", 5.0), G("t1", 140.0), G("t1", 900.0, 2), G("t1", 900.0, wait=-1.0),
                G("t1", 900.0, speed=nan), G("t1", 900.0, through=True)):
        assert words(lambda bad=bad: D.drive(w, D.Trip(LOCO, at, (bad,))))
    for bad in ("", "{}", "[]", "null", C.write(C.new())):
        assert words(lambda bad=bad: D.drive(w, D.Trip(bad, at, (G("t1", 900.0),))))
    text = D.to_text(D.Trip(LOCO, at, (G("t1", 900.0), G("t3", 100.0, wait=2.0))))
    r = np.random.default_rng(1)
    for _ in range(300):
        i = int(r.integers(len(text)))
        s = text[:i] + str(r.choice(["", "0", "[", '"', "null", "-9999", "1e999", ","])) + text[i + int(r.integers(0, 5)):]
        words(lambda s=s: D.from_text(s))
    assert D.drive(w, D.Trip(LOCO, at, (G("t1", 150.0),))).seconds == 0.0


def test_a_number_of_400_digits():
    """FAULT (small): an ``OverflowError`` from ``math.isfinite`` in ``rail_drive._num``."""
    text = D.to_text(D.Trip(LOCO, Place("t1", 150.0), (G("t1", 900.0, wait=7.0),)))
    assert words(lambda: D.from_text(text.replace("7.0", "9" * 400)))


def test_next_to_no_speed():
    """FAULT: any speed above 0 passes, and the first picture then lays its swaying out 60 times a second for the whole ride: MemoryError in
    ``rail_drive._rock``. The same with a wait of 1e6 s (allowed): 60 million rows, some GB, before the first picture."""
    trip = D.Trip(LOCO, Place("t1", 150.0), (G("t1", 900.0, speed=1e-9),))
    words(lambda: D.drive(work(yard), trip).on([1.0]).body(0))


AXLES = [[3.0, 0.4], [-3.0, 0.4]]


@pytest.mark.parametrize("axles", [[[0, 0.4]], [[2, 0.4], [0, 0.4], [-2, 0.4]], [[8, 0.4], [6, 0.4], [0, 0.9], [-6, 0.4], [-8, 0.2]],
                                   [[x, 0.4] for x in (10, 8, 6, 4, -4, -6, -8, -10)], [[1, 0.4], [1, 0.4], [-1, 0.4]]])
def test_own_models(axles):
    ride = D.drive(work(bendy), D.Trip(json.dumps({"axles": axles}), Place("t", 60.0), (G("t", 1200.0), G("t", 20.0))))
    side, over = beside(ride, np.linspace(0.0, ride.seconds, 50))
    assert side < 3.0 and over < 3.0 and jumps(ride) == []


NONSENSE = [{"axles": q} for q in ([], [1], [[1]], [["a", 1]], [[1, "b"]], [[1, 0]], [[math.nan, 0.4]], None, 5, "abc", {}, [[1e9, 0.4], [0, 0.4]],
                                   [[1e308, 0.4], [-1e308, 0.4]], [[0, 1e300]], [[10 ** 400, 0.4]])]
NONSENSE += [{"axles": AXLES, k: v} for k in ("length", "mass", "speed", "gauge", "middle") for v in (math.nan, math.inf, -5, "x", None, 10 ** 400)]
NONSENSE += [{"axles": AXLES, "speed": 1e-9}, {"axles": AXLES, "length": 1e300}]


@pytest.mark.parametrize("model", NONSENSE, ids=lambda m: json.dumps(m)[:50])
def test_an_own_model_that_is_none(model):
    """FAULT: ``train_of`` / ``rail_pose.of_axles`` do not look at the numbers: OverflowError and MemoryError (length or places inf, 1e9, 400 digits; a
    speed of 1e-9), and Python's own messages where a sentence should be ("could not convert string to float: 'x'", "cannot convert float NaN to
    integer", "Maximum allowed size exceeded")."""
    trip = D.Trip(json.dumps(model), Place("t", 60.0), (G("t", 200.0),))
    words(lambda: D.drive(work(bendy), trip).on([0.0, 5.0]).body(0))


def test_an_own_models_names():
    """FAULT (small): an axle whose name is one the app gives (``bogie_1``) takes the place of the bogie in ``under``: it is said 0.4 m too low or
    high (``rail_pose.of_axles``). Names twice: only one of the two can be read."""
    train = json.dumps({"axles": [[3.0, 0.4, "bogie_1"], [-3.0, 0.4, "wheels"]]})
    try:
        ride = D.drive(work(bendy), D.Trip(train, Place("t", 60.0), (G("t", 200.0),)))
    except ValueError:
        return
    assert beside(ride, [0.0, 5.0])[1] < 3.0


# --------------------------------------------------------------------------------------------------------------------
# by hand
# --------------------------------------------------------------------------------------------------------------------

def by_hand(w, train, at, seed, seconds, tick):
    """Random keys."""
    r, d = np.random.default_rng(seed), H.Driver(w, train, at)
    rec, c, change = V.Recorder(d, d.begin()), V.Controls(), 0.0
    while rec.state.t < seconds:
        if rec.state.t >= change:
            c = V.Controls(go=float(r.choice([1, 1, 1, 0.5, 0, -1, -1])), steer=float(r.choice([0, 1, -1])))
            change = rec.state.t + r.uniform(0.5, 9.0)
        elif c.steer and r.random() < 0.1:
            c = replace(c, steer=0.0)
        rec.tick(c, float(tick(r)))
        if r.random() < 2e-3:
            rec.back(float(r.uniform(0.0, 8.0)))
    return d, rec


@pytest.mark.parametrize("make, at, seed", [(yard, Place("t1", 150.0), 1), (balloon, Place("a", 250.0), 2), (ring, Place("t", 30.0), 3)])
def test_random_keys(make, at, seed):
    w = work(make)
    d, rec = by_hand(w, GOODS if seed != 2 else LOCO, at, seed, 150.0, lambda r: 1 / 30)
    ride = H.ride_of(w, H.take(d, rec))
    assert standing(ride) == [] and max(beside(ride, np.linspace(0.0, ride.seconds, 40))) < 3.0
    t = np.array([q.t for q in rec.states])
    assert np.abs(ride.motion(t)[0] - [q.own["s"] for q in rec.states]).max() < 0.03
    assert np.abs(ride.motion(t)[1] - [q.u for q in rec.states]).max() < 0.15


def test_a_take_with_an_uneven_timer():
    """FAULT: with a timer that is not in step with the 30 rows a second (a real one never is) the take jerks: the ride of it speeds up and brakes with
    3 - 40 m/s2 and is up to 2 m/s off what was driven. ``Recorder.tick`` works a row's x, y and speed out at the row's own second, but puts the END of
    the step in ``State.own``; ``rail_hand.take`` reads the metre from there (up to 0.02 s ahead: 0.4 m at 70 km/h)."""
    w = work(line, "main")
    d = H.Driver(w, LOCO, Place("t", 50.0))
    rec, r = V.Recorder(d, d.begin()), np.random.default_rng(0)
    while rec.state.t < 40.0:
        rec.tick(V.Controls(go=1.0), float(r.uniform(0.014, 0.020)))
    ride = H.ride_of(w, H.take(d, rec))
    t = np.array([q.t for q in rec.states])
    assert np.abs(ride.motion(t)[1] - [q.u for q in rec.states]).max() < 0.15
    assert np.abs(ride.motion(np.arange(1.0, 39.0, 0.05))[2]).max() < 2.0


def test_short_takes_and_the_end_of_the_track():
    w = work(yard)
    for keys, ticks in ((V.Controls(go=1.0), 1), (V.Controls(), 90), (V.Controls(steer=1.0), 90), (V.Controls(stop=True), 1)):
        d = H.Driver(w, LOCO, Place("t1", 150.0))
        rec = V.Recorder(d, d.begin())
        for _ in range(ticks):
            rec.tick(keys, 1 / 30)
        ride = H.ride_of(w, H.take(d, rec))
        assert ride.seconds > 0.0 and np.isfinite(ride.on([0.0, ride.seconds]).body(0)[0]).all()
    d = H.Driver(w, LOCO, Place("t1", 1470.0))
    rec = V.Recorder(d, d.begin())
    for _ in range(900):
        rec.tick(V.Controls(go=1.0), 1 / 30)
    assert rec.state.u == 0.0 and 1499.0 < rec.state.x <= 1500.0


def test_damaged_takes():
    """FAULT (small): a set turnout with a metre that is NaN or far away, or a way 0, gives an IndexError (``rail_pose.Line`` without a leg, from
    ``rail_hand._switched``)."""
    w = work(yard)
    d = H.Driver(w, LOCO, Place("t1", 150.0))
    rec = V.Recorder(d, d.begin())
    for i in range(300):
        rec.tick(V.Controls(go=1.0, steer=1.0 if i < 5 else 0.0), 1 / 30)
    q = json.loads(H.take(d, rec))
    row = q["sets"][0][0]
    for key, bads in (("mm", (None, [], [1], [1, "x"], [0, math.nan], [0, 10 ** 12])), ("at", ([], ["x", 1, 1], ["t1", math.inf, 1])),
                      ("train", ("", 5)), ("sets", ([[]], [1], [[[1]]]))):
        for bad in bads:
            assert words(lambda key=key, bad=bad: H.ride_of(w, json.dumps({**q, key: bad})))
    faults = []
    for i, v in ((0, math.nan), (1, math.nan), (1, -1e9), (1, 1e9), (2, 0), (3, "w9"), (4, 7), (5, 9)):
        try:
            words(lambda i=i, v=v: H.ride_of(w, json.dumps({**q, "sets": [[[*row[:i], v, *row[i + 1:]]]]})))
        except Exception as e:
            faults.append((i, v, repr(e)[:80]))
    assert faults == []
