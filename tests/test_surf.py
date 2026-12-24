"""Task 0842b: core/surf.py – the surf as it is drawn, from the maps of ``core/shore.py`` (no Blender)."""
from __future__ import annotations

import math

import numpy as np
import pytest

from fresing_render.core import sea_types as ST
from fresing_render.core import shore as Q
from fresing_render.core import surf as U
from fresing_render.core import terrain as T


@pytest.fixture(scope="module")
def beach():
    """A straight beach 1 : 25 whose waterline is at x = 0, land to the east, a North Sea on it."""
    t = T.Terrain.new(256, 128, step=1.0)
    ny, nx = t.shape
    X, _Y = np.meshgrid(t.origin[0] + np.arange(nx) * t.step, t.origin[1] + np.arange(ny) * t.step)
    t.base[:] = np.clip(X / 25.0, -8.0, 4.0)
    t.refresh_all()
    from fresing_render.core import sea as S
    hs, tp, gamma = S.wind_sea(5.0)
    m = Q.make(t, 0.0, S.Spec(hs=hs, tp=tp, gamma=gamma, wind_bft=5.0, toward=0.0))
    return m, U.pack(m)


def line(at, t, x=None, y=0.0):
    x = np.arange(-120.0, 40.0, 0.25) if x is None else x
    bed = np.clip(x / 25.0, -8.0, 4.0)
    return x, bed, U.drawn(U.Arrays(at), at, x, np.full_like(x, y), t, bed)


def test_the_tiles_hold_the_maps(beach):
    m, at = beach
    assert at.tiles.shape == (len(m.groups) + 3, *m.fade.shape, 4) and at.tiles.dtype == np.float32
    assert np.isfinite(at.tiles).all()
    n = sum(len(rows) for _g, rows in at.long) + len(at.short)
    assert n == int((m.rows.amp > 0).sum())
    way = at.tiles[at.groups + 1]
    sea = (m.depth > 1.0) & (m.fade > 0.99)
    assert np.median(way[..., 0][sea]) > 0.9, "the main waves go towards the beach"


def test_no_wave_is_higher_than_the_depth_allows(beach):
    _m, at = beach
    for t in np.linspace(0, 30, 16):
        _x, _bed, d = line(at, t)
        surf = (d["on"] == 0.0) & (d["deep"] > 0.3)
        h = d["deep"][surf]
        assert (2.0 * d["A"][surf] <= U.GAMMA * np.maximum(h, 0.3) * 2.2).all()
        assert (d["deep"] >= -0.4 - 1e-6).all() and np.isfinite(d["z"]).all()


def test_waves_break_on_the_beach_and_not_out_at_sea(beach):
    _m, at = beach
    near = far = 0.0
    for t in np.linspace(0, 40, 21):
        x, _bed, d = line(at, t)
        near = max(near, d["roller"][(x > -45) & (x < -5)].max())
        far = max(far, d["roller"][x < -110].max())
        assert (d["trail"] <= 1.0).all() and (d["trail"] >= 0.0).all()
    assert near > 0.8 and far < 0.05


def test_the_white_water_rolls_in(beach):
    """A breaker's front moves up the beach, about as fast as a wave in that depth does."""
    _m, at = beach
    x = np.arange(-60.0, -8.0, 0.1)
    best = None
    for t in np.arange(0.0, 40.0, 0.5):
        r0 = line(at, t, x)[2]["roller"]
        if r0.max() > 0.9 and -45.0 < x[r0.argmax()] < -25.0:
            r1 = line(at, t + 0.5, x)[2]["roller"]
            lags = np.arange(0, 60)
            c = [float((r0[: len(x) - k] * r1[k:]).sum()) for k in lags]
            best = lags[int(np.argmax(c))] * 0.1 / 0.5
            break
    depth = 35.0 / 25.0
    assert best is not None and 0.5 * math.sqrt(9.81 * depth) < best < 2.2 * math.sqrt(9.81 * depth)


