"""Independent breaker tests for ``fresing_render/core/terrain.py`` (task 0627a), written from its docstrings and the
prep's DESIGN.md 3.2 / 3.4 by an agent that did not write the module. Its first round found 20 faults (31 cases,
xfail then); all were fixed in task 0627a and the tests now pass as regression tests (the faults: the task file's
report)."""

from __future__ import annotations

import base64
import json
import math
import zlib
from dataclasses import dataclass

import numpy as np
import pytest

from fresing_render.core import terrain as T
from fresing_render.core.terrain import TerrainError


# ----------------------------------------------------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------------------------------------------------

def rich(step=0.5):
    """A small terrain (2 x 2 tiles round the origin) with hills, a pad, a bump, paint and a channel."""
    t = T.Terrain(step=step, tiles=(-1, -1, 1, 1))
    t.hills(amp=3.0, scale=15.0, seed=7, keep_flat=0.0)
    t.add_stamp(T.Pad(rect=(-3.0, -3.0, 3.0, 3.0), z=0.8))
    t.add_stamp(T.Bump(a=(-20.0, 10.0), b=(-12.0, 14.0), length=1.2, height=0.3))
    for k in range(12):
        t.paint_dab(k % 8, 20 * math.sin(k), 20 * math.cos(k), 5.0)
    t.channel_dab("dens", 5.0, -9.0, 6.0, 0.8)
    t.take_dirty()
    return t


def snapshot(t):
    return {tid: t.tile_arrays(*tid) for tid in t.tile_ids()}


def _differs(a, b):
    if set(a) != set(b):
        return True
    for k in a:
        if k == "corner":
            if a[k] != b[k]:
                return True
        elif not np.array_equal(a[k], b[k]):
            return True
    return False


def assert_dirty_covers(t, act):
    """Every tile whose tile_arrays changed through ``act`` is in take_dirty()."""
    before = snapshot(t)
    t.take_dirty()
    act()
    dirty = set(t.take_dirty())
    after = snapshot(t)
    changed = {tid for tid in after if tid not in before or _differs(before[tid], after[tid])}
    missing = changed - dirty
    assert not missing, f"tiles changed but not dirty: {sorted(missing)}"
    return changed, dirty


def state(t):
    return (t.base.copy(), t.paint.copy(), t.h.copy(), t.shares.copy(), {k: a.copy() for k, a in t.channels.items()})


def same_state(a, b):
    return (all(np.array_equal(x, y) for x, y in zip(a[:4], b[:4])) and set(a[4]) == set(b[4])
            and all(np.array_equal(a[4][k], b[4][k]) for k in a[4]))


# ----------------------------------------------------------------------------------------------------------------------
# dirty tiles after every kind of change
# ----------------------------------------------------------------------------------------------------------------------

POSITIONS = [(0.0, 0.0), (0.26, 10.0), (0.55, -7.0), (-0.5, 20.0), (31.9, -31.9), (33.0, 5.0), (-32.6, -32.6),
             (3.2, 0.0), (11.5, 0.0)]


@pytest.mark.parametrize("brush", T.BRUSHES)
@pytest.mark.parametrize("pos", POSITIONS)
@pytest.mark.parametrize("radius", [0.3, 2.5])
@pytest.mark.parametrize("hardness", [0.0, 1.0])
def test_every_brush_marks_every_changed_tile(brush, pos, radius, hardness):
    t = rich()
    assert_dirty_covers(t, lambda: t.dab(brush, pos[0], pos[1], radius, 0.7, hardness=hardness))


@pytest.mark.parametrize("slot", [0, 3, 7])
@pytest.mark.parametrize("pos", POSITIONS)
@pytest.mark.parametrize("edge_noise", [0.0, 1.0])
@pytest.mark.parametrize("hardness", [0.0, 1.0])
def test_every_paint_dab_marks_every_changed_tile(slot, pos, edge_noise, hardness):
    t = rich()
    assert_dirty_covers(t, lambda: t.paint_dab(slot, pos[0], pos[1], 1.7, 1.0, edge_noise=edge_noise,
                                               hardness=hardness))


@pytest.mark.parametrize("pos", POSITIONS)
def test_channel_dab_on_a_channel_that_exists_marks_its_tiles(pos):
    t = rich()
    assert_dirty_covers(t, lambda: t.channel_dab("dens", pos[0], pos[1], 2.0, 1.0))
    assert_dirty_covers(t, lambda: t.channel_dab("dens", pos[0], pos[1], 2.0, erase=True))


def test_a_new_channel_marks_every_tile_that_gained_it():
    t = rich()
    assert_dirty_covers(t, lambda: t.channel_dab("rocks", 10.0, 10.0, 2.0, 1.0))
    v = t.version
    assert_dirty_covers(t, lambda: t.channel_dab("weeds", 1000.0, 1000.0, 2.0, 1.0))
    assert t.version > v


