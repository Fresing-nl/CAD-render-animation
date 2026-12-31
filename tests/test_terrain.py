"""core/terrain.py (task 0627a, from prep 0627): tiles, brushes, slots, stamps, reading, saving. Pure Python.

The independent tester's attacks are in tests/test_terrain_breakers.py."""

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
    v.refresh_all()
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


# ---- task 0627a: the brief's list and the review's fixes ------------------------------------------------------------

def all_tiles(t):
    return {k: t.tile_arrays(*k) for k in t.tile_ids()}


def changed_tiles(before, after):
    out = set()
    for k, a in before.items():
        b = after[k]
        if any(not np.array_equal(a[n], b[n]) for n in ("co", "normal", "w0", "w1", "base", "p0", "p1")):
            out.add(k)
    return out


def test_a_dab_at_the_edge_and_outside_the_area():
    t = T.Terrain.new(64, 64)                             # tiles -1 … 1: x, y from -32 to 32
    x0, y0, x1, y1 = t.rect
    t.take_dirty()
    v = t.version
    assert t.dab("raise", x1, 0.0, 4.0, 1.0)              # half outside: the inside half changes
    assert float(t.height(x1, 0.0)) == pytest.approx(1.0, abs=1e-5)
    assert t.take_dirty() == [(0, -1), (0, 0)] and t.version > v
    t.channel("trees")                                     # made first: a new channel marks every tile
    t.take_dirty()
    before = t.base.copy()
    v = t.version
    assert t.dab("raise", x1 + 10.0, 0.0, 4.0, 1.0) is False        # fully outside: nothing
    assert t.paint_dab(2, x0 - 30.0, y0 - 30.0, 4.0) is False
    assert t.channel_dab("trees", 0.0, y1 + 9.0, 3.0) is False
    assert np.array_equal(before, t.base) and t.take_dirty() == [] and t.version == v


def test_a_change_beside_a_tile_border_marks_the_neighbour_whose_normals_turn():
    """Every tile whose mesh changed is dirty, also one that only got new border normals (a guard: the dirty window
    counts one point wider than the changed heights; the prototype was right here as long as no brush wrote up to its
    window's edge – its hard brush did, see the next tests)."""
    t = T.Terrain.new(128, 64)
    t.take_dirty()
    before = all_tiles(t)
    t.dab("raise", -1.75, 10.0, 1.6, 0.5, hardness=1.0)            # its last points end just left of x = 0
    dirty = set(t.take_dirty())
    assert changed_tiles(before, all_tiles(t)) <= dirty
    assert (0, 0) in dirty                                          # only its normals changed


@pytest.mark.parametrize("brush", ["raise", "smooth", "flatten", "roughen", "reset"])
def test_every_changed_tile_is_dirty(brush):
    t = site()
    t.take_dirty()
    before = all_tiles(t)
    for x, y in ((31.7, 0.2), (0.0, 31.9), (-32.3, -32.1), (t.rect[2] - 0.2, 0.0)):
        t.dab(brush, x, y, 2.3, 0.6, hardness=0.4)
    t.paint_dab(5, 63.8, 10.0, 2.0)
    assert changed_tiles(before, all_tiles(t)) <= set(t.take_dirty())


def test_a_hard_brush_has_a_hard_edge_and_nothing_outside():
    t = T.Terrain.new(64, 64)
    with np.errstate(all="raise"):
        t.dab("raise", 0.0, 0.0, 3.0, 1.0, hardness=1.0)
    X, Y = t.grid(t._all())
    d = np.sqrt(X * X + Y * Y)
    assert np.all(t.base[d <= 3.0] == 1.0) and np.all(t.base[d > 3.0] == 0.0)    # the edge is inside
    with pytest.raises(T.TerrainError, match="hardness"):
        t.dab("raise", 0.0, 0.0, 3.0, 1.0, hardness=1.5)
    with pytest.raises(T.TerrainError, match="size"):
        t.dab("raise", 0.0, 0.0, 0.0, 1.0)


