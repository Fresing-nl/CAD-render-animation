"""A carrier for hot slabs (task 0889b): 60 to 200 tonnes. The pot carrier's head and joint, then a frame like a bridge that backs over a pile of slabs; two
pairs of tongs come down on both sides, grip it and lift it off the floor. Sizes: ``tasks/0889/REF-heavy.md`` part 2 ("Slab carrier").
"""
from __future__ import annotations

import math

import numpy as np

from . import _cargo, _table                                                                   # noqa: F401 – they bring the shapes
from ._carrier import BEND, LOOKS, Carrier, Number, machine, one, shape
from ._head import bend_cylinders
from ._marks import lettering
from ._steel import BED, FRONT, GREY, STEEL, Bench, badge, bar, bolts, girder, revolve, rounded, slab, tube
from ._straddle import between
from .pot_carrier import FRONT_, rear_wheels, tractor

# tonnes: length, width, the big wheels' radius and width, how long a pile, how high at most
ROWS = ((60, 12.4, 5.2, 1.00, .66, 6.5, .9), (100, 13.6, 5.6, 1.15, .74, 7.5, 1.15), (200, 15.6, 6.4, 1.38, .92, 9.0, 1.5))
WIDE = 1.9                                      # a slab
UP = .55                                        # so high it can carry the pile


def frame(v, d):
    """The bridge over the pile: a neck that rises, two long beams, cross beams, two legs down to the big wheels. Zero: the ground under the joint."""
    b = Bench(v)
    c = .012 if v.close else 0
    r, y, zt, h = d.r, d.y, d.top, d.deep
    xa, xr, x0 = d.axle, d.rear, d.start
    n = v.pick(28, 14, 7)
    girder(b, "NECK", (-.40, 0, d.rh * 1.08), (x0 + .30, 0, zt - .10), (.62, d.rh * .52), (.95, h * 1.15), lip=.05, ribs=3)
    girder(b, "FRONT BEAM", (x0, -y - .18, zt), (x0, y + .18, zt), (.80, h * 1.1), lip=.05, ribs=3)
    if v.near:
        for z in (d.rh * .84, d.rh * 1.32):
            o = rounded([(.18, -.20), (.18, .20), (-.12, .30), (-.60, .36), (-.60, -.36), (-.12, -.30)], .09, v.pick(5, 2, 1))
            b.add(slab("NECK EYE", GREY, o, np.eye(3), z - .05, z + .05, .01 if v.close else 0, sides=2))
        bend_cylinders(b, .62, -.92, .46, d.rh * 1.08)
    for s in (1, -1):
        girder(b, "LONG BEAM", (x0, s * y, zt), (xr, s * y, zt), (.42, h), lip=.04, ribs=7)
        # the leg: from the beam out and down to the axle
        ya = d.wheel_y - d.wheel_w / 2 - .26
        girder(b, "LEG", (xa, s * y, zt - h * .4), (xa, s * ya, r - .12), (.95, .44), (.62, .34), up=(0, s, 0), lip=.03, ribs=2)
        b.add(revolve("AXLE", GREY, [(0, .34), (.25, .34), (.30, .26), (.30, -.24), (0, -.24)], n).moved(np.diag([1., s, 1]), (xa, s * ya, r)))
        if v.close:
            b.add(bolts("AXLE BOLTS", [(xa + .24 * math.cos(a), s * (ya - .24), r + .24 * math.sin(a)) for a in np.arange(12) * math.pi / 6], "-y" if s > 0 else "y", .016, .02))
        a = np.radians(np.linspace(18, 162, v.pick(17, 8, 4)))
        P = [(xa + (r + .13) * math.cos(q), s * d.wheel_y, r + (r + .13) * math.sin(q)) for q in a]
        U = [(math.cos(q), 0, math.sin(q)) for q in a]
        ww = d.wheel_w / 2 + .04
        b.add(bar("MUDGUARD", BED, P, [(-.012, -ww), (.012, -ww), (.012, ww), (-.012, ww)], up=U, angle=32))
        if v.near:
            b.add(bar("MUDGUARD EDGE", BED, P, [(-.10, s * ww - .008), (.012, s * ww - .008), (.012, s * ww + .008), (-.10, s * ww + .008)], up=U, angle=32))
            for e in (.55, -.55):
                b.add(tube("GUARD ARM", GREY, [(xa + e, s * (y + .18), zt - .05), (xa + e, s * (d.wheel_y - ww * .5), r + math.sqrt((r + .115) ** 2 - e * e))], .045, v.pick(12, 7, 4)))
            lettering(b, d.text, ((x0 + xa) / 2 + .8, s * (y + .222), zt), (0, s, 0), min(.36, h * .55))
            badge(b, (xr + .60, s * (y + .216), zt), (0, s, 0), .24)
        b.lamp("TAIL LAMP", f"tail_{'l' if s > 0 else 'r'}", "tail", (.04, .18, .12), (xr - .02, s * y, zt), (-1, 0, 0), .015, "lens_red")
        b.lamp("WORK LAMP", f"work_r{'l' if s > 0 else 'r'}", "work", (.10, .20, .12), (x0 - .55, s * (y - .30), zt - h * .5 - .06), (-.7, 0, -.7), .02, "white_lamp")
    for x in (xa, xr + .22):
        girder(b, "CROSS BEAM", (x, -y - .20, zt + .02), (x, y + .20, zt + .02), (.55 if x == xa else .36, h * .95), lip=.04, ribs=2)
    if v.near:
        b.add(slab("HEAT SHIELD", "galv", [(-y, zt - h * .55), (y, zt - h * .55), (y, d.low), (-y, d.low)], FRONT, x0 - .50, x0 - .46))
        for q in np.linspace(-y * .85, y * .85, 6):
            b.block("SHIELD RIB", "galv", (.05, .06, zt - h * .55 - d.low), (x0 - .43, q, (zt - h * .55 + d.low) / 2), 0, 0)
        for x in d.tongs:                                             # the lifting cylinders stand on the beams, over every pair of tongs
            for s in (1, -1):
                b.block("CYLINDER FOOT", GREY, (.46, .52, .08), (x, s * y, zt + h / 2 + .04), c, 1)
                b.add(revolve("LIFT CYLINDER", "castiron", [(0, .05), (.17, .05), (.17, d.stroke + .28), (.13, d.stroke + .34), (0, d.stroke + .34)], n, "z").moved(t=(x, s * y, zt + h / 2)))
                b.add(tube("CYLINDER PIPE", STEEL, [(x + .19, s * y, zt + h / 2 + d.stroke + .2), (x + .24, s * y, zt + h / 2 + .30), (x + .24, s * y, zt + h / 2 + .06)], .022, v.pick(9, 5, 3)))
        for s in (1, -1):
            b.add(tube("OIL PIPE", STEEL, [(x0 - .3, s * (y + .17), zt + h / 2 + .035), (xr + .4, s * (y + .17), zt + h / 2 + .035)], .022, v.pick(9, 5, 3)))
    return b.done()


