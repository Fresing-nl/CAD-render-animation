"""Small refuse tipper (task 0887e): a tub with a lid, a lift that empties a bin into it at the rear; full, it tips to the rear."""
from __future__ import annotations

import math

import numpy as np

from ..bodies import _loads as G
from ..bodies._open import SUB, Bed, arms, hinge, ram, revolve, subframe, tipped
from ..kit import FRONT, Door, plate
from ._kit import Number, body, one

Z0, TILT, HALF = SUB + .14, 46.0, 1.02
PIN = SUB + .06


def tall(v):
    return v.height or 1.45


def bin_(s, d, y, z, node):
    """A 240 litre bin on two wheels; its front looks to the rear, its lid's hinge to the tub."""
    a, w = .29, .265
    s.side_plate("BIN", "chassis", [(d - .22, z + .06), (d + .20, z + .06), (d + .30, z + .98), (d - .27, z + .98)], (y - w + .03, y + w - .03), both=False, node=node, bevel=.02 if s.close else 0)
    s.box("BIN RIM", "chassis", (d - .30, d + .33), (y - w - .01, y + w + .01), (z + .96, z + 1.01), .012, node=node)
    s.side_plate("BIN LID", "mark_green", [(d - .30, z + 1.012), (d + .34, z + 1.012), (d + .30, z + 1.055), (d - .24, z + 1.075)], (y - w - .012, y + w + .012), both=False, node=node, bevel=.012 if s.close else 0)
    if s.near:
        for q in (-w - .015, w + .015):
            s.add(revolve("BIN WHEEL", "rubber", [(0, -.025), (.10, -.025), (.10, .025), (0, .025)], s.v.pick(20, 12, 5)).moved(t=(s.x(d - .20), y + q, z + .10)).moved(node=node))
        s.tube("BIN GRIP", "chassis", [(d - .34, y - w + .04, z + 1.0), (d - .34, y + w - .04, z + 1.0)], .014, 8, node=node)
    return a