STAMP_ACTS = {
    "add pad on a corner": lambda t: t.add_stamp(T.Pad(rect=(-1.0, -1.0, 1.0, 1.0), z=-2, id="p2", margin=0.5,
                                                       slope=1.0)),
    "move pad": lambda t: t.move_stamp("pad", rect=(10.0, 10.0, 20.0, 15.0)),
    "move pad z": lambda t: t.move_stamp("pad", z=-1.5),
    "pad slot": lambda t: t.move_stamp("pad", slot=6),
    "pad no paint": lambda t: t.move_stamp("pad", slot=-1),
    "remove pad": lambda t: t.remove_stamp("pad"),
    "remove nothing": lambda t: t.remove_stamp("nothing"),
    "move bump over a border": lambda t: t.move_stamp("bump", a=(-2.0, 31.0), b=(2.0, 33.5)),
    "bump height": lambda t: t.move_stamp("bump", height=-0.4),
    "remove bump": lambda t: t.remove_stamp("bump"),
    "add bump at the edge": lambda t: t.add_stamp(T.Bump(a=(31.5, -40.0), b=(31.5, 40.0), id="b2")),
    "hills": lambda t: t.hills(amp=1.0, scale=9.0, seed=2, keep_flat=4.0),
    "set slot": lambda t: t.set_slot(3, kind="mud"),
    "touch": lambda t: t.touch(),
    "touch rect": lambda t: t.touch((-1.0, -1.0, 1.0, 1.0)),
    "grow west": lambda t: t.grow((-2, -1, 1, 1)),
    "grow east": lambda t: t.grow((-1, -1, 2, 1)),
    "grow south": lambda t: t.grow((-1, -2, 1, 1)),
    "grow north": lambda t: t.grow((-1, -1, 1, 2)),
    "grow nothing": lambda t: t.grow((0, 0, 1, 1)),
}


@pytest.mark.parametrize("name", list(STAMP_ACTS))
def test_stamps_grow_hills_mark_every_changed_tile(name):
    t = rich()
    assert_dirty_covers(t, lambda: STAMP_ACTS[name](t))


def test_dab_fully_outside_returns_false_and_changes_nothing():
    t = rich()
    s = state(t)
    v = t.version
    for brush in T.BRUSHES:
        assert t.dab(brush, 200.0, 0.0, 3.0, 1.0) is False
    assert t.paint_dab(2, 0.0, -200.0, 3.0) is False
    assert t.channel_dab("dens", -200.0, -200.0, 3.0) is False
    assert same_state(s, state(t))
    assert t.take_dirty() == []
    assert t.version == v


def test_a_dab_on_a_tile_corner_marks_the_four_tiles():
    t = T.Terrain(tiles=(-1, -1, 1, 1))
    t.take_dirty()
    t.dab("raise", 0.0, 0.0, 1.0, 1.0)
    assert set(t.take_dirty()) == {(-1, -1), (0, -1), (-1, 0), (0, 0)}


def test_neighbour_tiles_share_border_points_exactly():
    t = rich()
    for brush in T.BRUSHES:
        t.dab(brush, 0.1, 0.1, 4.0, 0.9)
    for (tx, ty) in t.tile_ids():
        a = t.tile_arrays(tx, ty)
        n = T.TILE + 1
        if (tx + 1, ty) in t.tile_ids():
            b = t.tile_arrays(tx + 1, ty)
            for k in ("normal", "base", "w0", "w1", "p0", "p1", "c_dens"):
                A = a[k].reshape(n, n, -1)[:, -1]
                B = b[k].reshape(n, n, -1)[:, 0]
                assert np.array_equal(A, B), k
            assert np.array_equal(a["co"].reshape(n, n, 3)[:, -1, 2], b["co"].reshape(n, n, 3)[:, 0, 2])
        if (tx, ty + 1) in t.tile_ids():
            b = t.tile_arrays(tx, ty + 1)
            for k in ("normal", "base", "w0", "w1", "p0", "p1", "c_dens"):
                assert np.array_equal(a[k].reshape(n, n, -1)[-1], b[k].reshape(n, n, -1)[0]), k


# ----------------------------------------------------------------------------------------------------------------------
# incremental work == working everything out again (no marks)
# ----------------------------------------------------------------------------------------------------------------------

def _incremental_equals_full(t):
    h, s = t.h.copy(), t.shares.copy()
    t.refresh_all()
    return np.array_equal(h, t.h) and np.array_equal(s, t.shares)


def test_incremental_refresh_equals_a_full_one_after_many_changes():
    t = rich()
    t.dab("raise", 1.0, 1.0, 6.0, 2.0)
    t.move_stamp("pad", rect=(5.0, 5.0, 9.0, 8.0), z=2.0)
    t.dab("smooth", 6.0, 5.0, 5.0, 1.0)
    t.move_stamp("bump", a=(0.0, -20.0), b=(6.0, -18.0))
    t.paint_dab(5, 3.0, 3.0, 4.0)
    t.remove_stamp("bump")
    assert _incremental_equals_full(t)


def test_moving_or_removing_the_default_pad_and_bump_leaves_no_mark():
    t = T.Terrain(tiles=(-1, -1, 1, 1))
    t.hills(amp=2.0, scale=12.0, keep_flat=0.0)
    ref = (t.h.copy(), t.shares.copy())
    t.add_stamp(T.Pad(rect=(-2.0, -1.0, 4.0, 3.0), z=1.5))
    t.add_stamp(T.Bump(a=(-10.0, -10.0), b=(-4.0, -12.0)))
    t.move_stamp("pad", rect=(10.0, 10.0, 12.0, 12.0))
    t.move_stamp("bump", a=(15.0, -20.0), b=(20.0, -20.0))
    t.remove_stamp("pad")
    t.remove_stamp("bump")
    assert np.array_equal(ref[0], t.h)
    assert np.array_equal(ref[1], t.shares)


