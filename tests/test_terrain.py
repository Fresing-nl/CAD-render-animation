"""core/terrain.py (task 0627 prep): tiles, brushes, slots, stamps, reading, saving. Pure Python."""

import math

import numpy as np
import pytest

from fresing_render.core import terrain as T


def site():
    t = T.Terrain.new(200, 160)
    t.add_stamp(T.Pad(rect=(-4.0, -3.0, 4.0, 3.0)))
    t.hills(amp=5.0, scale=50.0, keep_flat=15.0)
    return t


def strokes(t):
    s = T.Stroke(lambda x, y, p: t.dab("raise", x, y, 6.0, 0.2 * p), 6.0)
    for x, y in ((20, 20), (26, 23), (31, 30), (33, 40)):
        s.to(x, y)
    s = T.Stroke(lambda x, y, p: t.paint_dab(1, x, y, 4.0), 4.0)
    for x, y in ((-30, 10), (-10, 12), (5, 30)):
        s.to(x, y)
    t.dab("smooth", 25, 25, 10, 0.7)
    t.dab("flatten", -40, -30, 8, 1.0)
    t.dab("roughen", 50, -20, 12, 0.5)
    t.paint_dab(0, -20, 11, 3.0)


def test_area_in_whole_tiles():
    t = T.Terrain.new(200, 160)
    x0, y0, x1, y1 = t.rect
    assert x0 <= -100 and x1 >= 100 and y0 <= -80 and y1 >= 80
    assert (x1 - x0) % (T.TILE * t.step) == 0
    assert t.shape == ((t.tiles[3] - t.tiles[1]) * T.TILE + 1, (t.tiles[2] - t.tiles[0]) * T.TILE + 1)


def test_bad_settings_are_refused_in_words():
    with pytest.raises(T.TerrainError, match="Detail"):
        T.Terrain(step=0.3)
    with pytest.raises(T.TerrainError, match="newer version"):
        T.Terrain.from_data({"format": T.FORMAT + 1, "step": 0.5, "tiles": [0, 0, 1, 1]})
    with pytest.raises(T.TerrainError, match="does not know"):
        T.stamp_from_data({"kind": "volcano"})
    with pytest.raises(T.TerrainError, match="slots"):
        T.Terrain.new(40, 40).paint_dab(9, 0, 0, 2)


def test_shares_always_add_up_to_one():
    t = site()
    strokes(t)
    assert np.allclose(t.paint.sum(0), 1.0, atol=1e-5)
    assert np.allclose(t.shares.sum(0), 1.0, atol=1e-5)
    assert t.paint.min() >= 0 and t.paint.max() <= 1.0 + 1e-6


def test_same_strokes_same_terrain_bit_for_bit():
    a, b = site(), site()
    strokes(a)
    strokes(b)
    assert a.base.tobytes() == b.base.tobytes()
    assert a.paint.tobytes() == b.paint.tobytes()
    assert a.h.tobytes() == b.h.tobytes()


def test_stroke_does_not_depend_on_how_the_mouse_moved():
    a, b = T.Terrain.new(80, 80), T.Terrain.new(80, 80)
    sa = T.Stroke(lambda x, y, p: a.dab("raise", x, y, 3.0, 0.1), 3.0)
    sb = T.Stroke(lambda x, y, p: b.dab("raise", x, y, 3.0, 0.1), 3.0)
    sa.to(-20, 0)
    sa.to(20, 0)
    sb.to(-20, 0)
    for x in np.linspace(-20, 20, 37)[1:]:
        sb.to(float(x), 0.0)
    assert sa.count == sb.count
    assert np.allclose(a.base, b.base, atol=1e-6)


def test_a_dab_on_a_window_equals_the_same_work_on_the_whole():
    """Roughen adds noise on the dab's window only; the noise is the same numbers anywhere (no seam)."""
    t = T.Terrain.new(80, 80)
    t.dab("roughen", 3.0, 2.0, 10.0, 0.5)
    X, Y = t.grid(t._all())
    w = T.smoothstep(1.0, 0.0, np.sqrt((X - 3) ** 2 + (Y - 2) ** 2) / 10.0)
    ref = 0.5 * w * T.fbm(X, Y, 10.0 / 3.0, 3, t.seed + 101)
    assert np.allclose(t.base, ref, atol=1e-6)


