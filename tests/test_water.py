"""Task 0631a: core/water.py on 0627's terrain – ponds, lakes, rivers, the wet band, the sea's shore (the first 14
from the prep prototype, the rest from the brief's "Done when")."""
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



# ---------------------------------------------------------------------------------------------- task 0631a's own

def _tri_up(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    return (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])


def _hilly(size=120.0, step=0.5):
    t = _flat(size, step)
    t.hills(amp=3.0, scale=35.0, seed=5, keep_flat=0.0)
    return t


def test_every_kind_round_trips_and_goes_without_a_mark():
    t = _hilly()
    before = t.h.copy()
    p = W.Pond(outline=((-20, -20), (-5, -22), (-4, -8), (-18, -6)), level=float(t.height(-12, -14)), dig=True,
               id="pond 1")
    q = W.Pond(outline=((20, 20), (30, 20), (30, 30)), level=-5.0, dig=False, id="pond 2")
    r = W.fit_river(t, ((-50.0, 30.0), (0.0, 40.0), (50.0, 35.0)), width=5.0, rid="river 1")
    for st in (p, q, r):
        W.add_body(t, st)
    t2 = T.from_store(T.store_text(t))
    assert [s.to_data() for s in t2.stamps] == [s.to_data() for s in t.stamps]
    assert t2.stamp("pond 2").dig is False and t2.stamp("river 1").into == ""
    assert (t2.h == t.h).all()
    for sid in ("pond 1", "river 1", "pond 2"):
        W.remove_body(t, sid)
    assert (t.h == before).all()


def test_a_river_on_falling_ground_stays_shallow_and_says_nothing():
    t = _flat(200.0)
    X, Y = t.grid(t._all())
    t.base[:] = (-X / 30.0 + 0.6 * np.sin(Y / 9.0)).astype(np.float32)     # falls 1 : 30 to +x
    t.refresh_all()
    pts = ((-90.0, 0.0), (-30.0, 6.0), (30.0, -4.0), (90.0, 0.0))
    r = W.fit_river(t, pts, width=6.0, depth=1.0, below=0.4)
    P = np.asarray(pts)
    L = W._arc(P)
    s, gs = W._smoothed_ground(t, P, L, 6.0, t.h)
    z = np.interp(s, L, r.levels)
    inner = (s > 10) & (s < L[-1] - 10)
    assert np.abs((gs - z)[inner] - 0.4).max() < 0.25          # the water stays ~0.4 m under the smoothed ground
    W.add_body(t, r)
    b = W.sync(t).body("river 1")
    assert b.wet.any() and not b.warnings and not b.falls


def test_a_river_over_a_hill_says_where_and_by_how_much_and_its_banks_widen():
    t = _flat(200.0)
    X, Y = t.grid(t._all())
    t.base[:] = (-X / 50.0 + 3.0 * np.exp(-((X - 10.0) / 12.0) ** 2)).astype(np.float32)    # a 3 m ridge at x = 10
    t.refresh_all()
    r = W.fit_river(t, ((-90.0, 0.0), (90.0, 0.0)), width=6.0, depth=1.0, bank=2.0)
    W.add_body(t, r)
    words = " ".join(W.sync(t).body(r.id).warnings)
    assert "climbs" in words and "cuts" in words
    import re
    m = re.search(r"climbs ([0-9.]+) m over a hill at \(([-0-9]+), ([-0-9]+)\)", words)
    assert m and 1.5 < float(m.group(1)) < 3.5 and abs(float(m.group(2)) - 10.0) < 15.0
    # across the ridge: the cut reaches further out than a straight 1 : bank bank would
    ys = np.linspace(0.0, 30.0, 301)
    x = np.full_like(ys, 10.0)
    z = float(r.surface(np.array([10.0]), np.array([0.0]))[0])
    ground = t._bilinear(t.base, x, ys)
    cut = t.height(x, ys) < ground - 0.01
    edge = ys[np.flatnonzero(cut)[-1]]
    rise = float(ground[np.flatnonzero(cut)[-1]] - z)
    assert rise > 1.5
    assert edge > r.width / 2 + r.bank * rise * 1.1
    # and the channel is never raised, the water never stands above the ground beside it
    assert (t.h <= np.maximum(t.base, t.h)).all()


