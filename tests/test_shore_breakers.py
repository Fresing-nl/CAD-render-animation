"""Task 0842a, the independent tester's checks of core/shore.py (written by an agent that did not write the module).
Closed forms and measures are worked out here, never taken from the module. A comment "Failed before the fix" = the test failed when
it was written (22 Dec 2026, commit f5493ee), with the number measured then."""

from __future__ import annotations

import dataclasses
import math

import numpy as np
import pytest

from fresing_render.core import sea as S
from fresing_render.core import sea_types as ST
from fresing_render.core import shore as Q
from fresing_render.core import terrain as T
from fresing_render.core import water as W

G = 9.81


def ground(fn, size=512, step=2.0, depth=None):
    t = T.Terrain.new(size, depth or size, step=step)
    X, Y = points(t)
    t.base[:] = fn(X, Y)
    t.refresh_all()
    return t


def points(t):
    ny, nx = t.shape
    return np.meshgrid(t.origin[0] + np.arange(nx) * t.step, t.origin[1] + np.arange(ny) * t.step)


def grid(m):
    ny, nx = m.fade.shape
    return np.meshgrid(m.x0 + np.arange(nx) * m.step, m.y0 + np.arange(ny) * m.step)


def turned(fn, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda X, Y: fn(c * X + s * Y, -s * X + c * Y)


def one_wave(deg=0.0, depth=10.0, tp=6.0, hs=1.0):
    return S.Spec(hs=hs, tp=tp, depth=depth, toward=deg, spread=150.0)


# ------------------------------------------------------------------------------------------- closed forms

def wave_k(w, h):
    """The wave number by bisection (no Newton, no table)."""
    h = np.asarray(h, float)
    lo, hi = np.full(h.shape, 1e-9), np.maximum(2 * w * w / G, 10 * w / np.sqrt(G * h))
    for _ in range(70):
        mid = 0.5 * (lo + hi)
        low = G * mid * np.tanh(mid * h) < w * w
        lo, hi = np.where(low, mid, lo), np.where(low, hi, mid)
    return 0.5 * (lo + hi)


def snell(w, a, slope, deep):
    """Along a straight beach (waterline at 0): (cross-shore places, phase past the open sea's plane, K)."""
    x = np.arange(-deep / slope - 60.0, -0.01, 0.05)
    h = np.clip(-x * slope, 0.02, deep)
    k = wave_k(w, h)
    k0 = float(wave_k(w, np.array([deep]))[0])
    kx = np.sqrt(np.maximum(k * k - (k0 * math.sin(a)) ** 2, 1e-14))
    ph = np.concatenate([[0.0], np.cumsum((kx[1:] + kx[:-1]) * 0.025)]) - k0 * math.cos(a) * (x - x[0])

    def cg(k, h):
        return 0.5 * w / k * (1 + 2 * k * h / np.sinh(np.minimum(2 * k * h, 600.0)))
    return x, ph, np.sqrt(cg(k0, deep) * math.cos(a) / (cg(k, h) * kx / k))


def against_snell(m, deg, slope, deep, where):
    """The largest |phase| and 99 % |K| errors over the groups, at points ``where``."""
    X, Y = grid(m)
    a0 = math.radians(deg)
    U = math.cos(a0) * X + math.sin(a0) * Y
    dp, dk = 0.0, 0.0
    for i, g in enumerate(m.groups):
        x, ph, K = snell(g.wave, (g.angle - a0 + math.pi) % (2 * math.pi) - math.pi, slope, deep)
        M = where & (m.depth > 0.5)
        dp = max(dp, float(np.abs(m.dphi[i] - np.interp(U, x, ph))[M].max()))
        dk = max(dk, float(np.percentile(np.abs(m.K[i] / np.interp(U, x, K) - 1.0)[M], 99)))
    return dp, dk


@pytest.mark.parametrize("slope, off", [(1 / 8.0, 30.0), (1 / 15.0, -55.0)])
def test_a_steeper_beach_is_snells_law(slope, off):
    deep = 20.0
    t = ground(lambda X, Y: np.clip(X * slope, -deep, 3.0), 700)
    m = Q.make(t, 0.0, S.Spec(hs=1.0, tp=9.0, depth=deep, toward=off, spread=100.0), groups=2)
    dp, dk = against_snell(m, 0.0, slope, deep, (m.fade > 0.99))
    assert dp < 0.06 and dk < 0.01, (dp, dk)


def inside(t, m, d):
    X, Y = grid(m)
    x0, y0, x1, y1 = t.rect
    return np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Y - y0, y1 - Y)) > d


