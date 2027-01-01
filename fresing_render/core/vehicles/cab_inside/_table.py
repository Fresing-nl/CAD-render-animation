"""Dash brackets are on the passenger side. All movement is in metres
or degrees relative to the installed hinge, including right drive.
"""
import numpy as np
from ..kit import plate, rbox, rect, tube


def top(v, x, y, z, width, length, thick, node="body", contour=False):
    a, b = x-length/2, y-width/2
    path = rect(a, b, a+length, b+width, .028, 6)
    if contour:
        path = [(u-.063*((w-y)/(.5*width))**2 if u > x else u, w) for u, w in path]
    return [plate("TABLE TOP", v.material, path, np.eye(3), z, z+thick, .002, node),
            tube("TABLE BINDING", "cab_smooth", [(u, w, z+thick/2) for u, w in path], .005, 8, node, closed=True),
            rbox("DESK MAT", "cab_felt", (length-.118, width-.059, .004),
                 (x-.028, y, z+thick+.002), .002, 2, node)]


def brackets(y, width, z):
    out = []
    for s in (-1, 1):
        a = y+s*(min(width/2-.055, .155))
        out.append(rbox("DASH FOOT", "black", (.044, .05, .01), (.041, a, .006), .004, 2))
        out.append(rbox("TABLE RISER", "alu", (.024, .031, z-.009), (.041, a, (z+.009)/2), .006, 2))
    return out
