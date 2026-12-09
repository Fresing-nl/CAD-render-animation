"""Task 0551b: the exploded-view fixes of review 0551 and the owner's rows of study 0550 (bpy as a Python module, the
test crane). Each test failed before the fix:

* #1 the plan does not change with joint values: a reopened project shows the same places;
* #2 an undo never brings back a view the user put away by applying a pose;
* #3 an undo that left the view alone works nothing out, and a drag builds the overlay once;
* #5 From pose keeps the other free moves;
* #6 Shown < 100 %: the mm fields are what is drawn;
* 0550 row 2: a view shown at save shows at load; row 23: hand moves grow with Spread; row 24: From pose ▾;
* G on a piece of an exploded view says to drag it in the view.
"""
from __future__ import annotations

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, import_settings as IS, joints, ops_import, place, states, xviews  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")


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
    IS.PENDING.clear()
    xviews._on_load()
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    return bpy.context.scene


def ob(sc, name):
    return next(o for o in sc.objects if o.get("fr_name") == name)


def places(sc):
    bpy.context.view_layer.update()
    return {o.get("fr_uid"): np.array(o.matrix_world) for o in sc.objects if o.get("fr_kind") in ("part", "assembly")}


def far(a, b):
    return max(float(np.abs(a[k] - b[k]).max()) for k in a)


def boom_joint(sc):
    from fresing_render.blender import tour
    return tour._boom_joint(sc)             # (with its luffing cylinder: the rod hangs on the boom)


def radial(sc):
    v = sc.fresing.exploded_views.add()
    v.name, v.kind = "V", "RADIAL"
    xviews._S["quiet"] = True
    sc.fresing.exploded_views_index = len(sc.fresing.exploded_views) - 1
    xviews._S["quiet"] = False
    return v


def test_1_the_plan_does_not_follow_joint_values_and_a_reopen_shows_the_same(tmp_path):
    sc = load()
    j = boom_joint(sc)
    bpy.context.view_layer.update()
    v = radial(sc)
    xviews.explode(sc, v)
    xviews.state().shown = 0.0
    joints.set_value(j, 0.35)                   # the boom up while the view is put away
    bpy.context.view_layer.update()
    xviews.state().shown = 100.0                # the kept plan
    kept = places(sc)
    xviews.forget()                             # the same state, the plan made again (as after an undo or a reopen)
    xviews.show(sc, 1.0)
    assert far(places(sc), kept) < 1e-5         # was 0.6 m: Explode measured the boxes at the joints' values
    path = str(tmp_path / "joint.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert xviews.shown_now(sc)                 # (0550 row 2: shown at save, shown at load)
    assert far(places(sc), kept) < 1e-5


def test_2_an_undo_never_brings_back_a_view_put_away_by_a_pose():
    sc = load()
    cad = places(sc)
    states.save_pose(sc, "Assembled")
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}
    assert far(places(sc), cad) > 0.05
    states.apply_pose(sc, "Assembled")          # the pose wins
    assert far(places(sc), cad) < 1e-6
    xviews._on_undo()                           # Ctrl+Z of something else (the places stay as they are)
    assert far(places(sc), cad) < 1e-6          # was: the whole view back over the pose
    assert not xviews.shown_now(sc)


def test_3_an_undo_that_left_the_view_alone_works_nothing_out_and_a_drag_builds_its_overlay_once(monkeypatch):
    sc = load()
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}
    shown = places(sc)
    calls = []
    real = xviews.plan
    monkeypatch.setattr(xviews, "plan", lambda *a, **k: calls.append(1) or real(*a, **k))
    xviews._on_undo()
    assert xviews.STATS["undo"] == "kept" and not calls          # was: the plan and every piece again
    assert far(places(sc), shown) < 1e-6
    monkeypatch.undo()
    # the drag: the overlay of the piece is built once, not at every mouse move
    from fresing_render.blender import joint_show, tint_draw
    built = [0]
    points = joint_show.merged_points

    def counting(*a, **k):
        built[0] += 1
        return points(*a, **k)
    monkeypatch.setattr(joint_show, "merged_points", counting)
    monkeypatch.setattr(tint_draw, "batch", lambda pos: object())
    tro = ob(sc, "TROLLEY.ASM")
    uid = tro["fr_uid"]
    xviews.state().current = uid
    mdl = xviews.model(sc)
    off = Vector(xviews.current_offset(sc))
    xviews._batch(sc, tro, mdl)
    for i in range(10):
        xviews.move_piece(sc, uid, off + Vector((0.01 * i, 0.0, 0.0)), store=False)
        xviews._batch(sc, tro, mdl)
    assert built[0] == 1                                          # was 11


