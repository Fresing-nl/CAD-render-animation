"""Write an invented STEP assembly of "supplier file" parts: composites of surfaces, parts of several bodies, loose patches
of which some are inside out and a part of curves only (task 0759) – for the tests, the PC check and the real-app tries.

How CAD programs write these (AP214, the form every one of them uses for colour; read 16 Dec 2026 from search-result
snippets – the sites themselves were not reachable from the web machine):
- SolidWorks: a multibody part goes out as ONE product with all its solid and surface bodies ("Output as Solid/Surface
  geometry", or the selected bodies only); body, face and curve colours are written in AP214, none in AP203
  (help.solidworks.com, STEP Export Options; Step Files; Exporting Multibody Documents).
- Creo: a part's quilts (surface composites) go out with the solid when "Quilt" is ticked in the export profile, one
  shell per quilt; PTC's own article CS340073 reports every body coming back in one colour after a round trip
  (support.ptc.com, Exporting Part or Assembly to STEP; community.ptc.com "Export a quilt only as a quilt").
- Solid Edge: per-body colours survive only in AP214 (Siemens support PL8807125).
- Inventor (the owner's files, task 0340): a part's material colour on every solid, paint on the faces it is on.
In the file each body is its own MANIFOLD_SOLID_BREP (a quilt a SHELL_BASED_SURFACE_MODEL / OPEN_SHELL) in the
part's one shape representation, and a colour on a body is a STYLED_ITEM on that body – OpenCascade's writer below
writes exactly that. "A whole small machine as one part" is what a supplier's "save assembly as part" / "shrinkwrap"
gives. Shapes, names and colours are made up.

TEST.COMPOSITE
  SURFACE COMPOSITE    one open shell (a tray without a lid), its colour on the shell  -> one colour, as today
  TWO BODIES COLOURS   two solids, red and blue on each body                           -> each body its colour
  TWO BODIES ONE       two solids, both the same green on each body (Inventor-like)    -> one coloured part
  PAINTED FACE BODY    a grey solid with one face painted orange, beside a blue body   -> face > body
  SOLID AND SURFACES   a solid (grey) and an open surface fin (yellow) in one part     -> each its colour
  MACHINE AS ONE PART  base, column, arm, motor and four bolts as ONE part, a colour per body, the base's top red
  PATCHES INSIDE OUT   a hood of 12 loose patches (no shared edges), 5 of them inside out -> turned one way (out)
  BOX OF PATCHES       six loose faces of a box, 2 inside out                          -> turned outwards
  CURVES ONLY          a frame of lines and a circle, no faces                         -> left out, said in words
  TWO BODIES COLOURS   a second copy                                                    -> the same colours
  TWO BODIES ONE       a second copy, painted blue on its occurrence (in the assembly)  -> blue all over

usage: python make_test_composite.py out.step
"""

import math
import sys

from OCP.BRep import BRep_Builder, BRep_Tool
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon,
                                BRepBuilderAPI_MakeWire)
from OCP.BRepGProp import BRepGProp
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.BRepTools import BRepTools
from OCP.GProp import GProp_GProps
from OCP.Geom import Geom_CylindricalSurface
from OCP.gp import gp_Ax2, gp_Ax3, gp_Circ, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec
from OCP.IFSelect import IFSelect_RetDone
from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_StepModelType
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS, TopoDS_Compound, TopoDS_Shell
from OCP.XCAFApp import XCAFApp_Application
from OCP.XCAFDoc import XCAFDoc_ColorType, XCAFDoc_DocumentTool

RED = (190, 40, 40)
BLUE = (46, 91, 138)
GREEN = (76, 107, 63)
GREY = (150, 152, 150)
ORANGE = (221, 113, 0)
YELLOW = (230, 190, 40)
DARK = (40, 40, 40)
WHITE = (235, 235, 230)

INSIDE_OUT = (1, 2, 6, 9, 10)        # the hood's patches written inside out (of 12)
BOX_INSIDE_OUT = (0, 3)              # the box's faces written inside out (of 6)


def faces(shape):
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    face = getattr(TopoDS, "Face_s", None) or TopoDS.Face
    while exp.More():
        yield face(exp.Current())
        exp.Next()