def test_flatten_beside_the_pad_reaches_its_target():
    """Flatten works on the user's own ground: in the pad's slope the drawn height is the pad's blend of the target –
    not the target shifted by what the pad drew (the prototype took the drawn height)."""
    t = T.Terrain.new(64, 64)
    t.add_stamp(T.Pad(rect=(-2.0, -2.0, 2.0, 2.0), z=0.0, margin=1.0, slope=6.0))
    t.dab("raise", 6.0, 0.0, 20.0, 3.0)
    t.dab("flatten", 6.0, 0.0, 4.0, 1.0, target=2.0, hardness=1.0)
    X, Y = t.grid(t._all())
    inside = np.sqrt((X - 6.0) ** 2 + Y ** 2) < 4.0
    assert np.allclose(t.base[inside], 2.0, atol=1e-6)
    k = T._fall(7.0, 1.0, T._rect_dist(X, Y, (-2.0, -2.0, 2.0, 2.0)))
    assert np.allclose(t.h[inside], (2.0 * (1.0 - k))[inside], atol=1e-5)


def test_grow_on_every_side_keeps_everything_in_its_world_place():
    t = site()
    strokes(t)
    t.channel_dab("trees", 10.0, -10.0, 8.0, 0.8)
    t.add_stamp(T.Bump(a=(30.0, 30.0), b=(34.0, 30.0)))
    P = np.array([[20.0, 20.0], [-60.0, 30.0], [10.0, -10.0], [31.0, 30.0], [0.0, 0.0]])
    h, sh = t.height(P[:, 0], P[:, 1]), t.shares_at(P[:, 0], P[:, 1])
    ch = t._bilinear(t.channels["trees"], P[:, 0], P[:, 1])
    x0, y0, x1, y1 = t.rect
    edge = float(t.height(x0, 0.0))
    tx0, ty0, tx1, ty1 = t.tiles
    t.take_dirty()
    t.grow((tx0 - 1, ty0 - 2, tx1 + 1, ty1 + 1))
    assert t.tiles == (tx0 - 1, ty0 - 2, tx1 + 1, ty1 + 1)
    assert np.array_equal(t.height(P[:, 0], P[:, 1]), h)
    assert np.array_equal(t.shares_at(P[:, 0], P[:, 1]), sh)
    assert np.array_equal(t._bilinear(t.channels["trees"], P[:, 0], P[:, 1]), ch)
    assert float(t.height(x0 - 20.0, 0.0)) == pytest.approx(edge)          # the new ground continues the edge
    assert t.kind_at(x0 - 20.0, 0.0) == "grass"                             # … and is slot 0
    assert np.allclose(t.paint.sum(0), 1.0, atol=1e-5)
    assert len(t.take_dirty()) == len(t.tile_ids())
    t.grow((tx0, ty0, tx1, ty1))                                            # never fewer
    assert t.tiles == (tx0 - 1, ty0 - 2, tx1 + 1, ty1 + 1)


def test_move_stamp_with_a_bad_setting_changes_nothing():
    t = site()
    pad = t.stamp("pad")
    h = t.h.copy()
    keep = pad.to_data()
    for bad in ({"rect": (0.0, 0.0, 3.0, 3.0), "colour": 3},          # one good, one unknown: neither
                {"shape": 1}, {"id": "other"},                         # a method, the id
                {"rect": (4.0, 0.0, -4.0, 3.0)}, {"slope": -1.0},     # impossible values
                {"slot": 9}, {"z": float("nan")}, {"rect": (1.0, 2.0)}):
        with pytest.raises(T.TerrainError):
            t.move_stamp("pad", **bad)
        assert pad.to_data() == keep and np.array_equal(t.h, h)
    with pytest.raises(T.TerrainError, match="no 'road"):
        t.move_stamp("road 1", width=3)
    with pytest.raises(T.TerrainError, match="length"):
        t.add_stamp(T.Bump(length=0.0))


