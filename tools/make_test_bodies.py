"""Task 0760: an invented supplier's unit sent as ONE part of many bodies, in two revisions – the test model of Split
into its bodies (tests/data/test_bodies_a.step, test_bodies_b.step).

A model "TEST.BODIES" with two copies of the part "SUPPLIER UNIT" side by side and a plain part "FRAME" under them.
SUPPLIER UNIT is one part of these bodies (sizes in mm, a colour per body):

  BASE          a plate 300 x 160 x 20, grey, its top face painted red            (named in the file)
  COLUMN        a post 40 x 40 x 200, orange                                       (named)
  ARM           a beam 220 x 30 x 24 on the column, orange                         (named)
  (no name)     a motor, a cylinder D 40 x 60 on the arm's end, blue                -> "SUPPLIER UNIT body N"
  (no name)     a sensor box 24 x 16 x 16 on the column, dark                       -> "SUPPLIER UNIT body N"
  CYL BARREL    a cylinder's barrel D 24 from the column's side (pin at x 185, z 100) towards the arm, blue (named)
  CYL ROD       its rod D 12 up to the arm's underside (pin at x 300, z 220), steel                       (named)
  ISO 4017 - M10 x 30   four hex bolts in the base (a hex prism and a shank), dark (all four the same name)
  a fin         one loose surface (no solid) beside the column, yellow          -> "SUPPLIER UNIT surfaces"

Revision B (``--rev b``), as a supplier's next file: one bolt is gone, a named GUARD (a plate over the motor) and an
unnamed bracket under the arm are new, the rest is as in A. Bodies get their names by a rename of the file's
``MANIFOLD_SOLID_BREP`` entries (OpenCascade's writer writes no name for a body; it writes the unit's solids first, in
the compound's order – ``tests/test_split_bodies_core.py`` reads the names back and checks each sits on its body).

Revision C (``--rev c``, tests/data only; found by the independent tester): the part is renamed "SUPPLIER UNIT MK2", the
unnamed motor is gone and the unnamed bracket of B is new – a joint on the motor must not land on the bracket, and a
part split by hand stays split under its new name.

usage: python make_test_bodies.py out.step [--rev a|b|c]
"""

import math
import re
import sys

from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakePrism
from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
from OCP.IFSelect import IFSelect_RetDone
from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_StepModelType
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS_Compound
from OCP.BRep import BRep_Builder
from OCP.XCAFApp import XCAFApp_Application
from OCP.XCAFDoc import XCAFDoc_ColorType, XCAFDoc_DocumentTool
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec

GREY = (150, 152, 150)
ORANGE = (221, 113, 0)
BLUE = (46, 91, 138)
DARK = (40, 40, 40)
RED = (190, 40, 40)
YELLOW = (230, 190, 40)
STEEL = (120, 124, 128)
BOLT = "ISO 4017 - M10 x 30"


def box(x, y, z, dx, dy, dz):
    return BRepPrimAPI_MakeBox(gp_Pnt(x, y, z), dx, dy, dz).Shape()


def cyl(x, y, z, r, h, d=(0, 0, 1)):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, y, z), gp_Dir(*d)), r, h).Shape()


def bolt(x, y, z):
    """A hex head (across flats 16, 6.4 high) on a shank D 10 x 30 going down: ONE solid."""
    poly = BRepBuilderAPI_MakePolygon()
    for k in range(6):
        a = math.radians(30 + 60 * k)
        poly.Add(gp_Pnt(x + 9.24 * math.cos(a), y + 9.24 * math.sin(a), z))
    poly.Close()
    head = BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(poly.Wire()).Face(), gp_Vec(0, 0, 6.4)).Shape()
    shank = cyl(x, y, z - 30.0, 5.0, 30.0)
    return BRepAlgoAPI_Fuse(head, shank).Shape()


def fin():
    """One loose face (no solid): a flat fin beside the column."""
    poly = BRepBuilderAPI_MakePolygon(gp_Pnt(170, 60, 20), gp_Pnt(230, 60, 20), gp_Pnt(230, 60, 120),
                                      gp_Pnt(170, 60, 80), True)
    return BRepBuilderAPI_MakeFace(poly.Wire()).Face()


