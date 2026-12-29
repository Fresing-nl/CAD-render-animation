"""Task 0884b, the independent tester's checks: trailers that steer, the swept room, reversing to a dock. Nothing here uses the module's own
formulas: an own no-slip solver in tiny steps, the ground painted in small squares, the geometry of circles. The tests under
"faults" were written against faults found on 25 Dec 2026."""

from __future__ import annotations

import dataclasses
import math
import random

import numpy as np
import pytest

from fresing_render.core import drive as D, drive_back as BK, drive_car as C, drive_models as M, drive_plan as P
from fresing_render.core import drive_swept as SW, drive_trailer as T

R2 = math.radians
A = C.Axle
SEMI, CAR_T, CENTRE = T.TRAILERS["Semi-trailer"], T.TRAILERS["Car trailer"], T.TRAILERS["Trailer, axles in the middle"]


def truck(name="Tractor unit"):
    return M.make("truck", name)


def track_of(x, y, h, u, r, fps):
    z = np.zeros(len(x))
    return P.Track(np.arange(len(x)) / fps, *(np.array(q, float) for q in (x, y, h, u, z, r)), *([z] * 13), fps=fps)


def bends(parts, u=2.0, fps=25.0):
    """A way of exact arcs: [(metres, bend 1/m), …]."""
    x, y, h, rows = 0.0, 0.0, 0.0, [(0.0, 0.0, 0.0, parts[0][1])]
    for L, k in parts:
        n = max(int(round(L / u * fps)), 1)
        d = L / n
        for _ in range(n):
            c = d * (math.sin(k * d / 2) / (k * d / 2) if k else 1.0)
            x, y, h = x + c * math.cos(h + k * d / 2), y + c * math.sin(h + k * d / 2), h + k * d
            rows.append((x, y, h, k))
    q = np.array(rows)
    return track_of(q[:, 0], q[:, 1], q[:, 2], np.full(len(q), u), q[:, 3] * u, fps)


def every(track, k):
    n = len(track)
    return dataclasses.replace(track, fps=track.fps / k, **{f.name: getattr(track, f.name)[::k] for f in dataclasses.fields(track)
                                                            if isinstance(getattr(track, f.name), np.ndarray) and len(getattr(track, f.name)) == n})


S_BEND = [(6, 0), (30, 1 / 14), (8, 0), (26, -1 / 16), (10, 0)]


# =====================================================================================================================
# an own solver: every axle's middle may only go the way its wheels stand; least slip when several disagree
# =====================================================================================================================

def pulled(e, X, Y, H, q, x0):
    """The trailer's heading at every row of a fine track; no wheel at its end (the cases are chosen so)."""
    L, hx, hy = -x0, X + e * np.cos(H), Y + e * np.sin(H)
    if q.steering is None or q.steering.kind == "self":
        axles = [(a.x, False) for a in q.axles if a.steer == 0]
    elif q.steering.kind == "bogie":
        axles = [(sum(a.x for a in q.axles) / len(q.axles), True)]
    else:
        axles = [(a.x, a.steer > 0) for a in q.axles]
    mean = sum(x for x, _s in axles) / len(axles)

    def turn(h, H_, dx, dy):
        b = H_ - h
        k = math.sin(b) / (L * math.cos(b) - e)
        t = sum((x - x0) * k for x, s in axles if s) / len(axles)
        return (t * (math.cos(h) * dx + math.sin(h) * dy) - (math.cos(h) * dy - math.sin(h) * dx)) / mean
    h, out = float(H[0]), [float(H[0])]
    for i in range(1, len(X)):
        dx, dy = hx[i] - hx[i - 1], hy[i] - hy[i - 1]
        m = h + 0.5 * turn(h, H[i - 1], dx, dy)
        h += turn(m, 0.5 * (H[i] + H[i - 1]), dx, dy)
        out.append(h)
    h = np.array(out)
    return hx - L * np.cos(h), hy - L * np.sin(h), h


@pytest.mark.parametrize("title, x0", [("Semi-trailer", -7.70), ("Semi-trailer, axles led", None),
                                       ("Long load on a turning bogie", None), ("Heavy semi-trailer, every line steers", None),
                                       ("Semi-trailer, last axle follows", -(6.39 + 7.70) / 2)])
