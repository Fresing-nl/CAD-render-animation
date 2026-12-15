"""Task 0696 (review 0667 anim #1/7, #14, #16; study 0669 G3): exploded views × the Client view, Duplicate, the
unscrew's thread diameter, and a Build's reset that has nothing to put back."""
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import ops_import, states, workspaces, xview_client, xviews  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CRANE = os.path.join(ROOT, "tests", "data", "test_crane_a.step")
SEQ = os.path.join(ROOT, "tests", "data", "test_sequence.step")


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    try:
        workspaces.switch(bpy.context.scene, "All functions")
    finally:
        ops_import.use_cache_root(None)
        fresing_render.unregister()


def _fresh(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    xviews._on_load()
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    return sc


def _places(sc):
    bpy.context.view_layer.update()
    return {o.get("fr_uid"): np.array(o.matrix_world) for o in sc.objects if o.get("fr_kind") in ("part", "assembly")}


def _worst(a, b):
    return max(float(np.abs(a[k] - b[k]).max()) for k in a)


def test_use_scene_in_the_client_view_shows_the_scenes_view(tmp_path):
    """#1/7: Use scene under the lock showed the ACTIVE view at the scene's % (1.30 m off), not the scene's view."""
    sc = _fresh(CRANE)
    sc.fresing.out_folder = str(tmp_path)
    workspaces.switch(sc, "All functions")
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}               # A: Levels
    assert bpy.ops.fresing.xv_new() == {"FINISHED"}
    vb = xviews.active_view(sc)
    vb.kind = "RADIAL"
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}               # B: Radial
    xviews.show_view(sc, vb, 0.6)
    b60 = _places(sc)
    states.save_shot(sc, "B at 60")
    va = sc.fresing.exploded_views[0]
    xviews.show_view(sc, va, 0.6)
    a60 = _places(sc)
    assert _worst(a60, b60) > 0.1                                      # the two views differ
    xviews.show_view(sc, va, 0.0)
    xviews.reset(sc)
    cad = _places(sc)
    index = sc.fresing.exploded_views_index
    workspaces.switch(sc, "Client view")
    try:
        assert xviews.locked(sc)
        states.apply_shot(sc, "B at 60")
        assert _worst(_places(sc), b60) < 1e-4                         # the scene's view stands
        assert sc.fresing.exploded_views_index == index                # nothing of the project changed
    finally:
        workspaces.switch(sc, "All functions")
    assert not xview_client.SNAP
    assert _worst(_places(sc), cad) < 1e-4                             # the lock off: back as it stood before


def test_duplicate_copies_trail_lines_and_unscrew():
    """#14: Duplicate dropped the trail lines and the Unscrew choice."""
    sc = _fresh(SEQ)
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}
    v = xviews.active_view(sc)
    v.kind = "REALISTIC"
    v.trail, v.trail_dashed, v.trail_width, v.trail_colour = True, True, 2.5, (1.0, 0.0, 0.0)
    v.unscrew_mode = "OFF"
    n_rows = len(v.parts)
    assert bpy.ops.fresing.xv_duplicate() == {"FINISHED"}
    c = sc.fresing.exploded_views[-1]
    v = sc.fresing.exploded_views[0]
    assert c.name == v.name + " copy"
    assert (c.kind, c.target, c.trail, c.trail_dashed, c.unscrew_mode) == (v.kind, v.target, True, True, "OFF")
    assert c.trail_width == pytest.approx(2.5) and tuple(c.trail_colour) == pytest.approx((1.0, 0.0, 0.0))
    assert len(c.parts) == n_rows
    for p, q in zip(v.parts, c.parts):
        assert (q.uid, q.keep, q.order_only, q.together, q.win_set) == (p.uid, p.keep, p.order_only, p.together,
                                                                       p.win_set)
        assert tuple(q.offset) == pytest.approx(tuple(p.offset))


def test_thread_diameter_is_the_fasteners_own_not_its_head():
    """#16: the 'thread diameter' was the line's largest radius – an M8 cap screw read 13 mm (its head), a KM 5 locknut
    38 mm."""
    sc = _fresh(SEQ)
    got = {}
    for o in sc.objects:
        n = o.get("fr_name") or ""
        if o.type != "MESH" or n in got or n not in ("ISO 4762 M8x30", "SKF KM 5 Locknut M25x1.5"):
            continue
        a = xviews.axis_of(o)
        assert a is not None
        got[n] = xviews._measure(o, a)[1]
    assert got["ISO 4762 M8x30"] == pytest.approx(0.008, abs=2e-4)
    assert got["SKF KM 5 Locknut M25x1.5"] == pytest.approx(0.025, abs=2e-4)


def test_reset_with_nothing_moved_builds_no_model(monkeypatch):
    """G3 (study 0669): every Build calls ``reset``, which made the model of the whole project (1.7 s at 100k objects)
    when no view had moved anything."""
    sc = _fresh(SEQ)
    xviews.reset(sc)
    assert not xviews._S["touched"]

    def no_model(_scene):
        raise AssertionError("reset made the model with nothing to put back")

    monkeypatch.setattr(xviews, "model", no_model)
    assert xviews.reset(sc) == 0
