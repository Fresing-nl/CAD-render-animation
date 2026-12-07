import os, sys
sys.path.insert(0, "/home/user/CAD-render-animation")
sys.path.insert(0, "/home/user/CAD-render-animation/tests")
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")
import numpy as np
import pytest
bpy = pytest.importorskip("bpy")
import addon_utils
from mathutils import Vector, Matrix
import fresing_render
from fresing_render.blender import build, import_settings as IS, joints, ops_import, states, xviews, lock
REPO = "/home/user/CAD-render-animation"
CRANE = os.path.join(REPO, "tests", "data", "test_crane_a.step")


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


def maxd(a, b):
    return max(float(np.abs(a[k] - b[k]).max()) for k in a)


def test_pose_wins_then_unrelated_undo_brings_view_back():
    sc = load()
    states.save_pose(sc, "Assembled")          # a pose at CAD
    cad = places(sc)
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}
    exploded = places(sc)
    print("exploded vs cad", maxd(exploded, cad))
    states.apply_pose(sc, "Assembled")          # the pose wins (docstring of _ours)
    after_pose = places(sc)
    print("after pose vs cad", maxd(after_pose, cad))
    print("shown_now after pose:", xviews.shown_now(sc))
    # the user does something unrelated and presses Ctrl+Z: the undo handler runs
    xviews._on_undo()
    after_undo = places(sc)
    print("after unrelated undo vs cad", maxd(after_undo, cad), "vs exploded", maxd(after_undo, exploded))


def test_overlay_batch_rebuilt_every_drag_step(monkeypatch):
    sc = load()
    from fresing_render.blender import joint_show, tint_draw
    calls = [0]
    real = joint_show.merged_points

    def counting(*a, **k):
        calls[0] += 1
        return real(*a, **k)
    monkeypatch.setattr(joint_show, "merged_points", counting)
    monkeypatch.setattr(tint_draw, "batch", lambda pos: object())
    bpy.ops.fresing.xv_explode()
    tro = ob(sc, "TROLLEY.ASM")
    uid = tro["fr_uid"]
    xviews.state().current = uid
    mdl = xviews.model(sc)
    xviews._batch(sc, tro, mdl)
    xviews._batch(sc, tro, mdl)
    print("batch builds with no move (2 draws):", calls[0])
    off = Vector(xviews.current_offset(sc))
    for i in range(10):
        xviews.move_piece(sc, uid, off + Vector((0.01 * i, 0, 0)), store=False)   # one drag step (non-big model)
        xviews._batch(sc, tro, mdl)                                                 # one drawn frame
    print("batch builds after 10 drag steps:", calls[0])


def test_client_view_mm_field_writes_row():
    sc = load()
    bpy.ops.fresing.xv_explode()
    tro = ob(sc, "TROLLEY.ASM")
    v = xviews.active_view(sc)
    before = len(v.parts)
    p0 = places(sc)[tro["fr_uid"]].copy()
    lock.ON[0] = True
    try:
        print("xv_explode allowed in Client view:", lock.allowed("fresing.xv_explode"))
        st = xviews.state()
        st.current = tro["fr_uid"]
        st.x_mm = st.x_mm + 250.0
        st.shown = 50.0
    finally:
        lock.ON[0] = False
    p1 = places(sc)[tro["fr_uid"]]
    print("rows before/after (locked):", before, len(v.parts), "trolley moved", float(np.abs(p1 - p0).max()))


def test_plan_cache_ignores_joint_values():
    sc = load()
    boom = ob(sc, "BOOM.ASM")
    pin = ob(sc, "BOOM.PIN")
    origin = pin.matrix_world.translation
    j = joints.create(sc, "ROTATE", [boom], origin, Vector((1, 0, 0)), ref=pin, name="Boom")
    bpy.context.view_layer.update()
    v = sc.fresing.exploded_views.add(); v.name = "V"; v.kind = "RADIAL"
    xviews._S["quiet"] = True; sc.fresing.exploded_views_index = 0; xviews._S["quiet"] = False
    xviews.explode(sc, v)
    xviews.state().shown = 0.0
    joints.set_value(j, 1.0)
    bpy.context.view_layer.update()
    xviews.state().shown = 100.0          # the slider: kept plan
    a = places(sc)
    xviews.forget()                       # same state, plan made again (e.g. after any undo / reopen)
    xviews.show(sc, 1.0)
    b = places(sc)
    print("same state, kept plan vs fresh plan: max diff", maxd(a, b))
    names = {o.get("fr_uid"): o.get("fr_name") for o in sc.objects}
    print("differ:", sorted({names[k] for k in a if float(np.abs(a[k]-b[k]).max()) > 1e-4})[:12], sum(1 for k in a if float(np.abs(a[k]-b[k]).max()) > 1e-4), "of", len(a))
    xviews.explode(sc, v)
    c = places(sc)
    print("kept plan vs Explode again:", maxd(a, c))


def test_from_pose_resets_unrelated_hand_moves():
    sc = load()
    boom = ob(sc, "BOOM.ASM"); base = ob(sc, "BASE")
    cad = places(sc)
    boom.matrix_basis = Matrix.Translation((0, 0, 0.5)) @ boom.matrix_basis      # the old exploded pose moved the boom
    bpy.context.view_layer.update()
    states.save_pose(sc, "Apart")
    boom.matrix_basis = build.rest_basis(boom)
    base.matrix_basis = Matrix.Translation((0.3, 0, 0)) @ base.matrix_basis      # later: a part moved by hand
    bpy.context.view_layer.update()
    print("free moves before:", sorted(joints.free_moves(sc)))
    sc.fresing.poses_index = list(sc.fresing.poses).index(sc.fresing.poses["Apart"])
    assert bpy.ops.fresing.xv_from_pose() == {"FINISHED"}
    p = places(sc)
    print("hand-moved BASE after 'Make an exploded view from this pose': off CAD by", float(np.abs(p[base["fr_uid"]] - cad[base["fr_uid"]]).max()))
    xviews.state().shown = 0.0
    p = places(sc)
    print("…and after Shown 0 %:", float(np.abs(p[base["fr_uid"]] - cad[base["fr_uid"]]).max()))
