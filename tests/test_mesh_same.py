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
from fresing_render.blender import build, chips, coolant, gcode, liquid, machining, mesh_same  # noqa: E402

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


def test_a_block_changed_by_something_else_is_written_again(scene):
    """``holds`` reads the mesh itself: what is in it decides, not what was written last."""
    sc = scene
    sc.frame_set(60)
    me = machining.settings(sc).cut_mesh
    right = dump(me)
    me.vertices[0].co.z += 0.01
    me.update()
    assert dump(me) != right
    assert machining.refresh(sc, force=True)
    assert dump(me) == right


def test_quick_normals_never_take_the_place_of_exact_ones_on_the_same_cut(scene):
    sc = scene
    sc.frame_set(sc.frame_end)
    me = machining.settings(sc).cut_mesh
    assert "custom_normal" in me.attributes                  # (no window: exact normals at once)
    exact = dump(me)
    assert machining.refresh(sc, force=True, quick=True)     # the same cut, asked quickly: left as it is
    assert dump(me) == exact and machining.runtime(sc)["shown"][3] is False
    sc.frame_set(60)                                         # another cut, asked quickly: quick normals
    assert machining.refresh(sc, frame=90, force=True, quick=True)
    assert "custom_normal" not in me.attributes and machining.runtime(sc)["shown"][3] is True
    quick = dump(me)
    assert machining.refresh(sc, frame=90, force=True, quick=True) and dump(me) == quick
    assert machining.refresh(sc, frame=90, force=True) and "custom_normal" in me.attributes   # ...then exact


def test_holds_sees_every_difference():
    me = bpy.data.meshes.new("holds test")
    co = np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (2, 0, 0)], np.float32)
    tris = np.array([(0, 1, 2), (0, 2, 3)], np.int32)
    mat = np.array([0, 1], np.int32)
    mark = np.array([(1, 2, 3), (4, 5, 6)], np.float32)
    me.from_pydata(co.tolist(), [], tris.tolist())
    me.polygons.foreach_set("material_index", mat)
    me.attributes.new("m", "FLOAT_VECTOR", "FACE").data.foreach_set("vector", mark.ravel())
    me.update()

    def holds(co=co, tris=tris, mat=mat, mark=mark, extra=()):
        return mesh_same.holds(me, co, tris, (0, 3), faces=(("material_index", mat),),
                               attrs=[("m", "vector", mark), *extra])
    assert holds()
    moved, other, painted, marked = co.copy(), tris.copy(), mat.copy(), mark.copy()
    moved[4, 2] = 1e-7
    other[1, 2] = 4
    painted[1] = 0
    marked[1, 1] = 5.5
    assert not holds(co=moved) and not holds(tris=other) and not holds(mat=painted) and not holds(mark=marked)
    assert not holds(co=co[:4])
    assert not holds(extra=[("n", "vector", mark)])          # an attribute that is not there
    assert not holds(extra=[("m", "vector", None)])          # one that must not be there
    assert not mesh_same.holds(me, co)                       # faces where none are wanted
    bpy.data.meshes.remove(me)
