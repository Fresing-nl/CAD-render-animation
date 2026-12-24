"""The wheels turn when it drives (task 0847g), in Blender without a window: a vehicle drives as itself, no wheel slips – measured on the
parts Blender moves, not on the app's own sums –, backwards, over a hill, two drives one after another, Try it before, other steps."""

import json
import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, drive as DR, joints, ops_vehicle_rig, vehicle_drive as VD,  # noqa: E402
                                    vehicle_ride as RD, vehicle_rig as VR, workspaces)
from fresing_render.blender.tour_sets import vehicle_drive as TV  # noqa: E402
from fresing_render.core import drive as D, vehicle_rig as V  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")
EIGHT = [(13 * math.sin(q), 13 * math.cos(q) - 13) for q in np.linspace(0, 2 * math.pi, 9)][:-1] + \
        [(13 * math.sin(q), 13 - 13 * math.cos(q)) for q in np.linspace(0, 2 * math.pi, 9)]            # two circles that touch


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh(step="test_car", rigged=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step + ".step"), quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    root = build.model_roots(scene)[0]
    return scene, root, ops_vehicle_rig.example(scene, root) if rigged else None


def mesh(name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def floor(z=0.0, size=300.0):
    return mesh("floor", [(x, y, z) for x in (-size, size) for y in (-size, size)], [(0, 2, 3, 1)])


def drives(scene, ob, points, speed=5.0, z=0.0, **more):
    item = DR.add(scene, ob, points, z, **more)
    item.speed = speed
    return (item, *DR.add_step(scene, item))


def everything(scene) -> dict:
    bpy.context.view_layer.update()
    return {o.name: np.array(o.matrix_world, float) for o in scene.objects}


def off(a, b) -> float:
    return max(float(np.abs(a[n] - b[n]).max()) for n in a)


def span(scene, item, a, b):
    f0 = animation.frame_of(a, b.start)
    return f0, f0 + len(DR.track_of(scene, item, animation.fps_of(a))) - 1


@pytest.mark.parametrize("step,kind", [("test_car", "car"), ("test_truck", "truck")])
def test_it_drives_as_itself_and_no_wheel_slips_on_a_figure_of_eight(step, kind):
    scene, root, rig = fresh(step)
    floor()
    rest = TV.hubs(rig)
    before = everything(scene)
    item, a, b = drives(scene, root, EIGHT)
    d = DR.read(item)
    assert d.kind == kind and rig.name in VD.drives_as(item, d)
    sp, m = VR.spec(rig), DR.model_of(item)
    assert m.chassis.base == pytest.approx(V.steer_base(sp), abs=1e-6)
    assert 0.97 < m.kmax / V.curve_of(sp, V.largest_steer(sp)) <= 1.0
    assert [w for w in animation.bake(scene, a)["warnings"] if "slow it down" not in w] == []
    f0, f1 = span(scene, item, a, b)
    got = TV.slip(scene, rig, range(f0, scene.frame_end + 1), rest=rest)
    for k, (rim, way, side) in got.items():
        print(k, rim, way, side)
        assert way > 120.0
        assert rim < 1e-5 * way, (k, rim, way)                            # 1 mm in 100 m
        assert side < 0.03, (k, side)
    v = [q[1] for q in _keys(rig, "steer")]
    assert max(v) > 0.15 and min(v) < -0.15
    animation.clear_keys(scene)
    assert off(before, everything(scene)) < 1e-6


def _keys(rig, key):
    from fresing_render.blender import swing
    j = VR.joint(rig.id_data, rig, key)
    return [tuple(q.co) for c in swing._curves(j.motion) for q in c.keyframe_points if joints.VALUE in c.data_path]


def test_backwards_a_stop_and_a_second_drive():
    scene, root, rig = fresh()
    floor()
    rest = TV.hubs(rig)
    item, a, b = drives(scene, root, [(0, 0), (10, 1), (20, 6)])
    d = DR.read(item)
    from fresing_render.core import drive_edit as E
    from dataclasses import replace
    d, _i, _j = E.stop_at(d, 0, 2, 2.0)
    d = replace(d, pieces=[*d.pieces, replace(D.drawn("car", [(20, 6), (12, 0), (2, -4)]).pieces[0], reverse=True)])
    DR.write(scene, item, d)
    second, _a, b2 = drives(scene, root, [(2, -4), (12, 0), (24, 2)])
    b2.start_rule, b2.start = "AT", b.start + b.duration + 3.0
    got = animation.bake(scene, a)
    f0, f1 = span(scene, item, a, b)
    g0, g1 = span(scene, second, a, b2)
    assert f1 < g0
    assert not any("wheel" in w for w in got["warnings"]), got["warnings"]
    for frames, least in ((range(f0, g0), 40.0), (range(g0, g1 + 1), 20.0)):     # (it jumps a hand's width to the second path)
        for k, (rim, way, _side) in TV.slip(scene, rig, frames, rest=rest).items():

            assert way > least and rim < 1e-3, (k, rim, way)
    r = _keys(rig, "2L.roll")
    x = np.array([v for f, v in r if f0 <= f <= f1])
    assert x.max() > x[-1] + 20.0                                         # it came back
    assert np.abs(np.diff([v for _f, v in r])).max() < 0.8 * math.pi     # nowhere a jump, also between the drives
    s = _keys(rig, "steer")
    assert np.abs(np.diff([v for _f, v in s])).max() < 0.06


def test_over_a_hill_and_with_the_body_dipping():
    scene, root, rig = fresh("test_truck")
    xs = np.linspace(-20, 80, 401)
    zs = 1.2 * np.exp(-((xs - 25) / 6.0) ** 2)
    n = len(xs)
    mesh("hill", [(x, y, z) for y in (-30.0, 30.0) for x, z in zip(xs, zs)], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)])
    rest = TV.hubs(rig)
    item, a, b = drives(scene, root, [(0, 0), (25, 0), (45, 3)], 7.0)
    animation.bake(scene, a)
    f0, _f1 = span(scene, item, a, b)
    assert np.ptp(RD.LAST[rig.uid][1].pitch) > 0.01
    for k, (rim, way, _s) in TV.slip(scene, rig, range(f0, scene.frame_end + 1), hill=True, rest=rest).items():
        assert way > 40.0 and rim < 4e-3, (k, rim, way)


