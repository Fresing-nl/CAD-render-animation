"""A lift trailer for cassettes with its tug (task 0889b): it backs into a steel cassette, lifts it 20 cm off the floor and carries it aboard. The one real
size with a number in ``tasks/0889/REF-heavy.md`` part 2 takes 62 t; 40 and 90 t stand beside it as one line of wheels less and more.
"""
from __future__ import annotations

import numpy as np

from . import _cargo, _table, _trailed                                                         # noqa: F401 – they bring the shapes
from ._carrier import BEND, LOOKS, Carrier, Number, machine, one, shape
from ._marks import lettering
from ._steel import BED, FRONT, GREY, SIDE, STEEL, TOP, Bench, badge, girder, rect, revolve, rounded, slab, tube
from ._trailed import FIFTH, JOINT, tug

LONG, WIDE, HIGH = 12.0, 2.60, .80              # the cassette
INSIDE = 1.66                                   # between its two skirts
LOW, STROKE = .60, .28                          # the platform's top when it drives in; how far it rises
LINES = {"40": 2, "62": 3, "90": 4}


def platform(v, d):
    """The long narrow bed on its lines of small wheels, a gooseneck up to the tug. ``up`` = how far it has risen. Zero: the king pin on the ground."""
    b = Bench(v)
    L, w, z = d.long, d.wide / 2, LOW + d.up
    c = .008 if v.close else 0
    smooth = d.look == "smooth"
    x0 = -d.ahead
    e = .26
    o = rounded(rect(x0 - L, -w, x0, w, .001, 1), .12 if smooth else .02, v.pick(6, 2, 1))
    b.boxes = [((L, 2 * w, e), (x0 - L / 2, 0, z - e / 2)), ((d.ahead + .4, .7, .3), (-d.ahead / 2, 0, FIFTH + .1))]
    b.add(slab("BED", BED, o if v.near else [(x0 - L, -w), (x0, -w), (x0, w), (x0 - L, w)], TOP, z - .04 if v.near else z - e, z, c))
    p = rounded([(x0 - .55, z - .24), (x0 + .20, z - .24), (x0 + .55, FIFTH - .06), (.42, FIFTH + .012), (.42, FIFTH + .16), (-.40, FIFTH + .28), (x0 + .42, FIFTH + .28), (x0 + .06, z - .01), (x0 - .55, z - .01)], [.02, .16, .20, .03, .05, .24, .20, .05, .02], v.pick(6, 3, 1))
    for y in (.32, -.32) if v.near else (0,):                      # the gooseneck: at the bed it is as high as the bed stands
        k = .03 if v.near else .36
        b.add(slab("GOOSENECK", BED, p, SIDE, y - k, y + k, c, sides=2))
    if not v.near:
        return b.done()
    n = v.pick(26, 12, 6)
    for s in (1, -1):
        b.block("SIDE BEAM", BED, (L - .006, .10, e - .003), (x0 - L / 2, s * (w - .047), z - (e + .003) / 2), c, 1)
        girder(b, "INNER BEAM", (x0, s * .34, z - .04 - e / 2), (x0 - L, s * .34, z - .04 - e / 2), (.10, e - .04), lip=.02, ribs=6, far=False)
        b.block("SIDE LINE", "yellow_hose", (L - .3, .004, .05), (x0 - L / 2, s * (w + .004), z - .06), 0, 0)
        lettering(b, d.text, (x0 - .9, s * (w + .004), z - .17), (0, s, 0), .11)
        badge(b, (x0 - 1.6, s * (w + .005), z - .17), (0, s, 0), .12)
        b.lamp("TAIL LAMP", f"tail_{'l' if s > 0 else 'r'}", "tail", (.03, .16, .07), (x0 - L - .012, s * (w - .18), z - .12), (-1, 0, 0), .01, "lens_red")
    for k in range(max(4, round(L / 1.2)) + 1):
        b.block("CROSS BEAM", BED, (.10, 2 * w - .12, e - .06), (x0 - .06 - (L - .12) * k / max(4, round(L / 1.2)), 0, z - .04 - (e - .06) / 2), 0, 0)
    for k in range(max(3, round(L / 2.0))):                        # pads that carry the cassette
        x = x0 - L * (k + .5) / max(3, round(L / 2.0))
        b.block("BED PAD", "rubber", (.40, 2 * w - .30, .012), (x, 0, z + .005), .004 if v.close else 0, 1)
    for x in d.axles:                                              # every line: a frame with a swinging arm and a cylinder that lifts the bed
        for s in (1, -1):
            b.block("WHEEL ARM", GREY, (.52, .07, .13), (x + .20, s * .33, d.r + .10 + d.up * .4), c, 1)
            b.add(tube("LINE CYLINDER", "castiron", [(x + .05, s * .33, z - .06), (x + .02, s * .33, z - .20)], .07, n), tube("LINE CYLINDER", "chrome", [(x + .02, s * .33, z - .20), (x, s * .33, d.r + .03)], .045, n))
        b.add(tube("AXLE", STEEL, [(x, -.72, d.r), (x, .72, d.r)], .05, n))
    b.block("GOOSENECK PLATE", GREY, (.90, .84, .03), (0, 0, FIFTH + .016), c, 1)
    b.add(revolve("KING PIN", STEEL, [(0, 0), (.025, 0), (.025, -.05), (.036, -.055), (.036, -.09), (0, -.09)], v.pick(20, 10, 5), "z").moved(t=(0, 0, FIFTH)))
    for x, zz in ((x0 + .62, FIFTH + .10), (-.70, FIFTH + .14), (-.05, FIFTH + .10)):
        b.block("GOOSENECK RIB", BED, (.16, .60, .16), (x, 0, zz), 0, 0)
    b.block("PUMP", "panel_grey", (.70, .58, .34), (x0 + 1.05, 0, FIFTH + .42), .03 if v.close else 0, 2)
    for k, m in enumerate(("red_hose", "yellow_hose", "black")):
        b.add(tube("AIR HOSE", m, [(.42, -.12 + .12 * k, FIFTH + .10), (.66, -.10 + .1 * k, FIFTH + .04), (.95, -.05 + .05 * k, FIFTH + .16)], .013, v.pick(8, 5, 3), spline=v.pick(5, 2, 0)))
    return b.done()


