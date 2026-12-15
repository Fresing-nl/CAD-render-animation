"""Task 0631a: an independent tester's checks of core/water.py, written from the brief (tasks/0631-water.md, DESIGN
sections 3-5 and 8, 0597's INTERFACE-0571.md) by an agent that did not write the code. The tests that fail are the
findings; the others are what was tried and held."""
import math
import time

import numpy as np
import pytest

from fresing_render.core import sea as S
from fresing_render.core import terrain as T
from fresing_render.core import water as W


def _flat(size=80.0, step=0.5):
    return T.Terrain.new(size, size, step=step)


def _sloped(fall, size=160.0, step=0.5, w=None):
    """A plain plane falling 1 : ``fall`` to +x."""
    t = T.Terrain.new(size, w or size, step=step)
    X, _Y = t.grid(t._all())
    t.base[:] = (-X / fall).astype(np.float32)
    t.refresh_all()
    return t


def _full(t, b):
    m = np.zeros(t.shape, bool)
    m[b.win] = b.wet
    return m


def _brute(h, level, j, i):
    """0571's shift-by-one flood of the ground under ``level`` from (j, i)."""
    m = h < level - W.LEVEL_TOL
    ref = np.zeros_like(m)
    ref[j, i] = m[j, i]
    while True:
        g = ref.copy()
        g[1:] |= ref[:-1]
        g[:-1] |= ref[1:]
        g[:, 1:] |= ref[:, :-1]
        g[:, :-1] |= ref[:, 1:]
        g &= m
        if (g == ref).all():
            return ref
        ref = g


def _rim(V, F):
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    u, n = np.unique(e, axis=0, return_counts=True)
    return u[n == 1], u[n > 2]


def _area2(V, F):
    a, b, c = (V[F[:, k]].astype(np.float64) for k in range(3))
    return (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])


# ================================================================================================ findings (fail today)

@pytest.mark.parametrize("make", [
    lambda: W.Pond(depth="1.4", id="pond 1"),
    lambda: W.Pond(bank="3", id="pond 1"),
    lambda: W.River(points=((-30, 0), (30, 0)), levels=(0.0, -1.0), width="6", id="river 1"),
])
def test_a_number_typed_as_text_is_refused_in_words_and_leaves_no_broken_stamp(make):
    """A setting given as text ("1.4") passes check() but is kept as text: the stamp's shape then fails with a NumPy
    error (not plain words) and the stamp stays on the terrain, half added."""
    t = _flat()
    before = t.h.copy()
    try:
        W.add_body(t, make())
    except T.TerrainError:
        assert not t.stamps and (t.h == before).all()           # refused in words, nothing left behind
        return
    # taken: then it must be a number from here on (store, shape) – never text
    st = t.stamps[0]
    assert all(isinstance(v, float) for k, v in st.to_data().items() if k in ("depth", "bank", "width"))
    T.from_store(T.store_text(t))


def test_an_absurd_water_level_is_refused_or_the_ground_stays_finite():
    """level = 1e300 is taken; the berm lifts the ground to it and the terrain's float32 heights become inf."""
    t = _flat()
    try:
        W.add_body(t, W.Pond(level=1e300, id="pond 1"))
    except T.TerrainError:
        return
    assert np.isfinite(t.h).all()


@pytest.mark.parametrize("settings, words", [
    ({"foo": 1.0}, "foo"),                    # TypeError: Pond.__init__() got an unexpected keyword argument 'foo'
    ({"id": "pond 9"}, "id"),                 # says "'pond 9' overlaps 'pond 1'" – a pond cannot overlap itself
])
def test_move_body_with_a_wrong_setting_says_so_in_words(settings, words):
    t = _flat()
    W.add_body(t, W.Pond(id="pond 1"))
    with pytest.raises(T.TerrainError) as e:
        W.move_body(t, "pond 1", **settings)
    assert words in str(e.value) and "overlaps" not in str(e.value)
    assert t.stamp("pond 1") is not None


