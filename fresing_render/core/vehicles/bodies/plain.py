"""Bodies as plain shapes of the right size (task 0883a; 0883g, h and i make the real ones): a box, a flat bed, a tipper. x = 0 the front
wall, z = 0 the frame's upper edge; ``v.length`` = the body's length."""
from __future__ import annotations

import numpy as np

from .. import contour
from ..chassis._kit import Bench, markers
from ..kit import rbox, tube
from ..parts import lamp_box
from ..truck_frame import Body, Number

SUB = .10                                   # the body's own frame on the truck's (the Volvo sheets count with 100 mm)


def box_make(v):
    b, L, h, w = Bench(v), v.length, v.height or 2.40, 2.55
    z0, top = SUB, SUB + h
    b.block("BOX WALL", "body", (L - .06, w - .02, h - .06), (-L / 2, 0, z0 + h / 2), .012, 2)
    f = .075
    b.pair([rbox("BOX FRAME", "alu", (L, .06, f), (-L / 2, w / 2 - .028, z), .012, 1) for z in (z0 + f / 2, top - f / 2)]
           + [rbox("BOX POST", "alu", (.10, .10, h), (x, w / 2 - .047, z0 + h / 2), .03, 1) for x in (-.05, -L + .05)])
    n0 = len(b.out)
    b.pair([rbox("BOX DOOR", "body", (.03, w / 2 - .115, h - .17), (-L - .006, w / 4 - .05, z0 + h / 2), .008, 1)]
           + [tube("LOCK BAR", "steel", [(-L - .045, y, z0 + .05), (-L - .045, y, top - .05)], .014, 8 if v.near else 4) for y in (.16, .52)])
    for p in b.out[n0:]:
        p.zone = 2 if p.name == "BOX DOOR" else 1
    b.add(rbox("UNDERRUN", "chassis", (.05, w - .3, .09), (-L + .2, 0, z0 - .05), .004, 1))
    for x in np.arange(-L + .4, -.3, .62) if v.near else ():
        b.add(rbox("CROSS BEARER", "chassis", (.05, w - .15, .09), (float(x), 0, z0 - .05), .004, 1))
    corners(b, L, w, top)
    markers(b, np.linspace(-.5, -L + .6, max(2, int(np.ceil(L / 3)))), w / 2 + .002, z0 + .035, 4)
    tapes(b, L, w, z0, top)
    b.boxes = [((L, w, h), (-L / 2, 0, z0 + h / 2))]
    b.logo = [(s, -L / 2, z0 + h / 2 + .1, min(4.6, .72 * L), min(1.5, .55 * h), w / 2 - .0085) for s in (1, -1)]
    return b.done(1)


def corners(b, L, w, top):
    for nm, kind, x, mat, a in (("outline_rear", "outline_rear", -L - .005, "lens_red", -1), ("outline_box", "outline_front", .005, "lens_white", 1)):
        b.lamp("END MARKER", nm + ".L", kind, (.03, .05, .10), (x, w / 2 - .05, top - .05), (a, 0, 0), .008, mat, both=True)


def tapes(b, L, w, z0, top):
    """Contour tape: a line and two corners on the sides, all round at the rear (``contour.py``)."""
    how = [("tape_side", "tape_white", (dx, .002, dz), (x, w / 2 - .009, z), (0, 1, 0)) for x, z, dx, dz in contour.side(-L + .15, -.15, z0 + .16, top - .12)]
    how += [("tape_rear", "tape_red", (.002, dy, dz), (-L - .0225, y, z), (-1, 0, 0)) for y, z, dy, dz in contour.rear(w / 2 - .125, z0 + .13, top - .10)]
    for k, (nm, kind, size, at, aim) in enumerate(how):
        p, q = lamp_box("CONTOUR TAPE", f"{nm}{k or ''}.L", kind, size, at, aim, 0, "lens_white" if kind == "tape_white" else "lens_red")
        b.pair([p], [q])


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
    b.pair([rbox("TIPPER SIDE", "body", (L, .06, h), (-L / 2, w / 2 - .03, z + h / 2), .015, 1)] + [rbox("TIPPER RIB", "body", (.09, .05, h), (float(x), w / 2, z + h / 2), .01, 1) for x in np.linspace(-.3, -L + .3, max(3, round(L)))])
    b.block("TIPPER FRONT", "body", (.06, w, h + .2), (-.03, 0, z + h / 2 + .1), .015, 1)
    b.block("TIPPER TAILGATE", "body", (.06, w, h), (-L + .03, 0, z + h / 2), .015, 1)
    b.rail("TIPPER RAM", "steel", [(-.35, 0, -.25), (-.30, 0, z)], .10, 14)
    markers(b, np.linspace(-.5, -L + .6, max(2, int(np.ceil(L / 3)))), w / 2 + .03, z + .06, 4)
    b.boxes = [((L, w, h), (-L / 2, 0, z + h / 2))]
    return b.done(1)


REAR = {"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}
MODULES = (
    Body("box", "Box", box_make, weight=4, fields=(Number("height", "Height", 2.0, 3.0, .05),), length=(3.6, 9.6, .05, 6.2), high=lambda v: SUB + (v.height or 2.40),
         gives=("floor", "closed"), mass=lambda v: .45 + .22 * v.bed, asks=("bed",), usual=REAR),
    Body("flat", "Flat bed", flat_make, weight=4, fields=(Number("side_height", "Drop sides", 0.0, 1.0, .1), Number("width", "Width", 2.30, 3.50, .05)), length=(3.0, 9.6, .05, 6.2),
         high=lambda v: SUB + 1.09, width=lambda v: v.width or 2.55, gives=("floor", "open"), mass=lambda v: .25 + .17 * v.bed, asks=("bed",), usual=REAR),
    Body("tipper", "Tipper", tip_make, weight=3, fields=(Number("height", "Side height", .6, 1.6, .1),), length=(3.6, 7.2, .05, 5.0), high=lambda v: SUB + .4 + (v.height or 1.0),
         gives=("open", "tips"), mass=lambda v: .9 + .35 * v.bed, least=lambda v: 6.0, asks=("bed",), usual={"rear": ("lamps", "underrun")}),
)