def test_base_changed_widens_the_refresh_to_the_whole_stamp():
    """A stamp whose shape follows the base along its whole length (a road's profile): a raise at one end changes its
    height at the other end. A paint dab never asks it."""
    @T.stamp_kind("test_level")
    @T.dataclass
    class Level(T.Stamp):
        """Flat at the mean base height of its rect (as a road follows the ground)."""
        rect: tuple = (-20.0, -2.0, 20.0, 2.0)
        id: str = "level"
        asked: int = 0

        def bounds(self):
            return self.rect

        def _inside(self, X, Y):
            x0, y0, x1, y1 = self.rect
            return (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)

        def shape(self, X, Y, H):
            return np.where(self._inside(X, Y), self.level, H)

        def base_changed(self, rect):
            self.asked += 1
            x0, y0, x1, y1 = self.rect
            if rect[2] < x0 or rect[0] > x1 or rect[3] < y0 or rect[1] > y1:
                return None
            return self.rect

    try:
        t = T.Terrain.new(64, 64)
        st = Level()
        st.level = 0.0
        t.add_stamp(st)
        st.level = 1.0                                          # what a road would work out from the new base
        t.dab("raise", 19.0, 0.0, 3.0, 2.0)                     # at the stamp's east end
        assert float(t.height(-19.0, 0.0)) == pytest.approx(1.0)        # its west end follows
        asked = st.asked
        t.paint_dab(2, 19.0, 0.0, 3.0)
        assert st.asked == asked
        t.dab("raise", -25.0, 25.0, 2.0, 1.0)                   # far away: asked, nothing more refreshed
        assert st.asked == asked + 1
    finally:
        del T.STAMPS["test_level"]


def test_a_stroke_with_spacing_longer_than_a_mouse_step():
    dabs = []
    s = T.Stroke(lambda x, y, p: dabs.append((round(x, 9), round(y, 9))), radius=8.0, spacing=5.0)
    for x in np.arange(0.0, 21.0, 0.7):                     # mouse steps of 0.7 m
        s.to(float(x), 0.0)
    s.to(20.3, 0.0)
    s.to(20.3, 0.0)                                         # standing still adds nothing
    assert dabs == [(0.0, 0.0), (5.0, 0.0), (10.0, 0.0), (15.0, 0.0), (20.0, 0.0)]
    assert s.count == 5
    one = []
    s = T.Stroke(lambda x, y, p: one.append((round(x, 9), round(y, 9))), radius=8.0, spacing=5.0)
    s.to(0.0, 0.0)
    s.to(20.3, 0.0)
    assert one == dabs
    for bad in (0.0, -1.0, float("nan")):
        with pytest.raises(T.TerrainError, match="spacing"):
            T.Stroke(lambda x, y, p: None, 4.0, spacing=bad)


def test_the_ray_takes_the_first_hill_it_grazes():
    t = T.Terrain.new(128, 64)
    t.dab("raise", -20.0, 0.0, 6.0, 3.0)                    # a low hill first …
    t.dab("raise", 30.0, 0.0, 10.0, 8.0)                    # … a high one behind it
    o = np.array([-50.0, 0.0, 3.4])
    d = np.array([1.0, 0.0, -0.02])                         # just dips into the low hill's top
    p = t.ray(o, d)
    assert p is not None and p[0] < -14.0
    assert p[2] == pytest.approx(float(t.height(p[0], p[1])), abs=1e-4)
    assert t.ray((-50.0, 0.0, 3.8), (1.0, 0.0, -0.02))[0] > 15.0        # 0.2 m over its top: the high one
    p = t.ray((-50.0, 0.0, 3.6), (1.0, 0.0, -0.02))                    # exactly touching its 3 m top
    assert p[0] == pytest.approx(-20.0, abs=1e-3)
    with pytest.raises(T.TerrainError, match="direction"):
        t.ray((0.0, 0.0, 9.0), (0.0, 0.0, 0.0))


def test_kind_at_a_tie_takes_the_lower_slot():
    t = T.Terrain.new(64, 64)
    t.paint[:, :, :] = 0.0
    t.paint[3] = 0.5
    t.paint[6] = 0.5
    t.refresh_all()
    assert t.kind_at(0.0, 0.0) == t.slots[3].kind == "asphalt"


