"""Import settings (task 0340), tested from the brief by a tester who did not write the code: painted parts come in
painted in their CAD colour, bare parts as their material, partly painted parts with exactly those faces painted; the
window's colour rows say the same as the import; the choices are stored on the model and come back at Import again and
at Update to new revision; old models stay as they were.

Every STEP file here is made up at test time with OpenCascade, the way Inventor writes it: every part carries its
material, the solid carries the material's own colour (S355J2: #DFE0DB) unless it is painted as a whole, paint on
single faces is a colour on those faces, and a colour set in the assembly sits on the occurrence. Names, shapes and
colours are invented."""

import json
import os
import time
import types

import pytest

bpy = pytest.importorskip("bpy")
pytest.importorskip("OCP")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, faces, import_settings as IS, logic  # noqa: E402
from fresing_render.core import colour_words, import_options as IO  # noqa: E402
from fresing_render.importer import scan_job, step_meta  # noqa: E402

HERE = os.path.dirname(__file__)
DATA = os.path.join(HERE, "data")

STEEL = "#DFE0DB"            # Inventor 2027's S355J2 (bare steel's own colour)
ORANGE = "#DD7100"           # RAL 2000 as Inventor writes it
ORANGE2 = "#DE7100"          # one level away – another colour of the same file
BLUE = "#2E5B8A"
RED = "#C1121C"
BLACK = "#1A1A1A"
GREEN = "#4C6B3F"
WHITE = "#F5F5F5"            # a plain white paint
MOSS = "#2D5546"             # a green only a cast-iron part carries
INOX = "#CBCBCB"             # Autodesk's stainless
ALU = "#F5F5F6"              # Autodesk's aluminium
NOISY = (0.1, 0.2, 0.7)      # OpenCascade writes 9.99999999E-02 …: a value that lies on a half level


# ---------------------------------------------------------------------------------------------------------------------
# invented STEP files
# ---------------------------------------------------------------------------------------------------------------------

def _shapes():
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt

    def block():
        return BRepPrimAPI_MakeBox(gp_Pnt(0.0, 0.0, 0.0), 100.0, 60.0, 20.0).Shape()

    def bored():
        body = BRepPrimAPI_MakeBox(gp_Pnt(-40.0, -30.0, 0.0), 80.0, 60.0, 20.0).Shape()
        bore = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0.0, 0.0, -1.0), gp_Dir(0, 0, 1)), 10.0, 30.0).Shape()
        return BRepAlgoAPI_Cut(body, bore).Shape()

    return block, bored


def is_plane(face) -> bool:
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_SurfaceType
    return BRepAdaptor_Surface(face, True).GetType() == GeomAbs_SurfaceType.GeomAbs_Plane