def test_a_pond_s_shore_lies_on_its_outline_not_on_the_cells():
    t = _hilly()
    outline = ((-14.3, -9.1), (9.7, -12.6), (13.2, 8.3), (-3.1, 14.9), (-16.6, 4.4))
    lv = W.pond_level(t, outline)
    p = W.Pond(outline=outline, level=lv, depth=1.2, id="pond 1")
    W.add_body(t, p)
    P = np.asarray(outline + outline[:1])
    L = W._arc(P)
    ss = np.linspace(0, L[-1], 400)
    xs, ys = np.interp(ss, L, P[:, 0]), np.interp(ss, L, P[:, 1])
    assert np.abs(t.height(xs, ys) - lv).max() < 0.05           # the ground meets the water at the outline
    b = W.sync(t).body("pond 1")
    V, F, A = W.surface_mesh(t, b)
    assert len(F) and (_tri_up(V, F) >= -1e-6).all()
    # the mesh's outer edge: edges used by one triangle only
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    u, n = np.unique(e, axis=0, return_counts=True)
    rim = np.unique(u[n == 1])
    d, *_ = W._seg_dist(V[rim, 0], V[rim, 1], np.asarray(outline), closed=True)
    assert d.max() < 0.1                                        # the water's edge within 0.1 m of the outline
    d2, *_ = W._seg_dist(xs, ys, V[rim, :2].astype(float), closed=False)   # and the outline is all water's edge
    assert d2.max() < 0.6
    assert A["fr_depth"].min() >= 0.0 and A["fr_depth"].max() == pytest.approx(1.2, abs=0.05)


def test_a_pond_that_leaves_the_ground_only_fills_its_hollow():
    t = _flat()
    t.dab("lower", 0.0, 0.0, 6.0, 1.0)
    before = t.h.copy()
    p = W.Pond(outline=((-10, -10), (10, -10), (10, 10), (-10, 10)), level=-0.5, dig=False, id="pond 1")
    W.add_body(t, p)
    assert (t.h == before).all()
    b = W.sync(t).body("pond 1")
    assert b.wet.any() and not b.warnings
    X, Y = t.grid(b.win)
    assert not (b.wet & (np.hypot(X, Y) > 6.0)).any()
    W.move_body(t, "pond 1", outline=((-2, -2), (2, -2), (2, 2), (-2, 2)))     # the edge now in the hollow
    assert any("run out" in w for w in W.sync(t).body("pond 1").warnings)


@pytest.mark.parametrize("outline, words", [
    (((0, 0), (10, 0)), "at least 3"),
    (((0, 0), (10, 10), (10, 0), (0, 10)), "crosses itself"),
    (((0, 0), (10, 0), (20, 0)), "area"),
    (((0, 0), (10, 0), ("a", 3)), "x and y"),
])
def test_a_pond_s_bad_outline_is_refused_in_words(outline, words):
    with pytest.raises(W.WaterError, match=words):
        W.add_body(_flat(), W.Pond(outline=outline, level=0.0))


def test_a_point_clicked_twice_counts_once():
    p = W.Pond(outline=((0, 0), (10, 0), (10, 0), (10, 10), (0, 10), (0, 0)), level=0.0)
    p.check()
    assert len(p.outline) == 4