def test_channels_survive_grow_and_to_data():
    t = T.Terrain.new(64, 64)
    t.channel_dab("trees", 5.0, 5.0, 6.0, 0.6)
    t.channel_dab("rocks", -5.0, 5.0, 4.0, 1.0)
    t.channel_dab("rocks", -5.0, 5.0, 2.0, erase=True)
    t.grow((t.tiles[0] - 1, t.tiles[1], t.tiles[2], t.tiles[3]))
    meta, arrays = t.to_data()
    u = T.Terrain.from_data(meta, arrays)
    assert sorted(u.channels) == ["rocks", "trees"]
    for k in u.channels:
        assert np.array_equal(u.channels[k], t.channels[k])
    assert float(u._bilinear(u.channels["trees"], 5.0, 5.0)) == pytest.approx(0.6)
    assert float(u._bilinear(u.channels["rocks"], -5.0, 5.0)) == 0.0
    arrays["c_trees"][0, 0] = 9.0                                # to_data gives copies
    assert t.channels["trees"][0, 0] == 0.0
    with pytest.raises(T.TerrainError, match="channel"):
        t.channel("Trees and bushes")


def test_paint_still_adds_up_to_one_after_many_dabs():
    t = T.Terrain.new(64, 64)
    rng = np.random.default_rng(7)
    for _ in range(1500):
        x, y = rng.uniform(-6, 6, 2)
        t.paint_dab(int(rng.integers(0, 8)), float(x), float(y), 3.0, float(rng.uniform(0.1, 1.0)))
    assert np.abs(t.paint.sum(0) - 1.0).max() < 2e-7


def test_version_counts_every_change():
    t = T.Terrain.new(64, 64)
    seen = [t.version]
    for f in (lambda: t.dab("raise", 0, 0, 3, 0.2), lambda: t.paint_dab(1, 0, 0, 3),
              lambda: t.channel_dab("trees", 0, 0, 3), lambda: t.add_stamp(T.Pad()),
              lambda: t.move_stamp("pad", z=0.5), lambda: t.remove_stamp("pad"), lambda: t.hills(keep_flat=0),
              lambda: t.set_slot(2, kind="mud"), lambda: t.grow((-2, -1, 1, 1))):
        f()
        assert t.version > seen[-1]
        seen.append(t.version)
    assert t.slots[2] == T.Slot("mud") and t.slots[2].look == "ground:mud"
    t.set_slot(2, look="picker:wet sand")
    t.set_slot(2, kind="sand")
    assert t.slots[2].look == "picker:wet sand" and t.slots[2].name == "Sand"


def test_map_window_equals_that_part_of_the_whole_map():
    t = site()
    strokes(t)
    whole = T.map_picture(t)
    ny, nx = t.shape
    wins = [t.tile_window(*k) for k in t.tile_ids()[:6]] + [
        (slice(0, 1), slice(0, 1)), (slice(ny - 3, ny), slice(nx - 5, nx)), (slice(100, 140), slice(7, 8))]
    for win in wins:
        assert np.array_equal(T.map_window(t, win), whole[win]), win


def test_the_store_round_trip_and_its_refusals():
    t = site()
    strokes(t)
    t.channel_dab("trees", 10.0, -10.0, 8.0, 0.8)
    t.add_stamp(T.Bump(a=(30.0, 30.0), b=(34.0, 30.0)))
    t.set_slot(5, look="picker:basalt", name="Dark rock")
    txt = T.store_text(t)
    assert txt.startswith(T.STORE_MARK) and "\x00" not in txt and txt.isascii()
    u = T.from_store(txt)
    assert u.base.tobytes() == t.base.tobytes() and u.h.tobytes() == t.h.tobytes()
    assert np.abs(u.paint - t.paint).max() <= 0.5 / 255 + 1e-6
    assert np.abs(u.paint.sum(0) - 1.0).max() < 1e-6
    assert np.abs(u.channels["trees"] - t.channels["trees"]).max() <= 0.5 / 255 + 1e-6
    assert [s.to_data() for s in u.stamps] == [s.to_data() for s in t.stamps]
    assert u.slots == t.slots and u.step == t.step and u.tiles == t.tiles and u.seed == t.seed
    assert T.store_text(u) == T.store_text(T.from_store(T.store_text(u)))          # stable once read back
    for bad in ("", "hello", T.STORE_MARK + "!!!", txt[:-40], txt[:len(T.STORE_MARK) + 30], 42):
        with pytest.raises(T.TerrainError, match="damaged"):
            T.from_store(bad)
    with pytest.raises(T.TerrainError, match="newer"):
        T.from_store("FRT3:" + txt[len(T.STORE_MARK):])


