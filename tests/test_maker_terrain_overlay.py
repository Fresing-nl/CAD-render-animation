"""Task 0732: a terrain stroke on a big model is drawn over the view and written when the mouse stops.

The finished ground is the same number for number as a stroke written at every move, for every brush, in the core and in
the tiles; when the overlay takes over; the pause; what ends a stroke from outside (removed, an undo, another project,
the window closed). The view itself and Blender's own undo: ``tools/ui_test_maker_terrain.py``. Blender as a module."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    from fresing_render.blender import ops_panels
    V()._COST.clear()
    steps = []
    monkeypatch.setattr(ops_panels, "undo_step", lambda msg: steps.append(msg))
    yield steps
    V()._close()
    O()._TOOL.update(op=None, ring=None, stroking=False)


def M():
    from fresing_render.blender import maker_terrain
    return maker_terrain


def O():
    from fresing_render.blender import ops_maker_terrain
    return ops_maker_terrain


def V():
    from fresing_render.blender import maker_terrain_overlay
    return maker_terrain_overlay


def _ground():
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    t = M().make(sc, 100.0, 100.0, 0.5)
    M().hills(sc, 3.0, 20.0, 5, 0.0)
    sc.fresing.maker.outdoor.slot = 2
    return sc, t


def _tiles(sc) -> dict:
    """What every tile's mesh holds."""
    out = {}
    for ob in M().tiles(sc):
        me, got = ob.data, []
        for name, prop, k in (("position", "vector", 3), ("custom_normal", "vector", 3), ("fr_tb", "value", 1),
                              ("fr_tw0", "color", 4), ("fr_tw1", "color", 4), ("fr_tp0", "color", 4),
                              ("fr_tp1", "color", 4)):
            a = np.empty(len(me.vertices) * k, np.float32)
            me.attributes[name].data.foreach_get(prop, a)
            got.append(a)
        out[tuple(ob[M().TAG])] = np.concatenate(got)
    return out


def _same(a: dict, b: dict) -> bool:
    return a.keys() == b.keys() and all(np.array_equal(a[k], b[k]) for k in a)


PATH = [(-20.0 + 3.0 * i, 4.0 + 1.5 * i) for i in range(12)]          # across tile borders


@pytest.mark.parametrize("brush", ["RAISE", "LOWER", "SMOOTH", "FLATTEN", "ROUGHEN", "RESET", "PAINT", "ERASE"])
def test_the_finished_ground_is_the_live_strokes_number_for_number(brush):
    got = []
    for live in (True, False):
        sc, t = _ground()
        O().brush_stroke(sc, [(x, y + 3.0) for x, y in PATH], brush="PAINT")      # something to erase
        start = _tiles(sc)
        pa = O().painter(sc, t, brush, 6.0, 0.7, press=PATH[0])
        w = O().writing(sc, t, brush, live)
        for i, (x, y) in enumerate(PATH):
            before = _tiles(sc)
            w.point(lambda: pa.stroke.to(x, y, 1.0), (x, y))
            assert _same(before, _tiles(sc)) != live                              # written at once, or not at all
            if i == 5 and not live:
                w.moved -= 1.0                                                     # the mouse rested
                assert w.tick() and not w.pending and not w.skin.parts
        w.end()
        assert not t.dirty and V()._S["writing"] is None
        got.append((t.base.copy(), t.h.copy(), t.paint.copy(), t.shares.copy(), _tiles(sc)))
        assert not _same(start, got[-1][4])
    a, b = got
    assert all(np.array_equal(x, y) for x, y in zip(a[:4], b[:4])) and _same(a[4], b[4])


def test_the_first_write_decides_and_the_next_stroke_remembers(monkeypatch):
    sc, t = _ground()
    slow = [True]

    class Layer:                                          # a scene whose update takes 80 ms, then none
        def update(self):
            clock[0] += 0.08 if slow[0] else 0.0

    clock = [0.0]
    monkeypatch.setattr(V(), "time", SimpleNamespace(perf_counter=lambda: clock[0], monotonic=lambda: clock[0]))
    monkeypatch.setattr(V(), "bpy", SimpleNamespace(context=SimpleNamespace(view_layer=Layer()), app=bpy.app))
    writes = []
    real = M().update
    monkeypatch.setattr(M(), "update", lambda s: writes.append(1) or real(s))

    def stroke(y):
        w = O().writing(sc, t, "RAISE")
        pa = O().painter(sc, t, "RAISE", 4.0, 0.5)
        n, how = len(writes), []
        for x in (0.0, 2.0, 4.0, 6.0):
            how.append(w.skin is not None)
            w.point(lambda: pa.stroke.to(x, y, 1.0), (x, y))
        during = len(writes) - n
        w.end()
        return how, during

    assert stroke(0.0) == ([False, True, True, True], 1)      # the first write was slow: the overlay from then on
    assert stroke(5.0) == ([True] * 4, 0)                     # known: the next stroke waits for nothing
    slow[0] = False
    assert stroke(10.0)[1] == 0                               # its write at the end was quick …
    assert stroke(15.0) == ([False] * 4, 4)                   # … so the one after it is written at every move again


