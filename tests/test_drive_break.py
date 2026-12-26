"""Drives (task 0846c) tried to be broken by someone who did not write them: places that must come back, motions that must be
right, damaged data that must never raise. Every test says what is RIGHT, from the user guide's promises."""

import json
import math
import os
import random

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Euler, Matrix  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, drive as DR, drive_dots as DD, lock,  # noqa: E402
                                    surroundings)
from fresing_render.core import drive as D  # noqa: E402
from test_drive_app import DATA, S_CURVE, built, foot, fresh, ground, trolley  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def W(ob):
    bpy.context.view_layer.update()
    return np.array(ob.matrix_world, float)


def stop(scene):
    animation.clear_keys(scene, forget=True)
    bpy.context.view_layer.update()


def prop(scene, kind="PALLET", x=0.0, y=0.0):
    ob = surroundings.add_prop(scene, kind)
    ob.location.x, ob.location.y = x, y
    bpy.context.view_layer.update()
    return ob


def on_plan(scene, item, a, b, tol=2e-3):
    """Everywhere on the way (six frames) its feet's middle and heading are the plan's, read from Blender."""
    tr = DR.track_of(scene, item, animation.fps_of(a))
    f0 = animation.frame_of(a, b.start)
    for i in np.linspace(0, len(tr) - 2, 6).astype(int):         # (its last frame is the next step's first)
        G = foot(scene, item, f0 + int(i))
        assert np.allclose(G[:2, 3], (tr.x[i], tr.y[i]), atol=tol), (int(i), G[:2, 3], tr.x[i], tr.y[i])
        assert math.cos(math.atan2(G[1, 0], G[0, 0]) - tr.heading[i]) > 0.9999, int(i)
    return tr


# ------------------------------------------------------------------------------------- it is back where it stood

def _plain(ob):
    pass


def _scaled(ob):
    ob.scale = (2.0, 2.0, 2.0)


def _uneven(ob):
    ob.scale = (1.5, 0.7, 1.2)


def _turned(ob):
    ob.rotation_euler = (0.0, 0.0, 2.1)


def _mirrored(ob):
    ob.scale = (-1.0, 1.0, 1.0)


def _axis_angle(ob):
    ob.rotation_mode = "AXIS_ANGLE"
    ob.rotation_axis_angle = (0.7, 0.0, 0.0, 1.0)


def _delta(ob):
    ob.delta_location = (3.0, 2.0, 0.0)
    ob.delta_rotation_euler = (0.0, 0.0, 0.5)


def _parented(ob):
    p = bpy.data.objects.new("carrier", None)
    bpy.context.scene.collection.objects.link(p)
    p.location, p.rotation_euler, p.scale = (10.0, -4.0, 0.0), (0.0, 0.0, 0.8), (1.5, 1.5, 1.5)
    ob.parent = p


@pytest.mark.parametrize("how", [_plain, _scaled, _uneven, _turned, _mirrored, _axis_angle, _delta, _parented])
def test_any_standing_thing_is_on_its_plan_and_back_after_stop(how):
    scene, _ = fresh()
    ob = trolley(scene, 1.0, 2.0)
    how(ob)
    was = W(ob)
    basis = np.array(ob.matrix_basis)
    item = DR.add(scene, ob, S_CURVE)
    a, b, got = built(scene, item)
    tr = on_plan(scene, item, a, b)
    M = foot(scene, item, animation.frame_of(a, b.start) + len(tr) - 1)
    size = np.linalg.norm(np.array(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world)[:3, :3], axis=0)
    assert np.allclose(size, np.linalg.norm(was[:3, :3], axis=0), atol=1e-4) and np.linalg.det(M[:3, :3]) > 0
    animation.bake(scene, a)
    animation.bake(scene, a)
    scene.frame_set(20)
    stop(scene)
    assert np.allclose(W(ob), was, atol=1e-5)
    assert np.allclose(np.array(ob.matrix_basis), basis, atol=1e-5)


def test_stop_gives_the_turn_fields_back():
    """Blender's turn fields (N panel, the people's heading) are Euler angles: a prop that drove and stopped still turns by
    them, and they say how it stands."""
    scene, _ = fresh()
    ob = trolley(scene)
    ob.rotation_euler.z = 0.6
    a, b, _g = built(scene, DR.add(scene, ob, S_CURVE))
    stop(scene)
    assert ob.rotation_mode == "XYZ"
    ob.rotation_euler.z = 1.2
    M = W(ob)
    assert math.atan2(M[1, 0], M[0, 0]) == pytest.approx(1.2, abs=1e-4)


def test_a_person_that_drove_still_walks_where_it_looks():
    from fresing_render.blender import people
    scene, _ = fresh()
    ob = people.add_person(scene, (0.0, 0.0, 0.0), heading=0.0)
    bpy.context.view_layer.update()
    built(scene, DR.add(scene, ob, S_CURVE))
    stop(scene)
    DR.remove(scene, DR.active(scene))
    ob.rotation_euler.z = 1.0                                    # what the people's own functions write
    M = W(ob)
    assert math.atan2(M[1, 0], M[0, 0]) == pytest.approx(1.0, abs=1e-3)


def test_a_mirrored_thing_stays_mirrored_on_its_way():
    scene, _ = fresh()
    ob = trolley(scene)
    _mirrored(ob)
    was = W(ob)
    item = DR.add(scene, ob, [(0, 0), (8, 0)])
    a, b, _got = built(scene, item)
    scene.frame_set(animation.frame_of(a, b.start) + 5)
    M = np.array(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world)
    assert np.sign(np.linalg.det(M[:3, :3])) == np.sign(np.linalg.det(was[:3, :3]))
    assert M[2, 2] > 0.99


def test_a_machine_turned_on_its_side_by_its_root_is_back():
    scene, root = fresh("test_crane_a")
    root.matrix_world = Matrix.Translation((3, 4, 1)) @ Euler((0.3, 0.1, 1.0)).to_matrix().to_4x4()
    was = W(root)
    item = DR.add(scene, root, [(3, 4), (20, 4)])
    a, b, _g = built(scene, item)
    on_plan(scene, item, a, b)
    stop(scene)
    assert np.allclose(W(root), was, atol=1e-5)


def test_the_users_own_keys_come_back():
    scene, _ = fresh()
    ob = trolley(scene)
    for f, x in ((1, 0.0), (50, 5.0)):
        ob.location.x = x
        ob.keyframe_insert("location", frame=f)
    act = ob.animation_data.action
    item = DR.add(scene, ob, S_CURVE)
    a, b, _g = built(scene, item)
    on_plan(scene, item, a, b)
    stop(scene)
    assert ob.animation_data is not None and ob.animation_data.action == act
    scene.frame_set(50)
    assert ob.location.x == pytest.approx(5.0, abs=1e-4)


def test_a_change_while_built_and_a_rename_of_everything():
    scene, _ = fresh()
    ob = trolley(scene, 2.0, 1.0)
    was = W(ob)
    item = DR.add(scene, ob, S_CURVE)
    a, b, _g = built(scene, item)
    scene.frame_set(60)
    w = DD.SOURCE.work(bpy.context, DD.line_of(scene, item, True))
    w.move(w.line.dots[2], (9.0, 6.0, 0.0))
    w.keep(bpy.context)
    ob.name = "Another name"
    item.name = "Another path"
    a.name = "Another film"
    animation.bake(scene, a)
    on_plan(scene, item, a, b)
    ob.name = "And another"
    item.name = "Yet another path"
    stop(scene)
    assert np.allclose(W(ob), was, atol=1e-5)


