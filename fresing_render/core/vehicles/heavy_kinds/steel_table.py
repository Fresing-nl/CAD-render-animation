"""A table carrier for steel works (task 0889b): 40 to 400 tonnes on solid tyres. It drives under a pallet on legs, lifts it and carries slabs or coils. Its
cab stands high at the front beside the engine, or lies low under the table's ends. Sizes: ``tasks/0889/REF-heavy.md`` part 2.
"""
from __future__ import annotations

import math

import numpy as np

from . import _cargo, _table                                                                   # noqa: F401 – they bring the shapes
from ._carrier import LOOKS, TYPES, WHEELS, Carrier, Number, height_field, machine, one, shape, steer_fields
from ._deck import CABS, deck
from ._steel import BED, FRONT, GREY, SIDE, Bench, bolts, cab, engine_house, girder, ladder, railing, revolve, slab, tube
from ._table import low_cab

SPAN, OVER, BEAR = 1.75, 1.15, 40.0
HOUSE = 2.45                                    # the front house with the high cab
LEGS = 1.36                                     # clear height under a pallet that stands


def house(v, d):
    """What stands before the table: a deck, the cab high up, the engine beside it, a shield against the heat, steps. Its zero: the table's front end, at its top."""
    b = Bench(v)
    L, w, e = d.long, d.wide / 2, d.edge
    smooth = d.look == "smooth"
    c = .010 if v.close else 0
    zf = -.10
    for y in (w * .62, -w * .62):
        girder(b, "HOUSE BEAM", (.0, y, zf - .22), (L - .06, y, zf - .22), (.18, .34), mat=GREY, far=False)
    b.boxes.append(((L, 2 * w, .4), (L / 2, 0, zf - .2)))
    b.block("HOUSE DECK", BED, (L, 2 * w, .06), (L / 2, 0, zf - .03), .06 if smooth and v.near else c, v.pick(4, 1, 1))
    b.block("HOUSE BUMPER", BED, (.16, 2 * w, .42), (L - .08, 0, zf - .25), .06 if smooth and v.near else c, v.pick(4, 1, 1))
    cl, cw, ch = 1.62, 1.24, 1.95
    cx, cy, cz = L - .12 - cl / 2, w - .06 - cw / 2, zf + d.up
    if d.up > .2:                                                   # the cab on a box, he looks over the load
        b.block("CAB STAND", GREY, (cl - .16, cw - .10, d.up), (cx, cy, zf + d.up / 2), c, 1, far=True)
    if smooth:
        low_cab(b, (cx, cy, cz), (cl, cw, ch), 1, 1)
    else:
        cab(b, (cx, cy, cz), (cl, cw, ch), (1, 0, 0), side=1, floor=False, roof=GREY)
    engine_house(b, .34, L - .30, -w + .08, cy - cw / 2 - .12, zf, zf + 1.35, mat=BED if smooth else "panel_grey", doors=2)
    if v.near:                                                      # the heat shield between load and house: folded sheet on posts
        n = max(4, round(2 * w / .24))
        for k in range(n):
            y0, y1 = -w + 2 * w * k / n, -w + 2 * w * (k + 1) / n
            m = (y0 + y1) / 2
            b.add(slab("HEAT SHIELD", "galv", [(.10, 0), (.16, 0), (.16, d.shield), (.10, d.shield)], SIDE, y0 + .012, y1 - .05), slab("HEAT SHIELD", "galv", [(.085, 0), (.10, 0), (.10, d.shield), (.085, d.shield)], SIDE, m - .02, y1 - .012)) if v.close else b.block("HEAT SHIELD", "galv", (.06, y1 - y0 - .02, d.shield), (.13, m, d.shield / 2), 0, 0)
        for y in (-w + .1, 0, w - .1):
            b.block("SHIELD POST", GREY, (.08, .08, d.shield + .10), (.198, y, d.shield / 2), 0, 0)
        for k in range(8):
            y0 = -w + .10 + (2 * w - .32) * k / 7
            b.add(slab("STRIPES", "yellow_hose" if k % 2 else "black", [(y0, zf - .42), (y0 + .12, zf - .42), (y0 + .24, zf - .10), (y0 + .12, zf - .10)], FRONT, L, L + .003))
        yo = w - .06
        if d.up > .2:
            ladder(b, (cx - cl / 2 - .28, w + .10, zf - 1.0), cz, (0, -1, 0), wide=.42, cage=False, off=.10)
            b.block("CAB LANDING", "galv", (.52, .60, .04), (cx - cl / 2 - .28, w - .30, cz - .02), 0, 0)
            railing(b, [(cx - cl / 2 - .52, yo, cz), (cx - cl / 2 - .52, yo - .55, cz)], high=1.0)
        if v.close:
            b.add(bolts("HOUSE BOLTS", [(.05, y + q, zf + .0) for y in (w * .62, -w * .62) for q in (-.06, .06)], "z", .016, .016))
            b.add(tube("HOUSE HOSE", "rubber", [(.4, 0, zf - .12), (.1, .05, zf - .30), (-.4, .05, zf - .26)], .03, 8, spline=4))
    for s in (1, -1):
        b.lamp("HEAD LAMP", f"low_{'l' if s > 0 else 'r'}", "dipped", (.05, .24, .13), (L + .012, s * (w - .24), zf - .20), (1, 0, -.12), .02, "white_lamp")
    b.add(revolve("BEACON POST", "black", [(0, .02), (.045, .02), (.045, -.16), (0, -.16)], v.pick(20, 10, 5), "z").moved(t=(cx - .50, cy, cz + ch + .05)))
    b.lamp("BEACON", "beacon_h", "beacon", (.13, .13, .16), (cx - .50, cy, cz + ch + .12), (1, 0, 0), .05, "lens_amber")
    return b.done()