def make(v):
    s, L, h = Bed(v), v.length, tall(v)
    tip, lift = v.pose == "tipped", v.pose == "bin"
    subframe(s, .04, L - .08)
    hinge(s, L - .30, PIN, .40)
    arms(s, L, y=.99)
    s.box("RAM CRADLE", "chassis", (L * .40 - .14, L * .40 + .14), (-.355, .355), (-.16, -.02), .010)
    n0, w, t = s.count, HALF, Z0 + h
    e = L - .55                                                          # the tub's end; behind it the lift works
    side = [(.04, Z0), (e - .30, Z0), (e, Z0 + .42), (e, t), (.04, t)]
    foot = .16                                                            # its walls lean in towards the floor
    prof = lambda k: [(-w + k, t), (-w + k, Z0 + .50), (-w + foot + k, Z0 + k), (w - foot - k, Z0 + k), (w - k, Z0 + .50), (w - k, t)]       # noqa: E731
    s.end_plate("TUB", "body", [*prof(0), *prof(.008)[::-1]], (.05, e - .30))
    s.end_plate("TUB FRONT", "body", prof(.006), (.04, .055))
    s.side_plate("TUB SIDE", "body", [(e - .31, Z0 + .50), (e, Z0 + .62), (e, t), (e - .31, t)], (w - .008, w))
    s.side_plate("TUB CHIN", "body", [(e - .31, Z0), (e - .29, Z0), (e + .01, Z0 + .62), (e + .01, Z0 + .66), (e - .01, Z0 + .66)], (-w + foot, w - foot), both=False)
    s.side_plate("TUB CHEEK", "body", [(e - .31, Z0), (e + .008, Z0 + .62), (e - .31, Z0 + .62)], (w - foot - .010, w - foot))
    s.box("TUB CHEEK", "body", (e - .31, e + .008), (w - foot - .01, w), (Z0 + .60, Z0 + .625), .003, both=True)
    s.box("TUB BEAM", "body", (.10, L - .20), (.38 - .04, .38 + .04), (SUB + .01, Z0 + .01), .006, both=True)
    s.box("TUB RIM", "body", (.02, e + .01), (w - .035, w + .025), (t - .05, t + .02), .014, both=True)
    s.box("TUB RIM", "body", (.02, .08), (-w + .036, w - .036), (t - .05, t + .02), .012)
    for d in np.linspace(.10, e - .06, max(3, round(e / .62)) if s.near else 2):  # ribs down the sides
        s.box("TUB RIB", "body", (d - .030, d + .030), (w - .002, w + .022), (Z0 + .48, t - .052), .008, both=True)
        s.end_plate("TUB RIB", "body", [(w + .020, Z0 + .49), (w - foot + .012, Z0 + .0), (w - foot - .02, Z0 + .0), (w - .01, Z0 + .49)], (d - .028, d + .028))
        s.end_plate("TUB RIB", "body", [(-w - .020, Z0 + .49), (-w + foot - .012, Z0 + .0), (-w + foot + .02, Z0 + .0), (-w + .01, Z0 + .49)], (d - .028, d + .028))
    # the lid: two sheets with a ridge; the rear third is open where the bin is emptied
    c = e - .95
    s.end_plate("TUB LID", "body", [(-w - .01, t + .021), (0, t + .14), (w + .01, t + .021), (w + .01, t + .031), (0, t + .152), (-w - .01, t + .031)], (.02, c))
    s.end_plate("TUB LID END", "body", [(-w, t + .02), (w, t + .02), (0, t + .14)], (.03, .04))
    if s.near:
        s.end_plate("TUB LID END", "body", [(-w, t + .02), (w, t + .02), (0, t + .14)], (c - .02, c - .01))
        s.box("PRESS PLATE", "steel", (c + .02, c + .06), (-w + .10, w - .10), (t - .45, t - .02), .008)
        s.box("TUB HATCH", "body", (.75, 1.45), (w + .004, w + .020), (Z0 + .62, t - .14), .02, both=True)
    if v.fill == "yes":
        G.heap(s, c - .1, e - .03, w - .05, Z0 + h * .60, Z0 + h * .84, "rubble")
    # the lift: a mast on each side, a comb under the bin's rim
    for p in s.m.parts[n0:]:
        p.node = "tip"
    s.box("LIFT MAST", "chassis", (e + .02, e + .09), (.60, .68), (-.10, t + .02), .008, both=True, node="tip")
    s.box("LIFT BAR", "chassis", (e + .015, e + .085), (-.60, .60), (t - .10, t - .03), .008, node="tip")
    n1, zone, s.zone = s.count, s.zone, 2
    g = -v.frame_z
    zb = g + .16                                                         # the bin rides a hand above the road
    axis, rise = (e + .13, zb + .94), t + .10 - (zb + .94)                # a slide takes it up to the rim, there it turns over
    s.box("LIFT SLIDE", "yellow_hose", (e + .092, e + .125), (.60, .68), (zb + .62, zb + 1.06), .006, both=True, node="bin_lift")
    s.box("LIFT ARM", "yellow_hose", (e + .092, e + .125), (.505, .60), (zb + .90, zb + .98), .006, both=True, node="bin_lift")
    s.box("LIFT COMB", "yellow_hose", (e + .10, e + .16), (-.50, .50), (zb + .90, zb + .98), .008)
    for q in np.arange(-.22, .23, .11) if s.near else ():
        s.box("COMB TOOTH", "yellow_hose", (e + .16, e + .20), (q - .02, q + .02), (zb + .94, zb + .995), .004)
    s.box("LIFT REST", "rubber", (e + .11, e + .15), (-.30, .30), (zb + .30, zb + .36), .008)
    s.box("LIFT REST ARM", "yellow_hose", (e + .105, e + .125), (-.03, .03), (zb + .34, zb + .91), .004)
    if v.bin == "yes":
        bin_(s, e + .47, 0.0, zb, "bin_turn")
    for p in s.m.parts[n1:]:
        if p.node == "body":
            p.node = "bin_turn"
    s.zone = zone
    s.m.doors.update({"tip": Door((s.x(L - .30), 0, PIN), "y", TILT), "bin_lift": Door((0, 0, 0), "slide", (0, 0, rise), "tip"), "bin_turn": Door((s.x(axis[0]), 0, axis[1]), "y", -128.0, "bin_lift")})
    head = (L * .40 - .06, Z0 - .02)
    if tip:
        head = tipped(head, (L - .30, PIN), TILT)
    foot_ = (L * .40, -.10)
    ram(s, foot_, head, .065, 3 if tip else 1, .30 if tip else .9)
    share = {"tip": 1.0} if tip else {"bin_lift": 1.0, "bin_turn": 1.0} if lift else {}
    boxes = [(0, L - .1, .45, 0, SUB)] + ([(0.03, e, w, Z0, t + .08)] if not tip else [])
    if tip:
        far = [plate("w", "body", [(-w, t), (-w, Z0), (w, Z0), (w, t)], FRONT, s.x(e), s.x(.03), node="tip")]
        return s.finish(boxes, share, far)
    m = s.finish(boxes, share)
    m.logo = [(k, -e * .48, (Z0 + .5 + t) / 2, .55 * e, .35, w + .024) for k in (1, -1)]
    return m


def high(v):
    t = Z0 + tall(v) + .16
    if v.pose == "tipped":
        return tipped((.02, t), (v.length - .30, PIN), TILT)[1] + .06
    return t + (.98 if v.pose == "bin" else 0)


MODULE = body("refuse", "Refuse tipper with bin lift", make, weight=1.2, length=(2.6, 3.8, .05, 3.3), asks=("frame_z",), gives=("tips", "bin_lift"),
              fields=(Number("height", "Tub height", 1.20, 1.70, .05), one("bin", "Bin on the lift", ("yes", "Yes", 1), ("no", "None", 1)), one("fill", "Rubbish in it", ("no", "No", 2), ("yes", "Yes", 1)),
                      one("pose", "Position", ("rest", "On the road", 1), ("bin", "Emptying the bin", 0), ("tipped", "Tipped to the rear", 0))),
              high=high, width=lambda v: 2 * HALF + .06, mass=lambda v: .45 + .14 * v.bed, least=lambda v: .3, standing=lambda v: v.pose != "rest", reach=lambda v: {"tipped": .85, "bin": .40}.get(v.pose, .28 if v.bin == "yes" else .0))