def test_5_from_pose_keeps_the_other_free_moves():
    sc = load()
    boom, base = ob(sc, "BOOM.ASM"), ob(sc, "BASE")
    cad = places(sc)
    boom.matrix_basis = Matrix.Translation((0, 0, 0.5)) @ boom.matrix_basis     # an old exploded pose moved the boom
    bpy.context.view_layer.update()
    states.save_pose(sc, "Apart")
    boom.matrix_basis = build.rest_basis(boom)
    base.matrix_basis = Matrix.Translation((0.3, 0, 0)) @ base.matrix_basis     # later: a part moved by hand
    bpy.context.view_layer.update()
    moved_base = places(sc)[base["fr_uid"]]
    sc.fresing.poses_index = list(sc.fresing.poses).index(sc.fresing.poses["Apart"])
    assert bpy.ops.fresing.xv_from_pose() == {"FINISHED"}
    p = places(sc)
    assert float(np.abs(p[base["fr_uid"]] - moved_base).max()) < 1e-6           # was: put back to CAD
    assert float(np.abs(p[boom["fr_uid"]][:3, 3] - cad[boom["fr_uid"]][:3, 3]).max()) > 0.4


def test_6_at_half_shown_the_mm_fields_are_what_is_drawn():
    sc = load()
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}
    tro = ob(sc, "TROLLEY.ASM")
    st = xviews.state()
    st.current = tro["fr_uid"]
    full_x = st.x_mm
    st.shown = 50.0
    assert st.x_mm == pytest.approx(full_x * 0.5, abs=0.05)                     # was: the 100 % number
    before = places(sc)[tro["fr_uid"]][:3, 3].copy()
    st.x_mm = st.x_mm + 100.0                                                  # 100 mm further on screen
    after = places(sc)[tro["fr_uid"]][:3, 3]
    drawn = float(np.linalg.norm(after - before)) * 1000.0
    assert drawn == pytest.approx(100.0, abs=0.5)                              # was 50
    assert xviews.drawn_share(sc, tro["fr_uid"]) == pytest.approx(0.5)


def test_0550_row_23_a_hand_move_grows_with_spread_and_keep_forgets_it():
    sc = load()
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}
    v = xviews.active_view(sc)
    v.spread = 1.0
    bpy.ops.fresing.xv_explode()
    tro = ob(sc, "TROLLEY.ASM")
    uid = tro["fr_uid"]
    off = Vector(xviews.plan(sc)[uid][0]) + Vector((0.0, 0.0, 0.3))
    xviews.move_piece(sc, uid, off)
    r = xviews.row_of(v, uid)
    assert r.spread_at == pytest.approx(1.0)
    v.spread = 2.0
    bpy.ops.fresing.xv_explode()
    assert (Vector(xviews.plan(sc)[uid][0]) - off * 2.0).length < 1e-6       # was: off, the boom ran into it
    xviews.state().current = uid
    assert bpy.ops.fresing.xv_keep() == {"FINISHED"}
    r = xviews.row_of(v, uid)
    assert r.keep and r.spread_at == 0.0 and Vector(r.offset).length == 0.0