def _props(f):
    g = GProp_GProps()
    BRepGProp.SurfaceProperties_s(f, g)
    return g


def centre(f):
    c = _props(f).CentreOfMass()
    return c.X(), c.Y(), c.Z()


def area(f):
    return _props(f).Mass()


def compound(shapes):
    b = BRep_Builder()
    c = TopoDS_Compound()
    b.MakeCompound(c)
    for s in shapes:
        b.Add(c, s)
    return c


def box(x, y, z, dx, dy, dz):
    return BRepPrimAPI_MakeBox(gp_Pnt(x, y, z), dx, dy, dz).Shape()


def cyl(x, y, z, r, h, d=(0, 0, 1)):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, y, z), gp_Dir(*d)), r, h).Shape()


def tray():
    """A box's shell without its top face: one open shell (shared edges), a tray 100 x 70 x 30 mm."""
    b = BRep_Builder()
    sh = TopoDS_Shell()
    b.MakeShell(sh)
    for f in faces(box(0, 0, 0, 100, 70, 30)):
        if abs(centre(f)[2] - 30.0) < 1e-6:
            continue                                   # the lid: left out
        b.Add(sh, f)
    sh.Closed(False)
    return sh


def fin():
    """A thin open sheet of two faces (a bent fin, 80 x 40 mm) standing 20 mm in front of the block."""
    b = BRep_Builder()
    sh = TopoDS_Shell()
    b.MakeShell(sh)
    p = [gp_Pnt(*v) for v in ((0, -20, 0), (80, -20, 0), (80, -20, 40), (0, -20, 40), (80, 10, 60), (0, 10, 60))]
    a = BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakePolygon(p[0], p[1], p[2], p[3], True).Wire()).Face()
    b.Add(sh, a)
    # the second face is made from its own wire (loose, no shared edge): a supplier's sheet often is
    c = BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakePolygon(p[3], p[2], p[4], p[5], True).Wire()).Face()
    b.Add(sh, c)
    return sh


def hood():
    """Half a cylinder (R 60, 120 long) cut into 3 x 4 loose patches; the patches in INSIDE_OUT written reversed."""
    surf = Geom_CylindricalSurface(gp_Ax3(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0), gp_Dir(0, 0, 1)), 60.0)
    out = []
    k = 0
    for i in range(3):
        for j in range(4):
            u0, u1 = -math.pi / 2 + i * math.pi / 3, -math.pi / 2 + (i + 1) * math.pi / 3
            f = BRepBuilderAPI_MakeFace(surf, u0, u1, j * 30.0, (j + 1) * 30.0, 1e-6).Face()
            out.append(f.Reversed() if k in INSIDE_OUT else f)
            k += 1
    return compound(out)


def box_patches():
    """The six faces of a 60 mm box as loose faces (each with its own edges), two of them reversed."""
    out = []
    for k, f in enumerate(faces(box(0, 0, 0, 60, 60, 60))):
        u0, u1, v0, v1 = BRepTools.UVBounds_s(f)
        g = BRepBuilderAPI_MakeFace(BRep_Tool.Surface_s(f), u0, u1, v0, v1, 1e-6).Face()   # its own edges
        if f.Orientation() == TopAbs_REVERSED:
            g = g.Reversed()                           # pointing out, as the box's own face
        out.append(g.Reversed() if k in BOX_INSIDE_OUT else g)
    return compound(out)


def curves():
    """A frame of lines and a circle: no face at all."""
    w = BRepBuilderAPI_MakePolygon(gp_Pnt(0, 0, 0), gp_Pnt(80, 0, 0), gp_Pnt(80, 60, 0), gp_Pnt(0, 60, 0), True).Wire()
    circ = BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(40, 30, 0), gp_Dir(0, 0, 1)), 20.0)).Edge()
    return compound([w, BRepBuilderAPI_MakeWire(circ).Wire()])


def machine():
    """Base, column, arm, motor and four bolts as one part: (shape, [(body, rgb)], face_rgb)."""
    base = box(0, 0, 0, 160, 100, 20)
    column = box(10, 35, 20, 30, 30, 120)
    arm = box(10, 40, 140, 140, 20, 16)
    motor = cyl(130, 50, 156, 18, 40)
    bolts = [cyl(x, y, 20, 5, 10) for x, y in ((60, 15), (140, 15), (60, 85), (140, 85))]
    bodies = [(base, GREY), (column, ORANGE), (arm, ORANGE), (motor, BLUE)] + [(b, DARK) for b in bolts]

    def face_rgb(f):                                  # the base's top face painted red
        return RED if abs(centre(f)[2] - 20.0) < 1e-6 and area(f) > 10000 else None
    return compound([s for s, _ in bodies]), bodies, {0: face_rgb}


