"""A carrier for cable reels (task 0889b): 50 to 400 tonnes. A table on wheel pairs with a cradle: four rollers under the reel's two flanges, so it lies
still and can be turned to pay cable out. Reel sizes: flanges of 3 to 11.4 m.
"""
from __future__ import annotations

import math

import numpy as np

from . import _cargo, _table                                                                   # noqa: F401 – they bring the shapes
from ._carrier import LOOKS, WHEELS, Carrier, Number, height_field, machine, one, shape, steer_fields
from ._deck import CABS, OVER, deck
from ._steel import BED, FRONT, GREY, SIDE, STEEL, Bench, bolts, circle, girder, revolve, rounded, slab, tube
from ._straddle import between

SPAN, BEAR = 2.05, 45.0
# tonnes, cable and reel: flange's radius, width, core's radius
REELS = ((25, 1.5, 2.3, .75), (50, 2.1, 2.8, 1.0), (100, 3.0, 3.6, 1.4), (200, 4.1, 4.5, 1.9), (400, 5.7, 5.2, 2.6))
LEAN = 32.0                                     # degrees from straight down to a roller
FREE = .30                                      # between table and flange


def cradle(v, d):
    """Two pairs of side plates with rollers between them under the flanges of a reel of radius ``r``; its zero: the table's top under the reel."""
    b = Bench(v)
    c = .008 if v.close else 0
    rr, n = d.roller, v.pick(36, 18, 8)
    a = math.radians(LEAN)
    zc = d.free + d.r                                              # the reel's middle
    x = (d.r + rr) * math.sin(a)
    z = zc - (d.r + rr) * math.cos(a)
    foot = max(z, rr + .10)
    for s in (1, -1):
        y0 = s * d.half
        for q in (.17, -.17) if v.near else (0,):                   # the plates each roller hangs between
            o = rounded([(-x - rr * 2.1, .04), (x + rr * 2.1, .04), (x + rr * 1.3, foot + rr * .55), (x - rr * 1.1, foot + rr * .55), (x * .42, max(.12, d.free * .7)), (-x * .42, max(.12, d.free * .7)), (-x + rr * 1.1, foot + rr * .55), (-x - rr * 1.3, foot + rr * .55)], [0, 0, rr * .8, rr * .5, .10, .10, rr * .5, rr * .8], v.pick(5, 2, 1))
            t = .016 if v.near else .17
            holes = [circle(k * x * .68, foot * .42, min(.16, foot * .24), v.pick(20, 10, 6)) for k in (1, -1)] if v.near and foot > .45 else ()
            b.add(slab("CRADLE PLATE", BED, o, SIDE, y0 + q - t, y0 + q + t, c, holes=holes, sides=2))
        b.block("CRADLE FOOT", GREY, (2 * x + rr * 4.4, .56, .04), (0, y0, .02), c, 1)
        b.boxes.append(((2 * x + rr * 3, .4, foot), (0, y0, foot / 2)))
        for k in (1, -1):
            if v.near:
                b.add(revolve("CRADLE ROLLER", "rubber", [(0, .13), (rr - .015, .13), (rr, .115), (rr, -.115), (rr - .015, -.13), (0, -.13)], n).moved(t=(k * x, y0, z)))
                b.add(revolve("ROLLER AXLE", STEEL, [(0, .24), (.06, .24), (.06, -.24), (0, -.24)], v.pick(18, 9, 5)).moved(t=(k * x, y0, z)))
                for q in (1, -1):
                    b.add(revolve("ROLLER BEARING", GREY, [(0, .06), (.12, .06), (.14, .03), (.14, 0), (0, 0)], v.pick(24, 12, 6)).moved(np.diag([1., q, 1]), (k * x, y0 + q * .185, z)))
                for q in (-.5, .5) if v.close else ():
                    b.add(slab("CRADLE RIB", BED, [(y0 - .16, .04), (y0 + .16, .04), (y0 + .16, foot * .7), (y0 - .16, foot * .7)], FRONT, k * x + q * rr * 2.0 - .008, k * x + q * rr * 2.0 + .008))
        if v.close:
            b.add(bolts("CRADLE BOLTS", [(q, y0 + e, .04) for q in np.linspace(-x - rr * 1.9, x + rr * 1.9, 9) for e in (-.24, .24)], "z", .015, .016))
    for k in (1, -1):                                               # what holds the two sides apart; the motor that turns the reel
        girder(b, "CRADLE TIE", (k * (x + rr * .4), -d.half + .18, .24), (k * (x + rr * .4), d.half - .18, .24), (.22, .30), mat=GREY, far=False)
    if v.near:
        b.add(revolve("REEL MOTOR", "castiron", [(0, .62), (.13, .62), (.15, .58), (.15, .28), (.21, .26), (.21, 0), (0, 0)], v.pick(28, 14, 7)).moved(t=(x, d.half + .20, z)))
        for s in (1, -1):                                          # chains that hold the core
            for k in (1, -1):
                b.add(slab("CHAIN EYE", "yellow_hose", rounded([(k * (x + rr * 2.6) - .09, 0), (k * (x + rr * 2.6) + .09, 0), (k * (x + rr * 2.6) + .06, .18), (k * (x + rr * 2.6) - .06, .18)], .04, v.pick(3, 1, 1)), SIDE, s * (d.half + .10) - .014, s * (d.half + .10) + .014, 0, holes=(circle(k * (x + rr * 2.6), .11, .035, v.pick(14, 7, 5)),)))
    return b.done()


