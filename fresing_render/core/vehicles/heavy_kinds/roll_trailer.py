"""A roll trailer with its tug (task 0889b): 20, 40 or 62 feet, 40 to 120 tonnes. A flat steel bed 730 mm high with small solid wheels only at its rear; its
front lies on a foot until the tug hooks its gooseneck in. Sizes: ``tasks/0889/REF-heavy.md`` part 2.
"""
from __future__ import annotations

from . import _cargo, _table, _trailed                                                         # noqa: F401 – they bring the shapes
from ._carrier import BEND, LOOKS, Carrier, Number, machine, one, shape
from ._marks import lettering
from ._steel import BED, FRONT, GREY, SIDE, STEEL, TOP, Bench, badge, bolts, circle, girder, rect, revolve, rounded, slab, tube
from ._trailed import FIFTH, JOINT, tug

HIGH, WIDE = .73, 2.50
SIZES = {"20": 6.10, "40": 12.35, "62": 18.90}
LOADS = {"20": (40, 60), "40": (40, 100), "62": (80, 120)}


def bed(v, d):
    """The bed: two long beams, cross beams, a wooden or a steel deck, a slot in front for the gooseneck, a foot, pockets and eyes along the sides. Zero: its
    front end on the ground."""
    b = Bench(v)
    L, w, H = d.long, WIDE / 2, HIGH
    c = .008 if v.close else 0
    smooth = d.look == "smooth"
    dz, t = d.deep, .05
    b.boxes = [((L, 2 * w, dz), (-L / 2, 0, H - dz / 2))]
    if not v.near:
        b.block("BED", BED, (L, 2 * w, dz), (-L / 2, 0, H - dz / 2), 0, 0)
        return b.done()
    if smooth:                                                     # a plate deck with ribs one walks on
        b.add(slab("DECK", BED, rounded(rect(-L, -w + .003, 0, w - .003, .001, 1), .10, v.pick(5, 2, 1)), TOP, H - t, H, c))
        for k in range(1, max(3, round(L / 1.5))):
            m = max(3, round(L / 1.5))
            b.add(slab("DECK COAT", "deck_coat", rect(-L * (k + 1) / m + .05 if k < m - 1 else -L + .10, -w + .16, -L * k / m - .05, w - .16, .04, 2), TOP, H, H + .0015))
    else:                                                          # planks along, between steel edges
        n = 14
        g = (2 * w - .24) / n
        for k in range(n):
            b.block("PLANK", "wood", (L - .30, g - .008, t), (-L / 2, -w + .12 + g * (k + .5), H - t / 2 - .004), .004 if v.close else 0, 1)
        for x in (-.075, -L + .075):
            b.block("DECK END", BED, (.15, 2 * w - .006, t), (x, 0, H - t / 2), c, 1)
    for s in (1, -1):
        b.block("EDGE BEAM", BED, (L - .006, .12, .22), (-L / 2, s * (w - .06), H - .113), c, 1)
        y = s * .62
        girder(b, "LONG BEAM", (-.02, y, H - t - (dz - t) / 2), (-L + .02, y, H - t - (dz - t) / 2), (.16, dz - t), lip=.04, ribs=max(3, round(L / 1.4)), far=False)
        m = max(4, round(L / .75))
        for k in range(m):                                         # lashing eyes between, pockets for the posts
            x = -L * (k + .5) / m
            if k % 2:
                b.add(slab("LASHING EYE", "yellow_hose", rounded([(x - .08, H - .06), (x + .08, H - .06), (x + .055, H - .20), (x - .055, H - .20)], .03, v.pick(3, 1, 1)), SIDE, s * w, s * (w + .022), 0, holes=(circle(x, H - .135, .032, v.pick(14, 7, 5)),)))
            else:
                b.add(slab("POST POCKET", "dark", rect(x - .06, H - .19, x + .06, H - .04, .01, 1), SIDE, s * (w - .001), s * (w + .002)), slab("POST POCKET FRAME", GREY, rect(x - .09, H - .21, x + .09, H - .02, .02, 2), SIDE, s * w, s * (w + .012), 0, holes=(rect(x - .06, H - .19, x + .06, H - .04, .01, 1),)))
        lettering(b, d.text, (-L * .5, s * (w + .002), H - .12), (0, s, 0), .13)
        badge(b, (-L * .5 - .62, s * (w + .003), H - .12), (0, s, 0), .14)
        for x0, x1 in ((0, 1), (-L, -1)):
            for k in range(3):
                b.add(slab("STRIPES", "yellow_hose" if k % 2 == 0 else "black", rect(s * (w - .04) - s * k * .16, H - .20, s * (w - .04) - s * (k + 1) * .16, H - .03, 0.001, 1), FRONT, x0, x0 + x1 * .002))
    k = max(3, round(L / .95))
    for i in range(k + 1):
        b.block("CROSS BEAM", BED, (.10, 2 * w - .20, .16), (-.06 - (L - .12) * i / k, 0, H - t - .08), 0, 0)
    # the slot for the gooseneck: two plates, a pin; the foot it stands on without the tug
    b.block("NECK SLOT", GREY, (.106, 1.10, dz - .08), (-.06, 0, H - t - (dz - .08) / 2), c, 1)
    b.add(slab("NECK SLOT HOLE", "dark", rect(-.34, H - dz + .10, .34, H - .16, .03, 3), FRONT, -.012, -.006))
    b.block("FRONT FOOT", GREY, (.70, 1.70, .10), (-1.0, 0, d.foot), .02 if v.close else 0, 1)
    for s in (1, -1):
        b.block("FRONT FOOT", GREY, (.30, .20, H - dz - d.foot + .06), (-1.0, s * .62, (H - dz + d.foot) / 2 + .02), c, 1)
    # the rocking beams of its wheels
    n = v.pick(28, 14, 7)
    for x in d.axles:
        for s in (1, -1):
            b.block("AXLE SADDLE", GREY, (.40, .26, H - dz - d.r + .04), (x, s * .62, (H - dz + d.r) / 2 + .01), c, 1)
        b.add(tube("AXLE", STEEL, [(x, -w + .16, d.r), (x, w - .16, d.r)], .06, n))
    if len(d.axles) == 2:
        for s in (1, -1):
            girder(b, "ROCKING BEAM", (d.axles[0] + .1, s * .62, d.r + .02), (d.axles[1] - .1, s * .62, d.r + .02), (.16, .18), mat=GREY, far=False, lip=.02)
    return b.done()


