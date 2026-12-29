"""Task 0861f: a mesh that holds already what would be written into it is left alone (``blender/mesh_same.py``).

Writing any mesh makes Blender go over every object of the scene again (65 - 75 ms a picture beside 11,500 objects), and
the milled block, the chips, the coolant and the liquid were written at every frame, changed or not. The film here is
played twice, once writing everything as before and once as now: what is drawn is the same, bit for bit."""

import collections
import hashlib
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
mf = pytest.importorskip("manifold3d")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (build, chips, coolant, faces, gcode, liquid, machining, merged,  # noqa: E402
                                    mesh_same, weather_look)

HERE = os.path.dirname(__file__)
MILL = os.path.join(HERE, "data", "test_mill.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(scope="module")
def scene(addon, tmp_path_factory):
    """The test mill with everything that is drawn anew at a frame: the milled block, chips, coolant and its liquid."""
    tmp = tmp_path_factory.mktemp("same")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    machining._RUNTIME.clear()
    chips.forget()
    liquid.forget()
    gcode._CACHE.clear()
    gcode._INFO.clear()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp)
    assert bpy.ops.fresing.import_step(filepath=MILL, quality="draft") == {"FINISHED"}
    _a, r = liquid.set_up_test_model(sc, str(tmp), liquid.TEST_PROGRAM, 10.0)
    assert not r["warnings"], r["warnings"]
    machining.settings(sc).chips = "FEW"
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(str(tmp), "same.blend"))
    sc = bpy.context.scene
    assert liquid.bake_now(sc, helpers=0)
    return sc


def drawn_objects(sc) -> list:
    """Every object whose mesh a milling frame writes."""
    out = [machining.workpiece(sc)]
    out += [o for o in sc.objects if o.name.startswith(("FR Chips", "FR coolant")) and o.type == "MESH"]
    assert len(out) >= 6, [o.name for o in out]
    return sorted(out, key=lambda o: o.name)


FIELD = {"FLOAT": ("value", 1, np.float32), "INT": ("value", 1, np.int32), "BOOLEAN": ("value", 1, bool),
         "INT8": ("value", 1, np.int32), "FLOAT_VECTOR": ("vector", 3, np.float32),
         "FLOAT2": ("vector", 2, np.float32), "INT32_2D": ("value", 2, np.int32),
         "INT16_2D": ("value", 2, np.int32), "QUATERNION": ("value", 4, np.float32),
         "FLOAT_COLOR": ("color", 4, np.float32), "BYTE_COLOR": ("color", 4, np.float32)}


def dump(me) -> str:
    """Everything a mesh holds: its counts and every attribute's values (an empty one is just empty: what it keeps
    of attributes without values hangs on what was in it before)."""
    if not len(me.vertices):
        return "empty"
    h = hashlib.md5(repr((len(me.vertices), len(me.loops), len(me.polygons))).encode())
    for a in sorted(me.attributes, key=lambda a: a.name):
        field, width, kind = FIELD[a.data_type]
        v = np.zeros(len(a.data) * width, kind)
        a.data.foreach_get(field, v)
        h.update(f"{a.name} {a.domain} {a.data_type}".encode())
        h.update(v.tobytes())
    return h.hexdigest()


def play(sc, frames) -> list:
    """Per frame: each drawn object's mesh, the one in the file and the one Blender has worked out."""
    out = []
    for f in frames:
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        out.append({o.name: (dump(o.data), dump(o.evaluated_get(dg).data)) for o in drawn_objects(sc)})
    return out


def counted(monkeypatch) -> collections.Counter:
    """(mesh name, left alone?) -> times."""
    seen = collections.Counter()
    real = mesh_same.holds

    def holds(me, *args, **kw):
        same = real(me, *args, **kw)
        seen[(me.name, same)] += 1
        return same
    monkeypatch.setattr(mesh_same, "holds", holds)
    return seen