@pytest.mark.parametrize("step", T.STEPS)
def test_keep_holds_plants_off_the_water_and_a_metre_round_it_at_every_detail(step):
    """0628's contract: 0 on the water and BANK_REACH round it. ``keep`` measures from the wet GRID points, so the
    true water's edge (the outline) can be a whole step further out: at Detail 2 m a point in the pond's water gets
    plants (keep 1), at 1 m a point 0.3 m from the water."""
    t = T.Terrain.new(80, 80, step=step)
    p = W.Pond(outline=((-5.9, -5.9), (5.9, -5.9), (5.9, 5.9), (-5.9, 5.9)), level=-0.2, id="pond 1")
    W.add_body(t, p)
    W.sync(t)
    inside = np.array([0.0, 4.0, 5.0, 5.5, 5.8])                  # in the pond's water (inside the outline)
    assert (t.height(inside, 0 * inside) < p.level).all()        # the ground there is under the water
    near = np.array([6.0, 6.2, 6.5, 6.7])                        # 0.1 … 0.8 m from the water's edge
    xs = np.concatenate([inside, near])
    assert p.keep(xs, 0 * xs).tolist() == [0.0] * len(xs)
    assert t.keep(xs, 0 * xs).tolist() == [0.0] * len(xs)


@pytest.mark.parametrize("fall", [10.0, 6.0])
def test_a_two_click_river_on_a_plain_slope_stays_below_the_ground_and_says_nothing(fall):
    """A river drawn straight down a plain slope (two clicks): its levels are read only at its two ends, where the
    smoothed ground is bent by the padding (the start reads too low, the end too high). Measured: on 1 : 10 the water
    stands 0.36 m ABOVE the ground at its end; on 1 : 6 0.86 m above, and the page says 'cuts 1.7 m' and 'stands 0.9 m
    above the ground' on a plane."""
    t = _sloped(fall, size=200.0, w=60.0)
    r = W.fit_river(t, ((-90.0, 0.0), (90.0, 0.0)), width=6.0, depth=1.0, below=0.4, rid="river 1")
    xs = np.linspace(-90.0, 90.0, 37)
    under = t.height(xs, 0 * xs) - r.surface(xs, 0 * xs)
    assert under.min() > 0.4 - 0.25 and under.max() < 0.4 + 0.25, under.round(2)
    W.add_body(t, r)
    assert not W.sync(t).body("river 1").warnings


def test_a_river_that_ends_in_a_lake_does_not_wipe_the_lake_out():
    """The author's L3 scene: the river's last point is 2 m from the lake's point. Its round end's levee lifts the
    ground there to the lake's level, so the lake's point is no longer under its water: the lake (1,815 wet points)
    is gone – 0 wet points after the river is added."""
    t = _sloped(40.0)
    t.dab("lower", 50.0, 0.0, 18.0, 4.0)
    lk = W.Lake(seed=(50.0, 0.0), level=-2.3, id="lake 1")
    W.add_body(t, lk)
    n0 = W.sync(t).body("lake 1").wet.sum()
    r = W.fit_river(t, ((-70.0, 0.0), (0.0, 3.0), (48.0, 0.0)), width=4.0)
    assert r.into == "lake 1"
    W.add_body(t, r)
    w = W.sync(t)
    assert w.body("lake 1").wet.sum() >= 0.9 * n0, (n0, w.body("lake 1").wet.sum(), w.warnings)


def test_a_river_that_ends_in_a_pond_leaves_no_land_in_the_pond():
    """A pond, then a river drawn into it (``into`` found, its end at the pond's level). The river's levee runs round
    its end INSIDE the pond: a dam 0.15 m above the water across its own mouth and a strip of land 0.15-0.4 m above
    the water up to 12 m into the pond."""
    t = _sloped(40.0)
    lv = float(t.height(40.0, 0.0)) - 0.6
    pd = W.Pond(outline=((40, -15), (70, -15), (70, 15), (40, 15)), level=lv, id="pond 1")
    W.add_body(t, pd)
    r = W.fit_river(t, ((-70.0, 0.0), (50.0, 0.0)), width=4.0, rid="river 1")
    assert r.into == "pond 1"
    W.add_body(t, r)
    xs, ys = np.meshgrid(np.arange(41.5, 68.6, 0.5), np.arange(-13.5, 13.6, 0.5))   # 1.5 m in from the outline
    above = t.height(xs, ys) - lv
    assert above.max() < 0.0, f"land in the pond: up to {above.max():.2f} m above its water, {(above >= 0).sum()} points"


def test_a_pond_drawn_at_a_river_s_mouth_does_not_dam_the_river():
    """A river first, then a pond round its end: the pond's berm lifts 'low ground' round the outline – the river's
    own channel – by up to 0.9 m (a sill across the river). 'The channel is never raised.'"""
    t = _sloped(40.0)
    lv = float(t.height(40.0, 0.0)) - 0.6
    fit = W.fit_river(t, ((-70.0, 0.0), (50.0, 0.0)), width=4.0, rid="river 1", into="")
    r = W.River(points=fit.points, levels=W._join(fit.levels, lv), width=4.0, id="river 1")
    W.add_body(t, r)
    xs = np.linspace(28.0, 40.0, 25)
    bed0 = t.height(xs, 0 * xs)
    W.add_body(t, W.Pond(outline=((40, -15), (70, -15), (70, 15), (40, 15)), level=lv, id="pond 1"))
    raised = t.height(xs, 0 * xs) - bed0
    assert raised.max() < 0.05, f"the river's bed raised by up to {raised.max():.2f} m"


