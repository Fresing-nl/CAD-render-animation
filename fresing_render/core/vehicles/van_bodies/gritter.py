"""Gritter (task 0887e): a steep hopper with salt on a flat frame, a chute with a spinning disc behind; the plough goes ``at_front``."""
from __future__ import annotations

import numpy as np

from ..bodies import _loads as G
from ..bodies._open import SUB, Bed, bearers, mark, revolve, subframe
from ..kit import Door
from ._kit import Number, body, one

TOP, HALF, MOUTH = .26, 1.02, .16


def tall(v):
    return v.height or .85


def make(v):
    s, L, h = Bed(v), v.length, tall(v)
    w, z0, z1 = HALF, TOP + .20, TOP + .20 + h
    a, e = .16, L - .42                                                  # the hopper; behind it chute and drive
    subframe(s, .05, L - .06)
    bearers(s, .12, L - .12, 1.96, SUB, TOP - .012)
    s.box("DECK", "galv", (.02, L - .02), (-1.0, 1.0), (TOP - .012, TOP), 0)
    s.box("DECK EDGE", "body", (0, L), (.995, 1.03), (TOP - .11, TOP + .012), .008, both=True)
    s.box("DECK END", "body", (L - .03, L), (-.994, .994), (TOP - .11, TOP + .012), .006)
    s.box("DECK END", "body", (0, .03), (-.994, .994), (TOP - .11, TOP + .012), .006)
    mark(s, L, 1.028, TOP - .055)
    s.tape(.1, L - .1, TOP + .004, 1.031)
    # hopper: walls lean in to the screw at the bottom
    k = .010
    prof = [(-w, z1), (-MOUTH, z0), (MOUTH, z0), (w, z1), (w - k * 1.6, z1), (MOUTH - k, z0 + k), (-MOUTH + k, z0 + k), (-w + k * 1.6, z1)]
    s.end_plate("HOPPER", "orange_plate", prof, (a + .01, e - .01))
    for d in (a, e - .012):
        s.end_plate("HOPPER END", "orange_plate", [(-w, z1), (-MOUTH, z0), (MOUTH, z0), (w, z1)], (d, d + .012))
    s.box("HOPPER RIM", "orange_plate", (a - .03, e + .03), (w - .02, w + .035), (z1 - .045, z1 + .012), .010, both=True)
    for d in (a, e):
        s.box("HOPPER RIM", "orange_plate", (d - .03, d + .03), (-w + .021, w - .021), (z1 - .045, z1 + .012), .010)
    s.box("SCREW TROUGH", "chassis", (a - .06, e + .14), (-MOUTH - .02, MOUTH + .02), (TOP + .02, z0 + .02), .020)
    for d in np.linspace(a + .06, e - .06, max(3, round((e - a) / .62)) if s.near else 2):     # legs and ribs
        for q in (1, -1):
            s.end_plate("HOPPER RIB", "orange_plate", [(q * (w + .018), z1 - .046), (q * (w - .02), z1 - .046), (q * (MOUTH + .01), z0), (q * (MOUTH + .07), z0)], (d - .020, d + .020))
        s.tube("HOPPER LEG", "chassis", [(d, .84, TOP), (d, .84, z0 + (z1 - z0) * (.84 - MOUTH) / (w - MOUTH) - .03)], .024, 8 if s.close else 4, both=True)
    if v.fill != "empty":
        G.heap(s, a + .02, e - .02, w - .09, z1 - .09, z1 + .10, {"salt": "salt", "grit": "gravel"}[v.fill], lumps=.02)
    if v.cover == "mesh" and s.near:                                      # a grid that keeps lumps out
        z = z1 - .02
        step = .11 if s.close else .33
        for y in np.arange(-w + .10, w - .05, step):
            s.tube("HOPPER GRID", "galv", [(a + .02, float(y), z), (e - .02, float(y), z)], .006, 4)
        for d in np.arange(a + .12, e - .05, step):
            s.tube("HOPPER GRID", "galv", [(float(d), -w + .03, z), (float(d), w - .03, z)], .006, 4)
    if v.cover == "tarp":
        s.end_plate("HOPPER COVER", "tarp", [(-w - .02, z1 + .012), (-.45, z1 + .15), (.45, z1 + .15), (w + .02, z1 + .012), (w + .02, z1 + .020), (.45, z1 + .162), (-.45, z1 + .162), (-w - .02, z1 + .020)], (a - .01, e + .01))
        for d in (a - .006, e - .006):
            s.end_plate("HOPPER COVER", "tarp", [(-w - .01, z1 + .012), (w + .01, z1 + .012), (.45, z1 + .15), (-.45, z1 + .15)], (d, d + .012))
        for d in np.linspace(a + .1, e - .1, max(2, round((e - a) / .7))) if s.near else ():
            s.box("COVER STRAP", "black", (d - .018, d + .018), (w + .020, w + .026), (z1 - .20, z1 + .02), 0, both=True)
    # drive, chute, disc
    s.box("GRITTER DRIVE", "orange_plate", (e + .05, L - .03), (.30, .82), (TOP, TOP + .56), .03, 2)
    s.box("GRITTER LID", "black", (L - .032, L - .018), (.36, .76), (TOP + .12, TOP + .48), .01)
    low = -v.frame_z + .42                                               # the disc above the road
    c = L + .30
    s.box("CHUTE HEAD", "orange_plate", (e + .10, L + .16), (-.20, .20), (TOP + .04, z0 + .10), .02, 2)
    s.side_plate("CHUTE", "orange_plate", [(L + .04, z0 + .04), (L + .20, z0 + .04), (c + .12, low + .20), (c - .12, low + .20)], (-.15, .15), both=False, bevel=.01 if s.close else 0)
    s.box("CHUTE ARM", "chassis", (L + .0, L + .09), (.16, .22), (low + .10, TOP - .02), .008, both=True)
    s.box("CHUTE ARM", "chassis", (L + .0, c), (.16, .20), (low + .10, low + .16), .008, both=True)
    m = s.v.pick(40, 20, 8)
    s.add(revolve("GRIT DISC", "stainless", [(0, .012), (.23, .012), (.235, .0), (0, .0)], m, "z").moved(t=(s.x(c), 0, low)).moved(node="disc"))
    for t in range(6 if s.near else 0):
        g = np.radians(60 * t)
        s.tube("DISC BLADE", "stainless", [(c - .05 * np.cos(g), .05 * np.sin(g), low + .03), (c - .22 * np.cos(g), .22 * np.sin(g), low + .03)], .014, 4, node="disc")
    s.m.doors["disc"] = Door((s.x(c), 0, low), "z", 360.0)
    s.pin("DISC MOTOR", c, (-.06, .06), low + .10, .05)
    if s.near:
        s.end_plate("GRIT SKIRT", "rubber", [(-.34, low + .26), (.34, low + .26), (.34, low + .06), (-.34, low + .06)], (c - .30, c - .29))
        s.box("GRIT SKIRT", "chassis", (L + .0, c - .285), (-.34, .34), (low + .26, low + .28), .003)
    s.lamp("BEACON", "beacon_body.L", "beacon", (.13, .13, .13), (e + .03, .86, z1 + .10), (1, 0, 0), .03, "lens_amber", both=True)
    s.box("BEACON POST", "black", (e + .01, e + .05), (.84, .88), (z1 + .01, z1 + .04), .004, both=True)
    return s.finish([(0, L, 1.03, .05, TOP), (a, e, w, z0 + .3, z1), (L, c + .2, .22, low, z0)])


MODULE = body("gritter", "Gritter", make, weight=.8, length=(2.4, 3.9, .05, 3.2), asks=("frame_z",), gives=("beacon", "grit"),
              fields=(Number("height", "Hopper height", .70, 1.10, .05), one("cover", "On top", ("mesh", "A grid", 2), ("tarp", "A tarpaulin", 1)), one("fill", "In it", ("salt", "Salt", 3), ("grit", "Grit", 1), ("empty", "Empty", 1))),
              high=lambda v: TOP + .20 + tall(v) + .19, width=lambda v: 2 * HALF + .08, mass=lambda v: .30 + .07 * v.bed, least=lambda v: .4, reach=lambda v: .56)