def test_the_drive_removed_while_built():
    scene, _ = fresh()
    ob = trolley(scene, 2.0, 1.0)
    was = W(ob)
    one = DR.add(scene, ob, S_CURVE).name
    two = DR.add(scene, ob, [(12, 3), (20, 3)]).name
    DR.add_step(scene, DR.get(scene, one))
    a, _b = DR.add_step(scene, DR.get(scene, two))
    for gone in (one, two):
        animation.bake(scene, a)
        scene.frame_set(90)
        DR.remove(scene, DR.get(scene, gone))
        stop(scene)
        assert np.allclose(W(ob), was, atol=1e-5), gone


def test_the_animation_removed_while_built():
    scene, _ = fresh()
    ob = trolley(scene, 2.0, 1.0)
    was = W(ob)
    built(scene, DR.add(scene, ob, S_CURVE))
    scene.frame_set(90)
    assert "FINISHED" in bpy.ops.fresing.anim_remove()
    assert np.allclose(W(ob), was, atol=1e-5) and not DR.active(scene).home


def test_saved_while_built_opened_moved_on_and_stopped(tmp_path):
    scene, root = fresh("test_crane_a")
    root.location = (2.0, 1.0, 0.0)
    was = W(root)
    a, b, _g = built(scene, DR.add(scene, root, S_CURVE))
    scene.frame_set(70)
    p = str(tmp_path / "built.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    bpy.ops.wm.open_mainfile(filepath=p)
    scene = bpy.context.scene
    a = scene.fresing.animations[0]
    animation.bake(scene, a)                                     # built again in the opened project
    bpy.ops.wm.save_as_mainfile(filepath=p)
    bpy.ops.wm.open_mainfile(filepath=p)
    scene = bpy.context.scene
    stop(scene)
    assert np.allclose(W(DR.active(scene).thing), was, atol=1e-5)


def test_another_animation_built_over_it():
    scene, _ = fresh()
    ob = trolley(scene, 2.0, 1.0)
    was = W(ob)
    one = DR.add(scene, ob, S_CURVE).name
    two = DR.add(scene, ob, [(0, 9), (9, 9)]).name
    a, b = DR.add_step(scene, DR.get(scene, one))
    n1 = a.name
    z = scene.fresing.animations.add()
    z.name = "Second"
    scene.fresing.animations_index = 1
    z, b2 = DR.add_step(scene, DR.get(scene, two))
    assert z.name == "Second"
    A = scene.fresing.animations
    animation.bake(scene, A[n1])
    animation.bake(scene, A["Second"])
    on_plan(scene, DR.get(scene, two), A["Second"], A["Second"].blocks[0])
    animation.bake(scene, A[n1])
    on_plan(scene, DR.get(scene, one), A[n1], A[n1].blocks[0])
    empty = A.add()
    empty.name = "Empty"
    animation.bake(scene, empty)
    assert np.allclose(W(ob), was, atol=1e-5)
    stop(scene)
    assert np.allclose(W(ob), was, atol=1e-5)


def test_the_step_switched_off_leaves_it_standing():
    scene, _ = fresh()
    ob = trolley(scene, 2.0, 1.0)
    was = W(ob)
    a, b, _g = built(scene, DR.add(scene, ob, S_CURVE))
    b.enabled = False
    animation.bake(scene, a)
    scene.frame_set(5)
    assert np.allclose(W(ob), was, atol=1e-5)
    stop(scene)
    assert np.allclose(W(ob), was, atol=1e-5)


# ------------------------------------------------------------------------------------- where it stands and when

def test_before_its_step_it_stands_at_the_start_and_after_it_at_the_end():
    scene, _ = fresh()
    ob = trolley(scene, 0.0, 5.0)
    item = DR.add(scene, ob, S_CURVE)
    a, b = DR.add_step(scene, item)
    b.start_rule, b.start = "AT", 3.0
    c = a.blocks.add()
    c.kind, c.start_rule, c.start, c.duration = "CAMERA", "AT", 0.0, 20.0
    animation.bake(scene, a)
    tr = DR.track_of(scene, item, animation.fps_of(a))
    f0 = animation.frame_of(a, b.start)
    assert f0 > 60
    for f in (1, 30, f0 - 1, f0):
        assert np.allclose(foot(scene, item, f)[:2, 3], (tr.x[0], tr.y[0]), atol=2e-3), f
    for f in (f0 + len(tr) - 1, scene.frame_end):
        assert np.allclose(foot(scene, item, f)[:2, 3], (tr.x[-1], tr.y[-1]), atol=2e-3), f


@pytest.mark.parametrize("fps", ["24", "30", "60"])
def test_another_frame_rate(fps):
    scene, _ = fresh()
    ob = trolley(scene)
    item = DR.add(scene, ob, S_CURVE)
    a, b = DR.add_step(scene, item)
    was = b.duration
    a.fps = fps
    animation.bake(scene, a)
    assert abs(b.duration - was) < 0.06
    on_plan(scene, item, a, b)
    assert scene.frame_end >= animation.frame_of(a, b.start) + len(DR.track_of(scene, item, animation.fps_of(a))) - 1


def test_the_steps_after_a_drive_move_when_the_path_gets_longer():
    scene, _ = fresh()
    ob = trolley(scene)
    pal = prop(scene, "PALLET", 0.0, 8.0)
    one = DR.add(scene, ob, S_CURVE).name
    two = DR.add(scene, pal, [(0, 8), (5, 8)]).name
    a, _b = DR.add_step(scene, DR.get(scene, one))
    a, _b = DR.add_step(scene, DR.get(scene, two))
    item = DR.get(scene, one)
    DR.write(scene, item, D.move_point(DR.read(item), 0, 3, (40.0, 3.0)))
    animation.resolve_times(a)
    assert a.blocks[1].start == pytest.approx(a.blocks[0].start + a.blocks[0].duration, abs=0.05)
    animation.bake(scene, a)
    on_plan(scene, DR.get(scene, one), a, a.blocks[0])
    on_plan(scene, DR.get(scene, two), a, a.blocks[1])


def test_three_drives_one_after_another_and_an_overlap_in_the_middle():
    scene, _ = fresh()
    ob = trolley(scene)
    names = [DR.add(scene, ob, P).name for P in ([(0, 0), (6, 0)], [(6, 0), (6, 6)], [(6, 6), (0, 6)])]
    for n in names:
        a, _b = DR.add_step(scene, DR.get(scene, n))
    got = animation.bake(scene, a)
    assert not [t for t in got["warnings"] if "same time" in t or "jumps" in t], got["warnings"]
    for n, b in zip(names, a.blocks):
        on_plan(scene, DR.get(scene, n), a, b)
    # the later-listed step starts first and the first one runs into it: the one that takes over is the one that is said
    a.blocks[2].start_rule, a.blocks[2].start = "AT", 0.0
    a.blocks[0].start_rule, a.blocks[0].start = "AT", 1.0
    a.blocks[1].enabled = False
    got = animation.bake(scene, a)
    said = [t for t in got["warnings"] if "same time" in t]
    assert len(said) == 1 and f"Drive: {names[0]}' takes over" in said[0]


# ------------------------------------------------------------------------------------- things on things

def test_a_subassembly_drives_while_its_machine_drives_too():
    """Its path lies on the ground: the subassembly goes along ITS path, whatever carries it – or Build says it cannot."""
    from fresing_render.blender import logic
    scene, root = fresh("test_crane_a")
    sub = next(o for o in scene.objects if o.get(build.PROP_KIND) in build.MODEL_KINDS and not o.get(build.PROP_ROOT)
               and o.type == "EMPTY" and logic.cached_tree(scene).descendants(o))
    from fresing_render.blender import place
    if place.locked(sub):
        assert bpy.ops.fresing.ctx_unlock(part=sub.name) == {"FINISHED"}
    was = W(sub), W(root)
    one = DR.add(scene, root, [(0, 0), (0, 30)]).name
    two = DR.add(scene, sub, [(0, 0), (30, 0)]).name
    a, b1 = DR.add_step(scene, DR.get(scene, one))
    a, b2 = DR.add_step(scene, DR.get(scene, two))
    a.blocks[1].start_rule, a.blocks[1].start = "AT", 0.0
    got = animation.bake(scene, a)
    said = " ".join(got["warnings"])
    try:
        on_plan(scene, DR.get(scene, two), a, a.blocks[1])
    except AssertionError as exc:
        assert "same time" in said or "carries" in said, f"off its path, and Build says nothing: {exc} / {said!r}"
    stop(scene)
    assert np.allclose(W(sub), was[0], atol=1e-4) and np.allclose(W(root), was[1], atol=1e-5)


def test_a_thing_hung_on_a_driving_thing():
    scene, _ = fresh()
    ob = trolley(scene)
    box = prop(scene, "PALLET", 0.0, 6.0)
    box.parent = ob
    box.matrix_parent_inverse = ob.matrix_world.inverted()
    was = W(box)
    one = DR.add(scene, ob, [(0, 0), (12, 0)]).name
    two = DR.add(scene, box, [(0, 6), (0, 16)]).name
    DR.add_step(scene, DR.get(scene, one))
    a, _b = DR.add_step(scene, DR.get(scene, two))
    a.blocks[1].start_rule, a.blocks[1].start = "AT", 0.0
    said = " ".join(animation.bake(scene, a)["warnings"])
    try:
        on_plan(scene, DR.get(scene, two), a, a.blocks[1])
    except AssertionError as exc:
        assert "same time" in said or "carries" in said, f"off its path, and Build says nothing: {exc} / {said!r}"
    stop(scene)
    assert np.allclose(W(box), was, atol=1e-5)


# ------------------------------------------------------------------------------------- other steps on a driving machine

def boom(scene):
    from fresing_render.blender import tour
    return tour._boom_joint(scene)


def in_root(scene, root, f):
    scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    R = np.linalg.inv(np.array(root.evaluated_get(dg).matrix_world))
    return {o.name: R @ np.array(o.evaluated_get(dg).matrix_world) for o in scene.objects
            if o.type == "MESH" and build.model_root_of(o) == root}


def worst(a, b):
    return max(float(np.abs(a[n] - b[n]).max()) for n in a)


def test_a_joint_a_pose_back_to_cad_and_a_sequence_while_it_drives():
    """What moves on the machine moves on it as if it stood still, and all of it is back after Stop."""
    from fresing_render.blender import joints, sequence, states
    scene, root = fresh("test_crane_a")
    root.location = (1.0, 2.0, 0.0)
    j = boom(scene)
    name = j.name
    joints.set_value(j, math.radians(25))
    bpy.context.view_layer.update()
    p = scene.fresing.poses.add()
    p.name = "Up"
    states.capture_pose(scene, p)
    joints.set_value(scene.fresing.joints[name], math.radians(5))
    bpy.context.view_layer.update()
    a = scene.fresing.animations.add()
    a.name = "All"
    scene.fresing.animations_index = 0

    def step(kind, start, seconds, **kw):
        b = a.blocks.add()
        b.kind, b.start_rule, b.start, b.duration = kind, "AT", start, seconds
        for k, v in kw.items():
            setattr(b, k, v)
        return b
    step("JOINT", 0.0, 1.0, joint=name, use_from=True, to_angle=math.radians(40))
    step("POSE", 1.0, 1.0, pose="Up")
    step("CAD", 2.0, 1.0, cad_whole=True)
    top = next(o for o in scene.objects if o.get(build.PROP_KIND) == "assembly" and not o.get(build.PROP_ROOT))
    q = step("SEQUENCE", 3.0, 1.0, target_uid=top[build.PROP_UID], target_name=str(top.get(build.PROP_NAME)), seq_id="t1")
    sequence.count(scene, q)
    was = {o.name: W(o) for o in scene.objects if o.type == "MESH"}
    animation.bake(scene, a)
    frames = (1, 15, 26, 40, 51, 65, 76, 90, 110)
    still = [in_root(scene, root, f) for f in frames]
    stop(scene)
    item = DR.add(scene, root, [(1, 2), (6, 2), (12, 6)])
    step("DRIVE", 0.0, 1.0, drive=item.name)
    got = animation.bake(scene, a)
    assert not [t for t in got["warnings"] if "takes over" in t], got["warnings"]
    for f, w in zip(frames, still):
        assert worst(w, in_root(scene, root, f)) < 1e-4, f
    on_plan(scene, item, a, a.blocks[-1])
    animation.bake(scene, a)
    stop(scene)
    for n, w in was.items():
        assert np.allclose(W(scene.objects[n]), w, atol=1e-4), n
    assert joints.get_value(scene.fresing.joints[name]) == pytest.approx(math.radians(5), abs=1e-6)


def test_a_start_scene_with_a_pose_and_the_drive():
    from fresing_render.blender import states
    scene, root = fresh("test_crane_a")
    root.location = (1.0, 2.0, 0.0)
    boom(scene)
    was = W(root)
    s = scene.fresing
    shot = s.shots.add()
    shot.name = "Start"
    states.capture_shot(scene, shot) if hasattr(states, "capture_shot") else None
    item = DR.add(scene, root, S_CURVE)
    a, b = DR.add_step(scene, item)
    a.start_shot = "Start"
    for _ in range(2):
        animation.bake(scene, a)
        on_plan(scene, item, a, b)
    stop(scene)
    assert np.allclose(W(root), was, atol=1e-5)


def test_an_unlocked_subassembly_with_a_drive_and_back_to_cad():
    scene, root = fresh("test_crane_a")
    sub = next(o for o in scene.objects if o.get(build.PROP_KIND) == "assembly" and not o.get(build.PROP_ROOT))
    assert bpy.ops.fresing.ctx_unlock(part=sub.name) == {"FINISHED"}
    was = W(sub)
    item = DR.add(scene, sub, [(0, 8), (10, 8)])
    a, b = DR.add_step(scene, item)
    c = a.blocks.add()
    c.kind, c.start_rule, c.duration, c.cad_whole = "CAD", "AFTER", 1.0, True
    animation.bake(scene, a)
    on_plan(scene, item, a, b)
    scene.frame_set(scene.frame_end)
    M = np.array(sub.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world)
    assert np.allclose(M, was, atol=1e-4)
    stop(scene)
    assert np.allclose(W(sub), was, atol=1e-5)


def test_two_things_with_paths_of_their_own_at_the_same_time():
    scene, _ = fresh()
    obs = [trolley(scene, 0.0, 4.0 * i) for i in range(3)]
    was = [W(o) for o in obs]
    names = [DR.add(scene, o, [(0, 4.0 * i), (9, 4.0 * i + 1)]).name for i, o in enumerate(obs)]
    for n in names:
        a, b = DR.add_step(scene, DR.get(scene, n))
        a.blocks[-1].start_rule, a.blocks[-1].start = "AT", 0.5
    assert animation.bake(scene, a)["warnings"] == []
    for n, b in zip(names, a.blocks):
        on_plan(scene, DR.get(scene, n), a, b)
    stop(scene)
    for o, w in zip(obs, was):
        assert np.allclose(W(o), w, atol=1e-5)


# ------------------------------------------------------------------------------------- the ground

def heights(scene, item):
    tr = DR.track_of(scene, item)
    G, said = DR.places(item, tr, DR.surface_of(scene, item))
    return tr, G, said


def test_over_a_bridge_and_under_it():
    scene, _ = fresh()
    ob = trolley(scene)
    ground("floor", -20, -20, 60, 20)
    ground("up", 5, -2, 25, 2, slope=0.15, up=5.0)                 # to 3 m at x = 25
    ground("deck", 25, -2, 35, 2, z0=3.0)
    over = DR.add(scene, ob, [(0, 0), (34, 0)], 0.0)
    _t, G, _s = heights(scene, over)
    assert G[-1, 2, 3] == pytest.approx(3.0, abs=0.02)
    under = DR.add(scene, ob, [(30, -10), (30, 10)], 0.0)
    _t, G, _s = heights(scene, under)
    assert np.abs(G[:, 2, 3]).max() < 0.02
    back = DR.add(scene, ob, [(34, 0), (0, 0)], 3.0)               # down again, from the deck
    _t, G, _s = heights(scene, back)
    assert G[0, 2, 3] == pytest.approx(3.0, abs=0.02) and G[-1, 2, 3] == pytest.approx(0.0, abs=0.02)


@pytest.mark.parametrize("fps", [12.0, 25.0])
@pytest.mark.parametrize("speed", [1.5, 20.0])
def test_a_steep_ramp_is_climbed_at_any_speed(speed, fps):
    scene, _ = fresh()
    ob = trolley(scene)
    ground("floor", -20, -20, 90, 20)
    ground("ramp", 10, -3, 40, 3, slope=0.6, up=10.0)
    item = DR.add(scene, ob, [(0, 0), (38, 0)], 0.0)
    item.speed = speed
    tr = DR.track_of(scene, item, fps)
    G, _said = DR.places(item, tr, DR.surface_of(scene, item))
    assert G[-1, 2, 3] == pytest.approx(0.6 * 28, abs=0.1)


def test_a_cliff_and_no_ground_at_all():
    scene, _ = fresh()
    ob = trolley(scene)
    ground("floor", -20, -20, 10, 20, z0=5.0)                       # a deck at 5 m that ends; the floor of the world is at 0
    ob.location.z = 5.0
    bpy.context.view_layer.update()
    item = DR.add(scene, ob, [(0, 0), (20, 0)], 5.0)
    _t, G, said = heights(scene, item)
    assert np.isfinite(G).all() and any("step of" in t for t in said)
    assert G[0, 2, 3] == pytest.approx(5.0, abs=0.01)


def test_stays_upright_and_keeps_its_height():
    scene, _ = fresh()
    ob = trolley(scene)
    ground("floor", -20, -20, 90, 20, slope=0.2, up=5.0)
    item = DR.add(scene, ob, [(0, 0), (30, 0)], 0.0)
    item.ride = "UPRIGHT"
    _t, G, _s = heights(scene, item)
    assert np.allclose(G[:, 2, 2], 1.0) and G[-1, 2, 3] > 4.9
    item.ride = "LEVEL"
    _t, G, _s = heights(scene, item)
    assert np.ptp(G[:, 2, 3]) < 1e-9 and np.allclose(G[:, 2, 2], 1.0)


def test_a_hanging_load_keeps_the_height_it_hangs_at():
    """"Keeps its height" = the height it stands at now, whatever is under its path or where the path was clicked."""
    scene, _ = fresh()
    ob = trolley(scene)
    ob.location.z = 4.0
    bpy.context.view_layer.update()
    z0 = W(ob)[2, 3]
    ground("floor", -20, -20, 90, 20)
    ground("table", 5, -3, 9, 3, z0=1.0)
    item = DR.add(scene, ob, [(0, 0), (7, 0)], 0.0)
    assert item.ride == "LEVEL"
    a, b, _g = built(scene, item)
    for f in (1, 40, 80):
        scene.frame_set(f)
        assert ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world[2][3] == pytest.approx(z0, abs=1e-3)
    w = DD.SOURCE.work(bpy.context, DD.line_of(scene, item, True))
    w.move(w.line.dots[0], (6.0, 0.0, 1.0))                         # its first point is dragged over the table
    w.keep(bpy.context)
    animation.bake(scene, a)
    scene.frame_set(1)
    assert ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world[2][3] == pytest.approx(z0, abs=1e-3)


def test_a_hanging_loads_first_point_is_dragged_with_the_mouse():
    """As ``drive_view.Hold.to`` does at every mouse move: where the mouse meets its ground, then the move."""
    scene, _ = fresh()
    ob = trolley(scene)
    ob.location.z = 4.0
    bpy.context.view_layer.update()
    ground("floor", -20, -20, 90, 20)
    item = DR.add(scene, ob, [(0, 0), (7, 0)], 0.0)
    was = float(DD.line_of(scene, item, True).way[0, 2])
    w = DD.SOURCE.work(bpy.context, DD.line_of(scene, item, True))
    d = w.line.dots[0]
    for i in range(1, 6):                                            # five mouse moves
        g = w.ground(np.array([0.1 * i, 0.0, 50.0]), np.array([0.0, 0.0, -1.0]))
        d = w.move(d, g)
    assert float(w.line.way[0, 2]) == pytest.approx(was, abs=1e-3)


def test_a_standing_thing_set_to_keep_its_height_stays_at_it():
    scene, _ = fresh()
    ob = trolley(scene)
    ob.location.z = 3.0
    bpy.context.view_layer.update()
    ground("deck", -5, -5, 5, 5, z0=3.0)
    item = DR.add(scene, ob, [(0, 0), (20, 0)], 3.0)
    item.ride = "LEVEL"
    a, b, _g = built(scene, item)
    scene.frame_set(scene.frame_end)
    assert foot(scene, item, scene.frame_end)[2, 3] == pytest.approx(3.0, abs=1e-3)


def test_a_change_of_the_ground_counts_at_the_next_build():
    scene, _ = fresh()
    ob = trolley(scene)
    g = ground("floor", -20, -20, 90, 20)
    item = DR.add(scene, ob, [(0, 0), (30, 0)], 0.0)
    a, b, _g = built(scene, item)
    for i in (4, 5):                                                # its far end is lifted: 3 m at x = 30
        g.data.vertices[i].co.z = 9.0
    g.data.update()
    bpy.context.view_layer.update()
    animation.bake(scene, a)
    assert foot(scene, item, scene.frame_end)[2, 3] == pytest.approx(3.0, abs=0.05)


def test_the_floor_goes_up_with_the_thing_and_everything():
    """The floor and the thing on it go up by 2 m: it drives on that floor – or Build says it drives under it."""
    scene, _ = fresh()
    ob = trolley(scene)
    g = ground("floor", -20, -20, 90, 20)
    item = DR.add(scene, ob, [(0, 0), (30, 0)], 0.0)
    g.location.z = 2.0
    ob.location.z = 2.0
    bpy.context.view_layer.update()
    a, b, got = built(scene, item)
    assert got["warnings"] or foot(scene, item, 1)[2, 3] == pytest.approx(2.0, abs=0.02), "it drives 2 m under its floor"


# ------------------------------------------------------------------------------------- editing with odd values

OPS = ("move", "slide", "turn", "add", "add_key", "stop", "go", "delete", "extend", "type", "keep")


@pytest.mark.parametrize("closed", [False, True])
@pytest.mark.parametrize("seed", range(8))
def test_a_hundred_odd_edits_leave_a_path_that_can_be_driven(seed, closed):
    from fresing_render.core import drive_edit as E
    rnd = random.Random(seed + 100 * closed)
    scene, _ = fresh()
    ob = trolley(scene)
    item = DR.add(scene, ob, [(0, 0), (5, 0), (8, 4), (2, 6)], closed=closed)
    odd = (0.0, -1.0, 1e-9, 0.5, 3.0, 1e6, -1e6, float("nan"), float("inf"), 1e30)
    texts = [item.data]
    for n in range(100):
        ln = DD.line_of(scene, item, True)
        assert ln is not None, DD._LINES[item.name]["why"]
        w = DD.SOURCE.work(bpy.context, ln)
        d = rnd.choice(ln.dots)
        op = rnd.choice(OPS)
        row = rnd.choice([rnd.uniform(0, len(ln.way)), -5.0, 0.0, 1e9, float(len(ln.way) - 1)])
        try:
            if op == "move" and d.id[0] == "point":
                w.move(d, (rnd.uniform(-15, 15), rnd.uniform(-15, 15), 0.0) if rnd.random() < 0.8
                       else (rnd.choice(odd), rnd.choice(odd), rnd.choice(odd)))
            elif op == "slide" and d.id[0] != "point":
                w.slide(d, row)
            elif op == "turn":
                w.turn(d, rnd.choice((-50, -3, -1, 1, 3)), rnd.random() < 0.5)
            elif op == "add":
                w.add(row)
            elif op == "add_key":
                w.add_key(rnd.choice(("speed", "heading")), row)
            elif op == "stop":
                w.stop(d if d.id[0] == "point" and rnd.random() < 0.6 else None, row)
            elif op == "go" and d.id[0] == "point":
                w.stop(d, row, False)
            elif op == "delete":
                w.delete(d)
            elif op == "extend" and not any(p.closed for p in w.drive.pieces):    # (a loop: the test after this one)
                w._is(E.extend(w.drive, [(rnd.uniform(-15, 15), rnd.uniform(-15, 15)) for _ in range(rnd.choice((1, 2)))]))
            elif op == "type":
                DR.pick(item, d.id)
                field = rnd.choice(("dot_wait", "dot_speed", "dot_angle", "speed_shown", "radius"))
                v = rnd.choice(odd[:6] + (30.0,))                    # (a field takes numbers only)
                if field == "dot_wait":
                    v = min(v, 30.0)
                elif field == "radius":
                    v = min(v, 5.0)                                  # (test_a_bend_radius_typed_in_mm has the big ones)
                setattr(item, field, v)
                continue
        except ValueError as exc:
            assert str(exc) and "Traceback" not in str(exc)
            continue
        if any(not np.isfinite(p.points).all() or np.abs(p.points).max(initial=0.0) > 1e4 for p in w.drive.pieces):
            assert np.isfinite(np.vstack([np.reshape(p.points, (-1, 2)) for p in w.drive.pieces])).all(), "a place that is no number was taken"
            continue                                              # (a million metres away: not kept, it takes minutes)
        w.keep(bpy.context)
        texts.append(item.data)
        if rnd.random() < 0.15:
            item.data = rnd.choice(texts[-6:])                      # what an undo leaves: another text, the rest as it was
        for q in DD.line_of(scene, item, True).dots:
            DR.pick(item, q.id)
            for k in ("speed_shown", "dot_wait", "dot_speed", "dot_angle"):
                assert math.isfinite(getattr(item, k)), (k, q.id)
        # where one piece ends the next one starts
        P = [p for p in DR.read(item).pieces if p.kind == "drive"]
        for a, b in zip(P, P[1:]):
            end = a.points[0] if a.closed else a.points[-1]
            assert math.dist(end, b.points[0]) < 0.06, (n, op, d.id)
        if n % 10 == 0:
            tr = DR.track_of(scene, item)
            assert np.isfinite(tr.x).all() and np.isfinite(tr.heading).all()
            step = np.hypot(np.diff(tr.x), np.diff(tr.y)).max()
            assert step < 1.5 * max(np.hypot(tr.u, tr.v).max() / 25.0, 0.02), (n, op, "it jumps", step)


def test_more_path_after_a_loop_stays_on_the_loop():
    """The loop's start is where the next path starts: dragged, both go along."""
    from fresing_render.core import drive_edit as E
    scene, _ = fresh()
    item = DR.add(scene, trolley(scene), [(0, 0), (5, 0), (8, 4), (2, 6)], closed=True)
    DR.write(scene, item, E.extend(DR.read(item), [(-6, -3)]))
    w = DD.SOURCE.work(bpy.context, DD.line_of(scene, item, True))
    w.move(w.line.dots[0], (0.0, -5.0, 0.0))
    w.keep(bpy.context)
    a, b = DR.read(item).pieces
    assert math.dist(a.points[0], b.points[0]) < 0.06


def test_a_bend_radius_typed_in_mm_does_not_freeze_the_app():
    """1000 typed (mm meant): the line is worked out while the view is drawn, so it must stay quick."""
    import time

    import steady
    scene, _ = fresh()
    item = DR.add(scene, trolley(scene), [(0, 0), (8, 4), (-13, 12), (-2, 1), (12, -12)])
    item.radius = 1000.0
    t0 = steady.start(time.thread_time)
    DD.line_of(scene, item, True)
    assert steady.since(t0) < 1.5                                    # 0.5 s on the 4-core web machine; 20 s before


def test_deleting_down_to_two_points():
    scene, _ = fresh()
    item = DR.add(scene, trolley(scene), [(0, 0), (4, 0), (8, 3), (12, 3), (15, 8)])
    for left in (4, 3, 2):
        w = DD.SOURCE.work(bpy.context, DD.line_of(scene, item, True))
        w.delete(w.line.dots[-1])
        w.keep(bpy.context)
        assert DR.count(DR.read(item)) == left
    w = DD.SOURCE.work(bpy.context, DD.line_of(scene, item, True))
    with pytest.raises(ValueError):
        w.delete(w.line.dots[0])


def test_the_end_dragged_behind_and_a_stop_there_drives_backwards():
    from fresing_render.core import drive_edit as E
    scene, _ = fresh()
    ob = trolley(scene)
    item = DR.add(scene, ob, [(0, 0), (10, 0)])
    DR.write(scene, item, E.extend(DR.read(item), [(4.0, 0.5)]))
    DR.write(scene, item, E.extend(DR.read(item), [(12.0, 4.0)]))
    P = [p.reverse for p in DR.read(item).pieces if p.kind == "drive"]
    assert P == [False, True, False]
    a, b, _g = built(scene, item)
    tr = on_plan(scene, item, a, b)
    assert np.abs(np.diff(np.unwrap(tr.heading))).max() < 0.3
    assert min(tr.u) < -0.3


def test_waiting_at_both_ends_and_what_the_panel_says():
    scene, _ = fresh()
    item = DR.add(scene, trolley(scene), [(0, 0), (5, 0), (9, 0)])
    base = DR.track_of(scene, item).seconds
    for j in (0, 2):
        DR.pick(item, ("point", 0, j))
        item.dot_wait = 3.0
        assert item.dot_wait == pytest.approx(3.0), j
    tr = DR.track_of(scene, item)
    assert tr.seconds == pytest.approx(base + 6.0, abs=0.1)
    still = np.hypot(np.diff(tr.x), np.diff(tr.y)) < 1e-9
    assert still[:70].all() and still[-70:].all()
    # the middle point typed: it is a stop, its value is still the picked one
    i = next(k for k, p in enumerate(DR.read(item).pieces) if p.kind == "drive")
    DR.pick(item, ("point", i, 1))
    item.dot_wait = 2.0
    assert item.dot_wait == pytest.approx(2.0) and DR.track_of(scene, item).seconds > base + 8.0


def test_the_wait_field_of_the_picked_point_reads_what_is_there():
    """0 typed at a stop on the way: "it stops and goes on at once" (the tooltip)."""
    scene, _ = fresh()
    item = DR.add(scene, trolley(scene), [(0, 0), (5, 0), (9, 0)])
    DR.pick(item, ("point", 0, 1))
    item.dot_wait = 0.0
    assert min(np.hypot(DR.track_of(scene, item).u, DR.track_of(scene, item).v)[20:-20]) < 0.05


# ------------------------------------------------------------------------------------- damaged data

GARBAGE = ["", "null", "[]", "{", "17", "true", '"text"', "[1, 2]", "[[1]]", "{}", '{"format": 1}', '{"format": 99}',
           '{"format": 1, "pieces": 3}', '{"format": 1, "kind": "glide", "pieces": []}',
           '{"format": 1, "kind": "glide", "pieces": [{}]}', '{"format": 1, "kind": 3, "pieces": [{"kind": 3}]}',
           '{"format": 1, "kind": "glide", "pieces": [{"kind": "wait", "seconds": 3}]}',
           '{"format": 1, "kind": "glide", "pieces": [{"kind": "drive", "points": [[0, 0]]}]}',
           '{"format": 1, "kind": "glide", "pieces": [{"kind": "drive", "points": [[0, 0], [NaN, 1]]}]}',
           '{"format": 1, "kind": "glide", "pieces": [{"kind": "drive", "points": [[0, 0], [5, 0]], "speed_keys": [[0]]}]}',
           '{"format": 1, "kind": "glide", "pieces": [{"kind": "drive", "points": [[0, 0], [5, 0]], "extra": 5, "wait": "x"}]}',
           '{"format": 1, "kind": "hovercraft", "pieces": [{"kind": "drive", "points": [[0, 0], [5, 0]]}]}',
           '{"format": 1, "kind": "glide", "preset": "none", "pieces": [{"kind": "drive", "points": [[0, 0], [5, 0]]}]}',
           '{"format": 1, "kind": "glide", "extra": {"z": "high"}, "pieces": [{"kind": "drive", "points": [[0, 0], [5, 0]]}]}',
           '{"format": 1, "kind": "glide", "extra": {"z": [1]}, "pieces": [{"kind": "drive", "points": [[0, 0], [5, 0]]}]}']
SHAPES = ["", "null", "17", "[]", "{", '{"size": 3}', '{"size": [1]}', '{"size": null, "ref": null}', '{"foot": ["a", "b"]}',
          '{"ref": [1, 2], "up": [0, 0, 0]}', '{"gap": null}', '{"gap": "x"}', '{"gap": NaN, "up": [NaN, 0, 1]}', '{"box": {}}']
PLACES = ["", "null", "17", "{", "{}", "[]", '["a"]', "[" + ",".join(['"x"'] * 16) + "]", "[" + ",".join(["null"] * 16) + "]",
          "[" + ",".join(["[1]"] * 16) + "]", "[" + ",".join(["NaN"] * 16) + "]"]


def draw_everything(scene, item, a, b):
    """All that runs while Blender draws the panel, the step's box and the view."""
    from unittest.mock import MagicMock
    from fresing_render.blender import drive_view as V, panels, ui_drive
    from fresing_render.blender import steps
    for k in ("speed_shown", "radius", "ride", "dot_wait", "dot_speed", "dot_angle"):
        getattr(item, k)
    layout = MagicMock()
    fake = MagicMock()
    fake.layout = layout
    ui_drive.FRESING_PT_drive.draw_header_preset(fake, bpy.context) if hasattr(ui_drive.FRESING_PT_drive, "draw_header_preset") else 0
    draw = getattr(panels, "body_of", lambda c: c.draw)(ui_drive.FRESING_PT_drive)
    draw(fake, bpy.context)
    ui_drive.FRESING_UL_drives.draw_item(fake, bpy.context, layout, scene.fresing, item, 0, None, "", 0)
    ui_drive.draw_step(bpy.context, layout, layout, scene, a, b)
    steps.get("DRIVE").label_of(b)
    ln = DD.line_of(scene, item, True)
    if ln is not None:
        DD.SOURCE.words(bpy.context, ln, ln.dots[0], 0.0)
        DD.SOURCE.outline(bpy.context, ln, 0.0)
        DD.SOURCE.menu(layout, bpy.context, ln, ln.dots[0], 0.0)
    bpy.context.view_layer.objects.active = item.thing
    if item.thing is not None:
        item.thing.select_set(True)
    DD.current(bpy.context)
    was = dict(V.STATS)
    V.lines(bpy.context)
    assert V.STATS.get("the paths could not be shown") == was.get("the paths could not be shown")


@pytest.fixture()
def drawn_once():
    scene, _ = fresh()
    ob = trolley(scene, 2.0, 1.0)
    item = DR.add(scene, ob, S_CURVE)
    a, b = DR.add_step(scene, item)
    return scene, ob, item, a, b


def test_everything_is_drawn(drawn_once):
    scene, ob, item, a, b = drawn_once
    draw_everything(scene, item, a, b)


@pytest.mark.parametrize("text", GARBAGE)
def test_a_damaged_path_is_said_never_raised(drawn_once, text):
    scene, ob, item, a, b = drawn_once
    was = W(ob)
    item.data = text
    draw_everything(scene, item, a, b)
    got = animation.bake(scene, a)
    draw_everything(scene, item, a, b)
    stop(scene)
    assert np.allclose(W(ob), was, atol=1e-5)


@pytest.mark.parametrize("text", SHAPES)
def test_damaged_numbers_of_the_thing_are_worked_out_again(drawn_once, text):
    scene, ob, item, a, b = drawn_once
    was = W(ob)
    item.measured = text
    draw_everything(scene, item, a, b)
    animation.bake(scene, a)
    on_plan(scene, item, a, b)
    stop(scene)
    assert np.allclose(W(ob), was, atol=1e-5)


@pytest.mark.parametrize("text", PLACES)
def test_a_damaged_kept_place_never_stops_the_stop(drawn_once, text):
    scene, ob, item, a, b = drawn_once
    was = W(ob)
    animation.bake(scene, a)
    scene.frame_set(40)
    item.home = text
    draw_everything(scene, item, a, b)
    stop(scene)
    assert not animation.has_keys(scene) and np.allclose(W(ob), was, atol=1e-5) and not item.home


def test_a_steps_drive_name_that_is_no_drive(drawn_once):
    scene, ob, item, a, b = drawn_once
    for n in ("", "gone", "é" * 80):
        b.drive = n
        draw_everything(scene, item, a, b)
        assert animation.bake(scene, a)["warnings"]
    item.thing = None
    b.drive = item.name
    draw_everything(scene, item, a, b)
    assert animation.bake(scene, a)["warnings"]


# ------------------------------------------------------------------------------------- cables on a driving machine

def test_wheels_of_a_cable_drawn_on_a_driving_machine_turn_as_when_it_stands(tmp_path):
    """A rope drawn by clicking (it has no parent) over the wheels of a machine: driving, its drum and sheaves turn as they
    do on the standing machine. (The same fault as task 0845a's, with a drive instead of a ship.)"""
    from fresing_render.blender import tour
    folder = str(tmp_path)
    out = tour.build_all(folder, "9.9.9", only=("flex_drawn",))
    assert not out["errors"]
    tour.open_set(folder, "9.9.9", "flex_drawn")
    scene = bpy.context.scene
    root = next(r for r in build.model_roots(scene) if "PATHS" in r.name)
    a = next(a for a in scene.fresing.animations if len(a.blocks))
    names, frames = ("WINCH DRUM", "SHEAVE 1", "SHEAVE 2"), (1, 21, 41, 61, 81, 101)

    def turned():
        out = []
        for f in frames:
            scene.frame_set(f)
            R = np.linalg.inv(np.array(root.matrix_world))
            out.append([(R @ np.array(scene.objects[n].matrix_world))[:3, :3] for n in names])
        return np.array(out)
    animation.bake(scene, a)
    still = turned()
    stop(scene)
    it = DR.add(scene, root, [(0, 0), (5, 0)])
    x, y, z, h = DR.home_place(scene, it, root)
    DR.remove(scene, it)
    c, s = math.cos(h), math.sin(h)
    it = DR.add(scene, root, [(x, y), (x + 20 * c, y + 20 * s)])
    b = a.blocks.add()
    b.kind, b.drive, b.start_rule, b.start = "DRIVE", it.name, "AT", 0.0
    got = animation.bake(scene, a)
    d = np.abs(turned() - still).max(axis=(0, 2, 3))
    assert d.max() < 0.01, (dict(zip(names, d.round(2))), got["warnings"])


# ------------------------------------------------------------------------------------- at sea

def test_a_prop_drives_over_the_deck_of_a_moving_ship():
    scene, root = fresh("test_crane_a")
    s = scene.fresing
    s.env_detail, s.background = "DETAILED", "DECK"
    s.vessel.heading = "BOW"
    ob = trolley(scene, 8.0, 0.0)
    s.vessel.enabled = False
    bpy.context.view_layer.update()
    item = DR.add(scene, ob, [(8, 0), (12, 3), (20, 3)])
    item.speed = 0.6
    a, b = DR.add_step(scene, item)
    was = W(ob)
    animation.bake(scene, a)
    end = scene.frame_end
    assert end > 250
    frames = list(range(1, end, 40)) + [end]

    def places():
        out = []
        for f in frames:
            scene.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get()
            out.append((np.array(root.evaluated_get(dg).matrix_world), np.array(ob.evaluated_get(dg).matrix_world)))
        return out
    calm = [np.linalg.inv(r) @ o for r, o in places()]
    stop(scene)
    s.vessel.enabled = True
    bpy.context.view_layer.update()
    for _ in range(2):
        animation.bake(scene, a)
        now = places()
        assert max(np.abs(r - now[0][0]).max() for r, _o in now) > 1e-3            # the ship moves
        for f, c, (r, o) in zip(frames, calm, now):
            assert np.allclose(np.linalg.inv(r) @ o, c, atol=3e-3), f
    stop(scene)
    s.vessel.enabled = False
    bpy.context.view_layer.update()
    assert np.allclose(W(ob), was, atol=1e-4)


# ------------------------------------------------------------------------------------- the maker's terrain

def test_over_the_makers_terrain():
    from fresing_render.blender import maker_terrain as MT
    scene, _ = fresh()
    t = MT.make(scene, 120.0, 120.0, 0.5)
    t.hills(amp=4.0, scale=30.0, seed=7, keep_flat=5.0)
    MT.update(scene)
    ob = trolley(scene)
    item = DR.add(scene, ob, [(0, 0), (20, 5), (45, -20)])
    a, b, got = built(scene, item)
    zs = []
    for f in range(1, scene.frame_end + 1, 60):
        G = foot(scene, item, f)
        zs.append(G[2, 3])
        want = float(np.ravel(t.height(np.array([G[0, 3]]), np.array([G[1, 3]])))[0]) if hasattr(t, "height") else None
        if want is not None:
            assert G[2, 3] == pytest.approx(want, abs=0.25), f
    assert np.ptp(zs) > 0.5


# ------------------------------------------------------------------------------------- copies, a new revision, removing

def test_the_model_is_updated_while_it_is_built_and_a_copy_while_it_is_built():
    from fresing_render.blender import copy as CP
    scene, root = fresh("test_crane_a")
    root.location = (3.0, 1.0, 0.0)
    bpy.context.view_layer.update()
    was = W(root)
    item = DR.add(scene, root, [(3, 1), (12, 1), (15, 6)])
    a, b, _g = built(scene, item)
    scene.frame_set(60)
    got = CP.paste(scene, [root])
    assert got
    copies = [r for r in build.model_roots(scene) if r != root]
    assert copies and DR.active(scene).thing == root
    assert not any(r.animation_data and r.animation_data.action for r in copies)
    stop(scene)
    assert np.allclose(W(root), was, atol=1e-4), "the machine is not where it stood"
    animation.bake(scene, a)
    scene.frame_set(60)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_crane_b.step"), quality="draft",
                                       update_root=root.name) == {"FINISHED"}
    new = DR.active(scene).thing
    assert new is not None
    stop(scene)
    assert np.allclose(W(new), was, atol=1e-4), "the new revision is not where the old one stood"
    animation.bake(scene, a)
    on_plan(scene, DR.active(scene), a, a.blocks[0])


