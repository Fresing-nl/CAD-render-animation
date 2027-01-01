"""Replace the trim at the actual armrest mounting, even on a door already open."""
import numpy as np
from . import linings
from ._front import FABRIC, SEAM, finish, fitting
from .driver_controls import box


def card(key, label, build, soft=False):
    fields = (FABRIC, SEAM) if soft else (finish("plastic metal skin", "pebble", "panel", label="Door panel"),)
    return fitting("linings", key, label, make, fields, ("skin", "openings"), door_trim=build)


def make(v):
    # Wall infill remains on the body while the trim is picked up by the door.
    v = v.at(v.level, v.split)
    v.accent = v._got.get("panel") or v.material
    return linings.make(v, "work")


def switches(ps, depth):
    ps.append(box("SWITCH LEDGE", "black", (0, -depth/2, 0), (442, depth, 62), 19, 3))
    ps.append(box("SWITCH PLATE", "bezel", (121, -depth*.55, 31), (137, 44, 7), 3))
    for k in range(4):
        ps.append(box("WINDOW SWITCH", "grey", (78+29*k, -depth*.55, 37), (23, 33, 8), 3, 2))


def pocket(ps, mat):
    ps.extend([box("POCKET FLOOR", mat, (0, -36, -245), (380, 72, 12), 5, 2),
               box("POCKET WALL", mat, (0, -73, -188), (380, 12, 126), 5, 2),
               box("POCKET EDGE", "black", (0, -73, -125), (380, 14, 9), 4, 2)])
    for s in (-1, 1):
        ps.append(box("POCKET RETURN", mat, (s*184, -38, -188), (12, 74, 126), 5, 2))


def trim(st):
    ps = [box("DOOR CARD", "black", (0, 5, -69), (475, 14, 388), 6, 3)]
    st.part.door_trim(ps, st.v)
    return ps


def replace_trim(parts, st):
    old = ("DOOR ARM REST", "DOOR SWITCHES", "DOOR POCKET", "DOOR PULL", "DOOR LINING ARM",
           "DOOR LINING PULL", "DOOR LINING POCKET", "DOOR LINING SPEAKER")
    out = []
    for p in parts:
        if not p.name.startswith(old):
            out.append(p)
        elif p.name == "DOOR ARM REST" or (p.name == "DOOR LINING ARM" and p.mat == "dark"):
            # Principal long axis follows the door leaf. Fix its sign from the hinge side.
            along = np.linalg.eigh(np.cov(p.V[:, :2].T))[1][:, -1]
            along *= np.sign(along[0])
            x, y = along
            s = 1 if p.node.endswith("l") else -1
            R = np.array(((x, -s*y, 0), (y, s*x, 0), (0, 0, 1)))
            centre = (p.V.min(0)+p.V.max(0))/2 + R[:, 1]*.030
            ps = trim(st)
            out.extend(q.moved(R, centre, node=p.node) for q in ps)
    return out
