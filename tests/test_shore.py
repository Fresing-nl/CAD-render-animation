"""Task 0842a: core/shore.py – the sea's waves on the terrain's own coast. The numbers are compared with closed forms
(a straight beach, a half-plane, the solitary limits) worked out here, not with the module's own functions."""

from __future__ import annotations

import math
import time

import numpy as np
import pytest

import steady
from fresing_render.core import sea as S
from fresing_render.core import sea_types as ST
from fresing_render.core import shore as Q
from fresing_render.core import terrain as T
from fresing_render.core import water as W

G = 9.81


def terrain(fn, size=512, step=2.0, depth=None):
    t = T.Terrain.new(size, depth or size, step=step)
    ny, nx = t.shape
    X, Y = np.meshgrid(t.origin[0] + np.arange(nx) * step, t.origin[1] + np.arange(ny) * step)
    t.base[:] = fn(X, Y)
    t.refresh_all()
    return t


def beach(slope=1 / 30.0, at=100.0, deep=30.0, high=4.0):
    return lambda X, Y: np.clip((X - at) * slope, -deep, high)


def coast(X, Y):
    """A headland at y = 230, a bay at y = -150, an island off it."""
    line = 150 - 170 * np.exp(-((Y - 230) / 90) ** 2) + 130 * np.exp(-((Y + 150) / 170) ** 2)
    d = X - line
    h = np.where(d < 0, d / 28.0 - 8.0 * (1 - np.exp(np.minimum(d, 0) / 250.0)), d / 14.0)
    return np.clip(h, -40, 25)


def grid(m):
    ny, nx = m.fade.shape
    return np.meshgrid(m.x0 + np.arange(nx) * m.step, m.y0 + np.arange(ny) * m.step)


def newton_k(omega, h):
    k = omega * omega / G / np.sqrt(np.tanh(omega * omega * h / G))
    for _ in range(12):
        f = G * k * np.tanh(k * h) - omega * omega
        k = k - f / (G * np.tanh(k * h) + G * k * h / np.cosh(np.minimum(k * h, 300)) ** 2)
    return k


def closed_form(omega, angle, X, depth_at, x_from, x_to, deep):
    """Snell's law along a straight coast: (phase of a wave past its plane at x_from, K) at the points ``X``."""
    xs = np.arange(x_from, x_to, 0.1)
    h = np.maximum(depth_at(xs), 0.02)
    k = newton_k(omega, h)
    k0 = float(newton_k(omega, np.array([deep]))[0])
    ky = k0 * math.sin(angle)
    kx = np.sqrt(np.maximum(k * k - ky * ky, 1e-12))
    P = np.concatenate([[0.0], np.cumsum((kx[1:] + kx[:-1]) / 2 * 0.1)]) - k0 * math.cos(angle) * (xs - xs[0])

    def cg(k, h):
        return omega / k / 2 * (1 + 2 * k * h / np.sinh(np.minimum(2 * k * h, 700)))
    K = np.sqrt(float(cg(np.array([k0]), deep)[0]) * math.cos(angle) / (cg(k, h) * kx / k))
    return np.interp(X, xs, P), np.interp(X, xs, K)


@pytest.fixture(scope="module")
def straight():
    """A straight 1 : 30 beach with the sea 20 m deep; 15 groups of waves from -70 to 70 degrees."""
    t = terrain(beach(deep=20.0), 1200)
    out = []
    for toward, tp in ((0.0, 8.0), (30.0, 11.0), (-45.0, 7.0)):
        out.append(Q.make(t, 0.0, S.Spec(hs=1.0, tp=tp, depth=20.0, toward=toward, spread=40.0), groups=5, step=5.0))
    return out