# Failed before the fix: past the ground the shoreline kinks (it goes on along the ground's side, not along itself). A straight
# 1 : 30 beach turned 45 degrees, waves 40 degrees off it: 50 m and more inside the ground K is
# 0.37 off (99 % of the points), with a bright line where waves cross; turned 17 degrees 0.15. Not turned: 0.002.
@pytest.mark.parametrize("deg, off", [(45.0, 40.0), (17.0, -50.0)])
def test_a_straight_coast_askew_on_the_ground_is_still_straight(deg, off):
    t = ground(turned(lambda X, Y: np.clip(X / 30.0, -20.0, 3.0), deg), 1000)
    m = Q.make(t, 0.0, S.Spec(hs=1.0, tp=8.0, depth=20.0, toward=deg + off, spread=100.0), groups=1)
    _dp, dk = against_snell(m, deg, 1 / 30.0, 20.0, inside(t, m, 50.0))
    assert dk < 0.10, dk


# --------------------------------------------------------------------------------------- walls let nothing through

def behind(w, deg, off, size=900, step=1.0):
    """The share of points close behind a wall (3 m over the water, 10 m deep, 200 m long, ``w`` thick) that the open
    sea's waves reach straight, and the median K there."""
    a = math.radians(deg)

    def fn(X, Y):
        u, v = math.cos(a) * X + math.sin(a) * Y, -math.sin(a) * X + math.cos(a) * Y
        return np.where((np.abs(u - off) < w / 2) & (np.abs(v) < 100.0), 3.0, -10.0)
    m = Q.make(ground(fn, size, step), 0.0, one_wave(deg), groups=1)
    X, Y = grid(m)
    U, V = math.cos(a) * X + math.sin(a) * Y, -math.sin(a) * X + math.cos(a) * Y
    M = (U > 15) & (U < 50) & (np.abs(V) < 50)
    return float(m.lit[0][M].mean()), float(np.median(m.K[0][M]))


@pytest.mark.parametrize("w, deg, off, step", [(1.0, 45.0, 0.0, 1.0), (2.0, 30.0, 0.0, 1.0), (3.0, 0.0, 0.0, 1.0)])
def test_a_wall_stops_the_waves(w, deg, off, step):
    lit, K = behind(w, deg, off, step=step)
    assert lit < 0.01 and K < 0.3, (lit, K)


# Failed before the fix: 1.00 of the water behind is the open sea's (K 1.00) with a 3 m wall lying one ground point further on, or
# turned 12 degrees; 0.87 (K 0.51) for 3 m and 4 m walls at 45 degrees; 2 m ground: 0.87 for a 2 m wall at 45 degrees.
# The mean over 3 x 3 ground points drowns a wall three points wide when no map point lies on its middle row (3 m high,
# 10 m deep: (-3 - 3 + 10) / 3 > 0) and "thin" only looks for walls narrower than that.
@pytest.mark.parametrize("w, deg, off, step", [(3.0, 0.0, 1.0, 1.0), (3.0, 12.0, 0.0, 1.0), (4.0, 45.0, 0.0, 1.0),
                                               (2.0, 45.0, 0.0, 2.0)])
def test_a_wall_stops_the_waves_wherever_it_lies(w, deg, off, step):
    lit, K = behind(w, deg, off, step=step)
    assert lit < 0.01 and K < 0.3, (lit, K)


# ------------------------------------------------------------------------------------------- islands and headlands

def islands(places, bed=-20.0):
    def fn(X, Y):
        h = np.full(X.shape, bed)
        for x, y, r in places:
            h = np.maximum(h, 4.0 - np.maximum(np.hypot(X - x, Y - y) - r, 0.0) / 4.0)
        return h
    return fn


# Failed before the fix for the three islands (K down to 0.53, 18 % of that water below 0.9: dark rays like a star
# from the islands' ends); one island holds.
@pytest.mark.parametrize("deg", [22.0])
@pytest.mark.parametrize("places", [((0, 0, 20),), ((0, 0, 20), (60, 70, 20), (90, -60, 20))])
def test_islands_change_nothing_far_upwave_of_them(places, deg):
    m = Q.make(ground(islands(places), 800), 0.0, one_wave(deg, 20.0, 6.8), groups=1)
    X, Y = grid(m)
    a = math.radians(deg)
    M = m.fade > 0.99
    for x, y, r in places:
        M &= (X - x) * math.cos(a) + (Y - y) * math.sin(a) < -(r + 100.0)
    assert M.sum() > 10000
    assert m.K[0][M].min() > 0.9 and m.K[0][M].max() < 1.1