def test_a_river_into_a_pond_is_not_drawn_twice_over_the_pond():
    """River and pond are separate bodies with their own small seas (0631b draws one mesh each); the river's wet
    points carry on 10 m into the pond: 41 m² of two water surfaces on one level."""
    t = _sloped(40.0)
    lv = float(t.height(40.0, 0.0)) - 0.6
    W.add_body(t, W.Pond(outline=((40, -15), (70, -15), (70, 15), (40, 15)), level=lv, id="pond 1"))
    W.add_body(t, W.fit_river(t, ((-70.0, 0.0), (50.0, 0.0)), width=4.0, rid="river 1"))
    w = W.sync(t)
    both = _full(t, w.body("river 1")) & _full(t, w.body("pond 1"))
    assert both.sum() * t.step ** 2 < 4.0, f"{both.sum() * t.step ** 2:.1f} m² drawn twice"


def test_dragging_a_lake_up_and_back_down_gives_the_river_back():
    """Owner Q1: the level is dragged. A rise backs the river up (``_join`` takes the max), a fall back does not undo
    it: levels (0, -1.5, -2.3) become (0, -1.0, -2.3) after -2.3 → -1.0 → -2.3 – the river's profile is lost for
    good, with a 1.3 m drop over its last reach."""
    t = _sloped(40.0)
    t.dab("lower", 50.0, 0.0, 18.0, 4.0)
    W.add_body(t, W.Lake(seed=(55.0, 0.0), level=-2.3, id="lake 1"))
    r = W.River(points=((-70.0, 0.0), (0.0, 3.0), (40.0, 0.0)), levels=(0.0, -1.5, -2.3), width=4.0,
                into="lake 1", id="river 1")
    W.add_body(t, r)
    before = t.stamp("river 1").levels
    W.move_body(t, "lake 1", level=-1.0)
    W.move_body(t, "lake 1", level=-2.3)
    assert t.stamp("river 1").levels == pytest.approx(before), (before, t.stamp("river 1").levels)


def test_a_drop_between_two_clicks_on_one_spot_is_a_fall_or_refused():
    """A point clicked twice (a pond counts it once; a river keeps it): the level drops 1.5 m over a reach of length
    0, the surface jumps there – and ``falls`` reports nothing (its slope is taken as 0)."""
    r = W.River(points=((0, 0), (40, 0), (40, 0), (80, 0)), levels=(0.0, -0.1, -1.6, -1.7), width=5.0, id="river 1")
    try:
        r.check()
    except T.TerrainError:
        return
    f = W.falls(_flat(), r)
    assert len(f) == 1 and f[0].height == pytest.approx(1.5) and (f[0].x, f[0].y) == pytest.approx((40.0, 0.0))


def test_the_shore_s_offshore_edge_is_the_seaward_line_not_the_sides():
    """INTERFACE-0571 §3: the band's offshore edge = where the maps start, depth ≈ the Spec's depth. ``offshore``
    also takes every band point on the area's side edges, up to the waterline (depth 0.08 m on a 1 : 12 beach)."""
    t = T.Terrain.new(400.0, 40.0, step=1.0)
    X, _Y = t.grid(t._all())
    t.base[:] = (X / 12.0).astype(np.float32)
    t.refresh_all()
    sh = W.shore(t, 0.0, S.Spec(hs=0.5, tp=3.0))
    depth = np.where(sh.sea, sh.level - t.h, 0.0)
    assert sh.offshore.any()
    assert depth[sh.offshore].min() > 0.5 * sh.offshore_depth, (depth[sh.offshore].min(), sh.offshore_depth)


def test_bank_height_keeps_dry_ground_below_a_pond_s_level_dry():
    """DESIGN 5.7's rule (dry stays dry), for a pond: on a 1 : 3 hillside with the level dragged up 1.5 m, the dry
    ground just past the berm lies under the pond's level and reads as under water (fr_wb -0.21 m) – the wet band
    would be drawn there."""
    t = _sloped(3.0, size=120.0)
    ol = ((-10, -8), (0, -8), (0, 8), (-10, 8))
    lv = W.pond_level(t, ol) + 1.5
    W.add_body(t, W.Pond(outline=ol, level=lv, id="pond 1"))
    w = W.sync(t)
    wb = W.bank_height(t, w)
    dry = ~_full(t, w.body("pond 1"))
    assert not (dry & (wb < -0.05)).any(), f"{(dry & (wb < -0.05)).sum()} dry points read under water"


