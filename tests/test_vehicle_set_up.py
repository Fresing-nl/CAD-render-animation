"""Set up a vehicle in Blender (task 0847a): the joints made from the finder's text stand where the sums say, the vehicle
drives by hand, a model update, a copy, a Remove and a joint of the user's own. Blender as a module (no window); the
Set-up window with clicks: tools/ui_test_vehicle.py."""

import json
import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, copy, joints, logic, reimport, remove, vehicle_rig as VR, workspaces  # noqa: E402
from fresing_render.core import vehicle_rig as V  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")
CAR, TRUCK = os.path.join(DATA, "test_car.step"), os.path.join(DATA, "test_truck.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh(path=CAR):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    return scene


def part(scene, name, root=None):
    return next(o for o in build.iter_parts(scene) if o.get(build.PROP_NAME) == name
                and (root is None or build.model_root_of(o) == root))


def made(path=CAR):
    scene = fresh(path)
    rig = VR.pick_body(scene, [part(scene, "Body" if path == CAR else "Cab")])
    return scene, VR.set_up(scene, rig.top, rig=rig)


def places(scene, rig) -> dict:
    bpy.context.view_layer.update()
    return {VR._uid(o): np.array(o.matrix_world, float) for o in VR.parts_below(rig.top)}


def set_all(scene, rig, values):
    js = VR.joints_of(scene, rig)
    for k, v in values.items():
        joints.set_value(js[k], v, use_limits=False)
    bpy.context.view_layer.update()


VALUES = [{"steer": 0.3}, {"steer": -0.4, "1L.travel": 0.05, "1R.travel": -0.06},
          {"2L.travel": 0.07, "2R.travel": -0.03, "1L.roll": 1.1, "2R.roll": -2.0, "steer": 0.2}]


@pytest.mark.parametrize("path", [CAR, TRUCK])
def test_every_part_stands_where_the_sums_say(path):
    scene, rig = made(path)
    sp = VR.spec(rig)
    plan = V.tidy(V.plan(sp))
    assert set(VR.joints_of(scene, rig)) == {j.key for j in plan}
    start = places(scene, rig)
    T = np.array(rig.top.matrix_world, float) @ np.array(VR.frame(rig), float)
    on = {p: j.key for j in plan for p in j.parts}
    for values in VALUES:
        js = VR.joints_of(scene, rig)
        values = {k: v for k, v in values.items() if k in js}
        set_all(scene, rig, dict({j.key: 0.0 for j in plan if not j.leader}, **values))
        want, now = V.place(plan, values), places(scene, rig)
        for uid, W in now.items():
            M = T @ want[on.get(uid, "")] @ np.linalg.inv(T) @ start[uid]
            assert np.abs(M[:3, 3] - W[:3, 3]).max() < 2e-4, (uid, values)
            assert np.abs(M[:3, :3] - W[:3, :3]).max() < 5e-4, (uid, values)


def test_try_it_rolls_and_goes_back():
    scene, rig = made()
    start = places(scene, rig)
    js = VR.joints_of(scene, rig)
    joints.set_value(js["steer"], 0.25)
    before = places(scene, rig)
    rig.forward = 2.0
    rig.forward = 5.0
    assert rig.forward == pytest.approx(5.0)
    sp = VR.spec(rig)
    M, rolls = V.roll_step(sp, 0.25, 5.0)
    T = np.array(VR.frame(rig), float)
    body = VR._uid(part(scene, "Body"))
    now = places(scene, rig)
    W0 = before[body]
    top = np.array(rig.top.matrix_world, float)
    assert np.abs(top[:3, 3] - (T @ M @ np.linalg.inv(T))[:3, 3]).max() < 1e-4
    assert joints.get_value(VR.joint(scene, rig, "1L.roll")) == pytest.approx(rolls["1L.roll"], abs=1e-4)
    assert np.abs(now[body] - W0).max() > 1.0
    assert VR.is_away(rig)
    rig.top.location.z += 0.5                             # moved by hand meanwhile: that stays
    VR.back_to_start(scene, rig)
    joints.set_value(js["steer"], 0.0)
    back = places(scene, rig)
    for uid, W in start.items():
        want = W.copy()
        want[2, 3] += 0.5
        assert np.abs(back[uid] - want).max() < 2e-5
    assert rig.forward == 0.0 and not VR.is_away(rig)


def test_set_up_again_keeps_names_values_and_what_follows():
    scene, rig = made()
    js = VR.joints_of(scene, rig)
    n = len(scene.fresing.joints)
    name = js["steer"].name
    js["steer"].name = "My steering"
    joints.set_value(VR.joint(scene, rig, "steer"), 0.2)
    box = part(scene, "Body")
    lamp = joints.create(scene, "ROTATE", [part(scene, "Steering wheel")] if False else [], Vector((0, 0, 1)),
                         Vector((0, 0, 1)), name="Lamp", base=rig.top, allow_empty=True, stack=False)
    joints.set_follows(scene, lamp, "My steering", ratio=2.0)
    on_hub = joints.create(scene, "ROTATE", [], Vector((0, 0.7, 0.3)), Vector((0, 1, 0)), name="On the hub",
                           base=VR.joint(scene, rig, "1L.steer").motion, allow_empty=True, stack=False)
    assert on_hub is not None and box is not None
    VR.set_axle(rig, 1, travel=[-0.05, 0.05])
    assert VR.is_stale(rig) and "Set it up again" in VR.why_not(scene, rig)
    rig = VR.set_up(scene, rig.top, rig=rig)
    assert not VR.is_stale(rig) and VR.why_not(scene, rig) == ""
    assert len(scene.fresing.joints) == n + 2 and name != "My steering"
    j = VR.joint(scene, rig, "steer")
    assert j.name == "My steering" and joints.get_value(j) == pytest.approx(0.2)
    assert joints.find(scene, "Lamp").follows == "My steering"
    assert joints.get_value(joints.find(scene, "Lamp")) == pytest.approx(0.4, abs=1e-5)
    hub = joints.rides_on(scene, joints.find(scene, "On the hub"))
    assert hub is not None and hub.name == VR.joint(scene, rig, "1L.steer").name
    assert VR.joint(scene, rig, "2L.travel").slide_max == pytest.approx(0.05)
    assert not [o.name for o in bpy.data.objects if "\u00b7" in o.name]


def test_taken_off_the_parts_are_back():
    scene = fresh()
    parents = {o.name: o.parent for o in build.iter_parts(scene)}
    n_obs = len(bpy.data.objects)
    rig = VR.pick_body(scene, [part(scene, "Body")])
    start = places(scene, rig)
    rig = VR.set_up(scene, rig.top, rig=rig)
    set_all(scene, rig, {"steer": 0.3, "1L.travel": 0.05})
    VR.take_off(scene, rig)
    assert not len(scene.fresing.joints) and not len(scene.fresing.vehicle_rigs) and len(bpy.data.objects) == n_obs
    bpy.context.view_layer.update()
    for o in build.iter_parts(scene):
        assert o.parent == parents[o.name]
        assert np.abs(np.array(o.matrix_world) - start[VR._uid(o)]).max() < 1e-5


@pytest.mark.parametrize("sense", [1, -1])
def test_a_wheel_turned_by_the_users_own_joint_keeps_it(sense):
    scene = fresh()
    rig = VR.pick_body(scene, [part(scene, "Body")])
    sp = VR.draft(rig)
    d = sp["axles"][0]["sides"]["L"]
    by = {VR._uid(o): o for o in VR.parts_below(rig.top)}
    T = rig.top.matrix_world @ VR.frame(rig)
    objs = [by[k] for k in d["wheel"]["parts"]]
    joints.create(scene, "ROTATE", objs[:1], T @ Vector(d["wheel"]["at"]),
                  T.to_3x3() @ (Vector(V.roll_axis(d)) * sense), name="My wheel")
    seat = joints.find(scene, "My wheel").frame.parent
    assert any("My wheel" in n.text and "stays" in n.text for n in VR.notes(scene, rig))
    rig = VR.set_up(scene, rig.top, rig=rig)
    j = VR.joint(scene, rig, "1L.roll")
    assert j.name == "My wheel" and VR.roll_sign(j) == sense
    assert {o.name for o in joints.members(j)} == {o.name for o in objs}
    assert joints.rides_on(scene, j).name == VR.joint(scene, rig, "1L.steer").name
    rig = VR.set_up(scene, rig.top, rig=rig)                                # and once more
    rig.forward = 1.0
    r = d["wheel"]["r"]
    assert joints.get_value(VR.joint(scene, rig, "1L.roll")) == pytest.approx(sense / r, rel=1e-3)
    VR.take_off(scene, rig)
    assert [x.name for x in scene.fresing.joints] == ["My wheel"]
    assert joints.find(scene, "My wheel").frame.parent == seat


def test_an_own_joint_that_follows_another_is_refused_in_words():
    scene = fresh()
    rig = VR.pick_body(scene, [part(scene, "Body")])
    d = VR.draft(rig)["axles"][0]["sides"]["L"]
    by = {VR._uid(o): o for o in VR.parts_below(rig.top)}
    T = rig.top.matrix_world @ VR.frame(rig)
    joints.create(scene, "ROTATE", [by[d["wheel"]["parts"][0]]], T @ Vector(d["wheel"]["at"]),
                  T.to_3x3() @ Vector((0, 1, 0)), name="My wheel")
    joints.create(scene, "ROTATE", [], Vector((0, 0, 2)), Vector((0, 0, 1)), name="Motor", base=rig.top,
                  allow_empty=True, stack=False)
    joints.set_follows(scene, joints.find(scene, "My wheel"), "Motor")
    with pytest.raises(RuntimeError, match="follows 'Motor'"):
        VR.set_up(scene, rig.top, rig=rig)
    assert len(scene.fresing.joints) == 2 and not VR.is_made(rig)


def test_copy_brings_the_whole_vehicle():
    scene, rig = made()
    joints.set_value(VR.joint(scene, rig, "steer"), 0.2)
    n = len(scene.fresing.joints)
    p = copy.paste(scene, [rig.top])
    assert p["vehicles"] == 1 and not p["left"]
    assert len(scene.fresing.joints) == 2 * n
    a, b = scene.fresing.vehicle_rigs[0], scene.fresing.vehicle_rigs[1]
    assert a.uid != b.uid and b.top.name == p["roots"][0] and VR.is_made(b) and not VR.is_stale(b)
    ka, kb = VR.joints_of(scene, a), VR.joints_of(scene, b)
    assert set(ka) == set(kb) and not {j.name for j in ka.values()} & {j.name for j in kb.values()}
    b.forward = 3.0
    joints.set_value(VR.joint(scene, b, "1L.travel"), 0.04)
    pa, pb = places(scene, a), places(scene, b)
    assert joints.get_value(VR.joint(scene, a, "1L.roll")) == 0.0 and pa and pb
    assert "vehicle" in " ".join(copy.summary(p))


def test_a_copy_of_a_part_of_it_leaves_the_set_up_behind():
    scene, rig = made()
    n = len(scene.fresing.joints)
    p = copy.paste(scene, [part(scene, "Body")])
    assert len(scene.fresing.joints) == n and len(scene.fresing.vehicle_rigs) == 1
    assert p["vehicles"] == 0


def test_remove_takes_it_along():
    scene, rig = made()
    remove.remove(scene, [rig.top])
    assert not len(scene.fresing.joints) and not len(scene.fresing.vehicle_rigs)
    assert not [o.name for o in bpy.data.objects if o.get(build.PROP_KIND) in build.JOINT_KINDS]


def test_a_wheel_removed_is_named_and_the_rest_drives():
    scene, rig = made()
    sp = VR.spec(rig)
    by = {VR._uid(o): o for o in VR.parts_below(rig.top)}
    p = remove.remove(scene, [by[k] for k in sp["axles"][1]["sides"]["R"]["wheel"]["parts"]])
    assert any("rear right wheel" in n for n in p["notes"]), p["notes"]
    rig = scene.fresing.vehicle_rigs[0]
    assert VR.why_not(scene, rig) == ""
    assert "2R.roll" not in VR.joints_of(scene, rig) and "2L.roll" in VR.joints_of(scene, rig)
    rig.forward = 1.0


def test_the_text_of_a_library_vehicle_is_enough():
    """0836b: a text and the parts, no Set-up window."""
    scene = fresh()
    rig = VR.pick_body(scene, [part(scene, "Body")])
    sp = VR.draft(rig)
    top = rig.top
    scene.fresing.vehicle_rigs.clear()
    for k in ("round", "name"):
        sp.pop(k)
    sp = json.loads(json.dumps(sp))
    rig = VR.set_up(scene, top, sp, name="Crew van")
    assert rig.name == "Crew van" and VR.why_not(scene, rig) == ""
    assert VR.joint(scene, rig, "steer").name == "Crew van Steer"
    VR.tick(scene, rig, 0)
    assert VR.is_stale(rig)
    sp["axles"][1]["sides"]["L"]["wheel"]["parts"] = ["nobody"]
    with pytest.raises(RuntimeError, match="1 part of this vehicle is not below"):
        VR.set_up(scene, top, sp)


def test_angles_in_degrees_for_a_reader():
    scene, rig = made()
    assert math.degrees(VR.get_most(rig)) == pytest.approx(35.0)
    assert rig.most == pytest.approx(math.radians(35.0))
    rig.most = math.radians(30.0)
    assert VR.is_stale(rig)
    a = rig.axles[0]
    assert a.steered and a.suspension == "DOUBLE_WISHBONE"
    a.suspension = "SIMPLE"
    assert VR.draft(rig)["axles"][0]["suspension"] == "SIMPLE"
    a.up = 0.03
    assert a.up == pytest.approx(0.03) and rig.axles[1].up != pytest.approx(0.03)
    assert Matrix is not None and logic is not None and reimport is not None


REVISION = """
import sys; sys.path[:0] = [{tools!r}]
import make_test_vehicles as M
r = M.CAR.axles[1]
r.x -= 0.10
r.points = {{k: (v[0] - 0.10, *v[1:]) for k, v in r.points.items()}}
f = M.CAR.axles[0]
f.points["strut_top"] = f.points.get("strut_top", (0, 0, 0))
C = M.build_car()
M.G.write_step(C.asm, {out!r})
"""


def test_a_model_update_fits_the_joints_again(tmp_path):
    import subprocess
    import sys
    from fresing_render.importer import step_reader
    out = str(tmp_path / "test_car.step")
    tools = os.path.join(os.path.dirname(os.path.dirname(__file__)), "tools")
    subprocess.run([sys.executable, "-c", REVISION.format(tools=tools, out=out)], check=True, timeout=300)
    step_reader.read_step(out, str(tmp_path / "c"), "draft")
    scene, rig = made()
    joints.set_value(VR.joint(scene, rig, "steer"), 0.2)
    joints.set_value(VR.joint(scene, rig, "2L.travel"), 0.03)
    names = {k: j.name for k, j in VR.joints_of(scene, rig).items()}
    root = build.model_root_of(rig.top)
    # the same file again: nothing is made again
    res = reimport.update_model(bpy.context, root, root["fr_cache"])
    rig = scene.fresing.vehicle_rigs[0]
    assert VR.why_not(scene, rig) == "" and not VR.is_stale(rig), res
    assert {k: j.name for k, j in VR.joints_of(scene, rig).items()} == names
    x = VR.spec(rig)["axles"][1]["sides"]["L"]["wheel"]["at"][0]
    root = build.model_root_of(rig.top)
    reimport.update_model(bpy.context, root, str(tmp_path / "c"))
    rig = scene.fresing.vehicle_rigs[0]
    assert VR.why_not(scene, rig) == ""
    assert VR.spec(rig)["axles"][1]["sides"]["L"]["wheel"]["at"][0] == pytest.approx(x - 0.10, abs=1e-4)
    assert {k: j.name for k, j in VR.joints_of(scene, rig).items()} == names
    assert joints.get_value(VR.joint(scene, rig, "steer")) == pytest.approx(0.2)
    assert joints.get_value(VR.joint(scene, rig, "2L.travel")) == pytest.approx(0.03)
    j = VR.joint(scene, rig, "2L.roll")
    set_all(scene, rig, {"2L.travel": 0.0, "steer": 0.0})
    at = (rig.top.matrix_world @ VR.frame(rig)).inverted() @ j.frame.matrix_world.translation
    assert at.x == pytest.approx(x - 0.10, abs=2e-4)


def test_only_the_vehicles_own_chain_is_posed():
    """Beside a big model only the vehicle's parts are read and written: its joints are made without the whole model's CAD
    pose (measured beside 25,000 parts: 3.3 s; a whole pose there is several times that)."""
    scene = fresh()
    assert bpy.ops.fresing.import_step(filepath=TRUCK, quality="draft") == {"FINISHED"}
    rig = VR.pick_body(scene, [part(scene, "Body")])
    others = [o for o in build.iter_parts(scene) if build.model_root_of(o) != rig.top]
    assert len(others) > 20
    was = {o.name: (o.parent, np.array(o.matrix_world)) for o in others}
    rig = VR.set_up(scene, rig.top, rig=rig)
    assert joints.BATCH_STATS[-1]["chain"]
    rig.forward = 2.0
    bpy.context.view_layer.update()
    assert all(o.parent == was[o.name][0] and (np.array(o.matrix_world) == was[o.name][1]).all() for o in others)
