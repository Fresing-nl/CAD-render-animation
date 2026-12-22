"""Prep 0803: the swinging load in Blender – the workshop crane, a placed mobile crane, a ship (blender/swing.py)."""
import math
import os
import sys

import bpy
import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fresing_render  # noqa: E402
from fresing_render.blender import animation, joints, swing, workshop_crane as WC  # noqa: E402
from fresing_render.core import swing as S  # noqa: E402


@pytest.fixture()
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield bpy.context.scene
    fresing_render.unregister()


def step(scene, anim, j, t, d, to, easing="SMOOTH"):
    b = anim.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.easing = "JOINT", j.name, t, d, easing
    if j.kind == "SLIDE":
        b.to_dist = to
    else:
        b.to_angle = to


def workshop(scene, fps="30", style="LIVELY", hold=0.0):
    root = WC.make(scene, WC.core.Crane(name="Crane", span=10, length=16, rail_z=6, capacity_t=10, girders=2,
                                        supports="COLUMNS"))
    bpy.context.view_layer.update()
    js = {k: WC.joint(scene, root, k).name for k in ("bridge", "trolley", "hoist")}
    J = scene.fresing.joints
    a = scene.fresing.animations.add()
    a.name = "A"
    a.fps = fps
    step(scene, a, J[js["hoist"]], 0, 1, 2.0)
    step(scene, a, J[js["bridge"]], 1, 3, 6.0)
    step(scene, a, J[js["trolley"]], 5, 2, 2.0)
    step(scene, a, J[js["hoist"]], 12, 1, 2.001)
    J[js["hoist"]].swing = style
    return root, a, js


def read(scene, ob, f):
    scene.frame_set(f)
    return np.array(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world)


def test_the_hook_block_and_the_rope_swing(scene):
    root, a, js = workshop(scene)
    F0 = np.linalg.inv(np.array(scene.fresing.joints[js["hoist"]].frame.matrix_world))      # (every joint at 0)
    out = animation.bake(scene, a)
    r = swing.LAST[0]
    assert 2.0 < math.degrees(r["angle"].max()) < 8.0
    have = WC.objects(root)
    hook, rope = have["hook"], have["rope/Hoist rope"]
    j = scene.fresing.joints[js["hoist"]]
    worst = 0
    for f in range(1, out["frames"] + 1, 7):
        M = read(scene, j.motion, f)
        T = read(scene, have["trolley"], f)
        v = joints.get_value(j)
        # the block hangs from the falls' top plane, that far below it, in the swung direction
        p = r["pivot"][f - 1]
        want = p + r["dir"][f - 1] * (j.swing_top + v)
        worst = max(worst, np.linalg.norm(M[:3, 3] - want))
        ev = rope.evaluated_get(bpy.context.evaluated_depsgraph_get())
        co = np.array([rope.matrix_world @ q.co for q in ev.data.vertices])
        low = np.array([bool(q.groups) for q in rope.data.vertices])
        base = np.array([q.co for q in rope.data.vertices])
        assert np.allclose(co[~low], (base[~low] @ T[:3, :3].T) + T[:3, 3], atol=1e-4)     # the top stays put
        assert np.allclose(co[low], np.c_[base[low], np.ones(low.sum())] @ F0.T @ M.T[:, :3], atol=1e-4)
    assert worst < 2e-4
    animation.clear_keys(scene, forget=True)
    bpy.context.view_layer.update()
    assert not any(j.frame.delta_rotation_euler) and not any(j.frame.delta_location)
    assert np.allclose(np.array(hook.matrix_world), np.eye(4), atol=1e-5)


def test_none_writes_nothing_and_twice_is_the_same(scene):
    _root, a, js = workshop(scene, style="NONE")
    animation.bake(scene, a)
    j = scene.fresing.joints[js["hoist"]]
    assert j.frame.animation_data is None or j.frame.animation_data.action is None
    scene.fresing.joints[js["hoist"]].swing = "CALM"
    animation.bake(scene, a)
    one = swing.LAST[0]["dir"].copy()
    scene.frame_set(77)
    animation.bake(scene, a)
    assert np.array_equal(one, swing.LAST[0]["dir"])