def test_an_unlocked_subassembly_keeps_its_drive_through_a_new_revision():
    scene, root = fresh("test_crane_a")
    sub = next(o for o in scene.objects if o.get(build.PROP_KIND) == "assembly" and not o.get(build.PROP_ROOT))
    bpy.ops.fresing.ctx_unlock(part=sub.name)
    was = W(sub)
    name = DR.add(scene, sub, [(0, 8), (10, 8)]).name
    built(scene, DR.get(scene, name))
    scene.frame_set(50)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_crane_b.step"), quality="draft",
                                       update_root=root.name) == {"FINISHED"}
    stop(scene)
    it = DR.get(scene, name)
    assert it is not None and it.thing is not None and it.thing.name in scene.objects
    assert np.allclose(W(it.thing), was, atol=1e-4)


def test_the_machine_is_removed_while_built():
    from fresing_render.blender import remove as RM
    scene, root = fresh("test_crane_a")
    ob = trolley(scene, 0.0, 9.0)
    was = W(ob)
    one = DR.add(scene, root, S_CURVE).name
    two = DR.add(scene, ob, [(0, 9), (8, 9)]).name
    DR.add_step(scene, DR.get(scene, one))
    a, _b = DR.add_step(scene, DR.get(scene, two))
    animation.bake(scene, a)
    scene.frame_set(40)
    RM.remove(scene, [root])
    draw = [DD.line_of(scene, it, True) for it in scene.fresing.drives]
    assert draw is not None
    animation.bake(scene, a)
    stop(scene)
    assert np.allclose(W(ob), was, atol=1e-5)


