"""Doors (task 0888a; drawn as glass leaves in frames by 0888b). The leaves are parts of their own (``leaf_a``, ``leaf_b``) with a hinge; f makes how each kind really moves."""
from __future__ import annotations

import numpy as np

from ..bus_frame import Door
from ..bus_kit import SKIRT, Tile, box, circle
from ..kit import Door as Hinge
from ..parts import opened
from ..van_kit import through
from ._kit import flat, rbox

IN = .014                               # metres the leaves lie behind the bus's face
FRAME = .046                            # … a leaf's frame is wide


def leaf(b, node, a, c, z0, z1, seal, near):
    """One leaf from a back to c: a pane all over it, black where the frame is; ``seal`` = the edge (a or c) that meets the other leaf or the frame."""
    v = b.v
    e = .003 if near else 0
    whole = box(a - e, c + e, z0 + .006, z1 - .006, .012, 2)
    clear = box(a - e - FRAME, c + e + FRAME, z0 + .085, z1 - .055, .055)
    b.sheet("DOOR GLASS", "tint" if v.sweep else "pane", clear, -IN, gap=0, lip=False, node=node)
    b.sheet("DOOR EDGE", "gloss", whole, -IN, [clear], 0, .004, .022, node)
    if not near:
        return
    b.sheet("DOOR FRAME", "black", whole, -IN - .034, [clear], 0, lip=False, node=node, look=-1)              # its inner side
    y, way = v.half - IN - .012, 1 if seal == a else -1
    b.add(rbox("DOOR SEAL", "rubber", (.012, .030, z1 - z0 - .03), (seal + way * -.0035, y, (z0 + z1) / 2), .004 if v.close else 0, v.pick(1, 0, 0), node=node))
    for z, h in ((z0 + .012, .020), (z1 - .010, .014)):
        b.add(rbox("DOOR SEAL", "rubber", (a - c - .03, .026, h), ((a + c) / 2, y, z), .003 if v.close else 0, v.pick(1, 0, 0), node=node))
    if v.close:
        m = a if seal == c else c                                     # the edge it hangs on
        w = -1 if m == a else 1
        x = m + w * .090
        b.rail("GRAB BAR", "alu", [(x, v.half - .055, z0 + .62), (x + w * .01, v.half - .105, z0 + .66), (x + w * .01, v.half - .105, z0 + 1.58), (x, v.half - .055, z0 + 1.62)], .0145, 10)
        b.out[-1].node = node
        x = seal - way * .024                                         # a round button on the leaf's edge
        for mat, r, out in (("black", .021, .004), ("lens_amber", .014, .007)):
            b.sheet("DOOR BUTTON", mat, circle(x, z0 + .98, r, 18), -IN + out, gap=0, r=.002, depth=.006, node=node)


def smooth_leaf(b, node, a, c, z0, z1):
    """The second door of a coach: a leaf like the panel beside it, flush, with a handle let in."""
    v = b.v
    b.sheet("DOOR LEAF", "body", box(a, c, z0, z1, .010, 2), 0, node=node, bow=.0012)
    if b.near:
        b.sheet("DOOR FRAME", "black", box(a, c, z0, z1, .010, 2), -.034, gap=.01, lip=False, node=node)
        b.sheet("DOOR FRAME", "interior", box(a, c, z0, z1, .010, 2), -.036, gap=.01, lip=False, node=node, look=-1)
        m = c + .13
        b.sheet("DOOR HANDLE", "black", box(m + .065, m - .065, z0 + .70, z0 + .78, .012), .0015, gap=0, r=.002, depth=.004, node=node)


FEET = {"riveted": .860, "ribbed": 1.350, "coach": 1.050}               # how high the painted foot of a door goes where the bus has one


def dressed_foot(b, node, a, c, z0, line, fall=.30):
    """The lower part of a coach's front door: the bus's colour comes up to a line that falls to the front (``fall`` metres; 0 = level, as on old ones)."""
    w = a - c
    o = [(a - .004, line - fall), (c + .004, line)] if not b.near or not fall else through([(a - .004, line - .30), (a - .30 * w, line - .26), (a - .62 * w, line - .06), (c + .004, line)], .03)
    b.sheet("DOOR FOOT", "body", [*[tuple(q) for q in o], (c + .004, z0 + .012), (a - .004, z0 + .012)], -IN + .0022, gap=0, r=.002, depth=.006, node=node)