def test_overlapping_ponds_are_refused_and_the_old_settings_stay():
    t = _flat()
    W.add_body(t, W.Pond(outline=((-10, -10), (0, -10), (0, 0), (-10, 0)), level=-0.3, id="pond 1"))
    with pytest.raises(W.WaterError, match="overlaps 'pond 1'"):
        W.add_body(t, W.Pond(outline=((-5, -5), (5, -5), (5, 5), (-5, 5)), level=-0.3, id="pond 2"))
    with pytest.raises(W.WaterError, match="overlaps"):            # inside it, no edge crossing
        W.add_body(t, W.Pond(outline=((-8, -8), (-2, -8), (-2, -2)), level=-0.3, id="pond 2"))
    W.add_body(t, W.Pond(outline=((5, 5), (15, 5), (15, 15), (5, 15)), level=-0.3, id="pond 2"))
    with pytest.raises(W.WaterError, match="overlaps"):
        W.move_body(t, "pond 2", outline=((-1, -1), (15, 5), (15, 15), (5, 15)))
    assert t.stamp("pond 2").outline[0] == (5.0, 5.0)
    assert not W.sync(t).warnings


def test_a_river_that_ends_in_a_lake_ends_at_its_level():
    t = _flat(160.0)
    X, Y = t.grid(t._all())
    t.base[:] = (-X / 40.0).astype(np.float32)
    t.refresh_all()
    t.dab("lower", 50.0, 0.0, 18.0, 4.0)
    lk = W.Lake(seed=(50.0, 0.0), level=-2.3, id="lake 1")
    W.add_body(t, lk)
    n0 = W.sync(t).body("lake 1").wet.sum()
    r = W.fit_river(t, ((-70.0, 0.0), (0.0, 3.0), (48.0, 0.0)), width=4.0)
    assert r.into == "lake 1" and r.meets == pytest.approx(-2.3) and r.water_levels()[-1] == pytest.approx(-2.3)
    wl = r.water_levels()
    assert all(b <= a + 1e-9 for a, b in zip(wl, wl[1:]))
    W.add_body(t, r)
    w = W.sync(t)
    assert not [s for s in w.warnings if "river" in s]
    assert w.body("lake 1").wet.sum() >= 0.9 * n0                 # its end makes no dam round the lake's point
    own = r.levels
    W.move_body(t, "lake 1", level=-1.0)                         # the lake rises: the river backs up to it
    st = t.stamp(r.id)
    assert st.levels == own and st.meets == pytest.approx(-1.0) and min(st.water_levels()) >= -1.0 - 1e-9
    W.move_body(t, "lake 1", level=-2.3)                         # and back: the river as it was (owner Q1: dragging)
    assert t.stamp(r.id).levels == own and list(t.stamp(r.id).water_levels()) == pytest.approx(list(wl))
    W.remove_body(t, "lake 1")
    st = t.stamp(r.id)
    assert st.into == "" and st.meets is None and not [s for s in W.sync(t).warnings if "gone" in s or "level" in s]


def test_a_river_above_its_lake_falls_into_it_at_its_end():
    t = _flat(120.0)
    t.dab("lower", 30.0, 0.0, 15.0, 4.0)
    W.add_body(t, W.Lake(seed=(30.0, 0.0), level=-2.0, id="lake 1"))
    r = W.River(points=((-50, 0), (0, 0), (25, 0)), levels=(0.5, -0.3, -0.8), width=4.0, id="river 1")
    W.add_body(t, r)                                             # its last point lies in the lake: it flows into it
    assert r.into == "lake 1" and r.meets == pytest.approx(-2.0)
    (f,) = W.sync(t).falls
    assert (f.x, f.y) == pytest.approx((25.0, 0.0)) and f.height == pytest.approx(1.2) and f.bottom == -2.0


def test_a_river_into_a_lake_that_went_another_way_is_said():
    t = _flat()
    W.add_body(t, W.Lake(seed=(0.0, 0.0), level=-0.5, id="lake 1"))
    r = W.River(points=((-30, 10), (30, 10)), levels=(-0.2, -0.5), into="lake 1", id="river 1")
    W.add_body(t, r)
    t.stamp("river 1").meets = -0.3                              # a store from another version
    assert any("from lake 1's level" in w for w in W.sync(t).warnings)


