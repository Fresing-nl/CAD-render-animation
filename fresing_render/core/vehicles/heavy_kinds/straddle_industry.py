"""A low straddle carrier for works and yards (task 0889e): concrete girders, steel, a container onto a trailer; 20 to 100 tonnes.

Sizes from a maker's sheet (``tasks/0889/REF-heavy.md`` part 3): 3.0 m between the legs, 4.36 m clear and 6.16 m with its masts out, 5.775 m from wheel to
wheel, 8.57 m long. Two cross beams go up and down on masts in the legs; the load hangs under them in chains.
"""
from __future__ import annotations

import numpy as np

from . import _wheels                                                                         # noqa: F401 – brings the wheel set
from ..kit import tube as tube_
from ._loads import FT
from ._steel import BED, GREY, SIDE, STEEL, Bench, badge, bolts, cab, engine_house, girder, gusset, joint, lettering, louvres, rbox, revolve, slab, tube
from ._straddle import CRAB, RADIUS, Corner, Number, Straddle, between, machine, one, shape, wheels_field

ROWS = ((20, 14.0, .50, .40), (35, 17.0, .55, .46), (50, 19.0, .60, .52), (100, 31.0, .76, .66))       # tonnes: own weight, a wheel's radius and width
STROKE = 1.80


class Layout(Straddle):
    limit = 100.0

    def work(self, got):
        S = got["tonnes"] = got["tonnes"] if got["tonnes"] is not None else 35
        self.own, r, tw = between(S, ROWS)
        r, tw = round(r, 3), round(tw, 3)
        k = (S / 35) ** (1 / 3)
        W, H, B = self.auto("width", 3.0), self.auto("height", 4.4), self.auto("wheelbase", 5.8)
        self.own = round(self.own * (W + 8) / 11, 1)
        n = 2 if S > 60 else 1
        tw_, gap = (round(tw * .62, 3), round(tw * .62 + .34, 3)) if n == 2 else (tw, 0.0)
        leg = (.50 * k, .40 * k)
        y = self.y = round(W / 2 + max((gap + tw_ + .14 if n == 2 else tw_ + .32) / 2, leg[1] / 2 + .02), 3)
        ring = round(2 * r + .34, 3)
        self.x0, self.x1 = round(-B - r - .85, 3), round(r + .85, 3)
        self.wide = round(2 * (y + leg[1] / 2) + 1.10, 3)
        for e, x in (("f", 0.0), ("r", -B)):
            for s in (1, -1):
                self.corners.append(Corner(f"corner_{e}{'l' if s > 0 else 'r'}", x, s * y, s))
        self.stand(got, dict(r=r, w=tw_, n=n, gap=gap, ring=ring, rr=round(min(.40, r * .55), 3), solid=1, guard=0))
        # --- the load and how high it hangs
        load, tall, low = got["load"], 0.0, .12
        self.long = {"box20": FT[20], "box40": FT[40]}.get(load, got.get("load_long") or 14.0)
        if load in ("box20", "box40"):
            tall = 2.591
        elif load == "girder":
            tall = 1.40
        least = {"box20": .55, "box40": .55, "girder": .75, "none": .75}[load]          # chains at their shortest
        room = H + STROKE - tall - least                         # as high as it goes
        lift = got["lift"] if got["lift"] is not None else (.45 if tall else 1.6)
        if lift > room + 1e-6:
            self.clash(f"With this load it lifts {max(0.0, room):.1f} m at most", "lift", "height", "load")
            lift = max(0.0, room)
        got["lift"] = round(lift, 3)
        z = lift + tall
        up = self.up = float(np.clip(z + (least if load == "none" or z + least > H else H - z) - H, 0, STROKE))     # how far the masts are out
        zb = H + up                                             # the cross beams' lower edge
        self.high = round(max(zb + .52 * k, H + .62) + .35, 3)
        xs = (-.30, -B + .30)                                    # where the cross beams stand: over the legs
        self.put("industry_frame", "frame", (0, 0, 0), W=W, H=H, B=B, y=y, k=k, S=S, leg=leg, ring=ring, rr=round(min(.40, r * .55), 3), n=n, r=r, xs=xs, radio=got["driver"] == "radio")
        self.moves("hoist", (0, 0, zb), "z", -up, STROKE - up)
        self.put("industry_top", "hoist", (0, 0, zb), node="hoist", W=W, y=y, k=k, leg=leg, xs=xs, long=round(H * .52, 3))
        if got["driver"] == "cab":
            self.put("industry_cab", "cab", (-B * .5, y + leg[1] / 2 + .58, .42), (1, 1))
        # chains from under the beams to the load
        if load in ("box20", "box40"):
            hx, wy, zz = self.long / 2 - .09, 1.24, lift + .06      # by the lower corner castings
            P = [((xs[0] if a > 0 else xs[1]), s * min(W / 2 - .15, 1.40), -B / 2 + a * hx, s * wy, zz) for a in (1, -1) for s in (1, -1)]
        elif load == "girder":
            a = min(self.long * .30, B / 2 - .3)
            P = [((xs[0] if q > 0 else xs[1]), s * .55, -B / 2 + q * a, s * .47, lift + .02) for q in (1, -1) for s in (1, -1)]
        else:
            P = [(x, s * .8, x, s * .8, max(.3, zb - .75)) for x in xs for s in (1, -1)]
        self.put("chains", "sling", (0, 0, zb), node="hoist", p=tuple((round(a, 4), round(b_, 4), round(c, 4), round(q, 4), round(e - zb, 4)) for a, b_, c, q, e in P), under=round(lift - zb, 4) if load == "girder" else 0, hooks=load == "none")
        if tall:
            if load == "girder":
                self.put("girder", "load", (-B / 2, 0, lift), node="hoist", long=self.long, high=tall)
            else:
                self.put("box", "load", (-B / 2, 0, lift), node="hoist", ft=20 if load == "box20" else 40, high=2.591, mat="mark_green")
        del low


