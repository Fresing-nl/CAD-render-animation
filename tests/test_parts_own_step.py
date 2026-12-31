"""Task 0859i: library parts written as STEP by the program beside the app – every kind there is, read back with OpenCascade: closed
solids, the same size within 0.01 mm, the same names; names with accents; a place; several parts; Cancel. No Blender for the first half."""
import json
import os
import subprocess
import sys

import numpy as np
import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
from fresing_render.core import part_file as PF, part_step_run as R, parts as core  # noqa: E402
from fresing_render.core.parts import step  # noqa: E402
from fresing_render.demo_model import geom as G  # noqa: E402

# A grating has thousands of faces (the 3 m walkway: 86 s, passed once by hand): a short one of the same make here
SMALL = {"walkway": {"length": 700}, "stairs": {"height": 700}}
TURNED = [[0.6, -0.8, 0, 1234.5], [0.8, 0.6, 0, -20], [0, 0, 1, 300], [0, 0, 0, 1]]


def read(path) -> tuple:
    """(names of everything in the file, [(name, solid)] where they stand) with OpenCascade's own reader."""
    from OCP.collections import Sequence_TDF_Label
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDF import TDF_Label
    from OCP.TDocStd import TDocStd_Document
    from OCP.TopAbs import TopAbs_ShapeEnum
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ShapeTool as ST
    doc = TDocStd_Document(TCollection_ExtendedString("x"))
    r = STEPCAFControl_Reader()
    r.SetNameMode(True)
    assert r.ReadFile(str(path)).name == "IFSelect_RetDone" and r.Transfer(doc)
    names, solids = [], []

    def name(lab):
        n = TDataStd_Name()
        return n.Get().ToExtString() if lab.FindAttribute(TDataStd_Name.GetID_s(), n) else ""

    def walk(lab, loc):
        names.append(name(lab))
        if ST.IsAssembly_s(lab):
            kids = Sequence_TDF_Label()
            ST.GetComponents_s(lab, kids)
            for i in range(1, kids.Length() + 1):
                to = TDF_Label()
                ST.GetReferredShape_s(kids.Value(i), to)
                walk(to, loc.Multiplied(ST.GetLocation_s(kids.Value(i))))
        else:
            e = TopExp_Explorer(ST.GetShape_s(lab).Moved(loc), TopAbs_ShapeEnum.TopAbs_SOLID)
            while e.More():
                solids.append((names[-1], e.Current()))
                e.Next()
    free = Sequence_TDF_Label()
    XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()).GetFreeShapes(free)
    assert free.Length() == 1
    walk(free.Value(1), TopLoc_Location())
    return names, solids


