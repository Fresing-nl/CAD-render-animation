import os, sys
sys.path.insert(0, "/home/user/CAD-render-animation")
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")
import pytest
bpy = pytest.importorskip("bpy")
import addon_utils
import fresing_render
from fresing_render.blender import import_settings as IS, ops_import, copy
REPO = "/home/user/CAD-render-animation"
CRANE = os.path.join(REPO, "tests", "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    IS.PENDING.clear()
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    return bpy.context.scene


def ids():
    return {k: set(getattr(bpy.data, k).keys()) for k in ("materials", "node_groups", "libraries", "collections",
                                                           "objects", "meshes", "images", "worlds", "texts")}


def diff(a, b):
    return {k: sorted(b[k] - a[k]) for k in a if b[k] - a[k]}


def test_leftovers(tmp_path):
    d = tmp_path / "Projekt ä ö"
    d.mkdir()
    # a library file with one object
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new("LibMesh"); lo = bpy.data.objects.new("LibThing", me)
    lib = str(d / "lib.blend")
    bpy.data.libraries.write(lib, {lo})
    # project A: the crane, an own material kept by a fake user (as the material picker / mesh import do), a linked object
    sc = fresh()
    m = bpy.data.materials.new("FRM Mine"); m.use_fake_user = True
    ng = bpy.data.node_groups.new("FR kept group", "ShaderNodeTree"); ng.use_fake_user = True
    with bpy.data.libraries.load(lib, link=True) as (f, t):
        t.objects = ["LibThing"]
    for o in t.objects:
        sc.collection.objects.link(o)
    a = str(d / "projekt é.blend")
    bpy.ops.wm.save_as_mainfile(filepath=a)
    # project B
    sc = fresh()
    b = str(tmp_path / "b.blend")
    bpy.ops.wm.save_as_mainfile(filepath=b)
    before = ids()
    got = copy.read_project(a)
    print("read error:", got["error"], "models:", [m["name"] for s in got["scenes"] for m in s["models"]])
    after_read = ids()
    print("left behind by READING the project (window shows its list):", diff(before, after_read))
    p = copy.bring(sc, a)
    print("roots:", p["roots"])
    after = ids()
    print("added by bring:", {k: v[:8] for k, v in diff(after_read, after).items()})
    tmp = [n for k in after for n in after[k] if n.startswith(copy.TMP)]
    print("names still with TMP:", tmp[:5])
    print("libraries:", [(l.name, l.filepath, l.users) for l in bpy.data.libraries])
    print("linked ids now:", [(k, i.name) for k in ("objects", "meshes", "materials") for i in getattr(bpy.data, k) if i.library])
    bpy.ops.wm.save_mainfile()
    bpy.ops.wm.open_mainfile(filepath=b)
    print("libraries after save+reopen:", [(l.name, l.users) for l in bpy.data.libraries])


def test_plain_project_leaves_library(tmp_path):
    sc = fresh()
    a = str(tmp_path / "plain a.blend")
    bpy.ops.wm.save_as_mainfile(filepath=a)
    sc = fresh()
    b = str(tmp_path / "b.blend")
    bpy.ops.wm.save_as_mainfile(filepath=b)
    before = ids()
    copy.read_project(a)
    print("PLAIN read left:", diff(before, ids()))
    copy.bring(sc, a)
    print("PLAIN after bring libraries:", [(l.name, l.users, len([i for i in bpy.data.objects if i.library == l])) for l in bpy.data.libraries])
    bpy.ops.wm.save_mainfile()
    bpy.ops.wm.open_mainfile(filepath=b)
    print("PLAIN after save+reopen libraries:", [(l.name, l.users) for l in bpy.data.libraries])
    print("linked ids after reopen:", sum(1 for k in ("objects", "meshes", "materials") for i in getattr(bpy.data, k) if i.library))


def test_joint_name_clash(tmp_path):
    from mathutils import Vector
    from fresing_render.blender import joints
    def mk(sc):
        boom = next(o for o in sc.objects if o.get("fr_name") == "BOOM.ASM" and o.get("fr_kind"))
        pin = next(o for o in sc.objects if o.get("fr_name") == "BOOM.PIN")
        j = joints.create(sc, "ROTATE", [boom], pin.matrix_world.translation.copy(), Vector((1, 0, 0)), ref=pin, name="Boom")
        return j
    sc = fresh(); j = mk(sc); joints.set_value(j, 0.2)
    a = str(tmp_path / "a.blend"); bpy.ops.wm.save_as_mainfile(filepath=a)
    sc = fresh(); mk(sc)
    b = str(tmp_path / "b.blend"); bpy.ops.wm.save_as_mainfile(filepath=b)
    p = copy.bring(sc, a)
    print("joints:", [(x.name, round(joints.get_value(x), 3)) for x in sc.fresing.joints])
    bpy.context.view_layer.update()
    booms = [o for o in sc.objects if o.get("fr_name") == "BOOM.ASM"]
    before = {o.name: o.matrix_world.copy() for o in booms}
    j2 = [x for x in sc.fresing.joints if x.name != "Boom"][0]
    joints.set_value(j2, 0.6)
    bpy.context.view_layer.update()
    print("moved by", j2.name, ":", [o.name for o in booms if (o.matrix_world.translation - before[o.name].translation).length > 1e-6 or (o.matrix_world.to_quaternion().rotation_difference(before[o.name].to_quaternion()).angle > 1e-6)])
    print("orphan check:", [n for n in bpy.data.objects.keys() if copy.TMP in n])


def test_cost_scales_with_whole_source(tmp_path):
    import time
    sc = fresh()
    a0 = str(tmp_path / "small.blend"); bpy.ops.wm.save_as_mainfile(filepath=a0)
    me = bpy.data.meshes.new("filler")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    col = bpy.data.collections.new("other stuff"); sc.collection.children.link(col)
    for i in range(20000):
        col.objects.link(bpy.data.objects.new(f"F{i}", me))
    a1 = str(tmp_path / "big.blend"); bpy.ops.wm.save_as_mainfile(filepath=a1)
    sc = fresh()
    for a in (a0, a1):
        t = time.perf_counter(); got = copy.read_project(a, again=True); tr = time.perf_counter() - t
        uid = got["scenes"][0]["models"][0]["uid"]
        t = time.perf_counter(); copy.bring(sc, a, uids=[uid]); tb = time.perf_counter() - t
        print(f"COST {os.path.basename(a)}: read {tr:.2f} s, bring the 24-part crane {tb:.2f} s, objects here {len(bpy.data.objects)}")


def test_edge_sign():
    from fresing_render.blender import place, build
    sc = fresh()
    bpy.context.view_layer.update()
    base = next(o for o in sc.objects if o.type == "MESH" and o.get(build.PROP_NAME) == "BASE")
    me = base.data
    W = base.matrix_world
    ups = [f for f in me.polygons if f.normal.z > 0.999]
    top_z = max((W @ f.center).z for f in ups)
    tops = [f for f in ups if abs((W @ f.center).z - top_z) < 1e-6]
    out = []
    for f in tops:
        for a, b in f.edge_keys:
            mid = W @ ((me.vertices[a].co + me.vertices[b].co) / 2)
            d, L = place.edge_direction(base, f.index, mid)
            out.append((f.index, tuple(round(x, 3) for x in d), round(L, 3), tuple(round(x, 3) for x in mid)))
    print("EDGES of the top:", len(tops), "faces")
    for o in out[:12]:
        print("EDGE", o)


def test_edge_on_a_triangulated_deck():
    from fresing_render.blender import place
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new("deck")
    me.from_pydata([(0, 0, 0), (10, 0, 0), (10, 1, 0), (0, 1, 0)], [], [(0, 1, 2), (0, 2, 3)])   # as an import gives it
    ob = bpy.data.objects.new("deck", me); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    for pt in ((5, 0.3, 0), (2, 0.1, 0), (8, 0.6, 0)):
        # which triangle holds the point
        f = 0 if pt[1] <= pt[0] / 10 else 1
        d, L = place.edge_direction(ob, f, pt)
        import math
        print("DECK click", pt, "-> edge", tuple(round(x, 3) for x in d), f"{L:.2f} m", "off the side by",
              round(math.degrees(math.acos(min(1, abs(d[0])))), 1), "deg")
