"""Task 0803a: attempts to break the swinging load, by a tester who did not write it (the solver, the keys, Stop)."""
import math
import os
import sys

import bpy
import numpy as np
import pytest
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, joints, swing  # noqa: E402
from fresing_render.core import swing as S  # noqa: E402

LIVELY = S.STYLES["LIVELY"]


@pytest.fixture()
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield bpy.context.scene
    swing.FORCE_PASS[0] = False
    fresing_render.unregister()


def cube(scene, name, at, parent=None, size=0.4):
    s = size / 2
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, y, z) for x in (-s, s) for y in (-s, s) for z in (-s, s)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    ob[build.PROP_KIND], ob[build.PROP_UID], ob[build.PROP_NAME] = "part", name.lower(), name
    ob.parent, ob.location = parent, at
    return ob


def rig(scene, root_matrix=None, tag="", style="LIVELY", down=(0, 0, -1)):
    """A trolley that slides along x and a hook under it that slides down 'down'; model root placed at will."""
    root = bpy.data.objects.new("Model" + tag, None)
    scene.collection.objects.link(root)
    root[build.PROP_KIND], root[build.PROP_ROOT] = "assembly", True
    root[build.PROP_UID], root[build.PROP_NAME] = "root" + tag, "Model" + tag
    trolley = cube(scene, "Trolley" + tag, (0, 0, 10), root)
    hook = cube(scene, "Hook" + tag, (0, 0, 9), root)
    bpy.context.view_layer.update()
    joints.create(scene, "SLIDE", [trolley, hook], (0, 0, 10), (1, 0, 0), name="Travel" + tag)
    joints.create(scene, "SLIDE", [hook], (0, 0, 10), down, name="Hoist" + tag)
    for n in ("Travel", "Hoist"):
        j = joints.find(scene, n + tag)
        j.use_limits = False
        joints.set_value(j, 0.0)
    joints.set_value(joints.find(scene, "Hoist" + tag), 3.0)
    if root_matrix is not None:
        root.matrix_world = root_matrix
    joints.find(scene, "Hoist" + tag).swing = style
    bpy.context.view_layer.update()
    return root, trolley, hook


def film(scene, *steps, name="A", fps="30", tail=1.0):
    a = scene.fresing.animations.add()
    a.name, a.fps, a.tail = name, fps, tail
    for j, t, d, to in steps:
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration = "JOINT", j, t, d
        if joints.find(scene, j).kind == "SLIDE":
            b.to_dist = to
        else:
            b.to_angle = to
    return a


def go(scene, tag=""):
    return film(scene, ("Travel" + tag, 0.0, 1.5, 4.0), ("Travel" + tag, 3.0, 0.5, 4.0))


def at(ob, f):
    bpy.context.scene.frame_set(f)
    return np.array(ob.matrix_world)


def off_dir(scene, tag="", hook=None):
    """How far (m) the built hook is from where the solver's direction says it hangs, at the widest frame."""
    j = joints.find(scene, "Hoist" + tag)
    r = next(x for x in swing.LAST if x["joint"] == j.name)
    f = int(np.argmax(r["angle"]))
    assert math.degrees(r["angle"][f]) > 1.0
    M, F = at(j.motion, f + 1), np.array(j.frame.matrix_world)
    reach = np.linalg.norm(M[:3, 3] - F[:3, 3])
    return np.linalg.norm(M[:3, 3] - (r["pivot"][f] + r["dir"][f] * reach))


def state(scene):
    out = {}
    for o in scene.objects:
        ad = o.animation_data
        out[o.name] = (o.rotation_mode, tuple(o.delta_location), tuple(o.delta_rotation_euler),
                       tuple(np.round(np.array(o.matrix_world), 5).ravel()), sorted(k for k in o.keys()),
                       ad.action.name if ad and ad.action else "")
    return out


# --- the solver ------------------------------------------------------------------------------------------------------

def slew(n, v=2.0):
    p = np.zeros((n, 3))
    p[:, 0] = np.clip((np.arange(n) - 5) / 30 * v, 0, 4)
    return p