def tongs(v, d):
    """One pair of tongs: two legs with claws under the pile's edges, a beam between them under the bridge, rods up into the cylinders. Zero: the ground under
    the pile as it stands; everything goes up with it."""
    b = Bench(v)
    c = .010 if v.close else 0
    w, zb, y = d.wide / 2, d.beam, d.y
    girder(b, "TONG BEAM", (0, -w - .52, zb), (0, w + .52, zb), (.46, .34), lip=.03, ribs=3)
    n = v.pick(24, 12, 6)
    for s in (1, -1):
        o = rounded([(s * (w + .16), zb + .10), (s * (w + .50), zb + .10), (s * (w + .42), .40), (s * (w + .34), .02), (s * (w - .16), .02), (s * (w - .16), .085), (s * (w + .10), .115), (s * (w + .13), .40)], [.10, .10, .12, .10, 0, 0, .06, .12], v.pick(4, 2, 1))
        for x in (-.22, .22, 0) if v.near else (0,):
            k = .035 if v.near else .24
            b.add(slab("TONG", BED, o, FRONT, x - k, x + k, c, sides=2))
        if v.near:
            b.block("TONG SHOE", "castiron", (.70, .24, .05), (0, s * (w - .05), .090), c, 1)
            b.block("TONG BACK", GREY, (.42, .05, zb - .60), (0, s * (w + .40), zb / 2 + .10), 0, 0)
            b.add(tube("TONG PIN", STEEL, [(-.30, s * (w + .33), zb), (.30, s * (w + .33), zb)], .07, n))
        b.add(tube("LIFT ROD", "chrome", [(0, s * y, zb), (0, s * y, d.rod)], .085, n))
        b.boxes.append(((.5, .5, zb), (0, s * (w + .25), zb / 2)))
    return b.done()