def test_0550_row_2_a_view_shown_at_save_shows_at_load_and_a_deleted_one_does_not(tmp_path):
    sc = load()
    cad = places(sc)
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}
    xviews.state().shown = 60.0
    shown = places(sc)
    path = str(tmp_path / "shown.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert far(places(sc), shown) < 1e-5                            # was: the crane assembled until the window opened
    assert xviews.state().shown == pytest.approx(60.0)
    assert xviews.STATS["load"].startswith("shown:")
    xviews.reset(sc)                                                # put away, then saved: assembled at load
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert xviews.SAVED_KEY not in bpy.context.scene
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert far(places(sc), cad) < 1e-6 and not xviews.shown_now(sc)
    xviews.show(sc, 1.0)                                             # shown, then the view deleted after the save
    bpy.ops.wm.save_as_mainfile(filepath=path)
    sc.fresing.exploded_views.remove(0)
    sc.fresing.exploded_views.add().name = "Other"
    xviews.reset(sc)
    xviews._show_saved(sc)
    assert sc[xviews.SAVED_KEY]["view"] != "Other" and not xviews.shown_now(sc)


def test_0550_row_24_from_pose_in_the_window_lists_the_saved_poses_that_moved_parts():
    sc = load()
    from fresing_render.blender import ops_xviews
    assert not bpy.ops.fresing.xv_from_saved_pose.poll()             # no pose moved parts apart yet
    states.save_pose(sc, "Assembled")
    boom = ob(sc, "BOOM.ASM")
    boom.matrix_basis = Matrix.Translation((0, 0, 0.4)) @ boom.matrix_basis
    bpy.context.view_layer.update()
    states.save_pose(sc, "Boom off")
    boom.matrix_basis = build.rest_basis(boom)
    bpy.context.view_layer.update()
    assert [p.name for p in ops_xviews.exploded_poses(sc)] == ["Boom off"]
    sc.fresing.poses_index = 0                                       # the Poses panel's pick is another pose
    assert bpy.ops.fresing.xv_from_saved_pose(pose="Boom off") == {"FINISHED"}
    v = xviews.active_view(sc)
    assert v.name == "Boom off" and len(v.parts) >= 1
    assert xviews.shown_now(sc)
    assert bpy.ops.fresing.xv_from_saved_pose(pose="Assembled") == {"CANCELLED"}
    assert "FRESING_MT_xv_from_pose" in dir(bpy.types)


def test_g_on_a_piece_while_the_window_is_open_says_drag_it_in_the_view(monkeypatch):
    sc = load()
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}
    tro = ob(sc, "TROLLEY.ASM")
    for o in sc.objects:
        o.select_set(False)
    tro.select_set(True)
    bpy.context.view_layer.objects.active = tro
    monkeypatch.setattr(place, "movers", lambda context: [tro])
    monkeypatch.setattr(place, "_locked", lambda o, mode: True)
    monkeypatch.setattr(place, "_exploded_window", lambda: True)
    msg, n = place.why_not(bpy.context, "TRANSLATE")
    assert msg.startswith("Drag the piece in the view") and n == 1
    assert not place.popup(bpy.context, "TRANSLATE")
    monkeypatch.setattr(place, "_exploded_window", lambda: False)
    msg, _n = place.why_not(bpy.context, "TRANSLATE")
    assert "locked in place" in msg


def test_f6_the_branch_is_kept_until_a_cad_place_changes():
    """The second Explode reads no part's own properties again (the branch is kept with the model's map); a written CAD
    / rest place (Place, a joint) makes it again."""
    sc = load()
    mdl = xviews.model(sc)
    whole = mdl.whole(sc)
    first = xviews.node(whole, mdl, 2)
    kept = mdl.branches[xviews.uid_of(whole)]
    again = xviews.node(whole, mdl, 2)
    assert mdl.branches[xviews.uid_of(whole)] is kept
    assert [c.uid for c in again.children] == [c.uid for c in first.children]
    base = ob(sc, "BASE")                        # Place moves the base 0.2 m in its CAD place (as place._move_one)
    for k in (build.PROP_REST_BASIS, build.PROP_CAD_BASIS):
        build.set_mat(base, k, Matrix.Translation((0.2, 0.0, 0.0)) @ build.get_mat(base, k))
    moved = xviews.node(whole, mdl, 2)
    assert mdl.branches[xviews.uid_of(whole)] is not kept

    def rest_of(nd, uid):
        if nd.uid == uid:
            return nd.rest
        for c in nd.children:
            r = rest_of(c, uid)
            if r is not None:
                return r
        return None
    a, b = rest_of(first, base["fr_uid"]), rest_of(moved, base["fr_uid"])
    assert abs(float(b[0, 3] - a[0, 3]) - 0.2) < 1e-6
