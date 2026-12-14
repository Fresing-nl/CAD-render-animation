"""Prep 0631 (prototype): core/water.py on 0627's terrain – ponds, lakes, rivers, the wet band, the sea's shore."""
import math

import numpy as np
import pytest

from fresing_render.core import sea as S
from fresing_render.core import terrain as T
from fresing_render.core import water as W


def _flat(size=80.0, step=0.5):
    return T.Terrain.new(size, size, step=step)


def test_flood_follows_a_winding_channel_and_stops_at_a_wall():
    m = np.zeros((40, 40), bool)
    m[2, 2:38] = True
    m[2:38, 37] = True
    m[37, 2:38] = True              # a U with a long path
    m[20, 10:20] = True             # not connected
    seeds = np.zeros_like(m)
    seeds[2, 2] = True
    f = W.flood(m, seeds)
    assert f[37, 2] and not f[20, 15]
    assert f.sum() == m.sum() - 10


def test_flood_equals_the_cell_by_cell_fill_on_random_masks():
    rng = np.random.default_rng(4)
    for _ in range(20):
        m = rng.random((60, 50)) < 0.6
        seeds = np.zeros_like(m)
        seeds[30, 25] = True
        ref = seeds & m
        while True:                      # 0571's shift-by-one fill
            g = ref.copy()
            g[1:] |= ref[:-1]; g[:-1] |= ref[1:]; g[:, 1:] |= ref[:, :-1]; g[:, :-1] |= ref[:, 1:]
            g &= m
            if (g == ref).all():
                break
            ref = g
        assert (W.flood(m, seeds) == ref).all()


def test_a_pond_digs_its_hollow_holds_its_water_and_goes_without_a_mark():
    t = _flat()
    before = t.h.copy()
    p = W.Pond(outline=((-8, -6), (8, -6), (9, 6), (-7, 7)), level=-0.3, depth=1.2, bank=3.0)
    t.add_stamp(p)
    assert t.height(0.0, 0.0) == pytest.approx(-1.5, abs=1e-6)          # level − depth in the middle
    w = W.sync(t)
    b = w.bodies[0]
    assert b.wet.any() and not b.warnings
    # the berm: the ground round the outline is at least level + freeboard (flat ground at 0 is already above)
    assert t.height(0.0, -6.4) >= -0.3
    V, F, A = W.surface_mesh(t, b)
    assert np.allclose(V[:, 2], -0.3) and A["fr_depth"].max() == pytest.approx(1.2, abs=1e-3)
    t.remove_stamp(p.id)
    assert (t.h == before).all()


def test_a_pond_on_low_ground_gets_a_berm_so_it_cannot_spill():
    t = _flat()
    t.dab("lower", 0.0, 0.0, 30.0, 1.0)                 # the whole place is a hollow 1 m deep
    p = W.Pond(outline=((-5, -5), (5, -5), (5, 5), (-5, 5)), level=-0.2)
    t.add_stamp(p)
    assert t.height(0.0, -6.5) >= -0.2 + W.FREEBOARD - 1e-6
    b = W.sync(t).bodies[0]
    _x, y = t.grid(b.win)
    assert not (b.wet & (np.abs(y) > 5.3)).any()       # wet only inside the outline


def test_a_lake_fills_only_its_own_hollow_and_says_so_when_it_runs_off():
    t = _flat(100.0)
    t.dab("lower", -20.0, 0.0, 12.0, 2.0)
    t.dab("lower", 25.0, 0.0, 10.0, 2.0)
    lk = W.Lake(seed=(-20.0, 0.0), level=-0.8)
    t.add_stamp(lk)
    b = W.sync(t).bodies[0]
    X, _ = t.grid(b.win)
    assert b.wet.any() and not (b.wet & (X > 0)).any()
    assert lk.keep(np.array([-20.0, 25.0]), np.array([0.0, 0.0])).tolist() == [0.0, 1.0]
    t.move_stamp(lk.id, level=0.5)                     # above the flat ground: everything floods
    b = W.sync(t).bodies[0]
    assert any("edge" in s for s in b.warnings)


def test_sync_is_cached_by_the_terrain_version():
    t = _flat()
    t.add_stamp(W.Lake(seed=(0.0, 0.0), level=-0.1))
    t.dab("lower", 0.0, 0.0, 5.0, 0.5)
    c = {}
    a = W.sync(t, c)
    assert W.sync(t, c) is a
    t.dab("lower", 0.0, 0.0, 5.0, 0.1)
    assert W.sync(t, c) is not a


def test_a_river_is_carved_never_raised_and_never_climbs():
    t = _flat(120.0)
    t.hills(amp=2.0, scale=40.0, seed=2, keep_flat=0.0)
    r = W.fit_river(t, ((-50.0, -10.0), (0.0, 5.0), (50.0, 0.0)), width=5.0, depth=0.8)
    assert all(b <= a + 1e-9 for a, b in zip(r.levels, r.levels[1:]))
    h0 = t.h.copy()
    t.add_stamp(r)
    X, Y = t.grid(t._all())
    d, *_ = W._seg_dist(X, Y, np.asarray(r.points), closed=False)
    inside = d < r.width / 2
    assert (t.h[inside] <= h0[inside] + 1e-6).all()            # the channel is carved, never raised
    b = W.sync(t).bodies[0]
    assert b.wet.sum() * t.step > 0.5 * 100 * 3      # wet along most of its ~105 m length, a few m wide
    with pytest.raises(T.TerrainError):
        t.move_stamp(r.id, levels=tuple(reversed(r.levels)) if r.levels[0] != r.levels[-1] else (0, 1, 2))
    assert 0.05 <= r.speed() <= 3.0


