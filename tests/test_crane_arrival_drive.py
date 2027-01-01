"""0847f in Blender. Steering, custom cranes, the first pose and timing the steps."""

SECS = 164      # until a run has recorded it (task 1022)
import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from fresing_render.blender import animation, crane_arrival as CA, drive as DR, joints, lifting, vehicle_presets as VP, vehicle_rig as VR  # noqa: E402
from tests.test_crane_arrival_app import addon, fresh, shown  # noqa: E402,F401

SPLIT_FROM = "test_crane_arrival_app"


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