def cassette(v, d):
    """The cassette: a deck on two long skirts, open at both ends so that the platform drives in. Zero: under its middle, on what its skirts stand on."""
    b = Bench(v)
    L, w, H, i = LONG, WIDE / 2, HIGH, INSIDE / 2
    c = .008 if v.close else 0
    b.block("CASSETTE DECK", GREY, (L, 2 * w, .12), (0, 0, H - .06), c, 1, far=True)
    for s in (1, -1):
        b.boxes.append(((L, w - i, H - .12), (0, s * (w + i) / 2, (H - .12) / 2)))
        b.block("CASSETTE SKIRT", GREY, (L, .05, H - .12), (0, s * (i + .025), (H - .12) / 2), 0, 0)
        b.block("CASSETTE FOOT", GREY, (L, w - i, .06), (0, s * (w + i) / 2, .03), c, 1)
        if v.near:
            for k in range(13):
                x = -L / 2 + .02 + (L - .04) * k / 12
                b.add(slab("CASSETTE RIB", GREY, [(s * (i + .04), .05), (s * (w - .02), .05), (s * (w - .02), H - .11), (s * (i + .04), H - .11)], FRONT, x - .012, x + .012))
            for k in range(12):
                x = -L / 2 + L * (k + .5) / 12
                if k % 3 == 1:
                    b.add(tube("LASHING RING", "yellow_hose", [(x + .06 * np.cos(a), s * (w + .012), H - .09 + .05 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 14, endpoint=False)], .012, 6, closed=True))
            for x in (L / 2, -L / 2):
                q = 1 if x > 0 else -1
                b.add(slab("STRIPES", "yellow_hose", rect(s * (i + .06), .08, s * (w - .04), H - .16, .001, 1), FRONT, x, x + q * .002))
                for k in range(3):
                    y0 = .10 + .19 * k
                    b.add(slab("STRIPES", "black", [(s * (i + .06), y0), (s * (w - .04), y0 + .10), (s * (w - .04), y0 + .19), (s * (i + .06), y0 + .09)], FRONT, x + q * .001, x + q * .003))
    if v.near:
        b.add(slab("CASSETTE COAT", "deck_coat", rect(-L / 2 + .12, -w + .12, L / 2 - .12, w - .12, .05, 3), TOP, H, H + .0015))
        for x in np.linspace(-L / 2 + 1.2, L / 2 - 1.2, 9):
            b.block("CASSETTE BEAM", GREY, (.12, 2 * i, .08), (x, 0, H - .155), 0, 0)
    return b.done()