def test_a_straight_beach_is_the_closed_form(straight):
    n = 0
    for m in straight:
        X, Y = grid(m)
        M = (m.depth > 0.5) & (np.abs(Y) < 300) & (X > -590) & (X < 590)
        for i, g in enumerate(m.groups):
            if abs(g.angle) > math.radians(60):
                continue
            P, K = closed_form(g.wave, g.angle, X, lambda x: np.clip((100 - x) / 30.0, 0, 20), -900.0, 100.0, 20.0)
            d, e = np.abs(m.dphi[i] - P)[M], np.abs(m.K[i] / K - 1.0)[M]
            assert d.max() < 0.02, (g.wave, math.degrees(g.angle), d.max())
            assert np.percentile(e, 99) < 0.003 and e.max() < 0.008, (g.wave, math.degrees(g.angle), e.max())
            n += 1
    assert n >= 10


def test_the_current_is_taken_out_of_a_rows_period():
    t = terrain(beach(1 / 20.0, 50.0, 12.0), 512, 2.0)
    m = Q.make(t, 0.0, S.Spec(hs=1.0, tp=8.0, depth=12.0, toward=0.0, spread=60.0, current=(1.5, 0.0)), groups=3)
    k = m.rows.k
    assert np.allclose(m.rows.wave ** 2, G * k * np.tanh(k * 12.0), rtol=1e-3)
    assert (np.abs(m.rows.omega / m.rows.wave - 1.0)[m.rows.amp > 0] > 0.05).all()       # the rows do hold it
    g = m.groups[0]
    X, Y = grid(m)
    M = (m.depth > 0.5) & (np.abs(Y) < 100) & (np.abs(X) < 250)
    P, K = closed_form(g.wave, g.angle, X, lambda x: np.clip((50 - x) / 20.0, 0, 12), -600.0, 50.0, 12.0)
    assert np.abs(m.dphi[0] - P)[M].max() < 0.02


@pytest.mark.parametrize("deg", [80.0, 90.0, -90.0, 100.0, 135.0, 180.0])
def test_waves_along_the_shore_and_from_the_land(deg):
    """0597's checker: an empty map along the shore and from the land, and exactly 90 degrees stopped it."""
    t = terrain(beach(), 600, 2.0)
    rows = S.Spec(hs=1.0, tp=6.0, depth=30.0, toward=deg, spread=150.0)
    m = Q.make(t, 0.0, rows, groups=1)
    M = (m.depth > 0.3) & (m.fade > 0.99)
    for a in (m.dphi, m.K, m.tau, m.turn, m.hs, m.white, m.r2):
        assert np.isfinite(a).all()
    assert (m.K[0][M] > 1e-4).mean() > 0.97
    if abs(deg) <= 100:
        assert m.lit[0][M].mean() > 0.9 and np.median(m.K[0][M]) > 0.1
    else:                                          # off the land: small by the beach, larger further out
        near, far = M & (m.depth < 2), M & (m.depth > 8)
        assert 0 < m.hs[near].mean() < m.hs[far].mean() < 1.0


def _exact_half_plane(x, y, k):
    """|Sommerfeld| behind a thin wall on x = 0, y < 0, waves along +x: the integral itself, by the trapezium rule."""
    r = np.hypot(x, y)
    nu = -np.sign(y) * np.sqrt(np.maximum(2 * k * (r - x), 0) / math.pi)
    u = np.linspace(0.0, 1.0, 40001)
    w = u * nu
    half = np.trapezoid(np.exp(-0.5j * math.pi * w * w), u) * nu
    return abs((1 + 1j) / 2 * ((1 - 1j) / 2 - half))


def test_the_knife_edge_is_the_fresnel_integral():
    for nu in (0.0, 0.2, 0.7, 1.5, 3.0, 8.0):
        u = np.linspace(0.0, nu, 200001) if nu else np.zeros(2)
        half = np.trapezoid(np.exp(-0.5j * math.pi * u * u), u)
        exact = abs((1 + 1j) / 2 * ((1 - 1j) / 2 - half))
        assert abs(float(Q.knife_edge(nu)) - exact) < 0.004, nu
    assert float(Q.knife_edge(0.0)) == pytest.approx(0.5)
    n = np.linspace(-6, 6, 500)
    assert (np.diff(Q.knife_edge(n)) < 1e-9).all()