def test_the_film_is_drawn_the_same_as_when_every_mesh_is_written(scene, monkeypatch):
    sc = scene
    # forwards, a stretch backwards and a few jumps
    frames = list(range(sc.frame_start, sc.frame_end + 1))
    frames += list(range(sc.frame_end, sc.frame_end - 40, -1)) + [sc.frame_start, 90, 91, 30, 30, sc.frame_end]
    with monkeypatch.context() as old:
        old.setattr(mesh_same, "holds", lambda *a, **k: False)       # (as before task 0861f: always written)
        sc.frame_set(sc.frame_start)
        before = play(sc, frames)
    seen = counted(monkeypatch)
    sc.frame_set(sc.frame_start)
    after = play(sc, frames)
    for f, a, b in zip(frames, before, after):
        assert a == b, (f, [n for n in a if a[n] != b.get(n)])
    block = machining.settings(sc).cut_mesh.name
    assert seen[(block, True)] > 20, seen          # rapids, the wait: the block stays as it is
    assert seen[(block, False)] > 20, seen         # cutting: it is written


def test_a_frame_that_changes_nothing_writes_nothing(scene, monkeypatch):
    sc = scene
    sc.frame_set(sc.frame_end - 3)                 # after M9 and the wait: all lies still
    sc.frame_set(sc.frame_end - 2)
    seen = counted(monkeypatch)
    sc.frame_set(sc.frame_end - 1)
    sc.frame_set(sc.frame_end)
    block = machining.settings(sc).cut_mesh.name
    assert seen[(block, True)] == 2 and seen[(block, False)] == 0, seen
    assert seen[("FR Chips (fallen)", True)] == 2 and seen[("FR Chips (fallen)", False)] == 0, seen


def normals(me) -> np.ndarray:
    """The corner normals Blender draws with (reading these is safe; reading ``custom_normal``'s own values is not)."""
    v = np.zeros(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get("vector", v)
    return v


@pytest.mark.parametrize("quickly", [False, True])
def test_leaving_the_block_alone_does_not_lose_its_normals(scene, quickly):
    """The first try read the mesh back to compare it. Reading ``custom_normal`` of a mesh that is then not written
    left Blender's corner normals pointing at freed memory: garbage in the picture at the next change of its look,
    and a crash not far off (found by the task's independent tester)."""
    sc = scene
    sc.frame_set(sc.frame_end - 2)
    machining.refresh(sc, force=True)
    block = machining.workpiece(sc)
    dg = bpy.context.evaluated_depsgraph_get()
    before = normals(block.evaluated_get(dg).data)
    for f in (sc.frame_end - 1, sc.frame_end):                     # the same cut: left alone
        assert machining.refresh(sc, frame=f, quick=quickly)
    me = machining.settings(sc).cut_mesh
    extra = bpy.data.materials.new("one more")
    me.materials.append(extra)                                      # anything that has Blender copy the mesh anew
    dg = bpy.context.evaluated_depsgraph_get()
    junk = np.full(len(before), 7.5e30, np.float32)
    filler = []
    for i in range(100):                                            # (something else takes the freed memory)
        m = bpy.data.meshes.new(f"filler {i}")
        m.vertices.add(len(before) // 3)
        m.vertices.foreach_set("co", junk)
        filler.append(m)
    try:
        assert np.array_equal(normals(block.evaluated_get(dg).data), before)
        assert np.array_equal(normals(me), before)
    finally:
        me.materials.pop()
        for m in filler:
            bpy.data.meshes.remove(m)
        bpy.data.materials.remove(extra)


def test_a_forced_refresh_writes_whatever_the_block_holds(scene):
    """``holds`` cannot see a change by hand that keeps the number of points: a forced refresh writes anyway."""
    sc = scene
    sc.frame_set(60)
    me = machining.settings(sc).cut_mesh
    right = dump(me)
    me.vertices[0].co.z += 0.01
    me.update()
    assert dump(me) != right
    assert machining.refresh(sc, force=True)
    assert dump(me) == right


def test_paint_on_the_milled_block_goes_at_the_next_picture_as_before(scene):
    """Paint faces changes the block behind the writers' backs: writing at every frame took it away again, and it
    still must (the independent tester: the paint stayed for the rest of the film and every cut lost its look)."""
    sc = scene
    sc.frame_set(sc.frame_end - 1)
    block = machining.workpiece(sc)
    right = dump(block.data)
    group = sc.fresing.groups[0].name
    faces.paint(block, [0], group)
    assert dump(block.data) != right
    faces.unpaint(block, [0])
    sc.frame_set(sc.frame_end)                       # the same cut as the frame before: written all the same
    assert dump(block.data) == right
    assert mesh_same.PROP in block.data


def test_quick_normals_never_take_the_place_of_exact_ones_on_the_same_cut(scene):
    sc = scene
    sc.frame_set(sc.frame_end)
    me = machining.settings(sc).cut_mesh
    assert "custom_normal" in me.attributes                  # (no window: exact normals at once)
    exact = dump(me)
    assert machining.refresh(sc, frame=sc.frame_end - 1, quick=True)     # the same cut, asked quickly: left as it is
    assert dump(me) == exact and machining.runtime(sc)["shown"][3] is False
    sc.frame_set(60)                                         # another cut, asked quickly: quick normals
    assert machining.refresh(sc, frame=90, quick=True)
    assert "custom_normal" not in me.attributes and machining.runtime(sc)["shown"][3] is True
    quick = dump(me)
    assert machining.refresh(sc, frame=90, quick=True) and dump(me) == quick
    assert machining.refresh(sc, frame=90) and "custom_normal" in me.attributes   # ...then exact


def test_the_fingerprint_sees_every_difference():
    me = bpy.data.meshes.new("holds test")
    co = np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (2, 0, 0)], np.float32)
    tris = np.array([(0, 1, 2), (0, 2, 3)], np.int32)
    mat = np.array([0, 1], np.int32)
    mark = np.array([(1, 2, 3), (4, 5, 6)], np.float32)
    nrm = np.tile(np.array((0, 0, 1), np.float32), (6, 1))
    me.from_pydata(co.tolist(), [], tris.tolist())

    def key(co=co, tris=tris, mat=mat, mark=mark, extra=(), normals=nrm):
        return mesh_same.key(co, tris, (0, 3), faces=(("material_index", mat),), attrs=[("m", mark), *extra],
                             normals=normals)
    assert not mesh_same.holds(me, key())                    # nothing was said about this mesh yet
    mesh_same.wrote(me, key())
    assert mesh_same.holds(me, key())
    moved, other, painted, marked, turned = co.copy(), tris.copy(), mat.copy(), mark.copy(), nrm.copy()
    moved[4, 2] = 1e-7
    other[1, 2] = 4
    painted[1] = 0
    marked[1, 1] = 5.5
    turned[0] = (1, 0, 0)
    for wrong in (key(co=moved), key(tris=other), key(mat=painted), key(mark=marked), key(mark=None),
                  key(extra=[("n", mark)]), key(normals=turned), key(normals=None)):
        assert not mesh_same.holds(me, wrong)
    assert mesh_same.holds(me, key(normals=None), keep_exact=True)       # the better normals stay
    assert not mesh_same.holds(me, key(normals=turned), keep_exact=True)
    assert not mesh_same.holds(me, key(co=moved, normals=None), keep_exact=True)
    me.clear_geometry()                                      # emptied by someone: the counts tell
    assert not mesh_same.holds(me, key())
    me.from_pydata(co.tolist(), [], tris.tolist())
    me[mesh_same.PROP] = "0123456789ab:" + me[mesh_same.PROP].split(":", 1)[1]      # saved by another run of the app
    assert not mesh_same.holds(me, key())
    bpy.data.meshes.remove(me)


