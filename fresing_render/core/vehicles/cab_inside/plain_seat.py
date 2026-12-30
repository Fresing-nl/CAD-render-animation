"""A plain seat for the driver and the passenger, in two sizes (task 1017a: it shows a family). Cushion, back, head rest and base keep their real size; what differs between cabs is the
height of the hip over the floor – the base grows – and how far the back may lean. A narrow cab gets the narrow seat.
"""
from __future__ import annotations

import math

import numpy as np

from ..cab_room import Inner
from ..kit import Model, Part, box_cage, rbox, smooth, thinned, tris, tube, vertex_normals

CUSHION = .13                                                          # its thickness; the hip lies .09 over it, pressed in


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
    wide = .44 if "narrow" in v._module.id else .54
    top = v.hip_high - .09                                             # the cushion's upper side
    level = v.pick(2, 1, 0)
    lean = math.radians(min(14.0, max(4.0, (v.back - .22) * 90)))       # it leans as far as there is room
    base = top - CUSHION
    foot = min(wide - .10, 2 * v.foot)                                  # beside the engine tunnel: a narrow cab gets a narrow foot
    thick = .10 if "narrow" in v._module.id else .13
    out = [pad("SEAT CUSHION", (.54, wide, CUSHION), (.17, 0, base + CUSHION / 2), -.09, .016, level),
           pad("SEAT BACK", (thick, wide - .02, .70), (-.085 - .28 * math.sin(lean), 0, top + .27 * math.cos(lean)), -lean, 0, level, (3, 5, 5)),
           pad("SEAT HEAD REST", (.09, .28, .19), (-.085 - .72 * math.sin(lean), 0, top + .74 * math.cos(lean)), -lean, 0, level)]
    if v.near:
        for y in (.07, -.07):
            a = np.array([-.085 - .56 * math.sin(lean), y, top + .56 * math.cos(lean)])
            out.append(tube("SEAT ROD", "steel", [a, a + [-.12 * math.sin(lean), 0, .12 * math.cos(lean)]], .007, 8))
    # the base: a foot on the floor, a bellows of plain rings that repeats, a frame under the cushion
    out += [rbox("SEAT FOOT", "dark", (.46, foot, .035), (.12, 0, .0175), .008, 1), rbox("SEAT FRAME", "dark", (.48, foot, .035), (.14, 0, base - .010), .010, 1)]
    a, b = .035, base - .035
    n = max(1, round((b - a) / .035)) if v.near else 1
    for k in range(n):
        h = (b - a) / n
        out.append(rbox("SEAT BELLOWS", "rubber", (.36, max(.10, foot - .08), h * 1.02), (.12, 0, a + h * (k + .5)), h * .42, v.pick(2, 1, 0)))
    if v.near:
        out.append(rbox("SEAT LEVER", "black", (.12, .018, .022), (.28, wide / 2 - .012, base + .01), .006, 1))
    if not v.close:
        out = [thinned(p, .5) if len(p.T) > 200 else p for p in out]
    return Model(out)


ASKS = ("hip_high", "back", "foot")
MODULES = tuple(Inner(f"plain_seat{who}{size}", f"Plain seat{', narrow' if size else ''}", make, slot=slot, family="plain_seat", wide=(w, 9.0), deep=(d, 9.0), high=(h, 9.0), asks=ASKS, weight=.5)
                for slot, who in (("in_driver_seat", ""), ("in_passenger_seat", "_passenger")) for size, w, d, h in (("", .60, .64, 1.20), ("_narrow", .48, .56, 1.17)))
