"""Recovery bed (task 0887e): the whole bed slides back on its frame and tips until its end lies on the road; a winch at its front pulls the
car up."""
from __future__ import annotations

import math

import numpy as np

from ..bodies._open import SUB, Bed, arms, grounded, lugs, ram, revolve, strong, subframe, tipped
from ..kit import Door
from ..truck_frame import Floor
from ._kit import Number, behind, body, one

TOP, THICK, TIP = .30, .12, .62             # the deck's upper side, how deep its frame is, the tipping shaft before the frame's end
SLIDE = 1.75


def wide(v):
    return v.width or 2.15


def tilt(v) -> float:
    """Degrees at which the slid-out bed's end lies on the road."""
    pin, end = (v.length - TIP, .06), (v.length + SLIDE, TOP - THICK)
    lo, hi = 0.0, 40.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if tipped(end, pin, mid)[1] > grounded(v) + .015 else (lo, mid)
    return lo


def make(v):
    s, L, w = Bed(v), v.length, wide(v)
    h, down = w / 2, v.pose == "down"
    subframe(s, .05, L - .10, .10)
    s.pin("TIP SHAFT", L - TIP, (-.52, .52), .06, .034)
    s.side_plate("TIP BLOCK", "chassis", [(L - TIP - .12, -.02), (L - TIP + .12, -.02), (L - TIP + .05, .10), (L - TIP - .05, .10)], (.44, .47))
    n0 = s.count
    # the frame that tips, the bed slides on it
    s.box("SLIDE RAIL", "galv", (.35, L - .05), (.30 - .045, .30 + .045), (SUB - .01, SUB + .055), .006, both=True, node="tilt")
    for d in np.linspace(.6, L - .4, 4):
        s.box("SLIDE BEAM", "chassis", (d - .03, d + .03), (-.255, .255), (SUB - .005, SUB + .045), .004, node="tilt")
    b = "bed"
    floor = {"alu": "alu", "steel": "body"}[v.look]
    s.box("BED BEAM", "alu", (.02, L - .04), (.30 - .05, .30 + .05), (SUB + .056, TOP - .020), .006, both=True, node=b)
    for d in np.linspace(.10, L - .15, max(3, round(L / (.42 if s.near else 1.4)))):
        s.box("CROSS BEARER", "alu", (d - .02, d + .02), (-h + .06, h - .06), (TOP - .085, TOP - .020), .003, node=b)
    lane = (.24, h - .055)
    if s.near:                                                             # planks with ribs where the wheels run, a gap for the rope between
        n = 7 if s.close else 3
        for k in range(n):
            y0, y1 = lane[0] + (lane[1] - lane[0]) * k / n, lane[0] + (lane[1] - lane[0]) * (k + 1) / n
            s.box("BED PLANK", floor, (.03, L), (y0 + .003, y1 - .003), (TOP - .020, TOP), .003, both=True, node=b)
        s.box("BED PLANK", floor, (.03, L), (-lane[0] + .004, lane[0] - .004), (TOP - .024, TOP - .010), .003, node=b)
        for d in np.arange(L - 1.0, L - .03, .05 if s.close else .14):       # grip at the end
            s.box("GRIP BAR", floor, (d - .006, d + .006), (lane[0] + .02, lane[1] - .02), (TOP, TOP + .008), 0, both=True, node=b)
        for d in np.arange(.55, L - .3, .28 if s.close else .56):           # holes for the straps
            for y in (lane[0] + .10, lane[1] - .10):
                s.box("STRAP HOLE", "dark", (d - .05, d + .05), (y - .012, y + .012), (TOP - .002, TOP + .0012), 0, both=True, node=b)
    else:
        s.box("BED PLANK", floor, (.03, L), (-lane[1], lane[1]), (TOP - .020, TOP), 0, node=b)
    s.box("BED EDGE", "body", (0, L - .02), (h - .054, h - .004), (TOP - THICK, TOP + .045), .012, both=True, node=b)
    s.side_plate("BED TOE", floor, [(L - .16, TOP), (L, TOP - .04), (L, TOP - .06), (L - .16, TOP - .03)], (-h + .056, h - .056), both=False, node=b)
    # front wall with the lamps, the winch
    for y in (h - .06, .38):
        s.box("HEADBOARD POST", "body", (.01, .07), (y - .03, y + .03), (TOP, TOP + .95), .008, both=True, node=b)
    s.box("HEADBOARD RAIL", "body", (.01, .07), (-h + .03, h - .03), (TOP + .93, TOP + .99), .010, node=b)
    s.box("HEADBOARD", "body", (.025, .050), (-h + .09, h - .09), (TOP + .02, TOP + .36), .004, node=b)
    for y in np.arange(-h + .20, h - .12, .115 if s.near else .5):
        s.tube("HEADBOARD BAR", "body", [(.04, float(y), TOP + .36), (.04, float(y), TOP + .935)], .008, 8 if s.close else 4, node=b)
    s.box("WINCH FRAME", "chassis", (.16, .46), (-.27, .27), (TOP - .010, TOP + .016), .004, node=b)
    s.box("WINCH FRAME", "chassis", (.20, .42), (.205, .222), (TOP + .016, TOP + .24), .005, both=True, node=b)
    for name, mat, prof in (("WINCH DRUM", "steel", [(0, -.20), (.105, -.20), (.105, -.186), (.05, -.18), (.05, .18), (.105, .186), (.105, .20), (0, .20)]), ("WINCH ROPE", "galv", [(0, -.176), (.078, -.176), (.078, .176), (0, .176)])):
        s.add(revolve(name, mat, prof, s.v.pick(32, 18, 8)).moved(t=(s.x(.31), 0, TOP + .135)).moved(node=b))
    s.pin("WINCH MOTOR", .31, (.225, .40), TOP + .135, .060, "body", node=b)
    s.box("ROPE GUIDE", "steel", (.62, .66), (-.09, .09), (TOP - .008, TOP + .085), .006, node=b)
    if s.near:
        z = TOP + .06
        s.tube("WINCH ROPE", "galv", [(.38, .02, TOP + .19), (.64, .0, z), (.92, .0, TOP + .012), (L * .62 if down else 1.05, .0, TOP + .008)], .006, 6, node=b)
        s.box("ROPE HOOK", "yellow_hose", (.0 + (L * .62 if down else 1.05), .10 + (L * .62 if down else 1.05)), (-.02, .02), (TOP - .004, TOP + .022), .008, node=b)
    for p in s.m.parts[n0:]:
        if p.node == "body":
            p.node = b
    arms(s, L, y=.96)                                                      # the side lamps stay on the frame
    if not down:
        s.tape(.1, L - .1, TOP + .020, h - .003)
    a = tilt(v)
    s.m.doors.update({"tilt": Door((s.x(L - TIP), 0, .06), "y", a), b: Door((0, 0, 0), "slide", (-SLIDE, 0, 0), "tilt")})
    head = tipped((L * .42, SUB + .0), (L - TIP, .06), a if down else 0)
    ram(s, (L * .42 + .75, -.12), head, .042, 1, .55 if down else .85, y=.0)
    boxes = [(0, L, h, TOP - THICK, TOP), (0, .08, h, TOP, TOP + .95)]
    if down:
        boxes = []
        for d in np.linspace(SLIDE, L + SLIDE, 4)[:-1]:
            p, q = (tipped((d + e, TOP), (L - TIP, .06), a) for e in (0, L / 3))
            boxes.append((p[0], q[0], h, min(p[1], q[1]) - .10, max(p[1], q[1])))
    return s.finish(boxes, {"tilt": 1.0, b: 1.0} if down else None)


def high(v):
    if v.pose != "down":
        return TOP + 1.02
    return tipped((SLIDE, TOP + .99), (v.length - TIP, .06), tilt(v))[1] + .03


MODULE = body("recovery", "Recovery bed", make, weight=2, length=(3.6, 5.2, .05, 4.8), asks=("frame_z",), gives=("floor", "open", "ramps", "winch"),
              fields=(one("look", "Floor", ("alu", "Aluminium planks", 3), ("steel", "Painted steel", 1)), Number("width", "Width", 2.05, 2.30, .05), one("pose", "Position", ("road", "On the road", 1), ("down", "Slid back and tipped to the road", 0))),
              high=high, width=wide, mass=lambda v: .30 + .10 * v.bed, least=lambda v: .6, standing=lambda v: v.pose == "down", reach=lambda v: SLIDE - .05 if v.pose == "down" else 0.0,
              floor=lambda v: behind(.70, Floor(TOP, 0.0, -v.length + .16, wide(v) - .12, strong(v.length, .8, .55), .8, lugs(v.length, .34, TOP, 1.1))))
