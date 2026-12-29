"""Glass, stone slabs and walls standing on an A-frame (task 0893c): both sides lean against it, bars hold them."""
import math

import numpy as np

from ..trailer_parts import revolve
from ..truck_frame import Body, Field, Number, Option
from ._open import EMPTY, FILL, GUARDED, RINGS, Bed, bed, flat_floor, full, headboard

TOP, LEAN = .28, 6.0                        # degrees from upright, as glass racks have
SHEETS = {"glass": ("glass", .024, 9), "stone": ("slab", .030, 8), "marble": ("marble", .030, 8), "walls": ("concrete", .16, 2)}


def rack(v):
    return v.rack_high or 2.10


def make(v):
    s, L, h = Bed(v), v.length, rack(v)
    w = 2.55
    bed(s, 0.0, L, w, TOP, "chassis" if v.look != "paint" else "body", "plywood" if v.look != "paint" else "galv", rings=True if v.rings_side is None else v.rings_side)
    headboard(s, w, TOP, 1.0, mat="alu" if v.look != "paint" else "body", post="chassis" if v.look != "paint" else "body")
    d0, d1 = .22, L - .10
    t = math.tan(math.radians(LEAN))
    foot = .17 + h * t                                                             # half the frame's width below; .17 above
    mat = "galv" if v.look != "paint" else "body"
    at = np.linspace(d0 + .05, d1 - .05, max(3, round((d1 - d0) / .95) + 1))
    for d in at:                                                                   # the frames: two legs, a rung, a foot for the sheets
        s.end_plate("A-FRAME LEG", mat, [(foot - .07, TOP), (foot, TOP), (.17, TOP + h), (.10, TOP + h)], (d - .035, d + .035))
        s.end_plate("A-FRAME LEG", mat, [(-.10, TOP + h), (-.17, TOP + h), (-foot, TOP), (-foot + .07, TOP)], (d - .035, d + .035))
        s.box("A-FRAME RUNG", mat, (d - .025, d + .025), (-foot + .03 + h * .42 * t, foot - .03 - h * .42 * t), (TOP + h * .42 - .03, TOP + h * .42 + .03), .004)
        s.box("A-FRAME FOOT", mat, (d - .045, d + .045), (foot + .001, 1.16), (TOP + .001, TOP + .070), .006, both=True)
    s.box("A-FRAME TOP", mat, (d0, d1), (-.17, .17), (TOP + h + .001, TOP + h + .06), .010)
    for z in (h * .22, h * .60, h * .93):                                          # wooden or rubber battens the sheets lie against
        y = foot - z * t
        s.box("A-FRAME BATTEN", "wood" if z > h * .3 else "black", (d0, d1), (y + .001, y + .028), (TOP + z - .045, TOP + z + .045), .004, both=True)
    s.box("A-FRAME SHOE", "black", (d0, d1), (foot + .03, 1.14), (TOP + .071, TOP + .090), .003, both=True)
    if v.cargo != "empty":
        sheets(s, v, d0 + .04, d1 - .04, foot + .030, TOP + .091, h, t, at)
    for y in (.30, 1.10) if s.near else ():                                        # sockets for the bars in the bed's edge
        for d in at[:-1]:
            s.box("BAR SOCKET", "steel", (d + .28, d + .34), (y - .03, y + .03), (TOP + .001, TOP + .008), .002, both=True) if y > 1 else None
    return s.finish([(0, L, w / 2, .10, TOP), (d0, d1, foot if v.cargo == "empty" else foot + .3, TOP, TOP + h)])


