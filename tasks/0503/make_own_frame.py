"""Study 0503 – an invented own item: a spreader FRAME (3.0 x 2.0 m, box sections, 4 top + 4 bottom padeyes) written as
STEP + its library file, the way a user's own item sits in the library folder "Lifting equipment". Invented, not a
maker's product.

    ~/venv/bin/python make_own_frame.py <folder>
"""
import json
import os
import sys

from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer


def box(x0, y0, z0, dx, dy, dz):
    return BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), dx, dy, dz).Shape()


def hollow(x0, y0, z0, dx, dy, dz, t):
    """A box section (mm) along its longest side, wall t."""
    outer = box(x0, y0, z0, dx, dy, dz)
    if dx >= dy:
        inner = box(x0 - 1, y0 + t, z0 + t, dx + 2, dy - 2 * t, dz - 2 * t)
    else:
        inner = box(x0 + t, y0 - 1, z0 + t, dx - 2 * t, dy + 2, dz - 2 * t)
    return BRepAlgoAPI_Cut(outer, inner).Shape()


def padeye(x, y, z, up, along_x=True):
    """A plate 20 mm thick with a Ø50 hole; up = +1 above the frame, -1 below."""
    h = 160
    if along_x:
        p = box(x - 80, y - 10, z if up > 0 else z - h, 160, 20, h)
        hole = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, y - 20, z + up * 100), gp_Dir(0, 1, 0)), 25, 40).Shape()
    else:
        p = box(x - 10, y - 80, z if up > 0 else z - h, 20, 160, h)
        hole = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x - 20, y, z + up * 100), gp_Dir(1, 0, 0)), 25, 40).Shape()
    return BRepAlgoAPI_Cut(p, hole).Shape()


def frame():
    L, B, H, T = 3000.0, 2000.0, 200.0, 10.0
    s = hollow(-L / 2, -B / 2, 0, L, 200, H, T)
    for part in (hollow(-L / 2, B / 2 - 200, 0, L, 200, H, T), hollow(-L / 2, -B / 2 + 200, 0, 200, B - 400, H, T),
                 hollow(L / 2 - 200, -B / 2 + 200, 0, 200, B - 400, H, T), hollow(-100, -B / 2 + 200, 0, 200, B - 400, H, T)):
        s = BRepAlgoAPI_Fuse(s, part).Shape()
    for x in (-1300.0, 1300.0):
        for y in (-900.0, 900.0):
            s = BRepAlgoAPI_Fuse(s, padeye(x, y, H, +1, along_x=False)).Shape()
            s = BRepAlgoAPI_Fuse(s, padeye(x, y, 0.0, -1, along_x=True)).Shape()
    return s


def main(folder):
    name = "Spreader frame 3x2 (invented)"
    d = os.path.join(folder, name)
    os.makedirs(d, exist_ok=True)
    w = STEPControl_Writer()
    w.Transfer(frame(), STEPControl_AsIs)
    assert w.Write(os.path.join(d, name + ".step")) == IFSelect_RetDone
    json.dump({"format": "fresing-lifting-equipment", "format_version": "1.1", "kind": "spreader", "name": name,
               "units": {"mass": "kg", "length": "m"}, "mass": 640.0, "wll": 12.0,
               "rigging": {"top": [[-1.3, -0.9, 0.3], [1.3, -0.9, 0.3], [1.3, 0.9, 0.3], [-1.3, 0.9, 0.3]],
                           "bottom": [[-1.3, -0.9, -0.1], [1.3, -0.9, -0.1], [1.3, 0.9, -0.1], [-1.3, 0.9, -0.1]]},
               "source": "invented for study 0503"}, open(os.path.join(d, name + ".json"), "w"), indent=1)
    print(os.path.join(d, name + ".step"), os.path.getsize(os.path.join(d, name + ".step")))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "own_item")
