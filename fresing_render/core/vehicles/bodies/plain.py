"""Bodies as plain shapes of the right size (task 0883a; 0883h makes the real ones): a flat bed, a tipper. x = 0 the front
wall, z = 0 the frame's upper edge; ``v.length`` = the body's length."""
from __future__ import annotations

import numpy as np

from ..chassis._kit import Bench, markers
from ..kit import rbox
from ..truck_frame import Body, Number

SUB = .10                                   # the body's own frame on the truck's (the Volvo sheets count with 100 mm)


def flat_make(v):
    b, L, w, h = Bench(v), v.length, v.width or 2.55, v.side_height or .40
    z = SUB + .14
    b.block("BED FLOOR", "plywood", (L - .04, w - .06, .03), (-L / 2, 0, z), .004, 1)
    b.pair([rbox("BED FRAME", "chassis", (L, .05, .14), (-L / 2, w / 2 - .03, z - .06), .008, 1)])
    b.block("HEADBOARD", "alu", (.05, w, .95), (-.03, 0, z + .47), .01, 1)
    if h > .01:
        n = max(1, round(L / 2.4))
        parts = []
        for k in range(n):
            parts.append(rbox("DROP SIDE", "alu", (L / n - .05, .03, h), (-L * (k + .5) / n, w / 2 - .02, z + h / 2), .008, 1))
        b.pair(parts)
        b.block("DROP SIDE", "alu", (.03, w - .04, h), (-L + .02, 0, z + h / 2), .008, 1)
    markers(b, np.linspace(-.5, -L + .6, max(2, int(np.ceil(L / 3)))), w / 2 - .002, z - .06, 4)
    b.boxes = [((L, w, .15 + h), (-L / 2, 0, z - .1 + (.15 + h) / 2)), ((.06, w, .95), (-.03, 0, z + .47))]
    return b.done(1)


def tip_make(v):
    b, L, h, w = Bench(v), v.length, v.height or 1.0, 2.50
    z = SUB + .16
    b.block("TIPPER FLOOR", "body", (L, w - .3, .06), (-L / 2, 0, z), .01, 1)
    b.pair([rbox("TIPPER SIDE", "body", (L, .06, h), (-L / 2, w / 2 - .03, z + h / 2), .015, 1)] + [rbox("TIPPER RIB", "body", (.09, .05, h), (float(x), w / 2 + .01, z + h / 2), .01, 1) for x in np.linspace(-.3, -L + .3, max(3, round(L)))])
    b.block("TIPPER FRONT", "body", (.06, w, h + .2), (-.03, 0, z + h / 2 + .1), .015, 1)
    b.block("TIPPER CANOPY", "body", (.55, w, .05), (.22, 0, z + h + .2), .01, 1)
    b.block("TIPPER TAILGATE", "body", (.06, w, h), (-L + .03, 0, z + h / 2), .015, 1)
    b.rail("TIPPER RAM", "steel", [(-.35, 0, -.25), (-.30, 0, z)], .10, 14)
    markers(b, np.linspace(-.5, -L + .6, max(2, int(np.ceil(L / 3)))), w / 2 + .03, z + .06, 4)
    b.boxes = [((L, w, h), (-L / 2, 0, z + h / 2))]
    return b.done(1)


REAR = {"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}
MODULES = (
    Body("flat", "Flat bed", flat_make, weight=4, fields=(Number("side_height", "Drop sides", 0.0, 1.0, .1), Number("width", "Width", 2.30, 3.50, .05)), length=(3.0, 9.6, .05, 6.2),
         high=lambda v: SUB + 1.09, width=lambda v: v.width or 2.55, gives=("floor", "open"), mass=lambda v: .25 + .17 * v.bed, asks=("bed",), usual=REAR),
    Body("tipper", "Tipper", tip_make, weight=3, fields=(Number("height", "Side height", .6, 1.6, .1),), length=(3.6, 7.2, .05, 5.0), high=lambda v: SUB + .4 + (v.height or 1.0),
         gives=("open", "tips"), mass=lambda v: .9 + .35 * v.bed, least=lambda v: 6.0, asks=("bed",), usual={"rear": ("lamps", "underrun")}),
)