def test_the_pause_counts_from_the_last_real_move(monkeypatch):
    sc, t = _ground()
    clock = [10.0]
    monkeypatch.setattr(V().time, "monotonic", lambda: clock[0])
    w = O().writing(sc, t, "RAISE", live=False)
    assert not w.tick()                                       # nothing to write yet
    w.point(lambda: t.dab("raise", 0, 0, 4.0, 0.5), (0.0, 0.0))
    clock[0] += 0.2
    w.point(lambda: 0, (0.0, 0.0))                            # an event, but the mouse did not move
    assert not w.tick()
    clock[0] += 0.06
    assert w.tick() and not w.tick()                          # written once
    w.close()


def test_the_skin_shows_only_what_differs():
    sc, t = _ground()
    w = O().writing(sc, t, "RAISE", live=False)
    w.point(lambda: t.dab("raise", 10.0, 10.0, 4.0, 0.5), 0)
    parts = {k: p for k, p in w.skin.parts.items() if p is not None}
    assert parts and set(w.skin.parts) <= t.dirty
    for pos, col, above, below in parts.values():
        assert len(above) and not len(below)
        used = pos[np.unique(above)]
        assert np.hypot(used[:, 0] - 10.0, used[:, 1] - 10.0).max() < 4.0 + 2 * t.step
        assert np.allclose(used[:, 2], t.height(used[:, 0], used[:, 1]), atol=1e-4)
        assert 0.0 <= col.min() and col.max() <= 1.0 and col[:, 3].max() <= V().ALPHA + 1e-6
    w.close()
    w = O().writing(sc, t, "LOWER", live=False)
    w.point(lambda: t.dab("lower", -10.0, 10.0, 4.0, 0.5), 0)
    assert sum(len(p[3]) for p in w.skin.parts.values() if p) and not sum(len(p[2]) for p in w.skin.parts.values() if p)
    w.close()
    w = O().writing(sc, t, "PAINT", live=False)               # paint: the ground kind's own colour
    w.point(lambda: t.paint_dab(2, 10.0, -10.0, 4.0, 1.0), 0)
    want = V()._srgb(M().slot_colour(sc, 2)[:3])
    best = min((p for p in w.skin.parts.values() if p), key=lambda p: np.hypot(p[0][:, 0] - 10, p[0][:, 1] + 10).min())
    i = int(np.argmin(np.hypot(best[0][:, 0] - 10.0, best[0][:, 1] + 10.0)))
    assert np.allclose(best[1][i, :3], want, atol=0.02) and best[1][i, 3] > 0.8
    w.close()


# ------------------------------------------------------------------------------------------------- the brush tool

class _Area:
    spaces = SimpleNamespace(active=SimpleNamespace())

    def as_pointer(self):
        return 1


def _tool():
    B = O().FRESING_OT_terrain_brush

    class Fake:
        _ray = staticmethod(lambda ev: ev.ray)
        _finish, _end_stroke, _tick_timer, modal, cancel = B._finish, B._end_stroke, B._tick_timer, B.modal, B.cancel
        _area, _painter, _writing, _timer, _end_asked = _Area(), None, None, None, False

    return Fake()


def _ev(kind, value="PRESS", at=None):
    ray = ((at[0], at[1], 200.0), (0.0, 0.0, -1.0)) if at is not None else None
    return SimpleNamespace(type=kind, value=value, ctrl=False, shift=False, pressure=1.0, ray=ray)


class _WM:
    def __init__(self):
        self.timers = []

    def event_timer_add(self, s, window=None):
        self.timers.append(s)
        return s

    def event_timer_remove(self, tm):
        self.timers.remove(tm)


