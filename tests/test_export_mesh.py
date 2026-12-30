"""Task 0395: Measure's Size line and File > Export mesh… (STL / OBJ / glTF) on the test crane."""

import json
import math
import os
import struct

import pytest

from fresing_render.core import export_mesh as xcore
from fresing_render.core import measure as mcore

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")
BASE = (5.0, 3.0, 0.5)                          # m: tools/make_test_crane.py's base, 5000 x 3000 x 500


# ---------------------------------------------------------------------------
# no Blender
# ---------------------------------------------------------------------------

def test_size_words():
    assert mcore.size_text(BASE, "MM") == "Size: 5 000 × 3 000 × 500 mm"
    assert mcore.size_text((0.016, 0.016, 0.0085), "MM") == "Size: 16.0 × 16.0 × 8.5 mm"   # a small part: a decimal
    assert mcore.size_text(BASE, "M") == "Size: 5.000 × 3.000 × 0.500 m"
    assert mcore.size_text((0.0254, 0.254, 2.54), "INCH") == "Size: 1.00 × 10.00 × 100.00 in"
    assert mcore.size_text(None, "MM") == mcore.NO_SIZE
    assert mcore.box_of([((0, 0, 0), (1, 1, 1)), ((-1, 0.5, 0), (0.5, 2, 3))]) == ((-1, 0, 0), (1, 2, 3))
    assert mcore.box_of([]) is None


def test_file_names_and_choices():
    assert xcore.with_ext("/a/crane", "STL") == "/a/crane.stl"
    assert xcore.with_ext("/a/crane.stl", "GLB") == "/a/crane.glb"
    assert xcore.with_ext("/a/crane.v2", "OBJ") == "/a/crane.v2.obj"
    assert xcore.safe_name('Bolt M8x20: "ISO" 4017/A2?') == "Bolt M8x20_ _ISO_ 4017_A2_"
    assert xcore.safe_name("con") == "_con" and xcore.safe_name("COM1.part") == "_COM1.part"
    assert xcore.safe_name("plate. ") == "plate" and xcore.safe_name("") == "part"
    assert xcore.unique_names(["Bolt", "bolt", "Bolt", "Nut"]) == ["Bolt", "bolt 2", "Bolt 3", "Nut"]
    assert xcore.DEFAULT_UNITS == {"STL": "MM", "OBJ": "M", "GLB": "M"}
    assert xcore.part_folder("/a/crane.stl") == "/a/crane"
    assert xcore.summary("STL", 3, 3, "MM", "/a/crane.stl") == "Exported 3 parts as STL in mm: 3 files in the folder crane"


# ---------------------------------------------------------------------------
# in Blender (as a Python module)
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, lock, measure, ops_export_mesh, quiet, ui_topbar  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(scope="module")
def scene(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path_factory.mktemp("export_mesh"))
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    return sc


def part(sc, name):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


def select(*obs):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    if obs:
        bpy.context.view_layer.objects.active = obs[0]


def exact_box(obs):
    lo, hi = [math.inf] * 3, [-math.inf] * 3
    for ob in obs:
        M = ob.matrix_world
        for v in ob.data.vertices:
            w = M @ v.co
            for i in range(3):
                lo[i], hi[i] = min(lo[i], w[i]), max(hi[i], w[i])
    return lo, hi


def shown_parts(sc):
    return [o for o in build.iter_parts(sc) if o.visible_get() and len(o.data.polygons)]


def test_size_of_a_part_a_model_and_a_turned_part(scene):
    base = part(scene, "BASE")
    select(base)
    dims = measure.selection_size(bpy.context)
    assert dims == pytest.approx(BASE, abs=1e-5)
    scene.fresing_measure.units = "MM"
    assert measure.size_line(bpy.context) == "Size: 5 000 × 3 000 × 500 mm"
    n = measure._SIZE["count"]
    measure.selection_size(bpy.context)
    assert measure._SIZE["count"] == n                    # kept while nothing changes

    root = build.model_roots(scene)[0]
    select(root)
    lo, hi = exact_box(shown_parts(scene))
    assert measure.selection_size(bpy.context) == pytest.approx([hi[i] - lo[i] for i in range(3)], abs=1e-4)
    assert measure._SIZE["parts"] == len(shown_parts(scene))

    # turned 30° about Z: the box round the part as it stands (its points), not round its turned box
    keep = base.matrix_world.copy()
    try:
        base.matrix_world = Matrix.Rotation(math.radians(30), 4, "Z") @ keep
        bpy.context.view_layer.update()
        select(base)
        lo, hi = exact_box([base])
        got = measure.selection_size(bpy.context)
        assert got == pytest.approx([hi[i] - lo[i] for i in range(3)], abs=1e-5)
        loose = 5.0 * math.cos(math.radians(30)) + 3.0 * math.sin(math.radians(30))   # the turned box's box
        assert got[0] < loose - 0.02                      # the chamfered corners are not in it
    finally:
        base.matrix_world = keep
        bpy.context.view_layer.update()

    select()
    assert measure.size_line(bpy.context) == mcore.NO_SIZE


