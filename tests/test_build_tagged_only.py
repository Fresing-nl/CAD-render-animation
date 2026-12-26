"""Task 0498 (0468 T6): Build, Stop, the lead slider and a Structure row click touch only the parts they affect.

Build keeps a record of the objects it tagged (``animation.BUILT``); Clear keys / Stop and the next Build look only at
those. Without a start scene that sets a pose or visibility, Build saves only the joints' values and – when it writes
their keys – the places and visibility of the parts it keys, and puts back only those. Every case below runs the light
way and the old whole-model way (forced) and the project must come out the same. A project built before this version
(no record) falls back to the pass over every object. The lead slider and the Structure row are get/set settings (no
scene update of their own); a row click reuses the kept part tree.

Test crane (tests/data), Blender as a Python module.
"""

import contextlib
import json
import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, joints, lead_motions, logic, states, tour, tree  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")
DEG = math.radians


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    tour._boom_joint(sc)
    update()
    return sc


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def assemblies(sc):
    """Subassemblies and parts of the crane the boom joint does not move, none inside another, by uid."""
    top = next(o for o in sc.objects if o.get(build.PROP_ROOT))
    t = logic.Tree(sc)
    boom = set()
    for n in boom_parts(sc):
        ob = sc.objects[n]
        boom |= {ob.name} | {d.name for d in t.descendants(ob)}
    out, seen = [], set()
    for o in sorted(t.descendants(top), key=lambda o: (o.get(build.PROP_KIND) != "assembly",
                                                        o.get(build.PROP_UID, o.name))):
        if o.name in boom or o.name in seen or o.get(build.PROP_KIND) not in ("assembly", "part"):
            continue
        under = {d.name for d in t.descendants(o)}
        if under & boom:
            continue
        out.append(o)
        seen |= under | {o.name}
    return out


def boom_parts(sc):
    j = joints.find(sc, "Boom")
    return {m.obj.name for m in j.members if m.obj is not None}


def snapshot(sc):
    """Every model object's place, rest place and visibility, and every joint's value."""
    out = {}
    for o in sc.objects:
        if o.get(build.PROP_KIND) not in build.MODEL_KINDS:
            continue
        out[o.name] = ([round(v, 5) for row in o.matrix_basis for v in row], bool(o.hide_render),
                       bool(o.hide_viewport), bool(o.hide_get()))
    out["joints"] = {j.name: round(joints.get_value(j), 6) for j in sc.fresing.joints}
    return out


def no_build_left(sc):
    tagged = [o.name for o in sc.objects if o.get(animation.TAG)]
    hide = [o.name for o in sc.objects if o.get("fr_anim_hide")]
    acts = [a.name for a in bpy.data.actions if a.get(animation.TAG) and a.users]
    return tagged, hide, acts


@contextlib.contextmanager
def whole():
    """The old way: Build saves and puts back every part's place and visibility."""
    real = animation._whole_start
    animation._whole_start = lambda scene, anim: True
    try:
        yield
    finally:
        animation._whole_start = real


def setup_story(sc):
    """A part moved by hand, a subassembly hidden, a saved pose that moves another one, and an animation: the boom
    up, a subassembly hidden, then the pose."""
    subs = assemblies(sc)
    assert len(subs) >= 4, [a.get(build.PROP_NAME) for a in subs]
    moved, hidden, posed = subs[0], subs[1], subs[2]
    moved.matrix_basis = build.rest_basis(moved) @ Matrix.Translation((0.3, 0.0, 0.0))
    logic.set_hidden(hidden, True)
    posed.matrix_basis = build.rest_basis(posed) @ Matrix.Translation((0.0, 0.0, 0.4))
    states.save_pose(sc, "Out")
    posed.matrix_basis = build.rest_basis(posed)
    update()
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "Story", "25", 0.0
    tour._joint_step(a, "Boom", 0.0, 1.0, DEG(25))
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.target_uid = "HIDE", 1.0, 0.0, subs[3].get(build.PROP_UID)
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.pose = "POSE", 1.2, 0.8, "Out"
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    return a


def joint_anim(sc, name="Boom up"):
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = name, "25", 0.0
    tour._joint_step(a, "Boom", 0.0, 1.0, DEG(20))
    return a


# ---------------------------------------------------------------------------
# Build and Stop
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("old_way", [False, True])
def test_stop_puts_everything_back(scene, old_way):
    sc = scene
    a = setup_story(sc)
    before = snapshot(sc)
    with whole() if old_way else contextlib.nullcontext():
        animation.bake(sc, a)
        rec = animation._record(sc)
        assert rec.get("sure") and rec.get("light") is (not old_way)
        sc.frame_set(sc.frame_end)
        animation.clear_keys(sc, forget=True)
    update()
    assert animation.CLEAR_STATS["record"] and animation.CLEAR_STATS["light"] is (not old_way)
    assert no_build_left(sc) == ([], [], [])
    assert animation.BUILT not in sc
    after = snapshot(sc)
    diff = {k: (before[k], after.get(k)) for k in before if before[k] != after.get(k)}
    assert not diff