def neck(v, d):
    """The gooseneck: hooked into the bed's slot in front, bent up to the tug's fifth wheel. Zero: the bed's front end on the ground; x points ahead."""
    b = Bench(v)
    c = .010 if v.close else 0
    J, zk, z0 = d.ahead, FIFTH, HIGH - .30
    o = rounded([(-.42, z0 - .10), (.34, z0 - .12), (.95, zk - .10), (J + .42, zk + .012), (J + .42, zk + .15), (J - .4, zk + .24), (.80, zk + .20), (.12, z0 + .17), (-.42, z0 + .10)], [.02, .20, .30, .03, .05, .30, .30, .15, .02], v.pick(6, 3, 1))
    for y in (.26, -.26) if v.near else (0,):
        k = .03 if v.near else .30
        b.add(slab("GOOSENECK", GREY, o, SIDE, y - k, y + k, c, sides=2))
    b.boxes = [((J + .4, .6, .3), (J / 2, 0, zk))]
    if v.near:
        b.block("GOOSENECK PLATE", GREY, (.95, .84, .03), (J, 0, zk + .016), c, 1)
        b.add(revolve("KING PIN", STEEL, [(0, 0), (.025, 0), (.025, -.05), (.036, -.055), (.036, -.09), (0, -.09)], v.pick(20, 10, 5), "z").moved(t=(J, 0, zk)))
        for x, z in ((.62, zk - .12), (1.5, zk + .10), (J - .55, zk + .11), (.05, z0)):
            b.block("GOOSENECK RIB", GREY, (.16, .48, .16), (x, 0, z), 0, 0)
        b.block("GOOSENECK HEAD", BED, (.05, .72, .42), (J + .34, 0, zk + .22), c, 1)
        for k, m in enumerate(("red_hose", "yellow_hose")):
            b.add(tube("AIR HOSE", m, [(J + .37, -.12 + .24 * k, zk + .32), (J + .62, -.10 + .2 * k, zk + .14), (J + .95, -.05 + .1 * k, zk + .22)], .013, v.pick(8, 5, 3), spline=v.pick(5, 2, 0)))
        lettering(b, "7", (J - .15, .291, zk + .10), (0, 1, 0), .12)
        if v.close:
            b.add(bolts("GOOSENECK BOLTS", [(x, .29, z0 + q) for x in (-.02, .14) for q in (-.03, .07)], "y", .016, .016))
    return b.done()