def frame(v, d):
    b = Bench(v)
    y, H, B, k, (la, lc) = d.y, d.H, d.B, d.k, d.leg
    c = .008 if v.close else 0
    zb = d.ring + .24 * k + .02
    hb = .46 * k
    zt = H - .10 - .20 * k                                       # the upper side beam ties the legs
    for s in (1, -1):
        girder(b, "SIDE BEAM", (d.r + .55, s * y, zb), (-B - d.r - .55, s * y, zb), (lc * 1.15, hb), ribs=6)
        for x in (0.0, -B):
            if v.near:
                b.add(revolve("RING SEAT", BED, [(0, d.ring + .06), (d.rr * 1.08, d.ring + .06), (d.rr * 1.08, d.ring), (0, d.ring)], v.pick(32, 14, 8), "z").moved(t=(x, s * y, 0)))
        for x in d.xs:                                           # legs: open boxes the masts slide in
            girder(b, "LEG", (x, s * y, zb + hb / 2 - .02), (x, s * y, H - .06), (la, lc), up=(0, 1, 0), ribs=4)
            inn = -1 if x == d.xs[0] else 1
            for z, w in ((zb + hb / 2, (0, 0, 1)), (zt - .18 * k, (0, 0, -1))):
                gusset(b, (x + inn * la / 2, s * y, z), (inn, 0, 0), w, .42 * k)
            if v.near:                                           # the collar the mast comes out of, the cylinder beside the leg
                b.block("COLLAR", BED, (la + .10, lc + .10, .12), (x, s * y, H - .06), c, 1)
                xc = x - inn * (la / 2 + .11)
                b.add(tube("LIFT CYLINDER", GREY, [(xc, s * y, zb + hb / 2 + .05), (xc, s * y, H - .18)], .085, v.pick(18, 9, 5)))
                b.block("CYLINDER FOOT", GREY, (.24, .22, .12), (xc, s * y, zb + hb / 2 + .06), c, 1)
                for z in (zb + hb / 2 + .7, H - .5):
                    b.block("CYLINDER CLAMP", BED, (.26, .10, .08), (xc, s * y, z), 0, 0)
        girder(b, "UPPER BEAM", (d.xs[0] - la / 2, s * y, zt), (d.xs[1] + la / 2, s * y, zt), (lc * .8, .36 * k), ribs=4)
        for x in (d.xs[0] - 1.1 * k, d.xs[1] + 1.1 * k):
            joint(b, (x, s * y, zt), (1, 0, 0), (lc * .8, .36 * k))
        for a, x in ((1, d.r + .55), (-1, -B - d.r - .55)):
            if v.near:
                for i in range(4):
                    b.block("CORNER STRIPE", "yellow_hose" if i % 2 else "black", (.012, lc * 1.15 / 4, hb - .06), (x + a * .004, s * y - lc * .575 + lc * 1.15 / 4 * (i + .5), zb), 0, 0)
                b.add(slab("BUMPER", "black", [(-.10, -.16), (.10, -.16), (.10, .10), (-.10, .10)], SIDE, -lc * .5, lc * .5, .02 if v.close else 0).moved(t=(x + a * .08, s * y, zb - hb / 2 - .10)))
            b.lamp("WORK LAMP", f"work_{'f' if a > 0 else 'r'}{'l' if s > 0 else 'r'}", "work", (.08, .20, .14), ((d.xs[0] if a > 0 else d.xs[1]) + a * (la / 2 + .06), s * (y + .0), H - .42), (.8 * a, 0, -.6), .02, "white_lamp")
        b.lamp("BEACON", f"beacon_{'l' if s > 0 else 'r'}", "beacon", (.12, .12, .16), (d.xs[0] - .9 if s > 0 else d.xs[1] + .9, s * y, zt + .18 * k + .10), (1, 0, 0), .05, "lens_amber")
        badge(b, (-B / 2 - (.0 if s < 0 else 1.55), s * (y + lc * .4 + .015), zt), (0, s, 0), .26 * k)
        lettering(b, f"{d.S:g}t", (d.xs[0], s * (y + lc / 2), zb + .75), (0, s, 0), .22 * k, board=True)
    # the engine on the right side beam, tank before it; without a cab a second box takes its place
    ye = y + lc * .575 + .05
    L = min(2.1, B - 2.9)
    if L > 1.0:
        engine_house(b, -B / 2 - L / 2, -B / 2 + L / 2, -ye - .82, -ye, .48, 1.86, mat=GREY, doors=max(2, round(L / .7)))
        b.block("OIL TANK", GREY, (L * .9, .70, .62), (-B / 2, ye + .37, .80), .04 if v.close else 0, 2) if d.radio else None
    if v.close:
        for i in range(4):
            for s in (1, -1):
                b.add(tube("PIPE", STEEL, [(-.8, s * (y - lc * .575 - .05), zb - .10 + .05 * i), (-B + .8, s * (y - lc * .575 - .05), zb - .10 + .05 * i)], .012, 7))
        for x in d.xs:
            b.add(tube("LIFT HOSE", "black", [(x - .15, -y + lc / 2 + .03, zb + hb / 2), (x - .15, -y + lc / 2 + .06, H * .6), (x - .12, -y + lc / 2 + .03, H - .2)], .018, 8, spline=4))
        b.add(bolts("LEG BOLTS", [(x + a * (la / 2 - .05), s * (y + lc / 2 + .001), zb + hb / 2 + .10 + .16 * i) for x in d.xs for s in (1,) for a in (1, -1) for i in range(2)], "y", .014, .014))
    b.add(tube_("HAND RAIL", "yellow_hose", [(-B / 2 - 1.15, y + .30, 1.2), (-B / 2 - 1.15, y + .30, 2.1)], .018, 6)) if v.close and not d.radio else None
    return b.done()