def test_size_leaves_hidden_parts_out_and_is_cheap(scene):
    root = build.model_roots(scene)[0]
    select(root)
    full = measure.selection_size(bpy.context)
    boom = next(o for o in shown_parts(scene) if "BOOM" in o.get(build.PROP_NAME, "").upper())
    boom.hide_set(True)
    try:
        bpy.context.view_layer.update()
        less = measure.selection_size(bpy.context)
        assert less != pytest.approx(full)
        assert measure._SIZE["parts"] == len(shown_parts(scene))
    finally:
        boom.hide_set(False)
    assert measure._SIZE["ms"] < 200.0                    # the whole crane (draft): a few ms


def _stl_triangles(path):
    with open(path, "rb") as fh:
        fh.read(80)
        n = struct.unpack("<I", fh.read(4))[0]
        data = fh.read(50 * n)
    lo, hi = [math.inf] * 3, [-math.inf] * 3
    for k in range(n):
        vals = struct.unpack_from("<12f", data, 50 * k)
        for j in range(1, 4):
            for i in range(3):
                v = vals[3 * j + i]
                lo[i], hi[i] = min(lo[i], v), max(hi[i], v)
    return n, lo, hi


def _tris(obs):
    n = 0
    for o in obs:
        o.data.calc_loop_triangles()
        n += len(o.data.loop_triangles)
    return n


def _left_behind():
    return ([s for s in bpy.data.scenes if s.name.startswith(ops_export_mesh.SCENE)],
            [m for m in bpy.data.materials if m.get("fr_export")])


def test_stl_of_the_whole_model_in_mm(scene, tmp_path):
    select()
    meshes_before = len(bpy.data.meshes)
    path = str(tmp_path / "crane.stl")
    assert bpy.ops.fresing.export_mesh(filepath=path, fmt="STL", what="MODEL", units="MM") == {"FINISHED"}
    n, lo, hi = _stl_triangles(path)
    shown = shown_parts(scene)
    assert n == _tris(shown)
    elo, ehi = exact_box(shown)
    for i in range(3):
        assert lo[i] == pytest.approx(elo[i] * 1000.0, abs=0.05)
        assert hi[i] == pytest.approx(ehi[i] * 1000.0, abs=0.05)
    assert _left_behind() == ([], []) and len(bpy.data.meshes) == meshes_before
    assert scene.fresing.last_message.startswith(f"Exported {len(shown)} parts as STL in mm")


def test_stl_one_file_per_part_of_the_selection(scene, tmp_path):
    root = build.model_roots(scene)[0]
    select(root)
    shown = shown_parts(scene)
    hidden = next(o for o in shown if o.get(build.PROP_NAME) == "COVER")
    hidden.hide_set(True)
    try:
        path = str(tmp_path / "parts.stl")
        assert bpy.ops.fresing.export_mesh(filepath=path, fmt="STL", what="SELECTION", units="MM",
                                           per_part=True) == {"FINISHED"}
    finally:
        hidden.hide_set(False)
    files = sorted(os.listdir(tmp_path / "parts"))
    assert len(files) == len(shown) - 1                   # the hidden part stays out
    assert len(set(f.lower() for f in files)) == len(files) and "COVER.stl" not in files
    base_file = next(f for f in files if f.startswith("BASE"))
    n, lo, hi = _stl_triangles(str(tmp_path / "parts" / base_file))
    assert [hi[i] - lo[i] for i in range(3)] == pytest.approx([d * 1000 for d in BASE], abs=0.05)


def test_obj_and_glb_carry_colours_and_no_pictures(scene, tmp_path):
    base = part(scene, "BASE")
    select(base)
    look = base.material_slots[0].material
    colour = tuple(look.diffuse_color)
    obj = str(tmp_path / "base.obj")
    assert bpy.ops.fresing.export_mesh(filepath=obj, fmt="OBJ", what="SELECTION", units="M") == {"FINISHED"}
    mtl = open(str(tmp_path / "base.mtl"), encoding="utf-8").read()
    assert "map_" not in mtl                              # no pictures
    kd = [line.split()[1:] for line in mtl.splitlines() if line.startswith("Kd")]
    assert any(tuple(float(x) for x in k) == pytest.approx(colour[:3], abs=1e-3) for k in kd)
    xs = [float(line.split()[1]) for line in open(obj, encoding="utf-8") if line.startswith("v ")]
    assert max(xs) - min(xs) == pytest.approx(BASE[0], abs=1e-4)      # metres

    glb = str(tmp_path / "crane.glb")
    assert bpy.ops.fresing.export_mesh(filepath=glb, fmt="GLB", what="MODEL", units="M") == {"FINISHED"}
    with open(glb, "rb") as fh:
        data = fh.read()
    assert data[:4] == b"glTF"
    jlen = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + jlen])
    assert not doc.get("images") and not doc.get("textures")
    cols = [tuple(m["pbrMetallicRoughness"].get("baseColorFactor", (1, 1, 1, 1)))[:3] for m in doc["materials"]]
    assert any(c == pytest.approx(colour[:3], abs=1e-3) for c in cols)
    assert _left_behind() == ([], [])


