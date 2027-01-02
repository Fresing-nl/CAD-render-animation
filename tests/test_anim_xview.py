"""Playing an exploded view (task 0480f, picks P1 + S1) in Blender as a Python module: the step "Explode to <view>"
from % to %, Back to CAD after it, a view that is gone or renamed, a saved scene with a view at a %, the Start scene
label, the turntable with a view, an Assembly sequence that ends in a view, and Build with a view shown in the window.
Model: ``test_sequence.step`` (the spindle unit). The pure parts: ``tests/test_xview_play.py``."""

import json
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, ops_import, sequence, states, turntable, xviews  # noqa: E402

HERE = os.path.dirname(__file__)
SEQ = os.path.join(HERE, "data", "test_sequence.step")
UNIT = "SPINDLE.UNIT"


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def load():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    xviews._on_load()
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=SEQ, quality="draft") == {"FINISHED"}
    return sc


def ob(sc, name):
    return next(o for o in sc.objects if o.get("fr_name") == name)


def places(sc):
    bpy.context.view_layer.update()
    return {o.get("fr_uid"): np.array(o.matrix_world) for o in sc.objects if o.get("fr_kind") in ("part", "assembly")}


def worst(a, b):
    return max(float(np.abs(a[k] - b[k]).max()) for k in a)


def make_view(sc, name="Spindle apart"):
    """A view of the spindle unit along its stack, made as the window's Explode makes it; then together again."""
    u = ob(sc, UNIT)
    v = sc.fresing.exploded_views.add()
    v.name = name
    v.target, v.kind, v.spread = u["fr_uid"], "STACK", 1.0
    xviews._S["quiet"] = True
    sc.fresing.exploded_views_index = len(sc.fresing.exploded_views) - 1
    xviews._S["quiet"] = False
    xviews.explode(sc, v)
    exploded = places(sc)
    xviews.reset(sc)
    return v, exploded


def view_places(sc, v, shown):
    xviews.show_view(sc, v, shown)
    p = places(sc)
    xviews.reset(sc)
    return p


def new_anim(sc, name="Play"):
    a = sc.fresing.animations.add()
    a.name = name
    a.tail = 0.0
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    return a


def step(a, kind, start, duration, **kw):
    b = a.blocks.add()
    b.kind, b.start, b.duration = kind, start, duration
    for k, v in kw.items():
        setattr(b, k, v)
    return b


def at(sc, frame):
    sc.frame_set(frame)
    return places(sc)