def sheets(s, v, d0, d1, y0, z, h, t, at):
    mat, thick, most = SHEETS[v.cargo]
    n = max(1, round(most * full(v)))
    n = n if s.close else max(1, min(n, 3)) if s.near else 1
    if not s.close:
        thick = thick * max(1, round(most * full(v))) / n
    g = np.random.default_rng(61 + 7 * len(v.cargo))
    c, q = math.cos(math.radians(LEAN)), math.sin(math.radians(LEAN))
    for side in (1, -1):
        if v.sides_used == "left" and side < 0 or v.sides_used == "right" and side > 0:
            continue
        room, k, at_d = d1 - d0, 0, d0
        while at_d < d1 - .9 and k < 3:                                            # one, two or three stacks behind each other
            long = min(d1 - at_d, float(g.choice([2.4, 3.0, 3.2])) if room > 3.6 else room)
            if d1 - at_d - long < 1.0:
                long = d1 - at_d
            y = y0
            for i in range(n):
                e, high = long - .10 * float(g.random()) - .04 * i, min(2.6, h + .25) * (1 - .10 * float(g.random()) - .012 * i)
                if v.cargo == "walls":
                    high = min(2.6, h + .1)
                out = lambda a, b: (side * (y + a * c - b * q), z + b * c + a * q)               # noqa: E731,B023 – a = away from the frame, b = up along it
                pts = [out(0, 0), out(thick - .003, 0), out(thick - .003, high), out(0, high)]
                s.end_plate({"glass": "GLASS SHEET", "walls": "CONCRETE WALL"}.get(v.cargo, "STONE SLAB"), mat, pts, (at_d + .02, at_d + e))
                y += thick / c
                if v.cargo == "walls" and s.near:                                   # two loops to lift it
                    for u in (.28, .72):
                        a = out(thick / 2, high)
                        s.tube("LIFTING LOOP", "steel", [(at_d + e * u - .06, a[0], a[1] - .02), (at_d + e * u - .05, a[0], a[1] + .10), (at_d + e * u + .05, a[0], a[1] + .10), (at_d + e * u + .06, a[0], a[1] - .02)], .010, 6)
            for u in (.18, .82) if s.near else (.5,):                              # bars that press on them, with a rubber and a clamp above
                d = at_d + long * u
                y1 = y + .012
                low, up = (side * (y1 + .04), z + .01), (side * (y1 - (h - .1) * t * .98 + .04), z + h - .1)
                s.tube("HOLDING BAR", "yellow_hose" if s.close else "galv", [(d, *low), (d, *up)], .022, 10 if s.close else 5)
                s.tube("HOLDING BAR ARM", "galv", [(d, *up), (d, side * .12, TOP + h + .03)], .014, 6 if s.close else 4)
                if s.close:
                    for b in (.25, .55, .85):
                        s.add(revolve("BAR RUBBER", "black", [(.022, -.05), (.036, -.05), (.036, .05), (.022, .05)], 12, "z", closed=True).moved(t=(s.x(d), low[0] + (up[0] - low[0]) * b, low[1] + (up[1] - low[1]) * b)))
            at_d += long + .06
            k += 1


MODULE = Body("a_frame", "Glass and slabs", make, weight=.4, length=(3.4, 8.6, .05, 5.6), asks=("bed",), usual=GUARDED, gives=("floor", "open"),
              fields=(Field("look", "Look", (Option("wood", "Galvanised, wooden floor", 3), Option("paint", "Painted", 1))),
                      Field("cargo", "On it", (EMPTY, Option("glass", "Glass", 2), Option("stone", "Stone slabs", 1), Option("marble", "Light marble", .5), Option("walls", "Concrete walls", .5))), FILL,
                      Field("sides_used", "Loaded", (Option("both", "On both sides", 4), Option("left", "Only on the left", 0), Option("right", "Only on the right", 0))),
                      Number("rack_high", "Height of the frame", 1.60, 2.60, .10), RINGS), says=lambda v: {"fill": 100, "rack_high": 2.10},
              high=lambda v: TOP + max(rack(v) + .10, min(2.6, rack(v) + .25) + .14 + (.10 if v.cargo == "walls" else 0) if v.cargo != "empty" else 0), mass=lambda v: .7 + .24 * v.bed, floor=flat_floor(TOP))