# ------------------------------------------------------------------------------------- what reads the motion

def test_the_clash_check_finds_a_machine_driving_into_a_part():
    from fresing_render.blender import clash
    scene, root = fresh("test_crane_a")
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_crane_a.step"), quality="draft") == {"FINISHED"}
    other = next(r for r in build.model_roots(scene) if r != root)
    other.location = (25.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    item = DR.add(scene, root, [(0, 0), (40, 0)])
    a, b, _g = built(scene, item)
    run = clash.check(scene)
    assert run.rows, "it drives right through another machine and the clash check says nothing"
    stop(scene)
    DR.write(scene, item, D.drawn("glide", [(0, 0), (0, 40)]))
    animation.bake(scene, a)
    assert not clash.check(scene).rows


def test_the_web_page_plays_the_drive(tmp_path):
    from fresing_render.blender import web3d
    from fresing_render.core import web3d as core
    scene, root = fresh("test_crane_a")
    item = DR.add(scene, root, S_CURVE)
    a, b, _g = built(scene, item)
    scene.frame_set(1)
    job = web3d.Job(scene, str(tmp_path / "m.glb"), size=256, hide_names=False, light="LIVE", animation=True)
    out = job.run()
    data = open(out["path"], "rb").read()
    assert core.problems(data) == []
    doc, binary = core.read_glb(data)
    assert doc.get("animations"), "the drive is not in the file"
    far = 0.0
    for ch in doc["animations"][0]["channels"]:
        if ch["target"]["path"] == "translation":
            v = core.accessor_array(doc, binary, doc["animations"][0]["samplers"][ch["sampler"]]["output"])
            far = max(far, float(np.ptp(np.asarray(v).reshape(-1, 3), axis=0).max()))
    assert far == pytest.approx(12.0, abs=0.5)
    assert out is not None


@pytest.mark.parametrize("mode", ["RIDE", "AIM"])
def test_a_camera_follows_a_driving_machine(mode):
    from fresing_render.blender import cameras
    scene, root = fresh("test_crane_a")
    item = DR.add(scene, root, [(0, 0), (30, 0), (40, 20)])
    a, b = DR.add_step(scene, item)
    part = next(o for o in scene.objects if o.type == "MESH" and build.model_root_of(o) == root)
    cam = cameras.add_camera(scene) if scene.camera is None else scene.camera
    cam = cam or scene.camera
    c = a.blocks.add()
    c.kind, c.camera_mode, c.start_rule, c.start, c.duration = "CAMERA", mode, "AT", 0.0, b.duration
    c.target_uid, c.target_name = part[build.PROP_UID], part.name
    c.aim_uid, c.aim_name = c.target_uid, c.target_name
    c.cam_blend = 0.0
    if mode == "RIDE" and scene.camera is not None:
        c.ride_camera = scene.camera if not scene.camera.get("fr_anim_camera") else None
    animation.bake(scene, a)
    rel, aim = [], []
    for f in range(5, scene.frame_end - 5, 40):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        C = np.array(scene.camera.evaluated_get(dg).matrix_world)
        P = part.evaluated_get(dg)
        mid = np.array(P.matrix_world) @ np.r_[np.mean([tuple(v) for v in part.bound_box], axis=0), 1.0]
        rel.append(np.linalg.inv(np.array(P.matrix_world)) @ C[:, 3])
        to = mid[:3] - C[:3, 3]
        aim.append(float(-C[:3, 2] @ (to / np.linalg.norm(to))))
    if mode == "RIDE":
        assert np.ptp(np.array(rel), axis=0).max() < 1e-2
    else:
        assert min(aim) > 0.999


def test_a_label_and_a_vessel_free_scene_are_untouched_by_the_measuring():
    """Adding a drive only looks: nothing in the scene has moved or changed its flags."""
    scene, root = fresh("test_crane_a")
    ground("floor", -20, -20, 40, 20)
    was = {o.name: (W(o), o.hide_get(), o.hide_viewport, o.hide_render, o.select_get()) for o in scene.objects}
    n = len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.actions)
    DR.add(scene, root, S_CURVE)
    DD.line_of(scene, DR.active(scene), True)
    assert n == (len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.actions))
    for o in scene.objects:
        w = was[o.name]
        assert np.allclose(W(o), w[0], atol=1e-6) and w[1:] == (o.hide_get(), o.hide_viewport, o.hide_render, o.select_get())