shape("roll_bed", "Bed", bed)
shape("roll_neck", "Gooseneck", neck)


class Layout(Carrier):
    rest = {"bend": 0.0}

    def work(self, got):
        ft = got["feet"]
        L, (lo, hi) = SIZES[ft], LOADS[ft]
        T = got["tonnes"] = got["tonnes"] if got["tonnes"] is not None else hi if ft != "62" else 120
        if not lo <= T <= hi:
            self.clash(f"A trailer of {ft} feet is made for {lo} to {hi} t", "tonnes", "feet")
        got["bend"] = got["bend"] if got["bend"] is not None else 0.0
        self.tonnes, self.own, self.height = T, round(7.5 + .42 * L + 3.0, 1), HIGH
        tug(self, got)
        ahead = 1.95                                               # from the bed's front to the king pin
        x0 = -JOINT - ahead
        r, w = .28, .40
        n = 1 if T <= 40 else 2
        axles = [-L + .95 + .75 * k for k in range(n)][::-1]
        if L < 7:
            axles = [-L + .75 + .68 * k for k in range(n)][::-1]
        self.put("roll_bed", "table", (x0, 0, 0), node="rear", long=L, deep=.36, look=got["look"], text=f"{T:g}t", axles=tuple(round(x, 3) for x in axles), r=r, foot=.16)
        self.put("roll_neck", "small", (x0, 0, 0), node="rear", ahead=ahead)
        for k, x in enumerate(axles):
            for s, q in ((1, "l"), (-1, "r")):
                for j, y in enumerate((.90, .36)):
                    self.wheel(f"wheel_{k + 1}{q}{j + 1}", x0 + x, s * y, r, w if j == 0 else .30, on="rear", driven=False)
        xm = x0 - L / 2
        self.top, self.load_at = HIGH, (round(xm, 3), 0.0, HIGH)
        self.takes(x0 - L, 1.31, 1.25, 3.25)
        what = got["load"]
        if what == "containers":
            f = 20 if ft == "20" else 40
            paint = ("mark_green", "reel_grey", "primer", "slab_steel")
            for k, (x, z) in enumerate([((j - 1) * 6.2, 0) for j in range(3)] if ft == "62" else [(0, 0), (0, 2.591)]):
                self.put("load_container", "load", (xm + x, 0, HIGH + z), node="rear", ft=20 if ft == "62" else f, high=2.591, mat=paint[k])
            self.takes(x0 - L, x0, 1.25, HIGH + 2.591 * (2 if ft != "62" else 1))
        elif what == "transformer":
            a, c, h = round(min(L * .62, 7.5), 2), 2.9, 3.4
            self.put("load_transformer", "load", self.load_at, node="rear", long=a, wide=c, high=h)
            self.takes(xm - a / 2, xm + a / 2, c / 2, HIGH + h + .2)


_F = (one("feet", "Length", "Size", ("20", "20 feet", 2), ("40", "40 feet", 4), ("62", "62 feet", 1)), Number("tonnes", "Carries", 40, 120, 20, "t", True, "Size"), LOOKS, BEND,
      one("load", "It carries", "Load", ("none", "Nothing", 2), ("containers", "Containers", 4), ("transformer", "A transformer", 2)))


def fields(sp):
    return _F


KIND, DESIGN_, FRAME = machine("roll_trailer", "Roll trailer with tug", "A low trailer with small wheels at its rear, pulled into a ship by a harbour tug: 40 to 120 t", Layout, fields,
                               lambda lay: f"Roll trailer {lay.got['feet']} ft, {lay.tonnes:g} t", "RAL 5002", order=("look", "bend", "load", "tonnes", "feet"), lead=("feet", "load"))
KINDS = (KIND,)
DESIGNS = (DESIGN_,)
