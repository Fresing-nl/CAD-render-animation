"""Write an invented STEP assembly that copies how Autodesk Inventor 2027 writes painted, bare and partly painted parts
(task 0340) – for the tests, the PC check and the test tour.

What Inventor writes (the owner's three test files, 30 Nov 2026, attach-only – none of their shapes or names here):
every part carries its material as PROPERTY_DEFINITION 'material property' / 'material name'; every style name is
empty (no appearance names); the solid carries the material's own colour (S355J2 in Inventor 2027: #DFE0DB); paint on
single faces is a style on each of those faces, the solid keeping its material's colour; a part painted as a whole
carries the paint on its solid; an assembly's colour sits on the occurrence. Shapes and names below are made up.

TEST.PAINTED
  BRACKET BARE       S355J2, solid #DFE0DB                                  -> Material (bare steel)
  BRACKET PAINTED    S355J2, solid #DFE0DB, every face #DD7100 (RAL 2000)   -> Paint
  BRACKET HALF       S355J2, solid #DFE0DB, its flat faces #DD7100          -> the flat faces Paint, the round ones bare
  BRACKET WHOLE      S355J2, solid #DD7100 (painted as a whole part)        -> Paint
  BRACKET MACHINED   S355J2, solid #DD7100, the bore #DFE0DB               -> Paint, the bore bare (Material)
  BRACKET BARE x2    the second copy coloured #2E5B8A on its occurrence     -> that copy Paint
  COVER GREY         Steel, solid #CBD0CC (RAL 7035 light grey paint)       -> Paint (a grey paint stays paint)
  PIN STAINLESS      Stainless Steel, solid #CBCBCB (Autodesk's stainless)  -> Material
  CAP                no material, colour #1A1A1A (colour only)              -> Paint, as before ("Colour #1A1A1A")
revision B adds
  GUARD              S355J2, solid #4C6B3F (a green the first revision does not have) -> Paint, a new colour

usage: python make_test_painted.py out.step [--revision B]
"""

import sys

from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.GeomAbs import GeomAbs_SurfaceType
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec
from OCP.IFSelect import IFSelect_RetDone
from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_StepModelType
from OCP.TCollection import TCollection_ExtendedString, TCollection_HAsciiString
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_FACE
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from OCP.XCAFApp import XCAFApp_Application
from OCP.XCAFDoc import XCAFDoc_ColorType, XCAFDoc_DocumentTool

STEEL = (223, 224, 219)          # Inventor 2027's S355J2 (its own colour)
ORANGE = (221, 113, 0)           # the owner's RAL 2000
BLUE = (46, 91, 138)
GREY_PAINT = (203, 208, 204)     # RAL 7035 light grey
STAINLESS = (203, 203, 203)      # Autodesk's stainless
BLACK = (26, 26, 26)
GREEN = (76, 107, 63)            # only in revision B


def bracket():
    """A base plate with a round boss and a bore through both (mm)."""
    plate = BRepPrimAPI_MakeBox(gp_Pnt(-60.0, -40.0, 0.0), 120.0, 80.0, 16.0).Shape()
    boss = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0.0, 0.0, 16.0), gp_Dir(0, 0, 1)), 26.0, 34.0).Shape()
    body = BRepAlgoAPI_Fuse(plate, boss).Shape()
    bore = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0.0, 0.0, -1.0), gp_Dir(0, 0, 1)), 15.0, 60.0).Shape()
    return BRepAlgoAPI_Cut(body, bore).Shape()


def faces(shape):
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    face = getattr(TopoDS, "Face_s", None) or TopoDS.Face
    while exp.More():
        yield face(exp.Current())
        exp.Next()


def kind(face) -> str:
    t = BRepAdaptor_Surface(face, True).GetType()
    if t == GeomAbs_SurfaceType.GeomAbs_Plane:
        return "plane"
    if t == GeomAbs_SurfaceType.GeomAbs_Cylinder:
        r = BRepAdaptor_Surface(face, True).Cylinder().Radius()
        return "bore" if r < 20.0 else "round"
    return "other"