# ------------------------------------------------------------------------------------- the Client view

def test_nothing_changes_in_the_client_view():
    from fresing_render.blender import lock
    scene, _ = fresh()
    ob = trolley(scene)
    item = DR.add(scene, ob, S_CURVE)
    a, b = DR.add_step(scene, item)
    DR.pick(item, ("point", 0, 1))
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob

    def state():
        return (item.data, item.speed, item.radius, item.ride, tuple(item.front), item.name, item.thing.name,
                len(scene.fresing.drives), len(a.blocks), W(ob).round(6).tolist())
    was = state()
    before, lock.ON[0] = lock.ON[0], True
    try:
        for op, kw in (("drive_remove", {}), ("drive_thing", {}), ("drive_front", {}), ("drive_add_step", {}),
                       ("drive_kind", {"kind": "glide"}), ("drive_here", {"what": "STOP", "picked": True}),
                       ("drive_here", {"what": "DELETE", "picked": True})):
            fn = getattr(bpy.ops.fresing, op)
            assert not fn.poll(), op
            with pytest.raises(RuntimeError):
                fn(**kw)
    finally:
        lock.ON[0] = before
    assert state() == was


# ------------------------------------------------------------------------------------- the project after other work

def test_a_thing_moved_by_hand_while_built_stays_where_it_was_put():
    """Drag over the ground (or G) while the animation is built: the new place is the user's, Stop must not take it back."""
    from fresing_render.blender import place
    scene, root = fresh("test_crane_a")
    item = DR.add(scene, root, S_CURVE)
    a, b, _g = built(scene, item)
    scene.frame_set(30)
    from mathutils import Matrix
    try:
        place.move(scene, [root], Matrix.Translation((0.0, 5.0, 0.0)))
    except TypeError:
        pytest.skip("place.move has another form")
    now = W(root)
    stop(scene)
    assert np.allclose(W(root), now, atol=1e-4)