def bodies(rev: str) -> list:
    """[(name in the file, shape, rgb)] in the order they are written; the loose fin last (no name)."""
    out = [("BASE", box(0, 0, 0, 300, 160, 20), GREY),
           ("COLUMN", box(130, 60, 20, 40, 40, 200), ORANGE),
           ("ARM", box(130, 65, 220, 220, 30, 24), ORANGE),
           ("", cyl(330, 80, 244, 20, 60), BLUE),                    # the motor: no name
           ("", box(100, 72, 150, 30, 16, 16), DARK)]                # the sensor: no name
    if rev == "c":
        del out[3]                                                   # the motor gone
    # a cylinder from the column's side up to the arm: barrel and rod each a body of their own
    d = (115.0, 0.0, 120.0)
    n = math.sqrt(d[0] ** 2 + d[2] ** 2)
    u = (d[0] / n, 0.0, d[2] / n)
    out += [("CYL BARREL", cyl(185, 80, 100, 12, 0.55 * n, u), BLUE),
            ("CYL ROD", cyl(185 + 0.45 * n * u[0], 80, 100 + 0.45 * n * u[2], 6, 0.55 * n, u), STEEL)]
    spots = [(30, 30), (270, 30), (30, 130), (270, 130)]
    if rev == "b":
        spots = spots[:3]                                            # one bolt gone
    out += [(BOLT, bolt(x, y, 20), DARK) for x, y in spots]
    if rev == "b":
        out += [("GUARD", box(300, 50, 310, 60, 60, 4), STEEL)]     # new, named
    if rev in ("b", "c"):
        out += [("", box(260, 70, 196, 40, 20, 24), STEEL)]          # new, no name: a bracket under the arm
    return out


def write(path: str, rev: str = "a") -> None:
    app = XCAFApp_Application.GetApplication_s()
    doc = TDocStd_Document(TCollection_ExtendedString("XmlXCAF"))
    app.InitDocument(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    SURF = XCAFDoc_ColorType.XCAFDoc_ColorSurf

    def colour(rgb):
        return Quantity_Color(*(c / 255.0 for c in rgb), Quantity_TOC_sRGB)

    parts = bodies(rev)
    b = BRep_Builder()
    comp = TopoDS_Compound()
    b.MakeCompound(comp)
    for _n, s, _c in parts:
        b.Add(comp, s)
    f = fin()
    b.Add(comp, f)
    unit = st.AddShape(comp, False)
    TDataStd_Name.Set_s(unit, TCollection_ExtendedString("SUPPLIER UNIT MK2" if rev == "c" else "SUPPLIER UNIT"))
    for _n, s, c in parts:
        ct.SetColor(st.AddSubShape(unit, s), colour(c), SURF)
    ct.SetColor(st.AddSubShape(unit, f), colour(YELLOW), SURF)
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopoDS import TopoDS
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    ex = TopExp_Explorer(parts[0][1], TopAbs_FACE)             # the base's top face painted red
    while ex.More():
        face = (getattr(TopoDS, "Face_s", None) or TopoDS.Face)(ex.Current())
        g = GProp_GProps()
        BRepGProp.SurfaceProperties_s(face, g)
        if abs(g.CentreOfMass().Z() - 20.0) < 1e-6:
            ct.SetColor(st.AddSubShape(unit, face), colour(RED), SURF)
        ex.Next()

    frame = st.AddShape(box(-20, -20, -40, 980, 200, 40), False)
    TDataStd_Name.Set_s(frame, TCollection_ExtendedString("FRAME"))
    ct.SetColor(frame, colour(GREY), SURF)

    root = st.NewShape()
    TDataStd_Name.Set_s(root, TCollection_ExtendedString("TEST.BODIES"))
    for x in (0.0, 480.0):
        t = gp_Trsf()
        t.SetTranslation(gp_Vec(x, 0.0, 0.0))
        st.AddComponent(root, unit, TopLoc_Location(t))
    st.AddComponent(root, frame, TopLoc_Location(gp_Trsf()))      # last: its solid is written after the unit's
    st.UpdateAssemblies()

    writer = STEPCAFControl_Writer()
    writer.SetColorMode(True)
    writer.SetNameMode(True)
    writer.Transfer(doc, STEPControl_StepModelType.STEPControl_AsIs)
    if writer.Write(path) != IFSelect_RetDone:
        raise RuntimeError("STEP write failed")
    _name_bodies(path, [n for n, _s, _c in parts])


def _name_bodies(path: str, names: list) -> None:
    """Give the unit's solids their names: OpenCascade writes the solids in the compound's order (FRAME's one solid
    after them). Checked by reading the file back (``check``)."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    pat = re.compile(r"MANIFOLD_SOLID_BREP\('[^']*'")
    hits = list(pat.finditer(text))
    if len(hits) < len(names):
        raise RuntimeError(f"{len(hits)} solids in the file, {len(names)} bodies")
    out, last = [], 0
    for m, name in zip(hits, names):
        out.append(text[last:m.start()])
        out.append(f"MANIFOLD_SOLID_BREP('{name}'")
        last = m.end()
    out.append(text[last:])
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("".join(out))


if __name__ == "__main__":
    rev = sys.argv[sys.argv.index("--rev") + 1] if "--rev" in sys.argv else "a"
    if rev not in ("a", "b", "c"):
        raise SystemExit(f"unknown revision {rev}")
    write([a for a in sys.argv[1:] if not a.startswith("--") and a not in ("a", "b", "c")][0], rev)
    print("written", rev)
