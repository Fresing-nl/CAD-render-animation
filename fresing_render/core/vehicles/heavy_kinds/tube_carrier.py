"""A carrier for tubes (task 0889b): 30 to 400 tonnes. A table on wheel pairs with saddles for one large steel tube, or bunks with posts for a pile of pipes."""
from __future__ import annotations

import math

import numpy as np

from . import _cargo, _table                                                                   # noqa: F401 – they bring the shapes
from ._carrier import LOOKS, WHEELS, Carrier, Number, height_field, machine, one, shape, steer_fields
from ._deck import CABS, OVER, deck
from ._steel import BED, FRONT, GREY, Bench, bar, bolts, girder, revolve, rounded, slab
from ._straddle import between

SPAN, BEAR = 2.05, 45.0
TUBES = ((30, .75, 14), (60, 1.1, 18), (120, 1.6, 22), (240, 2.3, 26), (400, 3.0, 30))          # tonnes: a tube's radius, its length
FREE, OPEN = .28, 52.0                          # between table and tube; degrees the saddle holds it to either side


def saddle(v, d):
    """A saddle across the table: two web plates cut round to the tube of radius ``r``, a lining of rubber, ribs, a foot. Its zero: the table's top."""
    b = Bench(v)
    r, t, f = d.r, .06, d.free
    c = .010 if v.close else 0
    a0 = math.radians(OPEN)
    zc = f + r
    a = np.linspace(-a0, a0, v.pick(25, 13, 6))
    R = r + t
    cut = [(R * math.sin(q), zc - R * math.cos(q)) for q in a]
    y1, z1 = cut[-1]
    w = max(y1 + .34, min(d.wide / 2, y1 + .55))
    o = [(-w, .04), (w, .04), (y1 + .20, z1 + .06), *cut[::-1], (-y1 - .20, z1 + .06)]
    for x in (.26, -.26) if v.near else (0,):
        k = .013 if v.near else .27
        b.add(slab("SADDLE PLATE", BED, o, FRONT, x - k, x + k, c, sides=2))
    P = [(0, R * math.sin(q), zc - R * math.cos(q)) for q in a]
    up = [(0, -math.sin(q), math.cos(q)) for q in a]
    b.add(bar("SADDLE BAND", BED, P, [(-.035, -.33), (0, -.33), (0, .33), (-.035, .33)], up=up, angle=32), bar("SADDLE LINING", "rubber", P, [(0, -.29), (t, -.29), (t, .29), (0, .29)], up=up, angle=32))
    b.block("SADDLE FOOT", GREY, (.80, 2 * w + .10, .04), (0, 0, .02), c, 1)
    if v.near:
        m = max(3, round(w / .45))
        for k in range(-m, m + 1):                                   # ribs between the plates, up to the band
            y = k * w / m * .96
            top = zc - math.sqrt(max(R * R - y * y, 0)) - .035 if abs(y) < y1 else z1 + .05 - (abs(y) - y1) * (z1 / max(.2, w - y1))
            if top > .10:
                for s in (1, -1):
                    b.add(slab("SADDLE RIB", BED, [(s * .27, .04), (s * .38, .04), (s * .33, max(.08, top)), (s * .27, max(.08, top))], np.array([[1., 0, 0], [0, 0, 1], [0, 1, 0]]), y - .010, y + .010))
        for s in (1, -1):                                          # eyes for the straps
            b.add(slab("STRAP EYE", "yellow_hose", rounded([(s * (w - .20), z1 * .2 + .04), (s * w, z1 * .2 + .04), (s * w, .30 + z1 * .2), (s * (w - .20), .30 + z1 * .2)], .05, v.pick(3, 1, 1)), FRONT, .275, .30) if z1 > .5 else slab("STRAP EYE", "yellow_hose", rounded([(s * (w - .02), .04), (s * (w + .16), .04), (s * (w + .10), .22), (s * (w - .02), .22)], .04, v.pick(3, 1, 1)), FRONT, -.013, .013))
        if v.close:
            b.add(bolts("SADDLE BOLTS", [(x, y, .04) for x in (-.36, .36) for y in np.linspace(-w, w, 2 * m + 2)], "z", .015, .016))
    b.boxes = [((.7, 2 * w, max(.25, z1 * .6)), (0, 0, max(.25, z1 * .6) / 2))]
    return b.done()


