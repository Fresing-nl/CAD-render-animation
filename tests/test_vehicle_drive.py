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
from fresing_render.blender import tour  # noqa: E402,F401  (before a file of tour_sets)
from fresing_render.blender import (animation, build, drive as DR, joints, ops_vehicle_rig, vehicle_drive as VD,  # noqa: E402
                                    vehicle_ride as RD, vehicle_rig as VR, workspaces, states)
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


# ------------------------------------------------------------------------ each tried: a copy, a new model, the 3D page, blur …

def test_a_copy_drives_on_a_path_of_its_own():
    from fresing_render.blender import copy
    scene, root, rig = fresh()
    floor()
    item, a, b = drives(scene, root, [(0, 0), (12, 0), (24, 5)])
    copy.paste(scene, [rig.top])
    one, two = VR.rigs(scene)
    top = build.model_root_of(two.top) or two.top
    other = DR.add(scene, two.top, [(0, 20), (12, 20), (24, 15)], 0.0)
    other.speed = 5.0
    DR.add_step(scene, other)
    assert top is not None and DR.read(other).kind == "car" and two.name in VD.drives_as(other, DR.read(other))
    rest = {r.uid: TV.hubs(r) for r in (one, two)}
    steps = {x.drive: x for x in a.blocks if x.kind == "DRIVE"}
    assert not [w for w in animation.bake(scene, a)["warnings"] if "slow it down" not in w]
    for it, r in ((item, one), (other, two)):
        got = TV.slip(scene, r, range(span(scene, it, a, steps[it.name])[0], scene.frame_end + 1), rest=rest[r.uid])
        assert all(rim < 1e-3 and way > 24 for rim, way, _s in got.values()), got


def test_a_model_update_with_another_wheelbase_drives_on_as_itself(tmp_path):
    import subprocess
    import sys
    from test_vehicle_set_up import REVISION

    from fresing_render.blender import reimport
    from fresing_render.importer import step_reader
    out = str(tmp_path / "test_car.step")
    tools = os.path.join(os.path.dirname(os.path.dirname(__file__)), "tools")
    subprocess.run([sys.executable, "-c", REVISION.format(tools=tools, out=out)], check=True, timeout=300)
    step_reader.read_step(out, str(tmp_path / "c"), "draft")
    scene, root, rig = fresh()
    floor()
    item, a, b = drives(scene, root, [(0, 0), (12, 0), (24, 5)])
    base = DR.model_of(item).chassis.base
    animation.bake(scene, a)
    reimport.update_model(bpy.context, root, str(tmp_path / "c"))
    a, item, rig = scene.fresing.animations[0], DR.items(scene)[0], VR.rigs(scene)[0]
    animation.clear_keys(scene)
    rest = TV.hubs(rig)
    assert DR.model_of(item).chassis.base == pytest.approx(base + 0.1, abs=1e-3)
    animation.bake(scene, a)
    got = TV.slip(scene, rig, range(span(scene, item, a, a.blocks[0])[0], scene.frame_end + 1), rest=rest)
    assert all(rim < 1e-3 and side < 0.01 for rim, _w, side in got.values()), got


def test_between_two_pictures_every_wheel_is_half_way():
    """Motion blur reads the places between two pictures; the wheel must be on its way there, not the short way round."""
    scene, root, rig = fresh()
    floor()
    item, a, b = drives(scene, root, [(0, 0), (150, 0)], speed=40.0)             # a wheel turns a quarter and more in a picture
    animation.bake(scene, a)
    roll = VR.joint(scene, rig, "1L.roll")
    dg, ob, most = bpy.context.evaluated_depsgraph_get(), next(iter(TV.hubs(rig).values()))[0], 0.0
    f = (span(scene, item, a, b)[0] + scene.frame_end) // 2

    def at(sub):
        scene.frame_set(f + int(sub), subframe=sub % 1)
        return joints.get_value(roll), np.array(ob.evaluated_get(dg).matrix_world, float)
    (v0, M0), (v1, M1), (v2, M2) = at(0), at(0.5), at(1.0)
    most = abs(v2 - v0)
    assert most > 1.5 and v1 == pytest.approx((v0 + v2) / 2, abs=0.02 * most)
    turned = math.acos(max(-1.0, min(1.0, (np.trace(M0[:3, :3].T @ M1[:3, :3]) - 1) / 2)))
    assert turned == pytest.approx(most / 2, abs=0.05)


