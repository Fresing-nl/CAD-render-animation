"""Lining clipped to the rear bow. Leave the old cab's rear window open."""
import math

import numpy as np

from ...lamps import Lamp
from ..kit import Model, box_cage, part, rbox, tris, tube
from .sleeper import finish, screw, sets


def padded(out, w, low, high, cloth, show):
    # Rows of buttons pull down the intersections of the diagonal seams.
    cols, rows = round(w/.19), max(1, round((high-low)/.115))

    def face(i, j, k):
        a, b = j/8, k/4
        relief = abs(math.sin(math.pi*(a+b/2))*math.sin(math.pi*(a-b/2)))
        return (.013+i*(.005+.012*relief), w*(a/cols-.5), low+(high-low)*b/rows)
    if show:
        V, F, _ = box_cage(2, 8*cols+1, 4*rows+1, face)
        out.append(part("BUTTONED LINING", cloth, V, tris(F), 55))
        for row in range(1, rows):
            for col in range(1, cols+row%2):
                _, y, z = face(1, 8*col-4*(row%2), row*4)
                out.append(tube("COVERED BUTTON", "bunk_ivory", [(.017, y, z), (.024, y, z)], .007, 8))
    else:
        for i in range(3):
            out.append(rbox("UPHOLSTERED PANEL", cloth, (.013, w/3-.004, high-low),
                            (.0195, (i-1)*w/3, (high+low)/2), .006, 2))


def make(v, trim):
    cloth, shell, edge, pull = finish(v, trim)
    w = v.wide-.18
    start, stop = v.tunnel_high+.012, v.high-.094
    out, lamps = [], []
    zs, xs = zip(*v.wall)

    def panel(a, b, low, high):
        # The back of the lining follows the pressed wall. Its front carries the berth brackets.
        def point(i, j, k):
            z = low+(high-low)*k/8
            return (.013 if i else max(-.098, np.interp(z, zs, xs)+.004), (a, b)[j], z)
        V, F, _ = box_cage(2, 2, 9, point)
        out.append(part("BACK LINING", "headliner" if trim != "work" else "van_trim", V, tris(F)))
        for y in (a+.04, b-.04):
            for z in (low+.024, high-.024):
                out.append(tube("LINING CLIP", shell, [(.013, y, z), (.016, y, z)], .008, 10))
    if v.openings:
        yz = np.array([p for _, ring in v.openings for p in ring])
        a, low = yz.min(0)-.02
        b, high = yz.max(0)+.02
        panel(-w/2, w/2, start, low)
        panel(-w/2, a, low, stop)
        panel(b, w/2, low, stop)
        panel(a, b, high, stop)
    else:
        panel(-w/2, w/2, start, stop)
        low = (v.base+.15 if v.base else .32)+.096
        high = min(stop-.045, low+.52)
        padded(out, w-.07, low, high, cloth if trim != "work" or v.colour != "set" else "trim", trim == "show")
        # A soft, bound magazine pocket with a slightly stretched opening.
        mid = low+.14
        out.append(rbox("WALL POCKET", cloth, (.024, .576, .16), (.035, 0, mid), .008, 2))
        out.append(tube("POCKET WELT", edge, [(.047, y, mid+.078-.018*(1-(y/.28)**2))
                         for y in np.linspace(-.28, .28, 17)], .005, 8))
        for y in (-.269, .269):
            out += screw(.047, y, mid+.047)
        if v.base:
            y, z = v.hand*(w/2-.286), low+.174
            out.append(rbox("BEDSIDE CONSOLE", "interior", (.03, .176, .094), (.038, y, z), .011, 2))
            for side in (-1, 1):
                out.extend(screw(.053, y+.073*side, z))
            for i in (-1, 0, 1):
                out.append(rbox("BED KEY", "black", (.009, .032, .027), (.056, y+.04*i, z), .004, 2))
                out.append(rbox("KEY MARK", "rail_linen", (.001, .011, .002), (.061, y+.04*i, z+.005), 0, 0))
            out.append(rbox("KEY MARK", "rail_linen", (.001, .002, .011), (.061, y+.04, z+.005), 0, 0))
            out.append(tube("CONTROL LED", "mark_green", [(.060, y, z-.006), (.061, y, z-.006)], .002, 8))
            out.append(rbox("READING LIGHT FOOT", pull, (.028, .038, .046), (.037, y, z+.094), .006, 1))
            out.append(tube("READING LIGHT NECK", "vinyl",
                            [(.045, y, z+.11), (.054, y, z+.188), (.057, y-v.hand*.06, z+.224),
                             (.06, y-v.hand*.105, z+.207)], .006, 9, spline=5))
            y -= v.hand*.105
            out.append(tube("READING LIGHT", "black", [(.06, y, z+.21), (.06, y, z+.18)], [.013, .020], 16))
            out.append(tube("READING LENS", "white_lamp", [(.06, y, z+.18), (.06, y, z+.176)], .016, 16))
            out[-1].lamp = "reading:lens"
            lamps.append(Lamp("reading", "cab", (.06, y, z+.176), (0, 0, -1), .032, .032))
    return Model(out, lamps=lamps)


MODULES = tuple(sets("in_back_wall", make, ("wall", "openings", "base", "hand", "tunnel_high")))
