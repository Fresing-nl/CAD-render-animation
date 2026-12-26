"""Task 0692 (0667 cranes #7): a crane standing still beside a big model walked every object of the project again at
each redraw (an orbit of the view, a hover over the panel) – ~280 ms a pass at 25k objects, three passes a redraw with
the drawing on the ground. Now a live look keeps the last pass while nothing changed since; a change – a part moved, a
part hidden, a frame change, a kind marked – is still seen at the next look. Blender as a Python module."""

from __future__ import annotations

import os
import time

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402

GAP = 0.15                                     # s between two redraws: more than lifting_zones.SAME_LOOK


@pytest.fixture(scope="module")
def project():
    os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    from fresing_render.blender import lifting as BL, lifting_zones as LZ, workspaces
    from fresing_render.pccheck import lift_drag as D
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    BL.forget()
    c = D.place_crane(bpy.context, "AT-40")
    D.make_beside(sc, placed=300, unique=40)
    LZ.DEFER[0] = True                         # as in the app's window
    yield sc, c
    LZ.DEFER[0] = None
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _redraws(sc, n: int = 4) -> int:
    """``n`` redraws of the 3D view with the crane still (the hook bar's rows and the drawing on the ground): the
    passes over the project they made."""
    from fresing_render.blender import lifting_path as LP, lifting_zones as LZ
    w0 = LZ.COUNT["walk"]
    for _ in range(n):
        time.sleep(GAP)
        LP.forget_live()                       # each redraw asks again, as after the live rows' time
        LP.bar_numbers(sc)
        LZ.drawing(sc)
    return LZ.COUNT["walk"] - w0


def _settled(sc):
    from fresing_render.blender import lifting_path as LP, lifting_zones as LZ
    LZ.forget()
    LP.forget()
    LP.bar_numbers(sc)
    LZ.drawing(sc)


@pytest.mark.parametrize("ground", [False, True])
def test_a_still_crane_does_not_walk_the_project_at_each_redraw(project, ground):
    from fresing_render.blender import lifting as BL
    sc, c = project
    BL.plan(sc).show_ground = ground
    _settled(sc)
    assert _redraws(sc) == 0                   # before: one pass a redraw (off), three (on)
    BL.plan(sc).show_ground = False


def test_a_part_moved_beside_a_still_crane_is_seen(project):
    from fresing_render.blender import lifting_zones as LZ
    sc, c = project
    _settled(sc)
    with LZ.live_look():
        fp0 = LZ.fingerprint(sc, c, None)
    time.sleep(GAP)
    ob = next(o for o in sc.objects if o.name.startswith("ENGINE PART"))
    ob.location.z += 0.5
    bpy.context.view_layer.update()
    with LZ.live_look():
        fp1 = LZ.fingerprint(sc, c, None)
    ob.location.z -= 0.5
    bpy.context.view_layer.update()
    assert fp1 != fp0
    assert _redraws(sc, 2) <= 1                # the move back: one pass, then still again


def test_a_part_hidden_beside_a_still_crane_is_seen(project):
    from fresing_render.blender import lifting_zones as LZ
    sc, c = project
    _settled(sc)
    with LZ.live_look():
        fp0 = LZ.fingerprint(sc, c, None)
    time.sleep(GAP)
    ob = next(o for o in sc.objects if o.name.startswith("ENGINE PART"))
    ob.hide_set(True)                          # the eye: a scene update only
    bpy.context.view_layer.update()
    with LZ.live_look():
        fp1 = LZ.fingerprint(sc, c, None)
    ob.hide_set(False)
    bpy.context.view_layer.update()
    assert fp1 != fp0


def test_a_kind_marked_beside_a_still_crane_is_seen(project):
    from fresing_render.blender import lifting_zones as LZ
    sc, c = project
    _settled(sc)
    with LZ.live_look():
        k0 = LZ.fingerprint(sc, c, None)[2]
    time.sleep(GAP)
    ob = next(o for o in sc.objects if o.name.startswith("ENGINE PART"))
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    with bpy.context.temp_override(selected_objects=[ob]):
        assert bpy.ops.fresing.lifting_clear_kind(kind="power") == {"FINISHED"}     # Mark as … (a custom property)
    with LZ.live_look():
        k1 = LZ.fingerprint(sc, c, None)[2]
    with bpy.context.temp_override(selected_objects=[ob]):
        bpy.ops.fresing.lifting_clear_kind(kind="AUTO")
    assert k1 != k0


def test_a_frame_change_counts_as_a_change(project):
    from fresing_render.blender import lifting_zones as LZ
    sc, c = project
    g0 = LZ._GEN[0]
    sc.frame_set(sc.frame_current + 1)
    sc.frame_set(sc.frame_current - 1)
    assert LZ._GEN[0] > g0


def test_the_pass_time_is_taken_after_the_walk(project, monkeypatch):
    """On a big model one pass takes longer than SAME_LOOK: its time was taken before the walk, so the next ask inside
    the same redraw walked again."""
    from fresing_render.blender import lifting_zones as LZ
    sc, c = project
    real = LZ._walk

    def slow(*scene):
        time.sleep(LZ.SAME_LOOK + 0.05)
        return real(*scene)
    monkeypatch.setattr(LZ, "_walk", slow)
    LZ.forget()
    w0 = LZ.COUNT["walk"]
    with LZ.live_look():
        LZ.fingerprint(sc, c, None)
        LZ._GEN[0] += 1                        # even with something changed meanwhile: one look, one pass
        LZ.fingerprint(sc, c, None)
    assert LZ.COUNT["walk"] == w0 + 1