def test_a_river_s_speed_follows_its_fall():
    slow = W.River(points=((0, 0), (1000, 0)), levels=(0.0, -0.1), width=8, depth=1.5)
    fast = W.River(points=((0, 0), (1000, 0)), levels=(0.0, -5.0), width=8, depth=1.5)
    assert slow.speed() < fast.speed()
    # Manning by hand: A = 2/3 w d, P ~ w + 8 d^2 / 3w
    R = (2 / 3 * 8 * 1.5) / (8 + 8 * 1.5 ** 2 / 24)
    assert fast.speed() == pytest.approx(R ** (2 / 3) * math.sqrt(0.005) / W.MANNING_N, rel=1e-6)


def test_water_round_trips_in_the_terrain_store():
    t = _flat()
    t.add_stamp(W.Pond(id="pond 1"))
    t.add_stamp(W.Lake(seed=(10.0, 10.0), level=-0.2, id="lake 1"))
    t.add_stamp(W.River(points=((-30, -30), (30, -20)), levels=(-0.2, -0.4), id="river 1"))
    t2 = T.from_store(T.store_text(t))
    assert [s.to_data() for s in t2.stamps] == [s.to_data() for s in t.stamps]
    assert (t2.h == t.h).all()


def test_the_bank_height_gives_a_wet_band_beside_water_only():
    t = _flat()
    t.add_stamp(W.Pond(outline=((-5, -5), (5, -5), (5, 5), (-5, 5)), level=-0.1))
    wb = W.bank_height(t, W.sync(t))
    assert wb[t.window(0, 0, 0, 0)].item() < 0                 # under water: negative
    near = wb[t.window(6.0, 0.0, 6.0, 0.0)].item()
    assert 0.0 < near < 1.0                                      # on the berm just outside: a little above
    assert wb[t.window(30.0, 30.0, 30.0, 30.0)].item() == 99.0  # far: no band


def test_a_lake_s_waves_are_its_own_small_sea():
    t = _flat(200.0)
    t.dab("lower", 0.0, 0.0, 60.0, 2.0)
    lk = W.Lake(seed=(0.0, 0.0), level=-1.0)
    t.add_stamp(lk)
    b = W.sync(t).bodies[0]
    f = W.fetch(b, 0.0, t.step)
    assert 40.0 < f < 130.0
    spec = W.spec_of(b, lk, 4.0, 0.0, t.step)
    big = S.Spec(*S.wind_sea(4.0)[:2])
    assert spec.hs < 0.2 * big.hs and spec.colours == W.FRESH


def test_runup_matches_0646_s_north_sea_numbers():
    # 0646 (North Sea type, 1:12): R2 0.94 m, set-up 0.34 m, swash 1.04 m
    from fresing_render.core import sea_types
    spec = sea_types.type_spec("NORTH_SEA")
    r2, setup, swash = W.runup(spec.hs, spec.tp, 1 / 12)          # the wind sea's Hs, as 0646 read it
    assert (r2, setup, swash) == pytest.approx((0.94, 0.34, 1.04), abs=0.03)


def test_the_shore_finds_the_open_sea_and_a_dry_hollow_behind_the_dune():
    t = T.Terrain.new(200.0, 60.0, step=1.0)
    X, Y = t.grid(t._all())
    t.base[:] = (X / 12.0).astype(np.float32)          # a 1:12 beach rising to +x, sea at -x
    t.base[np.hypot(X - 60, Y) < 8] = -1.0               # a hollow behind the dune, below sea level
    t.refresh_all()
    sh = W.shore(t, 0.0, S.Spec(hs=1.2, tp=6.0))
    assert sh.sea[t.window(-50, 0, -50, 0)].item() and not sh.sea[t.window(60, 0, 60, 0)].item()
    assert sh.dry_below[t.window(60, 0, 60, 0)].item() and sh.warnings
    assert np.median(sh.slope) == pytest.approx(1 / 12, rel=0.05)
    assert sh.r2 > 0.3


def test_a_river_over_hills_falls_evenly_and_gets_a_levee_where_the_ground_is_low():
    t = _flat(160.0)
    X, Y = t.grid(t._all())
    t.base[:] = (2.0 * np.sin(X / 15.0) - X / 40.0).astype(np.float32)     # waves of ground, falling to +x
    t.refresh_all()
    r = W.fit_river(t, ((-70.0, 0.0), (70.0, 0.0)), width=6.0, depth=1.0)
    assert r.levels[0] - r.levels[-1] > 1.0                     # it falls with the land, not flat at its lowest
    t.add_stamp(r)
    xs = np.linspace(-65, 65, 131)
    edge = t.height(xs, np.full_like(xs, 3.0 + W.LEVEE * 0.5))  # just beside the water
    surf = r.surface(xs, np.zeros_like(xs))
    assert (edge >= surf - 1e-3).all()                           # the water never stands above dry ground
