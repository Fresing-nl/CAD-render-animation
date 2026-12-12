"""Exploded views (task 0480c) in Blender as a Python module: Explode, moves that win, the slider, Save + reopen, a
removed part's row, a merged sub-assembly, a part a joint carries, an old exploded pose. Study 0480's
``check_logic.py`` cases. Models: ``test_sequence.step`` (the spindle unit), ``test_crane_a.step``."""

import os
import pickrow  # noqa: E402

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, import_settings as IS, joints, merged, ops_import, states, xviews  # noqa: E402
from fresing_render.core import xviews as X  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")
SEQ = os.path.join(HERE, "data", "test_sequence.step")


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def load(path, **import_kw):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    IS.PENDING.clear()
    if import_kw:
        data = IS.defaults()
        data.update({"picked": [], "paint_look_changed": False})
        data.update(import_kw)
        data["leave"] = IS.leave_of(data)
        IS.PENDING[IS.path_key(path)] = data
    xviews._on_load()
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    return sc


def ob(sc, name):
    return next(o for o in sc.objects if o.get("fr_name") == name)


def places(sc):
    bpy.context.view_layer.update()
    return {o.get("fr_uid"): np.array(o.matrix_world) for o in sc.objects if o.get("fr_kind") in ("part", "assembly")}


def same(a, b, tol=1e-6):
    return max(float(np.abs(a[k] - b[k]).max()) for k in a) < tol


def new_view(sc, **kw):
    v = sc.fresing.exploded_views.add()
    v.name = kw.pop("name", f"View {len(sc.fresing.exploded_views)}")
    for k, val in kw.items():
        setattr(v, k, val)
    xviews._S["quiet"] = True
    sc.fresing.exploded_views_index = len(sc.fresing.exploded_views) - 1
    xviews._S["quiet"] = False
    return v


def set_shown(pct):
    xviews.state().shown = pct