def test_a_breakers_front_is_steeper_than_its_back(beach):
    _m, at = beach
    fronts, backs = [], []
    for t in np.linspace(0, 40, 41):
        x, _bed, d = line(at, t)
        k = (d["brk"] > 0.8) & (x < -6) & (d["on"] == 0.0)
        s = np.gradient(d["z"], x)
        if k.any():
            fronts.append(-s[k].min())
            backs.append(s[k].max())
    assert len(fronts) > 5 and np.median(fronts) > 2.0 * np.median(backs)


def test_the_edge_of_the_water_goes_up_and_down(beach):
    _m, at = beach
    edge = []
    for t in np.linspace(0, 30, 61):
        x, _bed, d = line(at, t, np.arange(-20.0, 40.0, 0.1))
        edge.append(x[d["deep"] > 0.0].max())
    assert max(edge) - min(edge) > 1.0 and max(edge) < 40.0


def test_foam_gathers_at_the_waters_edge_only():
    """No line of foam in the middle of the wet sheet: neither where a trough makes it as thin as at its edge, nor at the front
    of a ripple of a few cm that runs over it. (A coast that bends: there the ripples show.)"""
    t = T.Terrain.new(128, 128, step=1.0)
    ny, nx = t.shape
    X, Y = np.meshgrid(t.origin[0] + np.arange(nx) * t.step, t.origin[1] + np.arange(ny) * t.step)

    def coast(x, y):
        return np.clip((x + 6.0 * np.sin(y / 25.0)) / 16.0, -5.0, 3.0)
    t.base[:] = coast(X, Y)
    t.refresh_all()
    at = U.pack(Q.make(t, 0.0, ST.type_spec("NORTH_SEA")))
    x, y = (a.ravel() for a in np.meshgrid(np.arange(-20.0, 25.0, 0.1), np.arange(-50.0, 50.0, 2.0)))
    bed = coast(x, y)
    low = seen = 0
    for when in np.linspace(0, 12, 25):
        d = U.drawn(U.Arrays(at), at, x, y, when, bed)
        wet = d["deep"] > 0.0
        assert d["edge"][wet & (d["level"] - bed > 0.12)].max(initial=0.0) == 0.0
        ripple = wet & (d["on"] == 1.0) & (2.0 * d["A"] < 0.10) & (d["brk"] > 0.9)
        assert d["roller"][ripple].max(initial=0.0) == 0.0
        low += int(ripple.sum())
        seen += int((wet & (d["deep"] < 0.035) & (d["edge"] > 0.5)).sum())
    assert low > 50 and seen > 50, (low, seen)


def test_deep_water_is_the_maps_own_sum(beach):
    """Where the waves do not feel the bottom much, the drawn long waves are ``Maps.height``'s but for their sharper crests."""
    m, at = beach
    x = np.linspace(-125.0, -118.0, 40)
    d = line(at, 3.0, x)[2]
    rows = {r: g for g, rr in at.long for r in range(len(rr))}
    assert rows and np.abs(d["z"]).max() < 3.0
    E, _C = U.Arrays(at).rows(x, 0.0 * x, 3.0, {g: U.Arrays(at).tile(g, x, 0.0 * x) for g, _r in at.long})
    assert np.corrcoef(d["z"], E)[0, 1] > 0.9


@pytest.mark.parametrize("kind", ["NORTH_SEA", "ATLANTIC", "LAKE"])
def test_every_kind_of_sea_packs(kind):
    t = T.Terrain.new(128, 64, step=2.0)
    ny, nx = t.shape
    X, _Y = np.meshgrid(t.origin[0] + np.arange(nx) * t.step, t.origin[1] + np.arange(ny) * t.step)
    t.base[:] = np.clip(X / 15.0, -5.0, 3.0)
    t.refresh_all()
    at = U.pack(Q.make(t, 0.0, ST.type_spec(kind)))
    d = U.drawn(U.Arrays(at), at, X.ravel(), 0 * X.ravel(), 2.0, np.asarray(t.h, float).ravel())
    assert all(np.isfinite(np.asarray(a)).all() for a in d.values())