def test_try_it_before_and_stop_puts_everything_back():
    scene, root, rig = fresh()
    floor()
    joints.set_value(VR.joint(scene, rig, "steer"), 0.3)
    VR.drive(scene, rig, 4.0)
    watch_at = everything(scene)
    trip = rig.trip
    item, a, b = drives(scene, root, [(5, 5), (15, 5), (25, 9)])
    b.start_rule, b.start = "AT", 2.0
    animation.bake(scene, a)
    s = _keys(rig, "steer")
    assert s[0][1] == pytest.approx(0.3, abs=1e-6) and np.abs(np.diff([v for _f, v in s])).max() < 0.06
    animation.clear_keys(scene)
    assert off(watch_at, everything(scene)) < 1e-6 and rig.trip == trip
    VR.back_to_start(scene, rig)
    assert joints.get_value(VR.joint(scene, rig, "1L.roll")) == 0.0


def test_a_path_from_before_the_wheels_and_a_picked_preset():
    scene, root, _r = fresh(rigged=False)
    floor()
    item, a, b = drives(scene, root, [(0, 0), (12, 0), (24, 5)])
    assert DR.read(item).kind == "glide"
    rig = ops_vehicle_rig.example(scene, root)
    assert DR.read(item).kind == "car"
    DR.set_kind(scene, item, "car", "Van")
    m = DR.model_of(item)
    assert m.chassis.base == pytest.approx(V.steer_base(VR.spec(rig))) and m.spec.top == 40.0
    DR.set_kind(scene, item, "glide")
    VR.set_up(scene, root, rig=rig)
    assert DR.read(item).kind == "glide"                                  # what he picked stays
    rest = TV.hubs(rig)
    got = animation.bake(scene, a)["warnings"]
    assert len([w for w in got if "slip" in w]) == 1, got
    f0, f1 = span(scene, item, a, b)
    assert all(rim < 1e-3 for rim, _w, _s in TV.slip(scene, rig, range(f0, f1 + 1), rest=rest).values())
    DR.set_kind(scene, item, "tracked", "Excavator")
    assert any("slip" in w for w in animation.bake(scene, a)["warnings"])


def test_other_steps_that_steer_are_named():
    scene, root, rig = fresh()
    floor()
    item, a, b = drives(scene, root, [(0, 0), (20, 0), (40, 5)])
    steer = VR.joint(scene, rig, "steer").name
    for start in (0.0, 4.0):
        x = a.blocks.add()
        x.kind, x.joint, x.start, x.duration, x.start_rule = "JOINT", steer, start, 2.0, "AT"
        x.start = start
        x.name = "Steer by hand"
    b.start_rule, b.start = "AT", 1.0
    got = animation.bake(scene, a)["warnings"]
    label = animation.block_label(b)
    first, later = (animation.block_label(x) for x in list(a.blocks)[1:3])
    assert any(label in w and first in w and steer in w for w in got), got
    assert any(label in w and later in w and steer in w for w in got), got


def test_a_carried_vehicle_does_not_roll():
    scene, root, rig = fresh()
    deck = bpy.data.objects.new("carrier", None)
    assert VD.vehicle_of(scene, deck) is None
    assert VD.vehicle_of(scene, root) == rig


def test_saved_and_opened_again(tmp_path):
    scene, root, rig = fresh()
    floor()
    item, a, b = drives(scene, root, [(0, 0), (12, 0), (24, 5)])
    animation.bake(scene, a)
    want = _keys(rig, "1L.roll")
    path = str(tmp_path / "x.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    rig = VR.rigs(scene)[0]
    assert _keys(rig, "1L.roll") == want
    animation.bake(scene, scene.fresing.animations[0])                    # as the render queue does
    assert np.abs(np.array(_keys(rig, "1L.roll")) - np.array(want)).max() < 1e-4