# ================================================================================================ tried and held

@pytest.mark.parametrize("kw", [
    dict(level=float("nan")), dict(level=None), dict(level="x"), dict(depth=float("inf")), dict(depth=0),
    dict(bank=0), dict(berm=-1), dict(dig="yes"), dict(dig=1), dict(id=""), dict(id=5), dict(id="   "),
    dict(outline=()), dict(outline=None), dict(outline=((0, 0), (1, 0), (0, 1))),
    dict(outline=((0, 0, 0), (10, 0, 0), (0, 10, 0))), dict(outline=((0, 0), (10, 0), (10, 10), (20, 0), (0, 10))),
])
def test_a_pond_s_bad_settings_are_refused_in_words(kw):
    with pytest.raises(T.TerrainError):
        W.add_body(_flat(), W.Pond(**kw))


@pytest.mark.parametrize("kw", [
    dict(seed=None), dict(seed=(1,)), dict(seed=(1, 2, 3)), dict(seed=(float("nan"), 0)), dict(seed="ab"),
    dict(level=None), dict(level=float("inf")), dict(id=None),
])
def test_a_lake_s_bad_settings_are_refused_in_words(kw):
    with pytest.raises(T.TerrainError):
        W.add_body(_flat(), W.Lake(**kw))


@pytest.mark.parametrize("kw", [
    dict(points=((0, 0), (0, 0)), levels=(0, 0)), dict(points=((0, 0), (10, 0)), levels=(0, 1)),
    dict(points=((0, 0), (10, 0)), levels=(0,)), dict(points=((0, 0), (10, 0)), levels=(0, -1, -2)),
    dict(points=((0, 0), (10, 0)), levels=None), dict(points=((0, 0), (10, 0)), levels="ab"),
    dict(points=((0, 0), (10, 0)), levels=(0, -1), width=0), dict(points=((0, 0), (10, 0)), levels=(0, -1), depth=-1),
    dict(points=((0, 0), (10, 0)), levels=(0, -1), into=None), dict(points=((0, 0), (10, 0)), levels=(0, -1),
                                                                    width=float("nan")),
    dict(points=((0, 0),), levels=(0,)), dict(points=(), levels=()), dict(points=((0, 0), (10, 0)),
                                                                          levels=(float("inf"), 0)),
    dict(points=((0, 0), (10, 0)), levels=(0, -1), into="lake 9"),
])
def test_a_river_s_bad_settings_are_refused_in_words(kw):
    with pytest.raises(T.TerrainError):
        W.add_body(_flat(), W.River(**kw))


def test_refused_moves_keep_the_old_settings_and_the_ground():
    t = _flat()
    W.add_body(t, W.Pond(outline=((-10, -10), (0, -10), (0, 0), (-10, 0)), level=-0.3, id="pond 1"))
    W.add_body(t, W.River(points=((-30, 20), (30, 20)), levels=(-0.1, -0.4), id="river 1"))
    W.add_body(t, W.Lake(seed=(20.0, -20.0), level=-0.2, id="lake 1"))
    data = [s.to_data() for s in t.stamps]
    h = t.h.copy()
    for sid, kw in [("pond 1", dict(outline=((0, 0), (10, 10), (10, 0), (0, 10)))), ("pond 1", dict(level="x")),
                    ("pond 1", dict(depth=-1, level=-5.0)), ("river 1", dict(levels=(-0.4, -0.1))),
                    ("river 1", dict(points=((0, 0), (0, 0)))), ("river 1", dict(width=0, depth=3.0)),
                    ("lake 1", dict(seed=(1, 2, 3))), ("lake 1", dict(level=float("nan")))]:
        with pytest.raises(T.TerrainError):
            W.move_body(t, sid, **kw)
        with pytest.raises(T.TerrainError):
            t.move_stamp(sid, **kw)
    assert [s.to_data() for s in t.stamps] == data and (t.h == h).all()