def door(kind):
    def make(v):
        b, L, F = Tile(v), v.length, .045
        smooth, coach = v.floor_z > 1.2 and v.z1 < 2.5, bool(v.sweep)
        x0, x1, z0, z1 = -F, -L + F, v.step, min(v.clear, v.z1 - .02)
        near = b.near
        # the frame: sill, header, posts – one black surround with depth
        if z0 - v.z0 > .10:
            b.sheet("DOOR SILL PANEL", SKIRT if v.z0 <= v.skirt + .001 else "body", box(0, -L, v.z0, z0, 0, 1), low=True)
        elif z0 - v.z0 > .004:
            b.sheet("DOOR SILL", "alu" if near else "black", box(0, -L, v.z0, z0, 0, 1), -.002, gap=.002, r=.002)
        head = "gloss" if v.z1 - z1 > .3 or v.z1 < 2.9 else "body"
        b.sheet("DOOR HEADER", head, box(0, -L, z1 + .012, v.z1, 0, 1))
        b.behind(0, -L, z1, v.z1 + .02)
        if near:
            for s, x in ((-1, -F / 2), (1, -L + F / 2)):
                b.add(rbox("DOOR FRAME", "black", (F - .004, .085, z1 - z0 + .012), (x, v.half - .0425 - .001, (z0 + z1) / 2 + .006), .004, 1))
                b.add(rbox("DOOR POST", "interior", (.055, .05, v.z1 - z0), (x + s * .008, v.half - .12, (z0 + v.z1) / 2), .008, 1))
            b.add(rbox("DOOR FRAME", "black", (L - .004, .085, .014), (-L / 2, v.half - .0435, z1 + .006), .003, 1))
            b.add(rbox("DOOR MOTOR", "interior", (L, .16, v.z1 - z1 - .02), (-L / 2, v.half - .12, (z1 + v.z1) / 2 + .01), .01, 1))
        else:
            b.sheet("DOOR FRAME", "black", box(0, x0, z0, z1 + .012, 0, 1)), b.sheet("DOOR FRAME", "black", box(x1, -L, z0, z1 + .012, 0, 1))
        deep = .30 if v.floor_z - z0 > .35 else 0                      # steps up to a floor that lies higher
        n = max(1, round((v.floor_z - z0) / .22)) if deep else 1
        for k in range(n):
            z = z0 + (v.floor_z - z0) * k / n if deep else v.floor_z
            y0, y1 = v.half - .03 - .28 * k, v.half - .03 - .28 * (k + 1) if k < n - 1 else .60
            if y0 - y1 > .01:
                b.add(rbox("DOOR STEP", "grey", (L - .04, y0 - y1, .03), (-L / 2, (y0 + y1) / 2, z - .015), 0, 0) if near else flat("DOOR STEP", "grey", [(0, y1, z), (0, y0, z), (-L, y0, z), (-L, y1, z)]))
                if near:
                    b.add(rbox("STEP EDGE", "reflex_amber", (L - 2 * F, .035, .004), (-L / 2, y0 - .030, z + .001), 0, 0))
        doors, m = {}, (x0 + x1) / 2
        parts = [("leaf_a", x0, m), ("leaf_b", m, x1)] if v.leaves == 2 else [("leaf_a", x0, x1)]
        for node, a, c in parts:
            if smooth:
                smooth_leaf(b, node, a, c, z0, z1)
            else:
                leaf(b, node, a, c, z0, z1, c if node == "leaf_a" else a, near)
            if coach and v.z1 > 2.5:
                dressed_foot(b, node, a, c, z0, 1.22)
            elif v.z1 > 1.95 and v.build in FEET:
                dressed_foot(b, node, a, c, z0, FEET[v.build], 0.0)
            hinge = a if node == "leaf_a" else c                       # it turns about its outer edge, or goes out and along the side
            way = 1 if node == "leaf_a" else -1
            if kind in ("swing_out", "plug"):
                b.doors[node] = Hinge((hinge, v.half, z0), "slide", ((way if v.leaves == 2 else -1) * (a - c - .02), .11, 0.0), "")       # (one leaf goes back: before it hangs the mirror)
            else:
                b.doors[node] = Hinge((hinge, v.half - .02, z0), "z", (85.0 if kind == "swing_in" else 78.0) * way, "")
            if near and kind in ("swing_in", "folding"):               # the pillar it turns with, its arms above and below
                x, y = hinge - way * .035, v.half - .105
                b.rail("DOOR PILLAR", "alu", [(x, y, z0 + .06), (x, y, z1 - .02)], .016, 12)
                for z in (z0 + .16, z1 - .07):
                    b.add(rbox("DOOR ARM", "black", (.24, .022, .030), (x - way * .11, y + .024, z), .006 if v.close else 0, v.pick(1, 0, 0), node=node))
        if v.close:                                                    # an eye over the door that sees who stands there
            b.add(rbox("DOOR SENSOR", "black", (.19, .030, .042), (-L / 2, v.half + .006, z1 + .048), .012, 2))
            b.sheet("DOOR SENSOR EYE", "gloss", np.asarray(circle(-L / 2 + .05, z1 + .048, .011, 14)), .0225, gap=0, lip=False)
        if v.open:
            b.out = opened(b.out, b.doors, {n: 1.0 for n in b.doors})
        return b.done()
    return make


ASKS = ("length", "z0", "z1", "half", "skirt", "leaves", "step", "clear", "open", "floor_z", "sweep", "build")
MODULES = (
    Door("swing_in", "Swing inwards", door("swing_in"), asks=ASKS, fits=("city", "regional"), weight=3),
    Door("swing_out", "Swing out along the side", door("swing_out"), asks=ASKS, weight=3),
    Door("plug", "Slide along the side", door("plug"), asks=ASKS, fits=("city", "regional"), weight=2),
    Door("folding", "Folding", door("folding"), asks=ASKS, fits=("old",), weight=2),
)