def lashing(v, d):
    """Four chains from the table to the reel's axle, a tensioner in each."""
    b = Bench(v)
    n = v.pick(8, 5, 3)
    for s in (1, -1):
        for k in (1, -1):
            p, q = np.array([k * d.x, s * d.y, .12]), np.array([k * .10, s * d.hub, d.z])
            b.add(tube("CHAIN", STEEL, [p, q], .022, n))
            if v.near:
                m, e = p + (q - p) * .16, p + (q - p) * .30
                b.add(tube("CHAIN TENSIONER", "yellow_hose", [m, e], .045, v.pick(12, 6, 4)))
    return b.done()


shape("reel_cradle", "Cradle", cradle)
shape("reel_chains", "Chains", lashing)


class Layout(Carrier):
    def work(self, got):
        T = got["tonnes"] = got["tonnes"] if got["tonnes"] is not None else 200
        r, wide, core = between(T, REELS)
        r = self.auto("flange", round(2 * r, 1)) / 2
        core = max(.5, min(core, r - .5))
        W = 4.0 if T <= 50 else 5.0 if T <= 250 else 6.0
        x_roll = (r + .24) * math.sin(math.radians(LEAN))
        cabs = CABS[got["cabs"]]
        least = max(3, math.ceil(T * 1.35 / (2 * BEAR)), math.ceil((2 * x_roll + 1.6 - 2 * OVER) / SPAN) + 1)
        n = int(self.auto("lines", least))
        if n < least:
            self.clash(f"{T:g} t and a reel of {2 * r:g} m need {least} lines", "lines", "tonnes", "flange")
        self.tonnes, self.own = T, round(12 * n * (.6 + W / 15), 0)
        xs, ys = [-SPAN * k for k in range(n)], [W / 2 - .66]
        self.pairs("yard", [(k + 1, 1, s, x, s * ys[0]) for k, x in enumerate(xs) for s in (1, -1)], got, driven=lambda k: k in (1, n))
        ends = deck(self, "yard", got, xs, ys, W, cabs, text=f"{T:g}t", boxes="end" if any(cabs) else True, grip=0)
        H, xm = self.height, xs[-1] / 2
        half = round(min(wide, W - .5) / 2 - .12, 3)
        wide = round(2 * half + .24, 3)
        self.put("reel_cradle", "frame", (xm, 0, H), r=round(r, 3), half=half, roller=.24, free=FREE)
        self.top = H + FREE
        self.load_at = (round(xm, 3), 0.0, round(self.top, 4))
        if got["load"] != "none":
            self.turns("reel", (xm, 0, H + FREE + r), "y", 0.0, 0.0, 360.0)
            self.put("load_reel", "load", self.load_at, node="reel", r=round(r, 3), wide=wide, core=round(core, 3), cable=.12 if got["load"] == "full" else 0)
            self.put("reel_chains", "small", (xm, 0, H), x=round(x_roll + .24 * 2.6, 3), y=round(half + .10, 3), hub=round(half + .24, 3), z=round(FREE + r, 3))
            self.takes(xm - r, xm + r, max(W, wide) / 2, H + FREE + 2 * r)
        self.takes(*ends[::-1], W / 2, H + 1.0)


_F = (Number("tonnes", "Carries", 50, 400, 25, "t", True, "Size"), Number("flange", "Across the reel's flange", 3.0, 11.4, .2, "m", True, "Size"), Number("lines", "Lines of wheels", 3, 9, 1, "", True, "Size"), LOOKS,
      one("cabs", "Cabs under the table", "Look", ("one", "One at the front", 3), ("two", "One at each end", 2), ("none", "None, a radio box", 2)),
      one("load", "It carries", "Load", ("none", "Nothing", 2), ("full", "A reel full of cable", 4), ("empty", "An empty reel", 1)))


def fields(sp):
    return (*_F, height_field("yard"), WHEELS, *steer_fields(sp))


KIND, DESIGN_, FRAME = machine("reel_carrier", "Reel carrier", "Carries a large cable reel in a cradle with rollers, so it can be turned: 50 to 400 t", Layout, fields, lambda lay: f"Reel carrier, {lay.tonnes:g} t", "RAL 6018",
                               order=("look", "cabs", "crab", "radius", "load", "height", "wheels", "lines", "flange", "tonnes"), lead=("tonnes", "load"), lucky={"tonnes": [(50, 2), (100, 3), (200, 4), (400, 1)]})
KINDS = (KIND,)
DESIGNS = (DESIGN_,)