@pytest.mark.parametrize("a, b, frames", [(40, 1, 1), (1, 40, 1), (40, 0.6, 6), (40, 1, 3)])
def test_a_hoist_in_almost_no_time_is_solved(a, b, frames):
    u = S.solve(slew(120), np.interp(np.arange(120), [40, 40 + frames], [a, b]), 30.0, LIVELY)
    assert np.isfinite(u).all() and np.allclose(np.linalg.norm(u, axis=1), 1.0)


@pytest.mark.parametrize("n", [1, 2, 3])
def test_very_short_films(n):
    assert np.isfinite(S.solve(slew(n), np.full(n, 5.0), 30.0, LIVELY)).all()


@pytest.mark.parametrize("fps", [1.0, 2.0, 120.0, 1000.0, 30 / 1.001])
def test_odd_frame_rates_and_a_rope_through_zero(fps):
    for ln in (np.full(90, 5.0), np.linspace(3, -3, 90), np.full(90, 200.0)):
        u = S.shown(S.solve(slew(90), ln, fps, LIVELY), LIVELY)
        assert np.isfinite(u).all() and S.angles(u).max() < LIVELY.top + 1e-6


# --- where the crane stands ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name, M", [
    ("turned", Matrix.Translation((5, 3, 0)) @ Matrix.Rotation(math.radians(90), 4, "Z")),
    ("small", Matrix.Rotation(0.7, 4, "Z") @ Matrix.Scale(0.5, 4)),
    pytest.param("mirrored", Matrix.Scale(-1, 4, (1, 0, 0))),
])
def test_a_model_placed_any_way(scene, name, M):
    _r, _t, hook = rig(scene, M)
    animation.bake(scene, go(scene))
    assert off_dir(scene) < 2e-3, name


def test_a_frame_in_quaternions(scene):
    rig(scene)
    j = joints.find(scene, "Hoist")
    j.frame.rotation_mode = "QUATERNION"
    bpy.context.view_layer.update()
    a = go(scene)
    before = state(scene)
    animation.bake(scene, a)
    assert off_dir(scene) < 2e-3
    animation.clear_keys(scene, forget=True)
    scene.frame_set(1)
    now = state(scene)[j.frame.name]
    assert np.allclose(now[3], before[j.frame.name][3], atol=1e-4)
    assert now[0] == before[j.frame.name][0]


@pytest.mark.parametrize("style", ["NONE", "LIVELY"])
def test_a_delta_of_the_users_own_stays(scene, style):
    rig(scene, style=style)
    j = joints.find(scene, "Hoist")
    j.frame.delta_location = (0.0, 0.5, 0.0)
    bpy.context.view_layer.update()
    a = go(scene)
    before = np.array(j.motion.matrix_world)
    animation.bake(scene, a)
    first = at(j.motion, 1)
    animation.clear_keys(scene, forget=True)
    bpy.context.view_layer.update()
    assert np.allclose(np.array(j.motion.matrix_world), before, atol=1e-5)
    assert np.allclose(first, before, atol=1e-5)


# --- steps, joints ---------------------------------------------------------------------------------------------------

def test_an_instant_hoist_step_builds(scene):
    rig(scene)
    j = joints.find(scene, "Hoist")
    joints.set_value(j, 40.0)
    a = film(scene, ("Travel", 0.0, 1.5, 4.0), ("Hoist", 1.0, 0.0, 1.0), ("Travel", 3.0, 0.5, 4.0))
    animation.bake(scene, a)
    assert scene.fresing.anim_baked == "A"
    assert np.isfinite(swing.LAST[0]["dir"]).all()