def strap(v, d):
    """A wide strap over a tube, to both sides of its saddle."""
    b = Bench(v)
    r, zc = d.r + .008, d.free + d.r
    ye, ze = d.y, d.z
    D = math.hypot(ye, ze - zc)
    if D <= r + .01:
        return b.done()
    a0 = math.atan2(ze - zc, ye) + math.acos(r / D)                    # where it leaves the tube
    a = np.linspace(a0, math.pi - a0, v.pick(33, 15, 7))
    P = [(0, ye, ze), *((0, r * math.cos(q), zc + r * math.sin(q)) for q in a), (0, -ye, ze)]
    up = [(0, math.cos(a0), math.sin(a0)), *((0, math.cos(q), math.sin(q)) for q in a), (0, -math.cos(a0), math.sin(a0))]
    b.add(bar("STRAP", "yellow_hose", P, [(0, -.06), (.008, -.06), (.008, .06), (0, .06)], up=up, angle=40))
    return b.done()


def bunk(v, d):
    """A beam across with two posts, for a pile of pipes ``wide`` and ``high``."""
    b = Bench(v)
    w, c = d.wide / 2, .008 if v.close else 0
    girder(b, "BUNK", (0, -w - .22, .12), (0, w + .22, .12), (.26, .24), lip=.03, ribs=4)
    b.block("BUNK PAD", "wood", (.22, 2 * w, .04), (0, 0, .26), c, 1)
    for s in (1, -1):
        b.block("BUNK POST", GREY, (.18, .16, d.high), (0, s * (w + .11), .24 + d.high / 2), c, 1, far=True)
        if v.near:
            b.add(slab("BUNK GUSSET", GREY, [(s * (w + .19), .24), (s * (w + .19), .24), (s * (w + .25), .24), (s * (w + .19), .24 + d.high * .5)][1:], FRONT, -.012, .012), revolve("BUNK POST CAP", "yellow_hose", [(0, .03), (.10, .02), (.10, 0), (0, 0)], v.pick(18, 9, 5), "z").moved(t=(0, s * (w + .11), .24 + d.high)))
    if v.close:
        b.add(bolts("BUNK BOLTS", [(x, y, .02) for x in (-.18, .18) for y in (-w, -w * .4, w * .4, w)], "z", .015, .016))
    b.block("BUNK FOOT", GREY, (.46, 2 * w + .3, .02), (0, 0, .01), 0, 0)
    return b.done()


shape("tube_saddle", "Saddle", saddle)
shape("tube_strap", "Strap", strap)
shape("tube_bunk", "Bunk with posts", bunk)