def test_light_and_old_way_build_and_stop_alike(scene):
    sc = scene
    a = setup_story(sc)
    animation.bake(sc, a)
    sc.frame_set(sc.frame_end)
    light_end = snapshot(sc)
    animation.clear_keys(sc)
    light_back = snapshot(sc)
    with whole():
        animation.bake(sc, a)
        sc.frame_set(sc.frame_end)
        whole_end = snapshot(sc)
        animation.clear_keys(sc)
    whole_back = snapshot(sc)
    assert light_end != light_back           # (the story moves and hides things)
    assert sum(1 for k in light_end if k != "joints" and light_end[k][1] != light_back[k][1]) > 0
    assert light_end == whole_end
    assert light_back == whole_back


def test_build_again_and_a_second_animation(scene):
    """Build after Build (the first one taken off through its record), then another animation: same as at the start."""
    sc = scene
    a = setup_story(sc)
    b = joint_anim(sc)
    before = snapshot(sc)
    animation.bake(sc, a)
    animation.bake(sc, a)
    assert animation.CLEAR_STATS["record"]
    animation.bake(sc, b)
    sc.frame_set(sc.frame_end)
    assert abs(joints.get_value(joints.find(sc, "Boom")) - DEG(20)) < 1e-4
    animation.clear_keys(sc, forget=True)
    update()
    assert no_build_left(sc) == ([], [], [])
    assert snapshot(sc) == before


def test_a_joint_build_reads_no_whole_model(scene, monkeypatch):
    """A Build of joint steps never asks every part's free move, part id or visibility."""
    sc = scene
    a = joint_anim(sc)
    animation.bake(sc, a)                    # (the first Build of a project: one look at every object for old tags)
    calls = []
    for mod, name in ((joints, "free_moves"), (states, "by_uid"), (states, "capture_pose"),
                      (states, "capture_visibility"), (states, "apply_visibility_data"),
                      (joints, "apply_free_moves"), (animation, "_built_ids_all")):
        real = getattr(mod, name)
        monkeypatch.setattr(mod, name, lambda *x, _r=real, _n=name, **k: (calls.append(_n), _r(*x, **k))[1])
    animation.bake(sc, a)
    animation.clear_keys(sc, forget=True)
    assert calls == []
    assert animation.CLEAR_STATS["looked"] <= 3


def test_clear_looks_only_at_what_the_build_tagged(scene):
    """Objects the Build did not touch are not looked at: 400 more of them change nothing in Clear keys' work."""
    sc = scene
    a = joint_anim(sc)
    animation.bake(sc, a)
    animation.clear_keys(sc)
    animation.bake(sc, a)
    animation.clear_keys(sc)
    small = animation.CLEAR_STATS["looked"]
    for i in range(400):
        e = bpy.data.objects.new(f"Extra {i}", None)
        sc.collection.objects.link(e)
    animation.bake(sc, a)
    animation.clear_keys(sc)
    assert animation.CLEAR_STATS["record"]
    assert animation.CLEAR_STATS["looked"] == small < 10


def test_unsure_record_falls_back_to_every_object(scene):
    """Objects added while built, or a record from before this version (none): Stop still clears everything."""
    sc = scene
    a = setup_story(sc)
    before = snapshot(sc)
    animation.bake(sc, a)
    e = bpy.data.objects.new("Added while built", None)
    sc.collection.objects.link(e)
    animation.clear_keys(sc, forget=True)
    assert not animation.CLEAR_STATS["record"]
    assert animation.CLEAR_STATS["looked"] >= len(before) - 1
    update()
    assert no_build_left(sc) == ([], [], [])
    assert snapshot(sc) == before