def test_a_hoist_that_follows_with_an_offset(scene):
    rig(scene)
    box = cube(scene, "Drum", (3, 0, 0), bpy.data.objects["Model"])
    bpy.context.view_layer.update()
    joints.create(scene, "ROTATE", [box], (3, 0, 0), (0, 1, 0), name="Drum")
    d = joints.find(scene, "Drum")
    d.use_limits = False
    joints.set_follows(scene, joints.find(scene, "Hoist"), "Drum", ratio=0.5, offset_value=2.0)
    a = go(scene)
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.to_angle = "JOINT", "Drum", 0.5, 2.0, 3.0
    got = []
    for way in (False, True):
        swing.FORCE_PASS[0] = way
        animation.bake(scene, a)
        got.append(swing.LAST[0])
    assert not got[0]["read"] and got[1]["read"]
    assert np.abs(got[0]["length"] - got[1]["length"]).max() < 1e-3
    assert np.abs(got[0]["dir"] - got[1]["dir"]).max() < 1e-4


def test_limits_hold_a_keyed_value_the_same_both_ways(scene):
    rig(scene)
    j = joints.find(scene, "Travel")
    j.slide_min, j.slide_max, j.use_limits = 0.0, 2.0, True
    a = go(scene)
    got = []
    for way in (False, True):
        swing.FORCE_PASS[0] = way
        animation.bake(scene, a)
        got.append(swing.LAST[0]["pivot"].copy())
    assert np.abs(got[0] - got[1]).max() < 1e-4


def test_a_slanted_hoist_hangs_plumb_and_says_so(scene):
    """A slide 25 deg off plumb: a rope hangs plumb whatever the slide does – Build says that it does."""
    rig(scene, down=(math.sin(math.radians(25)), 0, -math.cos(math.radians(25))))
    out = animation.bake(scene, film(scene, ("Travel", 0.0, 1.0, 0.0)))
    assert tilt(joints.find(scene, "Hoist").motion) < 0.05
    assert any("25° off plumb" in w for w in out["warnings"])


def test_a_key_changed_by_hand_is_said(scene):
    """Hoses, cables and the swing are worked out before the keys changed by hand are laid: Build says so."""
    rig(scene)
    a = go(scene)
    assert not any("changed by hand" in w for w in animation.bake(scene, a)["warnings"])
    swing._curves(joints.find(scene, "Travel").motion)[0].keyframe_points.insert(20, -1.0)
    out = animation.bake(scene, a)
    assert scene.get(animation.KEPT) and any("changed by hand" in w for w in out["warnings"])


def test_hiding_the_hook_in_the_film_changes_no_swing(scene):
    rig(scene)
    a = go(scene)
    for k, t in (("HIDE", 0.5), ("SHOW", 2.5)):
        b = a.blocks.add()
        b.kind, b.start, b.duration, b.target_uid, b.target_name = k, t, 0.0, "hook", "Hook"
    got = []
    for way in (False, True):
        swing.FORCE_PASS[0] = way
        animation.bake(scene, a)
        got.append(swing.LAST[0]["dir"])
    assert np.abs(got[0] - got[1]).max() < 1e-5


# --- Stop, and changes after Build -----------------------------------------------------------------------------------

def test_stop_puts_everything_back(scene):
    rig(scene)
    a = go(scene)
    animation.bake(scene, a)                       # (the first Build may add the app's own ids)
    animation.clear_keys(scene, forget=True)
    scene.frame_set(1)
    before = state(scene)
    keys = sorted(scene.keys())
    for _ in range(3):
        animation.bake(scene, a)
        scene.frame_set(40)
    animation.clear_keys(scene, forget=True)
    assert state(scene) == before and sorted(scene.keys()) == keys
    assert not [x for x in bpy.data.actions if x.users == 0]


def test_none_is_the_same_as_without_the_feature(scene, monkeypatch):
    _r, _t, hook = rig(scene, style="NONE")
    a = go(scene)
    animation.bake(scene, a)
    one, s1 = [at(hook, f) for f in range(1, 60, 7)], state(scene)
    animation.clear_keys(scene, forget=True)
    monkeypatch.setattr(swing, "bake", lambda *_a: [])
    monkeypatch.setattr(swing, "after_clear", lambda *_a: None)
    animation.bake(scene, a)
    assert np.array_equal(one, [at(hook, f) for f in range(1, 60, 7)]) and state(scene) == s1