def test_only_the_touched_tiles_are_dirty():
    t = T.Terrain.new(200, 200)
    t.take_dirty()
    t.dab("raise", 10.0, 10.0, 3.0, 0.2)                 # well inside tile (0, 0)
    assert t.take_dirty() == [(0, 0)]
    t.dab("raise", 32.0, 32.0, 3.0, 0.2)                 # on the corner of four tiles
    assert t.take_dirty() == [(0, 0), (1, 0), (0, 1), (1, 1)]
    assert t.take_dirty() == []


def test_neighbour_tiles_share_their_border_exactly():
    t = site()
    strokes(t)
    a, b = t.tile_arrays(0, 0), t.tile_arrays(1, 0)
    n = T.TILE + 1
    for key in ("normal", "w0", "w1"):
        A = a[key].reshape(n, n, -1)
        B = b[key].reshape(n, n, -1)
        assert np.array_equal(A[:, -1], B[:, 0]), key
    za = a["co"].reshape(n, n, 3)[:, -1, 2]
    zb = b["co"].reshape(n, n, 3)[:, 0, 2]
    assert np.array_equal(za, zb)
    # positions are relative to the tile's corner: the shared column is x = TILE * step in a, 0 in b
    assert np.allclose(a["co"].reshape(n, n, 3)[:, -1, 0], T.TILE * t.step)
    assert np.allclose(b["co"].reshape(n, n, 3)[:, 0, 0], 0.0)


def test_the_pad_stays_level_and_moving_it_leaves_no_mark():
    t = site()
    t.dab("raise", 0.0, 0.0, 12.0, 3.0)                  # the user raises right over the machine
    X, Y = t.grid(t._all())
    on = T._rect_dist(X, Y, (-4.0, -3.0, 4.0, 3.0)) <= 2.0     # rect + margin 2
    assert np.abs(t.h[on]).max() < 1e-6
    assert t.base[on].max() > 1.0                       # the user's work is still there, under the pad
    before = t.h.copy()
    t.move_stamp("pad", rect=(30.0, 30.0, 38.0, 36.0))
    assert np.allclose(t.h[on], t.base[on])             # the ground it left is the user's again
    assert not np.allclose(before, t.h)
    t.move_stamp("pad", rect=(-4.0, -3.0, 4.0, 3.0))
    assert np.allclose(before, t.h)
    k = t.keep(np.array([0.0, 20.0]), np.array([0.0, 0.0]))
    assert k[0] == 0.0 and k[1] == 1.0
    under = T._rect_dist(X, Y, (-4.0, -3.0, 4.0, 3.0)) <= 1.0  # paint_margin 1
    assert t.shares[4][under].min() > 0.99              # concrete under the machine


def test_round_trip_through_data_and_through_tiles():
    t = site()
    strokes(t)
    t.channel_dab("trees", 10, -10, 8.0, 0.8)
    meta, arrays = t.to_data()
    u = T.Terrain.from_data(meta, arrays)
    assert u.h.tobytes() == t.h.tobytes() and u.shares.tobytes() == t.shares.tobytes()
    assert np.array_equal(u.channels["trees"], t.channels["trees"])
    # a project keeps the work in the tile meshes: rebuild a terrain from them alone
    v = T.Terrain.from_data(meta)
    for tx, ty in t.tile_ids():
        a = t.tile_arrays(tx, ty)
        v.take_tile(tx, ty, a["base"], a["p0"], a["p1"], {"trees": a["c_trees"]})
    v._refresh(v._all())
    assert v.base.tobytes() == t.base.tobytes() and v.paint.tobytes() == t.paint.tobytes()
    assert v.h.tobytes() == t.h.tobytes()


def test_reading_heights_slopes_and_kinds():
    t = T.Terrain.new(80, 80)
    t.dab("raise", 0.0, 0.0, 20.0, 4.0)
    assert float(t.height(0.0, 0.0)) == pytest.approx(4.0, abs=1e-5)
    assert float(t.height(100.0, 0.0)) == float(t.height(t.rect[2], 0.0))     # outside: the edge's
    n = t.normal(10.0, 0.0)
    assert n[0] > 0.1 and abs(n[1]) < 1e-6 and n[2] > 0.5                    # slope falls towards +x
    t.paint_dab(3, 20.0, 20.0, 5.0, edge_noise=0.0)
    assert t.kind_at(20.0, 20.0) == "asphalt" and t.kind_at(-20.0, -20.0) == "grass"
    assert float(t.grip_at(20.0, 20.0)) == pytest.approx(T.KINDS["asphalt"].grip, abs=1e-3)