@pytest.mark.parametrize("change", ["faces", "merged", "weather"])
def test_whoever_changes_the_slots_of_a_mesh_takes_the_fingerprint_off(addon, change):
    me = bpy.data.meshes.new("slots")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    me[mesh_same.PROP] = "written"
    ob = bpy.data.objects.new("slots", me)
    bpy.context.scene.collection.objects.link(ob)
    if change == "faces":
        faces._write(me, [])
    elif change == "merged":
        merged._write_slots(me, [], [])
    else:
        mat = bpy.data.materials.new("weathered")
        mat[weather_look.MADE] = 1
        me.materials.append(mat)
        ob[weather_look.MARK], ob[weather_look.ADDED] = 1, 1
        assert weather_look.remove_objects(bpy.context.scene, [ob]) == 1
    assert mesh_same.PROP not in me
    bpy.data.objects.remove(ob)


def test_the_fingerprint_goes_with_a_copy_of_the_mesh(scene):
    """It lies on the mesh, so it always speaks of the geometry it lies with."""
    sc = scene
    sc.frame_set(60)
    me = machining.settings(sc).cut_mesh
    mark = me[mesh_same.PROP]
    copy = me.copy()
    assert copy[mesh_same.PROP] == mark and len(copy.vertices) == len(me.vertices)
    bpy.data.meshes.remove(copy)