def _big_stroke():
    """A stroke under way on a model known to be big: pressed and moved twice."""
    sc, t = _ground()
    V()._COST[sc.session_uid] = 900.0
    sc.fresing.maker.outdoor.brush = "RAISE"
    op, ctx = _tool(), SimpleNamespace(scene=sc, window=None, window_manager=_WM())
    was = _tiles(sc)
    op.modal(ctx, _ev("LEFTMOUSE", at=(0.0, 0.0)))
    for x in (4.0, 8.0):
        op.modal(ctx, _ev("MOUSEMOVE", "NOTHING", at=(x, 0.0)))
    assert _same(was, _tiles(sc)) and op._writing.pending and len(ctx.window_manager.timers) == 1
    return sc, t, op, ctx, was


@pytest.mark.parametrize("last", ["LEFTMOUSE", "ESC", "RIGHTMOUSE"])
def test_the_tool_writes_on_a_pause_and_at_the_end_with_one_step(clean, last):
    sc, t, op, ctx, was = _big_stroke()
    assert op.modal(ctx, _ev("TIMER", "NOTHING")) == {"PASS_THROUGH"}
    op._writing.moved -= 1.0
    op.modal(ctx, _ev("TIMER", "NOTHING"))
    mid = _tiles(sc)
    assert not _same(was, mid) and not clean                              # written, no step yet
    op.modal(ctx, _ev("MOUSEMOVE", "NOTHING", at=(12.0, 0.0)))
    assert _same(mid, _tiles(sc))
    op.modal(ctx, _ev(last, "RELEASE" if last == "LEFTMOUSE" else "PRESS", at=(12.0, 0.0)))
    assert not _same(mid, _tiles(sc)) and clean == ["Terrain stroke"]
    assert not t.dirty and not ctx.window_manager.timers and V()._S["writing"] is None
    assert not O()._TOOL["stroking"]


def test_the_terrain_removed_during_a_stroke(clean):
    sc, t, op, ctx, was = _big_stroke()
    M().remove(sc)
    assert op.modal(ctx, _ev("MOUSEMOVE", "NOTHING", at=(9.0, 0.0))) == {"CANCELLED"}
    assert not clean and V()._S["writing"] is None and not ctx.window_manager.timers and not O()._TOOL["stroking"]


@pytest.mark.parametrize("brush", ["RAISE", "PAINT"])
def test_an_undo_during_a_stroke_leaves_no_half_written_ground(clean, brush):
    sc, t = _ground()
    was, base, paint = _tiles(sc), t.base.copy(), t.paint.copy()
    w = O().writing(sc, t, brush, live=False)
    pa = O().painter(sc, t, brush, 6.0, 0.7)
    for i, (x, y) in enumerate(PATH):
        w.point(lambda: pa.stroke.to(x, y, 1.0), (x, y))
        if i == 6:
            w.write()
    assert not _same(was, _tiles(sc))
    assert V()._undo_pre in bpy.app.handlers.undo_pre and V()._undo_pre in bpy.app.handlers.redo_pre
    V()._undo_pre()
    assert _same(was, _tiles(sc)) and np.array_equal(t.base, base) and np.array_equal(t.paint, paint)
    assert w.dead and w.skin is None
    O()._stroke_done(sc, pa, w)
    assert not clean and _same(was, _tiles(sc)) and V()._undo_pre not in bpy.app.handlers.undo_pre


def test_another_project_during_a_stroke(clean):
    sc, t, op, ctx, was = _big_stroke()
    w, pa = op._writing, op._painter
    bpy.ops.wm.read_homefile(use_empty=True)
    assert w.dead and w.skin is None and w.gone()
    O()._stroke_done(w.scene, pa, w)                                       # what a late end would do: nothing
    assert not clean and V()._S["writing"] is None


def test_the_window_closed_during_a_stroke(clean, monkeypatch):
    sc, t, op, ctx, was = _big_stroke()
    later = []
    reg = SimpleNamespace(register=lambda fn, first_interval=0.0: later.append(fn))
    monkeypatch.setattr(O(), "_timers", lambda: reg)
    op.cancel(ctx)
    assert V()._S["writing"].hidden and _same(was, _tiles(sc)) and not clean    # nothing written while it closes
    assert later[0]() is None
    assert not _same(was, _tiles(sc)) and clean == ["Terrain stroke"] and V()._S["writing"] is None


def test_timed_stroke_tells_the_points_from_the_write():
    sc, _t = _ground()
    a = O().timed_stroke(sc, PATH, brush="RAISE", radius=6.0, live=False)
    assert a.dabs > 5 and 0 < a.point <= a.worst and a.write > 0 and not a.live
    b = O().timed_stroke(sc, PATH, brush="RAISE", radius=6.0)
    assert b.live and b.dabs == a.dabs                                     # a small model stays live