def test_against_an_own_solver(title, x0):
    m, q = truck(), T.TRAILERS[title]
    fine = bends(S_BEND, fps=400.0)
    b = T.behind(m, every(fine, 16), q)
    assert not b.folds and not b.ends
    if x0 is None:
        xs, st = [a.x for a in q.axles], q.steering
        x0 = sum(xs) / len(xs) / (1 + st.share) if st.kind == "bogie" else sum(xs) / len(xs) if st.kind == "lines" else min(xs) / (1 + st.share)
    x, y, h = pulled(m.hitch(True)[0], fine.x, fine.y, fine.heading, q, x0)
    t = b.tracks[0]
    assert np.abs(t.heading - h[::16]).max() < 1e-4
    if q.steering is None or q.steering.kind != "self":
        assert np.hypot(t.x - x[::16], t.y - y[::16]).max() < 2e-3


@pytest.mark.parametrize("names", [("Jeep dolly", "Heavy semi-trailer, every line steers"), ("Semi-trailer", "Dolly on a stiff bar", "Semi-trailer"),
                                   ("Short semi-trailer with a fifth wheel", "Semi-trailer, axles led")])
def test_dollies_and_two_trailers_against_the_own_solver(names):
    m, qs = truck(), [T.TRAILERS[n] for n in names]
    fine = bends([(5, 0), (35, 1 / 18), (20, -1 / 25), (10, 0)], fps=400.0)
    b = T.behind(m, every(fine, 16), qs)
    assert not b.folds
    X, Y, H, e = fine.x, fine.y, fine.heading, m.hitch(True)[0]
    for i, q in enumerate(qs):
        xs = [a.x for a in q.axles]
        x0 = sum(xs) / len(xs) if q.steering is None or q.steering.kind == "lines" else min(xs) / (1 + q.steering.share)
        X, Y, H = pulled(e, X, Y, H, q, x0)
        assert np.hypot(b.tracks[i].x - X[::16], b.tracks[i].y - Y[::16]).max() < 2e-3, names[i]
        if i + 1 < len(qs):
            nxt = qs[i + 1]
            e = (q.fifth if nxt.kind == "semi" else q.hook if q.hook is not None else min(xs) - q.rear) - x0


@pytest.mark.parametrize("title", [n for n in T.TRAILERS if T.TRAILERS[n].steering is not None and T.TRAILERS[n].steering.kind not in ("self", "bogie")])
def test_wheels_roll_in_a_steady_bend(title):
    q = T.TRAILERS[title]
    m = truck() if q.kind == "semi" else truck("Truck, three axles")
    r = max(20.0, 1.3 * T.tightest(m, q))
    tk = bends([(90 if len(q.axles) < 8 else 140, 1 / r)])
    b = T.behind(m, tk, q)
    k = [i for i, u in enumerate(b.units) if u.chassis][-1]
    u, t = b.units[k], b.tracks[k]
    w = C.wheels(u, t)
    for i, a in enumerate(u.chassis.axles):
        for side, v in (("L", a.track / 2), ("R", -a.track / 2)):
            steer, roll = w.of(f"{i + 1}{side}")
            X = a.x - u.line
            goes = np.arctan2(t.v + t.r * X, t.u - t.r * v)
            assert abs(D.wrap(goes[-20] - steer[-20])) < R2(0.5)
            c, s = np.cos(t.heading), np.sin(t.heading)
            path = np.hypot(np.diff(t.x + c * X - s * v), np.diff(t.y + s * X + c * v)).sum()
            assert abs(roll[-1] - roll[0]) * a.r == pytest.approx(path, rel=5e-3)