@pytest.fixture(scope="module")
def wall():
    """A breakwater in water 10 m deep from y = -150 to 150, waves along +x."""
    t = terrain(lambda X, Y: np.where((np.abs(X + 100) < 4) & (np.abs(Y) < 150), 3.0, -10.0), 600)
    return Q.make(t, 0.0, S.Spec(hs=1.0, tp=6.0, depth=10.0, toward=0.0, spread=150.0), groups=1, step=2.0)


def test_waves_go_round_a_breakwater(wall):
    m = wall
    g = m.groups[0]
    assert abs(g.angle) < 0.05

    def K(x, y):
        return float(m.read(m.K[0], x, y))
    assert K(-200, 0) == pytest.approx(1.0, abs=0.02)                    # in front of it nothing changes
    assert K(100, 280) > 0.8
    for x in (0.0, 100.0, 250.0):                                         # half on the line behind its ends
        for y in (150.0, -150.0):
            assert K(x, y + math.tan(g.angle) * (x + 96)) == pytest.approx(0.5, abs=0.08), (x, y)
    k = g.k
    for x, y in ((0, 100), (50, 60), (150, 110), (250, 50)):             # in the shadow both ends' shares add
        want = _exact_half_plane(x + 96, y - 150, k) + _exact_half_plane(x + 96, -y - 150, k)
        assert K(x, y) == pytest.approx(want, abs=0.07), (x, y, want)
    assert 0.02 < K(-85, 0) < 0.2
    M = (m.depth > 1) & (m.fade > 0.99)
    assert (m.K[0][M] > 0.01).mean() > 0.995


def test_a_thin_wall_and_an_island():
    """A wall of one ground cell still stops waves; behind a round island there are some."""
    spec = S.Spec(hs=1.0, tp=6.0, depth=10.0, toward=0.0, spread=150.0)
    t = terrain(lambda X, Y: np.where((np.abs(X) < 0.5) & (np.abs(Y) < 100), 3.0, -10.0), 400, 0.5)
    m = Q.make(t, 0.0, spec, groups=1)
    assert float(m.read(m.K[0], 30.0, 0.0)) < 0.35
    t = terrain(lambda X, Y: np.maximum(-10.0, 4 - np.hypot(X, Y) / 12.0), 600)
    m = Q.make(t, 0.0, spec, groups=1)
    back = float(m.read(m.K[0], 150.0, 0.0))
    assert 0.1 < back < 0.8
    assert float(m.read(m.K[0], 280.0, 270.0)) > 0.85


def test_all_four_ways_round_give_the_same():
    """The sea to the west, north, east and south of the same coast."""
    base = None
    n = 257
    t0 = terrain(coast, 512, 2.0)
    for turn in range(4):
        t = T.Terrain.new(512, 512, step=2.0)
        t.base[:] = np.rot90(t0.h, -turn)          # rows run south to north: this turns the ground anticlockwise
        t.refresh_all()
        assert t.shape == (n, n)
        m = Q.make(t, 0.0, S.Spec(hs=1.5, tp=7.0, depth=30.0, toward=15.0 + 90.0 * turn, spread=30.0), groups=2)
        hs = np.rot90(m.hs, turn)
        wet = np.rot90(m.depth, turn) > 1.0
        if base is None:
            base = hs, wet
        else:
            d = np.abs(hs - base[0])[wet & base[1]]             # (a point on the seam of two wave trains may flip)
            assert (d > 0.05).sum() <= 5 and d.mean() < 0.001


@pytest.fixture(scope="module")
def north_sea():
    t = terrain(coast, 1000, 2.0)
    spec = ST.type_spec("NORTH_SEA")
    return t, spec, Q.make(t, 0.0, spec)


def test_a_bay_is_softer_than_a_headland(north_sea):
    _t, _s, m = north_sea
    X, Y = grid(m)
    surf = (m.depth > 1.5) & (m.depth < 4.0) & (np.abs(X) < 495)
    head = surf & (np.abs(Y - 230) < 30)
    bay = surf & (np.abs(Y + 150) < 60)
    assert head.sum() > 20 and bay.sum() > 20
    assert m.hs[head].mean() > 1.15 * m.hs[bay].mean()
    up = m.near & (m.r2 > 0)
    assert m.r2[up & (np.abs(Y - 230) < 30)].mean() > 1.05 * m.r2[up & (np.abs(Y + 150) < 60)].mean()


