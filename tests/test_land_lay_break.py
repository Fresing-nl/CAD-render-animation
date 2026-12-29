"""Task 0870a: the cables on land, tried by someone who did not write them (from the brief, points 2 – 7; its own
measuring, not the author's). A test that fails here shows a fault of ``core/land_lay.py``."""
import math
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fresing_render.core import land_lay as L  # noqa: E402
from fresing_render.core import paths as P  # noqa: E402

WHEEL = np.array([4.0, 0.0, 2.0])
R = 2.5
FIVE = (0.10, 0.12, 0.06, 0.10, 0.08)


def quadrant(y=0.0):
    return P.Wheel(centre=np.array([4.0, y, 2.0]), axis=np.array([0.0, 1.0, 0.0]), radius=R, side=-1)


def cables(thick=(0.1,), **kw):
    n = len(thick)
    return [L.Cable(d, [quadrant((0.5 * (n - 1) - i) * 0.6)], **{"bend": 2.0, **kw}) for i, d in enumerate(thick)]


def guide(**kw):
    return L.Guide(**{**dict(mouth=(-4.0, 0.0, 0.0), entry=(-1.2, 0.0, 2.2), width=0.75, radius=2.2), **kw})


def machine(x, y=0.0, a=0.0, z=0.0, pitch=0.0):
    """Heading ``a`` to the left, ``pitch`` nose down; metres and radians."""
    x, y, a, z, pitch = (np.array(v, float) for v in np.broadcast_arrays(x, y, a, z, pitch))
    ca, sa, cp, sp = np.cos(a), np.sin(a), np.cos(pitch), np.sin(pitch)
    M = np.tile(np.eye(4), (len(x), 1, 1))
    M[:, :3, 0] = np.stack([ca * cp, sa * cp, -sp], 1)
    M[:, :3, 1] = np.stack([-sa, ca, 0 * a], 1)
    M[:, :3, 2] = np.stack([ca * sp, sa * sp, cp], 1)
    M[:, :3, 3] = np.stack([x, y, z], 1)
    return M


def turn(F, r, ang=math.pi / 2, before=20.0, after=30.0):
    s = np.linspace(0, before + r * ang + after, F)
    a = np.clip((s - before) / r, 0, ang)
    e = np.maximum(s - before - r * ang, 0)
    return machine(np.minimum(s, before) + r * np.sin(a) + e * math.cos(ang), r * (1 - np.cos(a)) + e * math.sin(ang), a)


def travel(M):
    """Per picture: the most any place within 6 m of the machine's middle moved."""
    c = np.array([[sx * 6, sy * 2, z, 1] for sx in (-1, 1) for sy in (-1, 1) for z in (0, 4.5)], float)
    w = np.einsum("fij,kj->fki", M, c)[..., :3]
    return np.linalg.norm(np.diff(w, axis=0), axis=2).max(1)


def lengths(p):
    return np.append(0.0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1)))


def jump(M, c, n=60):
    """The most a mark on the cable moves in one picture beyond 1.5 x the machine and what was drawn in: (m, picture)."""
    may = 1.5 * travel(M) + 1.5 * np.abs(np.diff(np.nan_to_num(c.drawn))) + 0.02
    out = (0.0, 0)
    for m in np.linspace(0, c.length, n):
        d = np.linalg.norm(np.diff(c.mark(m), axis=0), axis=1) - may
        out = max(out, (float(d.max()), int(d.argmax()) + 1))
    return out


def on_the_wheel(M, c, f, angle=120.0):
    """The metre mark that stands at a fixed angle of the wheel, seen from the machine."""
    p, m = c.at(f)
    u = (p - M[f, :3, 3]) @ M[f, :3, :3] - WHEEL
    a, r = np.degrees(np.arctan2(u[:, 2], u[:, 0])), np.hypot(u[:, 0], u[:, 2])
    k = next(i for i in range(len(a) - 1) if a[i] < angle <= a[i + 1] and r[i] < R + 0.3)
    return m[k] + (angle - a[k]) / (a[k + 1] - a[k]) * (m[k + 1] - m[k])


# ---- faults -----------------------------------------------------------------------------------------------------------
def test_a_tiny_swing_while_it_stands_does_not_bend_the_cable():
    """Brief 5 (stop, go on): 1 mrad to the left and back while it stands moves the guide's mouth 4 mm."""
    x = np.concatenate([np.linspace(0, 20, 150), np.full(10, 20.0), np.linspace(20, 40, 150)])
    a = np.zeros(len(x))
    a[150:160] = 1e-3 * np.concatenate([np.linspace(0, 1, 5), np.linspace(1, 0, 5)])
    c = L.lay(machine(x, a=a), cables(), guide(), depth=1.5).cables[0]
    p, _ = c.at(len(x) - 1)
    laid = p[(p[:, 0] > 5) & (p[:, 0] < 30)]
    assert np.abs(laid[:, 1]).max() < 0.02, "it lies beside the way"
    assert c.tightest[0] > 1.8