def test_a_castor():
    m, q = truck(), T.TRAILERS["Semi-trailer, last axle follows"]
    ahead = bends(S_BEND)
    two = T.behind(m, ahead, dataclasses.replace(SEMI, axles=SEMI.axles[:2]))
    b = T.behind(m, ahead, q)
    assert not b.ends and np.abs(b.tracks[0].heading - two.tracks[0].heading).max() < 1e-9          # free, it holds nothing
    fast = bends([(200, 0), (150, 0.01), (100, -0.01)], u=14.0)                                       # locked above 40 km/h
    b = T.behind(m, fast, q)
    assert np.abs(b.units[0].stands).max() == 0.0
    assert np.abs(b.tracks[0].heading - T.behind(m, fast, SEMI).tracks[0].heading).max() < 1e-9
    f, g = T.Follower(m, q, 0, 0, 0), T.Follower(m, SEMI, 0, 0, 0)                                     # and in reverse
    for i in range(1, 120):
        p = (-0.08 * i, 0.0005 * i * i * 0.08, -0.0002 * i)
        f.step(*p, 2.0), g.step(*p, 2.0)
    assert f.angles == pytest.approx(g.angles, abs=1e-12)


@pytest.mark.parametrize("title", ["Semi-trailer", "Semi-trailer, axles led", "Long load on a turning bogie", "Trailer on a drawbar",
                                   "Heavy semi-trailer, every line steers", "Heavy modules on a bar", "Trailer, axles in the middle"])
def test_there_and_back_other_rates_and_other_places(title):
    q = T.TRAILERS[title]
    m = truck() if q.kind == "semi" else truck("Truck, three axles")
    tk = bends([(3, 0), (8, 1 / 20), (5, -1 / 25)])
    f = T.Follower(m, q, 0, 0, 0)
    first = np.array(f.places)
    for i in [*range(1, len(tk)), *range(len(tk) - 2, -1, -1)]:
        f.step(tk.x[i], tk.y[i], tk.heading[i], 2.0)
    assert np.abs(np.array(f.places) - first).max() < 1e-4                       # rolling has no memory of which way it went
    fine = bends(S_BEND, fps=200.0)
    ref = T.behind(m, fine, q)
    for k in (4, 8, 20):
        got = T.behind(m, every(fine, k), q)
        for a, b in zip(got.tracks, ref.tracks):
            assert np.hypot(a.x - b.x[::k], a.y - b.y[::k]).max() < 3e-3
    tk = every(fine, 8)
    mirror = dataclasses.replace(tk, y=-tk.y, heading=-tk.heading, r=-tk.r)
    a, b = T.behind(m, tk, q), T.behind(m, mirror, q)
    assert np.abs(a.angles + b.angles).max() < 1e-9
    c, s = math.cos(2.1), math.sin(2.1)
    far = dataclasses.replace(tk, x=4000 + c * tk.x - s * tk.y, y=-7000 + s * tk.x + c * tk.y, heading=tk.heading + 2.1)
    assert np.abs(T.behind(m, far, q).angles - a.angles).max() < 1e-7


def test_follower_state_and_hands():
    m, q = truck(), T.TRAILERS["Heavy semi-trailer, every line steers"]
    tk = bends(S_BEND)
    hand = T.Hand((0, 20, 45, 80), (0, 0.2, -0.15, 0), (0, 0.1, 0.2, 0))
    b = T.behind(m, tk, q, hand=[hand])
    gone = np.r_[0.0, np.cumsum(np.hypot(np.diff(tk.x), np.diff(tk.y)))]
    rows = hand.rows(gone, tk.t)
    f = T.Follower(m, q, tk.x[0], tk.y[0], tk.heading[0])
    f.step(tk.x[0], tk.y[0], tk.heading[0], hand=[rows[0]])
    kept = None
    for i in range(1, len(tk)):
        f.step(tk.x[i], tk.y[i], tk.heading[i], 2.0, hand=[rows[i]])
        assert f.angles == pytest.approx(b.angles[i].tolist(), abs=1e-9)
        if i == 300:
            kept = f.state()
    end = f.angles
    f.restore(kept)
    for i in range(301, len(tk)):
        f.step(tk.x[i], tk.y[i], tk.heading[i], 2.0, hand=[rows[i]])
    assert f.angles == end


# =====================================================================================================================
# the swept room against the ground painted in 10 cm squares
# =====================================================================================================================