def test_the_open_sea_goes_on_without_a_step(north_sea):
    _t, spec, m = north_sea
    ny, nx = m.fade.shape
    edge = np.concatenate([m.fade[0], m.fade[-1], m.fade[:, 0], m.fade[:, -1]])
    assert (edge == 0).all() and m.fade.max() == 1.0
    y = np.linspace(-490, 490, 60)
    for x in (m.x0 - 0.001, m.x0 + 0.001, m.x0 - 40.0):
        sea = np.array([S.height(np.array([x]), np.array([v]), 5.0, S.drawn(spec).rows)[0] for v in y])
        assert np.abs(m.height(np.full(60, x), y, 5.0) - sea).max() < 0.01
    # and nowhere on the way in a jump: the steepest step of the water is the open sea's own size
    x = np.arange(m.x0 - 30, -300.0, 0.5)
    z = m.height(x, np.full(len(x), -400.0), 5.0)
    far = m.height(x - 2000.0, np.full(len(x), -400.0), 5.0)
    assert np.abs(np.diff(z)).max() < 1.6 * np.abs(np.diff(far)).max()


def test_breaking(north_sea):
    _t, _s, m = north_sea
    wet = m.depth > 0.05
    assert (m.hs[wet] <= 0.78 * m.depth[wet] + 1e-4).all()
    assert m.white.min() >= 0 and m.white.max() <= 1
    M = m.fade > 0.99
    assert m.white[M & (m.depth > 8)].max() < 0.02
    assert m.white[M & wet & (m.depth < 1.0)].mean() > 0.6


def test_behind_a_bar_the_waves_go_on_smaller():
    def ground(X, Y):
        return np.clip((X - 200) / 50.0 + 4.0 * np.exp(-((X + 50) / 25.0) ** 2), -20, 4)
    t = terrain(ground, 512)
    m = Q.make(t, 0.0, S.Spec(hs=2.0, tp=8.0, depth=20.0, toward=0.0, spread=80.0), groups=3)
    hs = [float(m.read(m.hs, x, 0.0)) for x in (-200.0, -45.0, 60.0)]
    white = [float(m.read(m.white, x, 0.0)) for x in (-200.0, -45.0, 60.0, 185.0)]
    assert hs[0] > 1.5 and hs[1] < 1.3 and hs[2] < 0.75 * hs[0]
    assert white[0] < 0.05 and white[1] > 0.5 and white[2] < 0.25 and white[3] > 0.6


def test_run_up_is_stockdons():
    t = terrain(beach(1 / 20.0, 100.0, 25.0), 512)
    spec = S.Spec(hs=1.0, tp=8.0, depth=25.0, toward=0.0, spread=150.0)
    sh = W.shore(t, 0.0, spec)
    m = Q.make(t, 0.0, spec, shore=sh, groups=2)
    X, Y = grid(m)
    at = m.near & (np.abs(Y) < 100) & (np.abs(X - 100) < 6)
    L0 = G * sh.tp ** 2 / (2 * math.pi)
    want = 1.1 * (0.35 / 20 * math.sqrt(L0) + 0.5 * math.sqrt(L0 * (0.563 / 400 + 0.004)))
    assert m.r2[at].mean() == pytest.approx(want, rel=0.06)
    lo, hi = Q.swash_level(m.setup[at], m.swash[at], -math.pi / 2, 1.0, 0.0), Q.swash_level(m.setup[at], m.swash[at], math.pi / 2, 1.0, 0.0)
    assert np.allclose(hi - lo, m.swash[at])