def test_a_closed_round_trip():
    """Brief 2: once round a circle of 20 m radius, back to the start."""
    t = np.linspace(0, 2 * math.pi, 400)
    M = machine(20 * np.sin(t), 20 * (1 - np.cos(t)), t)
    c = L.lay(M, cables(), guide(), depth=1.0).cables[0]
    assert np.nanmax(np.abs(c.drawn)) < 2.0
    assert jump(M, c)[0] < 0.1


def test_a_round_trip_almost_closed():
    t = np.linspace(0, 1.9 * math.pi, 400)
    M = machine(20 * np.sin(t), 20 * (1 - np.cos(t)), t)
    c = L.lay(M, cables(), guide(), depth=1.0).cables[0]
    assert np.nanmax(np.abs(c.drawn)) < 2.0 and jump(M, c)[0] < 0.1


def test_back_further_than_was_laid_draws_no_more_cable_than_there_is():
    x = np.concatenate([np.linspace(0, 30, 100), np.linspace(30, -60, 300)])
    lay = L.lay(machine(x), cables(), guide(), depth=1.0, behind=6.0)
    c = lay.cables[0]
    worst = max((lengths(c.at(f)[0])[-1] - c.length, f) for f in range(0, len(x), 10))
    assert worst[0] < 0.01, f"{worst[0]:.2f} m of cable too much in picture {worst[1] + 1}"
    for f in (150, 300, 399):                                   # the same end, asked in two ways
        assert np.linalg.norm(c.at(f)[0][-1] - c.mark(c.length)[f]) < 0.01


def test_back_round_a_bend_the_way_it_came_adds_no_corner():
    """Brief 5 + 6: the drive forward alone bends to 1.96 m; going back over the same line lays nothing new."""
    M = turn(400, 12)
    forward = L.lay(M, cables(), guide(), depth=2.0).cables[0].tightest[0]
    both = L.lay(np.concatenate([M, M[::-1]]), cables(), guide(), depth=2.0).cables[0]
    assert both.tightest[0] > forward - 0.1, f"{both.tightest[0]:.2f} m in picture {both.tightest[1] + 1}"


def test_in_a_tight_bend_the_cable_stays_over_its_wheel():
    M = turn(500, 5, after=42.0)
    c = L.lay(M, [L.Cable(0.1, [quadrant(1.2)], bend=2.0)], guide(), depth=2.0).cables[0]
    low = min(((float(np.interp(4.0, *_side_view(M, c, f))), f) for f in range(0, 500)), key=lambda q: q[0])
    assert low[0] > WHEEL[2], f"at the wheel it stands at {low[0]:.2f} m in picture {low[1] + 1}"
    assert jump(M, c)[0] < 0.3


def _side_view(M, c, f):
    u = (c.at(f)[0] - M[f, :3, 3]) @ M[f, :3, :3]
    u = u[(np.abs(u[:, 0] - 4) < 2.4) & (np.abs(u[:, 1] - 1.2) < 1.5)]
    k = np.argsort(u[:, 0])
    return u[k, 0], u[k, 2]


def test_wheels_turn_by_the_cable_on_a_wavy_ground():
    """Brief 6: what passed a fixed place of the wheel = its angle x its radius, also while the machine nods."""
    x = np.linspace(0, 30, 300)

    def ground(X, y):
        return 0.3 * np.sin(0.35 * X)
    z = ground(x, 0)
    M = machine(x, z=z, pitch=-np.arctan(np.gradient(z, x)))
    c = L.lay(M, cables(), guide(), ground, depth=1.0).cables[0]
    slip = [on_the_wheel(M, c, f) - on_the_wheel(M, c, 0) - (c.turn[f, 0] - c.turn[0, 0]) * R for f in range(0, 300, 10)]
    assert np.abs(slip).max() < 0.05, f"the cable slips {np.abs(slip).max():.2f} m over the wheel"


@pytest.mark.parametrize("what", [
    dict(poses="abc"), dict(poses=[[1], [1, 2]]), dict(cables=None), dict(cables="one"), dict(thickness=None),
    dict(thickness="0.1"), dict(ahead="far"), dict(rims=["a"]), dict(radius=None), dict(side=None), dict(guide=None),
    dict(width=None), dict(guide_radius="a"), dict(order=["a"]), dict(ground=math.nan), dict(ground="x"),
    dict(ground=lambda x, y: np.zeros(3)), dict(behind=None), dict(behind="x"), dict(forward=(1, 0)), dict(forward="x")],
    ids=lambda w: "-".join(f"{k}={v if not callable(v) else 'wrong shape'}" for k, v in w.items())[:40])
def test_odd_input_is_refused_in_words(what):
    c = {k: what[k] for k in ("thickness", "ahead", "rims") if k in what}
    w = {k: what[k] for k in ("radius", "side") if k in what}
    wheel = P.Wheel(**{**dict(centre=WHEEL, axis=np.array([0.0, 1.0, 0.0]), radius=R, side=-1), **w})
    cable = L.Cable(**{**dict(thickness=0.1, wheels=[wheel], bend=2.0), **c})
    g = {k: what[j] for j, k in (("width", "width"), ("guide_radius", "radius"), ("order", "order")) if j in what}
    rest = {k: what[k] for k in ("ground", "behind", "forward") if k in what}
    several = what.get("cables", [cable])
    with pytest.raises(L.LayError):
        L.lay(what.get("poses", machine(np.linspace(0, 20, 20))), cable if several == "one" else several,
              what.get("guide", guide(**g)), depth=1.0, **rest)


