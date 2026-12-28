"""A pair of carriers for bridge beams (task 0889b): 100 to 900 tonnes. Two tables on wheel pairs, each with a beam that turns on it; a tube holds them
apart; a cab at each outer end. Sizes: ``tasks/0889/REF-heavy.md`` part 2.
"""
from __future__ import annotations

import math

import numpy as np

from . import _cargo, _table                                                                   # noqa: F401 – they bring the shapes
from ._carrier import LOOKS, TYPES, WHEELS, Carrier, Number, height_field, machine, one, shape, steer_fields
from ._deck import OVER, deck
from ._steel import BED, FRONT, GREY, STEEL, Bench, bolts, girder, revolve, slab
from ._straddle import between

SPAN, BEAR = 1.80, 45.0
# tonnes: how long a beam of that weight is; how wide and how high a box girder
BOX = ((100, 24, 6.0, 1.6), (300, 30, 9.0, 2.3), (600, 32, 11.0, 2.8), (900, 32.6, 12.2, 3.0))
RISE = .62                                      # the turning beam's top above the table


def bolster(v, d):
    """The beam a load lies on: it turns on a ring on the table, ``long`` across; two jaws hold the load at ±``jaw``. Its zero: the table's top."""
    b = Bench(v)
    n = v.pick(64, 28, 10)
    c = .010 if v.close else 0
    R, h, w = d.ring, d.rise, d.long / 2
    if v.near:
        b.add(revolve("TURNING RING", GREY, [(0, 0), (R + .16, 0), (R + .16, .05), (R + .04, .08), (0, .08)], n, "z"), revolve("TURNING RING", STEEL, [(R - .16, .08), (R, .08), (R, .16), (R - .16, .16)], n, "z", closed=True),
              revolve("TURNING RING", BED, [(0, .16), (R + .06, .16), (R + .06, .20), (0, .20)], n, "z"))
        if v.close:
            b.add(bolts("RING BOLTS", [((R + .10) * math.cos(a), (R + .10) * math.sin(a), .05) for a in np.arange(24) * math.pi / 12], "z", .016, .016))
    z0, z1 = .20, h - .06
    girder(b, "BOLSTER", (0, -w, (z0 + z1) / 2), (0, w, (z0 + z1) / 2), (.62, z1 - z0), lip=.05, ribs=max(3, round(w / .5)))
    b.block("BOLSTER PAD", "rubber", (.50, min(2 * w - .3, 2 * d.jaw - .04 if d.jaw else 2 * w - .3), .06), (0, 0, h - .03), c, 1)
    if d.jaw and v.near:
        for s in (1, -1):                                          # jaws: a post with two gussets, a screw with a pad
            y = s * (d.jaw + .20)
            b.block("JAW", GREY, (.30, .10, d.hold), (0, y, z1 + d.hold / 2), c, 1)
            for x in (-.12, .12):
                b.add(slab("JAW GUSSET", GREY, [(y + s * .05, z1), (y + s * .42, z1), (y + s * .05, z1 + d.hold * .85)], FRONT, x - .012, x + .012))
            b.add(revolve("JAW PAD", "rubber", [(0, 0), (.13, 0), (.13, .05), (0, .05)], v.pick(24, 12, 6)).moved(np.diag([1., -s, 1]), (0, y - s * .10, z1 + d.hold * .70)))
            b.add(revolve("JAW SCREW", STEEL, [(0, -.30), (.045, -.30), (.045, .06), (0, .06)], v.pick(14, 7, 5)).moved(np.diag([1., -s, 1]), (0, y - s * .06, z1 + d.hold * .70)))
    return b.done()


def link(v, d):
    """The tube between the two tables: a box in a box, pinned where the length is set. From x = 0 back ``long``."""
    b = Bench(v)
    L, m = d.long, d.long * .52
    girder(b, "LINK", (0, 0, 0), (-m, 0, 0), (.42, .44), lip=.03, ribs=max(2, round(m / 2)))
    girder(b, "LINK INNER", (-m, 0, 0), (-L, 0, 0), (.30, .32), mat=GREY, lip=0)
    if v.near:
        for s in (1, -1):
            b.add(revolve("LINK PIN", STEEL, [(0, 0), (.06, 0), (.06, .05), (0, .05)], v.pick(18, 9, 5)).moved(np.diag([1., s, 1]), (-m + .25, s * .21, 0)))
        for k in range(1, max(2, round((L - m) / .8))):
            b.add(revolve("LINK HOLE", "dark", [(0, .001), (.05, .001), (.05, -.001), (0, -.001)], v.pick(16, 8, 5)).moved(t=(-m - .8 * k + .3, .151, 0)))
    return b.done()


shape("beam_bolster", "Turning beam", bolster)
shape("beam_link", "Link", link)


