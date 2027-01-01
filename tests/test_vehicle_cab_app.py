"""A truck's cab moves on its own springs (task 0886), in Blender without a window: the joints, the springs that follow by nodes, Build, Stop, idling,
the tilt and what stands in its way; vehicles without such a cab stay as they were. The sums: tests/test_vehicle_cab.py."""

SECS = 248      # until a run has recorded it (task 1022)

import json
import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, joints, tour, vehicle_cab as VC, vehicle_rig as VR, vehicles as B  # noqa: E402, F401  (the tour before its sets)
from fresing_render.blender.tour_sets import vehicle_cab as T  # noqa: E402
from fresing_render.core import vehicle_rig as V  # noqa: E402
from fresing_render.core.vehicles import cab_move as CM  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    B.FOLDER[0] = str(tmp_path_factory.mktemp("vehicles"))
    yield
    B.FOLDER[0] = None
    fresing_render.unregister()


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def truck(scene, at=(3.0, 2.0, 0.0), heading=.7, design="truck_long_round", **choices):
    sp = B.SP.change(B.SP.new("truck", design=design), **choices)
    root = B.add(scene, sp, at, heading, parts=True, lights=False)
    root.name = T.TRUCK
    return root, VR.set_up(scene, root, B.rig(root), name="Truck")


def own(root) -> dict:
    return {o[B.PART]: o for o in B._own_objects(root) if B.PART in o}


def points(ob):
    bpy.context.view_layer.update()
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    P = np.empty(3 * len(me.vertices), "f4")
    me.vertices.foreach_get("co", P)
    return P.reshape(-1, 3), me


def tie(me):
    out = np.empty((len(me.vertices), 3, 3), "f4")
    for i in range(3):
        a = np.empty(3 * len(me.vertices), "f4")
        me.attributes[f"tie{i}"].data.foreach_get("vector", a)
        out[:, i] = a.reshape(-1, 3)
    return out


def keyed(scene) -> dict:
    out = {}
    for o in scene.objects:
        if o.animation_data is not None and o.animation_data.action is not None:
            for c in o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
                out[o.name, c.data_path, c.array_index] = np.array([q.co[:] for q in c.keyframe_points])
    return out


def test_joints_springs_and_the_way_over(scene):
    root, rig = truck(scene)
    js, sp, parts = VR.joints_of(scene, rig), VR.spec(rig), own(root)
    assert {"cab.up", "cab.nod", "cab.lean", "cab.tilt", "cab.hatch", "cab.mirror.L", "cab.mirror.R"} <= set(js)
    links, cab = parts["cab_links"], parts["cab"]
    rest, me = points(links)
    ties, home = tie(me), np.linalg.inv(np.array(root.matrix_world)) @ np.array(cab.matrix_world)
    S = np.array(Matrix.Translation(links.location))
    door = np.array(parts["door_fl"].matrix_world)
    for vals in ({"cab.up": .03, "cab.nod": .012, "cab.lean": -.01}, {"cab.tilt": .03}, {"cab.hatch": 1.0, "cab.tilt": sp["cab"]["tilt"]}):
        for k in js:
            if k.startswith("cab."):
                joints.set_value(js[k], vals.get(k, 0.0))
        P, _me = points(links)
        M = V.place(V.plan(sp), vals)["cab.tilt"]
        assert np.abs(P - CM.follow(rest, ties, np.linalg.inv(S) @ M @ S)).max() < 1e-4                  # the nodes do what the sums say
        assert np.abs(np.linalg.inv(np.array(root.matrix_world)) @ np.array(cab.matrix_world) - M @ home).max() < 1e-5
        assert np.abs(np.array(parts["door_fl"].matrix_world) - door).max() > .005                     # doors, wheel and mirrors go along
    B.set_level(root, "LIGHT")
    assert len(points(links)[0]) == 0                                                                    # in traffic there is nothing there


def test_what_stands_in_the_way_is_named(scene):
    root, rig = truck(scene)
    parts = own(root)
    assert VC.why_not(scene, rig) == "" and VC.in_the_way(scene, rig) == []

    def block(name, at, size):
        me = bpy.data.meshes.new(name)
        me.from_pydata([[(2 * i - 1) * s / 2 for i, s in zip(q, size)] for q in np.ndindex(2, 2, 2)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)])
        ob = bpy.data.objects.new(name, me)
        scene.collection.objects.link(ob)
        ob.matrix_world = root.matrix_world @ Matrix.Translation(at)
        return ob
    block("Shed", (-12, 0, 1), (1, 1, 1))
    roof = block("Hall roof", (1.0, 0, 4.05), (3, 3, .1))
    assert VC.in_the_way(scene, rig) == ["Hall roof"]
    bpy.data.objects.remove(roof)
    parts["door_fl"].rotation_euler.z = -1.0
    assert VC.in_the_way(scene, rig) == ["the driver's door is open"]


def test_the_buttons(scene):
    root, rig = truck(scene)
    scene.fresing.vehicle_rigs_index = 0
    names = VC.add_steps(scene, rig)
    VC.add_steps(scene, rig, up=False)
    a = animation.active(scene)
    assert names == ["Front hatch opens", "Cab tilts forward"] and [b.name for b in a.blocks][2:] == ["Cab goes back", "Front hatch shuts"]
    assert animation.bake(scene, a)["warnings"] == []
    end = [b.start + b.duration for b in a.blocks]
    tilt = VR.joints_of(scene, rig)["cab.tilt"]
    for t, want in ((end[0], 0.0), (end[1], VR.spec(rig)["cab"]["tilt"]), (end[3], 0.0)):
        scene.frame_set(animation.frame_of(a, t))
        assert abs(joints.get_value(tilt) - want) < 1e-4
    animation.clear_keys(scene)