def test_same_input_same_maps_and_the_file(north_sea, tmp_path):
    t, spec, m = north_sea
    again = Q.make(t, 0.0, spec)
    for n in Q.Maps._ARRAYS:
        assert np.array_equal(getattr(m, n), getattr(again, n)), n
    assert m.key == again.key == Q.key(t, 0.0, spec) and len(m.key) == 16
    p = str(tmp_path / "shore.npz")
    m.save(p)
    back = Q.Maps.load(p)
    assert back.key == m.key and back.groups[3].rows == m.groups[3].rows
    x, y = np.array([0.0, -200.0]), np.array([10.0, -90.0])
    assert np.array_equal(back.height(x, y, 2.5), m.height(x, y, 2.5))
    assert Q.make(t, 0.0, spec, old=back) is back
    data = open(p, "rb").read()
    open(p, "wb").write(data[: len(data) // 2])
    assert Q.Maps.load(p) is None and Q.Maps.load(str(tmp_path / "none.npz")) is None


def test_a_hill_inland_changes_nothing_a_dug_place_only_what_it_must():
    spec = S.Spec(hs=1.0, tp=4.5, depth=30.0, toward=30.0, spread=25.0)
    t = terrain(coast, 800, 2.0)
    m = Q.make(t, 0.0, spec, groups=6)
    t.dab("raise", 380.0, 300.0, 15.0, 5.0)
    assert Q.key(t, 0.0, spec, groups=6) == m.key and Q.make(t, 0.0, spec, groups=6, old=m) is m
    t.dab("lower", -380.0, -300.0, 15.0, 3.0)      # a pit so deep down that only the longer waves feel it
    part, full = Q.make(t, 0.0, spec, groups=6, old=m), Q.make(t, 0.0, spec, groups=6)
    assert part.key == full.key != m.key
    for n in ("dphi", "K", "hs", "white", "r2"):
        assert np.array_equal(getattr(part, n), getattr(full, n)), n
    assert len(full.made) == len(full.groups)
    assert 0 < len(part.made) < len(full.made)


def test_in_pieces_that_can_be_stopped():
    t = terrain(coast, 512, 2.0)
    spec = S.Spec(hs=1.0, tp=6.0, depth=30.0, toward=0.0)
    seen = []
    assert Q.make(t, 0.0, spec, groups=4, tick=lambda d, w: seen.append((d, w)) or len(seen) < 5) is None
    assert len(seen) == 5
    job = Q.steps(t, 0.0, spec, groups=4)
    done = []
    while True:
        try:
            done.append(next(job)[0])
        except StopIteration as e:
            assert isinstance(e.value, Q.Maps)
            break
    assert done == sorted(done) and 0 < done[0] and done[-1] < 1 and len(done) > 12


def test_no_coast_no_maps():
    spec = S.Spec(hs=1.0, tp=6.0, depth=30.0)
    for h in (-10.0, 5.0):
        t = terrain(lambda X, Y, h=h: np.full(X.shape, h), 256, 2.0)
        assert Q.make(t, 0.0, spec) is None and Q.key(t, 0.0, spec) == ""
    t = terrain(coast, 512, 2.0)
    assert Q.make(t, 0.0, S.Spec(hs=0.0)) is None
    with pytest.raises(Q.ShoreError):
        Q.make(t, 0.0, "a sea")


@pytest.mark.parametrize("spec", [
    S.Spec(hs=0.0, swells=(S.Swell(1.5, 14.0, 20.0),), depth=0.0),
    S.Spec(hs=0.05, tp=1.5, depth=3.0),
    S.Spec(hs=8.0, tp=12.0, depth=40.0, toward=200.0),
])
def test_other_seas(spec):
    m = Q.make(terrain(coast, 512, 2.0), 0.5, spec, groups=4)
    for a in (m.dphi, m.K, m.hs, m.sat, m.white, m.r2):
        assert np.isfinite(a).all()
    assert m.hs.max() > 0


def test_one_square_kilometre_in_time():
    """At most 12 s for 1 km2 on one core of the web machine (measured 7-8 s, 22 Dec 2026)."""
    t = terrain(coast, 1000, 1.0)
    spec = ST.type_spec("NORTH_SEA")
    mark = steady.start(clock=time.thread_time)
    m = Q.make(t, 0.0, spec)
    assert steady.since(mark) < 12.0
    assert m.step <= 4.0
