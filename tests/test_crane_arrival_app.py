"""An all-terrain crane drives in and sets itself up (task 0847f), in Blender without a window: the steps, where it ends, what stands in
the way, its own path, made again, a crane from "Make a crane…" numbers, Stop, crab steering on a drive."""

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, crane_arrival as CA, drive as DR, hook_tie, joints, lifting, vehicle_presets as VP,  # noqa: E402
                                    vehicle_rig as VR, workspaces)
from fresing_render.core import crane_arrival as A, vehicle_rig as V  # noqa: E402

LIB = os.path.join(os.path.dirname(fresing_render.__file__), "data", "lifting")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh(name="AT-40", at=(3.0, 2.0, 0.0), heading=0.4):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    c = lifting.place(bpy.context, os.path.join(LIB, name), location=at, heading=heading)
    bpy.context.view_layer.update()
    return scene, c


def box(name, x, y, half, height, z=0.0):
    me = bpy.data.meshes.new(name)
    v = [(a * half, b * half, c) for c in (0.0, height) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    me.from_pydata(v, [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    ob = bpy.data.objects.new(name, me)
    ob["fr_prop"] = "box"
    ob.location = (x, y, z)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    return ob


def world(ob):
    return np.array(ob.matrix_world, float)


def frame(scene, t, a):
    scene.frame_set(animation.frame_of(a, t))


OFF = ["Hook lowered", "Sling slack", "Hook let go", "Hook up again"]            # its hook comes off the bumper


def shown(scene, crane):
    """What stands otherwise than on the road (there its hook is tied to its bumper)."""
    tied = hook_tie.values(scene, crane)
    return {k: v for k, v in lifting.values(scene, crane).items() if abs(v - tied.get(k, 0.0)) > 0.05}


def test_it_drives_in_and_sets_itself_up():
    scene, c = fresh()
    root, W = c.root, world(c.root)
    assert lifting.apply_pose(scene, c, "Working")
    want = {**lifting.values(scene, c), hook_tie.JOINT: 0.0}
    got = CA.make(scene, c)
    c, a = lifting.crane_named(scene, c.name), got["anim"]
    assert got["side"] == A.LEFT and got["notes"] == []
    assert [(b.kind, b.name) for b in a.blocks][:4] == [("POSE", CA.POSE), ("DRIVE", CA.DRIVE), ("JOINT", "Legs out"), ("JOINT", "Jacks down")]
    assert np.allclose(world(root), W, atol=1e-6)                                          # it stands as it stood
    assert lifting.values(scene, c) == pytest.approx(want, abs=1e-2)
    assert VP.mode_of(VR.spec(VR.rigs(scene)[0])) == VP.SITE
    info = animation.bake(scene, a)
    assert info["warnings"] == []
    scene.frame_set(1)
    assert shown(scene, c) == {} and np.linalg.norm(world(root)[:2, 3] - W[:2, 3]) > 30.0       # from the first picture on
    drive_end = a.blocks[1].start + a.blocks[1].duration
    frame(scene, drive_end, a)
    assert shown(scene, c) == {} and np.allclose(world(root), W, atol=3e-3)
    frame(scene, a.blocks[2].start + a.blocks[2].duration, a)
    assert set(shown(scene, c)) == {"Outriggers"} and np.allclose(world(root), W, atol=3e-3)
    let, up = next(b for b in a.blocks if b.name == "Hook let go"), next(b for b in a.blocks if b.name == "Boom up")
    frame(scene, let.start, a)
    assert 50.0 < lifting.values(scene, c)[hook_tie.JOINT] < 99.0                         # still on the hook, slack
    frame(scene, up.start, a)
    assert set(shown(scene, c)) == {"Outriggers", "Jacks", "Hoist", hook_tie.JOINT} and lifting.values(scene, c)["Hoist"] == pytest.approx(0.0, abs=0.1)
    scene.frame_set(scene.frame_end)
    assert lifting.values(scene, c) == pytest.approx(want, abs=1e-1)
    # its wheels rolled as far as the way is long
    js = VR.joints_of(scene, VR.rigs(scene)[0])
    track = DR.track_of(scene, got["drive"], animation.fps_of(a))
    metres = np.hypot(np.diff(track.x), np.diff(track.y)).sum()
    r = V.radius(VR.spec(VR.rigs(scene)[0])["axles"][0]["sides"]["L"])
    rolls = [abs(joints.get_value(j)) * r for k, j in js.items() if k.endswith(".roll")]
    assert min(rolls) > 0.8 * metres and max(rolls) < 1.25 * metres
    animation.clear_keys(scene)
    assert np.allclose(world(root), W, atol=1e-6) and lifting.values(scene, c) == pytest.approx(want, abs=1e-2)


@pytest.mark.parametrize("file", ["AT-100.step.gz", "AT-250.step.gz", "AT-500.step.gz"])        # (AT-40: every other test here)
def test_the_bigger_cranes_arrive_too(file):
    from fresing_render.blender.tour_sets import crane_arrival as T
    name = file.split(".")[0]
    assert os.path.isfile(os.path.join(LIB, name, file))
    scene, c = fresh()
    lifting.remove(scene, c)
    _crane, got = T.set_up(scene, name)
    info = animation.bake(scene, got["anim"])
    assert got["notes"] == [] and info["warnings"] == []
    T.check_arrival(scene, name)


def test_it_comes_from_the_side_that_is_free():
    scene, c = fresh(heading=0.0, at=(0.0, 0.0, 0.0))
    got = CA.make(scene, c)
    x, y = DR.read(got["drive"]).pieces[0].points[1]                                      # half-way its straight way, from the left
    c = lifting.crane_named(scene, c.name)
    box("SHED", x + 5.0, y, 4.5, 4.0)
    got = CA.make(scene, c)
    assert got["side"] == A.RIGHT and got["notes"] == []
    c = lifting.crane_named(scene, c.name)
    got = CA.make(scene, c, side=A.LEFT)                                                # asked for: made, and said
    assert got["side"] == A.LEFT and "'SHED' stands in its way" in got["notes"][0]
    box("WALL", x + 5.0, -y, 4.5, 30.0)                                                 # higher than the crane
    got = CA.make(scene, lifting.crane_named(scene, c.name))
    assert got["side"] == A.BEHIND and got["notes"] == []
    box("KERB", -20.0, 0.0, 1.0, 0.15)                                                  # driven over
    assert CA.make(scene, lifting.crane_named(scene, c.name))["side"] == A.BEHIND
    box("HUT", -30.0, 0.0, 1.0, 2.0)
    got = CA.make(scene, lifting.crane_named(scene, c.name))
    assert "stands in its way, from every side" in got["notes"][0]
    assert len(scene.fresing.drives) == 1 and len(scene.fresing.animations) == 1        # never a second one


def test_what_stands_where_a_leg_comes_down():
    scene, c = fresh(heading=0.0, at=(0.0, 0.0, 0.0))
    box("CRATE", 0.971 + 3.95, 3.0, 0.3, 1.0)
    got = CA.make(scene, c, side=A.BEHIND)
    assert any("'CRATE' stands where a leg comes down" in n for n in got["notes"])


def test_made_again_it_keeps_the_other_steps_and_the_users_path():
    scene, c = fresh()
    got = CA.make(scene, c, how=CA.LEGS)
    a = got["anim"]
    assert [b.name for b in a.blocks] == [CA.POSE, CA.DRIVE, "Legs out", "Jacks down", *OFF]
    b = a.blocks.add()
    b.kind, b.name = "JOINT", "Mine"
    n = len(scene.fresing.drives)
    got = CA.make(scene, lifting.crane_named(scene, c.name), how="Long reach")
    a = got["anim"]
    assert len(scene.fresing.animations) == 1 and len(scene.fresing.drives) == n
    assert [x.name for x in a.blocks] == [CA.POSE, CA.DRIVE, "Legs out", "Jacks down", *OFF, "Boom up", "Turns round", "Boom out", "Hook down",
                                          "Mine"]
    item = DR.get(scene, got["drive"].name)
    data = item.data
    got = CA.make(scene, lifting.crane_named(scene, c.name), side=CA.OWN)
    assert got["drive"].data == data and got["side"] == CA.OWN


def test_a_path_the_user_drew_is_not_written_over():
    scene, c = fresh(heading=0.0, at=(0.0, 0.0, 0.0))
    with pytest.raises(RuntimeError, match="no path yet"):
        CA.make(scene, c, side=CA.OWN)
    VP.ready(scene, c)
    c = lifting.crane_named(scene, c.name)
    mine = DR.add(scene, c.root, [(-40.0, 0.0), (-20.0, 1.0), (0.0, 0.0)])
    name, data = mine.name, mine.data
    got = CA.make(scene, c)
    assert got["drive"].name != name and DR.get(scene, name).data == data
    assert VP.mode_of(VR.spec(VR.rigs(scene)[0])) == VP.ROAD                            # as the user has it


def test_it_says_why_not():
    scene, c = fresh()
    ld = scene.fresing.lifting.loads.add()
    ld.rig_state, ld.hung_on = "HUNG", c.name
    assert "set it down first" in CA.why_not(scene, c)
    with pytest.raises(RuntimeError, match="set it down first"):
        CA.make(scene, c)
    assert not len(scene.fresing.drives) and not len(scene.fresing.animations)
    scene.fresing.lifting.loads.clear()
    k = lifting.place(bpy.context, os.path.join(LIB, "KB-20"), location=(30.0, 0.0, 0.0))
    with pytest.raises(RuntimeError, match="no all-terrain"):
        CA.make(scene, k)


def test_a_built_animation_is_taken_off_first():
    scene, c = fresh()
    root, W = c.root, world(c.root)
    animation.bake(scene, CA.make(scene, c)["anim"])
    scene.frame_set(100)
    c = lifting.crane_named(scene, c.name)
    assert CA.why_not(scene, c) == ""
    got = CA.make(scene, c)
    assert not animation.has_keys(scene) and np.allclose(world(root), W, atol=1e-6)
    x, y, _z, _h = DR.home_place(scene, got["drive"], root)
    assert np.allclose(DR.read(got["drive"]).pieces[0].points[-1], (x, y), atol=1e-6)


def test_a_pose_of_no_time_at_the_start_counts_from_the_first_picture():
    scene, c = fresh()
    assert lifting.apply_pose(scene, c, "Working")
    a = scene.fresing.animations.add()
    a.name = "Pose"
    for name, start in (("Travel", 0.0), ("Set up", 1.0)):
        b = a.blocks.add()
        b.kind, b.pose, b.start, b.duration = "POSE", lifting.prefix(c) + name, start, 1.0 if start else 0.0
    animation.bake(scene, a)
    scene.frame_set(1)
    assert shown(scene, c) == {}
    scene.frame_set(scene.frame_end)
    assert set(shown(scene, c)) == {"Outriggers", "Jacks"}
    animation.clear_keys(scene)
    assert "Luff" in shown(scene, c)


def test_the_button(monkeypatch):
    scene, c = fresh()
    assert bpy.ops.fresing.crane_arrive.poll()
    assert bpy.ops.fresing.crane_arrive(side="BEHIND", far=30.0, speed=8.0, how="Working") == {"FINISHED"}
    it = scene.fresing.drives[0]
    P = np.array(DR.read(it).pieces[0].points)
    assert it.speed == pytest.approx(8.0 / 3.6) and math.dist(P[0], P[-1]) > 30.0
    assert scene.fresing.animations[0].blocks[1].drive == it.name == "AT-40 drives in"


def test_a_drive_with_crab_steering_turns_every_wheel_alike():
    """0847b open 4: on a path with its nose held the crane goes slantwise, every wheel the way it goes."""
    from fresing_render.core import drive as D
    scene, c = fresh(heading=0.0, at=(0.0, 0.0, 0.0))
    VP.ready(scene, c, mode="")
    root = lifting.crane_named(scene, c.name).root
    item = DR.add(scene, root, [(0.0, 0.0), (22.0, 0.0), (45.0, 0.0)])
    d = DR.read(item)
    p = d.pieces[0]
    DR.write(scene, item, D.edit(d, 0, heading_keys=np.array([(0.0, 0.0), (0.4 * p.last, 0.2), (0.7 * p.last, 0.2), (float(p.last), -0.1)])))
    item.speed = 2.0
    a = scene.fresing.animations.add()
    a.name = "Crab"
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    DR.add_step(scene, item)
    info = animation.bake(scene, a)
    assert not [w for w in info["warnings"] if "slide" in w], info["warnings"]
    rig = VR.rigs(scene)[0]
    js = VR.joints_of(scene, rig)
    slip, crabs, was = [], [], None
    for f in range(2, scene.frame_end, 6):                               # every wheel goes the way it looks
        scene.frame_set(f)
        now = {}
        for key, j in js.items():
            if key.endswith(".roll"):
                M = np.array(j.motion.matrix_world, float)
                now[key] = M[:2, 3], M[:2, 2] / np.linalg.norm(M[:2, 2])
        if was is not None:
            for key, (at, axle) in now.items():
                d = at - was[key][0]
                if np.linalg.norm(d) > 0.15:
                    mid = axle + was[key][1]
                    slip.append(abs(math.asin(np.clip(d @ mid / np.linalg.norm(d) / np.linalg.norm(mid), -1, 1))))
        crabs.append(math.degrees(joints.get_value(js["crab"])))
        was = now
    assert max(crabs) - min(crabs) > 14.0 and np.degrees(max(slip)) < 1.5, (min(crabs), max(crabs), np.degrees(max(slip)))


def test_a_crane_of_the_users_own_numbers_arrives(tmp_path):
    from fresing_render.blender.tour_sets import crane_arrival as T
    from fresing_render.lifting_model import make as M, params as P
    M.make_crane({"kind": "AT", "name": "MINE", "start": "AT-40", "values": dict(P.of_class("AT-40"))}, str(tmp_path / "MINE"), picture=False)
    scene, c = fresh()
    lifting.remove(scene, c)
    c = lifting.place(bpy.context, str(tmp_path / "MINE"), location=(5.0, 1.0, 0.0), heading=1.2)
    bpy.context.view_layer.update()
    got = CA.make(scene, c, how="Working")
    assert got["anim"].name == f"{c.name} drives in" and animation.bake(scene, got["anim"])["warnings"] == []
    T.check_arrival(scene, c.name)


def test_a_step_never_ends_after_the_next_one_begins():
    """33.42 s at 25 pictures a second is half way between two pictures: the end went up, the next start down. Only such an end moves."""
    import numpy as np
    a = bpy.context.scene.fresing.animations.add()
    single = lambda x: float(np.float32(x))         # noqa: E731  (as Blender stores a time)
    off = moved = 0
    for i in range(1, 6000):
        start, long, then = single(i / 100.0), single(2.0), single(i / 100.0 + 2.0)
        (f0, f1), (g0, _g1) = animation.frames_of(a, [(start, long), (then, 1.0)])
        was = animation.frame_of(a, start + long)
        assert f0 == animation.frame_of(a, start) and g0 == animation.frame_of(a, then) and f1 <= g0 and f1 in (was, was - 1)
        off += was > g0
        moved += f1 != was
        assert animation.frames_of(a, [(start, long), (then + 0.5, 1.0)])[0][1] == was          # (nothing starts there: as ever)
    assert off == moved > 0


def test_the_pose_it_starts_in_is_no_way_its_joints_go():
    """Review said the boom goes past the cab: it took the jump into "Ready for the road" for a move of the film."""
    from fresing_render.blender import film_walk
    scene, c = fresh()
    a = CA.make(scene, c)["anim"]
    first = [m for m in film_walk.walk(scene, a) if m.index == 0]
    assert first and all(m.kind == "POSE" and m.low == m.high == m.to and m.before[m.joint] == pytest.approx(m.to) for m in first)