shape("steel_house", "Front house", house)


class Layout(Carrier):
    def work(self, got):
        T = got["tonnes"] = got["tonnes"] if got["tonnes"] is not None else 160
        W = self.auto("width", 3.0 if T <= 80 else 3.2 if T <= 250 else 3.6)
        least = max(2, math.ceil(T * 1.22 / (2 * BEAR)))
        n = int(self.auto("lines", least))
        if n < least:
            self.clash(f"{T:g} t on {2 * n} wheel pairs is too much: from {least} lines it works", "lines", "tonnes")
        high = got["cab"] == "high"
        self.tonnes, self.own = T, round(9.0 + 6.2 * n, 0)
        xs = [-SPAN * k for k in range(n)]
        ys = [W / 2 - .57]
        self.pairs("works", [(k + 1, 1, s, x, s * ys[0]) for k, x in enumerate(xs) for s in (1, -1)], got, driven=lambda k: k in (1, n))
        ends = deck(self, "works", got, xs, ys, W, (0, 0) if high else CABS["two"], over=(OVER, OVER), text=f"{T:g}t", boxes=False if high else "end", beacons=0 if high else 1, grip=0)
        H, x0, x1 = self.height, xs[0] + OVER, xs[-1] - OVER
        front = x0
        if high:
            up = 1.0 if got["load"] != "none" or T >= 100 else .5
            self.put("steel_house", "head", (x0, 0, H), long=HOUSE, wide=max(W, 3.0), edge=TYPES["works"].edge, look=got["look"], up=up, shield=1.7)
            front = x0 + HOUSE
            self.takes(x0, front, max(W, 3.0) / 2 + .12, H - .10 + up + 2.2)
        self.top = H
        # --- the pallet on it, what lies on the pallet
        inside = round(W + .34, 2)
        thick = .42
        a, c = (ends[1] - .1, x0 - .10) if high else (ends[1], ends[0])
        Lp, xm = round(min(c - a, 14.0), 2), round((a + c) / 2, 3)
        self.load_at = (xm, 0.0, round(H, 4))
        if got["load"] != "none":
            z = round(H - LEGS, 4)
            if z < .04:
                self.clash(f"A pallet with {LEGS:g} m legs stands on the ground at this height: from {LEGS + .05:.2f} m it is lifted", "height", "load")
            self.put("load_pallet", "load", (xm, 0, z), long=Lp, inside=inside, high=LEGS, thick=thick, posts=0)
            top, wide = H + thick, inside + .56
            if got["load"] == "slabs":
                t, w = .25, 1.9
                k = int(np.clip(round(T / (min(Lp * .92, 11) * w * t * 7.8)), 1, 6))
                self.put("load_slabs", "load", (xm, 0, top), long=round(min(Lp * .92, 11.0), 2), wide=w, thick=t, n=k, gap=.10, foot=1)
                top += k * (t + .10)
            else:
                r = .95
                k = max(1, int(Lp / (2 * r + .30)))
                self.put("load_coils", "load", (xm, 0, top), n=k, r=r, wide=1.7)
                top += 2 * r + .1
            self.takes(xm - Lp / 2, xm + Lp / 2, wide / 2, top)


_F = (Number("tonnes", "Carries", 40, 400, 20, "t", True, "Size"), Number("lines", "Lines of wheels", 2, 12, 1, "", True, "Size"), Number("width", "Width of the table", 2.8, 4.0, .2, "m", True, "Size"), LOOKS,
      one("cab", "Cab", "Look", ("high", "High, at the front", 3), ("low", "Low, one under each end", 2)),
      one("load", "It carries", "Load", ("none", "Nothing", 2), ("slabs", "Slabs on a pallet", 3), ("coils", "Coils on a pallet", 3)))


def fields(sp):
    return (*_F, height_field("works"), WHEELS, *steer_fields(sp))


KIND, DESIGN_, FRAME = machine("steel_table", "Steel works carrier", "Drives under a pallet on legs, lifts it and carries slabs or coils through the works: 40 to 400 t", Layout, fields,
                               lambda lay: f"Steel works carrier, {lay.tonnes:g} t", "RAL 2000", order=("look", "crab", "radius", "cab", "load", "height", "wheels", "lines", "width", "tonnes"), lead=("tonnes", "load", "cab"),
                               lucky={"tonnes": [(60, 1), (80, 2), (120, 3), (160, 4), (240, 2), (400, 1)]})
KINDS = (KIND,)
DESIGNS = (DESIGN_,)