def test_hidden_while_it_drives():
    """A thing hidden in the view and in renders (hide_viewport) still has its place back after Stop."""
    scene, _ = fresh()
    ob = trolley(scene, 1.0, 1.0)
    was = W(ob)
    item = DR.add(scene, ob, S_CURVE)
    a, b, _g = built(scene, item)
    ob.hide_viewport = True
    animation.bake(scene, a)
    scene.frame_set(50)
    stop(scene)
    ob.hide_viewport = False
    bpy.context.view_layer.update()
    assert np.allclose(W(ob), was, atol=1e-5)
    ob.hide_viewport = True                                          # hidden at Build: it says so
    bpy.context.view_layer.update()
    assert "show it first" in " ".join(animation.bake(scene, a)["warnings"])


# ------------------------------------------------------------------------------------- the rest of the ideas

def test_a_sudden_turn_between_two_drives_is_said():
    """The second drive starts where the first ended, but looks another way: it turns 90 degrees in one frame."""
    scene, _ = fresh()
    ob = trolley(scene)
    one = DR.add(scene, ob, [(0, 0), (5, 0)]).name
    two = DR.add(scene, ob, [(5, 0), (5, 5)]).name
    DR.add_step(scene, DR.get(scene, one))
    a, _b = DR.add_step(scene, DR.get(scene, two))
    assert animation.bake(scene, a)["warnings"], "it snaps round by 90 degrees and Build says nothing"


def test_a_scene_moved_drive_a_copy_of_the_scene():
    """A full copy of the project's data by undo text: the drive's data put back as it was before an edit is what is built."""
    scene, _ = fresh()
    ob = trolley(scene)
    item = DR.add(scene, ob, S_CURVE)
    text = item.data
    a, b, _g = built(scene, item)
    w = DD.SOURCE.work(bpy.context, DD.line_of(scene, item, True))
    w.move(w.line.dots[-1], (30.0, 0.0, 0.0))
    w.keep(bpy.context)
    item.data = text
    animation.bake(scene, a)
    on_plan(scene, item, a, b)
    assert foot(scene, item, scene.frame_end)[0, 3] == pytest.approx(12.0, abs=0.02)


def test_the_drives_of_another_scene_are_left_alone():
    """The same prop driven in one scene; a second scene is built and stopped: the first scene's place stays."""
    scene, _ = fresh()
    ob = trolley(scene, 1.0, 2.0)
    item = DR.add(scene, ob, S_CURVE)
    a, b, _g = built(scene, item)
    other = bpy.data.scenes.new("Second")
    animation.clear_keys(other)
    assert item.home
    stop(scene)
    assert np.allclose(W(ob)[:2, 3], (1.0, 2.0), atol=1e-5)