def test_explode_to_view_step_then_back_to_cad():
    sc = load()
    cad = places(sc)
    v, exploded = make_view(sc)
    moved = {u for u in cad if np.abs(exploded[u] - cad[u]).max() > 1e-6}
    assert len(moved) >= 3
    a = new_anim(sc)
    step(a, "XVIEW", 0.0, 2.0, xview=v.name, easing="LINEAR")
    step(a, "CAD", 3.0, 1.0)
    assert animation.block_label(a.blocks[0]) == f"Explode to {v.name}"
    res = animation.bake(sc, a)
    assert not res["warnings"], res["warnings"]
    assert animation.XVIEW_STATS["pieces"] == len([u for u in moved if u != ob(sc, UNIT)["fr_uid"]])
    f0, f1 = animation.frame_of(a, 0.0), animation.frame_of(a, 2.0)
    assert worst(at(sc, f0), cad) < 1e-6
    assert worst(at(sc, f1), exploded) < 1e-5                   # 100 %: the view's places, all of them
    share = ((f0 + f1) // 2 - f0) / (f1 - f0)
    want = view_places(sc, v, share)
    sc.frame_set((f0 + f1) // 2)
    assert worst(places(sc), want) < 1e-5                       # linear: exactly the slider's place in between
    assert worst(at(sc, sc.frame_end), cad) < 1e-6             # Back to CAD undoes it
    # never a key on a part the view does not move
    by_uid = {o.get("fr_uid"): o for o in sc.objects}
    for u in cad:
        o = by_uid[u]
        keyed = o.animation_data is not None and o.animation_data.action is not None
        if u not in moved:
            assert not keyed, f"{o.name} got keys"
    animation.clear_keys(sc)


def test_from_100_to_0_is_said_to_the_clash_check_and_a_gone_view_builds_nothing():
    sc = load()
    cad = places(sc)
    v, exploded = make_view(sc)
    a = new_anim(sc)
    b = step(a, "XVIEW", 0.5, 1.0, xview=v.name, xview_from=100.0, xview_to=0.0)
    assert animation.block_label(b) == f"Together from {v.name}"
    res = animation.bake(sc, a)
    assert not res["warnings"], res["warnings"]
    f0 = animation.frame_of(a, 0.5)
    jumps = animation.jumps(sc)
    assert f0 in jumps and len(jumps[f0]) == animation.XVIEW_STATS["pieces"]      # out at once: a cut, no motion
    assert worst(at(sc, f0), exploded) < 1e-5
    assert worst(at(sc, sc.frame_end), cad) < 1e-6
    animation.clear_keys(sc)
    # renamed: the step follows; deleted: said in words, nothing built
    v.name = "Spindle out"
    assert b.xview == "Spindle out"
    sc.fresing.exploded_views.remove(0)
    res = animation.bake(sc, a)
    assert any("is gone" in w for w in res["warnings"]), res["warnings"]
    assert worst(at(sc, sc.frame_end), cad) < 1e-6
    animation.clear_keys(sc)


def test_saved_scene_keeps_the_view_and_its_percent_not_the_places():
    sc = load()
    cad = places(sc)
    v, _exploded = make_view(sc)
    sixty = view_places(sc, v, 0.6)
    xviews.show_view(sc, v, 0.6)
    shot = states.save_shot(sc, "Sixty")
    assert shot.xview == v.name and abs(shot.xview_shown - 60.0) < 1e-4
    assert len(shot.own_pose.places) == 0                       # the places are not stored (0480c open point 4)
    assert worst(places(sc), sixty) < 1e-6                      # saving changed nothing on screen
    states.reset_pose(sc)
    assert worst(places(sc), cad) < 1e-6
    assert not states.apply_shot(sc, "Sixty")
    assert worst(places(sc), sixty) < 1e-6                      # Use: the view at 60 % again
    assert states.shot_view_words(shot) == f"{v.name} at 60 %"
    a = new_anim(sc)
    a.start_shot = "Sixty"
    from fresing_render.blender import props
    items = props._start_shot_items(a, bpy.context)
    assert any(name == f"Sixty · {v.name} at 60 %" for _k, name, *_r in items), items
    # a Build that starts from it starts exploded at 60 %; an Explode to view from 60 % goes on without a jump
    step(a, "XVIEW", 0.0, 1.0, xview=v.name, xview_from=60.0, xview_to=100.0)
    res = animation.bake(sc, a)
    assert not res["warnings"], res["warnings"]
    assert worst(at(sc, 1), sixty) < 1e-5
    assert not animation.jumps(sc)
    animation.clear_keys(sc)
    # a scene whose view is gone says so
    v.name = "Renamed"
    assert shot.xview == "Renamed"
    sc.fresing.exploded_views.remove(0)
    w = states.apply_shot(sc, "Sixty")
    assert any("is gone" in x for x in w), w


def test_turntable_shows_the_view_all_the_way_round():
    sc = load()
    v, exploded = make_view(sc)
    sc.fresing.turntable_xview = v.name
    sc.fresing.turntable_xview_shown = 100.0
    info = turntable.make(sc)
    assert info["shot"].xview == v.name and info["shot"].xview_shown == 100.0
    xviews.reset(sc)
    res = animation.bake(sc, info["animation"])
    assert not res["warnings"], res["warnings"]
    for f in (1, sc.frame_end // 2, sc.frame_end):
        assert worst(at(sc, f), exploded) < 1e-5
    animation.clear_keys(sc)


def test_assembly_sequence_ends_in_the_view_with_its_own_order_and_times():
    sc = load()
    cad = places(sc)
    v, exploded = make_view(sc)
    u = ob(sc, UNIT)
    a = new_anim(sc)
    b = step(a, "SEQUENCE", 0.0, 1.0, seq_mode="APART", seq_id="s1test", target_uid=u["fr_uid"],
             target_name=u["fr_name"], seq_direction="AXIS", seq_axis="Z", seq_order="OUTSIDE_IN",
             seq_part_time=0.6, seq_overlap=50.0)
    sequence.count(sc, b)
    parts = sequence.movers(sc, u).parts
    own = {m.name: (m.t0, m.t1, m.rank) for m in sequence.plan_now(b, u, parts, scene=sc)}
    b.seq_view = v.name
    ends = {m.name: (m.t0, m.t1, m.rank) for m in sequence.plan_now(b, u, parts, scene=sc)}
    assert ends == own                                          # order and times unchanged
    res = animation.bake(sc, a)
    # (straight to the view's places in the sequence's own order, a part may pass one still in place: said as always)
    assert all("runs into" in w for w in res["warnings"]), res["warnings"]
    end = at(sc, sc.frame_end)
    names = {o.name: o.get("fr_uid") for o in parts}
    for name, uid in names.items():
        assert np.abs(end[uid][:3, 3] - exploded[uid][:3, 3]).max() < 1e-5, name   # each part at its view place
    assert worst(at(sc, 1), cad) < 1e-6
    animation.clear_keys(sc)
    # the view gone: said, and the sequence's own spread
    b.seq_view = "No such view"
    res = animation.bake(sc, a)
    assert any("is gone" in w for w in res["warnings"]), res["warnings"]
    animation.clear_keys(sc)


def test_build_with_a_view_shown_starts_from_the_cad_places():
    sc = load()
    cad = places(sc)
    v, _exploded = make_view(sc)
    xviews.show_view(sc, v, 1.0)
    assert xviews.shown_now(sc)
    a = new_anim(sc)
    step(a, "CAMERA", 0.0, 1.0, camera_mode="ORBIT")
    animation.bake(sc, a)
    assert worst(at(sc, 1), cad) < 1e-6                         # the view is no free move
    assert not xviews.shown_now(sc)
    animation.clear_keys(sc)
    assert json.loads(sc.get(animation.JUMPS, "{}") or "{}") == {}


def test_add_return_trip_without_a_jump():
    sc = load()
    cad = places(sc)
    view, exploded = make_view(sc)
    a = new_anim(sc)
    for ends in [(0, 100), (100, 0)]:
        assert bpy.ops.fresing.block_add(kind="XVIEW") == {"FINISHED"}
        b = a.blocks[-1]
        assert b.xview == view.name
        assert (b.xview_from, b.xview_to) == ends
    # The spindle film holds for three seconds before the return.
    b.start_rule, b.start = "AT", 5.0
    animation.bake(sc, a)
    for second in (2, 4, 5):
        assert worst(at(sc, 1 + second * int(a.fps)), exploded) < 1e-5
    assert worst(at(sc, sc.frame_end), cad) < 1e-5


def test_continue_a_partial_opening_but_leave_copies_alone():
    sc = load()
    make_view(sc)
    a = new_anim(sc)
    assert bpy.ops.fresing.block_add(kind="XVIEW") == {"FINISHED"}
    a.blocks[0].xview_to = 45
    assert bpy.ops.fresing.block_duplicate() == {"FINISHED"}
    assert (a.blocks[-1].xview_from, a.blocks[-1].xview_to) == (0, 45)
    a.blocks[-1].enabled = False
    assert bpy.ops.fresing.block_add(kind="XVIEW") == {"FINISHED"}
    assert (a.blocks[-1].xview_from, a.blocks[-1].xview_to) == (45, 100)
    assert bpy.ops.fresing.block_add(kind="CAD") == {"FINISHED"}
    assert bpy.ops.fresing.block_add(kind="XVIEW") == {"FINISHED"}
    assert (a.blocks[-1].xview_from, a.blocks[-1].xview_to) == (0, 100)
    other, _ = make_view(sc, "Other stack")
    assert bpy.ops.fresing.block_add(kind="XVIEW") == {"FINISHED"}
    assert a.blocks[-1].xview == other.name
    assert (a.blocks[-1].xview_from, a.blocks[-1].xview_to) == (0, 100)