def test_an_old_project_with_a_build(scene, tmp_path):
    """A project built before task 0498 has no record (and its Build saved every part): it opens, and Stop clears
    everything and puts it back as before."""
    sc = scene
    a = setup_story(sc)
    before = snapshot(sc)
    with whole():
        animation.bake(sc, a)
    del sc[animation.BUILT]
    path = str(tmp_path / "old.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert sc.fresing.anim_baked == "Story"
    animation.clear_keys(sc, forget=True)
    assert not animation.CLEAR_STATS["record"]
    update()
    assert no_build_left(sc) == ([], [], [])
    assert snapshot(sc) == before


def test_a_record_survives_save_and_open(scene, tmp_path):
    sc = scene
    a = setup_story(sc)
    before = snapshot(sc)
    animation.bake(sc, a)
    path = str(tmp_path / "built.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    animation.clear_keys(sc, forget=True)
    assert animation.CLEAR_STATS["record"] and animation.CLEAR_STATS["light"]
    update()
    assert no_build_left(sc) == ([], [], [])
    assert snapshot(sc) == before


def test_a_part_renamed_while_built(scene):
    """A part the Build hid, renamed while built: Stop still clears it and shows it again."""
    sc = scene
    a = setup_story(sc)
    animation.bake(sc, a)
    sc.frame_set(sc.frame_end)
    rec = animation._record(sc)
    name = next(iter(rec["vis"]))
    ob = bpy.data.objects[name]
    was = rec["vis"][name]
    ob.name = name + " renamed"
    animation.clear_keys(sc, forget=True)
    update()
    assert no_build_left(sc) == ([], [], [])
    assert bool(ob.hide_render) is was


def test_graph_helpers_hidden_again(scene):
    sc = scene
    a = joint_anim(sc)
    animation.bake(sc, a)
    motions = animation.graph_targets(sc, [])
    assert motions
    animation.show_for_graph(sc, motions)
    assert json.loads(sc[animation.GRAPH_LIST]) == sorted(m.name for m in motions if m.get(animation.GRAPH_SHOWN))
    animation.clear_keys(sc)
    assert all(not m.get(animation.GRAPH_SHOWN) for m in motions)
    assert animation.GRAPH_LIST not in sc


def test_edited_keys_still_found(scene):
    """The panel's "changed by hand" line and the kept edits read the built curves through the record."""
    sc = scene
    a = joint_anim(sc)
    animation.bake(sc, a)
    assert not animation.edited_keys(sc)
    fc = animation._bag(joints.find(sc, "Boom").motion).fcurves.find(f'["{joints.VALUE}"]', index=0)
    k = fc.keyframe_points[-1]
    k.co[1] = k.handle_left[1] = k.handle_right[1] = 0.3
    assert list(animation.edited_keys(sc))
    animation.clear_keys(sc)
    animation.bake(sc, a)
    fc = animation._bag(joints.find(sc, "Boom").motion).fcurves.find(f'["{joints.VALUE}"]', index=0)
    assert abs(fc.keyframe_points[-1].co[1] - 0.3) < 1e-6


# ---------------------------------------------------------------------------
# the lead slider and the Structure row
# ---------------------------------------------------------------------------

def test_lead_slider_is_a_get_set_setting(scene):
    """No update of its own (Blender works the whole scene out again after one); the joints still follow, the value
    is stored where it always was, and it stays 0 … 100 %."""
    sc = scene
    lm = lead_motions.add(sc)
    lead_motions.add_row(sc, lm, "Boom")
    r = lm.rows[0]
    r.v0, r.v1 = 0.0, DEG(40)
    lm.position = 50.0
    assert abs(joints.get_value(joints.find(sc, "Boom")) - DEG(20)) < 1e-3
    assert abs(lm["position"] - 50.0) < 1e-9
    lm.position = 150.0
    assert lm.position == 100.0
    lm["position"] = 25.0                    # (as a saved project holds it)
    assert lm.position == 25.0


def test_lead_slider_takes_a_build_off(scene):
    sc = scene
    a = joint_anim(sc)
    animation.bake(sc, a)
    lm = lead_motions.add(sc)
    lead_motions.add_row(sc, lm, "Boom")
    lm.rows[0].v1 = DEG(30)
    lm.position = 100.0
    assert not animation.has_keys(sc)
    assert abs(joints.get_value(joints.find(sc, "Boom")) - DEG(30)) < 1e-3
    assert no_build_left(sc) == ([], [], [])


def test_row_click_selects_its_parts_with_the_kept_tree(scene, monkeypatch):
    sc = scene
    s = sc.fresing
    if not len(s.tree):
        tree.rebuild(sc)
    rows = [i for i, it in enumerate(s.tree) if it.obj is not None and not it.is_part]
    assert len(rows) >= 2
    made = []
    real = logic.Tree.__init__
    monkeypatch.setattr(logic.Tree, "__init__", lambda self, *a, **k: (made.append(1), real(self, *a, **k))[1])
    s.tree_index = rows[1]
    want = {o.name for o in tree.row_objects(sc, s.tree[rows[1]]) if o.visible_get() and not o.hide_select}
    assert {o.name for o in bpy.context.selected_objects} == want
    s.tree_index = rows[0]
    want = {o.name for o in tree.row_objects(sc, s.tree[rows[0]]) if o.visible_get() and not o.hide_select}
    assert {o.name for o in bpy.context.selected_objects} == want
    assert s["tree_index"] == rows[0]
    assert len(made) <= 1                    # one walk of the model at most, kept for the next click
