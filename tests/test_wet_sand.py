"""Task 0842c: the wet ground of a beach (``core/wet_sand.py``) – no Blender."""
from __future__ import annotations

import math

import numpy as np
import pytest

from fresing_render.core import surf as U
from fresing_render.core import terrain as T
from fresing_render.core import wet_sand as WS

OMEGA = 0.8


def atlas(setup=0.2, half=0.4, phase=0.7, n=9):
    """An atlas with nothing but the swash: one group without waves."""
    tiles = np.zeros((4, n, n, 4), np.float32)
    tiles[1, ..., 0] = 1.0                                  # (fade: well inside the maps)
    tiles[3] = setup, half, math.cos(phase), math.sin(phase)
    return U.Atlas(0.0, 0.0, 10.0, tiles, [(0, [])], [], OMEGA)


def at(b, t, **kw):
    """(damp, film, since) at the height ``b`` (half swashes) with the phase 0.7."""
    F = U.Arrays(None)
    b = np.asarray(b, float)
    one = np.ones_like(b)
    return WS.wet(F, (b, math.cos(0.7) * one, math.sin(0.7) * one, one), 0.0 * b, 0.0 * b, t, OMEGA, **kw)


def level(t):
    """The water's edge in half swashes (``core/surf.drawn`` without its noise)."""
    return math.sin(0.7) * math.cos(OMEGA * t) - math.cos(0.7) * math.sin(OMEGA * t)


def test_the_time_since_the_water_left_is_the_waters_own():
    dt = 0.01
    b = np.linspace(-0.95, 0.95, 39)
    last = np.full(b.shape, np.nan)                         # followed step by step …
    for i in range(int(20.0 / dt)):
        last[b <= level(i * dt)] = i * dt
        if i % 97 == 0 and not np.isnan(last).any():
            _damp, _film, since = at(b, i * dt)             # … and worked out from the moment alone
            assert np.abs(since - (i * dt - last)).max() < 0.05


class Gusty(U.Arrays):
    """The reference with waves that are not alike: smooth made-up noise, as quick as the picture's."""
    @staticmethod
    def noise(x, y, z, w, scale, _detail=2.0):
        p, q, r = x * scale, y * scale, np.asarray(z, float) + 5.1 * w
        return 0.45 * (np.sin(5.0 * p + 4.1 * r + 0.3) + np.sin(4.3 * q - 5.3 * r + 1.9)) * np.cos(2.7 * r + p - q)


def test_the_sand_never_shines_before_the_water_came():
    """The clip of 28 Dec 2026: the shine crept up the beach ahead of the foam (it asked for the swash of now)."""
    F = Gusty(None)
    X, B = np.meshgrid(np.linspace(0.0, 120.0, 25), np.linspace(-0.3, 1.8, 141))
    one, dt, turn = np.ones_like(X), 1.0 / 24.0, 2 * math.pi / OMEGA
    last, early, late = np.full(X.shape, -1e9), 0, 1.0
    for i in range(int(6 * turn / dt)):
        t = i * dt
        g, tongue = U.gusts(F, X, 0.0 * X, t)
        last[B <= level(t) * g + tongue] = t                       # the water itself, as ``surf.drawn`` has it
        if t < 2 * turn or i % 3:
            continue
        film = WS.wet(F, (B, math.cos(0.7) * one, math.sin(0.7) * one, one), X, 0.0 * X, t, OMEGA)[1]
        early = max(early, float(film[t - last > 1.6 * turn].max(initial=0.0)))
        fresh = (t - last < 0.3) & np.roll(t - last < 0.3, -12, 0)     # just left, and not at the very top of the wave
        fresh[-12:] = False
        late = min(late, float(film[fresh].min(initial=1.0)))
    assert early < 0.06, f"shines {early:.2f} where no water was"
    assert late > 0.6, f"only {late:.2f} right behind the water"