def top(v, d):
    """What goes up: masts, the two cross beams, the ties between them. Its zero: the beams' lower edge."""
    b = Bench(v)
    y, k, (la, lc) = d.y, d.k, d.leg
    h = .50 * k
    for x in d.xs:
        girder(b, "CROSS BEAM", (x, y + lc * .42, h / 2), (x, -y - lc * .42, h / 2), (la * 1.02, h), ribs=5)
        for s in (1, -1):
            if v.near:
                b.block("MAST", "steel" if False else GREY, (la - .10, lc - .09, d.long), (x, s * y, -d.long / 2 + .01), .01 if v.close else 0, 1)
                inn = -1 if x == d.xs[0] else 1
                xc = x - inn * (la / 2 + .11)
                b.add(tube("LIFT ROD", "chrome", [(xc, s * y, -d.long), (xc, s * y, .05)], .050, v.pick(16, 8, 5)))
                b.block("ROD EYE", GREY, (.20, .16, .16), (xc, s * y, .09), .01 if v.close else 0, 1)
            else:
                b.block("MAST", GREY, (la - .10, lc - .09, d.long), (x, s * y, -d.long / 2), 0, 0)
        if v.near:                                               # the shoes the chains hang from slide along the beam
            for s in (1, -1):
                b.block("CHAIN SHOE", "yellow_hose", (la + .10, .22, h + .12), (x, s * min(d.W / 2 - .15, 1.40) if False else s * .95, h / 2), .012 if v.close else 0, 1)
    for s in (1, -1):
        girder(b, "TOP TIE", (d.xs[0], s * (y - .10), h + .06), (d.xs[1], s * (y - .10), h + .06), (.20 * k, .20 * k), ribs=0, far=False)
    if v.close:
        louvres(b, (0, 0, 0), .01, .01, (1, 0, 0)) if False else None
    return b.done()