def headland(X, Y):
    """Land 200 m wide, the sea on three sides, beaches 1 : 20 down to 15 m."""
    return np.clip(np.minimum(np.minimum(X + 100.0, Y + 100.0), 100.0 - Y) / 20.0, -15.0, 4.0)


# Failed before the fix: Hs 1.59 m (median) behind the headland, 1.26 m before it, 1.5 m on the open sea. Where rays have crossed, the distance
# between them (``_spread``) is negative and ``np.maximum(b, B_MIN)`` keeps them at the focus' own height for ever after
# (27 % of this group's ray samples); now |b|, and the
# sea lies round a headland instead of beside it.
def test_waves_along_a_headland_are_lower_behind_it():
    m = Q.make(ground(headland), 0.0, S.Spec(hs=1.5, tp=7.0, depth=20.0, toward=90.0, spread=30.0), groups=4)
    X, Y = grid(m)
    lee = (X > 0) & (X < 200) & (Y > 170) & (Y < 230)
    luv = (X > 0) & (X < 200) & (Y < -170) & (Y > -230)
    assert np.median(m.hs[lee]) < 0.9 * np.median(m.hs[luv]), (np.median(m.hs[lee]), np.median(m.hs[luv]))


def steepest(m, t=5.0):
    """The steepest step of the drawn water between map points deeper than 2 m, over the open sea's own."""
    X, Y = grid(m)
    M = (m.depth > 2.0) & (m.fade > 0.99)
    z, r = m.height(X, Y, t), m.rows
    sea = sum(r.amp[n] * np.sin(r.k[n] * (r.dx[n] * X + r.dy[n] * Y) + r.phase[n] - r.omega[n] * t) for n in range(len(r)))
    a = max((np.abs(np.diff(z, axis=0)) * (M[1:] & M[:-1])).max(), (np.abs(np.diff(z, axis=1)) * (M[:, 1:] & M[:, :-1])).max())
    return float(a / max(np.abs(np.diff(sea, axis=0)).max(), np.abs(np.diff(sea, axis=1)).max()))


# Failed before the fix: the ground's own edge works as a lens. A ground 10 m deep with one small island, the ocean type North Sea
# (35 m deep): 120 m and more from the island Hs goes from 1.25 to 2.83 m (open sea 2.03) in hard-edged wedges along the
# ground's sides, and the water stands 2.2-3 x as steep as the open sea's (a wall in the picture).
def test_a_level_bed_shallower_than_the_sea_makes_no_wedges():
    t = ground(lambda X, Y: np.maximum(-10.0, 3.0 - np.hypot(X, Y) / 4.0), 500)
    m = Q.make(t, 0.0, ST.type_spec("NORTH_SEA"), groups=6)
    X, Y = grid(m)
    far = inside(t, m, 20.0) & (np.hypot(X, Y) > 120.0) & (X < 0)
    open_hs = 4.0 * math.sqrt(float((m.rows.amp ** 2).sum()) / 2.0)
    assert steepest(m) < 1.8
    assert m.hs[far].max() < 1.25 * open_hs, (m.hs[far].max(), open_hs)


def test_the_drawn_water_has_no_walls_at_an_island_in_a_level_sea():
    t = ground(lambda X, Y: np.maximum(-20.0, 5.0 - np.hypot(X, Y) / 10.0), 500)
    assert steepest(Q.make(t, 0.0, S.Spec(hs=1.5, tp=7.0, depth=20.0, toward=10.0, spread=30.0), groups=4)) < 1.8


# ---------------------------------------------------------------------------------------------- the key, old=

def wet_difference(a, b):
    M = (a.depth > 0.5) & (b.depth > 0.5) & (a.fade > 0.99)
    return float(np.abs(a.hs - b.hs)[M].max()), int((np.abs(a.dphi - b.dphi)[:, M] > 1e-6).any(0).sum())