def test_every_kind_round_trips_with_dig_off_and_into_and_goes_without_a_mark_in_any_order():
    t = _sloped(40.0)
    t.hills(amp=2.0, scale=30.0, seed=7, keep_flat=0.0)
    t.dab("lower", 40.0, 30.0, 15.0, 3.0)
    before = t.h.copy()
    W.add_body(t, W.Lake(seed=(40.0, 30.0), level=float(t.height(40.0, 30.0)) + 1.5, id="lake 1"))
    W.add_body(t, W.fit_river(t, ((-60.0, 40.0), (0.0, 25.0), (38.0, 30.0)), width=4.0, rid="river 1"))
    W.add_body(t, W.Pond(outline=((-40, -40), (-20, -42), (-22, -20)), level=-3.0, dig=False, id="pond 1"))
    W.add_body(t, W.Pond(outline=((10, -40), (30, -40), (30, -20), (20, -30), (10, -20)),
                         level=W.pond_level(t, ((10, -40), (30, -40), (30, -20), (20, -30), (10, -20))), id="pond 2"))
    assert t.stamp("river 1").into == "lake 1"
    t2 = T.from_store(T.store_text(t))
    assert [s.to_data() for s in t2.stamps] == [s.to_data() for s in t.stamps]
    assert t2.stamp("pond 1").dig is False and t2.stamp("river 1").into == "lake 1"
    assert (t2.h == t.h).all()
    w1, w2 = W.sync(t), W.sync(t2)
    assert [(b.id, b.wet.sum()) for b in w1.bodies] == [(b.id, b.wet.sum()) for b in w2.bodies]
    for sid in ("pond 2", "lake 1", "river 1", "pond 1"):
        W.remove_body(t, sid)
    assert (t.h == before).all()


def test_the_lake_s_flood_equals_a_cell_by_cell_flood_and_runs_off_only_above_its_spill_level():
    for seed in range(3):
        t = T.Terrain.new(150, 150, step=1.0)
        t.hills(amp=4.0, scale=25.0, seed=seed, keep_flat=0.0)
        rng = np.random.default_rng(seed)
        for _ in range(4):
            x, y = (float(v) for v in rng.uniform(-70, 70, 2))
            lo, hi = W.spill_level(t, x, y)
            assert lo <= hi
            for level in (lo + 0.3, 0.5 * (lo + hi), hi, hi + 0.3):
                t.add_stamp(W.Lake(seed=(x, y), level=float(level), id="l"))
                b = W.sync(t).body("l")
                t.remove_stamp("l")
                ox, oy = t.origin
                ref = _brute(t.h, level, int(round((y - oy) / t.step)), int(round((x - ox) / t.step)))
                assert (_full(t, b) == ref).all()
                runs = ref[0].any() or ref[-1].any() or ref[:, 0].any() or ref[:, -1].any()
                assert runs == any("edge" in s for s in b.warnings)
                if level <= hi:
                    assert not runs


def test_a_lake_s_point_outside_the_ground_or_above_its_level_is_said():
    t = _flat()
    W.add_body(t, W.Lake(seed=(500.0, 0.0), level=0.0, id="lake 1"))
    W.add_body(t, W.Lake(seed=(0.0, 0.0), level=-1.0, id="lake 2"))
    w = W.sync(t)
    assert "outside" in " ".join(w.body("lake 1").warnings)
    assert "nothing to fill" in " ".join(w.body("lake 2").warnings)
    for b in w.bodies:
        V, F, _A = W.surface_mesh(t, b)
        assert len(V) == 0 and len(F) == 0
    with pytest.raises(T.TerrainError):
        W.spill_level(t, 500.0, 0.0)


def test_a_trench_dug_from_a_lake_to_the_edge_is_said_at_once():
    t = _flat(100.0)
    t.dab("lower", 0, 0, 12, 2.0)
    W.add_body(t, W.Lake(seed=(0.0, 0.0), level=-0.6, id="lake 1"))
    c = {}
    assert not W.sync(t, c).body("lake 1").warnings
    for y in np.arange(8.0, 70.0, 1.0):
        t.dab("lower", 0.0, float(y), 2.0, 1.5, hardness=0.8)
        W.sync(t, c)
    w = W.sync(t, c)
    assert any("edge" in s for s in w.body("lake 1").warnings)
    assert w.body("lake 1").wet.sum() == W.sync(t).body("lake 1").wet.sum()


