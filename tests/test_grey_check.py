"""Task 0855c: the grey CAD colours check the owner runs on their own model (``tools/grey_check.py``). Its text file must
hold numbers and fixed words only – tried with a model whose names nobody else has."""
import os
import re
import sys
import zipfile

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import grey_check as G  # noqa: E402

PACK = os.path.join(ROOT, "tasks", "0855")
FILE_NAME, FOLDER = "Qzvolkmar geheimteil.step", "Vrbnik kunden ordner"
PARTS = ("Zyxquorp Grundplatte", "Flumbert Klotz", "Snorvath Rohr", "Wibbelgurke Welle", "Krazzel Traeger")
NAMES = PARTS + ("Mopsfidel Anlage", "Quastenflunker Legierung 6061", "Ploinkstahl S355")
SECRET_WORDS = {w.upper() for n in NAMES + (FILE_NAME, FOLDER) for w in re.findall(r"[A-Za-z]{5,}", n)}


def test_shape_kinds():
    def box(x, y, z):
        p = [(i * x, j * y, k * z) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
        q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        return p, [t for a, b, c, d in q for t in ((a, b, c), (a, c, d))]
    assert G.shape_kind(*box(400, 300, 5)) == "plate"
    assert G.shape_kind(*box(100, 80, 60)) == "block"
    assert G.shape_kind(*box(40, 40, 800)) == "profile"


def test_the_idea_only_where_the_study_had_it():
    group = "Plates, blocks & brackets #999999"
    assert G.look_with_m((190, 194, 199), group, "paint_satin") == "aluminium_machined"
    assert G.look_with_m((140, 145, 150), "Colour #8C9196", "paint_satin") == "steel_machined"
    assert G.look_with_m((60, 60, 60), group, "paint_satin") == ""
    assert G.look_with_m((230, 230, 230), group, "paint_satin") == ""
    assert G.look_with_m((160, 160, 190), group, "paint_satin") == ""
    assert G.look_with_m((160, 160, 160), group, "steel_ground") == ""
    assert G.look_with_m((160, 160, 160), "Guards & covers", "paint_satin") == ""


def _made_up_step(path):
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
    from OCP.gp import gp_Trsf, gp_Vec
    from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
    from OCP.STEPCAFControl import STEPCAFControl_Writer
    from OCP.STEPControl import STEPControl_StepModelType
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDocStd import TDocStd_Document
    from OCP.TopLoc import TopLoc_Location
    from OCP.XCAFApp import XCAFApp_Application
    from OCP.XCAFDoc import XCAFDoc_ColorType, XCAFDoc_DocumentTool

    app = XCAFApp_Application.GetApplication_s()
    doc = TDocStd_Document(TCollection_ExtendedString("XmlXCAF"))
    app.InitDocument(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    tube = BRepAlgoAPI_Cut(BRepPrimAPI_MakeCylinder(30.0, 400.0).Shape(),
                           BRepPrimAPI_MakeCylinder(25.0, 400.0).Shape()).Shape()
    shapes = (BRepPrimAPI_MakeBox(400.0, 300.0, 8.0).Shape(), BRepPrimAPI_MakeBox(90.0, 80.0, 70.0).Shape(), tube,
              BRepPrimAPI_MakeCylinder(20.0, 150.0).Shape(), BRepPrimAPI_MakeBox(40.0, 60.0, 900.0).Shape())
    root = st.NewShape()
    TDataStd_Name.Set_s(root, TCollection_ExtendedString("Mopsfidel Anlage"))
    for i, (shape, text) in enumerate(zip(shapes, PARTS)):
        lab = st.AddShape(shape, False)
        TDataStd_Name.Set_s(lab, TCollection_ExtendedString(text))
        ct.SetColor(lab, Quantity_Color(0.62, 0.63, 0.65, Quantity_TOC_sRGB), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
        move = gp_Trsf()
        move.SetTranslation(gp_Vec(500.0 * i, 0.0, 0.0))
        st.AddComponent(root, lab, TopLoc_Location(move))
    st.UpdateAssemblies()
    writer = STEPCAFControl_Writer()
    writer.SetColorMode(True)
    writer.SetNameMode(True)
    writer.Transfer(doc, STEPControl_StepModelType.STEPControl_AsIs)
    writer.Write(path)


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    bpy = pytest.importorskip("bpy")
    pytest.importorskip("OCP")
    import addon_utils

    import fresing_render
    from fresing_render.blender import build, ops_import

    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    tmp = tmp_path_factory.mktemp("grey")
    folder = tmp / FOLDER
    folder.mkdir()
    ops_import.use_cache_root(str(tmp / "cache"))
    step, out = str(folder / FILE_NAME), str(tmp / "numbers.txt")
    _made_up_step(step)
    G.run(step, out)
    assert not os.path.isdir(tmp / "cache") or not os.listdir(tmp / "cache")      # the import left nothing behind
    from_step = open(out, encoding="utf-8").read()
    # the same as a saved project, with names a user would give: a CAD material, a group, a look of their own
    sc = bpy.context.scene
    parts = sorted(build.iter_parts(sc), key=lambda o: o.get(build.PROP_NAME))
    parts[0][build.PROP_CAD_MATERIAL] = "Quastenflunker Legierung 6061"
    parts[1][build.PROP_CAD_MATERIAL] = "Ploinkstahl S355"
    group = sc.fresing.groups.add()
    group.name, group.material = "Zyxquorp Gruppe", "paint_satin"
    parts[2][build.PROP_GROUP] = group.name
    blend = str(folder / "Zyxquorp Projekt.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    G.run(blend, out)
    from_blend = open(out, encoding="utf-8").read()
    yield from_step, from_blend
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def test_no_name_stands_in_the_file(made):
    for text in made:
        upper = text.upper()
        assert not [w for w in SECRET_WORDS | {"PROJEKT", "GRUPPE"} if re.search(r"\b" + w + r"\b", upper)]
        assert ".STEP" not in upper and ".BLEND" not in upper and "\\" not in text


def test_every_row_is_numbers_and_fixed_words(made):
    from fresing_render.core import materials_lib
    looks = set(materials_lib.MATERIALS) | {"own look"}
    for text in made:
        rows = [r.split(" | ") for r in text.splitlines() if r.startswith("#") and " | " in r]
        assert rows and sum(int(r[6]) for r in rows) == 5
        for colour, how, kind, cls, look, new, n, unique in rows:
            assert re.fullmatch(r"#[0-9A-F]{6}", colour) and how in {w for _, w in G.BANDS}
            assert kind in G.KINDS and cls in G.CLASSES and look in looks and new in looks | {"no change"}
            assert n.isdigit() and unique.isdigit()
    kinds = {r.split(" | ")[2] for r in made[0].splitlines() if r.startswith("#") and " | " in r}
    assert {"plate", "block", "tube", "turned", "profile"} <= kinds
    assert " | aluminium | " in made[1] and " | steel | " in made[1]


def test_the_zip_holds_these_files():
    with zipfile.ZipFile(os.path.join(PACK, "GreyCheck.zip")) as z:
        assert sorted(z.namelist()) == ["Grey check.bat", "grey_check.ps1", "grey_check.py"]
        for name in z.namelist():
            src = os.path.join(ROOT, "tools", name) if name.endswith(".py") else os.path.join(PACK, "grey", name)
            with open(src, "rb") as f:
                here = f.read().replace(b"\r\n", b"\n")
            data = z.read(name)
            assert data.replace(b"\r\n", b"\n") == here, f"{name}: run tasks/0855/grey/make_zip.py"
            if not name.endswith(".py"):
                data.decode("ascii")
                assert b"\r\n" in data and b"\n" not in data.replace(b"\r\n", b"")