def write(path: str, parts: list, painted_copies: dict | None = None, name: str = "TEST.PAINTED") -> None:
    """Write an assembly of ``parts`` – each (shape, name, rgb or None, material or None, face_rgb(face) or None); the
    same tuple twice = two copies of one part – side by side, ``painted_copies`` {index in ``parts``: rgb} coloured on
    their occurrence (painted in the assembly)."""
    app = XCAFApp_Application.GetApplication_s()
    doc = TDocStd_Document(TCollection_ExtendedString("XmlXCAF"))
    app.InitDocument(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    mt = XCAFDoc_DocumentTool.MaterialTool_s(doc.Main())
    H = TCollection_HAsciiString

    def colour(rgb):
        return Quantity_Color(*(c / 255.0 for c in rgb), Quantity_TOC_sRGB)

    made: dict = {}

    def part(shape, name, rgb=None, material=None, face_rgb=None):
        lab = st.AddShape(shape, False)
        TDataStd_Name.Set_s(lab, TCollection_ExtendedString(name))
        if rgb:
            ct.SetColor(lab, colour(rgb), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
        if material:
            mt.SetMaterial(lab, H(material), H(""), 7850.0, H("density"), H("POSITIVE_RATIO_MEASURE"))
        for f in faces(shape) if face_rgb else ():
            c = face_rgb(f)
            if c:
                sub = st.AddSubShape(lab, f)
                ct.SetColor(sub, colour(c), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
        return lab

    labels = []
    for spec in parts:
        if id(spec) not in made:
            made[id(spec)] = part(*spec)
        labels.append(made[id(spec)])
    root = st.NewShape()
    TDataStd_Name.Set_s(root, TCollection_ExtendedString(name))
    comps = []
    for i, lab in enumerate(labels):
        t = gp_Trsf()
        t.SetTranslation(gp_Vec(160.0 * (i % 5), 140.0 * (i // 5), 0.0))
        comps.append(st.AddComponent(root, lab, TopLoc_Location(t)))
    for i, rgb in (painted_copies or {}).items():
        ct.SetColor(comps[i], colour(rgb), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
    st.UpdateAssemblies()

    writer = STEPCAFControl_Writer()
    writer.SetColorMode(True)
    writer.SetNameMode(True)
    writer.SetMaterialMode(True)
    writer.Transfer(doc, STEPControl_StepModelType.STEPControl_AsIs)
    if writer.Write(path) != IFSelect_RetDone:
        raise RuntimeError("STEP write failed")


def build(path: str, revision: str = "A") -> None:
    bare = (bracket(), "BRACKET BARE", STEEL, "S355J2", None)
    parts = [
        bare,
        (bracket(), "BRACKET PAINTED", STEEL, "S355J2", lambda f: ORANGE),
        (bracket(), "BRACKET HALF", STEEL, "S355J2", lambda f: ORANGE if kind(f) == "plane" else None),
        (bracket(), "BRACKET WHOLE", ORANGE, "S355J2", None),
        (bracket(), "BRACKET MACHINED", ORANGE, "S355J2", lambda f: STEEL if kind(f) == "bore" else None),
        bare,
        (BRepPrimAPI_MakeBox(gp_Pnt(-60.0, -40.0, 0.0), 120.0, 80.0, 3.0).Shape(), "COVER GREY", GREY_PAINT, "Steel",
         None),
        (BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0.0, 0.0, 0.0), gp_Dir(0, 0, 1)), 8.0, 70.0).Shape(),
         "PIN STAINLESS", STAINLESS, "Stainless Steel", None),
        (BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0.0, 0.0, 0.0), gp_Dir(0, 0, 1)), 30.0, 12.0).Shape(), "CAP",
         BLACK, None, None),
    ]
    if revision == "B":
        parts.append((BRepPrimAPI_MakeBox(gp_Pnt(-50.0, -5.0, 0.0), 100.0, 10.0, 60.0).Shape(), "GUARD", GREEN,
                      "S355J2", None))
    write(path, parts, {5: BLUE})               # the second bare bracket: painted in the assembly


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default="test_painted.step")
    ap.add_argument("--revision", default="A", choices=("A", "B"))
    a = ap.parse_args()
    build(a.out, a.revision)
    print("written")