@pytest.mark.parametrize("name, outline", [
    ("U", ((-15, -10), (15, -10), (15, 12), (8, 12), (8, -2), (-8, -2), (-8, 12), (-15, 12))),
    ("U clockwise", tuple(reversed(((-15, -10), (15, -10), (15, 12), (8, 12), (8, -2), (-8, -2), (-8, 12),
                                    (-15, 12))))),
    ("L off the grid", ((-12.3, -9.7), (11.1, -9.2), (10.6, -1.3), (-2.4, -0.9), (-2.9, 13.3), (-12.6, 12.8))),
    ("sharp", ((-15, -3), (20, 0.0), (-15, 3))),
    ("small", ((0.3, 0.2), (2.9, 0.4), (2.6, 2.7), (0.2, 2.3))),
])
def test_a_pond_s_water_mesh_on_hills_is_clean_and_its_edge_on_the_outline(name, outline):
    t = _flat(120.0)
    t.hills(amp=3.0, scale=35.0, seed=5, keep_flat=0.0)
    lv = W.pond_level(t, outline)
    W.add_body(t, W.Pond(outline=outline, level=lv, id="pond 1"))
    b = W.sync(t).body("pond 1")
    V, F, A = W.surface_mesh(t, b)
    assert len(F) and np.isfinite(V).all() and F.min() >= 0 and F.max() < len(V)
    a2 = _area2(V, F)
    assert (a2 > 0).all()                                            # counter-clockwise seen from above, none flat
    assert (0.5 * a2 < 1e-4).sum() <= 0.01 * len(F)                  # slivers: few
    assert len(F) == len(np.unique(np.sort(F, 1), axis=0))           # no triangle twice
    rim, many = _rim(V, F)
    assert len(many) == 0                                            # no edge shared by three triangles
    d, *_ = W._seg_dist(V[np.unique(rim), 0], V[np.unique(rim), 1], np.asarray(outline, float), closed=True)
    assert d.max() < 0.1
    assert A["fr_depth"].min() >= 0 and np.isfinite(A["fr_depth"]).all()
    assert np.allclose(V[:, 2], lv)


def test_a_pond_partly_off_the_area_and_one_wholly_off_it():
    t = _flat()                                                       # -64 … 64
    W.add_body(t, W.Pond(outline=((55, -5), (75, -5), (75, 5), (55, 5)), level=-0.3, id="pond 1"))
    W.add_body(t, W.Pond(outline=((200, -5), (220, -5), (220, 5)), level=-0.3, id="pond 2"))
    w = W.sync(t)
    b = w.body("pond 1")
    V, F, _A = W.surface_mesh(t, b)
    assert len(F) and V[:, 0].max() <= 64.0 + 1e-4 and V[:, 0].min() >= 55.0 - 0.1
    assert w.body("pond 2").warnings and not w.body("pond 2").wet.any()


def test_touching_ponds_are_refused_a_pond_one_metre_away_is_not():
    t = _flat()
    W.add_body(t, W.Pond(outline=((-20, -10), (0, -10), (0, 10), (-20, 10)), level=-0.3, id="pond 1"))
    for ol in [((0, -5), (10, -5), (10, 5)), ((0.5, -5), (10, -5), (10, 5)), ((-30, -30), (30, -30), (30, 30),
                                                                              (-30, 30))]:
        with pytest.raises(W.WaterError, match="overlaps"):
            W.add_body(t, W.Pond(outline=ol, level=-0.3, id="pond 2"))
    W.add_body(t, W.Pond(outline=((1.01, -5), (10, -5), (10, 5)), level=-0.3, id="pond 2"))


def test_fit_river_never_rises_on_zigzags_short_and_long_paths():
    t = _flat(200.0)
    t.hills(amp=4.0, scale=30.0, seed=11, keep_flat=0.0)
    paths = [((-80, -80), (-60, 70), (-40, -70), (-20, 60), (0, -60), (20, 50)),
             ((0, 0), (0.3, 0.0)), ((-500, 0), (500, 0)), ((-50, 0), (50, 0), (-50, 1), (50, 2))]
    for k, pts in enumerate(paths):
        r = W.fit_river(t, pts, width=3.0, rid=f"river {k}", into="")
        lv = np.asarray(r.levels)
        assert np.isfinite(lv).all() and (np.diff(lv) <= 1e-9).all()


def test_a_carved_river_is_never_raised_on_hills():
    t = _flat(160.0)
    t.hills(amp=4.0, scale=30.0, seed=3, keep_flat=0.0)
    h0 = t.h.copy()
    r = W.fit_river(t, ((-70.0, -60.0), (-10.0, 20.0), (30.0, -10.0), (70.0, 60.0)), width=5.0, rid="river 1")
    W.add_body(t, r)
    X, Y = t.grid(t._all())
    d, *_ = W._seg_dist(X, Y, np.asarray(r.points), closed=False)
    inside = d < r.width / 2
    assert (t.h[inside] <= h0[inside] + 1e-6).all()