def write(path: str) -> None:
    app = XCAFApp_Application.GetApplication_s()
    doc = TDocStd_Document(TCollection_ExtendedString("XmlXCAF"))
    app.InitDocument(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    SURF = XCAFDoc_ColorType.XCAFDoc_ColorSurf

    def colour(rgb):
        return Quantity_Color(*(c / 255.0 for c in rgb), Quantity_TOC_sRGB)

    def part(shape, name, rgb=None, bodies=(), face_rgb=None):
        """``bodies``: [(sub-shape, rgb)] coloured as bodies; ``face_rgb``: {body index: f(face) -> rgb or None}."""
        lab = st.AddShape(shape, False)
        TDataStd_Name.Set_s(lab, TCollection_ExtendedString(name))
        if rgb:
            ct.SetColor(lab, colour(rgb), SURF)
        for i, (body, c) in enumerate(bodies):
            if c:
                ct.SetColor(st.AddSubShape(lab, body), colour(c), SURF)
            fn = (face_rgb or {}).get(i)
            for f in faces(body) if fn else ():
                fc = fn(f)
                if fc:
                    ct.SetColor(st.AddSubShape(lab, f), colour(fc), SURF)
        return lab

    a, b = box(0, 0, 0, 60, 40, 30), box(70, 0, 0, 40, 40, 50)
    c1, c2 = box(0, 0, 0, 50, 50, 20), cyl(90, 25, 0, 20, 40)
    p1, p2 = box(0, 0, 0, 80, 50, 25), box(90, 0, 0, 30, 50, 25)
    s1, s2 = box(0, 0, 0, 80, 40, 20), fin()
    sh = tray()
    m, m_bodies, m_faces = machine()

    def p1_face(f):                                   # the first body's top face painted
        return ORANGE if abs(centre(f)[2] - 25.0) < 1e-6 else None

    labels = [
        part(compound([sh]), "SURFACE COMPOSITE", None, [(sh, WHITE)]),
        part(compound([a, b]), "TWO BODIES COLOURS", None, [(a, RED), (b, BLUE)]),
        part(compound([c1, c2]), "TWO BODIES ONE", None, [(c1, GREEN), (c2, GREEN)]),
        part(compound([p1, p2]), "PAINTED FACE BODY", None, [(p1, GREY), (p2, BLUE)], {0: p1_face}),
        part(compound([s1, s2]), "SOLID AND SURFACES", None, [(s1, GREY), (s2, YELLOW)]),
        part(m, "MACHINE AS ONE PART", None, m_bodies, m_faces),
        part(hood(), "PATCHES INSIDE OUT", WHITE),
        part(box_patches(), "BOX OF PATCHES", ORANGE),
        part(curves(), "CURVES ONLY", DARK),
    ]
    labels += [labels[1], labels[2]]            # a second copy of each; the last one painted blue in the assembly
    root = st.NewShape()
    TDataStd_Name.Set_s(root, TCollection_ExtendedString("TEST.COMPOSITE"))
    comps = []
    for i, lab in enumerate(labels):
        t = gp_Trsf()
        t.SetTranslation(gp_Vec(220.0 * (i % 3), 260.0 * (i // 3), 0.0))
        comps.append(st.AddComponent(root, lab, TopLoc_Location(t)))
    ct.SetColor(comps[-1], colour(BLUE), SURF)
    st.UpdateAssemblies()

    writer = STEPCAFControl_Writer()
    writer.SetColorMode(True)
    writer.SetNameMode(True)
    writer.Transfer(doc, STEPControl_StepModelType.STEPControl_AsIs)
    if writer.Write(path) != IFSelect_RetDone:
        raise RuntimeError("STEP write failed")


if __name__ == "__main__":
    write(sys.argv[1] if len(sys.argv) > 1 else "test_composite.step")
    print("written")