def painted(model, track, b, cell=0.10):
    things = [(model, track)] + [(u, t) for u, t in zip(b.units, b.tracks) if u.on == "chain"]
    lo = np.array([min(t.x.min() for _u, t in things), min(t.y.min() for _u, t in things)]) - 30.0
    hi = np.array([max(t.x.max() for _u, t in things), max(t.y.max() for _u, t in things)]) + 30.0
    G = np.zeros(((hi - lo) / cell).astype(int), bool)
    for u, t in things:
        U, V = np.meshgrid(np.arange(-u.ends[1], u.ends[0] + 1e-9, 0.07), np.linspace(-u.width / 2, u.width / 2, int(u.width / 0.07)))
        for i in range(0, len(t.x), 2):
            c, s = math.cos(t.heading[i]), math.sin(t.heading[i])
            G[((t.x[i] + c * U - s * V - lo[0]) / cell).astype(int), ((t.y[i] + s * U + c * V - lo[1]) / cell).astype(int)] = True
    return G, lo


TRAINS = [("Semi-trailer",), ("Semi-trailer", "Trailer on a drawbar"), ("Long load on a turning bogie",)]


@pytest.mark.parametrize("names", TRAINS)
@pytest.mark.parametrize("parts", ["round", "s"])
def test_the_strip_is_what_is_swept(names, parts):
    m, qs, cell = truck(), [T.TRAILERS[n] for n in names], 0.10
    r = 1.1 * T.tightest(m, qs)
    tk = bends([(10, 0), (r * math.pi, 1 / r), (30, 0)] if parts == "round" else [(10, 0), (r, 1 / r), (r, -1 / r), (30, 0)])
    b = T.behind(m, tk, qs)
    s = SW.swept(m, tk, b)
    leg = s.legs[0]
    G, lo = painted(m, tk, b, cell)
    widest = 0.0
    B = np.zeros_like(G)
    has = np.isfinite(leg.left)
    left, right = leg.line(leg.left), leg.line(leg.right)
    for k in np.nonzero(has[:-1] & has[1:])[0]:
        for f in np.linspace(0.0, 1.0, 6):
            p, q = left[k] * (1 - f) + left[k + 1] * f, right[k] * (1 - f) + right[k + 1] * f
            at = ((p + (q - p) * np.linspace(0, 1, int(np.hypot(*(p - q)) / 0.06) + 2)[:, None] - lo) / cell).astype(int)
            B[at[:, 0], at[:, 1]] = True
    near = B.copy()
    for _ in range(2):
        near[1:] |= near[:-1].copy()
        near[:-1] |= near[1:].copy()
        near[:, 1:] |= near[:, :-1].copy()
        near[:, :-1] |= near[:, 1:].copy()
    assert (G & ~near).sum() * cell ** 2 < 0.2                                     # nothing swept lies outside it
    for k in np.nonzero(leg.on)[0]:                                               # and it is no wider than what is painted
        n = np.array([-math.sin(leg.dir[k]), math.cos(leg.dir[k])])
        w = 0.0
        for sign in (1.0, -1.0):
            at = ((leg.xy[k] + sign * np.arange(0, 30, 0.05)[:, None] * n - lo) / cell).astype(int)
            free = ~G[at[:, 0].clip(0, G.shape[0] - 1), at[:, 1].clip(0, G.shape[1] - 1)]
            w += np.argmax(free) * 0.05
        widest = max(widest, w)
    assert s.width == pytest.approx(widest, abs=0.30)


# =====================================================================================================================
# reversing to a dock
# =====================================================================================================================

def rear_of(b):
    e, t = b.units[0].ends[1], b.tracks[0]
    return t.x[-1] - e * math.cos(t.heading[-1]), t.y[-1] - e * math.sin(t.heading[-1]), t.heading[-1]


REVERSED = [("truck", "Tractor unit", "Semi-trailer"), ("truck", "Tractor unit", "Semi-trailer, axles led"), ("car", "Car", "Car trailer"),
            ("truck", "Tractor unit", "Heavy semi-trailer, every line steers"), ("truck", "Truck, two axles", "Trailer, axles in the middle")]