class Layout(Carrier):
    def work(self, got):
        T = got["tonnes"] = got["tonnes"] if got["tonnes"] is not None else 200
        W = self.auto("width", 3.4 if T <= 250 else 5.0)
        least = max(2, math.ceil(T * .5 * 1.28 / (2 * BEAR)))
        n = int(self.auto("lines", least))
        if n < least:
            self.clash(f"{T / 2:g} t on the {2 * n} wheel pairs of one carrier is too much: from {least} lines it works", "lines", "tonnes")
        what = got["load"]
        Lb, wb, hb = between(T, BOX)
        if what == "i":
            Lb, hb = float(np.interp(T, [100, 200, 900], [30, 38, 42])), float(np.interp(T, [100, 250, 900], [1.9, 2.4, 3.2]))
        Lb = round(Lb * 2) / 2
        unit = 2 * OVER + (n - 1) * SPAN
        apart = self.auto("apart", max(round(Lb * (.80 if what == "i" else .84)), math.ceil(unit + 1.0)))
        if apart < unit + .8:
            self.clash(f"The two carriers touch: from {math.ceil(unit + .8)} m apart it works", "apart", "lines")
        if what != "none" and apart > Lb - 1:
            self.clash(f"The beam is {Lb:g} m long: {math.floor(Lb - 1)} m apart is the most", "apart", "load")
        self.tonnes, self.own = T, round(2 * (7 + 5.5 * n * (.7 + W / 12)), 0)
        a = [-SPAN * k for k in range(n)]
        c = [x - apart for x in a]
        ys = [W / 2 - .60]
        self.pairs("yard", [(k + 1, 1, s, x, s * ys[0]) for k, x in enumerate([*a, *c]) for s in (1, -1)], got, driven=lambda k: k in (1, n + 1, 2 * n))
        if self.clashes and any("touch" in q.text for q in self.clashes):
            return self.takes(-apart, 1, W / 2, 3)
        e0 = deck(self, "yard", got, a, ys, W, (1, 0), text=f"{T:g}t", boxes="end", grip=0)
        e1 = deck(self, "yard", got, c, ys, W, (0, 1), text=f"{T:g}t", boxes="end", grip=0)
        H, t = self.height, TYPES["yard"]
        xa = (a[0] + a[-1]) / 2
        self.put("beam_link", "frame", (e0[1] - .02, 0, H - t.edge / 2 - .03), long=round(e0[1] - e1[0] - .04, 3))
        ring = min(.95, W * .27)
        jaw = 0 if what == "none" else (.42 * hb / 1.8 + .06 if what == "i" else 0)
        w = W * .94 if what != "box" else max(W, wb * .50)
        for k, x in enumerate((xa, xa - apart)):                   # the beams turn: in a bend the load stays straight
            node = f"bolster_{'fr'[k]}"
            self.turns(node, (x, 0, H), "z", 0.0, -30.0, 30.0)
            self.put("beam_bolster", "arm", (x, 0, H), node=node, long=round(w, 2), rise=RISE, ring=round(ring, 2), jaw=round(jaw, 3), hold=.75)
            self.takes(x - .4, x + .4, w / 2, H + RISE + (.75 if jaw else 0))
        self.top = H + RISE
        self.load_at = (round(xa - apart / 2, 3), 0.0, round(self.top, 4))
        if what == "i":
            self.put("load_i_girder", "load", self.load_at, long=Lb, high=round(hb, 2))
        elif what == "box":
            self.put("load_box_girder", "load", self.load_at, long=Lb, wide=round(wb, 1), high=round(hb, 2))
        if what != "none":
            m = self.load_at[0]
            self.takes(m - Lb / 2, m + Lb / 2, wb / 2 if what == "box" else W / 2, self.top + hb + .30)


_F = (Number("tonnes", "Carries", 100, 900, 50, "t", True, "Size"), Number("lines", "Lines of wheels, each of the two", 2, 9, 1, "", True, "Size"), Number("apart", "From beam to beam it lies on", 6, 40, 1, "m", True, "Size"),
      Number("width", "Width of the tables", 3.4, 6.0, .2, "m", True, "Size"), LOOKS,
      one("load", "It carries", "Load", ("none", "Nothing", 2), ("i", "An I-girder of concrete", 3), ("box", "A box girder of a railway bridge", 3)))


def fields(sp):
    return (*_F, height_field("yard"), WHEELS, *steer_fields(sp))


KIND, DESIGN_, FRAME = machine("beam_carrier", "Bridge beam carrier", "Two carriers under the ends of one long beam: 100 to 900 t", Layout, fields, lambda lay: f"Bridge beam carrier, {lay.tonnes:g} t", "RAL 5010",
                               order=("look", "crab", "radius", "load", "height", "wheels", "apart", "lines", "width", "tonnes"), lead=("tonnes", "load"), lucky={"tonnes": [(100, 2), (200, 4), (450, 2), (900, 2)]})
KINDS = (KIND,)
DESIGNS = (DESIGN_,)