@pytest.mark.parametrize("what", ["remove", "rename", "to_none", "del_frame", "del_hook", "del_motion", "turn_kind"])
def test_changes_after_build_then_stop(scene, what):
    _r, trolley, hook = rig(scene)
    a = go(scene)
    j = joints.find(scene, "Hoist")
    before = np.array(hook.matrix_world)
    animation.bake(scene, a)
    scene.frame_set(int(np.argmax(swing.LAST[0]["angle"])) + 1)
    if what == "remove":
        joints.remove(scene, j)
    elif what == "rename":
        j.name = "Winch"
    elif what == "to_none":
        j.swing = "NONE"
    elif what == "del_frame":
        bpy.data.objects.remove(j.frame)
    elif what == "del_motion":
        scene.collection.objects.unlink(j.motion)
    elif what == "del_hook":
        bpy.data.objects.remove(hook)
    elif what == "turn_kind":
        joints.set_kind(scene, j, "ROTATE")
    animation.clear_keys(scene, forget=True)
    bpy.context.view_layer.update()
    if what in ("remove", "rename", "to_none"):
        now = np.array(hook.matrix_world)
        assert np.allclose(now[:3, :3], before[:3, :3], atol=1e-5)
        if what != "remove":
            assert np.allclose(now, before, atol=1e-5)
    animation.bake(scene, a)                       # and Build again does not fail
    animation.clear_keys(scene, forget=True)


def test_the_frame_deleted_by_hand_in_the_outliner(scene):
    rig(scene)
    j = joints.find(scene, "Hoist")
    scene.collection.objects.unlink(j.frame)       # (X deletes it from the scene; the joint still points at it)
    animation.bake(scene, go(scene))


def test_none_after_own_swing_keys(scene):
    """A key on the swing changed by hand, then None: no swing key comes back."""
    rig(scene)
    a = go(scene)
    animation.bake(scene, a)
    j = joints.find(scene, "Hoist")
    fc = next(c for c in swing._curves(j.frame) if c.data_path == "delta_rotation_euler" and np.ptp(
        [k.co[1] for k in c.keyframe_points]) > 1e-4)
    for k in fc.keyframe_points[20:24]:
        k.co[1] += 0.2
    fc.update()
    j.swing = "NONE"
    animation.bake(scene, a)
    assert not [c for c in swing._curves(joints.find(scene, "Hoist").frame) if c.data_path in swing.PATHS]