def test_the_frame_rate_does_not_change_the_swing(scene):
    _root, a, _js = workshop(scene)
    got = {}
    for fps in ("24", "30", "60"):
        a.fps = fps
        animation.bake(scene, a)
        got[int(fps)] = np.degrees(np.arcsin(swing.LAST[0]["dir"][:: int(fps) // 6][:78, :2]))
    top = abs(got[60]).max()
    for f in (24, 30):
        d = abs(got[f] - got[60]).max()
        print(f"{f} against 60 frames a second: top {top:.3f} deg, off by {d:.4f} deg")
        assert d < 0.03 * top


def test_a_load_on_a_mobile_crane(scene):
    """The AT-40 with a 2 m box in slings: the box, slings and falls turn as one about the head sheave; set down again
    it stands exactly where it does without a swing; the plan's numbers do not change."""
    from clip_scenes import mobile
    c, ld, a, hoist = mobile(scene, "NONE")
    animation.bake(scene, a)
    n = scene.frame_end
    still = [read(scene, ld.hang, f) for f in (1, n // 2, n)]
    from fresing_render.blender import lifting
    animation.clear_keys(scene, forget=True)
    said = lifting.readout(scene, c, ld)
    scene.fresing.joints[hoist].swing = "CALM"
    animation.bake(scene, a)
    r = swing.LAST[0]
    print("gaps", r["gaps"], "touch", r["touch"], "keys", r["keys"], "top", math.degrees(r["angle"].max()))
    assert len(r["touch"]) == 2 and 1.0 < math.degrees(r["angle"].max()) < 3.0
    swung = [read(scene, ld.hang, f) for f in (1, n // 2, n)]
    assert np.allclose(still[0], swung[0], atol=1e-4) and np.allclose(still[2], swung[2], atol=1e-4)
    j = scene.fresing.joints[hoist]
    sl = [o.obj for o in ld.rig_objects if o.obj]
    ref = None
    for f in range(1, n, 25):
        read(scene, j.motion, f)
        rel = [np.array(j.motion.matrix_world.inverted() @ o.matrix_world) for o in [ld.hang, *sl]]
        ref = ref or rel
        assert np.allclose(ref, rel, atol=2e-4)                      # rigid with the hook
    animation.clear_keys(scene, forget=True)
    bpy.context.view_layer.update()
    again = lifting.readout(scene, c, ld)
    assert repr(again) == repr(said)


def test_the_plan_does_not_see_the_swing(scene):
    """At every moment of the built film the read-out and the plan's checks are those of the still load."""
    from clip_scenes import mobile
    from fresing_render.blender import lifting
    c, ld, a, hoist = mobile(scene, "NONE")
    got = {}
    for k, style in (("first", "NONE"), ("NONE", "NONE"), ("LIVELY", "LIVELY")):
        scene.fresing.joints[hoist].swing = style
        animation.bake(scene, a)
        rows = []
        for f in (60, 130, 160, 200, 260):
            scene.frame_set(f)
            lifting._READ.clear()
            rows.append(repr(lifting.readout(scene, c, ld)))
        got[k] = rows
        if style == "LIVELY":
            assert swing.LAST[0]["angle"][199] > math.radians(1.0)
        animation.clear_keys(scene, forget=True)
        bpy.context.view_layer.update()
    for k, rows in got.items():
        print(k, [r[:60] for r in rows])
    assert got["NONE"] == got["LIVELY"]


def test_the_clash_check_sees_the_swing(scene):
    """A post the still load misses by 25 cm: the swinging one hits it; the check's time is said."""
    import time
    from clip_scenes import mobile
    from fresing_render.blender import build, clash
    c, ld, a, hoist = mobile(scene, "NONE")
    animation.bake(scene, a)
    box = ld.box or ld.parts[0].obj
    # (a load made with Box… is no model part: today's clash check never looks at it – here it is made one)
    box[build.PROP_KIND], box[build.PROP_UID], box[build.PROP_NAME] = "part", "load-1", "LOAD"
    slew_done = 7 * 30 + 1
    m = read(scene, box, slew_done + 60)
    v = np.array([m @ np.r_[p.co, 1] for p in box.data.vertices])[:, :3]
    from fresing_render.blender import lifting
    hook = lifting.hook_world(scene, c)
    out = np.array([hook[0], hook[1], 0]) / np.linalg.norm(hook[:2])
    along = np.array([-out[1], out[0], 0])                                # the way the load was going (slew +)
    far = (v @ along).max()
    animation.clear_keys(scene, forget=True)
    me = bpy.data.meshes.new("POST")
    q = np.array([(x, y, z) for x in (0, .2) for y in (-.1, .1) for z in (0, 6)])
    mid = (v.min(axis=0) + v.max(axis=0)) / 2
    at = along * (far + 0.25) + out * float(mid @ out)
    me.from_pydata([tuple(at + along * x + out * y + np.array([0, 0, z])) for x, y, z in q], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    post = bpy.data.objects.new("POST", me)
    scene.collection.objects.link(post)
    root = bpy.data.objects.new("Wall model", None)
    scene.collection.objects.link(root)
    root[build.PROP_ROOT] = True
    post.parent = root
    post[build.PROP_NAME] = "POST"
    post[build.PROP_UID] = "post-1"
    post[build.PROP_KIND] = "part"
    rows = {}
    for style in ("NONE", "LIVELY"):
        scene.fresing.joints[hoist].swing = style
        animation.bake(scene, a)
        t = time.time()
        run = clash.check(scene, store=False)
        rows[style] = [(r.a, r.b, round(r.depth * 1000)) for r in run.rows]
        print(style, f"{time.time() - t:.1f} s", rows[style][:6])
        animation.clear_keys(scene, forget=True)
    assert not [r for r in rows["NONE"] if "POST" in str(r)]
    assert [r for r in rows["LIVELY"] if "POST" in str(r)]
    assert not rows["NONE"]                              # the lift itself is clear


def test_a_camera_that_rides_on_the_hook_sees_the_swing(scene):
    """The keys are there before Build reads the camera's path (a Ride along step on the hook block)."""
    from fresing_render.blender import build
    root, a, js = workshop(scene)
    cam = bpy.data.objects.new("C", bpy.data.cameras.new("C"))
    scene.collection.objects.link(cam)
    cam.matrix_world = ((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (2, -4, 3, 1))
    scene.camera = cam
    b = a.blocks.add()
    ob = WC.objects(root)["hook/Hook block"]
    b.kind, b.camera_mode, b.start, b.duration = "CAMERA", "RIDE", 1.0, 10.0
    b.target_uid, b.target_name = ob[build.PROP_UID], ob.name
    bpy.context.view_layer.update()
    out = animation.bake(scene, a)
    top = int(np.argmax(swing.LAST[0]["angle"][:250])) + 1
    rel = []
    for f in (31, top):
        read(scene, scene.camera, f)
        rel.append(np.array(ob.matrix_world.inverted() @ scene.camera.matrix_world))
    print("ride", out["warnings"], "at", top, np.abs(rel[0][:3, 3] - rel[1][:3, 3]).max())
    assert np.allclose(rel[0][:3, 3], rel[1][:3, 3], atol=2e-3)


def test_two_cranes_with_one_load_hang_straight(scene):
    from clip_scenes import mobile
    from fresing_render.blender import lifting
    c, _ld, a, hoist = mobile(scene, "LIVELY")
    lifting.plan(scene).multi_lifts.add().cranes.add().crane = c.name
    out = animation.bake(scene, a)
    assert not swing.LAST and any("hangs straight" in w for w in out["warnings"])
    f = scene.fresing.joints[hoist].frame
    assert f.animation_data is None or f.animation_data.action is None


def test_kept_in_the_saved_project(scene, tmp_path):
    """Saved, opened again: the keys play (no code runs per frame), Stop hangs the load straight."""
    _root, a, js = workshop(scene)
    animation.bake(scene, a)
    want = [read(scene, scene.fresing.joints[js["hoist"]].motion, f) for f in (60, 120, 200)]
    p = str(tmp_path / "s.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    bpy.ops.wm.open_mainfile(filepath=p)
    sc = bpy.context.scene
    j = sc.fresing.joints[js["hoist"]]
    assert np.allclose(want, [read(sc, j.motion, f) for f in (60, 120, 200)], atol=1e-6)
    animation.clear_keys(sc, forget=True)
    assert not any(j.frame.delta_rotation_euler)
