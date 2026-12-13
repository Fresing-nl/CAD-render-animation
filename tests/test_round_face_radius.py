"""Task 0608: each round face keeps its own radius.

The importer keeps ONE axis per line (``fr_axes``: the line's largest radius, as before) and, beside ``fr_axis_faces``,
each round face's own radius (``axis_radii`` in the cache, ``fr_axis_radii`` on the mesh). Test model:
``tools/make_test_round_faces.py`` – a lug (bore Ø40.4 on the line of its R40 top), a padeye (bore Ø76, R120 end), a
stepped shaft (three radii on one line), a cylinder with a cone on one line.
"""

import json
import os
import re
import subprocess
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "tools")))

from fresing_render.core import axis_radii, mesh_faces  # noqa: E402
from fresing_render.importer import step_reader  # noqa: E402

import make_test_round_faces as MT  # noqa: E402

HERE = os.path.dirname(__file__)
ROOT = os.path.abspath(os.path.join(HERE, ".."))
STEP = os.path.join(HERE, "data", "test_round_faces.step")


# ---- the plain helper -------------------------------------------------------------------------------------------

def test_helper_reads_own_radii_and_falls_back_to_the_axis():
    axes = [0, 0, 0, 0, 0, 1, 0.12, 1, 0, 0, 1, 0, 0, 0.05]
    faces = [0, 4, 0, 4, 6, 0, 10, 2, 1]
    assert axis_radii.checked(faces, [0.038, 0.12, 0.05]) == [0.038, 0.12, 0.05]
    assert axis_radii.checked(faces, [0.038, 0.12]) is None           # not one per face
    assert axis_radii.checked(faces, None) is None
    assert axis_radii.checked(faces, [0.038, float("nan"), 0.05]) is None
    assert axis_radii.radius_of(axes, [0.038, 0.12, 0.05], 0, 0) == pytest.approx(0.038)
    assert axis_radii.radius_of(axes, None, 0, 0) == pytest.approx(0.12)          # an older mesh: the line's
    assert np.allclose(axis_radii.per_face(axes, faces, [0.038, 0.12, 0.05]), [0.038, 0.12, 0.05])
    assert np.allclose(axis_radii.per_face(axes, faces), [0.12, 0.12, 0.05])
    assert np.allclose(axis_radii.per_face(axes, faces + [0, 1, 9]), [0.12, 0.12, 0.05, 0.0])   # a bad axis number


def test_the_test_model_is_what_its_maker_writes(tmp_path):
    out = tmp_path / "m.step"
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "make_test_round_faces.py"), str(out)], check=True,
                   capture_output=True)
    strip = lambda p: [ln for ln in open(p, encoding="utf-8", errors="replace").read().splitlines()  # noqa: E731
                       if not ln.startswith("FILE_NAME")]
    assert len(strip(out)) == len(strip(STEP))


# ---- the importer -----------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def read(tmp_path_factory):
    out = tmp_path_factory.mktemp("rf")
    info = step_reader.read_step(STEP, str(out), "normal")
    return info, out


def _own(info, name):
    node = next(n for n in info["nodes"] if n["name"] == name)
    meta = info["meshes"][node["mesh"]]
    return meta