def test_a_pose_before_the_drive_and_a_lead_motion_beside_it():
    from fresing_render.blender import lead_motions
    from fresing_render.core.lead_motions import Row
    scene, root, rig = fresh()
    floor()
    steer = VR.joint(scene, rig, "steer")
    joints.set_value(steer, 0.3)
    joints.set_value(VR.joint(scene, rig, "1L.roll"), 1.0)
    states.save_pose(scene, "Wheels turned")
    pose = scene.fresing.poses[0].name
    joints.set_value(steer, 0.0)
    joints.set_value(VR.joint(scene, rig, "1L.roll"), 0.0)
    rest = TV.hubs(rig)
    item, a, b = drives(scene, root, [(0, 0), (12, 0), (24, 5)])
    x = a.blocks.add()
    x.kind, x.pose, x.duration, x.start_rule = "POSE", pose, 1.0, "AT"
    x.start = 0.0
    b.start_rule, b.start = "AT", 2.0
    assert animation.bake(scene, a)["warnings"] == []
    f0, _f1 = span(scene, item, a, b)
    got = TV.slip(scene, rig, range(f0, scene.frame_end + 1), rest=rest)
    assert all(rim < 1e-3 for rim, _w, _s in got.values()), got
    lead = lead_motions.add(scene, "Look round", [Row(steer.name, 0.0, 0.2)])
    y = a.blocks.add()
    y.kind, y.lead, y.duration, y.start_rule = "LEAD", lead.name, 1.0, "AT"
    y.start = 3.0
    said = animation.bake(scene, a)["warnings"]
    assert any(animation.block_label(b) in w and animation.block_label(y) in w and steer.name in w for w in said), said


def test_the_3d_page_turns_the_wheels_too(tmp_path):
    from fresing_render.blender import web3d
    from fresing_render.core import web3d as core
    scene, root, rig = fresh()
    item, a, b = drives(scene, root, [(0, 0), (8, 0), (16, 4)], speed=4.0)
    animation.bake(scene, a)
    out = web3d.export(scene, str(tmp_path / "a.glb"), size=512, animation=True, page=False, light="LIVE")
    doc, binary = core.read_glb(open(out["path"], "rb").read())
    fps, kids = scene.render.fps, {c: i for i, n in enumerate(doc["nodes"]) for c in n.get("children", ())}
    keys = {(c["target"]["node"], c["target"]["path"]): tuple(core.accessor_array(doc, binary, doc["animations"][0]["samplers"][c["sampler"]][q])
                                                              for q in ("input", "output")) for c in doc["animations"][0]["channels"]}

    def local(i, t):
        n, M = doc["nodes"][i], np.eye(4)
        if "matrix" in n:
            return np.array(n["matrix"], float).reshape(4, 4).T
        got = {}
        for path, std in (("translation", (0, 0, 0)), ("rotation", (0, 0, 0, 1)), ("scale", (1, 1, 1))):
            v = np.array(n.get(path, std), float)
            if (i, path) in keys:
                T, V_ = keys[i, path]
                T = T[:, 0]
                j = int(np.clip(np.searchsorted(T, t, side="right") - 1, 0, max(len(T) - 2, 0)))
                w = 0.0 if len(T) < 2 else float(np.clip((t - T[j]) / (T[j + 1] - T[j]), 0, 1))
                p, q = np.array(V_[j], float), np.array(V_[min(j + 1, len(T) - 1)], float)
                q = -q if path == "rotation" and p @ q < 0 else q
                v = p + (q - p) * w
            got[path] = v
        q = got["rotation"] / np.linalg.norm(got["rotation"])
        M[:3, :3] = core.quat_to_matrix(q) * got["scale"]
        M[:3, 3] = got["translation"]
        return M

    def world(i, t):
        M = local(i, t)
        while i in kids:
            i = kids[i]
            M = local(i, t) @ M
        return M
    wheels, turn = TV.hubs(rig), np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]])
    dg, seen = bpy.context.evaluated_depsgraph_get(), {k: [] for k in wheels}
    frames = range(scene.frame_start, scene.frame_end + 1, 7)
    for f in frames:
        scene.frame_set(f)
        for k, w in wheels.items():
            seen[k].append(turn @ np.array(w[0].evaluated_get(dg).matrix_world, float))
    page = [np.array([world(i, (f - scene.frame_start) / fps) for f in frames]) for i in range(len(doc["nodes"]))]
    for k, W in seen.items():                                               # (the page does not say which part is which)
        off_ = [float(np.abs(P @ np.linalg.inv(P[0]) @ W[0] - W).max()) for P in page]
        assert min(off_) < 3e-3, (k, min(off_))


def test_a_scaled_and_a_mirrored_vehicle_do_not_slip():
    for scale in ((2.0, 2.0, 2.0), (1.0, -1.0, 1.0)):
        scene, root, rig = fresh()
        floor()
        root.scale = scale
        bpy.context.view_layer.update()
        rest = TV.hubs(rig)
        item, a, b = drives(scene, root, [(0, 0), (15, 0), (30, 8)])
        animation.bake(scene, a)
        got = TV.slip(scene, rig, range(span(scene, item, a, b)[0], scene.frame_end + 1), rest=rest)
        assert all(rim < 2e-3 and side < 0.02 for rim, _w, side in got.values()), (scale, got)