shape("cassette_bed", "Lift trailer", platform)
shape("cassette", "Cassette", cassette)


class Layout(Carrier):
    rest = {"bend": 0.0}                                              # (how far the bed has risen stays drawn: its cylinders are part of it)

    def work(self, got):
        T, n = float(got["tonnes"]), LINES[got["tonnes"]]
        got["bend"] = got["bend"] if got["bend"] is not None else 0.0
        load = got["load"]
        up = got["lift"] = got["lift"] if got["lift"] is not None else (.22 if load != "none" else 0.0)
        self.tonnes, self.own, self.height = T, round(9 + 2.2 * n, 1), LOW + up
        tug(self, got)
        ahead, long = 2.15, LONG - .15
        r, w = .23, .30
        x0 = -JOINT - ahead
        axles = [round(-ahead - long + .75 + .86 * k, 3) for k in range(n)][::-1]
        self.put("cassette_bed", "table", (-JOINT, 0, 0), node="rear", ahead=ahead, long=long, wide=1.50, up=up, look=got["look"], text=f"{T:g}t", axles=tuple(axles), r=r)
        for k, x in enumerate(axles):
            for s, q in ((1, "l"), (-1, "r")):
                for j, y in enumerate((.57, .17)):
                    self.wheel(f"wheel_{k + 1}{q}{j + 1}", -JOINT + x, s * y, r, w if j == 0 else .24, on="rear", driven=False)
        self.top = LOW + up
        xm = round(x0 - .02 - LONG / 2, 3)
        self.load_at = (xm, 0.0, round(max(0.0, self.top + .012 - (HIGH - .12 - .08)), 4))
        self.takes(x0 - long, 1.31, 1.25, 3.25)
        if load != "none":
            z = self.load_at[2]
            self.put("cassette", "load", (xm, 0, z), node="rear")
            top = z + HIGH
            if load == "containers":
                for k, m in enumerate(("primer", "mark_green")):
                    self.put("load_container", "load", (xm, 0, top + 2.591 * k), node="rear", ft=40, high=2.591, mat=m)
                h = 5.2
            elif load == "coils":
                self.put("load_coils", "load", (xm, 0, top), node="rear", n=5, r=.90, wide=1.6)
                h = 1.95
            else:
                h = 0
            self.takes(xm - 6.1, xm + 6.1, WIDE / 2, top + h)


_F = (one("tonnes", "Carries", "Size", ("40", "40 t, two lines of wheels", 1), ("62", "62 t, three lines", 4), ("90", "90 t, four lines", 1)), LOOKS, BEND,
      one("load", "It carries", "Load", ("none", "Nothing", 2), ("empty", "An empty cassette", 1), ("containers", "A cassette with containers", 4), ("coils", "A cassette with coils", 2)),
      Number("lift", "The bed has risen", 0.0, STROKE, .02, "m", True, "How it stands"))


def fields(sp):
    return _F


KIND, DESIGN_, FRAME = machine("cassette_platform", "Cassette carrier with tug", "Backs into a steel cassette, lifts it and pulls it aboard a ship: 40 to 90 t", Layout, fields, lambda lay: f"Cassette carrier, {lay.tonnes:g} t", "RAL 3020",
                               order=("look", "bend", "lift", "load", "tonnes"), lead=("tonnes", "load"))
KINDS = (KIND,)
DESIGNS = (DESIGN_,)