@pytest.mark.parametrize("name", sorted(MT.EXPECT))
def test_each_round_face_reads_its_own_radius(read, name):
    info, _out = read
    meta = _own(info, name)
    point, direction, radii = MT.EXPECT[name]
    af = meta["axis_faces"]
    own = meta["axis_radii"]
    assert len(own) == len(af) // 3 > 0
    got = sorted({round(r * 1000.0, 2) for r in own})
    assert got == sorted(radii), (name, got)
    # still ONE axis for the line, with the line's largest radius (joints, paths, tracks read the line)
    ax = np.asarray(meta["axes"], float).reshape(-1, 7)
    d = np.asarray(direction, float)
    on = [a for a in ax if abs(abs(a[3:6] @ d) - 1.0) < 1e-6
          and np.linalg.norm(np.cross(a[0:3] * 1000.0 - np.asarray(point), d)) < 1e-3]
    assert len(on) == 1
    assert on[0][6] * 1000.0 == pytest.approx(max(radii), abs=1e-6)
    for k in range(len(af) // 3):
        assert af[3 * k + 2] < len(ax)


def test_an_old_cache_is_never_taken(read, tmp_path):
    info, out = read
    # same version, but a mesh without its own radii (a cache written before this task under a hand-raised number)
    head = json.loads((out / "tree.json").read_text(encoding="utf-8"))
    for m in head["meshes"]:
        m.pop("axis_radii", None)
    (tmp_path / "tree.json").write_text(json.dumps(head), encoding="utf-8")
    (tmp_path / "meshes.npz").write_bytes((out / "meshes.npz").read_bytes())
    old = step_reader._old_cache(str(tmp_path))
    key = next(m["key"] for m in head["meshes"] if m.get("key") and m.get("axis_faces"))
    assert step_reader._take_old(old, key) is None                   # meshed again, never a crash
    # an older CACHE_VERSION is not read at all
    head["version"] = step_reader.CACHE_VERSION - 1
    (tmp_path / "tree.json").write_text(json.dumps(head), encoding="utf-8")
    assert step_reader._old_cache(str(tmp_path)) is None
    assert step_reader.CACHE_VERSION >= 11


def test_a_model_update_takes_the_own_radii_along(read, tmp_path):
    info, out = read
    again = step_reader.read_step(STEP, str(tmp_path), "normal", reuse_dir=str(out))
    for name in MT.EXPECT:
        assert _own(again, name)["axis_radii"] == _own(info, name)["axis_radii"]


def test_simple_fasteners_keep_one_radius_per_face():
    res = (np.zeros((3, 3), np.float32), np.zeros((3, 3), np.float32), np.zeros((1, 3), np.int32),
           np.full(1, -1, np.int16), [])
    out = step_reader.simplify(res, [[0, 0, 0, 0, 0, 1, 0.01]], [0, 1, 0], [0, 1], None, [0.004])
    assert out[4] == [0.004] and len(out) == 5


# ---- a mesh model (glTF / OBJ): the same list -----------------------------------------------------------------

def _ring(r, z0, z1, n=48):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    lo = np.c_[r * np.cos(a), r * np.sin(a), np.full(n, z0)]
    hi = np.c_[r * np.cos(a), r * np.sin(a), np.full(n, z1)]
    pos = np.vstack([lo, hi])
    i = np.arange(n)
    j = (i + 1) % n
    tri = np.vstack([np.c_[i, j, n + j], np.c_[i, n + j, n + i]])
    return pos, tri


def test_mesh_faces_give_each_cylinder_its_own_radius():
    p1, t1 = _ring(0.015, 0.0, 0.05)
    p2, t2 = _ring(0.035, 0.05, 0.08)
    pos = np.vstack([p1, p2])
    tri = np.vstack([t1, t2 + len(p1)])
    nrm = pos.copy()
    nrm[:, 2] = 0
    nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    fs = mesh_faces.split(pos, tri, nrm)
    assert len(fs.axis_radii) == len(fs.axis_faces) // 3 == 2
    assert len(fs.axes) == 1                                          # one line
    assert sorted(round(r * 1000, 1) for r in fs.axis_radii) == [15.0, 35.0]


# ---- every reader of the axes still reads them ------------------------------------------------------------------

def _readers():
    out = []
    for base, _dirs, files in os.walk(os.path.join(ROOT, "fresing_render")):
        for f in files:
            if f.endswith(".py"):
                p = os.path.join(base, f)
                src = open(p, encoding="utf-8").read()
                if "fr_axes" in src or "fr_axis_faces" in src or "axis_faces" in src:
                    out.append((os.path.relpath(p, ROOT), src))
    return out


def test_every_reader_keeps_the_layout():
    """``fr_axes`` stays 7 numbers per axis and ``fr_axis_faces`` 3 per face: no reader had to change its layout."""
    found = _readers()
    assert len(found) >= 29
    for path, src in found:
        for m in re.finditer(r"reshape\(-1,\s*(\d+)\)", src):
            line = src[:m.start()].count("\n")
            text = src.splitlines()[line]
            if "fr_axes" in text or "axes" in text.split("reshape")[0][-40:]:
                assert m.group(1) in ("7", "3", "4"), (path, text)


# ---- in Blender: the mesh, the hover, the gear window, a joint --------------------------------------------------

bpy = None


@pytest.fixture(scope="module")
def scene(tmp_path_factory):
    global bpy
    bpy = pytest.importorskip("bpy")
    import addon_utils

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path_factory.mktemp("rfb"))
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="normal") == {"FINISHED"}
    bpy.context.view_layer.update()
    yield sc
    fresing_render.unregister()


def _part(sc, name):
    from fresing_render.blender import build
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


