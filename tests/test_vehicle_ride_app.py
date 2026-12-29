"""A vehicle rides over the ground it drives on (task 0847c), in Blender without a window: the Drive step's hook, any mesh as
ground, the keys against the sums, Stop, two drives in a row, the three settings. The sums: tests/test_vehicle_ride.py."""

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, drive as DR, joints, ops_vehicle_rig, vehicle_ride as RD,  # noqa: E402
                                    vehicle_rig as VR, workspaces)
from fresing_render.core import vehicle_ride as R  # noqa: E402
from fresing_render.core import vehicle_rig as V  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh(step="test_car"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step + ".step"), quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    root = build.model_roots(scene)[0]
    return scene, root, ops_vehicle_rig.example(scene, root)


def mesh(name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def floor(z=0.0, size=150.0):
    return mesh("floor", [(x, y, z) for x in (-size, size) for y in (-size, size)], [(0, 2, 3, 1)])


def ridge(x, dx, h, y0=-4.0, y1=4.0, name="ridge"):
    return mesh(name, [(a, y, z) for y in (y0, y1) for a, z in ((x, 0.0), (x + dx / 2, h), (x + dx, 0.0))],
                [(0, 1, 4, 3), (1, 2, 5, 4)])


def drives(scene, ob, points, speed=5.0, z=0.0):
    item = DR.add(scene, ob, points, z)
    item.speed = speed
    return DR.add_step(scene, item)


def everything(scene) -> dict:
    bpy.context.view_layer.update()
    return {o.name: np.array(o.matrix_world, float) for o in scene.objects}


def off(a: dict, b: dict) -> float:
    return max(float(np.abs(a[n] - b[n]).max()) for n in a)


def test_the_keys_are_the_sums_and_every_wheel_stands_on_the_ground():
    scene, root, rig = fresh()
    floor()
    ridge(12.0, 3.0, 0.08)
    kerb = ridge(20.0, 2.0, 0.1, 0.3, 3.0, "stone")                     # under its left wheels only
    kerb.rotation_euler.z = 0.2
    bpy.context.view_layer.update()
    before = everything(scene)
    js, sp = VR.joints_of(scene, rig), VR.spec(rig)
    parts = {VR._uid(o): o for o in VR.parts_below(rig.top)}
    hubs = {V.key(i, s): np.array(parts[d["wheel"]["parts"][0]].matrix_world.inverted() @ rig.top.matrix_world @ VR.frame(rig)) @
            np.append(V.centre(d), 1.0) for i, s, d in V.stations(sp)}
    a, b = drives(scene, root, [(0, 0), (12, 0), (30, 0), (45, 8)])
    got = animation.bake(scene, a)
    assert got["warnings"] == []
    f0, r = RD.LAST[rig.uid]
    n = len(DR.track_of(scene, DR.active(scene), animation.fps_of(a)))
    assert max(v.max() for v in r.travel.values()) > 0.02 and np.degrees(np.ptp(r.pitch)) > 1.0
    assert np.degrees(np.ptp(r.roll)) > 0.7
    dg = bpy.context.evaluated_depsgraph_get()
    for i in (0, 60, 70, n // 2, n - 1):
        scene.frame_set(f0 + i)
        W = np.array(rig.top.matrix_world @ VR.frame(rig), float)
        assert np.abs(W - r.place[i]).max() < 3e-6
        for ax, s, d in V.stations(sp):
            k = V.key(ax, s)
            hub = np.array(parts[d["wheel"]["parts"][0]].evaluated_get(dg).matrix_world) @ hubs[k]
            c = V.centre(d) + (0, 0, float(r.travel[k][i]))
            want = r.place[i] @ np.append(c, 1.0)
            # (an arm swings the wheel a little sideways: its height is what the ride says)
            assert abs((np.linalg.inv(r.place[i]) @ (hub - want))[2]) < 1.5e-3 and np.linalg.norm(hub - want) < 0.03
    animation.clear_keys(scene)
    assert off(before, everything(scene)) < 1e-6
    assert all(abs(joints.get_value(j)) < 1e-9 for j in js.values())


def test_built_again_it_is_the_same_and_nothing_else_is_written():
    scene, root, rig = fresh("test_truck")
    floor()
    ridge(9.0, 4.0, 0.2)
    other = mesh("stone", [(0, 30, 0), (1, 30, 0), (0, 31, 1)], [(0, 1, 2)])
    a, _b = drives(scene, root, [(0, 0), (30, 0)], 6.0)
    handlers = {n: len(getattr(bpy.app.handlers, n)) for n in ("frame_change_pre", "frame_change_post")}

    def keys():
        out = {}
        for o in scene.objects:
            if o.animation_data is not None and o.animation_data.action is not None:
                for c in o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
                    out[o.name, c.data_path, c.array_index] = np.array([q.co[:] for q in c.keyframe_points])
        return out
    animation.bake(scene, a)
    one = keys()
    animation.bake(scene, a)
    two = keys()
    assert one.keys() == two.keys() and all(np.array_equal(one[k], two[k]) for k in one)
    mine = {root.name} | {j.motion.name for k, j in VR.joints_of(scene, rig).items() if k.endswith((".travel", ".roll")) or k == "steer"}
    assert {k[0] for k in one} == mine and other.animation_data is None
    assert handlers == {n: len(getattr(bpy.app.handlers, n)) for n in handlers}


def test_two_drives_in_a_row_go_on_from_each_other():
    scene, root, rig = fresh()
    floor()
    a, b1 = drives(scene, root, [(0, 0), (12, 0)], 6.0)
    a, b2 = drives(scene, root, [(12, 0), (24, 0)], 6.0)
    got = animation.bake(scene, a)
    assert got["warnings"] == []
    f1 = animation.frame_of(a, a.blocks[1].start)
    tops, ups = [], []
    j = VR.joint(scene, rig, "1L.travel")
    for f in range(f1 - 12, f1 + 13):
        scene.frame_set(f)
        W = np.array(rig.top.matrix_world @ VR.frame(rig), float)
        tops.append(math.degrees(math.asin(W[2, 0])))
        ups.append(joints.get_value(j))
    assert np.abs(np.diff(tops)).max() < 0.5 and np.abs(np.diff(ups)).max() < 0.02      # no jump between the two
    assert max(np.abs(tops)) > 0.2


def test_a_pause_after_the_drive_shows_it_coming_to_rest():
    scene, root, rig = fresh()
    floor()
    a, _b = drives(scene, root, [(0, 0), (14, 0)], 8.0)
    hold = a.blocks.add()
    hold.kind, hold.start_rule, hold.start, hold.duration = "SHOW", "AT", a.blocks[0].start + a.blocks[0].duration, 2.0
    animation.bake(scene, a)
    f0, r = RD.LAST[rig.uid]
    last = f0 + len(r.pitch) - r.tail - 1
    assert r.tail > 5 and scene.frame_end > last + 20
    scene.frame_set(last)
    stop = np.array(rig.top.matrix_world)
    scene.frame_set(scene.frame_end)
    rest = np.array(rig.top.matrix_world)
    assert abs(math.degrees(math.asin(stop[2, 0]))) > 0.2 > 0.02 > abs(math.degrees(math.asin(rest[2, 0])))


def test_without_the_ride():
    """Upright, level and a thing that is no vehicle on its wheels: the drive's own keys stay."""
    scene, root, rig = fresh()
    floor()
    a, _b = drives(scene, root, [(0, 0), (12, 0)])
    RD.LAST.clear()
    for how in ("UPRIGHT", "LEVEL"):
        DR.active(scene).ride = how
        animation.bake(scene, a)
        assert not RD.LAST
    DR.active(scene).ride = "LEAN"
    assert RD.vehicle_of(scene, root) == rig
    animation.clear_keys(scene)
    VR.take_off(scene, rig)
    assert RD.vehicle_of(scene, root) is None
    animation.bake(scene, a)
    assert not RD.LAST


def test_the_settings_are_kept_in_the_vehicles_text():
    scene, root, rig = fresh()
    floor()
    assert (rig.ride_load, rig.ride_firm, rig.ride_lean) == (0.0, 0.5, 1.0)
    a, _b = drives(scene, root, [(0, 0), (12, 0)], 6.0)
    animation.bake(scene, a)
    low = float(RD.LAST[rig.uid][1].place[0, 2, 3])
    assert not animation.is_stale(scene)
    rig.ride_load, rig.ride_lean = 0.8, 2.0
    assert rig.ride_load == pytest.approx(0.8) and not VR.is_stale(rig) and animation.is_stale(scene)
    assert VR.spec(rig)["ride"] == {"load": 0.8, "lean": 2.0} == VR.draft(rig)["ride"]
    animation.bake(scene, a)
    assert RD.LAST[rig.uid][1].place[0, 2, 3] < low - 0.005
    animation.clear_keys(scene)
    VR.find(scene, rig)                                                 # looked for again, set up again: still there
    VR.set_up(scene, root, rig=rig)
    assert rig.ride_lean == pytest.approx(2.0) and VR.is_made(rig)
    rig.ride_lean = 1.0
    assert RD.words(rig) == "Rides as a car"


def test_a_turned_machine_and_delta_transform():
    """Delta Transform and a model turned after its import: the wheels are where the sums say all the same."""
    scene, root, rig = fresh()
    floor()
    ridge(8.0, 3.0, 0.1)
    root.matrix_world = Matrix.Rotation(0.9, 4, "Z") @ root.matrix_world
    root.delta_location = (0.0, 0.0, 0.4)
    root.location.z -= 0.4
    root.delta_rotation_quaternion = Matrix.Rotation(0.5, 3, "Z").to_quaternion()
    bpy.context.view_layer.update()
    x, y, z, h = DR.home_place(scene, DR.add(scene, root, [(0, 0), (1, 0)], 0.0), root)
    DR.remove(scene, DR.active(scene))
    before = everything(scene)
    a, _b = drives(scene, root, [(0, 0), (15, 0)])
    animation.bake(scene, a)
    f0, r = RD.LAST[rig.uid]
    for i in (0, 50, 80):
        scene.frame_set(f0 + i)
        assert np.abs(np.array(rig.top.matrix_world @ VR.frame(rig)) - r.place[i]).max() < 4e-6
    assert np.abs(r.place[:, 1, 3]).max() < 0.02 and np.ptp(r.pitch) > 0.01
    animation.clear_keys(scene)
    assert off(before, everything(scene)) < 1e-6


def test_two_vehicles_in_one_thing_are_said():
    from fresing_render.core import vehicle_ride as core
    scene, root, rig = fresh()
    floor()
    a, _b = drives(scene, root, [(0, 0), (8, 0)])
    RD.LAST.clear()
    was, RD.vehicles_of = RD.vehicles_of, lambda _s, _o: [rig, rig]
    try:
        assert "2 vehicles go along in one" in " ".join(animation.bake(scene, a)["warnings"]) and not RD.LAST
    finally:
        RD.vehicles_of = was
    why, core.why_not = core.why_not, lambda _spec: "has one axle only"
    try:
        assert "has one axle only: it drives without its springs" in " ".join(animation.bake(scene, a)["warnings"])
    finally:
        core.why_not = why


def test_a_scaled_vehicle_says_so_and_drives():
    scene, root, rig = fresh()
    floor()
    root.scale = (0.5, 0.5, 0.5)
    bpy.context.view_layer.update()
    a, _b = drives(scene, root, [(0, 0), (8, 0)])
    RD.LAST.clear()
    said = " ".join(animation.bake(scene, a)["warnings"])
    assert "scaled in the scene" in said and not RD.LAST


def test_under_a_bridge_and_over_it():
    scene, root, rig = fresh()
    floor()
    mesh("deck", [(x, y, 6.0) for x in (18, 26) for y in (-40, 40)], [(0, 2, 3, 1)])
    a, _b = drives(scene, root, [(0, 0), (40, 0)], 8.0)
    animation.bake(scene, a)
    r = RD.LAST[rig.uid][1]
    assert np.abs(r.place[:, 2, 3]).max() < 0.05
    a.blocks.clear()
    DR.remove(scene, DR.active(scene))
    a, _b = drives(scene, root, [(22, -30), (22, 20)], 8.0, 6.0)
    animation.bake(scene, a)
    r = RD.LAST[rig.uid][1]
    assert np.abs(r.place[:, 2, 3] - 6.0).max() < 0.05
    assert R.planted(VR.spec(rig), r, _Level(6.0), _Way(r)).size > 100


class _Level:
    def __init__(self, z):
        self.z = z

    def height(self, x, _y, _z):
        return np.full(np.shape(x), self.z)


class _Way:
    def __init__(self, r):
        self.x = r.place[:, 0, 3]
        self.heading, self.z = np.arctan2(r.place[:, 1, 0], r.place[:, 0, 0]), r.place[:, 2, 3]
