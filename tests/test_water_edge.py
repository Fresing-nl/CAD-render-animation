"""The water's edge (task 0864a): the numbers of the wet band and the foam (``core/water_edge.py``), and the same as the
nodes of ``blender/water_edge.py`` work them out."""

SECS = 10      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

from fresing_render.core import sea as C
from fresing_render.core import water_edge as W


def _sea(bft=5.0):
    hs, tp, _g = C.wind_sea(bft)
    d = C.drawn(C.Spec(hs=hs, tp=tp, chop=0.5, wind_bft=bft))
    return d, W.rows_for(d.rows), hs


ROWS = _sea()[1]


def test_the_band_follows_the_drawn_water():
    d, rows, hs = _sea()
    rng = np.random.default_rng(3)
    x, y, t = rng.uniform(-200, 200, 4000), rng.uniform(-200, 200, 4000), rng.uniform(0, 300, 4000)
    geo = C.as_drawn(C.geometry_rows(d.rows), d.lam).height(x, y, t)
    assert np.std(W.swing(x, y, t, rows)[0] - geo) < 0.05 * hs
    assert np.std(W.swing(x, y, t, rows[:W.ROWS])[0] - geo) < 0.11 * hs           # what the shader sums


def test_since_is_the_time_since_the_water_was_there():
    """Against the water itself, looked at every 0.05 s."""
    om = W.mean_omega(ROWS)
    t = np.arange(0.0, 400.0, 0.05)
    S, _c = W.swing(3.0, 4.0, t, ROWS)
    z = 0.35 * W.reach(ROWS)
    last = np.maximum.accumulate(np.where(S >= z, t, -np.inf))
    true, now = t - last, t[::37]
    s, c = W.swing(3.0, 4.0, now, ROWS)
    E = np.sqrt(s * s + c * c)
    got = W.since(z, s, c, om)
    ok = (E > 1.25 * z) & np.isfinite(true[::37])
    assert ok.sum() > 60
    assert np.median(np.abs(got - true[::37])[ok]) < 0.6 and np.all(got[ok & (s >= z)] == 0.0)


def test_the_highest_crest_of_a_minute():
    t = np.arange(0.0, 60.0, 0.1)
    rng = np.random.default_rng(1)
    tops = [W.swing(*p, t + p[0], ROWS)[0].max() for p in rng.uniform(-300, 300, (80, 2))]
    assert abs(np.mean(tops) / W.reach(ROWS) - 1.0) < 0.12


def test_it_dries_and_does_not_blink():
    """The shine dies away slower than the waves come: from one picture to the next it changes little; the dark band stays."""
    t = np.arange(0.0, 120.0, 0.04)
    s, c = W.swing(0.0, 0.0, t, ROWS)
    top = W.reach(ROWS)
    for part in (0.2, 0.5):
        film, damp = W.band(np.full(len(t), part * top), s, c, W.mean_omega(ROWS), top)
        fall = np.diff(film)                                  # it goes slowly (it comes as fast as the water)
        assert fall.min() > -0.2, part                        # (0.77 before the soft edge over the water)
        assert damp.min() > 0.95
    film, damp = W.band(np.full(len(t), 1.6 * top), s, c, W.mean_omega(ROWS), top)
    assert film.max() < 0.35 and np.median(damp) < 0.05       # nothing far above the crests


def test_walls_ships_and_piles():
    assert W.wall_factor(200.0, ROWS) == pytest.approx(1.9) and W.wall_factor(1.0, ROWS) < 1.02
    assert W.wall_factor(200.0, ROWS, ship=True) < 1.4
    assert W.ship_factor(200.0, ROWS) > 0.85 > W.ship_factor(8.0, ROWS) >= 0.35
    assert W.makes_foam(-9.0, 3.0, 120.0, 2.0)                # a quay wall
    assert W.makes_foam(-25.0, 14.0, 7.0, 2.0)                # a monopile
    assert not W.makes_foam(-25.0, 14.0, 0.8, 2.0)            # a slim pile (0578)
    assert not W.makes_foam(0.0, 5.0, 4.0, 2.0)               # a machine on the water's plane
    assert not W.makes_foam(-0.1, 5.0, 4.0, 2.0)
    assert not W.makes_foam(-9.0, -3.0, 40.0, 2.0)            # it lies under water
    assert W.strength(2.0) < 0.15 < 0.5 < W.strength(5.0) < W.strength(8.0) == 1.0