def _faces_of(ob, radius_mm):
    """(first polygon, axis index) of the round faces of ``ob`` whose own radius is ``radius_mm``."""
    me = ob.data
    af = list(me["fr_axis_faces"])
    own = axis_radii.of_mesh(me)
    return [(af[k], af[k + 2]) for k in range(0, len(af), 3) if abs(own[k // 3] * 1000 - radius_mm) < 0.01]


@pytest.mark.parametrize("name", sorted(MT.EXPECT))
def test_the_click_names_each_face_by_its_own_size(scene, name):
    from mathutils import Vector

    from fresing_render.blender import joints
    ob = _part(scene, name)
    assert axis_radii.KEY in ob.data
    lines = set()
    for r in MT.EXPECT[name][2]:
        hits = _faces_of(ob, r)
        assert hits, (name, r)
        start, _idx = hits[0]
        poly = ob.data.polygons[start]
        hit = ob.matrix_world @ poly.center
        o, d, desc = joints.axis_from_hit(ob, start, hit, poly.normal)
        assert desc == f"round face Ø{2 * r:.1f} mm", (name, r, desc)
        lines.add((tuple(round(v, 4) for v in (o - d * o.dot(d))), tuple(round(abs(v), 4) for v in d)))
    assert len(lines) == 1                                    # every face of the part: the same line, as before
    _ = Vector


def test_the_hover_says_hole_76_on_the_padeye(scene):
    from mathutils import Vector

    from fresing_render.blender import hover
    ob = _part(scene, "PADEYE")
    W = ob.matrix_world
    # into the bore from its axis, sideways (the bore's wall at x = 480 + 38 mm)
    origin = W @ Vector((0.480, 0.015, 0.200))
    h = hover.look(scene, bpy.context.evaluated_depsgraph_get(), origin, Vector((1.0, 0.0, 0.0)))
    assert h.kind == "hole" and h.diameter == pytest.approx(76.0, abs=0.05), h.text
    assert "Hole Ø76" in h.text
    # on the round end from outside: the R120 face
    origin = W @ Vector((0.480, 0.015, 0.200 + 0.2))
    h = hover.look(scene, bpy.context.evaluated_depsgraph_get(), origin, Vector((0.0, 0.0, -1.0)))
    assert h.kind == "shaft" and h.diameter == pytest.approx(240.0, abs=0.05), h.text


def test_the_gear_window_reads_the_bore(scene):
    from fresing_render.blender import gear_window
    ob = _part(scene, "PADEYE")
    gear_window._HOLES.clear()
    holes = gear_window._holes_of(ob)
    assert holes is not None and len(holes)
    assert sorted({round(float(r) * 1000, 2) for r in holes[:, 7]}) == [38.0]          # the bore, not the end
    dia = sorted({round(d, 1) for _o, _d, d in gear_window.hole_rays(ob)})
    assert 76.0 in dia and 240.0 in dia


def test_a_mesh_without_own_radii_reads_as_before(scene):
    from fresing_render.blender import joints
    ob = _part(scene, "LUG")
    me = ob.data.copy()
    del me[axis_radii.KEY]
    start, _ = _faces_of(ob, 20.2)[0]
    try:
        tmp = bpy.data.objects.new("lug old", me)
        scene.collection.objects.link(tmp)
        tmp.matrix_world = ob.matrix_world
        poly = me.polygons[start]
        _o, _d, desc = joints.axis_from_hit(tmp, start, tmp.matrix_world @ poly.center, poly.normal)
        assert desc == "round face Ø80.0 mm"                  # the line's radius, as an older project had it
    finally:
        bpy.data.objects.remove(tmp)
        bpy.data.meshes.remove(me)


def test_a_joint_on_the_bore_turns_about_the_same_line(scene):
    from mathutils import Vector

    from fresing_render.blender import joints
    ob = _part(scene, "PADEYE")
    start, _ = _faces_of(ob, 38.0)[0]
    poly = ob.data.polygons[start]
    o, d, _desc = joints.axis_from_hit(ob, start, ob.matrix_world @ poly.center, poly.normal)
    bore_pts = [ob.matrix_world @ ob.data.vertices[v].co for v in poly.vertices]
    j = joints.create(scene, "ROTATE", [ob], o, d, name="Padeye turn")
    joints.set_value(j, np.radians(90.0))
    bpy.context.view_layer.update()
    after = [ob.matrix_world @ ob.data.vertices[v].co for v in poly.vertices]
    for p0, p1 in zip(bore_pts, after):
        r0 = (p0 - o) - d * (p0 - o).dot(d)
        r1 = (p1 - o) - d * (p1 - o).dot(d)
        assert r1.length == pytest.approx(r0.length, abs=1e-5)       # the bore stays on its line
        assert abs(r0.length - 0.038) < 1e-3
    assert (after[0] - bore_pts[0]).length > 1e-3                   # and it did turn
    _ = Vector