def test_a_big_export_joins_the_parts_per_subassembly(scene, tmp_path, monkeypatch):
    """Over ``PER_PART_MAX`` parts one object per subassembly is written (the same triangles, places and colours):
    Blender's clean-up of one temporary object per part took 48 s for the stress model's 11,228 parts."""
    monkeypatch.setattr(ops_export_mesh, "PER_PART_MAX", 3)
    select()
    shown = shown_parts(scene)
    path = str(tmp_path / "joined.stl")
    assert bpy.ops.fresing.export_mesh(filepath=path, fmt="STL", what="MODEL", units="MM") == {"FINISHED"}
    n, lo, hi = _stl_triangles(path)
    assert n == _tris(shown)
    elo, ehi = exact_box(shown)
    for i in range(3):
        assert lo[i] == pytest.approx(elo[i] * 1000.0, abs=0.05)
        assert hi[i] == pytest.approx(ehi[i] * 1000.0, abs=0.05)
    glb = str(tmp_path / "joined.glb")
    assert bpy.ops.fresing.export_mesh(filepath=glb, fmt="GLB", what="MODEL", units="M") == {"FINISHED"}
    with open(glb, "rb") as fh:
        data = fh.read()
    doc = json.loads(data[20:20 + struct.unpack_from("<I", data, 12)[0]])
    colour = tuple(part(scene, "BASE").material_slots[0].material.diffuse_color)[:3]
    cols = [tuple(m["pbrMetallicRoughness"].get("baseColorFactor", (1, 1, 1, 1)))[:3] for m in doc["materials"]]
    assert any(c == pytest.approx(colour, abs=1e-3) for c in cols)
    assert 1 < len(doc["nodes"]) < len(shown)             # one node per subassembly, not per part
    assert _left_behind() == ([], [])


def test_refused_with_nothing_and_in_the_client_view(scene, tmp_path):
    select()
    assert bpy.ops.fresing.export_mesh(filepath=str(tmp_path / "x.stl"), what="SELECTION") == {"CANCELLED"}
    assert not os.path.exists(tmp_path / "x.stl")
    assert not lock.allowed("fresing.export_mesh")         # the Client view refuses it with its usual words
    assert lock.allowed("fresing.measure_size_copy")       # copying the size changes nothing


def test_the_file_menus_have_it():
    assert "fresing.export_mesh" in quiet.FILE_KEEPS
    funcs = bpy.types.TOPBAR_MT_file_export._dyn_ui_initialize()
    assert ui_topbar._draw_export in funcs


def test_obj_and_glb_keep_the_cad_names(scene, tmp_path):
    """Hunt 10 F8: names as in CAD – "BASE", not "BASE.001"; materials without ".001"."""
    base = part(scene, "BASE")
    select(base)
    obj = str(tmp_path / "n.obj")
    assert bpy.ops.fresing.export_mesh(filepath=obj, fmt="OBJ", what="MODEL", units="M") == {"FINISHED"}
    text = open(obj, encoding="utf-8").read()
    mtl = open(str(tmp_path / "n.mtl"), encoding="utf-8").read()
    objs = [l[2:].strip() for l in text.splitlines() if l.startswith("o ")]
    assert "BASE" in objs and not any(".0" in o or "\u2063" in o for o in objs)
    assert "\u2063" not in text + mtl
    mats = {l.split(None, 1)[1] for l in mtl.splitlines() if l.startswith("newmtl")}
    assert {"paint_satin", "black_oxide", "steel_ground"} <= mats   # looks of one name and colour are ONE material
    glb = str(tmp_path / "n.glb")
    assert bpy.ops.fresing.export_mesh(filepath=glb, fmt="GLB", what="MODEL", units="M") == {"FINISHED"}
    data = open(glb, "rb").read()
    jlen = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + jlen])
    assert struct.unpack_from("<I", data, 8)[0] == len(data)
    names = [n.get("name", "") for n in doc["nodes"]] + [m.get("name", "") for m in doc["materials"]]
    assert "BASE" in names and not any("\u2063" in n for n in names)
    assert not any(n.endswith(".001") for n in [n.get("name", "") for n in doc["nodes"]])


def test_repeat_stl_set(scene, tmp_path):
    base, cover = part(scene, "BASE"), part(scene, "COVER")
    path = str(tmp_path / "set.stl")
    ops_export_mesh.Job(bpy.context, [base, cover], "STL", "MM", path, True).run()
    msg = ops_export_mesh.Job(bpy.context, [base], "STL", "MM", path, True).run()
    assert "1 file in the folder set 2" in msg
    assert os.listdir(tmp_path / "set 2") == ["BASE.stl"]
    assert (tmp_path / "set" / "COVER.stl").exists()