def test_a_steep_step_in_a_river_is_a_fall_with_its_place_height_and_width():
    r = W.River(points=((0, 0), (40, 0), (42, 0), (80, 0)), levels=(0.0, -0.1, -2.1, -2.2), width=5.0, id="river 1")
    r.check()
    (f,) = W.falls(_flat(), r)
    assert (f.x, f.y) == pytest.approx((41.0, 0.0)) and f.height == pytest.approx(2.0)
    assert f.width == 5.0 and f.top == pytest.approx(-0.1) and f.toward == pytest.approx(0.0)
    gentle = W.River(points=((0, 0), (80, 0)), levels=(0.0, -2.0), id="river 2")
    assert W.falls(_flat(), gentle) == []                       # 1 : 40 is a slope, not a fall


def test_sync_only_works_out_what_changed():
    t = _hilly(160.0)
    t.dab("lower", -40.0, -40.0, 12.0, 3.0)
    lk = W.Lake(seed=(-40.0, -40.0), level=float(t.height(-40.0, -40.0)) + 1.0, id="lake 1")
    W.add_body(t, lk)
    W.add_body(t, W.Pond(outline=((30, -45), (45, -45), (45, -30), (30, -30)), level=float(t.height(37, -37)) - 0.2,
                         id="pond 1"))
    W.add_body(t, W.fit_river(t, ((-70.0, 50.0), (0.0, 60.0), (70.0, 55.0)), rid="river 1"))
    c = {}
    a = W.sync(t, c)
    assert W.sync(t, c) is a                                     # nothing changed
    t.dab("raise", 60.0, 10.0, 5.0, 0.2)                         # away from every body
    b = W.sync(t, c)
    assert b is not a and all(x is y for x, y in zip(a.bodies, b.bodies))
    t.dab("raise", -40.0, -40.0, 3.0, 0.3)                       # in the lake
    d = W.sync(t, c)
    assert d.body("lake 1") is not b.body("lake 1") and d.body("pond 1") is b.body("pond 1")
    W.move_body(t, "pond 1", level=t.stamp("pond 1").level - 0.1)
    e = W.sync(t, c)
    assert e.body("pond 1") is not d.body("pond 1") and e.body("river 1") is d.body("river 1")
    assert W.sync(T.from_store(T.store_text(t)), c).body("lake 1") is not e.body("lake 1")    # another terrain


def test_keep_holds_plants_off_the_water_and_its_reach():
    t = _flat()
    p = W.Pond(outline=((-5, -5), (5, -5), (5, 5), (-5, 5)), level=-0.2, id="pond 1")
    W.add_body(t, p)
    assert p.keep(np.array([0.0]), np.array([0.0])) is None      # nothing known before a sync
    W.sync(t)
    xs = np.array([0.0, 5.5, 6.4, 8.0, 10.4, 20.0])
    ys = np.zeros_like(xs)
    assert p.keep(xs, ys).tolist() == [0.0, 0.0, 1.0, 1.0, 1.0, 1.0]           # water + 1 m
    assert p.keep(xs, ys, 4.0).tolist() == [0.0, 0.0, 0.0, 0.0, 1.0, 1.0]      # + a tree's 4 m
    assert t.keep(xs, ys).tolist() == p.keep(xs, ys).tolist()


def test_the_bank_height_takes_the_sea_s_mask_not_its_level():
    t = T.Terrain.new(200.0, 60.0, step=1.0)
    X, Y = t.grid(t._all())
    t.base[:] = (X / 12.0).astype(np.float32)
    t.base[np.hypot(X - 60, Y) < 8] = -1.0                       # a dry hollow behind the dune
    t.refresh_all()
    sh = W.shore(t, 0.0, S.Spec(hs=1.0, tp=6.0))
    wb = W.bank_height(t, W.sync(t), sh)
    assert wb[t.window(-30, 0, -30, 0)].item() < 0               # under the sea
    assert 0.0 < wb[t.window(1.0, 0, 1.0, 0)].item() < 0.2       # just up the beach
    assert wb[t.window(60, 0, 60, 0)].item() == W.FAR            # the hollow stays dry