def _up(low):
    """A plate moved up and down, its height ``low``."""
    rows = np.zeros((len(low), 4))
    rows[:, 2], rows[:, 3] = 1.0, low
    return rows, [(x, y, z) for x in (0.0, 2.0) for y in (0.0, 1.0) for z in (0.0, 0.5)]


def test_lifts():
    rate = 25.0
    low = np.concatenate([np.full(25, 2.0), np.linspace(2.0, -1.0, 50), np.full(25, -1.0), np.linspace(-1.0, 2.0, 25),
                          np.full(1600, 2.0)])
    P = W.lifts(*_up(low), rate, 0.5)
    assert P.shape == (len(low), 2, 4) and np.abs(P[:, :, :3]).max() == 0.0
    L = P[:, :, 3]
    assert L[:75].max() == 0.0                                 # going down it is wet by the water alone
    up = 125
    assert L[up, 0] == pytest.approx(3.0, abs=0.13) and 2.4 < L[up, 1] < 3.0
    assert np.all(np.diff(L[up:, 1]) <= 1e-9) and L[up + 500, 1] < 0.3
    assert np.abs(np.diff(L, axis=0)).max() < 0.15             # nothing jumps
    assert L[-1].max() == 0.0                                  # dry again after a minute
    assert W.lifts(*_up(low + 5.0), rate, 0.5).max() == 0.0    # never in the water


def test_a_boom_is_wet_at_the_end_that_was_in_the_water():
    """10 m long, its hinge 4 m up: the tip dips to -1.3 m, then swings up over the hinge."""
    a = np.radians(np.concatenate([np.linspace(0.0, -32.0, 50), np.linspace(-32.0, 35.0, 75)]))
    rows = np.stack([np.sin(a), 0 * a, np.cos(a), np.full(len(a), 4.0)], 1)
    L = W.lifts(rows, [(x, 0.0, 0.0) for x in (0.0, 10.0)], 25.0, 0.5)
    tip, hinge = (L[-1] @ np.array((x, 0.0, 0.0, 1.0)) for x in (10.0, 1.0))
    z = rows[-1] @ np.array((10.0, 0.0, 0.0, 1.0))
    assert z - tip[0] < -0.9 and z - tip[1] < 0.35 * z         # back where it was: under water; the shine dies away
    assert 3.4 < rows[-1] @ np.array((1.0, 0.0, 0.0, 1.0)) - hinge[0]


def test_a_rolling_part_does_not_flicker():
    f = np.arange(1500)
    a = 0.3 * np.sin(f / 90)
    rows = np.stack([np.sin(a), 0 * a, np.cos(a), 1.5 * np.sin(f / 60)], 1)
    L = W.lifts(rows, [(x, y, z) for x in (0.0, 3.0) for y in (0.0, 1.0) for z in (0.0, 2.0)], 25.0, 0.8)
    assert L[..., 3].max() > 1.0 and np.abs(np.diff(L[..., 3], axis=0)).max() < 0.06


def test_slab():
    """A box: its sides cut to the slab, no top and bottom; the area is right."""
    from itertools import product
    P = np.array(list(product((0.0, 2.0), (0.0, 3.0), (-5.0, 5.0))))
    quads = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
    T = [t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))]
    pts, tr = W.slab(P, T, -1.0, 1.0)
    a = pts[tr]
    area = 0.5 * np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1).sum()
    assert area == pytest.approx(2.0 * 10.0) and pts[:, 2].min() == -1.0 and pts[:, 2].max() == 1.0
    assert W.section_width(pts) == pytest.approx(math.hypot(2, 3), rel=0.02)
    assert len(W.slab(P + [0, 0, 20], T, -1.0, 1.0)[1]) == 0


# ---- the nodes are the formula ------------------------------------------------------------------------------------