@pytest.mark.parametrize("kind, preset, title", REVERSED)
def test_what_is_offered_lands_at_the_dock(kind, preset, title):
    R, m, q = random.Random(title), M.make(kind, preset), T.TRAILERS[title]
    L, landed = -T.units(q)[0].line, 0
    for _ in range(4):
        x, y, h = R.uniform(-50, 50), R.uniform(-50, 50), R.uniform(-3, 3)
        back, side, angle = R.uniform(1.5, 4) * L, R.uniform(-0.3, 0.3), R.choice([0.0, R.uniform(-0.3, 0.3)])
        d = L + back
        dock = (x - d * math.cos(h) - side * back * math.sin(h), y - d * math.sin(h) + side * back * math.cos(h), h + R.uniform(-0.7, 0.7))
        k = BK.back_in(m, q, x, y, h, angle, dock=dock)
        if not k.ok:
            if k.ahead is None:
                continue
            k = BK.back_in(m, q, x, y, h, angle, dock=dock, first=k.ahead)
            assert k.ok
        landed += 1
        for fps in (24.0, 25.0, 60.0):
            t = P.plan(k.drive, m, fps)
            b = T.behind(m, t, [q], k.angles, lands=k.lands)
            r = rear_of(b)
            assert math.hypot(r[0] - dock[0], r[1] - dock[1]) <= 0.10 and abs(D.wrap(r[2] - dock[2])) <= R2(1.0)
            assert not b.folds and not b.notes
            assert np.abs(C.wheels(m, t).steer).max() <= max(a.steer for a in m.chassis.axles) + 1e-6
            assert max(np.hypot(np.diff(s.x), np.diff(s.y)).max() for s in b.tracks) * fps < 2.6
            assert np.abs(np.diff(b.angles, axis=0)).max() * fps < 0.8
    assert landed >= 2


def test_lands_says_when_it_starts_differently():
    m = truck()
    k = BK.back_in(m, SEMI, 0, 0, 0, dock=(-45.0, 3.0, 0.3))
    t = P.plan(k.drive, m, 25.0)
    assert not T.behind(m, t, [SEMI], [R2(2)], lands=k.lands).notes
    assert any("does not come to where" in s for s in T.behind(m, t, [SEMI], [R2(4)], lands=k.lands).notes)


# =====================================================================================================================
# faults (each of these failed on 25 Dec 2026)
# =====================================================================================================================

def test_lands_counts_when_it_drives_on_at_once():
    """The landing lies between two frames, and by the later one the truck drives ahead again: it must not be dropped in silence."""
    m, dock = M.make("car", "Car"), (-47.693382516627565, -0.9517180138078345, -0.2979119208125714)
    k = BK.back_in(m, CAR_T, 0, 0, 0, dock=dock)
    assert k.ok
    end = P.plan(k.drive, m, 24.0)
    x, y, h = end.x[-1], end.y[-1], end.heading[-1]
    c, s = math.cos(h), math.sin(h)
    on = D.Piece(np.array([(x, y), (x + 20 * c, y + 20 * s), (x + 40 * c - 6 * s, y + 40 * s + 6 * c)]))
    t = P.plan(dataclasses.replace(k.drive, pieces=[*k.drive.pieces, on]), m, 24.0)
    b = T.behind(m, t, [CAR_T], k.angles, lands=k.lands)
    i, e, tr = int(k.lands[0][0] * 24.0), b.units[0].ends[1], b.tracks[0]
    miss = math.hypot(tr.x[i] - e * math.cos(tr.heading[i]) - dock[0], tr.y[i] - e * math.sin(tr.heading[i]) - dock[1])
    assert b.notes or miss <= 0.10


def test_a_landing_the_hitch_cannot_reach_is_said():
    m = truck()
    k = BK.back_in(m, SEMI, 0, 0, 0, dock=(-45.0, 3.0, 0.3))
    t = P.plan(k.drive, m, 25.0)
    try:
        b = T.behind(m, t, [SEMI], k.angles, lands=[(k.lands[0][0], [R2(170)])])
    except ValueError:
        return
    assert b.notes


