"""Write an invented machine in two revisions for the model update that keeps your work (task 1000g) – for the tests, the
PC check, the test tour and the guide's picture.

TEST.UPDATE      revision A                      revision B
  BASE           plate                           the same
  FEED UNIT      HOUSING, SHAFT, COVER, KNOB     moved 250 mm, every part has a new name (HOUSING R2 …): found by itself
  CLAMP 1, 2     two equal assemblies            both moved 150 mm and called CLAMP LEFT, CLAMP RIGHT: the app asks
  SENSOR         a block on the plate            called PROBE, at another place: the app offers it

usage: python make_test_update.py out.step [--revision B]
"""

import sys

from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec
from OCP.IFSelect import IFSelect_RetDone
from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_StepModelType
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.TopLoc import TopLoc_Location
from OCP.XCAFApp import XCAFApp_Application
from OCP.XCAFDoc import XCAFDoc_ColorType, XCAFDoc_DocumentTool

GREY, STEEL, BLUE, ORANGE = (120, 124, 128), (190, 192, 194), (46, 91, 138), (221, 113, 0)


def box(x, y, z):
    return BRepPrimAPI_MakeBox(gp_Pnt(-x / 2, -y / 2, 0.0), float(x), float(y), float(z)).Shape()


def rod(d, length):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(0, 1, 0)), d / 2.0, float(length)).Shape()


def model(new: bool) -> tuple:
    """(name, [(name, shape or children, colour, place in mm)])."""
    r = " R2" if new else ""
    unit = [("HOUSING" + r, box(140, 120, 90), BLUE, (0, 0, 0)), ("SHAFT" + r, rod(30, 200), STEEL, (0, -160, 45)),
            ("COVER" + r, box(120, 100, 8), GREY, (0, 0, 90)), ("KNOB" + r, box(24, 24, 40), ORANGE, (30, 20, 98))]
    clamp = [("CLAMP BODY", box(60, 60, 50), GREY, (0, 0, 0)), ("CLAMP JAW", box(60, 24, 20), ORANGE, (0, 18, 50)),
             ("CLAMP SCREW", rod(10, 70), STEEL, (0, -60, 60))]
    d = 150 if new else 0
    return "TEST.UPDATE", [
        ("BASE", box(1000, 600, 20), GREY, (0, 0, 0)),
        ("FEED UNIT", unit, None, (-300 + (250 if new else 0), 100, 20)),
        ("CLAMP LEFT" if new else "CLAMP 1", clamp, None, (0 + d, -200, 20)),
        ("CLAMP RIGHT" if new else "CLAMP 2", clamp, None, (200 + d, -200, 20)),
        ("PROBE" if new else "SENSOR", box(40, 30, 70), ORANGE, (420, 240 if not new else -240, 20))]


def build(path: str, revision: str = "A") -> None:
    app = XCAFApp_Application.GetApplication_s()
    doc = TDocStd_Document(TCollection_ExtendedString("XmlXCAF"))
    app.InitDocument(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())

    def add(name, what, rgb):
        if isinstance(what, list):
            lab = st.NewShape()
            for n, w, c, at in what:
                t = gp_Trsf()
                t.SetTranslation(gp_Vec(*(float(v) for v in at)))
                comp = st.AddComponent(lab, add(n, w, c), TopLoc_Location(t))
                TDataStd_Name.Set_s(comp, TCollection_ExtendedString(n))
        else:
            lab = st.AddShape(what, False)
            ct.SetColor(lab, Quantity_Color(*(c / 255.0 for c in rgb), Quantity_TOC_sRGB),
                        XCAFDoc_ColorType.XCAFDoc_ColorSurf)
        TDataStd_Name.Set_s(lab, TCollection_ExtendedString(name))
        return lab

    name, parts = model(revision == "B")
    add(name, parts, None)
    st.UpdateAssemblies()
    writer = STEPCAFControl_Writer()
    writer.SetColorMode(True)
    writer.SetNameMode(True)
    writer.Transfer(doc, STEPControl_StepModelType.STEPControl_AsIs)
    if writer.Write(path) != IFSelect_RetDone:
        raise RuntimeError("STEP write failed")


if __name__ == "__main__":
    build(sys.argv[1], "B" if "B" in sys.argv[2:] else "A")