pytest.importorskip("bpy")
from num_nodes import Num, _Node  # noqa: E402


class _N(Num):
    def __init__(self, props):
        super().__init__({})
        self.p = props

    def new(self, kind, **props):
        assert kind == "ShaderNodeAttribute" and props["attribute_type"] == "OBJECT", kind
        v = [np.asarray(q, float) for q in self.p.get(props["attribute_name"], (0.0,) * 4)] + [np.asarray(0.0)] * 2
        return _Node({"Vector": tuple(v[:3]), "Color": tuple(v[:3]), "Alpha": v[3]})

    def math(self, op, a, b=None, c=None):
        if op == "ARCSINE":
            return np.arcsin(a)
        if op == "ARCTAN2":
            return np.arctan2(a, b)
        if op == "FLOORED_MODULO":
            return np.mod(a, b)
        return super().math(op, a, b, c)

    def vec(self, op, a, b=None, c=None, scale=None):
        def each(f, *q):
            return tuple(f(*(np.asarray(w[i], float) for w in q)) for i in range(3))
        if op == "MULTIPLY_ADD":
            return each(lambda p, q, r: p * q + r, a, b, c)
        if op == "MULTIPLY":
            return each(lambda p, q: p * q, a, b)
        if op == "SINE":
            return each(np.sin, a)
        if op == "COSINE":
            return each(np.cos, a)
        if op == "DOT_PRODUCT":
            return sum(np.asarray(a[i], float) * np.asarray(b[i], float) for i in range(3))
        return super().vec(op, a, b, c, scale)


@pytest.mark.parametrize("k, lift", [(1.0, (0.0, 0.0)), (1.9, (0.0, 0.0)), (1.0, (1.5, 0.8))])
def test_the_nodes_are_the_formula(k, lift):
    from fresing_render.blender import water_edge as E
    rng = np.random.default_rng(7)
    n, top = 20000, W.reach(ROWS)
    x, y, z = rng.uniform(-30, 30, n), rng.uniform(-30, 30, n), rng.uniform(-top, 3 * top, n)
    for t in (0.0, 33.3):
        b = _N({E.ON: (1.0, k, 1.0), E.HIGH: (0.0, 0.0, 0.0, lift[0]), E.LIFT: (0.0, 0.0, 0.0, lift[1])})
        got = E.numbers(b, (x, y, z), (x, y, z), 0.0 * x, ROWS, t, 40.0, 0.0 * x, top, noise=False)
        S, C_ = W.swing(x, y, t, ROWS)
        film, damp = W.band(z, S, C_, W.mean_omega(ROWS), top, k, lift)
        above = z > S * k + 1e-6
        for name, want in (("film", film), ("damp", damp)):
            d = np.abs(got[name] - want)[above]
            assert np.quantile(d, 0.999) < 2e-3, (name, t)
        assert np.all(got["film"][z < S * k] == 1.0)
        assert np.all(got["here"][(damp > 0.01) & (z > -top)] == 1.0)              # nothing of the band is cut off


def test_a_ship_takes_her_band_along():
    """The hull 1.2 m up on a swell, the water with it: the band lies where it lay on the hull."""
    from fresing_render.blender import water_edge as E
    n, top = 4000, W.reach(ROWS)
    rng = np.random.default_rng(2)
    x, y, own = rng.uniform(-3, 3, n), rng.uniform(-3, 3, n), rng.uniform(1.0, 6.0, n)      # own = height on the hull
    p = {E.ON: (2.0, 1.0, 0.0), E.ROW: (0.0, 0.0, 1.0, -3.0)}                               # 3 m of draught, C left out
    a = E.numbers(_N(p), (x, y, own - 3.0 + 1.2), (x, y, own), 0 * x, ROWS, 5.0, 40.0, 0 * x, top, noise=False)
    assert np.allclose(a["z"], own - 3.0)
    S, _c = W.swing(x, y, 5.0, ROWS)
    assert np.all(a["film"][(own - 3.0 + 1.2) < S] == 1.0) and np.all(a["film"][own - 3.0 > np.abs(S - 1.2) + 0.5] == 0.0)