def test_save_open_stop(scene, tmp_path):
    rig(scene)
    before = np.array(bpy.data.objects["Hook"].matrix_world)
    animation.bake(scene, go(scene))
    scene.frame_set(int(np.argmax(swing.LAST[0]["angle"])) + 1)
    p = str(tmp_path / "s.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    bpy.ops.wm.open_mainfile(filepath=p)
    sc = bpy.context.scene
    hook = bpy.data.objects["Hook"]
    assert np.abs(np.array(hook.matrix_world) - before).max() > 1e-2
    animation.clear_keys(sc, forget=True)
    bpy.context.view_layer.update()
    assert np.allclose(np.array(hook.matrix_world), before, atol=1e-5)
    assert joints.find(sc, "Hoist").swing == "LIVELY"


def test_a_hook_on_a_hook_that_does_not_swing(scene):
    """The upper hook runs flat (it cannot swing): the lower one is not told that it swings along with it."""
    _r, trolley, hook = rig(scene)
    joints.find(scene, "Travel").swing = "LIVELY"          # a flat slide carries the hoist
    out = animation.bake(scene, go(scene))
    assert [r["joint"] for r in swing.LAST] == ["Hoist"], out["warnings"]


def test_two_cranes_and_a_second_scene(scene):
    rig(scene)
    rig(scene, Matrix.Translation((0, 20, 0)), tag=" 2")
    a = go(scene)
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.to_dist = "JOINT", "Travel 2", 0.0, 1.0, -3.0
    animation.bake(scene, a)
    assert len(swing.LAST) == 2 and off_dir(scene) < 2e-3 and off_dir(scene, " 2") < 2e-3
    other = bpy.data.scenes.new("Other")
    animation.clear_keys(other)
    assert any(np.ptp([k.co[1] for k in c.keyframe_points]) > 1e-4
               for c in swing._curves(joints.find(scene, "Hoist").frame))


# --- the lift --------------------------------------------------------------------------------------------------------

def lift(scene):
    from swing_scenes import mobile
    c, ld, a, hoist = mobile(scene, "LIVELY")
    animation.bake(scene, a)
    r = swing.LAST[0]
    f = int(np.argmax(r["angle"]))
    scene.frame_set(f + 1)
    return c, ld, a, joints.find(scene, hoist), math.degrees(r["angle"][f])


def tilt(ob):
    return math.degrees(math.acos(min(1.0, abs(ob.matrix_world.to_3x3().normalized().col[2].z))))


def test_set_down_at_a_frame_where_it_swings(scene):
    from fresing_render.blender import lifting
    c, ld, _a, _j, top = lift(scene)
    assert top > 1.0
    lifting.set_down(scene, ld, c)
    animation.clear_keys(scene, forget=True)
    bpy.context.view_layer.update()
    assert tilt(ld.hang) < 0.05


def test_hung_again_at_a_frame_where_it_swings(scene):
    from fresing_render.blender import lifting
    c, ld, _a, j, _top = lift(scene)
    lifting.hang(scene, c, ld)
    animation.clear_keys(scene, forget=True)
    bpy.context.view_layer.update()
    assert tilt(ld.hang) < 0.05


def test_a_copy_made_at_a_frame_where_it_swings(scene):
    """Copy and paste of the model while built: the copy keeps the choice and hangs straight."""
    from fresing_render.blender import copy
    root, _t, hook = rig(scene)
    animation.bake(scene, go(scene))
    scene.frame_set(int(np.argmax(swing.LAST[0]["angle"])) + 1)
    copy.paste(scene, [root])
    new = [x for x in scene.fresing.joints if x.name.startswith("Hoist") and x.name != "Hoist"]
    assert new and new[0].swing == "LIVELY"
    animation.clear_keys(scene, forget=True)
    bpy.context.view_layer.update()
    assert tilt(new[0].motion) < 1e-2 and tilt(hook) < 1e-2


def test_brought_from_a_project_saved_while_it_swings(scene, tmp_path):
    from fresing_render.blender import copy
    rig(scene)
    animation.bake(scene, go(scene))
    scene.frame_set(int(np.argmax(swing.LAST[0]["angle"])) + 1)
    p = str(tmp_path / "b.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    fresing_render.unregister()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    sc = bpy.context.scene
    copy.bring(sc, p)
    bpy.context.view_layer.update()
    j = joints.find(sc, "Hoist")
    assert j.swing == "LIVELY" and tilt(j.motion) < 1e-2 and not any(j.frame.delta_rotation_euler)


def test_a_joint_made_at_a_frame_where_it_swings(scene):
    _r, _t, hook = rig(scene)
    before = np.array(hook.matrix_world)
    animation.bake(scene, go(scene))
    scene.frame_set(int(np.argmax(swing.LAST[0]["angle"])) + 1)
    joints.create(scene, "ROTATE", [hook], (0, 0, 0), (0, 0, 1), name="Swivel")
    bpy.context.view_layer.update()
    assert np.allclose(np.array(hook.matrix_world), before, atol=1e-5)


def test_a_rope_reeved_at_a_frame_where_it_swings(scene):
    from fresing_render.blender import lifting_rope
    from swing_scenes import mobile

    def rope():
        bpy.context.view_layer.update()
        ob = next(r.obj for r in c.rope_objects if r.obj and r.obj.name.startswith("FR rope"))
        e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return np.array([e.matrix_world @ v.co for v in e.to_mesh().vertices])
    c, _ld, a, _hoist = mobile(scene, "LIVELY")
    lifting_rope.reeve(scene, c)
    before = rope()
    animation.bake(scene, a)
    scene.frame_set(int(np.argmax(swing.LAST[0]["angle"])) + 1)
    lifting_rope.reeve(scene, c)
    animation.clear_keys(scene, forget=True)
    assert np.abs(rope() - before).max() < 1e-3
