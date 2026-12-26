"""Hover / click pickers ask only the parts whose box the mouse ray crosses (task 0475): the same part, polygon, point
and "Not a part" as Blender's whole-scene ray, boxes that never stay stale, merged objects (0341) name their member."""

import math
import os
import random

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, faces, hover, import_settings as IS, merged, ops_import  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def imported(tmp_path, **kw):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    IS.PENDING.clear()
    if kw:
        data = IS.defaults()
        data.update({"picked": [], "paint_look_changed": False})
        data.update(kw)
        data["leave"] = IS.leave_of(data)
        IS.PENDING[IS.path_key(CRANE)] = data
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    return sc


@pytest.fixture
def crane(tmp_path):
    sc = imported(tmp_path)
    # a floor under it and a displaced plate (an object with a modifier: its evaluated mesh is what the ray sees)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -0.01))
    bpy.context.object.name = "Test floor"
    bpy.ops.mesh.primitive_cube_add(size=0.5, location=(6, 0, 0.3))
    plate = bpy.context.object
    plate.name = "Test plate"
    plate.modifiers.new("lift", "DISPLACE").strength = 0.4
    bpy.context.view_layer.update()
    return sc


def dg():
    return bpy.context.evaluated_depsgraph_get()


def parts(sc):
    return list(build.iter_parts(sc))


def rays(sc, n=120, seed=5):
    """Rays as a person's mouse makes them: from round the model through a random part's middle; some at the floor,
    some into empty space, some grazing."""
    rnd = random.Random(seed)
    ps = parts(sc)
    out = []
    for k in range(n):
        target = rnd.choice(ps).matrix_world.translation
        a = rnd.uniform(0, 2 * math.pi)
        eye = target + Vector((math.cos(a), math.sin(a), rnd.uniform(-0.3, 1.2))).normalized() * rnd.uniform(1.0, 25.0)
        jitter = Vector((rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2)))
        out.append((eye, (target + jitter - eye).normalized()))
    out += [(Vector((10, 10, 1)), Vector((0, 0, -1))), (Vector((0, 0, 10)), Vector((0, 0, 1))),
            (Vector((-30, 0, 0.5)), Vector((1, 0, 0)))]
    return out


def edge_neighbours(ob, poly):
    me = ob.evaluated_get(dg()).data
    vs = set(me.polygons[poly].vertices)
    return {p.index for p in me.polygons if vs & set(p.vertices)}


def same(sc, origin, direction):
    """Blender's whole-scene ray and the boxes give the same answer; returns the boxes' answer."""
    depsgraph = dg()
    a = sc.ray_cast(depsgraph, origin, direction)
    idx = hover.box_index(sc, depsgraph, build_now=True)
    assert idx is not None
    b = idx.ray(depsgraph, origin, direction)
    assert b is not None, "the boxes sent a plain ray to Blender's whole-scene ray"
    assert bool(a[0]) == bool(b[0]), (origin, direction, a, b)
    if a[0]:
        oa = getattr(a[4], "original", a[4])
        if oa.name != b[4].name:                               # a tie (task 0561): the same distance, the smaller part
            d = Vector(direction).normalized()
            ta, tb = (Vector(a[1]) - Vector(origin)).dot(d), (b[1] - Vector(origin)).dot(d)
            assert abs(ta - tb) < hover.TIE, (origin, direction, oa.name, b[4].name)
            size = {ob.name: s for ob, s in zip(idx.objs, idx.size)}
            assert (size[b[4].name], b[4].name) <= (size[oa.name], oa.name)
            return b
        assert (Vector(a[1]) - b[1]).length < 1e-5
        if a[3] != b[3]:                                       # a ray on an edge: the triangle next to it, same point
            assert b[3] in edge_neighbours(b[4], a[3]), (a[3], b[3])
        assert Vector(a[2]).dot(b[2]) > 0.9999
    return b


def test_the_same_part_polygon_point_and_floor_as_blender_s_ray(crane):
    hits = floor = 0
    for o, d in rays(crane):
        b = same(crane, o, d)
        if b[0]:
            hits += 1
            floor += b[4].name == "Test floor"
    assert hits > 60 and floor >= 1
    # the hover's own answer goes the same way: through the boxes, not Blender's whole-scene ray
    before = hover.stats()
    for o, d in rays(crane, 20, seed=9):
        hover.look(crane, dg(), o, d)
    after = hover.stats()
    assert after["boxes"] - before["boxes"] >= 19 and after["builds"] == before["builds"]


def test_an_object_with_a_modifier_is_hit_where_its_evaluated_mesh_is(crane):
    plate = bpy.data.objects["Test plate"]
    b = same(crane, Vector((6, 0, 5)), Vector((0, 0, -1)))
    assert b[4] is plate and b[1].z > 0.6                      # the displaced top, not the cube's own 0.55


def test_the_boxes_are_made_once_and_used_while_nothing_changes(crane):
    o, d = rays(crane, 1)[0]
    hover.stale()
    n0 = hover.stats()["builds"]
    hover.ray(crane, dg(), o, d)                               # first ray after a change: Blender's ray, no boxes yet
    for _k in range(5):
        hover.ray(crane, dg(), o, d)
    s = hover.stats()
    assert s["builds"] == n0 + 1 and s["objects"] >= len(parts(crane))


def moved_check(sc, ob, change):
    """Make the boxes, change the model, then every ray at the part's new place answers as Blender does."""
    hover.box_index(sc, dg(), build_now=True)
    change()
    depsgraph = dg()
    c = ob.matrix_world.translation
    for k in range(8):
        a = 2 * math.pi * k / 8
        eye = c + Vector((math.cos(a), math.sin(a), 0.5)) * 5.0
        d = (c - eye).normalized()
        res = hover.ray(sc, depsgraph, eye, d)                 # the hover's path, whatever it takes
        want = sc.ray_cast(depsgraph, eye, d)
        assert bool(res[0]) == bool(want[0])
        if want[0]:
            assert res[4].name == getattr(want[4], "original", want[4]).name and res[3] == want[3]


