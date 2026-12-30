"""Task 1000e (the second AI's 0998c, faults 2 and 3): an open face keeps its 10 mm when its thing is scaled; Remove leaves a thing that follows a vehicle
with one of Blender's own constraints where it was, also with keys. The first test of each block is the second AI's own way to show the fault."""
import random

import pytest
from test_hidden_weights_0999b import mixer, move, one, poses, stays, update
from test_transporter_pair import addon, built  # noqa: F401 - fixtures
from test_vehicle_keeps import cube, place, same
from test_vehicle_sets import queue

bpy = pytest.importorskip("bpy")
import numpy as np  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from fresing_render.blender import animation, transporter as T, transporter_example as X, transporter_load as L, transporter_ways as W, vehicle_loads, vehicle_sets, vehicles as B  # noqa: E402

SPLIT_FROM = "test_transporter_pair"
STEEL = 7.85                                                        # t/m3


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def mesh(scene, name, points, faces):
    ob = bpy.data.objects.new(name, bpy.data.meshes.new(name))
    ob.data.from_pydata(points, [], faces)
    scene.collection.objects.link(ob)
    return ob


def sheet(scene, name="Plate", a=1.0, b=1.0):
    return mesh(scene, name, [(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0)], [(0, 1, 2, 3)])


def open_box(scene, name="Open"):
    """A box of 2 x 2 x 2 m without its lid."""
    return mesh(scene, name, [(x, y, z) for z in (-1, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])


def area(ob):
    """m2 of the faces as they stand in the world, point by point."""
    M = np.array(ob.matrix_world)
    P = np.array([(*v.co, 1) for v in ob.data.vertices]) @ M.T[:, :3]
    ob.data.calc_loop_triangles()
    return sum(np.linalg.norm(np.cross(P[b] - P[a], P[c] - P[a])) / 2 for a, b, c in (t.vertices for t in ob.data.loop_triangles))


# ---------------------------------------------------------------------------------------------- 1. a plate stays 10 mm

def test_a_flat_plate_scaled_in_its_height_weighs_the_same(scene):
    it = T.add(scene, at=(0, 0, 0), name="Four", lines=4, height=1.5)
    mx, my = T.machine(it.top)[1].middle
    plate = sheet(scene, a=25, b=25)
    plate.location = (mx, my, 1.5)
    update()
    W.add_loads(scene, it, [plate])
    W.go(scene, it, [W.line((mx, my), (mx - 20, my), reverse=True)])
    was, said = L.on_lines(scene, it), built(scene)
    assert was["load"] == pytest.approx(196.25, abs=.01) and any("55.3" in w and "48.8" in w for w in said), (was, said)
    animation.clear_keys(scene)
    plate.scale.z = .1
    update()
    now, again = L.on_lines(scene, it), built(scene)
    assert now["load"] == pytest.approx(196.25, abs=.01) and now["line"] == pytest.approx(was["line"]), now
    assert again == said


@pytest.mark.parametrize("scale", [(1, 1, 0), (1, 1, -3), (2, 2, 2), (.001, 1, 1), (3, .5, 40)])
def test_an_open_face_is_10_mm_thick_in_the_world(scene, scale):
    for ob in (sheet(scene), open_box(scene)):
        ob.scale = scale
        ob.rotation_euler = (.4, -1.1, 2)
        update()
        assert L.shapes_weigh(scene, [ob]) == pytest.approx(area(ob) * .010 * STEEL, rel=1e-4), ob.name


def test_a_closed_box_is_weighed_by_its_volume_as_before(scene):
    box = X.mesh_object(scene, "Box", [((-1, -1, 0), (1, 1, 1))], X._look("red", X.RED))
    for scale, tonnes in (((1, 1, 1), 31.4), ((1, 1, .1), 3.14), ((-2, 1, 1), 62.8), ((1, 1, 1), 31.4)):
        box.scale = scale
        update()
        assert L.shapes_weigh(scene, [box]) == pytest.approx(tonnes, abs=.01)


def test_one_plate_used_many_times_each_with_its_own_size(scene):
    """The same mesh, scaled, turned, mirrored and sheared (a turned child of a scaled parent), and a thickness given by Solidify."""
    rng = random.Random(1000)
    first = open_box(scene)
    obs = [first]
    for i in range(30):
        ob = bpy.data.objects.new(f"Copy {i}", first.data)
        scene.collection.objects.link(ob)
        ob.scale = [rng.choice((-1, 1)) * 10 ** rng.uniform(-3, 1) for _ in range(3)]
        ob.rotation_euler = [rng.uniform(-3, 3) for _ in range(3)]
        if i % 3 == 0:
            ob.parent = rng.choice(obs)
        obs.append(ob)
    update()
    for ob in obs:
        if not ob.children:
            assert L.shapes_weigh(scene, [ob]) == pytest.approx(area(ob) * .010 * STEEL, rel=1e-3, abs=1e-6), ob.name
    tops = [o for o in obs if o.parent is None]
    assert L.shapes_weigh(scene, tops) == pytest.approx(sum(map(area, obs)) * .010 * STEEL, rel=1e-3)


@pytest.mark.parametrize("how", ["array", "group", "nodes", "nodes of a group"])
def test_copies_of_an_open_face(scene, how):
    """Each copy counts with its own size, also those that nodes only place."""
    plate = sheet(scene, a=1, b=1)
    holder = plate
    if how == "array":
        a = plate.modifiers.new("Array", "ARRAY")
        a.count, a.relative_offset_displace = 3, (1.5, 0, 0)
        plate.scale = (1, 1, .1)
    else:
        group = bpy.data.collections.new("Plates")
        scene.collection.objects.unlink(plate)
        group.objects.link(plate)
        plate.scale, plate.rotation_euler = (1, .5, .1), (0, 0, .7)
        holder = bpy.data.objects.new("Holder", None)
        scene.collection.objects.link(holder)
        if how == "group":
            holder.instance_type, holder.instance_collection, holder.scale = "COLLECTION", group, (3, 2, .01)
        else:
            holder = mesh(scene, "Holder", [(0, 0, 0), (5, 0, 0), (0, 5, 0)], [(0, 1, 2)])
            tree = bpy.data.node_groups.new("Place", "GeometryNodeTree")
            tree.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
            tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
            n = tree.nodes
            put, out, inn = n.new("GeometryNodeInstanceOnPoints"), n.new("NodeGroupOutput"), n.new("NodeGroupInput")
            both = n.new("GeometryNodeJoinGeometry")                # (a thing of copies alone is not seen by the bed at all: 0999b's report)
            put.inputs["Scale"].default_value, put.inputs["Rotation"].default_value = (3, 2, .01), (0, .5, .2)
            if how == "nodes":
                src = n.new("GeometryNodeObjectInfo")
                src.inputs["Object"].default_value, src.inputs["As Instance"].default_value = plate, True
                src.transform_space = "ORIGINAL"
            else:
                src = n.new("GeometryNodeCollectionInfo")
                src.inputs["Collection"].default_value = group
            for a, b in ((inn.outputs[0], put.inputs["Points"]), (src.outputs["Geometry" if how == "nodes" else "Instances"], put.inputs["Instance"]), (put.outputs[0], both.inputs[0]),
                         (inn.outputs[0], both.inputs[0]), (both.outputs[0], out.inputs[0])):
                tree.links.new(a, b)
            holder.modifiers.new("Place", "NODES").node_group = tree
    update()
    # What Blender itself draws, copy by copy, is the truth here.
    dg = bpy.context.evaluated_depsgraph_get()
    seen = []
    for inst in dg.object_instances:
        ob = inst.object
        if ob.type != "MESH" or not len(ob.data.polygons):
            continue
        me = ob.data
        me.calc_loop_triangles()
        P = [inst.matrix_world @ v.co for v in me.vertices]
        seen.append(sum((P[b] - P[a]).cross(P[c] - P[a]).length / 2 for a, b, c in (t.vertices for t in me.loop_triangles)))
    assert len(seen) == {"array": 1, "group": 1}.get(how, 4) and sum(seen) > 1, seen
    assert L.shapes_weigh(scene, [holder]) == pytest.approx(sum(seen) * .010 * STEEL, rel=1e-3)


# ------------------------------------------------------------------------------- 2. a load that follows it with a constraint

def follow(ob, target, kind="COPY_LOCATION", **how):
    c = ob.constraints.new(kind)
    c.target = target
    for k, v in how.items():
        setattr(c, k, v)
    if kind == "CHILD_OF":
        c.set_inverse_pending = False
    return c


def test_a_keyed_load_that_copies_the_place_of_a_trailer_stays(scene):
    sid, _n, _w = queue(scene)
    trailer = vehicle_sets.members(scene, sid)[1]
    a, b = cube(scene, "Cargo A"), cube(scene, "Cargo B")
    b.keyframe_insert("location", frame=1)
    for ob in (a, b):
        follow(ob, trailer)
    was = place(a), place(b)
    assert same(*was) and was[0].translation.x < -10 and vehicle_sets.by_hand(trailer)
    vehicle_sets.remove_set(scene, sid)
    assert same(place(a), was[0]) and same(place(b), was[1]), (was, place(a), place(b))
    scene.frame_set(20)
    assert same(place(b), was[1])
    assert "'Cargo B'" in vehicle_loads.SAID[0] and "stays where it was" in vehicle_loads.SAID[0]


KINDS = {"COPY_LOCATION": {}, "COPY_ROTATION": {}, "COPY_TRANSFORMS": {"mix_mode": "BEFORE_FULL"}, "TRACK_TO": {}, "DAMPED_TRACK": {}, "LOCKED_TRACK": {},
         "LIMIT_DISTANCE": {"distance": 3.0}, "FLOOR": {"offset": 5.0}, "STRETCH_TO": {"rest_length": 4.0}, "CHILD_OF": {},
         "TRANSFORM": {"map_from": "ROTATION", "from_max_z_rot": 1.0, "to_max_x": 3.0}, "PIVOT": {"rotation_range": "ALWAYS_ACTIVE"}}


@pytest.mark.parametrize("how", ["keyed", "parent moves", "strength keyed", "one that stays"])
@pytest.mark.parametrize("kind", list(KINDS))
def test_every_way_to_follow_stays_at_every_frame(scene, kind, how):
    on = mixer(scene)
    on.location, on.rotation_euler.z = (7, 2, 0), .6
    ob = cube(scene, "Cargo", at=(1, 5, 2))
    c = follow(ob, on, kind, **KINDS[kind])
    if how == "keyed":
        move(ob)
        ob.keyframe_insert("rotation_euler", frame=1)
        ob.rotation_euler.x = 1
        ob.keyframe_insert("rotation_euler", frame=20)
    elif how == "parent moves":
        up = bpy.data.objects.new("Own", None)
        scene.collection.objects.link(up)
        ob.parent = up
        move(up, 1, 5)
    elif how == "strength keyed":
        c.influence = 0
        c.keyframe_insert("influence", frame=1)
        c.influence = 1
        c.keyframe_insert("influence", frame=20)
    else:
        other = bpy.data.objects.new("Other", None)
        scene.collection.objects.link(other)
        other.location = (3, 3, 3)
        move(other, 2, 4)
        follow(ob, other, "CHILD_OF")
    update()
    stays(scene, on, ob, frame=7)
    assert "'Cargo'" in vehicle_loads.SAID[0]


@pytest.mark.parametrize("space", ["LOCAL", "WORLD"])
def test_a_part_of_the_vehicle_followed_in_its_own_space(scene, space):
    on = mixer(scene)
    on.location, on.rotation_euler.z = (7, 2, 0), .6
    part = next(o for o in on.children if o.get(B.PART) and o.location.length > .5)
    obs = []
    for kind in ("COPY_LOCATION", "COPY_ROTATION", "COPY_TRANSFORMS"):
        ob = cube(scene, kind)
        move(ob)
        follow(ob, part, kind, target_space=space)
        obs.append(ob)
    stays(scene, on, *obs)


def test_one_that_lies_on_the_shape_itself_stays(scene):
    """Shrinkwrap needs a face under it, not a point."""
    on = mixer(scene)
    on.location.x = 7
    update()
    part = max((o for o in on.children if o.get(B.PART) and o.type == "MESH"), key=lambda o: o.dimensions.length)
    ob = cube(scene, "Sticker", at=(8, 6, 3))
    move(ob, 0, -1)
    follow(ob, part, "SHRINKWRAP", shrinkwrap_type="NEAREST_SURFACE")
    update()
    assert (place(ob).translation - Vector((8, 6, 3))).length > .5
    before = len(B.vehicles(scene))
    stays(scene, on, ob)
    assert len(B.vehicles(scene)) == before - 1
    left = [(o.name, o.hide_render, o.display_type, list(o.keys())) for o in scene.objects if o.type == "MESH" and o != ob]
    assert len(left) == 1 and left[0][1:] == (True, "BOUNDS", []), left


def test_a_plain_one_is_let_loose_as_before(scene):
    """Without keys, a parent or another constraint its place says it all: no empty is left."""
    on = mixer(scene)
    on.location, on.rotation_euler.z = (7, 2, 0), .6
    ob = cube(scene, "Cargo")
    follow(ob, on)
    follow(ob, on, "COPY_ROTATION")
    empties = sum(o.type == "EMPTY" for o in bpy.data.objects if o not in (on, *on.children_recursive))
    stays(scene, on, ob)
    assert not len(ob.constraints) and sum(o.type == "EMPTY" for o in bpy.data.objects) == empties


def test_two_ties_to_one_vehicle_share_one_stand(scene):
    on = mixer(scene)
    on.location, on.rotation_euler.z = (7, 2, 0), .6
    ob = cube(scene, "Cargo")
    move(ob)
    follow(ob, on)
    follow(ob, on, "COPY_ROTATION")
    stays(scene, on, ob)
    assert len({c.target for c in ob.constraints}) == 1 and len(ob.constraints) == 2


def test_a_camera_that_looks_at_it_keeps_looking(scene):
    on = mixer(scene)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(cam)
    cam.location = (20, -20, 4)
    move(cam, 0, -30)
    follow(cam, on, "TRACK_TO", track_axis="TRACK_NEGATIVE_Z", up_axis="UP_Y")
    stays(scene, on, cam)
    assert vehicle_loads.SAID[0] == "'Camera' followed a vehicle that is gone: it stays where it was"


@pytest.mark.parametrize("seed", range(4))
def test_followers_by_chance_stay(scene, seed):
    rng = random.Random(seed)
    on = mixer(scene)
    on.location, on.rotation_euler = (7, -4, 0), Euler((0, 0, rng.uniform(-3, 3)))
    body = [on, *(o for o in on.children if o.get(B.PART))]
    obs = []
    for i in range(20):
        ob = cube(scene, f"Load {i}", None, [rng.uniform(-3, 3) for _ in range(3)], rng.uniform(-3, 3))
        if rng.random() < .4:
            up = bpy.data.objects.new(f"Own {i}", None)
            scene.collection.objects.link(up)
            up.location = [rng.uniform(-9, 9) for _ in range(3)]
            if rng.random() < .5:
                move(up, rng.randrange(3), 3)
            ob.parent = up
        for _ in range(rng.randrange(1, 4)):
            kind = rng.choice(list(KINDS))
            follow(ob, rng.choice((*body, *obs[-2:])), kind, **KINDS[kind]).influence = rng.choice((1, 1, .4))
        if rng.random() < .5:
            move(ob, rng.randrange(3), rng.uniform(-2, 2))
        obs.append(ob)
    update()
    stays(scene, on, *obs, frame=rng.choice((1, 9, 20)))


def test_on_a_moving_ship_a_keyed_one_does_as_one_without_keys(scene):
    """Both rode with the truck on deck. Let loose, the keyed one jumped 11 m, the other not; the ship's own tie on a machine is no reason for a stand."""
    from pathlib import Path

    from fresing_render.blender import build, vessel_motion as VM
    assert bpy.ops.fresing.import_step(filepath=str(Path(__file__).parent / "data" / "test_crane_a.step"), quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    scene.fresing.background, scene.fresing.vessel.enabled = "DECK", True
    update()
    on = mixer(scene)
    on.parent = build.model_roots(scene)[0]
    keyed, plain = cube(scene, "Keyed"), cube(scene, "Plain")
    for ob in (keyed, plain):
        ob[build.PROP_KIND], ob[build.PROP_ROOT] = "assembly", True
    with VM.at_rest(scene):
        on.location.x += 7
        update()
        for ob in (keyed, plain):
            follow(ob, on)
        keyed.keyframe_insert("location", frame=1)
    VM.sync(scene)
    was = poses(scene, keyed)
    scene.frame_set(7)
    B.remove(scene, on)
    now = poses(scene, keyed)
    assert all(same(a, b) for a, b in zip(now, poses(scene, plain))) and not same(now[0], now[2])
    assert all((a.translation - b.translation).length < .2 for a, b in zip(was, now)), (was, now)
    assert [c.name for c in plain.constraints] == [VM.CON]