def test_spindle_stack_moves_win_slider_reset_keep_and_reopen(tmp_path):
    sc = load(SEQ)
    cad = places(sc)
    unit = ob(sc, "SPINDLE.UNIT")
    assert xviews.guess_kind(sc, unit["fr_uid"]) == "STACK"        # K1: its parts share a round axis
    v = new_view(sc, name="Spindle", target=unit["fr_uid"], kind="STACK", spread=1.0)
    n = bpy.ops.fresing.xv_explode()
    assert n == {"FINISHED"}
    assert xviews.STATS["show_pieces"] >= 3
    p1 = places(sc)
    assert not same(p1, cad)
    bpy.ops.fresing.xv_explode()
    assert same(places(sc), p1)                                       # never cumulative
    # the user moves the pulley 80 mm further along its way; Explode again: the move wins; a Spread change: the move
    # grows with Spread (task 0551b, 0550 row 23 – before, it stayed where it was and the others ran into it)
    pul = ob(sc, "PULLEY")
    _t, way = xviews.way_of(pul)
    assert way is not None
    ent = xviews.plan(sc)[pul["fr_uid"]][0]
    xviews.move_piece(sc, pul["fr_uid"], ent + way * 0.08)
    bpy.context.view_layer.update()
    moved = pul.matrix_world.translation.copy()
    bpy.ops.fresing.xv_explode()
    bpy.context.view_layer.update()
    assert (pul.matrix_world.translation - moved).length < 1e-6
    v.spread = 2.0
    bpy.ops.fresing.xv_explode()
    bpy.context.view_layer.update()
    at_cad = Vector(cad[pul["fr_uid"]][:3, 3])
    assert (pul.matrix_world.translation - (at_cad + (moved - at_cad) * 2.0)).length < 1e-6
    v.spread = 1.0
    bpy.ops.fresing.xv_explode()
    # the slider: 0 % = CAD, 50 % = halfway
    set_shown(0.0)
    assert same(places(sc), cad)
    set_shown(50.0)
    bpy.context.view_layer.update()
    half = pul.matrix_world.translation.copy()
    set_shown(100.0)
    bpy.context.view_layer.update()
    full = pul.matrix_world.translation.copy()
    c0 = Vector(cad[pul["fr_uid"]][:3, 3])
    assert ((half - c0) - (full - c0) * 0.5).length < 1e-6
    # Reset this part: back to Explode's place
    st = xviews.state()
    st.current = pul["fr_uid"]
    assert bpy.ops.fresing.xv_reset_part() == {"FINISHED"}
    bpy.context.view_layer.update()
    w_ent = cad[pul["fr_uid"]]
    want = Vector(w_ent[:3, 3]) + Vector(np.array(pul.parent.matrix_world.to_3x3()) @ np.array(ent))
    assert (pul.matrix_world.translation - want).length < 1e-5
    # Keep in place: the cover stays at its CAD place
    cov = ob(sc, "COVER")
    st.current = cov["fr_uid"]
    assert bpy.ops.fresing.xv_keep() == {"FINISHED"}
    assert np.abs(places(sc)[cov["fr_uid"]] - cad[cov["fr_uid"]]).max() < 1e-6
    # the window's mm fields: typed numbers are mm in the parent's frame
    st.current = pul["fr_uid"]
    st.z_mm = st.z_mm + 25.0
    assert abs(xviews.row_of(v, pul["fr_uid"]).offset[2] * 1000.0 - st.z_mm) < 1e-3
    # Save + reopen: the file keeps the CAD places, the views come back, shown again = the same places
    before = places(sc)
    path = str(tmp_path / "spindle.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert same(places(sc), before)                    # shown again after the save
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert [(x.name, x.kind) for x in sc.fresing.exploded_views] == [("Spindle", "STACK")]
    assert same(places(sc), before, 1e-5)              # task 0551b: shown at save = shown at load, worked out again
    xviews.reset(sc)
    assert same(places(sc), cad)                       # derived places are not what the project keeps
    xviews.show(sc, 1.0)
    assert same(places(sc), before, 1e-5)


def test_crane_levels_tweaked_part_follows_its_sub_assembly_and_gone_rows_wait():
    sc = load(CRANE)
    cad = places(sc)
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}                # no view yet: one of the whole model
    v = xviews.active_view(sc)
    assert v.kind == "LEVELS" and v.target == ""
    trolley, wheel = ob(sc, "TROLLEY.ASM"), ob(sc, "WHEEL")
    _t, way = xviews.way_of(wheel)
    ent_w = xviews.plan(sc).get(wheel["fr_uid"], (Vector(), ""))[0]
    xviews.move_piece(sc, wheel["fr_uid"], ent_w + (way or Vector((0, 1, 0))) * 0.15)
    bpy.context.view_layer.update()
    rel_before = trolley.matrix_world.inverted() @ wheel.matrix_world
    ent_t = xviews.plan(sc).get(trolley["fr_uid"], (Vector(), ""))[0]
    xviews.move_piece(sc, trolley["fr_uid"], ent_t + Vector((0, 0, 0.6)))
    bpy.context.view_layer.update()
    rel_after = trolley.matrix_world.inverted() @ wheel.matrix_world
    assert np.abs(np.array(rel_after) - np.array(rel_before)).max() < 1e-6
    p1 = places(sc)
    bpy.ops.fresing.xv_explode()
    assert same(p1, places(sc))
    # a row of a part the model no longer has waits; the window's button removes it
    r = v.parts.add()
    r.uid = "TEST.CRANE#1/GONE#1"
    r.offset = (0.1, 0, 0)
    xviews.forget()
    xviews.show(sc)
    assert xviews.gone(sc, v) == ["TEST.CRANE#1/GONE#1"]
    assert bpy.ops.fresing.xv_remove_gone() == {"FINISHED"}
    assert not xviews.gone(sc, v) and len(v.parts) == 2
    # Delete the view: the parts go back
    assert bpy.ops.fresing.xv_remove() == {"FINISHED"}
    assert same(places(sc), cad)


def test_use_clicked_and_the_click_follow_the_apps_pick_rule():
    sc = load(CRANE)
    bpy.ops.fresing.xv_explode()
    wheel = ob(sc, "WHEEL")
    pickrow.set_level("SUBASSEMBLY")
    assert xviews.clicked(sc, wheel)
    st = xviews.state()
    assert st.clicked == wheel["fr_uid"]
    assert st.current == ob(sc, "TROLLEY.ASM")["fr_uid"]               # as a click selects it (context_menu.target_of)
    pickrow.set_level("PART")
    xviews.clicked(sc, wheel)
    assert st.current == wheel["fr_uid"]
    # Use clicked on a part: the sub-assembly it sits in is exploded
    assert bpy.ops.fresing.xv_use_clicked() == {"FINISHED"}
    v = xviews.active_view(sc)
    assert v.target == ob(sc, "TROLLEY.ASM")["fr_uid"]
    assert bpy.ops.fresing.xv_whole() == {"FINISHED"}
    assert v.target == "" and v.kind == "LEVELS"