class Layout(Carrier):
    def work(self, got):
        T = got["tonnes"] = got["tonnes"] if got["tonnes"] is not None else 120
        r, long = between(T, TUBES)
        pile = got["load"] == "pipes" or got["load"] == "none" and got["holds"] == "bunks"
        r = self.auto("across", round(2 * r, 1)) / 2
        W = 4.0 if T <= 60 else 5.0 if T <= 240 else 6.0
        least = max(3, math.ceil(T * 1.3 / (2 * BEAR)))
        n = int(self.auto("lines", max(least, math.ceil((long * .55 - 2 * OVER) / SPAN) + 1)))
        if n < least:
            self.clash(f"{T:g} t on {2 * n} wheel pairs is too much: from {least} lines it works", "lines", "tonnes")
        self.tonnes, self.own = T, round(11 * n * (.6 + W / 15), 0)
        cabs = CABS[got["cabs"]]
        xs, ys = [-SPAN * k for k in range(n)], [W / 2 - .66]
        self.pairs("yard", [(k + 1, 1, s, x, s * ys[0]) for k, x in enumerate(xs) for s in (1, -1)], got, driven=lambda k: k in (1, n))
        ends = deck(self, "yard", got, xs, ys, W, cabs, text=f"{T:g}t", boxes="end" if any(cabs) else True, grip=0)
        H, xm = self.height, xs[-1] / 2
        body = 2 * OVER + (n - 1) * SPAN
        if pile:
            p, rows, L = .305, 4, 12.2
            k = max(3, int((W - .9) / (2 * p + .025)))
            wide, high = round(k * (2 * p + .025), 3), round(rows * 2 * p + (rows - 1) * .10, 3)
            m = max(3, round(min(L, body) / 3.2))
            for i in range(m):
                self.put("tube_bunk", "small", (xm + (i / (m - 1) - .5) * min(L * .78, body - 1.2), 0, H), wide=wide, high=high)
            self.top = H + .28
            if got["load"] == "pipes":
                self.put("load_pipes", "load", (xm, 0, self.top), r=p, long=L, n=k, rows=rows, bare=0)
                self.takes(xm - L / 2, xm + L / 2, W / 2, self.top + high)
            self.takes(xm, xm, W / 2, self.top + high)
        else:
            if 2 * r > W + 1.6:
                self.clash(f"A tube of {2 * r:g} m is too wide for this table: {W + 1.6:g} m is the most at {T:g} t", "across", "tonnes")
            L = self.auto("tube", round(long))
            m = 2 if body < 14 else 3
            y1, z1 = (r + .06) * math.sin(math.radians(OPEN)), FREE + r - (r + .06) * math.cos(math.radians(OPEN))
            w = max(y1 + .34, min(W / 2, y1 + .55))
            for i in range(m):
                x = xm + (i / (m - 1) - .5) * (body - 1.8)
                self.put("tube_saddle", "frame", (x, 0, H), r=round(r, 3), wide=W, free=FREE)
                if got["load"] == "tube":
                    self.put("tube_strap", "small", (x + .40, 0, H), r=round(r, 3), free=FREE, y=round(max(w, r + .10), 3), z=.12)
            self.top = H + FREE
            if got["load"] == "tube":
                self.put("load_tube", "load", (xm, 0, self.top), r=round(r, 3), long=L, coat=1)
                self.takes(xm - L / 2, xm + L / 2, max(W / 2, r), self.top + 2 * r)
            self.takes(xm, xm, max(W / 2, w), H + z1 + .1)
        self.load_at = (round(xm, 3), 0.0, round(self.top, 4))
        self.takes(*ends[::-1], W / 2, H)


_F = (Number("tonnes", "Carries", 30, 400, 10, "t", True, "Size"), Number("lines", "Lines of wheels", 3, 9, 1, "", True, "Size"), LOOKS,
      one("cabs", "Cabs under the table", "Look", ("one", "One at the front", 3), ("two", "One at each end", 2), ("none", "None, a radio box", 2)),
      one("load", "It carries", "Load", ("none", "Nothing", 2), ("tube", "One large tube", 4), ("pipes", "A pile of pipes", 3)))
_T = (Number("across", "Across the tube", 1.0, 7.0, .1, "m", True, "Load"), Number("tube", "Length of the tube", 8, 40, 1, "m", True, "Load"))
_H = one("holds", "What stands on it", "Load", ("saddles", "Saddles for one tube", 3), ("bunks", "Bunks for a pile", 2))


def fields(sp):
    more = (_H,) if sp.get("load") in (None, "none") else ()
    if sp.get("load") == "tube" or sp.get("load") in (None, "none") and sp.get("holds") != "bunks":
        more += _T
    return (*_F, *more, height_field("yard"), WHEELS, *steer_fields(sp))


KIND, DESIGN_, FRAME = machine("tube_carrier", "Tube carrier", "Carries one large steel tube in saddles, or a pile of pipes between posts: 30 to 400 t", Layout, fields, lambda lay: f"Tube carrier, {lay.tonnes:g} t", "RAL 2004",
                               order=("look", "cabs", "crab", "radius", "holds", "load", "height", "wheels", "tube", "across", "lines", "tonnes"), lead=("tonnes", "load"), lucky={"tonnes": [(60, 2), (120, 4), (240, 2), (400, 1)]})
KINDS = (KIND,)
DESIGNS = (DESIGN_,)
