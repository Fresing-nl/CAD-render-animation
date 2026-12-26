"""Writes the invented model with ONE very big part (task 0761): ``python big_part.py out.step [holes batches]``.

A frame plate 3 m long with rounded edges and ``holes`` x ``holes`` bored holes in each of ``batches`` strips of
1.5 m – one solid, so one part of several hundred thousand triangles with ~400 round face axes (the reader keeps
400 at most) – and two grooved sheaves over it. A cable route drawn from the frame over both sheaves and back to the
frame is what the PC check line ``motion.big_part`` and ``tests/test_round_axes_0761.py`` time.

Runs as its own small program (Blender's Python with the bundled OpenCascade), like ``heavy_scene.py``. No Blender,
no relative imports. Nothing of any real design. 34 holes x 3 strips: ~600,000 triangles at "normal" (~20 s to make);
10 holes x 1 strip: ~18,600 triangles at "normal", a part of a size the owner meets every day.
"""

from __future__ import annotations

import sys

W, STRIP, H = 3000.0, 1500.0, 25.0         # mm: the frame's length, one strip's width, its thickness
FILLET = 5.0
SHEAVE_R, SHEAVE_T = 200.0, 50.0           # mm: a sheave's radius and thickness (its axis along y)
SHEAVES = ((1000.0, 600.0), (2000.0, 600.0))   # mm: (x, z) of each sheave's centre, y = the first strip's middle


def build(path: str, holes: int = 34, batches: int = 3) -> dict:
    from OCP.BRep import BRep_Builder
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeTorus
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
    from OCP.STEPCAFControl import STEPCAFControl_Writer
    from OCP.STEPControl import STEPControl_StepModelType
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDocStd import TDocStd_Document
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS, TopoDS_Compound
    from OCP.XCAFApp import XCAFApp_Application
    from OCP.XCAFDoc import XCAFDoc_ColorType, XCAFDoc_DocumentTool

    depth = STRIP * batches
    frame = BRepPrimAPI_MakeBox(gp_Pnt(0, 0, 0), W, depth, H).Shape()
    f = BRepFilletAPI_MakeFillet(frame)
    e = TopExp_Explorer(frame, TopAbs_EDGE)
    while e.More():
        f.Add(FILLET, TopoDS.Edge_s(e.Current()) if hasattr(TopoDS, "Edge_s") else TopoDS.Edge(e.Current()))
        e.Next()
    frame = f.Shape()
    b = BRep_Builder()
    for k in range(batches):                  # one cut per strip: a single cut of every hole is far slower
        tools = TopoDS_Compound()
        b.MakeCompound(tools)
        for i in range(holes):
            for j in range(holes):
                x = W * (i + 1) / (holes + 1)
                y = STRIP * ((j + 1) / (holes + 1) + k)
                b.Add(tools, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, y, -1), gp_Dir(0, 0, 1)),
                                                      12.0 + (i * holes + j + k) % 7, H + 2).Shape())
        frame = BRepAlgoAPI_Cut(frame, tools).Shape()

    def sheave():
        s = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0, -SHEAVE_T / 2, 0), gp_Dir(0, 1, 0)), SHEAVE_R, SHEAVE_T).Shape()
        groove = BRepPrimAPI_MakeTorus(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(0, 1, 0)), SHEAVE_R, 14.0).Shape()
        s = BRepAlgoAPI_Cut(s, groove).Shape()
        bore = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0, -SHEAVE_T, 0), gp_Dir(0, 1, 0)), 30.0, 2 * SHEAVE_T).Shape()
        return BRepAlgoAPI_Cut(s, bore).Shape()

    app = XCAFApp_Application.GetApplication_s()
    doc = TDocStd_Document(TCollection_ExtendedString("XmlXCAF"))
    app.InitDocument(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())

    def name(label, text):
        TDataStd_Name.Set_s(label, TCollection_ExtendedString(text))

    def part(shape, text, rgb):
        lab = st.AddShape(shape, False)
        name(lab, text)
        ct.SetColor(lab, Quantity_Color(rgb[0], rgb[1], rgb[2], Quantity_TOC_sRGB), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
        return lab

    def place(assy, lab, x=0.0, y=0.0, z=0.0):
        t = gp_Trsf()
        t.SetTranslation(gp_Vec(x, y, z))
        st.AddComponent(assy, lab, TopLoc_Location(t))

    root = st.NewShape()
    name(root, "BIG PART TEST")
    place(root, part(frame, "BIG FRAME", (0.55, 0.57, 0.6)))
    for n, (x, z) in enumerate(SHEAVES, 1):       # (a shape of its own each: one shape placed twice reads as one name)
        place(root, part(sheave(), f"SHEAVE {n}", (0.85, 0.65, 0.1)), x, STRIP / 2, z)
    st.UpdateAssemblies()
    writer = STEPCAFControl_Writer()
    writer.SetColorMode(True)
    writer.SetNameMode(True)
    writer.Transfer(doc, STEPControl_StepModelType.STEPControl_AsIs)
    if writer.Write(path) != IFSelect_RetDone:
        raise RuntimeError("STEP write failed")
    return {"holes": holes * holes * batches}


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "big_part.step"
    h = int(sys.argv[2]) if len(sys.argv) > 2 else 34
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    print(build(out, h, n))