def test_a_short_steep_step_is_a_fall_on_the_water_and_a_gentle_river_has_none():
    t = _flat()
    r = W.River(points=((0, 0), (20, 0), (21, 0), (40, 10)), levels=(0.0, -0.1, -1.1, -1.2), width=4.0,
                id="river 1")
    W.add_body(t, r)
    fs = W.sync(t).falls
    assert len(fs) == 1 and fs[0].river == "river 1" and fs[0].height == pytest.approx(1.0)
    assert fs[0].x == pytest.approx(20.5) and fs[0].width == 4.0


def test_manning_speed_stays_in_its_bounds():
    flat = W.River(points=((0, 0), (100, 0)), levels=(0.0, 0.0), id="r")
    cliff = W.River(points=((0, 0), (10, 0)), levels=(0.0, -50.0), width=40.0, depth=5.0, id="r")
    assert flat.speed() == pytest.approx(0.05) and cliff.speed() == pytest.approx(3.0)


def test_sync_reuses_far_bodies_recomputes_near_ones_and_never_mixes_terrains():
    t = _flat(160.0)
    t.hills(amp=3.0, scale=35.0, seed=5, keep_flat=0.0)
    t.dab("lower", -40.0, -40.0, 12.0, 3.0)
    W.add_body(t, W.Lake(seed=(-40.0, -40.0), level=float(t.height(-40.0, -40.0)) + 1.0, id="lake 1"))
    ol = ((30, -45), (45, -45), (45, -30), (30, -30))
    W.add_body(t, W.Pond(outline=ol, level=W.pond_level(t, ol), id="pond 1"))
    W.add_body(t, W.fit_river(t, ((-70.0, 50.0), (0.0, 60.0), (70.0, 55.0)), rid="river 1"))
    c = {}
    a = W.sync(t, c)
    assert W.sync(t, c) is a
    t.dab("raise", 0.0, -5.0, 4.0, 0.3)
    b = W.sync(t, c)
    assert all(x is y for x, y in zip(a.bodies, b.bodies))
    t.dab("lower", 37.0, -37.0, 2.0, 6.0)                          # in the pond's water, under its bed
    d = W.sync(t, c)
    assert d.body("pond 1") is not b.body("pond 1") and d.body("lake 1") is b.body("lake 1")
    t.dab("raise", 0.0, 60.0, 2.0, 0.1)                            # on the river's path
    e = W.sync(t, c)
    assert e.body("river 1") is not d.body("river 1")
    t2 = T.from_store(T.store_text(t))
    f = W.sync(t2, c)
    assert all(x is not y for x, y in zip(e.bodies, f.bodies))
    assert W.sync(t, c) is not f                                   # back to the first terrain: worked out again
    for st in t2.stamps:                                           # the read-back stamps know their water
        b2 = f.body(st.id)
        X, Y = t2.grid(b2.win)
        assert (st.keep(X[b2.wet], Y[b2.wet]) == 0).all()


def test_a_stamp_replaced_by_its_own_copy_still_keeps_plants_off():
    t = _flat()
    t.dab("lower", 0, 0, 10, 2.0)
    W.add_body(t, W.Lake(seed=(0.0, 0.0), level=-0.5, id="lake 1"))
    c = {}
    W.sync(t, c)
    t.remove_stamp("lake 1")
    t.add_stamp(T.stamp_from_data(W.Lake(seed=(0.0, 0.0), level=-0.5, id="lake 1").to_data()))
    W.sync(t, c)
    assert t.keep(np.array([0.0]), np.array([0.0])).tolist() == [0.0]


def test_keep_takes_a_reach_and_caps_it():
    t = _flat()
    p = W.Pond(outline=((-5, -5), (5, -5), (5, 5), (-5, 5)), level=-0.2, id="pond 1")
    W.add_body(t, p)
    W.sync(t)
    xs = np.array([7.5, 12.0, 15.5])
    assert p.keep(xs, 0 * xs, 3.0).tolist() == [0.0, 1.0, 1.0]
    assert p.keep(xs, 0 * xs, 100.0).tolist() == [0.0, 0.0, 1.0]    # counts as KEEP_REACH_MAX
    assert p.keep(xs, 0 * xs, -5.0).tolist() == [1.0, 1.0, 1.0]