# Failed before the fix: the key holds every dry point as "-1", but the maps read how high the dry ground beside the water is (the
# means over ground points, the depth between two map points). Dry ground two points from the water raised by 5 m: the
# key stays, a fresh make gives other maps (Hs 0.03 m of 1.0 m off where it is deeper than 0.5 m, 0.11 m at the edge), and ``old=`` hands back the old ones.
@pytest.mark.parametrize("step", [1.0, 2.0])
def test_the_same_key_means_the_same_maps(step):
    def fn(X, Y):
        return np.clip((X - 10.0 * np.sin(Y / 20.0)) / 15.0, -12.0, 5.0)
    spec = one_wave(10.0, 12.0)
    t = ground(turned(fn, 17.0), 256, step)
    sh = W.shore(t, 0.0, spec)
    near = sh.line.copy()                              # the water's last points and the four beside each
    near[1:] |= sh.line[:-1]
    near[:-1] |= sh.line[1:]
    near[:, 1:] |= sh.line[:, :-1]
    near[:, :-1] |= sh.line[:, 1:]
    a = Q.make(t, 0.0, spec, groups=1)
    t.base[~sh.sea & ~near] += 5.0
    t.refresh_all()
    b = Q.make(t, 0.0, spec, groups=1)
    if a.key == b.key:
        for n in ("dphi", "K", "hs", "white", "r2"):
            assert np.array_equal(getattr(a, n), getattr(b, n)), (n, wet_difference(a, b))


@pytest.mark.parametrize("change", ["pit at the ground's edge", "new island", "surf dug"])
def test_old_maps_give_the_same_as_new_ones(change):
    def fn(X, Y):
        d = X - 40.0 + 50.0 * np.sin(Y / 70.0)
        return np.clip(np.where(d < 0, d / 9.0, d / 12.0), -34.0, 9.0)
    spec = S.Spec(hs=1.0, tp=4.5, depth=30.0, toward=25.0, spread=20.0)
    t = ground(fn, 256)
    a = Q.make(t, 0.0, spec, groups=3)
    X, Y = points(t)
    x, y, r, dh = {"pit at the ground's edge": (-126, 20, 12, -4), "new island": (-70, -30, 14, 30), "surf dug": (-14, 60, 9, -2),
                   "one point": (0, 0, 2, 1)}[change]
    t.base[:] += dh * np.clip(1.0 - (np.hypot(X - x, Y - y) / r) ** 2, 0.0, 1.0)
    t.refresh_all()
    b, c = Q.make(t, 0.0, spec, groups=3, old=a), Q.make(t, 0.0, spec, groups=3)
    assert b.key == c.key != a.key
    for n in ("dphi", "K", "tau", "turn", "hs", "sat", "white", "depth", "setup", "swash", "r2", "peak"):
        assert np.allclose(getattr(b, n), getattr(c, n), rtol=0, atol=1e-9), n


def test_a_group_that_felt_nothing_is_taken_over_and_the_same():
    def fn(X, Y):
        return np.clip(np.where(X < 40, (X - 40.0) / 6.0, (X - 40.0) / 12.0), -34.0, 9.0)
    spec = S.Spec(hs=1.0, tp=4.5, depth=0.0, toward=25.0, spread=20.0, swells=(S.Swell(0.5, 11.0, 10.0),))
    t = ground(fn, 256)
    a = Q.make(t, 0.0, spec, groups=4)
    X, Y = points(t)
    t.base[:] -= 30.0 * np.clip(1.0 - (np.hypot(X + 110.0, Y - 20.0) / 10.0) ** 2, 0.0, 1.0)   # deep: long waves only
    t.refresh_all()
    b, c = Q.make(t, 0.0, spec, groups=4, old=a), Q.make(t, 0.0, spec, groups=4)
    assert 0 < len(b.made) < len(c.made) == 4
    for n in ("dphi", "K", "tau", "turn", "hs", "white", "r2"):
        assert np.allclose(getattr(b, n), getattr(c, n), rtol=0, atol=1e-9), n


# Failed before the fix, the same fault: a hollow dug below the sea's level in dry ground keeps the key, so the warning that the sea
# is drawn in it never comes when the old maps (or the kept file) are at hand.
def test_a_hollow_dug_behind_the_beach_is_told():
    spec = one_wave(0.0, 12.0)
    t = ground(lambda X, Y: np.clip(X / 12.0, -12.0, 5.0), 200)
    a = Q.make(t, 0.0, spec, groups=1)
    X, Y = points(t)
    t.base[np.hypot(X - 40.0, Y) < 8.0] = -2.0
    t.refresh_all()
    assert Q.make(t, 0.0, spec, groups=1, old=a) is a          # the maps stay; the warning is water.shore's own
    assert any("below the sea" in w for w in W.shore(t, 0.0, spec).warnings)