def test_a_drive_moves_the_cab_and_nothing_else_changes(scene):
    a, rig = T.set_up(scene, idle=0.0, tilts=False)
    root = rig.top
    bpy.context.view_layer.update()
    before = {o.name: np.array(o.matrix_world) for o in scene.objects}
    animation.bake(scene, a)
    with_it = keyed(scene)
    js = VR.joints_of(scene, rig)
    v = T.values(scene, rig, range(1, scene.frame_end + 1))
    c = VR.spec(rig)["cab"]
    assert np.ptp(v["cab.nod"]) > math.radians(.6) and np.ptp(v["cab.lean"]) > math.radians(.4) and np.ptp(v["cab.up"]) > .01
    assert min(v["cab.up"]) >= c["up"][0] - 1e-6 and max(v["cab.up"]) <= c["up"][1] + 1e-6 and max(np.abs(v["cab.nod"])) <= c["nod"] + 1e-6
    assert not np.any(v["cab.mirror.L"]) and not np.any(v["cab.tilt"])
    cab = {js[k].motion.name for k in VC.KEYS}
    animation.clear_keys(scene)
    bpy.context.view_layer.update()
    assert max(np.abs(np.array(scene.objects[n].matrix_world) - m).max() for n, m in before.items()) < 1e-5
    B.set_level(root, "LIGHT")                                                                            # Traffic: the truck drives the same, its cab hangs still
    animation.bake(scene, a)
    without = keyed(scene)
    assert {k[0] for k in with_it} - {k[0] for k in without} == cab
    assert all(np.array_equal(with_it[k], without[k]) for k in without)
    animation.clear_keys(scene)


def test_idling_without_a_drive_and_steps_of_the_users_own(scene):
    _root, rig = truck(scene)
    a = T._animation(scene, "Stands")
    js = VR.joints_of(scene, rig)
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.to_angle = "JOINT", js["cab.nod"].name, 0.0, 2.0, .01
    animation.bake(scene, a)
    assert {k[0] for k in keyed(scene)} == {js["cab.nod"].motion.name}                                    # off at the start
    VC.set_idle(rig, 1.0)
    animation.bake(scene, a)
    assert {k[0] for k in keyed(scene)} == {js["cab.nod"].motion.name}                                    # the user moves the cab: it is his
    b.joint = js["cab.hatch"].name
    animation.bake(scene, a)
    v = T.values(scene, rig, range(1, scene.frame_end + 1))
    assert .2e-3 < np.ptp(v["cab.up"]) < 2e-3 and 0 < np.ptp(v["cab.lean"]) < np.ptp(v["cab.mirror.L"]) < math.radians(1.0)
    animation.clear_keys(scene)


def test_a_truck_from_before_keeps_its_cab_on_the_frame(scene):
    """An older project's truck in parts has no cab of its own: its text, its joints and its panel are those it had."""
    root, _rig = truck(scene)
    VR.take_off(scene, VR.rigs(scene)[0])
    parts = own(root)
    for n in ("cab_links", "hatch", "mirror_l", "mirror_r"):
        bpy.data.objects.remove(parts[n])
    for n in ("steer", "door_fl", "door_fr"):
        parts[n].parent = root
    bpy.data.objects.remove(parts["cab"])
    text = B.rig(root)
    assert "cab" not in text
    rig = VR.set_up(scene, root, text, name="Old")
    assert not VC.has(rig) and not any(k.startswith("cab.") for k in VR.joints_of(scene, rig)) and "no cab on springs" in VC.why_not(scene, rig)


def test_another_shape_keeps_the_cab_and_its_springs(scene):
    """A truck in parts that becomes another cab size or design keeps its cab as the same thing, and the new springs and hoses follow it (0968's way)."""
    sp = B.SP.new("truck", design="truck_long_round")
    root = B.add(scene, sp, parts=True, lights=False)
    cab, links = own(root)["cab"], own(root)["cab_links"]
    for choices in ({"design": "truck_town"}, {"design": "truck_long_round"}):
        B.change(scene, root, **choices)
        parts, pivots = own(root), B.meta_of(B._library(B.spec(root), True))["pivots"]
        assert parts["cab"] == cab and parts["cab_links"] == links
        rest, me = points(links)
        ties = tie(me)
        assert len(rest) and np.abs(rest - CM.follow(rest, ties, np.eye(4))).max() < 1e-4              # hangs as it was made
        home = cab.location.copy()
        cab.location.z += .03
        S, M = np.array(Matrix.Translation(pivots["cab_links"])), np.array(Matrix.Translation((0, 0, .03)))
        assert np.abs(points(links)[0] - CM.follow(rest, ties, np.linalg.inv(S) @ M @ S)).max() < 1e-4
        cab.location = home
        assert not any(m.name.startswith(VC.GROUP) and m != links.modifiers[VC.GROUP] for m in links.modifiers)


def test_a_van_has_no_such_cab(scene):
    van = B.add(scene, B.SP.new("van"), parts=True, lights=False)
    assert "cab" not in B.rig(van) and "cab" not in own(van)


def test_one_mesh_is_as_it_was(scene):
    """A truck as one mesh (what stands in a yard) has nothing of all this."""
    root = B.add(scene, B.SP.new("truck", design="truck_long_round"))
    meta = json.loads(B._library(B.spec(root))["near"]["fr_vehicle_meta"])
    assert root.type == "MESH" and "springs" not in meta and "cab_links" not in json.dumps(meta)
