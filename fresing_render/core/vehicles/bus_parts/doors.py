"""Plain doors (task 0888a). The leaves are parts of their own (``leaf_a``, ``leaf_b``) with a hinge; f makes how each kind really moves."""
from __future__ import annotations

from ..bus_frame import Door
from ..kit import Door as Hinge
from ..parts import opened
from ._kit import Wall, flat, rbox


def door(kind):
    def make(v):
        b, L, F = Wall(v), v.length, .05
        x0, x1, z0, z1 = -F, -L + F, v.step, min(v.clear, v.z1 - .02)
        b.wall("DOOR SILL PANEL", "body", 0, -L, v.z0, z0)
        b.wall("DOOR HEADER", "gloss" if v.z1 - z1 > .3 or v.z1 < 2.9 else "body", 0, -L, z1, v.z1)
        for x in (0, -L + F):
            b.wall("DOOR FRAME", "black", x, x - F, z0, z1)
        deep = .30 if v.floor_z - z0 > .35 else 0                      # steps up to a floor that lies higher
        n = max(1, round((v.floor_z - z0) / .22)) if deep else 1
        for k in range(n):
            z = z0 + (v.floor_z - z0) * k / n if deep else v.floor_z
            y0, y1 = v.half - .03 - .28 * k, v.half - .03 - .28 * (k + 1) if k < n - 1 else .60
            if y0 - y1 > .01:
                b.add(rbox("DOOR STEP", "trim", (L - .04, y0 - y1, .03), (-L / 2, (y0 + y1) / 2, z - .015), 0, 0) if b.near else flat("DOOR STEP", "trim", [(0, y1, z), (0, y0, z), (-L, y0, z), (-L, y1, z)]))
        doors, m = {}, (x0 + x1) / 2
        parts = [("leaf_a", x0, m), ("leaf_b", m, x1)] if v.leaves == 2 else [("leaf_a", x0, x1)]
        for node, a, c in parts:
            e, i = .004 if b.near else 0, .014
            b.wall("DOOR GLASS", "glass", a - e - .035, c + e + .035, z0 + .06, z1 - .06, -i, .01, 0, node)
            for p, q, lo, hi in ((a - e, c + e, z0 + .005, z0 + .06), (a - e, c + e, z1 - .06, z1 - .005), (a - e, a - .035, z0 + .06, z1 - .06), (c + .035, c + e, z0 + .06, z1 - .06)):
                b.wall("DOOR EDGE", "black", p, q, lo, hi, -i + .001, .03, .002, node)
            if v.close:
                b.rail("GRAB BAR", "reflex_amber", [(a - .10, v.half - .10, z0 + .7), (a - .10, v.half - .10, z0 + 1.6)], .016, 10)
                b.out[-1].node = node
            hinge = a if node == "leaf_a" else c                       # it turns about its outer edge, or goes out and along the side
            way = 1 if node == "leaf_a" else -1
            if kind in ("swing_out", "plug"):
                b.doors[node] = Hinge((hinge, v.half, z0), "slide", ((way if v.leaves == 2 else -1) * (a - c - .02), .11, 0.0), "")       # (one leaf goes back: before it hangs the mirror)
            else:
                b.doors[node] = Hinge((hinge, v.half - .02, z0), "z", (85.0 if kind == "swing_in" else 78.0) * way, "")
        if v.open:
            b.out = opened(b.out, b.doors, {n: 1.0 for n in b.doors})
        return b.done()
    return make


ASKS = ("length", "z0", "z1", "half", "leaves", "step", "clear", "open", "floor_z")
MODULES = (
    Door("swing_in", "Swing inwards", door("swing_in"), asks=ASKS, fits=("city", "regional"), weight=3),
    Door("swing_out", "Swing out along the side", door("swing_out"), asks=ASKS, weight=3),
    Door("plug", "Slide along the side", door("plug"), asks=ASKS, fits=("city", "regional"), weight=2),
    Door("folding", "Folding", door("folding"), asks=ASKS, fits=("old",), weight=2),
)