@pytest.mark.parametrize("names, r", [(("Semi-trailer", "Trailer on a drawbar"), 9.1), (("Semi-trailer", "Dolly on a stiff bar", "Semi-trailer"), 11.9)])
def test_width_beyond_three_quarters_of_a_circle(names, r):
    """Going on round the same circle the strip hardly gets wider: the last trailer, across the ring, is not beside the truck. (Painted: 9.1 m and 6.3 m
    where the module says 14.0 m and 19.1 m after 270 degrees.)"""
    m, qs, w = truck(), [T.TRAILERS[n] for n in names], []
    for a in (180, 300):
        tk = bends([(10, 0), (r * R2(a), 1 / r), (45, 0)])
        b = T.behind(m, tk, qs)
        assert not b.folds
        w.append(SW.swept(m, tk, b).width)
    assert w[1] < w[0] + 2.0


def test_swept_of_a_body_ahead_of_its_line():
    m, q = truck(), T.Trailer("x", "semi", (A(-6.0, 2.0, r=0.4), A(-7.3, 2.0, r=0.4)), 1.0, -1.0)
    tk = bends([(20, 0.05)])
    assert SW.swept(m, tk, T.behind(m, tk, q)).width > 2.0


def test_the_line_and_the_stiff_axles():
    """``line=`` away from the middle of the stiff axles: refused, or it stands as ``standing`` says and rolls."""
    m = truck()
    try:
        q = T.Trailer("x", "semi", (A(-6.0, 2.0, r=0.5), A(-7.3, 2.0, r=0.5), A(-8.6, 2.0, 0.7, r=0.5)), 1.5, 3.0, steering=T.Steering("led", line=-5.0))
    except ValueError:
        return
    b = T.behind(m, bends([(80, 1 / 14)]), q)
    assert T.standing(m, q, 1 / 14) == pytest.approx(b.angles[-1].tolist(), abs=R2(0.5))


def test_a_hitch_further_ahead_than_the_trailer_is_long():
    """Refused, or its axles stand still on a straight road."""
    dolly = T.Trailer("d", "centre", (A(-9.0, 2.0, r=0.4), A(-10.3, 2.0, r=0.4)), 1.0, 1.0, fold=1.2, fifth=-3.0)
    q = T.Trailer("s", "semi", (A(-4.5, 2.0, 0.7, r=0.4),), 1.0, 1.0, steering=T.Steering("led"))
    try:
        b = T.behind(truck("Truck, three axles"), bends([(20, 0), (30, 1 / 40), (30, 0)]), [dolly, q])
    except ValueError:
        return
    assert np.abs(np.diff(b.units[1].stands[:, 0])).max() < R2(10)


def test_the_rear_stays_on_the_way_or_beside_says_it():
    m, q = truck(), T.TRAILERS["Long load on a turning bogie"]
    u = T.units(q)[0]
    way = [(m.hitch(True)[0] + u.line - u.ends[1], 0.0), (-75.0, -14.0), (-100.0, -14.0)]
    k = BK.back_in(m, q, 0, 0, 0, way=way)
    more = 0.0 if k.ok else k.ahead                               # refused, with how far to pull ahead: it comes back along that first
    k = k if k.ok else BK.back_in(m, q, 0, 0, 0, way=way, first=more)
    assert k.ok and k.beside <= BK.BESIDE
    b = T.behind(m, P.plan(k.drive, m, 25.0), [q], k.angles, lands=k.lands)
    t, e, cv = b.tracks[0], u.ends[1], D.Curve(np.array(way), None, None, False, 0.02)
    W = np.r_[np.stack([way[0][0] + np.linspace(more, 0.0, 50), np.zeros(50)], -1), cv.point(np.linspace(0.0, cv.length, 3000))]
    off = max(np.hypot(W[:, 0] - x, W[:, 1] - y).min() for x, y in zip(t.x - e * np.cos(t.heading), t.y - e * np.sin(t.heading)))
    assert off <= max(k.beside, 0.0) + 0.10


