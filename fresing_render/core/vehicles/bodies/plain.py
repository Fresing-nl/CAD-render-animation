"""A body as a plain shape of the right size (task 0883a; 0883g makes the real one): a box. x = 0 the front
wall, z = 0 the frame's upper edge; ``v.length`` = the body's length."""
from __future__ import annotations

import numpy as np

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
    tapes(b, L, w, z0)
    b.boxes = [((L, w, h), (-L / 2, 0, z0 + h / 2))]
    b.logo = [(s, -L / 2, z0 + h / 2 + .1, min(4.6, .72 * L), min(1.5, .55 * h), w / 2 - .0085) for s in (1, -1)]
    return b.done(1)


def corners(b, L, w, top):
    for nm, kind, x, mat, a in (("outline_rear", "outline_rear", -L - .005, "lens_red", -1), ("outline_box", "outline_front", .005, "lens_white", 1)):
        b.lamp("END MARKER", nm + ".L", kind, (.03, .05, .10), (x, w / 2 - .05, top - .05), (a, 0, 0), .008, mat, both=True)


def tapes(b, L, w, z0):
    for nm, kind, size, at, aim in (("tape_side", "tape_white", (L - .3, .002, .05), (-L / 2, w / 2 - .009, z0 + .16), (0, 1, 0)),
                                    ("tape_rear", "tape_red", (.002, w / 2 - .25, .05), (-L - .0225, w / 4 - .03, z0 + .13), (-1, 0, 0))):
        p, q = lamp_box("CONTOUR TAPE", nm + ".L", kind, size, at, aim, 0, "lens_white")
        b.pair([p], [q])


REAR = {"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}
MODULES = (
    Body("box", "Box", box_make, weight=4, fields=(Number("height", "Height", 2.0, 3.0, .05),), length=(3.6, 9.6, .05, 6.2), high=lambda v: SUB + (v.height or 2.40),
         gives=("floor", "closed"), mass=lambda v: .45 + .22 * v.bed, asks=("bed",), usual=REAR),
)