def test_merged_sub_assembly_moves_as_a_whole():
    sc = load(CRANE, merge=True, merge_level=1)
    mobs = [o for o in sc.objects if merged.is_merged(o)]
    assert mobs
    bpy.ops.fresing.xv_explode()
    p = xviews.plan(sc)
    m = next(o for o in mobs if xviews.uid_of(o) in p)
    before = m.matrix_world.copy()
    xviews.move_piece(sc, xviews.uid_of(m), p[xviews.uid_of(m)][0] + Vector((0, 0, 0.3)))
    bpy.context.view_layer.update()
    assert (m.matrix_world.translation - before.translation - Vector((0, 0, 0.3))).length < 1e-5


def test_a_part_a_joint_carries_keeps_its_place_at_zero_and_moves_in_its_cad_parents_frame():
    sc = load(CRANE)
    boom = ob(sc, "BOOM.ASM")
    pin = ob(sc, "BOOM.PIN")
    origin = pin.matrix_world.translation
    j = joints.create(sc, "ROTATE", [boom], origin, Vector((1, 0, 0)), ref=pin, name="Boom")
    joints.set_value(j, 0.3)
    bpy.context.view_layer.update()
    start = places(sc)
    assert boom.parent != build.logical_parent(boom)                  # the joint's empties sit between them
    v = new_view(sc, name="By level", kind="LEVELS", spread=1.0)
    xviews.explode(sc, v)
    assert xviews.STATS["show_pieces"] > 3
    set_shown(0.0)
    assert same(places(sc), start, 1e-5)                              # 0 %: where the joint has them
    set_shown(100.0)
    off = Vector((0.0, 0.0, 0.25))
    xviews.move_piece(sc, boom["fr_uid"], off, shown=1.0)
    bpy.context.view_layer.update()
    want = xviews.world_at(boom, off, 1.0)
    assert (boom.matrix_world.translation - want.translation).length < 1e-5
    xviews.reset(sc)
    assert same(places(sc), start, 1e-5)