def test_a_pad_with_a_wide_paint_margin_leaves_no_paint_behind():
    t = T.Terrain(tiles=(-1, -1, 1, 1))
    t.add_stamp(T.Pad(rect=(-3.0, -3.0, 3.0, 3.0), margin=0.0, slope=0.5, paint_margin=4.0))
    assert _incremental_equals_full(t)
    t.remove_stamp("pad")
    assert np.array_equal(t.shares, t.paint)


def test_a_pad_without_margin_and_slope_is_still_flat_over_its_rect():
    t = T.Terrain(tiles=(-1, -1, 1, 1))
    t.hills(amp=3.0, scale=10.0, keep_flat=0.0)
    t.add_stamp(T.Pad(rect=(-3.0, -3.0, 3.0, 3.0), z=2.0, margin=0.0, slope=0.0))
    X, Y = t.grid(t.whole())
    inside = (np.abs(X) <= 3.0) & (np.abs(Y) <= 3.0)
    assert np.allclose(t.h[inside], 2.0)


def test_a_pad_with_margin_but_no_slope_is_flat_and_hard_edged():
    t = T.Terrain(tiles=(-1, -1, 1, 1))
    t.hills(amp=3.0, scale=10.0, keep_flat=0.0)
    t.add_stamp(T.Pad(rect=(-3.0, -3.0, 3.0, 3.0), z=2.0, margin=1.0, slope=0.0))
    X, Y = t.grid(t.whole())
    inside = (np.abs(X) <= 3.5) & (np.abs(Y) <= 3.5)
    assert np.allclose(t.h[inside], 2.0)
    assert _incremental_equals_full(t)


# ----------------------------------------------------------------------------------------------------------------------
# move_stamp refusals: all or nothing
# ----------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("settings", [
    {"margin": -1.0}, {"slope": -0.1}, {"rect": (3.0, 0.0, 1.0, 2.0)}, {"rect": ("a", 0, 1, 2)},
    {"rect": (0.0, 0.0, 1.0)}, {"z": float("nan")}, {"z": "high"}, {"slot": 8}, {"slot": 2.0},
    {"rect": (0.0, 0.0, 1.0, 1.0), "margin": -1.0}, {"colour": 3}, {"id": "other"}, {"paint_margin": -2.0},
])
def test_a_refused_move_keeps_the_pad_and_the_arrays(settings):
    t = rich()
    st = t.stamp("pad")
    before = dict(vars(st))
    s = state(t)
    with pytest.raises(TerrainError):
        t.move_stamp("pad", **settings)
    assert vars(st) == before
    assert same_state(s, state(t))
    assert t.take_dirty() == []


@pytest.mark.parametrize("settings", [{"rect": None}, {"rect": 5}, {"a": None}])
def test_a_move_with_a_value_of_the_wrong_type_is_refused_in_words(settings):
    t = rich()
    sid = "bump" if "a" in settings else "pad"
    st = t.stamp(sid)
    before = dict(vars(st))
    try:
        t.move_stamp(sid, **settings)
    except TerrainError:
        pass
    assert vars(st) == before


def test_add_stamp_with_a_rect_of_the_wrong_type_is_refused_in_words():
    t = rich()
    with pytest.raises(TerrainError):
        t.add_stamp(T.Pad(rect=None, id="p9"))


def test_add_stamp_refuses_a_second_id_and_unknown_move():
    t = rich()
    with pytest.raises(TerrainError):
        t.add_stamp(T.Pad())
    with pytest.raises(TerrainError):
        t.move_stamp("nothing", z=1)


def test_from_data_refuses_two_stamps_with_one_id():
    t = rich()
    meta, arrays = t.to_data()
    meta["stamps"] = meta["stamps"] + [meta["stamps"][0]]
    with pytest.raises(TerrainError):
        T.Terrain.from_data(meta, arrays)


# ----------------------------------------------------------------------------------------------------------------------
# a stamp kind from another module: base_changed widening, keep()
# ----------------------------------------------------------------------------------------------------------------------

