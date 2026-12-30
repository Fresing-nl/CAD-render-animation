"""A plain driver's seat in two sizes (task 1017a: it shows a family). Cushion, back, head rest and base keep their real size; what differs between cabs is the
height of the hip over the floor – the base grows – and how far the back may lean. A narrow cab gets the narrow seat.
"""
from __future__ import annotations

import math

import numpy as np

from ..cab_room import Inner
from ..kit import Model, Part, box_cage, rbox, smooth, thinned, tris, tube, vertex_normals

CUSHION = .16                                                          # its thickness; the hip lies .09 over it, pressed in


def pad(name, size, at, lean=0.0, dish=.0, level=1, n=(4, 5, 3)):
    L, W, H = size

    def pos(i, j, k):
        x, y, z = i / (n[0] - 1) - .5, j / (n[1] - 1) - .5, k / (n[2] - 1) - .5
        return x * L, y * W, z * H - dish * (1 - (2 * y) ** 2) * (k == n[2] - 1)
    V, F, _ = box_cage(*n, pos)
    V, F = smooth(V, F, level)
    c, s = math.cos(lean), math.sin(lean)
    V = V @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]).T + at
    T = tris(F)
    return Part(name, "seat", V, T, vertex_normals(V, T))


def make(v):
    wide = {"plain_seat": .54, "plain_seat_narrow": .44}[v._module.id]
    top = v.hip_high - .09                                             # the cushion's upper side
    level = v.pick(2, 1, 0)
    lean = math.radians(min(14.0, max(4.0, (v.back - .22) * 90)))       # it leans as far as there is room
    base = top - CUSHION
    out = [pad("SEAT CUSHION", (.54, wide, CUSHION), (.17, 0, base + CUSHION / 2), -.09, .016, level),
           pad("SEAT BACK", (.13, wide - .02, .60), (-.10 - .30 * math.sin(lean), 0, top + .30 * math.cos(lean)), -lean, 0, level, (3, 5, 5)),
           pad("SEAT HEAD REST", (.10, .28, .19), (-.10 - .72 * math.sin(lean), 0, top + .74 * math.cos(lean)), -lean, 0, level)]
    if v.near:
        for y in (.07, -.07):
            a = np.array([-.10 - .56 * math.sin(lean), y, top + .56 * math.cos(lean)])
            out.append(tube("SEAT ROD", "steel", [a, a + [-.12 * math.sin(lean), 0, .12 * math.cos(lean)]], .007, 8))
    # the base: a foot on the floor, a bellows of plain rings that repeats, a frame under the cushion
    out += [rbox("SEAT FOOT", "dark", (.46, wide - .10, .035), (.12, 0, .0175), .008, 1), rbox("SEAT FRAME", "dark", (.48, wide - .06, .045), (.14, 0, base - .015), .010, 1)]
    a, b = .035, base - .035
    n = max(1, round((b - a) / .035)) if v.near else 1
    for k in range(n):
        h = (b - a) / n
        out.append(rbox("SEAT BELLOWS", "rubber", (.36, wide - .18, h * 1.02), (.12, 0, a + h * (k + .5)), h * .42, v.pick(2, 1, 0)))
    if v.near:
        out.append(rbox("SEAT LEVER", "black", (.12, .018, .022), (.28, wide / 2 - .012, base + .01), .006, 1))
    if not v.close:
        out = [thinned(p, .5) if len(p.T) > 200 else p for p in out]
    return Model(out)


ASKS = ("hip_high", "back")
MODULES = (Inner("plain_seat", "Plain seat", make, slot="in_driver_seat", family="plain_seat", wide=(.60, 9.0), deep=(.70, 9.0), high=(1.20, 9.0), asks=ASKS, weight=.5),
           Inner("plain_seat_narrow", "Plain seat, narrow", make, slot="in_driver_seat", family="plain_seat", wide=(.48, 9.0), deep=(.64, 9.0), high=(1.12, 9.0), asks=ASKS, weight=.5))