def test_damaged_settings_are_refused_in_words():
    meta, arrays = site().to_data()
    for bad in ({**meta, "step": "fine"}, {k: v for k, v in meta.items() if k != "tiles"}, {**meta, "tiles": [0, 0]},
                {**meta, "slots": meta["slots"][:3]}, {**meta, "stamps": [{"kind": "pad", "colour": 1}]},
                {**meta, "tiles": [3, 0, 1, 1]}):
        with pytest.raises(T.TerrainError):
            T.Terrain.from_data(bad, arrays)
    t = T.Terrain.new(64, 64)
    with pytest.raises(T.TerrainError, match="not on this terrain"):
        t.take_tile(9, 9, *([0.0],) * 3)
    with pytest.raises(T.TerrainError, match="number of points"):
        t.take_tile(0, 0, np.zeros(10), np.zeros(10), np.zeros(10))
    with pytest.raises(T.TerrainError, match="above 0"):
        T.Terrain.new(0, 10)


def test_the_ray_agrees_with_a_fine_march_on_random_rays():
    """The exact ray (grid-line crossings + a quadratic per cell) against a brute march of 1 mm steps: the same first
    hit coming from above, or both none (a ray that enters the area under its edge never meets it from above)."""
    t = T.Terrain.new(120, 120, step=1.0)
    t.hills(amp=8.0, scale=15.0, keep_flat=0.0)
    t.add_stamp(T.Pad(rect=(-5.0, -5.0, 5.0, 5.0), z=2.0))
    rng = np.random.default_rng(3)
    hits = 0
    for _ in range(60):
        o = np.array([*rng.uniform(-90, 90, 2), rng.uniform(5, 40)])
        d = np.array([*rng.uniform(-1, 1, 2), -rng.uniform(0.02, 1)])
        p = t.ray(o, d)
        ts = np.linspace(0.0, 600.0, 600_001)
        P = o + ts[:, None] * (d / np.linalg.norm(d))
        inside = (P[:, 0] >= t.rect[0]) & (P[:, 0] <= t.rect[2]) & (P[:, 1] >= t.rect[1]) & (P[:, 1] <= t.rect[3])
        f = np.where(inside, P[:, 2] - t.height(P[:, 0], P[:, 1]), np.nan)
        q = None
        above = np.nonzero(f > 0)[0]
        if len(above):
            below = np.nonzero(f[above[0]:] <= 0)[0]
            if len(below):
                q = P[above[0] + below[0]]
        assert (p is None) == (q is None)
        if q is not None:
            hits += 1
            assert np.linalg.norm(np.array(p) - q) < 0.002
            assert p[2] == pytest.approx(float(t.height(p[0], p[1])), abs=1e-6)
    assert hits > 20


def test_a_flat_view_that_sees_very_far_still_finds_the_ground():
    """Task 0863d: a flat (orthographic) view starts its mouse rays as far up as it sees – 35 km over a real place with its far land."""
    t = T.Terrain.new(200, 160)
    for up in (100.0, 17_500.0, 40_000.0):
        p = t.ray((12.0, -7.0, up), (0.0, 0.0, -1.0))
        assert p is not None and np.allclose(p, (12.0, -7.0, 0.0), atol=1e-6)
        d = np.array([0.5, 0.2, -1.0]) / np.linalg.norm([0.5, 0.2, -1.0])
        o = np.array([20.0, 30.0, 0.0]) - d * up
        assert np.allclose(t.ray(o, d), (20.0, 30.0, 0.0), atol=1e-6)