class Model:
    """A small XCAF assembly written as STEP the way Inventor exports one (colours on solids, faces, occurrences)."""

    def __init__(self, name):
        from OCP.TCollection import TCollection_ExtendedString
        from OCP.TDataStd import TDataStd_Name
        from OCP.TDocStd import TDocStd_Document
        from OCP.XCAFApp import XCAFApp_Application
        from OCP.XCAFDoc import XCAFDoc_DocumentTool
        app = XCAFApp_Application.GetApplication_s()
        self.doc = TDocStd_Document(TCollection_ExtendedString("XmlXCAF"))
        app.InitDocument(self.doc)
        self.st = XCAFDoc_DocumentTool.ShapeTool_s(self.doc.Main())
        self.ct = XCAFDoc_DocumentTool.ColorTool_s(self.doc.Main())
        self.mt = XCAFDoc_DocumentTool.MaterialTool_s(self.doc.Main())
        self.root = self.st.NewShape()
        TDataStd_Name.Set_s(self.root, TCollection_ExtendedString(name))
        self.n = 0

    @staticmethod
    def colour(c):
        from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
        rgb = c if isinstance(c, tuple) else tuple(int(c[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
        return Quantity_Color(*rgb, Quantity_TOC_sRGB)

    def _set(self, label, c):
        from OCP.XCAFDoc import XCAFDoc_ColorType
        self.ct.SetColor(label, self.colour(c), XCAFDoc_ColorType.XCAFDoc_ColorSurf)

    def part(self, name, colour=None, material=None, faces=None, shape=None):
        """A part: ``colour`` on its solid, ``material`` as Inventor's material property, ``faces(face)`` -> a colour
        for single faces (None: the face keeps the solid's colour)."""
        from OCP.TCollection import TCollection_ExtendedString, TCollection_HAsciiString as H
        from OCP.TDataStd import TDataStd_Name
        from OCP.TopAbs import TopAbs_FACE
        from OCP.TopExp import TopExp_Explorer
        from OCP.TopoDS import TopoDS
        block, bored = _shapes()
        shape = (bored() if shape == "bored" else block()) if not hasattr(shape, "IsNull") else shape
        lab = self.st.AddShape(shape, False)
        TDataStd_Name.Set_s(lab, TCollection_ExtendedString(name))
        if colour:
            self._set(lab, colour)
        if material:
            self.mt.SetMaterial(lab, H(material), H(""), 7850.0, H("density"), H("POSITIVE_RATIO_MEASURE"))
        if faces:
            to_face = getattr(TopoDS, "Face_s", None) or TopoDS.Face
            exp = TopExp_Explorer(shape, TopAbs_FACE)
            while exp.More():
                f = to_face(exp.Current())
                c = faces(f)
                if c:
                    self._set(self.st.AddSubShape(lab, f), c)
                exp.Next()
        return lab

    def sub(self, name):
        from OCP.TCollection import TCollection_ExtendedString
        from OCP.TDataStd import TDataStd_Name
        lab = self.st.NewShape()
        TDataStd_Name.Set_s(lab, TCollection_ExtendedString(name))
        return lab

    def place(self, label, parent=None, colour=None):
        """Place ``label`` in ``parent`` (the root); ``colour`` is set on this occurrence (painted in the assembly)."""
        from OCP.gp import gp_Trsf, gp_Vec
        from OCP.TopLoc import TopLoc_Location
        t = gp_Trsf()
        t.SetTranslation(gp_Vec(150.0 * (self.n % 6), 120.0 * (self.n // 6), 0.0))
        self.n += 1
        comp = self.st.AddComponent(self.root if parent is None else parent, label, TopLoc_Location(t))
        if colour:
            self._set(comp, colour)
        return comp

    def write(self, path, schema="AP214IS"):
        from OCP.IFSelect import IFSelect_RetDone
        from OCP.Interface import Interface_Static
        from OCP.STEPCAFControl import STEPCAFControl_Writer
        from OCP.STEPControl import STEPControl_StepModelType
        self.st.UpdateAssemblies()
        os.makedirs(os.path.dirname(str(path)), exist_ok=True)
        old = Interface_Static.CVal_s("write.step.schema")
        Interface_Static.SetCVal_s("write.step.schema", schema)
        try:
            w = STEPCAFControl_Writer()
            w.SetColorMode(True)
            w.SetNameMode(True)
            w.SetMaterialMode(True)
            w.Transfer(self.doc, STEPControl_StepModelType.STEPControl_AsIs)
            assert w.Write(str(path)) == IFSelect_RetDone
        finally:
            Interface_Static.SetCVal_s("write.step.schema", old)
        return str(path)


def make_near(path):
    """Two parts painted as a whole in near-identical oranges (one level apart) and a bare part."""
    m = Model("TEST.NEAR")
    m.place(m.part("PART A", ORANGE, "S355J2"))
    m.place(m.part("PART B", ORANGE2, "S355J2"))
    m.place(m.part("BODY", STEEL, "S355J2"))
    return m.write(path)


def make_copies(path):
    """One bare part placed four times: two copies painted in the assembly (blue, red), plus a part painted orange."""
    m = Model("TEST.COPIES")
    lab = m.part("SIDE MEMBER", STEEL, "S355J2")
    m.place(lab)
    m.place(lab, colour=BLUE)
    m.place(lab, colour=RED)
    m.place(lab)
    m.place(m.part("PART A", ORANGE, "S355J2"))
    return m.write(path)


def make_sub(path):
    """A sub-assembly (a bare strut and an orange brace) placed twice; the second copy is painted blue in the
    assembly, as a whole."""
    m = Model("TEST.SUB")
    s = m.sub("FRAME")
    m.place(m.part("STRUT", STEEL, "S355J2"), parent=s)
    m.place(m.part("BRACE", ORANGE, "S355J2"), parent=s)
    m.place(s)
    m.place(s, colour=BLUE)
    return m.write(path)


def make_sub_uncoloured(path):
    """The same, its parts without a colour of their own (only the blue copy is coloured)."""
    m = Model("TEST.SUBNC")
    s = m.sub("FRAME")
    m.place(m.part("STRUT", None, "S355J2"), parent=s)
    m.place(m.part("BRACE", None, "S355J2"), parent=s)
    m.place(s)
    m.place(s, colour=BLUE)
    return m.write(path)


def make_ap203(path):
    """AP203: a supplier's part with a colour only, a painted and a bare part."""
    m = Model("TEST.AP203")
    m.place(m.part("VENDOR CYLINDER", "#3A6EA5"))
    m.place(m.part("PART A", ORANGE, "S355J2"))
    m.place(m.part("BODY", STEEL, "S355J2"))
    return m.write(path, schema="AP203")


def make_faces(path):
    """Painted faces: partly painted, every face painted, partly painted without a body colour, and a part with no
    material with one face of another colour."""
    m = Model("TEST.FACES")
    m.place(m.part("SIDE MEMBER", STEEL, "S355J2", faces=lambda f: ORANGE if is_plane(f) else None, shape="bored"))
    m.place(m.part("DECK", STEEL, "S355J2", faces=lambda f: ORANGE, shape="bored"))
    m.place(m.part("LINER", None, "S355J2", faces=lambda f: ORANGE if is_plane(f) else None, shape="bored"))
    m.place(m.part("TRUSS", BLACK, None, faces=lambda f: None if is_plane(f) else RED, shape="bored"))
    return m.write(path)


def make_nocolour(path):
    m = Model("TEST.NOCOLOUR")
    m.place(m.part("BODY", None, "S355J2"))
    m.place(m.part("SHELL", None, None))
    return m.write(path)


def make_own(path):
    """Only the materials' own colours: everything is bare."""
    m = Model("TEST.OWN")
    m.place(m.part("STRUT", STEEL, "S355J2"))
    m.place(m.part("BRACE", INOX, "Stainless Steel"))
    m.place(m.part("TIE", ALU, "Aluminum 6061"))
    return m.write(path)


def make_edge(path):
    """Painted parts whose names say what kind of part they are, a material word in a name, a steel part painted
    white."""
    m = Model("TEST.EDGE")
    m.place(m.part("GUSSET", ORANGE, "S355J2"))
    m.place(m.part("PADEYE", ORANGE, "S355J2"))
    lab = m.part("CARRIAGE", STEEL, "S355J2")
    m.place(lab)
    m.place(lab, colour=BLUE)
    m.place(m.part("STEEL PLATE 12", STEEL, "S355J2"))
    m.place(m.part("STEEL PLATE 10", ORANGE, "S355J2"))
    m.place(m.part("BRACE", WHITE, "S355J2"))
    m.place(m.part("PART A", ORANGE, "S355J2"))
    m.place(m.part("PEDESTAL", MOSS, "EN-GJL-250"))
    return m.write(path)


def make_rev(path, revision):
    """A model and its revision B: B drops the blue part and brings a green one."""
    m = Model("TEST.REV")
    m.place(m.part("PART A", ORANGE, "S355J2"))
    if revision == "A":
        m.place(m.part("PART B", BLUE, "S355J2"))
    m.place(m.part("BODY", STEEL, "S355J2"))
    m.place(m.part("TIE", NOISY, "S355J2"))
    if revision == "B":
        m.place(m.part("DECK", GREEN, "S355J2"))
        m.place(m.part("STRUT", STEEL, "S355J2"))
    return m.write(path)


@pytest.fixture(scope="module")
def files(tmp_path_factory):
    d = tmp_path_factory.mktemp("painted")
    return {
        "near": make_near(d / "near.step"),
        "copies": make_copies(d / "copies.step"),
        "sub": make_sub(d / "sub.step"),
        "sub_uncoloured": make_sub_uncoloured(d / "sub_uncoloured.step"),
        "ap203": make_ap203(d / "ap203.step"),
        "faces": make_faces(d / "faces.step"),
        "nocolour": make_nocolour(d / "nocolour.step"),
        "own": make_own(d / "own.step"),
        "edge": make_edge(d / "edge.step"),
        "odd": make_near(d / "Mäß ünd Farbe" / "Teil 1 – grün (Ø20).step"),
    }


# ---------------------------------------------------------------------------------------------------------------------
# Blender
# ---------------------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    IS.stop()
    IS.STATE.clear()
    IS.PENDING.clear()
    fresing_render.unregister()


def fresh():
    """An empty project. The window's state is forgotten too, so no test sees another test's window."""
    IS.stop()
    IS.STATE.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    IS.PENDING.clear()
    return bpy.context.scene


def import_file(path, choices=None):
    """A scripted import; ``choices`` are what the settings window hands over for this file."""
    sc = fresh()
    if choices is not None:
        IS.PENDING[os.path.abspath(path)] = choices
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    return sc


def roots(sc):
    return list(build.model_roots(sc))


def the_root(sc):
    (root,) = roots(sc)
    return root


def is_paint(material: str) -> bool:
    return material in IO.PAINT_LOOKS or material.startswith("paint")


def looks(sc) -> dict:
    """{part name: [what each placed copy shows]} – plain data: {"group", "material", "colour", "faces": [(group,
    material, colour)]}, the copies in the order of the file."""
    groups = sc.fresing.groups
    out: dict = {}
    for o in sorted(build.iter_parts(sc), key=lambda o: o.get(build.PROP_UID, "")):
        g = groups.get(o.get(build.PROP_GROUP) or "")
        fl = []
        for name in json.loads(o.get(faces.PROP_GROUPS) or "[]"):
            fg = groups.get(name)
            fl.append((name, fg.material if fg else "", (fg.color if fg else "").upper()))
        out.setdefault(o.get(build.PROP_NAME), []).append({
            "group": o.get(build.PROP_GROUP), "material": g.material if g else "",
            "colour": (g.color if g else "").upper(), "faces": fl, "uid": o.get(build.PROP_UID, "")})
    return out


def painted(look, colour) -> bool:
    return is_paint(look["material"]) and look["colour"] == colour


def bare(look) -> bool:
    return not is_paint(look["material"])


_DEFAULT_IMPORTS: dict = {}


def default_import(path) -> dict:
    """What a scripted import (the defaults: Keep CAD paint) gives, imported once per file: looks, the import's own
    colour rows, the stored settings and the number of placed parts."""
    if path not in _DEFAULT_IMPORTS:
        sc = import_file(path)
        root = the_root(sc)
        st = IS.settings(root)
        _DEFAULT_IMPORTS[path] = {
            "looks": looks(sc),
            "tree_rows": {r.hex: (r.default, r.parts, r.faces) for r in IS.rows_for_cache(root["fr_cache"])},
            "stored": None if st is None else {r.name: r.choice for r in st.rows},
            "placed": sum(1 for n in IS.tree_of(root["fr_cache"]).get("nodes") or [] if n.get("kind") == "part"),
        }
    return _DEFAULT_IMPORTS[path]


def window_op(path="", update_root="", again=""):
    """What the settings window's operator carries, for ``IS.start`` (the window's own work)."""
    return types.SimpleNamespace(filepath=path, update_root=update_root, again=again, finish="PAINT",
                                 paint_look=IO.DEFAULT_PAINT_LOOK, welds=True)


def window_rows():
    return list(bpy.context.window_manager.fresing_import_rows)


# ---------------------------------------------------------------------------------------------------------------------
# the rule (no files)
# ---------------------------------------------------------------------------------------------------------------------

def test_bare_steel_is_material_within_two_levels_and_paint_beyond():
    """Inventor writes bare S355J2 as #DFE0DB; another writer's rounding stays within 2 levels (brief: ±2/255)."""
    for colour in (STEEL, "#E1E2DD", "#DDDED9", "#DFE0DD"):
        assert IO.part_default("S355J2", "", "S355J2", colour) == IO.MATERIAL, colour
    for colour in ("#E2E0DB", "#DFE3DB", "#DFE0D8", ORANGE, BLUE):
        assert IO.part_default("S355J2", "", "S355J2", colour) == IO.PAINT, colour


def test_a_steel_part_painted_white_or_light_grey_is_paint():
    """The rule the owner agreed: a part is bare when its colour is ITS material's own colour (steel: #DFE0DB). A
    steel part painted a plain white or a light grey is painted – white is not steel's colour, even though it lies
    next to Autodesk's aluminium (#F5F5F6), and #CCCCCC next to Autodesk's stainless (#CBCBCB)."""
    bare_ones = [c for c in ("#F4F4F4", WHITE, "#F6F6F6", "#F7F7F7", "#CCCCCC", "#CACACA")
                 if IO.part_default("S355J2", "", "S355J2", c) != IO.PAINT]
    assert not bare_ones, f"painted steel taken for bare: {bare_ones}"


def test_a_white_marking_on_a_painted_steel_part_is_paint():
    """A face in another colour than its part is paint, unless it is the material's own colour (a bare bore)."""
    assert IO.face_default(STEEL, ORANGE) == IO.MATERIAL              # the bare bore of a painted part
    assert IO.face_default(BLUE, ORANGE) == IO.PAINT
    assert IO.face_default(WHITE, ORANGE, material="S355J2") == IO.PAINT   # a white stripe on an orange steel part
    # (worker: face_default takes the part's material since the review – without one, any metal's own colour counts)


def test_colour_only_parts_and_parts_without_a_colour():
    assert IO.part_default("", "", "", "#3A6EA5") == IO.PAINT         # AP203 / supplier files: colour only
    assert IO.part_default("S355J2", "", "S355J2", "") is None        # no colour: nothing to choose
    assert IO.part_default("", "", "", "") is None
    assert IO.face_default(ORANGE, ORANGE) is None                    # a face in its part's colour looks like the part
    assert IO.face_default(ORANGE2, ORANGE) is None                   # … also a level off


def test_named_appearances_decide_over_the_colour():
    """Fusion names its appearances: the name wins over the colour."""
    assert IO.part_default("Steel - Satin", "Steel - Satin", "Steel", "#A0A0A0") == IO.MATERIAL
    assert IO.part_default("Paint - Enamel Glossy (Red)", "Paint - Enamel Glossy (Red)", "Steel", STEEL) == IO.PAINT


def test_cad_material_only_wins_over_every_choice():
    assert IO.decide(IO.PAINT, IO.PAINT, IO.FINISH_MATERIAL) == IO.MATERIAL
    assert IO.decide("", IO.PAINT, IO.FINISH_MATERIAL) == IO.MATERIAL
    assert IO.decide(IO.PAINT, IO.MATERIAL) == IO.PAINT                # the user's choice wins over the default
    assert IO.decide("", IO.MATERIAL) == IO.MATERIAL
    assert IO.decide("nonsense", IO.MATERIAL) == IO.MATERIAL


def _rows(*hexes):
    return [IO.Row(h, parts=1, paint_votes=1) for h in hexes]


def test_stored_choices_for_colours_the_file_does_not_have_change_nothing():
    rows, new = IO.merge(_rows(ORANGE, STEEL), {"#123456": (IO.MATERIAL, "")})
    assert [r.choice for r in rows] == ["", ""]
    assert sorted(new) == sorted([ORANGE, STEEL])


def test_a_stored_choice_in_lower_case_is_found():
    rows, new = IO.merge(_rows(ORANGE), {ORANGE.lower(): (IO.MATERIAL, "")})
    assert rows[0].choice == IO.MATERIAL and new == []


def test_stored_choices_with_a_key_that_is_no_colour_do_not_stop_the_import():
    rows, new = IO.merge(_rows(ORANGE), {"orange": (IO.MATERIAL, ""), "": (IO.PAINT, "")})
    assert rows[0].choice == "" and new == [ORANGE]


def test_a_new_colour_one_level_from_a_stored_one_is_new_when_the_file_has_both():
    """Revision B brings #DE7100 next to the stored #DD7100: two colours of one file are two colours – the new one
    gets the default and is named in the update report (it is not the stored one written a level off)."""
    rows, new = IO.merge(_rows(ORANGE, ORANGE2), {ORANGE: (IO.MATERIAL, "")})
    assert {r.hex: r.choice for r in rows} == {ORANGE: IO.MATERIAL, ORANGE2: ""}
    assert new == [ORANGE2]


def test_colour_words_never_show_a_code():
    levels = (0, 26, 51, 102, 128, 153, 204, 230, 255)
    colours = [f"#{r:02X}{g:02X}{b:02X}" for r in levels for g in levels for b in levels]
    colours += [h for h, _m, _s in IO.OWN_COLOURS] + [ORANGE, ORANGE2, BLUE, RED, BLACK, GREEN, WHITE]
    for c in colours:
        w = colour_words.words(c)
        assert w and "#" not in w and c[1:] not in w.upper(), (c, w)
    for h, metal, source in IO.OWN_COLOURS:
        row = IO.Row(h, own=source, metal=metal)
        assert row.words and "#" not in row.words, row.words


def test_every_control_of_the_window_has_a_tooltip():
    for op in ("import_settings", "import_row_look", "import_row_pick", "import_row_look_clear"):
        assert getattr(bpy.ops.fresing, op).get_rna_type().description.strip(), op
    rna = bpy.ops.fresing.import_settings.get_rna_type()
    for name in ("finish", "paint_look", "welds", "quality", "up_axis"):
        prop = rna.properties[name]
        assert prop.description.strip(), name
        for item in getattr(prop, "enum_items", ()):
            assert item.description.strip(), (name, item.identifier)
    fresh()
    row = bpy.context.window_manager.fresing_import_rows.add()
    for name in ("choice", "look"):
        assert row.bl_rna.properties[name].description.strip(), name
    for item in row.bl_rna.properties["choice"].enum_items:
        assert item.description.strip(), item.identifier
    bpy.context.window_manager.fresing_import_rows.clear()


def test_two_colours_of_one_file_read_differently_in_the_window(files):
    """The window names colours in words only (the code is in the tooltip): two rows must not read the same, or the
    user cannot tell which is which."""
    rows = IO.rows_from_scan(step_meta.scan(files["near"]))
    words = [r.words for r in rows]
    assert len(set(words)) == len(words), words


# ---------------------------------------------------------------------------------------------------------------------
# the window's rows (a scan of the file) say what the import does
# ---------------------------------------------------------------------------------------------------------------------

REPO_FILES = ["test_painted.step", "test_materials.step", "test_waycover_a.step", "test_faces_a.step",
              "test_weldment_cad_inventor.step", "test_crane_inv_a.step"]
MY_FILES = ["near", "copies", "sub", "sub_uncoloured", "ap203", "faces", "nocolour", "own", "edge", "odd"]


def _path(files, name):
    return files[name] if name in files else os.path.join(DATA, name)


@pytest.mark.parametrize("name", MY_FILES + REPO_FILES)
def test_scan_and_import_name_the_same_colours(files, name):
    """The window lists the colours a scan finds; the stored rows are the import's. A colour must have the same code
    in both, or a choice made in the window is filed under another colour."""
    path = _path(files, name)
    scan = {r.hex for r in IO.rows_from_scan(step_meta.scan(path))}
    tree = set(default_import(path)["tree_rows"])
    assert scan == tree, f"only in the window: {sorted(scan - tree)}, only in the import: {sorted(tree - scan)}"


@pytest.mark.parametrize("name", MY_FILES + REPO_FILES)
def test_scan_and_import_agree_on_defaults_and_counts(files, name):
    """Paired a level apart at most: every colour has the same default (Paint / Material) and the same numbers of
    parts and faces in the window as in the import, and the window's part count is the number of placed parts."""
    path = _path(files, name)
    scan = step_meta.scan(path)
    srows = {r.hex: (r.default, r.parts, r.faces) for r in IO.rows_from_scan(scan)}
    imp = default_import(path)
    trows = dict(imp["tree_rows"])
    problems = []
    for h, val in srows.items():
        match = next((t for t in trows if IO.same(t, h, 1)), None)
        if match is None:
            problems.append(f"{h} {val}: not in the import")
            continue
        if trows.pop(match) != val:
            problems.append(f"{h}: window {val}, import {imp['tree_rows'][match]}")
    problems += [f"{h} {v}: not in the window" for h, v in trows.items()]
    parts = sum(int(p.get("count") or 0) for p in scan["parts"]) + sum(scan["occurrences"].values())
    if parts != imp["placed"]:
        problems.append(f"the window counts {parts} parts, the import has {imp['placed']}")
    assert not problems, problems


# ---------------------------------------------------------------------------------------------------------------------
# what comes in with the defaults (Keep CAD paint)
# ---------------------------------------------------------------------------------------------------------------------

def test_near_identical_colours_each_get_their_own_paint(files):
    lk = default_import(files["near"])["looks"]
    assert painted(lk["PART A"][0], ORANGE) and painted(lk["PART B"][0], ORANGE2), lk
    assert bare(lk["BODY"][0])


def test_near_identical_colours_each_keep_their_own_choice(files):
    sc = import_file(files["near"], {"finish": "PAINT", "paint_look": "paint_satin", "welds": True,
                                     "rows": {ORANGE2: (IO.MATERIAL, "")}})
    lk = looks(sc)
    assert painted(lk["PART A"][0], ORANGE), lk["PART A"]
    assert bare(lk["PART B"][0]), lk["PART B"]


def test_copies_painted_in_the_assembly(files):
    lk = default_import(files["copies"])["looks"]["SIDE MEMBER"]
    kinds = sorted("bare" if bare(c) else c["colour"] for c in lk)
    assert kinds == sorted(["bare", "bare", BLUE, RED]), lk


def test_a_sub_assembly_painted_in_the_assembly_comes_in_painted(files):
    """Brief: a colour set in the assembly (occurrence, sub-assembly) is Paint. The blue copy of FRAME: both its parts
    blue; the other copy as the parts are."""
    lk = default_import(files["sub"])["looks"]
    struts = sorted("bare" if bare(c) else c["colour"] for c in lk["STRUT"])
    braces = sorted("bare" if bare(c) else c["colour"] for c in lk["BRACE"])
    assert struts == sorted(["bare", BLUE]), lk["STRUT"]
    assert braces == sorted([ORANGE, BLUE]), lk["BRACE"]


def test_a_sub_assembly_of_uncoloured_parts_painted_in_the_assembly(files):
    lk = default_import(files["sub_uncoloured"])["looks"]
    for name in ("STRUT", "BRACE"):
        kinds = sorted("bare" if bare(c) else c["colour"] for c in lk[name])
        assert kinds == sorted(["bare", BLUE]), (name, lk[name])


def test_ap203_colours_only_as_before(files):
    lk = default_import(files["ap203"])["looks"]
    assert painted(lk["PART A"][0], ORANGE) and bare(lk["BODY"][0])
    assert lk["VENDOR CYLINDER"][0]["group"], lk                     # the supplier part: its name decides, as before


def test_a_partly_painted_part_has_exactly_those_faces_painted(files):
    (side,) = default_import(files["faces"])["looks"]["SIDE MEMBER"]
    assert bare(side), side
    assert side["faces"] and all(is_paint(m) and c == ORANGE for _g, m, c in side["faces"]), side


def test_a_part_with_every_face_painted_shows_the_paint(files):
    (deck,) = default_import(files["faces"])["looks"]["DECK"]
    assert painted(deck, ORANGE), deck
    assert all(is_paint(m) and c == ORANGE for _g, m, c in deck["faces"]), deck


@pytest.mark.xfail(strict=True, reason="the STEP reader gives a part with no body colour its most common face colour "
                   "(older than 0340, kept for supplier files whose faces carry the only colour); Inventor always "
                   "writes a body colour – an open point in the 0340 report")
def test_partly_painted_without_a_body_colour_keeps_the_rest_bare(files):
    """A part with a material, no colour on its body and some faces painted (other CAD programs write this): the
    painted faces painted, the bore bare – not the whole part in the paint."""
    (liner,) = default_import(files["faces"])["looks"]["LINER"]
    assert bare(liner), liner
    assert liner["faces"] and all(is_paint(m) and c == ORANGE for _g, m, c in liner["faces"]), liner


def test_a_part_without_a_material_keeps_its_colour_and_its_face_colour(files):
    (truss,) = default_import(files["faces"])["looks"]["TRUSS"]
    assert truss["colour"] == BLACK, truss                           # colour only: as before
    assert [(m, c) for _g, m, c in truss["faces"]] and all(c == RED for _g, _m, c in truss["faces"]), truss


def test_a_file_without_colours(files):
    imp = default_import(files["nocolour"])
    assert imp["stored"] == {}                                       # stored, with no colour rows
    assert bare(imp["looks"]["BODY"][0])
    fresh()
    IS.start(bpy.context, window_op(files["nocolour"]))
    assert window_rows() == [] and IS.STATE["parts"] == 2 and not IS.STATE["message"]
    IS.stop()


def test_a_file_with_only_the_materials_own_colours_comes_in_bare(files):
    imp = default_import(files["own"])
    assert imp["stored"] == {STEEL: IO.MATERIAL, INOX: IO.MATERIAL, ALU: IO.MATERIAL}
    for name in ("STRUT", "BRACE", "TIE"):
        assert bare(imp["looks"][name][0]), (name, imp["looks"][name])


def test_painted_parts_whose_names_are_part_types_come_in_painted(files):
    """The agreed order (task 0340, report section 4): fasteners → CAD paint → part types. A gusset or a padeye of
    S355J2 painted orange in the CAD file is painted, whatever its name says it is."""
    lk = default_import(files["edge"])["looks"]
    bad = {n: lk[n][0]["group"] for n in ("GUSSET", "PADEYE", "PART A") if not painted(lk[n][0], ORANGE)}
    assert not bad, bad


def test_a_copy_painted_in_the_assembly_whose_name_is_a_part_type_comes_in_painted(files):
    lk = default_import(files["edge"])["looks"]["CARRIAGE"]
    kinds = sorted("bare" if bare(c) else c["colour"] for c in lk)
    assert kinds == sorted(["bare", BLUE]), lk


def test_a_bare_part_with_a_material_word_in_its_name_comes_in_bare(files):
    """"STEEL PLATE 12": S355J2 in Inventor's bare colour – its row says Material, so it is bare steel, not painted
    light grey."""
    (plate,) = default_import(files["edge"])["looks"]["STEEL PLATE 12"]
    assert bare(plate), plate


def test_a_steel_part_painted_white_comes_in_painted(files):
    (brace,) = default_import(files["edge"])["looks"]["BRACE"]
    assert painted(brace, WHITE), brace


def test_a_colour_carried_only_by_cast_iron_parts_is_painted_cast_iron(files):
    """The agreed rule (task 0340, report section 4): the Paint look is "Paint, satin"; a colour whose parts are all
    cast iron gets "Painted cast iron"."""
    (pedestal,) = default_import(files["edge"])["looks"]["PEDESTAL"]
    assert pedestal["material"] == "cast_iron_painted" and pedestal["colour"] == MOSS, pedestal


def test_a_steel_weldment_in_one_colour_gets_one_look():
    """Brief, step 2.6: a weldment whose parts all carry the same CAD colour gets one look (the repository's Inventor
    weldment: every 'Steel, Mild' part #6B6E73)."""
    imp = default_import(os.path.join(DATA, "test_weldment_cad_inventor.step"))
    steel = {"RIB", "TUBE", "BOX POST", "STIFFENER", "WALL", "KEY BAR", "ROUND BAR", "FOOT"}
    seen = {n: (c[0]["material"], c[0]["colour"]) for n, c in imp["looks"].items() if n in steel}
    assert len(set(seen.values())) == 1, seen


# ---------------------------------------------------------------------------------------------------------------------
# choices
# ---------------------------------------------------------------------------------------------------------------------

def test_cad_material_only_with_partly_painted_faces(files):
    sc = import_file(files["faces"], {"finish": "MATERIAL", "paint_look": "paint_satin", "welds": True, "rows": {}})
    lk = looks(sc)
    for name in ("SIDE MEMBER", "DECK", "LINER"):
        (c,) = lk[name]
        assert bare(c), (name, c)
        assert all(not is_paint(m) for _g, m, _c in c["faces"]), (name, c)
    assert not any(painted(c, ORANGE) for cs in lk.values() for c in cs)


def test_cad_material_only_shows_no_paint_on_parts_with_a_material(files):
    """Its tooltip: every part comes in as its CAD material; the CAD file's paint is not used."""
    sc = import_file(files["edge"], {"finish": "MATERIAL", "paint_look": "paint_satin", "welds": True, "rows": {}})
    lk = looks(sc)
    bad = {n: c["group"] for n, cs in lk.items() for c in cs if is_paint(c["material"])}
    assert not bad, bad


def test_paint_look_and_a_look_per_colour(files):
    rows = {BLUE: (IO.PAINT, "powder_coat"), RED: (IO.MATERIAL, "builtin:galvanized")}
    sc = import_file(files["copies"], {"finish": "PAINT", "paint_look": "paint_matte", "welds": True, "rows": rows})
    lk = looks(sc)
    assert lk["PART A"][0]["material"] == "paint_matte" and lk["PART A"][0]["colour"] == ORANGE, lk["PART A"]
    by_kind = {("bare" if bare(c) and c["material"] != "galvanized" else c["material"]) for c in lk["SIDE MEMBER"]}
    assert by_kind == {"bare", "powder_coat", "galvanized"}, lk["SIDE MEMBER"]
    blue = next(c for c in lk["SIDE MEMBER"] if c["material"] == "powder_coat")
    assert blue["colour"] == BLUE


def test_choices_for_a_colour_the_file_does_not_have_change_nothing(files):
    sc = import_file(files["copies"], {"finish": "PAINT", "paint_look": "paint_satin", "welds": True,
                                       "rows": {"#123456": (IO.MATERIAL, "")}})
    assert looks(sc) == default_import(files["copies"])["looks"]
    assert {r.name for r in IS.settings(the_root(sc)).rows} == {STEEL, BLUE, RED, ORANGE}


def test_the_choices_are_saved_with_the_project(files, tmp_path):
    sc = import_file(files["copies"], {"finish": "PAINT", "paint_look": "powder_coat", "welds": False,
                                       "rows": {RED: (IO.MATERIAL, ""), BLUE: (IO.PAINT, "paint_gloss")}})
    want = IS.stored_dict(the_root(sc))
    shown = looks(sc)
    blend = str(tmp_path / "saved project.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.wm.open_mainfile(filepath=blend)
    sc = bpy.context.scene
    got = IS.stored_dict(the_root(sc))
    assert got == want and got["paint_look"] == "powder_coat" and not got["welds"]
    assert got["rows"][RED] == (IO.MATERIAL, "") and got["rows"][BLUE] == (IO.PAINT, "paint_gloss")
    assert looks(sc) == shown


def test_a_path_with_spaces_and_accents_keeps_the_window_choices(files):
    path = files["odd"]
    fresh()
    IS.start(bpy.context, window_op(path))
    assert {r.name for r in window_rows()} == {ORANGE, ORANGE2, STEEL} and not IS.STATE["message"]
    IS.stop()
    sc = import_file(path, {"finish": "MATERIAL", "paint_look": "paint_satin", "welds": True, "rows": {}})
    lk = looks(sc)
    assert bare(lk["PART A"][0]) and bare(lk["PART B"][0]), lk
    assert IS.settings(the_root(sc)).finish == "MATERIAL"
    assert not IS.PENDING


def test_the_window_values_reach_the_import_with_detail_and_up_axis(files):
    sc = fresh()
    assert bpy.ops.fresing.import_settings(filepath=files["near"], finish="PAINT", quality="draft",
                                           up_axis="Y") == {"FINISHED"}
    root = the_root(sc)
    assert logic.up_axis_of(root) == "Y" and root.get("fr_quality") == "draft"
    assert sc.fresing.import_quality == "draft" and sc.fresing.import_up_axis == "Y"     # the defaults for next time


def test_a_scripted_window_call_imports_its_own_file(files):
    """The window's operator called by a script (no window): it imports the file it was given with its values, even
    when a window was shown for another file before."""
    fresh()
    IS.start(bpy.context, window_op(files["near"]))       # a window for another file, closed without Continue
    IS.stop()
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_settings(filepath=files["copies"], finish="MATERIAL",
                                           quality="draft") == {"FINISHED"}
    lk = looks(sc)
    problems = [f"{n} {c['group']}" for n in ("SIDE MEMBER", "PART A") for c in lk[n] if not bare(c)]
    if IS.PENDING:                                        # nothing may wait for a later import of the other file
        problems.append(f"choices left waiting for {sorted(IS.PENDING)}")
    assert not problems, problems


def test_continue_before_the_scan_is_done_uses_the_defaults(files, monkeypatch):
    """A big file is read by a helper process: the window opens at once, Continue before the scan is done gives the
    defaults, and the rows come when the scan is done – the same rows as a scan in the app."""
    monkeypatch.setattr(scan_job, "SMALL", 0)
    path = files["odd"]
    fresh()
    op = window_op(path)
    IS.start(bpy.context, op)
    assert IS.STATE.get("reading") and window_rows() == []
    assert IS.choices(op, bpy.context)["rows"] == {}       # Continue now: the default for every colour
    job = IS.STATE["job"]
    t0 = time.time()
    while not job.done and time.time() - t0 < 60:
        time.sleep(0.1)
    assert job.done and not job.error, job.error
    inline = step_meta.scan(path)
    got = dict(job.result)
    got.pop("seconds", None)
    inline.pop("seconds", None)
    assert got == inline
    assert IS._take_scan(bpy.context)
    assert {r.name for r in window_rows()} == {ORANGE, ORANGE2, STEEL}
    IS.stop()


# ---------------------------------------------------------------------------------------------------------------------
# Import again and the model update
# ---------------------------------------------------------------------------------------------------------------------

def test_import_again_opens_with_the_models_choices_and_keeps_them(files):
    sc = import_file(files["copies"], {"finish": "PAINT", "paint_look": "paint_gloss", "welds": True,
                                       "rows": {RED: (IO.MATERIAL, "")}})
    first = the_root(sc)
    folder = os.path.basename(os.path.normpath(first["fr_cache"]))
    op = window_op(again=folder)
    IS.start(bpy.context, op)
    rows = {r.name: (r.choice, r.stored) for r in window_rows()}
    assert rows[RED] == (IO.MATERIAL, True) and rows[BLUE] == (IO.PAINT, True), rows
    assert op.finish == "PAINT" and op.paint_look == "paint_gloss"
    assert bpy.ops.fresing.import_settings(again=folder, finish=op.finish, paint_look=op.paint_look, welds=op.welds,
                                           quality="draft") == {"FINISHED"}
    (second,) = [r for r in roots(sc) if r != first]
    st = IS.settings(second)
    assert st is not None and st.paint_look == "paint_gloss"
    assert {r.name: r.choice for r in st.rows}[RED] == IO.MATERIAL
    memo: dict = {}
    copies = [o for o in build.iter_parts(sc) if o.get(build.PROP_NAME) == "SIDE MEMBER"
              and build.model_root_of(o, memo) == second]
    shown = sorted("bare" if not is_paint(sc.fresing.groups[o.get(build.PROP_GROUP)].material)
                   else sc.fresing.groups[o.get(build.PROP_GROUP)].color.upper() for o in copies)
    assert shown == sorted(["bare", "bare", "bare", BLUE]), shown


def _update(sc, root, path, op=None):
    """Update to new revision… with its window: ``IS.start`` fills the rows, Continue runs the operator."""
    op = op or window_op(path, update_root=root.name)
    if not window_rows():
        IS.start(bpy.context, op)
    res = bpy.ops.fresing.import_settings(filepath=path, update_root=root.name, finish=op.finish,
                                          paint_look=op.paint_look, welds=op.welds, quality="draft")
    assert res == {"FINISHED"}
    return the_root(sc)


def test_model_update_keeps_choices_and_names_new_colours(tmp_path):
    """Revision B is exported over revision A (Inventor's way): the model's choices stay, the new green comes in with
    the default (the model's Paint look) and is named in the report in words; the colour that went is not named."""
    path = make_rev(tmp_path / "rev.step", "A")
    sc = import_file(path, {"finish": "PAINT", "paint_look": "powder_coat", "welds": True,
                            "rows": {ORANGE: (IO.MATERIAL, "")}})
    assert bare(looks(sc)["PART A"][0])
    time.sleep(1.1)                                        # a new file time, as a new export has
    make_rev(path, "B")
    assert bpy.ops.fresing.import_step(filepath=path, update_root=the_root(sc).name, quality="draft") == {"FINISHED"}
    lk = looks(sc)
    assert bare(lk["PART A"][0]), lk["PART A"]
    assert lk["DECK"][0]["material"] == "powder_coat" and lk["DECK"][0]["colour"] == GREEN, lk["DECK"]
    st = IS.settings(the_root(sc))
    rows = {r.name: r.choice for r in st.rows}
    assert rows[ORANGE] == IO.MATERIAL and rows[GREEN] == IO.PAINT
    notes = [n.text for n in sc.fresing.report_notes if n.text.startswith("New colour")]
    assert len(notes) == 1 and "#" not in notes[0] and "Paint" in notes[0], notes


def test_the_update_report_says_what_a_new_colour_shows(tmp_path):
    """A model with CAD material only: the green of revision B comes in as its material – the report must not say
    it comes in as Paint."""
    path = make_rev(tmp_path / "rev.step", "A")
    sc = import_file(path, {"finish": "MATERIAL", "paint_look": "paint_satin", "welds": True, "rows": {}})
    time.sleep(1.1)
    make_rev(path, "B")
    assert bpy.ops.fresing.import_step(filepath=path, update_root=the_root(sc).name, quality="draft") == {"FINISHED"}
    deck = looks(sc)["DECK"][0]
    notes = [n.text for n in sc.fresing.report_notes if n.text.startswith("New colour")]
    assert notes, "the new colour is named"
    says_paint = "Paint" in notes[0].split(":", 1)[1]
    assert says_paint == painted(deck, GREEN), (notes, deck)


def _window_hex(path, colour):
    """The code the window's row of ``colour`` has (a scan of the file)."""
    return next(r.hex for r in IO.rows_from_scan(step_meta.scan(path)) if IO.same(r.hex, IO.norm_hex(colour), 1))


def test_the_update_window_shows_the_models_own_choices(tmp_path):
    """Model update opens the window filled with the model's choices – also for a colour whose value lies on a half
    level (OpenCascade writes 0.1 as 9.99999999E-02; such a colour was chosen in the import's window)."""
    path = make_rev(tmp_path / "rev.step", "A")
    noisy = _window_hex(path, NOISY)
    sc = import_file(path, {"finish": "PAINT", "paint_look": "paint_satin", "welds": True,
                            "rows": {ORANGE: (IO.MATERIAL, ""), noisy: (IO.MATERIAL, "")}})
    root = the_root(sc)
    assert bare(looks(sc)["PART A"][0]) and bare(looks(sc)["TIE"][0])      # the import used both choices
    time.sleep(1.1)
    make_rev(path, "B")
    IS.start(bpy.context, window_op(path, update_root=root.name))
    rows = {it.name: (it.choice, it.stored) for it in window_rows()}
    assert rows[ORANGE] == (IO.MATERIAL, True), rows
    assert rows[_window_hex(path, NOISY)] == (IO.MATERIAL, True), rows
    IS.stop()


def test_a_choice_changed_in_the_update_window_is_used(tmp_path):
    """What the user changes in the update window is what the update does – also for a colour on a half level."""
    path = make_rev(tmp_path / "rev.step", "A")
    sc = import_file(path)
    root = the_root(sc)
    assert not bare(looks(sc)["PART A"][0]) and not bare(looks(sc)["TIE"][0])
    time.sleep(1.1)
    make_rev(path, "B")
    op = window_op(path, update_root=root.name)
    IS.start(bpy.context, op)
    for it in window_rows():
        if it.name == ORANGE or IO.same(it.name, IO.norm_hex(NOISY), 1):
            it.choice = IO.MATERIAL
    _update(sc, root, path, op)
    lk = looks(sc)
    assert bare(lk["PART A"][0]), lk["PART A"]               # a colour written exactly: the change is used
    assert bare(lk["TIE"][0]), lk["TIE"]                     # the colour on a half level: the change is used too


def test_a_look_changed_in_3_looks_stays_through_an_update_with_the_window(tmp_path):
    """Model update keeps the work (0052, 0324): a paint group whose look and colour the user changed in 3 Looks keeps
    them when the update's window is simply continued."""
    path = make_rev(tmp_path / "rev.step", "A")
    sc = import_file(path)
    root = the_root(sc)
    g = sc.fresing.groups[looks(sc)["PART A"][0]["group"]]
    name = g.name
    g.material = "paint_gloss"
    g.color = "#E75B12"
    time.sleep(1.1)
    make_rev(path, "B")
    _update(sc, root, path)
    g = sc.fresing.groups[name]
    assert (g.material, g.color.upper()) == ("paint_gloss", "#E75B12")


def test_a_second_model_of_the_file_leaves_the_first_ones_looks_alone(files):
    """Choices are stored per model: importing the file again with another Paint look must not change how the model
    already in the project looks."""
    sc = import_file(files["near"])
    first = the_root(sc)
    before = looks(sc)["PART A"][0]
    assert painted(before, ORANGE)
    assert bpy.ops.fresing.import_settings(filepath=files["near"], finish="PAINT", paint_look="powder_coat",
                                           quality="draft") == {"FINISHED"}
    assert len(roots(sc)) == 2
    firsts = [o for o in build.iter_parts(sc) if o.get(build.PROP_NAME) == "PART A"
              and build.model_root_of(o, {}) == first]
    (o,) = firsts
    g = sc.fresing.groups[o.get(build.PROP_GROUP)]
    assert (g.material, g.color.upper()) == (before["material"], before["colour"])


def test_an_old_model_stays_as_it_was_until_keep_cad_paint_is_picked(tmp_path):
    """A model imported before the import settings: "As before" in the update window keeps its looks; picking Keep CAD
    paint at the next update (the guide's way) gives it the CAD paint."""
    path = make_rev(tmp_path / "rev.step", "A")
    sc = import_file(path)
    root = the_root(sc)
    root.fresing_import.stored = False                    # as every model imported before task 0340
    logic.apply_rules(sc)
    before = looks(sc)
    assert bare(before["PART A"][0])                      # painted as a whole: bare steel before 0340
    time.sleep(1.1)
    make_rev(path, "B")
    op = window_op(path, update_root=root.name)
    IS.start(bpy.context, op)
    assert op.finish == "AS_BEFORE"
    root = _update(sc, root, path, op)
    assert IS.settings(root) is None
    after = looks(sc)
    for name in ("PART A", "BODY", "TIE"):
        assert after[name][0]["group"] == before[name][0]["group"], name
    IS.stop()
    IS.STATE.clear()
    op = window_op(path, update_root=root.name)
    IS.start(bpy.context, op)
    op.finish = "PAINT"
    root = _update(sc, root, path, op)
    assert IS.settings(root) is not None
    assert painted(looks(sc)["PART A"][0], ORANGE)