def test_old_exploded_pose_opens_unchanged_and_becomes_a_view(tmp_path):
    sc = load(CRANE)
    root = build.model_roots(sc)[0]
    from fresing_render.blender import logic
    top = logic.top_level(root)
    states.explode(sc, top, 0.6)
    bpy.ops.fresing.pose_save(name="Exploded")
    exploded = places(sc)
    path = str(tmp_path / "old.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert len(sc.fresing.exploded_views) == 0
    assert same(places(sc), exploded)                                  # nothing changed by itself
    pose = sc.fresing.poses["Exploded"]
    rows = xviews.rows_from_pose(sc, pose)
    assert len(rows) >= 3
    # back to CAD, then the rows as a view at 100 %: the same places as the pose
    for o in sc.objects:
        if o.get("fr_kind") in ("part", "assembly") and not o.get("fr_root"):
            o.matrix_basis = build.rest_basis(o)
    v = new_view(sc, name="From pose", kind="LEVELS", spread=0.0)
    for r in rows:
        q = v.parts.add()
        q.uid, q.offset = r.uid, r.offset
    xviews.forget()
    xviews.show(sc, 1.0)
    assert same(places(sc), exploded, 1e-5)


def test_bytes_and_counts_of_rows_are_choices_only():
    sc = load(CRANE)
    v = new_view(sc)
    for i in range(5):
        r = v.parts.add()
        r.uid, r.offset = f"X#{i}", (0.01 * i, 0, 0)
    assert X.counts(xviews.rows_of(v)) == (5, 0)
    assert all(len(p.offset) == 3 for p in v.parts)


def test_a_pose_applied_over_a_shown_view_wins(tmp_path):
    """A pose, a saved scene or Build that moves the pieces after a view showed them: their places stay (a save does
    not put back the places from before the view), and the view no longer counts as shown."""
    sc = load(CRANE)
    cad = places(sc)
    new_view(sc)
    bpy.ops.fresing.xv_explode()
    assert xviews.shown_now(sc)
    tro = ob(sc, "TROLLEY.ASM")
    lifted = tro.matrix_basis.copy()
    lifted.translation.z += 0.5                                       # something else moves one piece
    tro.matrix_basis = lifted
    xviews.reset(sc)
    bpy.context.view_layer.update()
    assert (tro.matrix_basis.translation - lifted.translation).length < 1e-6
    bpy.ops.fresing.xv_explode()
    joints.apply_free_moves(sc, {}, reset_others=True)                # a pose with no moves: everything at CAD
    assert not xviews.shown_now(sc)
    path = str(tmp_path / "pose.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert same(places(sc), cad)                                      # not re-shown after the save


def test_a_model_update_with_a_view_shown_keeps_the_rows_and_not_the_exploded_places():
    """0480's open point: rows are kept by the parts' identity (0345); the update never takes a shown view's places
    for the user's own moves."""
    sc = load(CRANE)
    new_view(sc)
    bpy.ops.fresing.xv_explode()
    tro = ob(sc, "TROLLEY.ASM")
    off = Vector(xviews.plan(sc)[tro["fr_uid"]][0]) + Vector((0.0, 0.0, 0.4))
    xviews.move_piece(sc, tro["fr_uid"], off)
    root = build.model_roots(sc)[0]
    crane_b = os.path.join(HERE, "data", "test_crane_b.step")
    assert bpy.ops.fresing.import_step(filepath=crane_b, quality="draft", update_root=root.name) == {"FINISHED"}
    sc = bpy.context.scene
    v = xviews.active_view(sc)
    tro = ob(sc, "TROLLEY.ASM")
    assert [r.uid for r in v.parts] == [tro["fr_uid"]] and not xviews.gone(sc, v)
    assert xviews.shown_now(sc)                                       # shown again on the new revision
    bpy.context.view_layer.update()
    want = xviews.world_at(tro, off, 1.0)
    assert (tro.matrix_world.translation - want.translation).length < 1e-5
    xviews.reset(sc)
    for o in sc.objects:                                              # every piece back at the new revision's CAD place
        if o.get("fr_kind") in ("part", "assembly") and not o.get("fr_root"):
            assert np.allclose(np.array(o.matrix_basis), np.array(build.rest_basis(o)), atol=1e-6), o.name


def test_the_plan_is_kept_when_the_part_tree_is_made_again_with_the_same_structure():
    """Stress: the first Shown move after Explode worked the plan out again (0.5 s) – the kept part tree had been dropped
    by the update after Explode, though nothing the plan depends on changed. A changed structure still re-plans."""
    from fresing_render.blender import logic
    sc = load(CRANE)
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}
    p = xviews.plan(sc)
    logic.drop_tree_cache()
    assert xviews.plan(sc) is p                               # same structure: the same plan, not worked out again
    xviews.show(sc, 0.5)
    trolley = ob(sc, "TROLLEY.ASM")
    trolley["fr_excluded"] = True                             # left out: the structure changed
    logic.drop_tree_cache()
    try:
        assert xviews.plan(sc) is not p and trolley["fr_uid"] not in xviews.plan(sc)
    finally:
        del trolley["fr_excluded"]


def test_make_an_exploded_view_from_this_pose():
    """O1: the Poses box's button turns an old exploded pose into a view of the window – the same places, on the CAD
    places (the file keeps them), the pose kept; a pose that moved no part greys the button."""
    from fresing_render.blender import logic, ops_xviews, tour
    from fresing_render.blender.lessons import crane
    assert tour.XV_CRANE == crane.EXPLODED_VIEW            # the lesson's view is the tour's
    sc = load(CRANE)
    cad = places(sc)
    bpy.ops.fresing.pose_save(name="Together")
    assert ops_xviews.exploded_pose(sc) is None and not bpy.ops.fresing.xv_from_pose.poll()
    states.explode(sc, logic.top_level(build.model_roots(sc)[0]), 0.6)
    bpy.ops.fresing.pose_save(name="Apart")
    apart = places(sc)
    sc.fresing.poses_index = sc.fresing.poses.find("Apart")
    assert bpy.ops.fresing.xv_from_pose() == {"FINISHED"}
    v = xviews.active_view(sc)
    assert v.name == "Apart" and len(v.parts) >= 3 and v.spread == 0.0
    assert same(places(sc), apart, 1e-5)                   # the view shows the pose's places
    assert len(sc.fresing.poses) == 2                      # the pose is kept
    xviews.reset(sc)
    assert same(places(sc), cad, 1e-6)                     # under it: the CAD places, not the pose's moves
    assert bpy.ops.fresing.xv_from_pose() == {"FINISHED"}  # a second one gets its own name
    assert xviews.active_view(sc).name == "Apart (from the pose)"
