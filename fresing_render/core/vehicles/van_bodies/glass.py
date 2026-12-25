"""Glass carrier (task 0887e): a flat bed with leaning frames outside its sides; the panes stand on a ledge and are held by poles."""
from __future__ import annotations

import math

import numpy as np

from ..bodies._open import Bed, bed, flat_floor, headboard
from ._kit import Number, body, one

TOP, LEAN = .28, 6.0
FOOT = TOP - .10                           # the ledge the panes stand on, above the frame


def tall(v):
    return v.height or 2.00


def wide(v):
    return v.width or 1.90


def out(z, half):
    """How far out the frame's face lies at the height ``z``."""
    return half + .16 - (z - FOOT) * math.tan(math.radians(LEAN))


def frame(s, d0, d1, half, high, side):
    f = lambda a, b: tuple(sorted((side * a, side * b)))                  # noqa: E731
    z1 = FOOT + high
    n = max(3, round((d1 - d0) / .75)) + 1
    at = np.linspace(d0 + .03, d1 - .03, n)
    for d in at:                                                         # posts lean in; a stay from the bed's middle holds every one
        y0, y1 = out(FOOT, half) - .055, out(z1, half) - .055
        s.end_plate("GLASS POST", "alu", [(side * (y0 - .025), FOOT - .02), (side * (y0 + .025), FOOT - .02), (side * (y1 + .025), z1), (side * (y1 - .025), z1)], (d - .022, d + .022))
        if s.near:
            z = FOOT + .74 * high
            s.tube("GLASS STAY", "alu", [(d, side * (out(z, half) - .07), z), (d, side * (half - .62), TOP + .01)], .016, 8 if s.close else 4)
            s.box("GLASS STAY FOOT", "galv", (d - .05, d + .05), f(half - .68, half - .56), (TOP, TOP + .012), .003)
    m = max(4, round(high / .28)) if s.near else 3
    for k, z in enumerate(np.linspace(FOOT + .10, z1 - .05, m)):          # rails with a rubber strip on the glass side
        y = out(z, half)
        s.box("GLASS RAIL", "alu", (d0, d1), f(y - .045, y - .018), (z - .028, z + .028), .005)
        s.box("GLASS RUBBER", "rubber", (d0 + .01, d1 - .01), f(y - .018, y - .008), (z - .018, z + .018), 0)
    y = out(FOOT, half)
    s.box("GLASS LEDGE", "alu", (d0, d1), f(y - .06, y + .13), (FOOT - .045, FOOT - .012), .006)
    s.box("GLASS LEDGE LIP", "alu", (d0, d1), f(y + .118, y + .130), (FOOT - .012, FOOT + .045), .003)
    s.box("GLASS RUBBER", "rubber", (d0 + .01, d1 - .01), f(y - .01, y + .116), (FOOT - .012, FOOT), 0)
    for d in at[::2] if s.near else ():
        s.box("LEDGE ARM", "chassis", (d - .025, d + .025), f(half - .20, y + .05), (FOOT - .10, FOOT - .046), .006)
    return at


def panes(s, d0, d1, half, high, side, what):
    """Sheets of unlike size against the frame, poles in front of them."""
    g = np.random.default_rng([23, 1 if side > 0 else 2])
    y0, slope, t0 = out(FOOT, half) - .004, math.tan(math.radians(LEAN)), 0.0
    sheets = [(d0 + .10, min(d1 - .15, d0 + 2.55), .92 * high, "pane"), (d0 + .22, min(d1 - .45, d0 + 2.10), .74 * high, "pane"), (d1 - 1.15, d1 - .12, .62 * high, "pane")]
    if what == "slabs":
        sheets = [(d0 + .12, min(d1 - .15, d0 + 2.4), .62 * high, "trim"), (d0 + .30, min(d1 - .60, d0 + 2.0), .56 * high, "grey")]
    for k, (a, e, h, mat) in enumerate(sheets):
        t = (.012 if mat == "pane" else .030) + float(g.uniform(0, .004))
        if k == 2 and a < sheets[1][1] + .05:
            t0 += .0
        p = lambda q, z: side * (y0 + q - (z - FOOT) * slope)            # noqa: E731
        s.end_plate("PANE" if mat == "pane" else "SLAB", mat, [(p(t0, FOOT), FOOT + .001), (p(t0 + t, FOOT), FOOT + .001), (p(t0 + t, FOOT + h), FOOT + h), (p(t0, FOOT + h), FOOT + h)], (a, e))
        t0 += t + .004
    for d in np.linspace(d0 + .55, d1 - .55, max(2, round((d1 - d0) / 1.3))):    # the poles, with rubber plates that press
        za, zb = FOOT + .0, FOOT + high - .02
        s.tube("GLASS POLE", "alu", [(d, side * (out(za, half) + t0 + .040), za), (d, side * (out(zb, half) + t0 + .040), zb)], .017, 10 if s.close else 5)
        for z in np.linspace(FOOT + .30, FOOT + .58 * high, 3) if s.near else ():
            s.box("POLE PAD", "rubber", (d - .06, d + .06), tuple(sorted((side * (out(z, half) + t0 + .006), side * (out(z, half) + t0 + .028)))), (z - .03, z + .03), .006)
        s.box("POLE HEAD", "black", (d - .025, d + .025), tuple(sorted((side * (out(zb, half) - .05), side * (out(zb, half) + t0 + .062)))), (zb - .01, zb + .02), .005)


def make(v):
    s, L, w = Bed(v), v.length, wide(v)
    high = tall(v)
    bed(s, 0.0, L, w, TOP, "body", "galv" if v.look == "steel" else "plywood")
    headboard(s, w, TOP, 1.10, "mesh", mat="body", post="body")
    sides = {"both": (1, -1), "right": (-1,), "left": (1,)}[v.frames]
    boxes = [(0, L, w / 2, .10, TOP)]
    for q in sides:
        frame(s, .05, L - .02, w / 2, high, q)
        if v.cargo != "empty":
            panes(s, .05, L - .02, w / 2, high, q, v.cargo)
    m = s.finish(boxes)
    for q in sides:
        m.boxes.append(((L - .1, .06, high), (-L / 2, q * (w / 2 + .06), FOOT + high / 2)))
    m.logo = []
    return m


MODULE = body("glass", "Glass carrier", make, weight=1, length=(2.4, 4.6, .05, 3.5), gives=("floor", "open"),
              fields=(one("frames", "Frames", ("both", "At both sides", 3), ("right", "On the right", 1), ("left", "On the left", 1)), one("look", "Floor", ("wood", "Wood", 2), ("steel", "Steel", 1)),
                      Number("height", "Frame height", 1.50, 2.20, .10), Number("width", "Bed width", 1.70, 1.90, .05),
                      one("cargo", "On it", ("empty", "Empty", 1), ("glass", "Glass", 3), ("slabs", "Stone slabs", 1))),
              high=lambda v: FOOT + tall(v) + .04, width=lambda v: wide(v) + .62, mass=lambda v: .22 + .10 * v.bed, least=lambda v: .4, floor=lambda v: flat_floor(TOP, .6, wide(v) / 2)(v))
