"""Bodies on a chassis van as plain shapes of the right size (task 0887a; 0887e makes the real ones): a flat bed, a box, a tipper. x = 0
the front wall, z = 0 the frame's upper edge; ``v.length`` = the body's length."""
from __future__ import annotations

import numpy as np

from ..chassis._kit import Bench, markers
from ..kit import rbox
from ..van_frame import Body, Number

SUB = .12                                   # what lies between the frame and the floor


def bed_make(v):
    b, L, w, h = Bench(v), v.length, v.width or 2.05, v.side_height or .40
    z = SUB
    b.block("BED FLOOR", "plywood", (L - .04, w - .06, .03), (-L / 2, 0, z), .004, 1)
    b.pair([rbox("BED FRAME", "chassis", (L, .05, .11), (-L / 2, w / 2 - .03, z - .05), .008, 1), rbox("DROP SIDE", "alu", (L - .06, .03, h), (-L / 2, w / 2 - .02, z + h / 2), .008, 1)])
    b.block("DROP SIDE", "alu", (.03, w - .04, h), (-L + .02, 0, z + h / 2), .008, 1)
    b.block("HEADBOARD", "alu", (.05, w, .80), (-.03, 0, z + .40), .01, 1)
    markers(b, np.linspace(-.4, -L + .5, 2), w / 2 - .002, z - .05, 4)
    b.boxes = [((L, w, .11 + h), (-L / 2, 0, z - .1 + (.11 + h) / 2)), ((.06, w, .80), (-.03, 0, z + .40))]
    return b.done(1)


def box_make(v):
    b, L, w, h = Bench(v), v.length, v.width or 2.10, v.height or 2.10
    z = SUB - .03 + h / 2
    b.block("BOX WALL", "body", (L - .03, w - .02, h - .04), (-L / 2, 0, z), .012, 2)
    b.pair([rbox("BOX FRAME", "alu", (L, .05, .06), (-L / 2, w / 2 - .024, z + s * (h / 2 - .03)), .012, 1) for s in (1, -1)]
           + [rbox("BOX POST", "alu", (.07, .07, h), (x, w / 2 - .034, z), .02, 1) for x in (-.035, -L + .035)])
    n = len(b.out)
    b.pair([rbox("BOX DOOR", "body", (.03, w / 2 - .08, h - .14), (-L - .006, w / 4 - .035, z), .008, 1)])
    for p in b.out[n:]:
        p.zone = 2
    markers(b, np.linspace(-.4, -L + .5, 2), w / 2 + .002, SUB, 4)
    b.boxes = [((L, w, h), (-L / 2, 0, z))]
    b.logo = [(s, -L / 2, z + .1, min(3.0, .72 * L), min(1.0, .5 * h), w / 2 - .0085) for s in (1, -1)]
    return b.done(1)


def tip_make(v):
    b, L, w, h = Bench(v), v.length, v.width or 2.05, v.side_height or .40
    z = SUB + .10
    b.block("TIPPER FLOOR", "steel", (L, w - .06, .05), (-L / 2, 0, z), .008, 1)
    b.pair([rbox("TIPPER SIDE", "body", (L, .04, h), (-L / 2, w / 2 - .02, z + h / 2), .008, 1), rbox("TIPPER FRAME", "chassis", (L - .2, .08, .10), (-L / 2, .38, z - .08), .008, 1)])
    b.block("TIPPER TAILGATE", "body", (.04, w, h), (-L + .02, 0, z + h / 2), .008, 1)
    b.block("HEADBOARD", "body", (.05, w, .95), (-.03, 0, z + .47), .01, 1)
    b.rail("TIPPER RAM", "stainless", [(-L * .45, 0, z - .18), (-L * .45, 0, z - .03)], .07, 14)
    markers(b, np.linspace(-.4, -L + .5, 2), w / 2 + .002, z, 4)
    b.boxes = [((L, w, h), (-L / 2, 0, z + h / 2)), ((.06, w, .95), (-.03, 0, z + .47))]
    return b.done(1)


REAR = {"at_rear": ("lamps",)}
WIDE = Number("width", "Width", 1.90, 2.30, .05)
SIDES = Number("side_height", "Drop sides", .30, .60, .10)
MODULES = (
    Body("flat", "Flat bed", bed_make, weight=4, fields=(SIDES, WIDE), length=(2.0, 4.5, .05, 3.2), high=lambda v: SUB + .80, width=lambda v: v.width or 2.05, gives=("floor", "open"),
         mass=lambda v: .12 + .07 * v.bed, least=lambda v: .5, asks=("bed",), usual=REAR, close=False),
    Body("box", "Box", box_make, weight=3, fields=(Number("height", "Height", 1.80, 2.50, .05), WIDE), length=(2.6, 5.0, .05, 4.1), high=lambda v: SUB - .03 + (v.height or 2.10), width=lambda v: v.width or 2.10,
         gives=("floor", "closed"), mass=lambda v: .15 + .11 * v.bed, least=lambda v: .4, asks=("bed",), usual=REAR, close=False),
    Body("tipper", "Tipper", tip_make, weight=3, fields=(SIDES, WIDE), length=(2.0, 3.9, .05, 3.0), high=lambda v: SUB + .10 + .95, width=lambda v: v.width or 2.05, gives=("open", "tips"),
         mass=lambda v: .25 + .13 * v.bed, least=lambda v: .5, asks=("bed",), usual=REAR, close=False),
)