def test_stale_boxes_after_a_move_a_frame_hide_show_add_and_remove(crane):
    ps = sorted(parts(crane), key=lambda o: o.name)
    ob = ps[len(ps) // 2]

    def move():
        ob.location += Vector((0.7, -0.4, 0.3))
    moved_check(crane, ob, move)

    ob.location += Vector((0.0, 0.0, 0.2))
    ob.keyframe_insert("location", frame=1)
    ob.location += Vector((1.5, 0.0, 0.0))
    ob.keyframe_insert("location", frame=10)
    moved_check(crane, ob, lambda: crane.frame_set(10))
    moved_check(crane, ob, lambda: crane.frame_set(1))

    moved_check(crane, ob, lambda: ob.hide_set(True))
    moved_check(crane, ob, lambda: ob.hide_set(False))

    def add():
        bpy.ops.mesh.primitive_cube_add(size=3.0, location=ob.matrix_world.translation)
        bpy.context.object.name = "In the way"
    moved_check(crane, ob, add)
    moved_check(crane, ob, lambda: bpy.data.objects.remove(bpy.data.objects["In the way"]))


def test_a_joint_moves_and_the_boxes_follow(crane):
    from fresing_render.blender import joints
    pin = next(o for o in parts(crane) if o.get(build.PROP_NAME) == "BOOM.PIN")
    boom = next(o for o in parts(crane) if o.get(build.PROP_NAME, "").startswith("BOOM") and o is not pin)
    j = joints.create(crane, "ROTATE", [boom], pin.matrix_world.translation, Vector((1, 0, 0)), name="Boom test")
    name = j.name
    moved_check(crane, boom, lambda: (joints.set_value(crane.fresing.joints[name], math.radians(25)), bpy.context.view_layer.update()))


def test_an_instance_in_front_goes_to_blender_s_ray(crane):
    """Instances (a collection instance, chips) are only seen by Blender's whole-scene ray: a ray near one takes it."""
    ob = parts(crane)[0]
    src = bpy.data.objects.new("Inst src", ob.data)
    coll = bpy.data.collections.new("Inst coll")
    coll.objects.link(src)
    holder = bpy.data.objects.new("Inst holder", None)
    holder.instance_type = "COLLECTION"
    holder.instance_collection = coll
    holder.location = (0, 0, 8)
    crane.collection.objects.link(holder)
    bpy.context.view_layer.update()
    depsgraph = dg()
    idx = hover.box_index(crane, depsgraph, build_now=True)
    assert len(idx.loose) >= 1
    o, d = Vector((0, 0, 30)), Vector((0, 0, -1))
    assert idx.ray(depsgraph, o, d) is None                    # near the instance: not the boxes' call
    res = hover.ray(crane, depsgraph, o, d)
    want = crane.ray_cast(depsgraph, o, d)
    assert bool(res[0]) == bool(want[0]) and (not want[0] or res[4] == getattr(want[4], "original", want[4]))
    far = same(crane, Vector((30, 30, 0.5)), Vector((-1, 0, 0)))  # a ray far from it still goes through the boxes
    assert far is not None


def test_a_merged_object_names_the_part_under_the_mouse(tmp_path):
    sc = imported(tmp_path, merge=True, merge_level=1)
    big = [o for o in parts(sc) if merged.is_merged(o)]
    assert big
    names = set()
    for ob in big:
        recs = merged.members_of(ob)
        me = ob.data
        sets = faces.get_sets(me)
        attr = me.attributes[merged.SET_ATTR]
        for poly in list(me.polygons)[:: max(1, len(me.polygons) // 40)]:
            mw = ob.matrix_world
            n = (mw.to_3x3().inverted().transposed() @ poly.normal).normalized()
            origin, direction = mw @ poly.center + n * 0.0005, -n
            b = same(sc, origin, direction)
            if not b[0] or b[4] is not ob or b[3] != poly.index:
                continue                                       # another part lies in front
            h = hover.look(sc, dg(), origin, direction)
            k = sets[attr.data[poly.index].value - 1]["member"]
            assert h.part == ob.name and h.member == k
            assert h.member_name == recs[k]["name"] and h.text.startswith(recs[k]["name"] + ": ")
            hp = hover.look_point(sc, dg(), origin, direction)
            assert hp.member == k and hp.text == recs[k]["name"]
            names.add(recs[k]["name"])
    assert len(names) >= 3                                      # several members, each named as itself
    # a plain part has no member
    plain = next(o for o in parts(sc) if not merged.is_merged(o))
    assert hover.member_at(plain, 0) == (-1, None)


def test_the_change_handler_never_reads_the_updates_ids():
    """A model update's weld carry-over freed IDs while the depsgraph handler ran: reading ``depsgraph.updates`` there
    crashed Blender on GitHub's runners (task 0475's first run). The handler only asks which kinds of data changed."""

    class Graph:
        def __init__(self, mesh):
            self.mesh = mesh

        @property
        def updates(self):
            raise AssertionError("the handler read depsgraph.updates")

        def id_type_updated(self, kind):
            return self.mesh and kind == "MESH"

    hover._MBOX["x"] = (1, None, None)
    gen = hover._B["gen"]
    hover._on_update(None, Graph(False))
    assert hover._B["gen"] == gen + 1 and "x" in hover._MBOX        # a move: boxes stale, the meshes' own boxes kept
    hover._on_update(None, Graph(True))
    assert hover._B["gen"] == gen + 2 and "x" not in hover._MBOX    # a mesh changed: read again
