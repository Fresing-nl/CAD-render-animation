"""What is put on a transporter for the road and the yard (task 0889a): line numbers, flags, boards, lamps, bars between coupled trains.

Own zero: where it stands on the bed's edge, z = 0 the bed's top, y = 0 the bed's outside; drawn for the left side.
"""
from __future__ import annotations

import math

import numpy as np

from ..spmt_frame import Mark
from ._kit import BED, FRAME, FRONT, SIDE, TOP, TYPES, Bench, circle, figure, knee, plate, rbox, rect, revolve, rounded, tube


def digit(v):
    """One figure of a line's number, on the front of a knee arm. Own zero: that pair's turntable, as the pair itself."""
    b, t = Bench(v), TYPES[v.type]
    a, c = np.array(knee(t)[2]), np.array(knee(t)[3])           # the slanted front plate: from its bend down to the hinge
    down = (c - a) / np.linalg.norm(c - a)
    m = a + (c - a) * .44 + np.array([-down[1], down[0]]) * .001
    for o in figure(str(v.n), .18):
        q = plate("LINE NUMBER", "white_lamp", np.stack([o[:, 0], o[:, 1]], 1), TOP, 0.0, .0015)
        X, Z = np.array([0, 1.0, 0]), np.array([-down[0], 0, -down[1]])           # reads from ahead: across = +y, up the plate
        q = q.moved(np.stack([X, Z, np.cross(X, Z)], 1), (m[0], v.off, m[1]))
        b.add(q)
    return b.done()


def flag(v):
    """A red flag on a rod in a magnet foot; it hangs a little in the wind."""
    b = Bench(v)
    b.add(revolve("FLAG FOOT", "black", [(0, .03), (.03, .03), (.045, .012), (.045, 0), (0, 0)], v.pick(18, 8, 5), "z").moved(t=(0, -.10, 0)), tube("FLAG ROD", "alu", [(0, -.10, .02), (0, -.10, .95)], .008, v.pick(8, 5, 4)))
    n, m = v.pick(14, 6, 2), v.pick(8, 3, 1)
    P = np.array([(-.012 - .42 * i / n, -.10 + .035 * math.sin(i / n * 7.5) * i / n, .93 - .38 * j / m - .10 * (i / n) ** 2 * (.5 + j / m)) for i in range(n + 1) for j in range(m + 1)])
    k = m + 1
    T = [t for i in range(n) for j in range(m) for t in ((i * k + j, i * k + j + 1, (i + 1) * k + j), (i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j))]
    from ..kit import part
    V, F = np.concatenate([P, P + [0, .0015, 0]]), np.concatenate([np.array(T), np.array(T)[:, ::-1] + len(P)])
    b.add(part("FLAG", "lens_red", V, F, 80))
    return b.done()


def board(v):
    """A marker board, red and white slanting, on the bed's corner."""
    b = Bench(v)
    b.add(plate("MARKER BOARD", "white_lamp", rect(-.44, .05, -.02, .47, .015, 2), FRONT, -.004, .004, .001 if v.close else 0))
    import manifold3d as m3
    from ..kit import cross, prism, solid
    face = cross(rect(-.435, .055, -.025, .465, .012, 2))
    for k in range(-3, 6, 2):
        s = face ^ cross([(-.44, .05 + .10 * k), (-.02, .05 + .10 * k + .42), (-.02, .05 + .10 * k + .52), (-.44, .05 + .10 * k + .10)])
        if not s.is_empty():
            for a in (-.0055, .004):
                b.add(solid("MARKER BOARD", "lens_red", prism(s, FRONT, a, a + .0015)))
    b.block("BOARD POST", "galv", (.03, .03, .10), (-.02, -.23, .02), 0, 0)
    return b.done()


def beacon(v):
    b = Bench(v)
    b.block("BEACON FOOT", "black", (.13, .13, .05), (0, -.12, .025), .01, 1)
    b.lamp("BEACON", "beacon_2", "beacon", (.11, .11, .13), (0, -.12, .115), (1, 0, 0), .03, "lens_amber")
    return b.done()


def night(v):
    """A small work lamp under the bed's edge that lights the wheels and the ground beside them."""
    b = Bench(v)
    b.lamp("NIGHT LAMP", "work_2", "work", (.11, .05, .035), (0, .018, -.05), (0, .55, -.84), .006, "white_lamp")
    b.block("NIGHT LAMP FOOT", "black", (.13, .012, .05), (0, .002, -.05), .003, 1)
    return b.done()


def bars(v):
    """Between two trains coupled side by side: short bars from edge beam to edge beam. y = 0 the middle of the gap."""
    b, t = Bench(v), TYPES[v.type]
    g, e = v.wide / 2, t.edge
    for z in (-.05, -e + .035):
        b.add(tube("SIDE BAR", FRAME, [(0, -g - .02, z), (0, g + .02, z)], .028, v.pick(16, 7, 4)))
        for y in (g - .03, -g + .03) if v.close else ():
            b.add(tube("SIDE BAR NUT", "steel", [(0, y - .014, z), (0, y + .014, z)], .042, 6))
    if v.near:
        b.block("SIDE BAR PLATE", FRAME, (.10, .02, e - .02), (0, g - .008, -e / 2), .003, 1)
        b.block("SIDE BAR PLATE", FRAME, (.10, .02, e - .02), (0, -g + .008, -e / 2), .003, 1)
    return b.done()


MODULES = (Mark("digit", "Line number", digit, asks=("type", "n", "off")), Mark("flags", "Red flags", flag), Mark("boards", "Marker boards", board), Mark("beacons", "Beacons", beacon), Mark("night", "Lamps along the bed", night),
           Mark("bars", "Side bars", bars, asks=("type", "wide")))