def test_film_right_behind_the_water_gone_before_the_next_wave():
    b = np.array([0.5])
    ts = np.arange(0.0, 2 * math.pi / OMEGA, 0.05)
    film = np.array([at(b, t)[1][0] for t in ts])
    here = np.array([level(t) >= 0.5 for t in ts])
    assert film[here].min() > 0.95 and film.min() < 0.25
    gravel = np.array([at(b, t, drain=WS.of("gravel").drain)[1][0] for t in ts])
    assert (gravel <= film + 1e-9).all() and gravel[~here].mean() < 0.4 * film[~here].mean()


def test_dark_where_the_waves_reached_and_dry_above():
    b = np.linspace(-3.0, 4.0, 141)
    for t in (0.0, 3.3, 8.1):
        damp, film, _s = at(b, t)
        assert (damp >= film).all() and np.isfinite(damp).all()
        assert (damp[b < 1.0] > 0.98).all() and (damp[b > WS.REACH + WS.DRIES] == 0.0).all()
        assert (np.diff(damp[b > 1.1]) <= 1e-9).all()
        assert (film[b > 1.05] == 0.0).all() and (film[b < WS.FULL - 0.5] >= WS.SOAKED).all()


def test_the_tops_of_stones_dry_first():
    b = np.array([0.95])
    top, low = (at(b, 1.0, tops=WS.of("gravel").tops, order=o)[0][0] for o in (1.0, 0.0))
    assert low == 1.0 and top < 0.7


def test_the_numbers_a_point_carries():
    a = atlas()
    v = WS.values(a, np.array([5.0, 15.0, 25.0]), 20.0, np.array([0.2, 0.6, 50.0]), np.array([0.0, 0.5, 2.0]))
    assert v.dtype == np.float32 and v.shape == (3, 4)
    assert np.allclose(v[:, 0], (0.0, 1.0, WS.HIGH), atol=1e-6)
    assert np.allclose(v[:, 1:3], (math.cos(0.7), math.sin(0.7)), atol=1e-6) and np.allclose(v[:, 3], (1.0, 1.5, 2.0))
    rim = atlas()
    rim.tiles[rim.groups][..., 0] = 0.25
    assert np.allclose(WS.values(rim, 5.0, 20.0, 0.2)[..., 3], 0.25), "at the maps' rim the shore goes out"
    assert not WS.values(atlas(half=0.0), 5.0, 5.0, 0.0).any(), "no swash known here: no shore"


def test_every_ground_has_its_own_way():
    assert set(WS.KINDS) == set(T.KINDS)
    for k in WS.KINDS.values():
        assert all(0.0 < c < 1.0 for c in k.dark) and k.drain > 0 and all(
            0.0 <= v <= 1.0 for v in (k.film, k.flat, k.rough, k.glint, k.pools))
    assert WS.of("something new") is WS.KINDS["sand"]
    sand, gravel, rock = (WS.of(k) for k in ("sand", "gravel", "rock"))
    assert gravel.drain < sand.drain < rock.drain and rock.pools > 0 == sand.pools


@pytest.mark.parametrize("angle", (0.0, 0.5))
def test_the_waters_edge_has_no_teeth(angle):
    """A straight beach askew on the maps' grid: the swash's phase runs on evenly along it (it stood in steps)."""
    from fresing_render.core import sea as S
    from fresing_render.core import shore as Q
    t = T.Terrain.new(128.0, 128.0, 2.0, centre=(0.0, 0.0))
    X, Y = t.grid(t.whole())
    up = (X * math.sin(angle) + Y * math.cos(angle)) / 14.0
    t.base[:] = np.clip(up, -5.0, 4.0)
    t.refresh_all()
    m = Q.make(t, 0.0, S.Spec(hs=1.0, tp=6.0, depth=20.0, toward=70.0))
    a = U.pack(m)
    s = np.arange(-35.0, 35.0, 0.5)
    high = 0.4 * 14.0                                      # along the beach, 0.4 m over the still level
    x, y = s * math.cos(angle) + high * math.sin(angle), -s * math.sin(angle) + high * math.cos(angle)
    c, sn = U.Arrays(a).tile(a.groups + 2, x, y)[2:]
    step = np.abs(np.angle(np.exp(1j * np.diff(np.arctan2(sn, c)))))
    assert step.max() < 0.25 and step.max() < 6.0 * max(np.median(step), 0.01)