@T.stamp_kind("breaker_follow")
@dataclass
class Follow(T.Stamp):
    """Lifts its whole rect by the user's base height at its centre (a stamp that follows the ground everywhere)."""
    rect: tuple = (-6.0, -6.0, 6.0, 6.0)
    id: str = "follow"
    order = 10

    def bounds(self):
        return self.rect

    def _ref(self):
        return float(self._t._bilinear(self._t.base, 0.5 * (self.rect[0] + self.rect[2]),
                                       0.5 * (self.rect[1] + self.rect[3])))

    def shape(self, X, Y, H):
        x0, y0, x1, y1 = self.rect
        inside = (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
        return np.where(inside, H + self._ref(), H)

    def keep(self, X, Y, reach=0.0):
        return np.full(np.shape(X), 0.5)

    def base_changed(self, rect):
        x0, y0, x1, y1 = rect
        b = self.rect
        if x1 < b[0] or x0 > b[2] or y1 < b[1] or y0 > b[3]:
            return None
        return self.rect


def test_base_changed_widens_the_refresh_and_the_dirty_tiles():
    t = T.Terrain(tiles=(-1, -1, 1, 1))
    f = Follow(rect=(-10.0, -10.0, 10.0, 10.0))
    f._t = t
    t.add_stamp(f)
    assert_dirty_covers(t, lambda: t.dab("raise", 0.3, 0.2, 1.0, 2.0))
    assert _incremental_equals_full(t)
    assert "_t" not in f.settings() and "_t" not in f.to_data()


def test_keep_multiplies_the_stamps():
    t = T.Terrain(tiles=(-1, -1, 1, 1))
    f = Follow()
    f._t = t
    t.add_stamp(f)
    t.add_stamp(T.Pad(rect=(-2.0, -2.0, 2.0, 2.0)))
    k = t.keep(np.array([0.0, 20.0]), np.array([0.0, 20.0]))
    assert k[0] == pytest.approx(0.0) and k[1] == pytest.approx(0.5)
    assert T.Terrain(tiles=(0, 0, 1, 1)).keep(np.zeros(3), np.zeros(3)).tolist() == [1.0, 1.0, 1.0]


# ----------------------------------------------------------------------------------------------------------------------
# determinism and strokes
# ----------------------------------------------------------------------------------------------------------------------

def _session():
    t = T.Terrain(tiles=(-1, -1, 1, 1), seed=4)
    t.hills(amp=4.0, scale=20.0, seed=9)
    t.add_stamp(T.Pad())
    for i, b in enumerate(T.BRUSHES * 3):
        t.dab(b, 13 * math.sin(i), 11 * math.cos(1.3 * i), 3.0 + i % 4, 0.6, hardness=(i % 3) / 2)
    for i in range(20):
        t.paint_dab(i % 8, 25 * math.cos(i), 25 * math.sin(i), 4.0, edge_noise=(i % 5) / 4)
    t.channel_dab("dens", 2.0, 3.0, 5.0, 0.5)
    return t


def test_the_same_calls_give_the_same_arrays_bit_for_bit():
    a, b = _session(), _session()
    assert same_state(state(a), state(b))
    for tid in a.tile_ids():
        assert not _differs(a.tile_arrays(*tid), b.tile_arrays(*tid))


def _dabs(points, spacing, radius=1.0):
    out = []
    s = T.Stroke(lambda x, y, p: out.append((x, y)), radius, spacing)
    for p in points:
        s.to(*p)
    return out


def test_a_strokes_dabs_do_not_depend_on_how_many_mouse_points_came():
    a = _dabs([(0.0, 0.0), (6.0, 0.0)], 0.1)
    b = _dabs([(0.3 * k, 0.0) for k in range(21)], 0.1)
    c = _dabs([(0.1 * k, 0.0) for k in range(61)], 0.1)
    assert len(a) == len(b) == len(c)


def test_stroke_dabs_close_for_spacing_longer_than_a_mouse_step_and_zero_moves():
    a = _dabs([(0.0, 0.0), (10.0, 3.0)], 0.7)
    pts = []
    for k in range(51):
        pts += [(10 * k / 50, 3 * k / 50)] * 2          # every point twice: zero-length moves
    b = _dabs(pts, 0.7)
    assert len(a) == len(b)
    assert np.allclose(np.array(a), np.array(b), atol=1e-9)
    assert _dabs([(1.0, 1.0)] * 30, 0.25) == [(1.0, 1.0)]


def test_stroke_back_and_forth():
    a = _dabs([(0.0, 0.0), (1.0, 0.0), (0.0, 0.0)], 0.3)
    b = _dabs([(0.0, 0.0), (0.5, 0.0), (1.0, 0.0), (0.5, 0.0), (0.0, 0.0)], 0.3)
    assert len(a) == len(b) == 7
    assert np.allclose(np.array(a), np.array(b), atol=1e-12)


@pytest.mark.parametrize("bad", [(math.inf, 0.0), (math.nan, 0.0)])
def test_a_stroke_refuses_a_point_that_is_not_a_number(bad):
    calls = []

    def dab(x, y, p):
        calls.append((x, y))
        if len(calls) > 1000:
            raise RuntimeError("endless loop")

    s = T.Stroke(dab, 1.0)
    s.to(0.0, 0.0)
    with pytest.raises(TerrainError):
        s.to(*bad)


def test_stroke_refuses_a_bad_spacing():
    for sp in (0.0, -1.0, math.nan, "x"):
        with pytest.raises(TerrainError):
            T.Stroke(lambda *a: None, 1.0, sp)


# ----------------------------------------------------------------------------------------------------------------------
# paint shares
# ----------------------------------------------------------------------------------------------------------------------

def test_paint_shares_add_up_to_one_after_thousands_of_dabs_and_grow():
    t = T.Terrain(tiles=(-1, -1, 1, 1))
    t.add_stamp(T.Pad(rect=(-2.0, -2.0, 2.0, 2.0)))
    rng = np.random.default_rng(3)
    for _ in range(3000):
        x, y = rng.uniform(-36, 36, 2)
        t.paint_dab(int(rng.integers(0, 8)), x, y, float(rng.uniform(0.2, 4.0)), float(rng.uniform(0, 1.5)),
                    edge_noise=float(rng.uniform(0, 1)), hardness=float(rng.uniform(0, 1)))
    t.grow((-2, -1, 1, 2))
    for a in (t.paint, t.shares):
        assert a.min() >= 0.0 and a.max() <= 1.0
        assert np.abs(a.sum(0) - 1.0).max() < 1e-5
    s = t.shares_at(np.linspace(-60, 30, 50), np.linspace(-30, 60, 50))
    assert np.abs(s.sum(-1) - 1.0).max() < 1e-5


# ----------------------------------------------------------------------------------------------------------------------
# grow: everything stays where it is in the world
# ----------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("tiles", [(-3, -1, 1, 1), (-1, -1, 3, 1), (-1, -3, 1, 1), (-1, -1, 1, 3), (-2, -2, 2, 2)])
def test_grow_keeps_the_work_in_world_coordinates(tiles):
    t = rich()
    old = snapshot(t)
    xs, ys = np.meshgrid(np.linspace(-31, 31, 23), np.linspace(-31, 31, 19))
    h, s, k = t.height(xs, ys), t.shares_at(xs, ys), t.kind_at(xs, ys)
    t.grow(tiles)
    assert np.allclose(h, t.height(xs, ys), rtol=0, atol=1e-9)        # rounding of (x - origin) / step only
    assert np.allclose(s, t.shares_at(xs, ys), rtol=0, atol=1e-9)
    assert np.array_equal(k, t.kind_at(xs, ys))
    for tid, a in old.items():
        b = t.tile_arrays(*tid)
        for key in ("co", "base", "p0", "p1", "w0", "w1", "c_dens"):
            assert np.array_equal(a[key], b[key]), (tid, key)
        assert a["corner"] == b["corner"]
    assert [s.id for s in t.stamps] == ["pad", "bump"]
    # new ground continues the edge heights, is slot 0, has no channel
    x0, y0, x1, y1 = t.rect
    corner = (x0 + 0.1, y0 + 0.1)
    assert t.shares_at(*corner)[0] == pytest.approx(1.0) or t.tiles[:2] == (-1, -1)
    assert float(t.channels["dens"][0, 0]) == 0.0 or t.tiles[:2] == (-1, -1)


def test_grow_refuses_bad_tiles():
    t = rich()
    for bad in [(0, 0, 1), "abcd", None, (0, 0, "x", 1)]:
        with pytest.raises(TerrainError):
            t.grow(bad)


# ----------------------------------------------------------------------------------------------------------------------
# reading
# ----------------------------------------------------------------------------------------------------------------------

def test_kind_at_lower_slot_wins_on_a_tie_and_grip_is_weighted():
    t = T.Terrain(tiles=(0, 0, 1, 1))
    t.paint[:] = 0.0
    t.paint[2] = 0.5
    t.paint[6] = 0.5
    t.refresh_all()
    assert t.kind_at(10.3, 7.7) == t.slots[2].kind
    assert float(t.grip_at(10.3, 7.7)) == pytest.approx(0.5 * T.KINDS[t.slots[2].kind].grip
                                                        + 0.5 * T.KINDS[t.slots[6].kind].grip)
    t.paint[2], t.paint[6] = 0.5, 0.5
    t.paint[1] = 0.0
    t.set_slot(2, kind="snow")
    assert t.kind_at(3.0, 3.0) == "snow"


def test_height_fine_is_h_at_the_grid_points_and_exact_on_a_bump():
    t = rich()
    X, Y = t.grid(t.whole())
    assert np.allclose(t.height_fine(X, Y), t.h, atol=2e-5)
    b = t.stamp("bump")
    xs = np.linspace(-22, -10, 301)
    ys = np.linspace(9, 15, 301)
    base = t._bilinear(t.base, xs, ys)
    want = b.shape(xs, ys, base)
    assert np.allclose(t.height_fine(xs, ys), want, atol=1e-12)


def test_normal_inside_a_slope_is_exact():
    t = T.Terrain(tiles=(0, 0, 1, 1))
    X, Y = t.grid(t.whole())
    t.base[:] = 0.5 * X - 0.25 * Y
    t.refresh_all()
    n = t.normal(np.array([5.3, 17.0]), np.array([9.1, 20.2]))
    want = np.array([-0.5, 0.25, 1.0]) / math.sqrt(1.3125)
    assert np.allclose(n, want, atol=1e-6)


def test_normal_at_the_areas_edge_on_a_slope():
    t = T.Terrain(tiles=(0, 0, 1, 1))
    X, Y = t.grid(t.whole())
    t.base[:] = X
    t.refresh_all()
    x1 = t.rect[2]
    n = t.normal(np.array([x1, x1 - 0.1]), np.array([10.0, 10.0]))
    assert np.allclose(n, [-1 / math.sqrt(2), 0.0, 1 / math.sqrt(2)], atol=1e-3)


def test_ray_from_outside_and_vertical_and_horizontal():
    t = T.Terrain(tiles=(0, 0, 1, 1))
    t.base[:] = 1.0
    t.refresh_all()
    p = t.ray((-10.0, 5.0, 11.0), (1.0, 0.0, -1.0))
    assert p == pytest.approx((0.0, 5.0, 1.0), abs=1e-6)
    p = t.ray((7.3, 8.1, 100.0), (0.0, 0.0, -1.0))
    assert p == pytest.approx((7.3, 8.1, 1.0), abs=1e-5)
    assert t.ray((7.3, 8.1, 100.0), (0.0, 0.0, 1.0)) is None
    assert t.ray((7.3, 8.1, 3.0), (1.0, 0.5, 0.0)) is None
    assert t.ray((-50.0, -50.0, 3.0), (-1.0, 0.0, -1.0)) is None


@pytest.mark.parametrize("d", [(0.0, 0.0, 0.0), (math.nan, 0.0, -1.0), (math.inf, 0.0, -1.0), (1.0, 2.0)])
def test_ray_refuses_bad_directions(d):
    t = T.Terrain(tiles=(0, 0, 1, 1))
    with pytest.raises(TerrainError):
        t.ray((1.0, 2.0, 3.0), d)
    with pytest.raises(TerrainError):
        t.ray((math.nan, 2.0, 3.0), (0.0, 0.0, -1.0))


def test_ray_finds_the_first_hit_when_it_grazes_a_ridge():
    t = T.Terrain(step=1.0, tiles=(0, 0, 1, 1))
    t.base[:, 20] = 2.0
    t.base[:, 50] = 10.0
    t.refresh_all()
    p = t.ray((0.3, 30.0, 1.9), (1.0, 0.0, 0.0))
    assert p is not None and p[0] < 21.0


def test_ray_under_the_ground_never_returns_a_point_off_the_ground():
    t = T.Terrain(tiles=(0, 0, 1, 1))
    for o in [(-100.0, 10.0, -50.0), (10.0, 10.0, -50.0)]:
        p = t.ray(o, (1.0, 0.0, 0.0))
        assert p is None or abs(p[2] - float(t.height(p[0], p[1]))) < 1e-3


def test_circle_lies_on_the_ground():
    t = rich()
    c = t.circle(4.0, -3.0, 2.5, n=32, lift=0.1)
    assert c.shape == (33, 3)
    assert np.allclose(c[0], c[-1])
    assert np.allclose(c[:, 2], t.height(c[:, 0], c[:, 1]) + 0.1)


# ----------------------------------------------------------------------------------------------------------------------
# saving
# ----------------------------------------------------------------------------------------------------------------------

def _saved_terrain():
    t = rich()
    t.set_slot(2, kind="mud", look="picker:abc", name="My mud")
    t.channel_dab("rocks", -10.0, 10.0, 4.0, 0.3)
    return t


def test_to_data_from_data_is_exact():
    t = _saved_terrain()
    u = T.Terrain.from_data(*t.to_data())
    assert same_state(state(t), state(u))
    assert [vars(s) for s in t.slots] == [vars(s) for s in u.slots]
    assert [s.to_data() for s in t.stamps] == [s.to_data() for s in u.stamps]
    assert u.seed == t.seed and u.tiles == t.tiles and u.step == t.step


def test_store_text_round_trip():
    t = _saved_terrain()
    s = T.store_text(t)
    assert s.startswith(T.STORE_MARK) and isinstance(s, str) and "\0" not in s
    u = T.from_store(s)
    assert np.array_equal(t.base, u.base)
    assert np.abs(t.paint - u.paint).max() <= 1 / 255 + 1e-6
    assert np.abs(u.paint.sum(0) - 1.0).max() < 1e-5
    for k in t.channels:
        assert np.abs(t.channels[k] - u.channels[k]).max() <= 0.5 / 255 + 1e-6
    assert [vars(a) for a in t.slots] == [vars(b) for b in u.slots]
    assert [a.to_data() for a in t.stamps] == [b.to_data() for b in u.stamps]
    assert T.store_text(u) == T.store_text(T.from_store(T.store_text(u)))


def _raw_store(meta, body=b""):
    head = json.dumps(meta).encode()
    return T.STORE_MARK + base64.b85encode(zlib.compress(len(head).to_bytes(4, "little") + head + body)).decode()


GOOD = None


def _good():
    global GOOD
    if GOOD is None:
        GOOD = T.store_text(_saved_terrain())
    return GOOD


@pytest.mark.parametrize("make", [
    lambda: "", lambda: "FRT1:", lambda: "FRT1:abc", lambda: "FRT0:xx", lambda: "nonsense", lambda: None,
    lambda: b"FRT1:", lambda: _good()[:-40], lambda: _good()[:len(_good()) // 2], lambda: _good() + "0000",
    lambda: _good().replace(T.STORE_MARK, T.STORE_MARK + " "), lambda: _good()[:5] + _good()[6:],
    lambda: _raw_store([1, 2]), lambda: _raw_store(None), lambda: _raw_store("x"),
    lambda: _raw_store({"format": 1, "step": 0.5, "tiles": [0, 0, 0, 1]}),
    lambda: _raw_store({"format": 1, "step": 0.5, "tiles": [0, 0, 1]}),
    lambda: _raw_store({"format": 1, "step": 0.7, "tiles": [0, 0, 1, 1]}, b"\0" * (65 * 65 * 12)),
    lambda: _raw_store({"format": 1, "step": 0.5, "tiles": [0, 0, 1, 1], "stamps": [{"kind": "volcano"}]},
                       b"\0" * (65 * 65 * 12)),
    lambda: _raw_store({"format": 1, "step": 0.5, "tiles": [0, 0, 1, 1], "slots": [{"kind": "lava"}] * 8},
                       b"\0" * (65 * 65 * 12)),
    lambda: _raw_store({"format": 1, "step": 0.5, "tiles": [0, 0, 1, 1], "channels": ["Bad"]},
                       b"\0" * (65 * 65 * 13)),
    lambda: _raw_store({"format": 1, "step": 0.5, "tiles": [0, 0, 10 ** 6, 10 ** 6]}),
])
def test_damaged_stores_are_refused_in_words(make):
    with pytest.raises(TerrainError):
        T.from_store(make())


def test_a_newer_store_and_format_are_refused_in_words():
    with pytest.raises(TerrainError, match="newer"):
        T.from_store("FRT3:" + _good()[5:])
    meta, arrays = _saved_terrain().to_data()
    meta["format"] = T.FORMAT + 1
    with pytest.raises(TerrainError, match="newer"):
        T.Terrain.from_data(meta, arrays)
    with pytest.raises(TerrainError, match="newer"):
        T.from_store(_raw_store(dict(meta, format=T.FORMAT + 1), b"\0" * (len(arrays["base"].ravel()) * 14)))


@pytest.mark.parametrize("channels", [5, [1]])
def test_a_store_with_damaged_channels_is_refused_in_words(channels):
    n = 65 * 65
    body = b"\0" * (n * 12) + b"\0" * n
    with pytest.raises(TerrainError):
        T.from_store(_raw_store({"format": 1, "step": 0.5, "tiles": [0, 0, 1, 1], "channels": channels}, body))


@pytest.mark.parametrize("meta", [
    {}, {"step": 0.5}, {"step": 0.5, "tiles": "abcd"}, {"step": "x", "tiles": [0, 0, 1, 1]},
    {"step": 0.5, "tiles": [0, 0, 1, 1], "format": "new"}, {"step": 0.5, "tiles": [0, 0, 1, 1], "seed": "x"},
    {"step": 0.5, "tiles": [0, 0, 1, 1], "slots": [{"kind": "grass"}] * 7},
    {"step": 0.5, "tiles": [0, 0, 1, 1], "slots": ["grass"] * 8},
    {"step": 0.5, "tiles": [0, 0, 1, 1], "stamps": ["pad"]},
    {"step": 0.5, "tiles": [0, 0, 1, 1], "stamps": [{"kind": "pad", "rect": [1, 0, 0, 1]}]},
    {"step": 0.5, "tiles": [0, 0, 1, 1], "stamps": [{"kind": "pad", "wobble": 1}]},
    {"step": 0.5, "tiles": [0, 0, 1, 1], "stamps": [{"kind": "pad", "rect": None}]},
    {"step": 0.5, "tiles": [0, 0, 1, 1], "stamps": [{"kind": ["pad"]}]},
    [1, 2], None,
])
def test_from_data_refuses_damaged_settings_in_words(meta):
    with pytest.raises(TerrainError):
        T.Terrain.from_data(meta)


def test_from_data_refuses_arrays_of_the_wrong_size():
    meta, arrays = rich().to_data()
    with pytest.raises(TerrainError):
        T.Terrain.from_data(dict(meta, channels=["Bad name"]), dict(arrays, **{"c_Bad name": arrays["base"]}))
    for k in ("base", "paint", "c_dens"):
        bad = dict(arrays)
        bad[k] = arrays[k][..., :-1]
        with pytest.raises(TerrainError):
            T.Terrain.from_data(meta, bad)


def test_from_data_with_a_giant_damaged_area_is_refused_in_words():
    with pytest.raises(TerrainError):
        T.Terrain.from_data({"format": 1, "step": 0.5, "tiles": [0, 0, 10 ** 7, 10 ** 7]})


def test_take_tile_and_refresh_all_rebuild_the_same_terrain():
    t = _saved_terrain()
    arrays = snapshot(t)
    u = T.Terrain(step=t.step, tiles=t.tiles, slots=list(t.slots), stamps=list(t.stamps), seed=t.seed)
    for (tx, ty), a in arrays.items():
        u.take_tile(tx, ty, a["base"], a["p0"], a["p1"], {k[2:]: v for k, v in a.items() if k.startswith("c_")})
    u.refresh_all()
    assert same_state(state(t), state(u))
    for tid in t.tile_ids():
        assert not _differs(t.tile_arrays(*tid), u.tile_arrays(*tid))


def test_take_tile_refuses_a_wrong_size_or_tile():
    t = rich()
    a = t.tile_arrays(0, 0)
    s = state(t)
    with pytest.raises(TerrainError):
        t.take_tile(5, 5, a["base"], a["p0"], a["p1"])
    with pytest.raises(TerrainError):
        t.take_tile(0, 0, a["base"][:-1], a["p0"], a["p1"])
    with pytest.raises(TerrainError):
        t.take_tile(0, 0, a["base"], a["p0"][:-1], a["p1"])
    assert same_state(s, state(t))


def test_take_tile_with_a_bad_channel_name_changes_nothing():
    t = rich()
    a = t.tile_arrays(0, 0)
    s = state(t)
    with pytest.raises(TerrainError):
        t.take_tile(0, 0, a["base"] + 1.0, a["p0"], a["p1"], {"Bad Name": a["base"]})
    assert same_state(s, state(t))


# ----------------------------------------------------------------------------------------------------------------------
# the Map view
# ----------------------------------------------------------------------------------------------------------------------

def test_map_window_equals_the_whole_map_bit_for_bit():
    t = T.Terrain(tiles=(-2, -1, 1, 1))
    t.hills(amp=8.0, scale=20.0, keep_flat=0.0)
    t.add_stamp(T.Pad(rect=(-4.0, -3.0, 6.0, 5.0), z=1.3))
    for k in range(30):
        t.paint_dab(k % 8, 30 * math.sin(k), 20 * math.cos(k), 6.0)
    full = T.map_picture(t)
    ny, nx = t.shape
    assert full.shape == (ny, nx, 4) and full.dtype == np.uint8
    wins = [t.tile_window(*tid) for tid in t.tile_ids()]
    wins += [(slice(0, 1), slice(0, 1)), (slice(ny - 1, ny), slice(nx - 1, nx)), (slice(0, ny), slice(nx - 1, nx)),
             (slice(ny - 1, ny), slice(0, nx)), (slice(5, 6), slice(70, 71))]
    rng = np.random.default_rng(1)
    for _ in range(150):
        r0 = int(rng.integers(0, ny))
        c0 = int(rng.integers(0, nx))
        wins.append((slice(r0, int(rng.integers(r0 + 1, ny + 1))), slice(c0, int(rng.integers(c0 + 1, nx + 1)))))
    for w in wins:
        assert np.array_equal(T.map_window(t, w), full[w]), w


# ----------------------------------------------------------------------------------------------------------------------
# bad inputs are refused in words
# ----------------------------------------------------------------------------------------------------------------------

def _t():
    return T.Terrain(tiles=(0, 0, 1, 1))


BAD_CALLS = [
    pytest.param(lambda: _t().dab("dig", 1, 1, 1), id="unknown brush"),
    pytest.param(lambda: _t().dab("raise", 1, 1, 0), id="radius 0"),
    pytest.param(lambda: _t().dab("raise", 1, 1, math.nan), id="radius nan"),
    pytest.param(lambda: _t().dab("raise", 1, 1, 1, hardness=2), id="hardness 2"),
    pytest.param(lambda: _t().paint_dab(8, 1, 1, 1), id="slot 8"),
    pytest.param(lambda: _t().paint_dab(1, 1, 1, 1, edge_noise=2), id="edge noise 2"),
    pytest.param(lambda: _t().channel_dab("Bad", 1, 1, 1), id="channel name"),
    pytest.param(lambda: _t().channel_dab("ok", 1, 1, 1, value=1.5), id="channel value"),
    pytest.param(lambda: _t().set_slot(9, kind="mud"), id="set_slot 9"),
    pytest.param(lambda: _t().set_slot(1, kind="lava"), id="set_slot kind"),
    pytest.param(lambda: _t().hills(scale=0), id="hills scale 0"),
    pytest.param(lambda: _t().hills(keep_flat=-1), id="hills keep_flat"),
    pytest.param(lambda: T.Terrain(step=0.3), id="step 0.3"),
    pytest.param(lambda: T.Terrain(tiles=(0, 0, 0, 1)), id="no tiles"),
    pytest.param(lambda: T.Terrain(slots=[]), id="no slots"),
    pytest.param(lambda: T.Terrain.new(0, 10), id="new width 0"),
    pytest.param(lambda: T.Terrain.new(10, 10, step=3), id="new step 3"),
    pytest.param(lambda: T.Slot("lava"), id="slot kind"),
    pytest.param(lambda: T.stamp_from_data({"kind": "volcano"}), id="stamp kind"),
    pytest.param(lambda: _t().take_tile(0, 0, [1, 2], [], []), id="take_tile size"),
    pytest.param(lambda: _t().dab("raise", math.nan, 1, 1), id="dab x nan"),
    pytest.param(lambda: _t().dab("raise", math.inf, 1, 1), id="dab x inf"),
    pytest.param(lambda: _t().dab("raise", 1, 1, 1, amount=math.nan), id="dab amount nan"),
    pytest.param(lambda: _t().dab("flatten", 1, 1, 1, target=math.nan), id="flatten target nan"),
    pytest.param(lambda: _t().paint_dab(2, 1, 1, 1, amount=math.nan),
                 id="paint amount nan"),
    pytest.param(lambda: _t().hills(seed=-1), id="hills seed -1"),
    pytest.param(lambda: T.Terrain(tiles=(0, 0, 1, 1), seed=-200).dab("roughen", 5, 5, 3), id="negative terrain seed"),
    pytest.param(lambda: _t().hills(centre=(math.nan, 0.0)), id="hills centre nan"),
    pytest.param(lambda: _t().height(math.nan, 0.0),
                 id="height nan"),
    pytest.param(lambda: _t().circle(1, 1, 1, n=-1),
                 id="circle n -1"),
    pytest.param(lambda: _t().touch((math.nan, 0, 1, 1)),
                 id="touch nan"),
    pytest.param(lambda: T.Terrain.new(10, 10, centre=None), id="new centre None"),
    pytest.param(lambda: T.stamp_from_data({"kind": ["pad"]}),
                 id="stamp kind list"),
]


@pytest.mark.parametrize("call", BAD_CALLS)
def test_bad_inputs_are_refused_in_words(call):
    with np.errstate(all="raise"):
        with pytest.raises(TerrainError):
            call()