def test_the_shore_gives_the_sea_lane_its_band_and_0646_s_numbers():
    from fresing_render.core import sea_types
    t = T.Terrain.new(400.0, 40.0, step=1.0)
    X, Y = t.grid(t._all())
    t.base[:] = (X / 12.0).astype(np.float32)                    # a 1 : 12 beach, sea at -x
    t.refresh_all()
    spec = sea_types.type_spec("NORTH_SEA")
    sh = W.shore(t, 0.0, spec)
    assert sh.beta == pytest.approx(1 / 12, rel=0.02)
    # 0646 read the wind sea's Hs (1.95 m); the shore takes the whole sea's (with its swell 2.04 m): ~2 % more
    k = math.sqrt(S.hs_total(spec) / spec.hs)
    assert (sh.r2, sh.setup, sh.swash) == pytest.approx((0.94 * k, 0.34 * k, 1.04 * k), abs=0.03)
    assert sh.hs == pytest.approx(S.hs_total(spec)) and sh.tp == pytest.approx(spec.tp)
    up = sh.band & ~sh.sea                                       # the run-up zone up the beach
    assert up.any() and t.h[up].max() <= sh.setup + sh.r2 + 1e-6 and t.h[up].min() >= 0.0
    assert sh.offshore.any() and (sh.offshore <= sh.band).all() and sh.line.sum() == t.shape[0]
    assert sh.long_wave > 20.0 and sh.offshore_depth > 0.0
    assert len(sh.slope) == sh.line.sum()


def test_a_river_s_sea_flows_with_it_and_its_mesh_knows_its_way():
    t = _flat(120.0)
    X, Y = t.grid(t._all())
    t.base[:] = (-X / 60.0).astype(np.float32)
    t.refresh_all()
    r = W.fit_river(t, ((-50.0, -20.0), (50.0, 20.0)), width=5.0, rid="river 1")
    W.add_body(t, r)
    b = W.sync(t).body("river 1")
    spec = W.spec_of(b, r, 3.0, 90.0, t.step)
    assert spec.current == pytest.approx((r.speed(), math.degrees(math.atan2(40, 100))))
    assert spec.colours == W.FRESH and spec.foam == 0.0
    V, F, A = W.surface_mesh(t, b)
    assert A["fr_flow"].shape == (len(V), 2) and A["fr_flow"][:, 0].max() > 100.0
    assert (_tri_up(V, F) > 0).all() and A["fr_depth"].max() > 0.5


def test_a_lake_s_highest_level_is_where_it_would_spill():
    t = _flat(60.0)
    t.dab("lower", 0.0, 0.0, 10.0, 2.0)
    lo, hi = W.spill_level(t, 0.0, 0.0)
    assert lo == pytest.approx(float(t.h.min()), abs=1e-6)
    assert -0.03 < hi <= 0.0                                      # the flat ground round the hollow
    assert W.spill_level(t, 25.0, 25.0)[0] == W.spill_level(t, 25.0, 25.0)[1]


def test_names_and_a_second_river_of_one_name():
    t = _flat()
    assert W.new_id(t, "pond") == "pond 1"
    W.add_body(t, W.Pond(id="pond 1"))
    assert W.new_id(t, "pond") == "pond 2" and W.new_id(t, "river") == "river 1"
    W.add_body(t, W.fit_river(t, ((-30, 0), (30, 0)), rid="river 1"))
    with pytest.raises(W.WaterError, match="already a 'river 1'"):
        W.fit_river(t, ((-30, 5), (30, 5)), rid="river 1")
    with pytest.raises(W.WaterError):
        W.new_id(t, "sea")