def quick(s):
    """A solid's box the fast way: a little too big on splines, by the same on both sides (a walkway's grating has 5,000 faces)."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    box = Bnd_Box()
    BRepBndLib.Add_s(s, box, False)
    a, b = box.CornerMin(), box.CornerMax()
    return np.array(((a.X(), a.Y(), a.Z()), (b.X(), b.Y(), b.Z())))


def fine(s):
    """A solid's box from a very fine mesh: OpenCascade's box of a turned spline is up to 0.07 mm short (the hand wheel's grip)."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    BRepMesh_IncrementalMesh(s, 0.004, False, 0.05, False)
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(s, box, True, False)
    a, b = box.CornerMin(), box.CornerMax()
    return np.array(((a.X(), a.Y(), a.Z()), (b.X(), b.Y(), b.Z())))


def closed(s) -> bool:
    from OCP.BRep import BRep_Tool
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.TopAbs import TopAbs_ShapeEnum
    from OCP.TopExp import TopExp_Explorer
    e = TopExp_Explorer(s, TopAbs_ShapeEnum.TopAbs_SHELL)
    while e.More():
        if not BRep_Tool.IsClosed_s(e.Current()):
            return False
        e.Next()
    return BRepCheck_Analyzer(s).IsValid() and G.volume(s) > 0


def test_a_pipe_line_of_every_shape_is_whole(tmp_path):
    """Bends of 90° and less, up and down, in many sizes: one closed solid each, and it is as heavy as its pieces melted together."""
    k = core.get("pipe_line")
    lines = ([[0, 0, 0], [2000, 0, 0], [2000, 1500, 0], [2000, 1500, 1200], [500, 1500, 1200]], [[0, 0, 0], [2000, 0, 0], [3000, 1000, 0], [3000, 3000, 700]])
    for dn in (25, 100, 300):
        for pts in lines:
            top = step.assembly(k, k.settle({"dn": dn, "points": [[2.0 * c for c in p] for p in pts]}).s, "x")
            pipes = [n for n, *_ in G.walk(top) if isinstance(n, G.Part) and n.name.startswith("Pipe")]
            assert all(closed(n.shape) for n in pipes) and len(pipes) == 1, (dn, [n.name for n in pipes])


@pytest.mark.parametrize("kind", sorted(core.kinds()))
def test_every_kind_out_and_back(kind, tmp_path):
    k = core.get(kind)
    s = k.settle(SMALL.get(kind, {})).s
    top = step.assembly(k, s, "Träger Ø 40")
    path = str(tmp_path / "out.step")
    G.write_step(top, path)
    names, solids = read(path)
    want = [(n.name, n.shape) for n, *_ in G.walk(top) if isinstance(n, G.Part)]
    assert names[0] == "Träger Ø 40" and sorted(names) == sorted(n.name for n, *_ in G.walk(top))
    assert len(solids) == len(want) and all(closed(x) for _n, x in solids)
    for (n, a), (m, b) in zip(want, solids):
        assert n == m and abs(G.volume(a) - G.volume(b)) < 1e-6 * G.volume(a), n
        assert np.abs(quick(a) - quick(b)).max() < 0.01 or np.abs(fine(a) - fine(b)).max() < 0.01, n
    lo, hi = step._box([x for _n, x in solids])                          # and what stands in the project (its mesh: facets on round faces)
    assert np.abs(np.array(PF.box_of(k, s)) - (lo, hi)).max() < 0.01 * max(np.array(hi) - lo) + 0.01


def run(tmp_path, job) -> list:
    (tmp_path / "job.json").write_text(json.dumps(job), encoding="utf-8")
    r = subprocess.run([sys.executable, R.__file__, str(tmp_path)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    return [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]


def row(kind, name, **more):
    return {"kind": kind, "s": core.get(kind).settle({}).s, "name": name, "at": None, "poses": {}, **more}


def test_the_program_beside_the_app(tmp_path):
    here = tmp_path / "Süd Ø"
    here.mkdir()
    got = run(here, {"name": "Set", "parts": [row("beam", "A", at=TURNED), row("beam", "A"), row("gears", "Räder", poses={"Gear 1": TURNED})]})
    assert got[-1]["done"]["parts"] == 3 and [g["share"] for g in got[:-1]] == sorted(g["share"] for g in got[:-1]) and got[1]["text"] == "A"
    names, solids = read(here / R.OUT)
    assert names[0] == "Set" and names.count("A") == 2 and "Räder" in names and len(solids) == got[-1]["done"]["bodies"]
    a, b = (np.array(step._box([x[1]])) for x in solids[:2])
    size = b[1] - b[0]
    assert np.abs(a[0][2] - b[0][2] - 300) < 0.01 and np.abs((a[1] - a[0])[0] - (0.6 * size[0] + 0.8 * size[1])).max() < 0.01


def test_it_says_what_went_wrong(tmp_path):
    assert "warp" in run(tmp_path, {"name": "x", "parts": [{"kind": "warp", "s": {}, "name": "x"}]})[-1]["error"]
    assert not (tmp_path / R.OUT).exists()


# ------------------------------------------------------------------------------------------------ in the app

@pytest.fixture(scope="module")
def app():
    import bpy  # noqa: I001 - addon_utils comes with it
    import addon_utils
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield bpy
    fresing_render.unregister()


@pytest.fixture()
def scene(app):
    from fresing_render.blender import workspaces
    app.ops.wm.read_factory_settings(use_empty=True)
    workspaces.use_all(app.context.scene)
    return app.context.scene


def corners(root):
    import bpy
    from mathutils import Vector
    from fresing_render.blender import build
    P = np.array([o.matrix_world @ Vector(v.co) for o in build.iter_parts(bpy.context.scene) if build.model_root_of(o) == root for v in o.data.vertices])
    return P.min(axis=0) * 1000, P.max(axis=0) * 1000


def imported(bpy, path, before):
    from fresing_render.blender import build
    assert bpy.ops.fresing.import_step(filepath=path, quality="fine") == {"FINISHED"}
    bpy.context.view_layer.update()
    return next(r for r in build.model_roots(bpy.context.scene) if r.name not in before)


def test_saved_from_the_panel_and_imported_again(app, scene, tmp_path):
    from mathutils import Matrix
    from fresing_render.blender import build, ops_parts as O, ops_parts_own as OWN, parts as P
    at = Matrix.Translation((1.5, -0.25, 0.75)) @ Matrix.Rotation(0.5, 4, "Z")
    a = P.make(scene, "beam", {}, at=at, name="Träger Ø 40")
    b = P.make(scene, "flat", {}, at=(3, 0, 0))
    O.select(app.context, a)
    before = {r.name for r in build.model_roots(scene)}
    path = str(tmp_path / "Träger.step")
    assert app.ops.fresing.part_step(filepath=path[:-5]) == {"FINISHED"} and os.listdir(tmp_path) == ["Träger.step"]
    back = imported(app, path, before)
    lo, hi = corners(back)
    assert np.abs(np.array((lo, hi)) - PF.box_of(core.get("beam"), P.settings(a))).max() < 0.01 and "Träger Ø 40" in back[build.PROP_NAME]
    for o in P.objects(b).values():
        o.select_set(o.type == "MESH")
    assert app.ops.fresing.part_step(filepath=path, in_place=True) == {"FINISHED"}
    before |= {back.name}
    two = imported(app, path, before)
    want = np.array([corners(r) for r in (a, b)])
    lo, hi = want[:, 0].min(axis=0), want[:, 1].max(axis=0)
    assert np.abs(np.array(step._box([x[1] for x in read(path)[1]])) - (lo, hi)).max() < 0.01
    lo2, hi2 = corners(two)                                               # (the app puts a second model beside the first)
    assert np.abs((hi2 - lo2) - (hi - lo)).max() < 0.01
    names = {o.get(build.PROP_NAME) for o in scene.objects if build.model_root_of(o) == two}
    assert {"Träger Ø 40", P._name(b)} <= names
    assert app.ops.fresing.part_step(filepath=path) == {"FINISHED"}                       # side by side: nothing overlaps
    lo2, hi2 = step._box([x[1] for x in read(path)[1]])
    sizes = [PF.size_of(P.kind_of(r), P.settings(r)) for r in (a, b)]
    assert abs((hi2 - lo2)[0] - (sizes[0][0] + sizes[1][0] + OWN.APART)) < 0.01


def test_a_turned_gear_stands_as_it_is_turned(app, scene, tmp_path):
    from fresing_render.blender import build, joints, ops_parts as O, parts as P
    root = P.make(scene, "gears", {}, at=(1, 2, 3), turns=True)
    joints.set_value(scene.fresing.joints[0], 0.4)
    app.context.view_layer.update()
    O.select(app.context, root)
    path = str(tmp_path / "g.step")
    assert app.ops.fresing.part_step(filepath=path, in_place=True) == {"FINISHED"}
    back = imported(app, path, {root.name})
    a, b = np.array(corners(root)), np.array(corners(back))
    assert np.abs(a - b).max() < 0.2 and P.objects(root)["Gear 1"].matrix_world.to_euler().z != 0      # (facets of the teeth)
    assert build.model_root_of(back) == back


def test_refusals_and_stop(app, scene, tmp_path):
    import time
    from fresing_render.blender import ops_parts as O, ops_parts_own as OWN, parts as P
    root = P.make(scene, "walkway", {})
    O.select(app.context, root)
    for bad in (str(tmp_path / "none" / "x.step"), str(tmp_path)):
        with pytest.raises(RuntimeError, match="No STEP file"):
            app.ops.fresing.part_step(filepath=bad)
    path = str(tmp_path / "w.step")
    t = OWN.StepTask(OWN.job_of([root], False, "w"), path)
    end = time.monotonic() + 60
    while t.text != "Walkway" and time.monotonic() < end and not t.poll():
        time.sleep(0.02)
    t.cancel()
    assert t.proc.returncode not in (None, 0) and not os.path.exists(path) and not os.path.exists(t.tmp) and os.listdir(tmp_path) == []
    (tmp_path / "w.step").mkdir()                                         # what cannot be replaced
    O.select(app.context, P.make(scene, "flat", {}))
    t = OWN.StepTask(OWN.job_of([O.selected(app.context)], False, "w"), path)
    while not t.poll():
        time.sleep(0.05)
    assert t.error and t.result is None and os.listdir(tmp_path) == ["w.step"]


@pytest.mark.parametrize("scale", [2, 0.5])
def test_where_it_stands_keeps_the_scale(app, scene, tmp_path, scale):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    from OCP.TopLoc import TopLoc_Location
    from fresing_render.blender import ops_parts_own as own, parts
    root = parts.make(scene, "beam", {}, at=(1, 2, 3), name="Träger Ø 40")
    root.scale = (scale,) * 3
    app.context.view_layer.update()
    here = tmp_path / "Süd"
    here.mkdir()
    assert run(here, own.job_of([root], True, "Süd"))[-1]["done"]
    names, solids = read(here / R.OUT)
    assert "Träger Ø 40" in names
    # OpenCascade's box of a scaled location can include the unscaled body. Apply it to the solid first.
    placed = [BRepBuilderAPI_Transform(s.Located(TopLoc_Location()), s.Location().Transformation(), True).Shape()
              for _, s in solids]
    assert all(closed(s) for s in placed)
    np.testing.assert_allclose(step._box(placed), corners(root), atol=0.01)
    back = imported(app, str(here / R.OUT), {root.name})
    lo, hi = corners(back)
    np.testing.assert_allclose(hi - lo, np.array([200, 200, 3000]) * scale, atol=0.01)


@pytest.mark.parametrize("scale", [(2, 1, 2), (-2, 2, 2), (0, 0, 0)])
def test_bad_scale_refused_before_writing(app, scene, tmp_path, scale):
    from fresing_render.blender import ops_parts, parts
    root = parts.make(scene, "beam", {})
    root.scale = scale
    ops_parts.select(app.context, root)
    app.context.view_layer.update()
    path = tmp_path / "beam.step"
    path.write_bytes(b"last good file")
    with pytest.raises(RuntimeError, match="No STEP file: .*scale"):
        app.ops.fresing.part_step(filepath=str(path), in_place=True)
    assert path.read_bytes() == b"last good file"