# ---- what held --------------------------------------------------------------------------------------------------------
def test_from_0_to_8_m_in_12_m_of_way_with_five_cables():
    x = np.linspace(0, 45, 300)
    lay = L.lay(machine(x), cables(FIVE), guide(), depth=np.interp(x, [15, 27], [0, 8]))
    for c in lay.cables:
        q = [c.at(f) for f in range(0, 300, 20)]
        assert max(np.abs(lengths(p) - (m - m[0])).max() for p, m in q) < 1e-3
        last, m = c.at(299)
        for f in (120, 180, 240):                               # what lies behind the mouth lies there still
            p, s = c.at(f)
            k = np.flatnonzero(p[:, 0] < x[f] - 4.5)
            if len(k):
                there = np.stack([np.interp(s[k], m, last[:, j]) for j in range(3)], 1)
                assert np.linalg.norm(there - p[k], axis=1).max() < 0.005
        assert c.at(299)[0][:, 2].min() > -8.001
    assert min(g[0] for g in lay.gaps(5)) > -1e-3


@pytest.mark.parametrize("case", ["bend", "back"])
def test_turned_and_five_km_away_it_is_the_same_cable(case):
    x = np.concatenate([np.linspace(0, 30, 60), np.linspace(30, 20, 40), np.linspace(20, 45, 60)])
    M = turn(160, 12) if case == "bend" else machine(x)
    T = machine([5000.0], [-3000.0], [-2.3])[0]
    a, b = (L.lay(m, cables(FIVE), guide(), depth=2.0) for m in (M, T @ M))
    for c, d in zip(a.cables, b.cables):
        assert abs(c.length - d.length) < 1e-5 and np.abs(c.turn - d.turn).max() < 1e-5
        for m in np.linspace(0, min(c.length, d.length), 12):
            assert np.linalg.norm(c.mark(m) @ T[:3, :3].T + T[:3, 3] - d.mark(m), axis=1).max() < 1e-5


def test_twice_as_many_pictures_give_the_same_film():
    M = turn(601, 12)
    a, b = (L.lay(m, cables(FIVE[:2]), guide(), depth=2.0) for m in (M, M[::2]))
    for c, d in zip(a.cables, b.cables):
        assert max(np.linalg.norm(c.mark(m)[::2] - d.mark(m), axis=1).max() for m in np.linspace(0, min(c.length, d.length), 20)) < 0.02


def test_a_guide_too_narrow_is_said():
    x = np.linspace(0, 20, 40)
    with pytest.raises(L.LayError):
        L.lay(machine(x), cables(), guide(width=0.05), depth=1.0)
    lay = L.lay(machine(x), cables(FIVE), guide(width=0.30), depth=1.0)
    assert lay.layers > 1 and min(g[0] for g in lay.gaps(1)) > -1e-3


@pytest.mark.parametrize("degrees", (60, 90, -110, 150))
def test_a_sharp_turn_on_the_spot_keeps_the_cables_in_the_guide(degrees):
    """Task 0879b: from about 75 degrees on, all of the line laid so far counted as "before" the turned machine: the cables were pulled 79 m
    off and lay metres beside the guide."""
    a = math.radians(degrees)
    go = np.linspace(0.0, 18.0, 120)
    x = np.r_[go, np.full(60, 18.0), 18.0 + go * math.cos(a)]
    y = np.r_[go * 0, np.zeros(60), go * math.sin(a)]
    M = machine(x, y, np.r_[go * 0, np.linspace(0.0, a, 60), go * 0 + a])
    c = L.lay(M, cables(), guide(), depth=1.5).cables[0]
    mouth = np.einsum("fij,j->fi", M[:, :3, :3], np.array([-4.0, 0.0, 0.0])) + M[:, :3, 3]
    for f in range(10, len(M), 11):
        p, _ = c.at(f)
        d = np.diff(p[:, :2], axis=0)
        u = np.clip(((mouth[f, :2] - p[:-1, :2]) * d).sum(1) / np.maximum((d * d).sum(1), 1e-12), 0.0, 1.0)
        assert np.hypot(*(p[:-1, :2] + u[:, None] * d - mouth[f, :2]).T).min() < 0.6, f"picture {f}"
    q = c.at(len(M) - 1)[0][:, :2]                                   # at the end it lies along the two ways (behind the first and ahead of the last
    on = np.where(q[:, 0] < 18.0, np.abs(q[:, 1]), np.inf)           # picture they go on), no loop far beside them
    out = q - [18.0, 0.0]
    on = np.minimum(on, np.where(out @ [math.cos(a), math.sin(a)] > 0.0, np.abs(out @ [-math.sin(a), math.cos(a)]), np.inf))
    assert np.minimum(on, np.hypot(*out.T)).max() < 8.0
