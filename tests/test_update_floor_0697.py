"""Task 0697 (0667 row F): the fields a drag or a slider sets have no ``update=`` – a property with ``update=`` makes
Blender 5.2.3 re-evaluate the whole scene at every set (CLAUDE.md §8, task 0498: ~150–250 ms at 25k objects). The
fields keep their stored names and their callbacks still run (from the setter). Also anim #17: the Explode to view
step's piece count is not the screw's key count.

Blender as a Python module. The timing at 25,000 objects (one shared mesh) is the 0667 proofs' file
(``tasks/0667/anim/proofs/drag_step_cost.py``, ``tasks/0667/lead/proofs/row_field_cost.py``)."""

import os
import statistics
import time

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, lead_motions, ops_anim_bars, ops_import, xviews  # noqa: E402
from fresing_render.core import anim_bars as bars_core  # noqa: E402
from fresing_render.core import lead_motions as lead_core  # noqa: E402

HERE = os.path.dirname(__file__)
SEQ = os.path.join(HERE, "data", "test_sequence.step")
N_BIG = 25000

# (class, field) -> a value to set: every field this task moved from update= to get / set
FIELDS = {
    ("FRLeadRow", "joint"): "J",
    ("FRLeadRow", "start"): 20.0,
    ("FRLeadRow", "end"): 80.0,
    ("FRLeadRow", "easing"): "LINEAR",
    ("FRLeadRow", "kind"): "LEAD",
    ("FRLeadRow", "child"): "Child",
    ("FRLeadRow", "child_from"): 10.0,
    ("FRLeadRow", "child_to"): 60.0,
    ("FRAnimBlock", "start"): 1.5,
    ("FRAnimBlock", "duration"): 3.5,
    ("FRAnimBlock", "xview_from"): 10.0,
    ("FRAnimBlock", "xview_to"): 70.0,
    ("FRExplodedView", "trail_width"): 2.5,
    ("FRExplodedView", "trail_colour"): (0.5, 0.25, 0.75),
}


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def _fresh(n=0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    if n:
        me = bpy.data.meshes.new("tri")
        me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
        coll = bpy.data.collections.new("parts")
        sc.collection.children.link(coll)
        for i in range(n):
            coll.objects.link(bpy.data.objects.new(f"P{i}", me))
    return sc


def _owners(sc):
    """One item of each class: a lead row, an animation step (Camera), an exploded view."""
    lead_motions.add(sc, "Child", [lead_core.Row("", 0.0, 1.0)])
    lm = lead_motions.add(sc, "Set up")
    row = lm.rows.add()
    a = sc.fresing.animations.add()
    a.name = "A"
    for k in range(3):
        b = a.blocks.add()
        b.kind = "CAMERA"
        b.start_rule = "AFTER" if k else "AT"
        b.duration = 2.0
    v = sc.fresing.exploded_views.add()
    v.name = "V"
    bpy.context.view_layer.update()
    return {"FRLeadRow": row, "FRAnimBlock": a.blocks[0], "FRExplodedView": v}, a


def test_a_set_tags_no_scene_update():
    """The fault: each of these fields had ``update=``, so every set made Blender update the scene (a depsgraph update
    the next redraw pays for: the whole scene's floor on a big model). Now a set updates nothing."""
    sc = _fresh()
    items, _a = _owners(sc)
    calls = []

    def seen(scene, depsgraph):
        calls.append(1)

    bpy.app.handlers.depsgraph_update_post.append(seen)
    try:
        for (cls, field), value in FIELDS.items():
            bpy.context.view_layer.update()
            calls.clear()
            setattr(items[cls], field, value)
            bpy.context.view_layer.update()
            assert not calls, f"{cls}.{field}: a set made a scene update"
    finally:
        bpy.app.handlers.depsgraph_update_post.remove(seen)


def test_values_defaults_clamps_and_saved_names(tmp_path):
    sc = _fresh()
    items, _a = _owners(sc)
    # defaults as before (tests/data/compat/fields.json holds them)
    assert items["FRLeadRow"].end == 100.0 and items["FRLeadRow"].kind == "JOINT"
    assert items["FRLeadRow"].easing == "SMOOTH" and items["FRLeadRow"].child_to == 100.0
    assert items["FRAnimBlock"].xview_to == 100.0
    assert items["FRExplodedView"].trail_width == pytest.approx(1.0)
    assert tuple(items["FRExplodedView"].trail_colour) == pytest.approx((0.278, 0.608, 0.161))
    for (cls, field), value in FIELDS.items():
        setattr(items[cls], field, value)
    # clamped as the old hard limits did
    items["FRLeadRow"].child_to = 150.0
    items["FRAnimBlock"].duration = -1.0
    items["FRExplodedView"].trail_width = 0.0
    assert items["FRLeadRow"].child_to == 100.0
    assert items["FRAnimBlock"].duration == 0.0
    assert items["FRExplodedView"].trail_width == pytest.approx(0.3)
    items["FRLeadRow"].child_to = 60.0
    items["FRAnimBlock"].duration = 3.5
    items["FRExplodedView"].trail_width = 2.5
    # stored under the field's own name (what a project of an older version holds)
    assert items["FRLeadRow"]["kind"] == 1 and items["FRLeadRow"]["child"] == "Child"
    assert items["FRAnimBlock"]["start"] == pytest.approx(1.5)
    path = str(tmp_path / "floor.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    back = {"FRLeadRow": sc.fresing.lead_motions["Set up"].rows[0],
            "FRAnimBlock": sc.fresing.animations["A"].blocks[0], "FRExplodedView": sc.fresing.exploded_views["V"]}
    for (cls, field), value in FIELDS.items():
        got = getattr(back[cls], field)
        if isinstance(value, tuple):
            assert tuple(got) == pytest.approx(value), (cls, field)
        else:
            assert got == pytest.approx(value) if isinstance(value, float) else got == value, (cls, field)


def test_the_callbacks_still_run():
    sc = _fresh()
    items, a = _owners(sc)
    seen = []
    old_t, old_r = animation.timing_changed, lead_motions.row_changed
    animation.timing_changed = lambda scene, b: seen.append(("timing", b.path_from_id()))
    lead_motions.row_changed = lambda row: seen.append(("row", row.path_from_id()))
    try:
        items["FRAnimBlock"].start = 0.5
        items["FRAnimBlock"].xview_to = 40.0
        items["FRLeadRow"].child_from = 5.0
        items["FRLeadRow"].kind = "LEAD"
    finally:
        animation.timing_changed, lead_motions.row_changed = old_t, old_r
    assert [s[0] for s in seen] == ["timing", "timing", "row", "row"]


def _median_ms(fn, n=11):
    out = []
    for i in range(n):
        t0 = time.perf_counter()
        fn(i)
        bpy.context.view_layer.update()
        out.append((time.perf_counter() - t0) * 1000.0)
    return statistics.median(out)


def test_one_drag_step_costs_no_scene_update_at_25k():
    """0667: 158–244 ms a step at 25k objects before (0480d's bar drag, the step's From / To %, the trail Width and
    colour, a lead row's From / To); the raw write is 0.0 ms. Now each stays far below a whole-scene update."""
    sc = _fresh(N_BIG)
    items, a = _owners(sc)
    xb = a.blocks.add()
    xb.kind = "XVIEW"
    xb.xview = "V"
    bpy.context.view_layer.update()
    d = ops_anim_bars.Drag(sc, a, 0, bars_core.BODY, 100.0)
    d2 = ops_anim_bars.Drag(sc, a, 2, bars_core.END, 100.0)
    v, row = items["FRExplodedView"], items["FRLeadRow"]
    times = {
        "bar drag (move)": _median_ms(lambda i: d.to(20.0 + 10.0 * i)),
        "bar drag (stretch)": _median_ms(lambda i: d2.to(20.0 + 10.0 * i)),
        "step's To %": _median_ms(lambda i: setattr(xb, "xview_to", 50.0 + i)),
        "trail Width": _median_ms(lambda i: setattr(v, "trail_width", 1.0 + 0.05 * i)),
        "trail colour": _median_ms(lambda i: setattr(v, "trail_colour", (0.2 + 0.02 * i, 0.6, 0.16))),
        "lead row From": _median_ms(lambda i: setattr(row, "child_from", float(i))),
        "lead row Starts at": _median_ms(lambda i: setattr(row, "start", float(i))),
    }
    print(f"\n{N_BIG} objects:",
          ", ".join(f"{k} {t:.1f} ms" for k, t in times.items()))
    for k, t in times.items():
        assert t < 15.0, f"{k}: {t:.1f} ms a step at {N_BIG} objects"


def test_xview_pieces_counts_pieces_not_keys():
    """0667 anim #17: a realistic take-apart turns its screws out; XVIEW_STATS["pieces"] said 65 where 11 objects
    were keyed (the screw's key count took the piece counter)."""
    sc = _fresh()
    xviews._on_load()
    assert bpy.ops.fresing.import_step(filepath=SEQ, quality="draft") == {"FINISHED"}
    unit = next(o for o in sc.objects if o.get("fr_name") == "SPINDLE.UNIT")
    v = sc.fresing.exploded_views.add()
    v.name, v.target, v.kind = "Take apart", unit["fr_uid"], "REALISTIC"
    a = sc.fresing.animations.add()
    a.name = "Play"
    b = a.blocks.add()
    b.kind, b.xview, b.start, b.duration = "XVIEW", v.name, 0.0, 4.0
    animation.bake(sc, a)
    keyed = [o for o in sc.objects if o.get("fr_kind") in ("part", "assembly")
             and o.animation_data is not None and o.animation_data.action is not None]
    assert keyed
    assert animation.XVIEW_STATS.get("pieces") == len(keyed)