NAN, INF = math.nan, math.inf
_T, _K = truck(), bends([(4, 0)])
_LED = T.TRAILERS["Semi-trailer, axles led"]
WRONG = {
    "behind trailers=None": lambda: T.behind(_T, _K, None),
    "behind trailers=1": lambda: T.behind(_T, _K, 1),
    "behind angles=1": lambda: T.behind(_T, _K, SEMI, angles=1),
    "behind angles=[nan]": lambda: T.behind(_T, _K, SEMI, angles=[NAN]),
    "behind hand=1": lambda: T.behind(_T, _K, _LED, hand=1),
    "behind lands=1": lambda: T.behind(_T, _K, SEMI, lands=1),
    "behind lands=[1]": lambda: T.behind(_T, _K, SEMI, lands=[1]),
    "behind lands=[(1, nan)]": lambda: T.behind(_T, _K, SEMI, lands=[(1, NAN)]),
    "behind lands='x'": lambda: T.behind(_T, _K, SEMI, lands="x"),
    "Hand(at=1)": lambda: T.Hand(at=1),
    "Hand((0,), None)": lambda: T.Hand((0,), None),
    "Follower at nan": lambda: T.Follower(_T, SEMI, NAN, 0, 0),
    "step(nan)": lambda: T.Follower(_T, SEMI, 0, 0, 0).step(NAN, 0, 0),
    "step(inf)": lambda: T.Follower(_T, SEMI, 0, 0, 0).step(INF, 0, 0),
    "step(hand=1)": lambda: T.Follower(_T, _LED, 0, 0, 0).step(1, 0, 0, hand=1),
    "step(hand=[[]])": lambda: T.Follower(_T, _LED, 0, 0, 0).step(1, 0, 0, hand=[[]]),
    "Steering(kind=[])": lambda: T.Steering(kind=[]),
    "standing(None)": lambda: T.standing(_T, SEMI, None),
    "Trailer(front=nan)": lambda: dataclasses.replace(SEMI, front=NAN),
    "Trailer(bar=nan)": lambda: dataclasses.replace(T.TRAILERS["Heavy modules on a bar"], bar=NAN),
    "swept train='x'": lambda: SW.swept(_T, _K, "x"),
    "back_in dock=1": lambda: BK.back_in(_T, SEMI, 0, 0, 0, dock=1),
    "back_in dock far": lambda: BK.back_in(_T, SEMI, 0, 0, 0, dock=(1e300, 0, 0)),
}
RIGHT = {
    "Steering kind": lambda: T.Steering("x"),
    "Steering share": lambda: T.Steering("led", share=NAN),
    "Steering lock_speed": lambda: T.Steering("self", lock_speed=0),
    "no trailers": lambda: T.behind(_T, _K, []),
    "hand on a stiff one": lambda: T.Follower(_T, SEMI, 0, 0, 0).step(1, 0, 0, hand=[0.1]),
    "two hands": lambda: T.behind(_T, _K, _LED, hand=[None, None]),
    "lands of two": lambda: T.behind(_T, _K, SEMI, lands=[(1.0, [0.0, 0.0])]),
    "dock and way": lambda: BK.back_in(_T, SEMI, 0, 0, 0),
    "two trailers to a dock": lambda: BK.back_in(_T, [SEMI, SEMI], 0, 0, 0, dock=(-40, 0, 0)),
    "a drawbar trailer to a dock": lambda: BK.back_in(_T, T.TRAILERS["Trailer on a drawbar"], 0, 0, 0, dock=(-40, 0, 0)),
    "dock of two": lambda: BK.back_in(_T, SEMI, 0, 0, 0, dock=(1, 2)),
    "dock nan": lambda: BK.back_in(_T, SEMI, 0, 0, 0, dock=(NAN, 0, 0)),
    "too far folded": lambda: BK.back_in(_T, SEMI, 0, 0, 0, 2.0, dock=(-40, 0, 0)),
}


@pytest.mark.parametrize("what", [*RIGHT, *WRONG])
def test_wrong_input_is_refused_in_a_sentence(what):
    with pytest.raises(ValueError) as e:
        {**RIGHT, **WRONG}[what]()
    said = str(e.value)
    assert said[:1].isupper() and said.endswith(".") and "\n" not in said