def test_bank_height_with_the_sea_s_mask_keeps_the_hollow_behind_the_dune_dry_and_a_shore_numbers():
    t = T.Terrain.new(200.0, 60.0, step=1.0)
    X, Y = t.grid(t._all())
    t.base[:] = (X / 12.0).astype(np.float32)
    t.base[np.hypot(X - 20, Y) < 6] = -1.5                     # a hollow just behind the waterline
    t.refresh_all()
    sh = W.shore(t, 0.0, S.Spec(hs=1.0, tp=6.0))
    assert sh.dry_below[t.window(20, 0, 20, 0)].item() and not sh.sea[t.window(20, 0, 20, 0)].item()
    assert not (sh.band & sh.dry_below).any()
    wb = W.bank_height(t, W.sync(t), sh)
    assert not (sh.dry_below & (wb < 0)).any()
    assert len(sh.slope) == sh.line.sum() and np.isfinite(sh.slope).all()
    up = sh.band & ~sh.sea
    assert up.any() and t.h[up].max() <= sh.setup + sh.r2 + 1e-6


def test_the_shore_on_ground_wholly_above_or_below_the_sea():
    above = _flat(60.0, 1.0)
    above.base[:] = 5.0
    above.refresh_all()
    sh = W.shore(above, 0.0, S.Spec(hs=1.0, tp=5.0))
    assert not sh.sea.any() and not sh.band.any() and not sh.line.any() and sh.warnings
    below = _flat(60.0, 1.0)
    below.base[:] = -5.0
    below.refresh_all()
    sh = W.shore(below, 0.0, S.Spec(hs=1.0, tp=5.0))
    assert sh.sea.all() and not sh.line.any() and len(sh.slope) == 0 and sh.warnings
    with pytest.raises(T.TerrainError):
        W.shore(below, float("nan"), S.Spec(hs=1.0, tp=5.0))


def test_stockdon_by_hand_and_on_a_flat_beach():
    hs, tp, beta = 1.95, 7.0, 1 / 12
    L0 = 9.81 * tp * tp / (2 * math.pi)
    setup = 0.35 * beta * math.sqrt(hs * L0)
    swash = math.sqrt(hs * L0 * (0.563 * beta ** 2 + 0.004)) / 1.0
    r2, su, sw = W.runup(hs, tp, beta)
    assert su == pytest.approx(setup, rel=0.01) and sw == pytest.approx(swash, rel=0.01)
    assert r2 == pytest.approx(1.1 * (setup + swash / 2), rel=0.01)
    assert W.runup(2.0, 8.0, 0.001)[0] == pytest.approx(0.043 * math.sqrt(2.0 * 9.81 * 64 / (2 * math.pi)), rel=0.01)
    assert W.runup(0.0, 5.0, 0.1) == (0.0, 0.0, 0.0)


def test_a_pond_s_sea_is_small_calm_without_wind_and_a_river_carries_its_current():
    t = _flat(100.0)
    t.dab("lower", 0, 0, 20, 2.0)
    lk = W.Lake(seed=(0.0, 0.0), level=-1.0, id="lake 1")
    W.add_body(t, lk)
    b = W.sync(t).body("lake 1")
    calm = W.spec_of(b, lk, 0.0, 0.0, t.step)
    assert calm.hs == 0.0
    small = W.spec_of(b, lk, 6.0, 0.0, t.step)
    assert 0.0 < small.hs < 0.5 * S.wind_sea(6.0)[0] and small.foam == 0.0 and small.colours == W.FRESH
    assert len(S.sines(small)) > 0


def test_speed_on_the_260_m_site_report_only(capsys):
    t = T.Terrain.new(260, 260, step=0.5)
    t.hills()
    t.dab("lower", -70, -70, 20, 3.0)
    W.add_body(t, W.Lake(seed=(-70.0, -70.0), level=float(t.height(-70, -70)) + 1.5, id="lake 1"))
    ol = ((50, -90), (80, -90), (85, -60), (55, -55))
    W.add_body(t, W.Pond(outline=ol, level=W.pond_level(t, ol), id="pond 1"))
    W.add_body(t, W.fit_river(t, ((-110.0, 60.0), (-40.0, 80.0), (40.0, 70.0), (110.0, 90.0)), rid="river 1"))

    def best(f, n=5):
        out = []
        for _ in range(n):
            a = time.perf_counter()
            f()
            out.append(time.perf_counter() - a)
        return 1000 * min(out)
    fresh = best(lambda: W.sync(t, {}))
    c = {}
    W.sync(t, c)
    same = best(lambda: W.sync(t, c))
    t.dab("raise", 0.0, -20.0, 4.0, 0.01)
    a = time.perf_counter()
    W.sync(t, c)
    after = 1000 * (time.perf_counter() - a)
    with capsys.disabled():
        print(f"\n0631a speed (260 m, 0.5 m, hills): sync from nothing {fresh:.1f} ms, unchanged {same:.3f} ms, "
              f"after a dab away from water {after:.2f} ms")
    assert fresh < 1000 and same < 50