def test_the_ray_lands_on_the_ground_as_drawn():
    t = site()
    strokes(t)
    for x, y in ((25.0, 25.0), (-60.0, 30.0), (0.5, 0.5)):
        p = t.ray((x, y, 200.0), (0.0, 0.0, -1.0))
        assert p is not None and p[2] == pytest.approx(float(t.height(x, y)), abs=1e-4)
    o = np.array([-90.0, -70.0, 40.0])
    d = np.array([1.0, 0.8, -0.35])
    p = t.ray(o, d)
    assert p is not None and p[2] == pytest.approx(float(t.height(p[0], p[1])), abs=1e-3)
    assert t.ray((0, 0, 50), (0, 0, 1)) is None                                # looking up


def test_a_bump_is_exact_between_grid_points():
    t = T.Terrain.new(60, 60)
    t.add_stamp(T.Bump(a=(-3.0, 10.25), b=(3.0, 10.25), length=0.9, height=0.07))
    ys = np.linspace(9.5, 11.0, 301)
    fine = t.height_fine(np.zeros_like(ys), ys)
    assert fine.max() == pytest.approx(0.07, abs=1e-4)                        # the real top, on a 5 mm row
    grid = t.height(np.zeros_like(ys), ys)
    assert abs(grid.max() - 0.07) > 0.01                                      # the 0.5 m grid misses it (0598: 41 mm)


def test_grow_keeps_the_work():
    t = site()
    strokes(t)
    old = t.tiles
    base = t.base.copy()
    t.grow((old[0] - 1, old[1], old[2], old[3] + 2))
    win = (slice(0, base.shape[0]), slice(T.TILE, T.TILE + base.shape[1]))
    assert np.array_equal(t.base[win], base)
    assert np.allclose(t.paint.sum(0), 1.0, atol=1e-5)


def test_a_large_terrain_is_warned_about_never_refused():
    t = T.Terrain.new(100, 100)
    assert t.warning() == ""
    old = T.POINT_BUDGET
    try:
        T.POINT_BUDGET = 1000
        assert "million points" in t.warning()
    finally:
        T.POINT_BUDGET = old


def test_the_map_picture():
    t = T.Terrain.new(64, 64)
    t.paint_dab(3, 0.0, -20.0, 6.0, edge_noise=0.0)       # asphalt in the south
    m = T.map_picture(t)
    assert m.shape == t.shape + (4,) and m.dtype == np.uint8
    ox, oy = t.origin
    j = int(round((-20.0 - oy) / t.step))
    i = int(round((0.0 - ox) / t.step))
    asphalt = np.array(T.KINDS["asphalt"].colour)
    assert np.abs(m[j, i, :3].astype(int) - asphalt).max() < 40               # row 0 = south
    assert np.abs(m[-j - 1, i, :3].astype(int) - asphalt).max() > 40


def test_new_stamp_kinds_register_themselves():
    @T.stamp_kind("test_mound")
    class Mound(T.Stamp):
        def __init__(self, x=0.0, y=0.0, id="m"):
            self.x, self.y, self.id = x, y, id

        def bounds(self):
            return (self.x - 3, self.y - 3, self.x + 3, self.y + 3)

        def shape(self, X, Y, H):
            return H + T.smoothstep(3.0, 0.0, np.sqrt((X - self.x) ** 2 + (Y - self.y) ** 2))

    try:
        t = T.Terrain.new(40, 40)
        t.add_stamp(Mound(5.0, 5.0))
        meta, arrays = t.to_data()
        u = T.Terrain.from_data(meta, arrays)
        assert float(u.height(5.0, 5.0)) == pytest.approx(1.0)
    finally:
        del T.STAMPS["test_mound"]


def test_dab_costs_stay_small():
    """The brush must keep up with the mouse: a dab of 8 m on a 260 m site well under a few ms (prep measured
    0.05–0.4 ms on the web machine)."""
    import time
    t = T.Terrain.new(260, 260)
    t.add_stamp(T.Pad())
    best = math.inf
    for _ in range(5):
        a = time.perf_counter()
        t.dab("raise", 40, 40, 8.0, 0.1)
        t.paint_dab(2, 40, 40, 8.0)
        best = min(best, time.perf_counter() - a)
    assert best < 0.05