# ------------------------------------------------------------------------------------------- breaking and run-up

# Failed before the fix: 38 m on a quay wall 12 m deep with waves of 1 m, 56-68 m on a cliff or breakwater in others (Stockdon's
# beaches were 1 : 100 to 1 : 9; the formula grows with the slope without end). ``water.shore`` gives the same number.
def test_the_run_up_on_a_wall_is_no_higher_than_waves_can_go():
    t = ground(lambda X, Y: np.where(X > 0, 10.0, -12.0), 256)
    m = Q.make(t, 0.0, one_wave(0.0, 12.0, 7.0), groups=1)
    assert m.r2.max() < 5.0 * 1.0, m.r2.max()


@pytest.mark.parametrize("spec", [
    S.Spec(hs=8.0, tp=13.0, depth=0.0, toward=10.0, spread=10.0),
    S.Spec(hs=0.0, swells=(S.Swell(1.0, 16.0, 30.0),), depth=0.0),
    S.Spec(hs=1.0, tp=6.0, depth=12.0, toward=0.0, current=(-3.0, 0.0)),
    S.Spec(hs=1.0, tp=6.0, depth=0.2, toward=0.0),
    S.Spec(hs=1e-4, tp=2.0, depth=5000.0, toward=90.0),
])
@pytest.mark.parametrize("fn", [lambda X, Y: np.clip(X / 15.0 + 2.0 * np.sin(Y / 30.0), -12.0, 4.0),
                                lambda X, Y: np.where(X > -126.0, 3.0, -1.0),            # one column of sea
                                lambda X, Y: np.where(X > 125.0, 3.0, -9.0)])            # one column of land
def test_any_sea_on_any_edge_gives_whole_maps(fn, spec):
    m = Q.make(ground(fn, 256), 0.0, spec, groups=2)
    for n in ("dphi", "K", "tau", "turn", "hs", "sat", "white", "setup", "swash", "r2", "fade"):
        a = getattr(m, n)
        assert np.isfinite(a).all(), n
        assert n in ("dphi", "tau", "turn") or a.min() >= 0.0, n
    assert (m.hs <= 0.78 * np.maximum(m.depth, 0.0) + 1e-5).all()
    assert np.isfinite(m.height(*grid(m), 3.0)).all()


def test_the_level_and_the_shape_of_the_ground_do_not_matter():
    spec = one_wave(20.0, 20.0)

    def fn(X, Y):
        return np.clip(X / 20.0, -20.0, 4.0)
    a = Q.make(ground(fn, 512), 0.0, spec, groups=1)
    b = Q.make(ground(lambda X, Y: fn(X, Y) - 7.25, 512), -7.25, spec, groups=1)
    assert np.abs(a.K - b.K).max() < 1e-3 and np.abs(a.hs - b.hs).max() < 1e-3
    c = Q.make(ground(fn, 512, 2.0, 128), 0.0, spec, groups=1)                      # a strip of the same beach
    x = np.linspace(-240.0, -10.0, 100)
    for n in ("dphi", "K"):
        assert np.abs(a.read(getattr(a, n)[0], x, 0 * x) - c.read(getattr(c, n)[0], x, 0 * x)).max() < 0.02, n


# ----------------------------------------------------------------------------------------------------- the input

# Failed before the fix for these: a plain ValueError / TypeError (cannot convert float NaN to integer) instead of the ShoreError
# the note promises; ``_check`` does not look at spread, wind, height scale and the swells' spread.
@pytest.mark.parametrize("what", [dict(spread=math.nan), dict(wind_bft=math.nan), dict(height_scale=math.inf),
                                  dict(swells=(S.Swell(1.0, 10.0, 0.0, math.nan),)), "level", "groups", "step"])
def test_numbers_that_are_none_are_refused_in_words(what):
    t = ground(lambda X, Y: np.clip(X / 15.0, -12.0, 4.0), 200)
    spec, level, more = one_wave(), 0.0, {}
    if isinstance(what, dict):
        spec = dataclasses.replace(spec, **what)
    elif what == "level":
        level = None
    else:
        more = {what: math.nan}
    with pytest.raises(T.TerrainError):
        Q.make(t, level, spec, **more)