def _chain(b, p, q, r=.013, size=1.0):
    """A chain: links by turns flat and upright; from some way off a thin bar."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    L = np.linalg.norm(q - p)
    if not b.v.close:
        b.add(tube("CHAIN", STEEL, [p, q], r * 1.3, 4))
        return
    d = (q - p) / L
    x = np.cross(d, [1.0, 0, 0] if abs(d[0]) < .9 else [0, 1.0, 0])
    x /= np.linalg.norm(x)
    w = np.cross(d, x)
    pitch = .072 * size
    n = max(1, round(L / pitch))
    a = np.linspace(0, 2 * np.pi, 10, endpoint=False)
    for i in range(n):
        u = x if i % 2 else w
        m = p + d * L * (i + .5) / n
        b.add(tube("CHAIN", STEEL, [m + u * np.cos(t) * .021 * size + d * (np.sin(t) * .021 + np.sign(np.sin(t)) * .022) * size for t in a], r * .62 * size, 5, closed=True))


def chains(v, d):
    """``p`` = ((x, y under the beam, x, y, z at the load), …); ``under`` = the load's underside: the sling goes round there. ``hooks``: it carries nothing."""
    b = Bench(v)
    for x, y, a, q, z in d.p:
        _chain(b, (x, y, 0), (a, q, z), size=1.35)
        if v.near:
            b.add(rbox("CHAIN LUG", GREY, (.12, .10, .14), (x, y, -.05), 0, 0), rbox("CHAIN LUG", STEEL, (.10, .08, .16), (a, q, z), .02 if v.close else 0, 1))
        if d.hooks and v.near:
            t = np.linspace(-2.7, .6, v.pick(12, 7, 4))
            b.add(tube("HOOK", STEEL, [(a, q, z)] + [(a, q + .055 + .06 * np.cos(-t_ - 1.57), z - .15 + .06 * np.sin(t_ * 1.0)) for t_ in t], .018, v.pick(10, 6, 4)))
    if d.under:
        for x in sorted({q[2] for q in d.p}):
            b.block("GIRDER SEAT", "yellow_hose", (.30, 1.06, .10), (x, 0, d.under - .05), .01 if v.close else 0, 1)
    b.boxes = []
    return b.done()


def the_cab(v, d):
    b = Bench(v)
    cab(b, (0, 0, 0), (1.45, 1.02, 1.88), (1, 0, 0), side=1, floor=False, roof="frame_grey", frame="frame_grey")
    return b.done()


for _i, _l, _m in (("industry_frame", "Frame", frame), ("industry_top", "Cross beams", top), ("industry_cab", "Cab", the_cab), ("chains", "Chains", chains)):
    shape(_i, _l, _m)

_F = (Number("tonnes", "Lifts", 20, 100, 5, "t", True, "Size"), Number("width", "Between the legs", 3.0, 9.0, .1, "m", True, "Size"), Number("height", "Clear height, masts in", 3.6, 6.0, .1, "m", True, "Size"),
      Number("wheelbase", "From front to rear wheels", 4.4, 12.0, .1, "m", True, "Size"),
      one("load", "It carries", "What hangs in it", ("girder", "A concrete girder", 4), ("box20", "A 20-foot container", 3), ("box40", "A 40-foot container", 2), ("none", "Nothing", 2)))
_LONG = Number("load_long", "Length of the girder", 6.0, 30.0, .5, "m", True, "What hangs in it")
_LIFT = Number("lift", "Height under it", 0.0, 6.0, .05, "m", True, "What hangs in it")
_DRIVER = one("driver", "Driven from", "Driver", ("cab", "A cab low on the left", 3), ("radio", "A radio box, somebody walks beside it", 2))
_W = wheels_field("straight", "left", "right", "crab", "cross", "spot")


def fields(sp):
    more = (RADIUS,) if sp.get("wheels") in ("left", "right") else (CRAB,) if sp.get("wheels") == "crab" else ()
    return (*_F, *((_LONG,) if sp.get("load") == "girder" else ()), _LIFT, _DRIVER, _W, *more)


KIND, DESIGN_, FRAME = machine("straddle_industry", "Straddle carrier for yards", "Carries concrete girders, steel and containers between its legs: 20 to 100 t", Layout, fields, lambda lay: f"Yard straddle carrier, {lay.got['tonnes']:g} t",
                               "RAL 1003", order=("driver", "crab", "radius", "lift", "load_long", "wheels", "load", "wheelbase", "height", "width", "tonnes"), lead=("tonnes", "load"),
                               lucky={"tonnes": [(20, 2), (35, 4), (50, 3), (100, 1)]})
KINDS = (KIND,)
DESIGNS = (DESIGN_,)