shape("slab_frame", "Bridge", frame)
shape("slab_tongs", "Tongs", tongs)


class Layout(Carrier):
    rest = {"bend": 0.0, "lift": 0.0}

    def work(self, got):
        T = got["tonnes"] = got["tonnes"] if got["tonnes"] is not None else 120
        L, W, r, w, pile, most = between(T, ROWS)
        L, W, r, w, pile = round(L, 1), round(W, 1), round(r, 2), round(w, 2), round(pile, 1)
        got["bend"] = got["bend"] if got["bend"] is not None else 0.0
        n = int(np.clip(round(T * .95 / (pile * WIDE * .25 * 7.8)), 1, 5))
        full = got["load"] == "slabs"
        lift = got["lift"] = got["lift"] if got["lift"] is not None else (.40 if full else .30)
        rh = round(min(r * .84, 1.02), 3)
        xj = tractor(self, got, T, W, rh, .62)
        rear = FRONT_ - L
        axle = round(rear + max(r * .8, 1.3), 3)
        wy = round(W / 2 - w / 2, 3)
        y = round(WIDE / 2 + .20, 3)
        deep = round(.50 + .0015 * T, 3)
        hp = 5 * .25 + 4 * .02 + .11
        beam = round(hp + .34, 3)                                      # the tongs' beam over the highest pile
        top = round(beam + UP + .17 + .10 + deep / 2, 3)
        start = round(xj - 1.55, 3)
        xm = round((start - .55 + rear) / 2, 3)
        long = round(min(pile, start - .75 - rear + 1.2), 2)
        at = [round(xm + s * long * .27, 3) for s in (1, -1)]
        if abs(at[1] - axle) < .75:                                    # the leg stands beside the pile, not where the tongs are
            at[1] = round(axle + .95, 3)
        self.tonnes, self.own, self.height = T, round(34 + .42 * T, 0), round(top + deep / 2, 2)
        self.put("slab_frame", "frame", (xj, 0, 0), node="rear", r=r, rh=rh, y=y, top=top, deep=deep, start=round(start - xj, 3), axle=round(axle - xj, 3), rear=round(rear - xj, 3), wheel_y=wy, wheel_w=w, text=f"{T:g}t",
                 tongs=tuple(round(x - xj, 3) for x in at), stroke=UP, low=1.05)
        rear_wheels(self, axle, wy, r, w)
        self.slides("tongs", (xm, 0, 0), "z", lift, UP, on="rear")
        for x in at:
            self.put("slab_tongs", "arm", (x, 0, lift), node="tongs", wide=WIDE + .04, beam=beam, y=y, rod=round(top + deep / 2 + .10, 3))
        xl = round(min(xm, start - .66 - long / 2), 3)                 # the pile ends before the shield
        self.top, self.load_at = round(.115 + lift, 3), (xl, 0.0, round(.115 + lift, 4))
        high = top + deep / 2 + UP + .36
        if full:
            self.put("load_slabs", "load", self.load_at, node="tongs", long=long, wide=WIDE, thick=.25, n=n, gap=.02, foot=0)
            self.takes(xl - long / 2, xl + long / 2, WIDE / 2, high)
        self.takes(rear - .05, FRONT_, W / 2, high)


_F = (Number("tonnes", "Carries", 60, 200, 20, "t", True, "Size"), LOOKS, BEND, one("load", "It carries", "Load", ("none", "Nothing", 2), ("slabs", "A pile of slabs", 4)), Number("lift", "Tongs raised", 0.0, UP, .05, "m", True, "How it stands"))


def fields(sp):
    return _F


KIND, DESIGN_, FRAME = machine("slab_carrier", "Slab carrier", "Backs over a pile of hot slabs, grips it with tongs and carries it off: 60 to 200 t", Layout, fields, lambda lay: f"Slab carrier, {lay.tonnes:g} t", "RAL 2008",
                               order=("look", "bend", "lift", "load", "tonnes"), lead=("tonnes", "load"), lucky={"tonnes": [(60, 2), (120, 4), (200, 1)]})
KINDS = (KIND,)
DESIGNS = (DESIGN_,)
