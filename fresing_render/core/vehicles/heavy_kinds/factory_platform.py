"""A platform for factory halls (task 0889b): 5 to 100 tonnes on small solid wheels. Its table rises to take a machine up from its feet. Driven with a radio
box, or from a small cab at one corner. Sizes: ``tasks/0889/REF-heavy.md`` part 2 ("without driver, flat" and the lift tables' lower end).
"""
from __future__ import annotations

import math

import numpy as np

from . import _cargo, _table, _wheels                                                          # noqa: F401 – they bring the shapes
from ._carrier import LOOKS, WHEELS, Carrier, Number, machine, one, shape, steer_fields
from ._marks import lettering
from ._steel import BED, FRONT, GREY, SIDE, TOP, Bench, badge, bolts, girder, louvres, rbox, rect, revolve, rounded, slab, tube
from ._straddle import between

# tonnes: length, width, wheel's radius
ROWS = ((5, 2.4, 1.4, .14), (20, 3.6, 2.0, .18), (50, 5.4, 2.6, .23), (100, 7.6, 3.0, .28))
LIFT = .20


def body(v, d):
    """The frame that carries the rising plate: two side beams, cross beams, batteries or engine in the middle. Its zero: the frame's top, its front end."""
    b = Bench(v)
    L, w, e = d.long, d.wide / 2, d.edge
    smooth = d.look == "smooth"
    c = .008 if v.close else 0
    r = min(.22, w * .3)
    o = rounded(rect(-L, -w, 0, w, 0.001, 1), r, v.pick(7, 3, 1)) if smooth and v.near else [(-L, -w), (0, -w), (0, w), (-L, w)]
    b.boxes.append(((L, 2 * w, e), (-L / 2, 0, -e / 2)))
    if not v.near:
        b.add(slab("FRAME", BED, o, TOP, -e, 0))
        return b.done()
    if smooth:
        b.add(slab("FRAME SKIRT", "panel_grey", o, TOP, -e, -e * .55, c), slab("FRAME GROOVE", "dark", np.asarray(o) * [1 - .05 / L, 1 - .03 / w] - [.025, 0], TOP, -e * .56, -e * .46), slab("FRAME", BED, o, TOP, -e * .47, 0, c))
    else:
        b.add(slab("FRAME", GREY, [(x * (1 - .16 / L) - .08, y * (1 - .10 / w)) for x, y in o], TOP, -e + .01, -.01))
        for s in (1, -1):
            for z in (-.012, -e + .012):
                b.block("FRAME FLANGE", BED, (L - .12, .12, .024), (-L / 2, s * (w - .06), z), .004 if v.close else 0, 1)
            m = max(3, round(L / .55))
            for k in range(m + 1):
                b.block("FRAME RIB", BED, (.016, .09, e - .04), (-.01 - (L - .02) * k / m, s * (w - .055), -e / 2), 0, 0)
        for x in (-.03, -L + .03):
            b.block("FRAME END", BED, (.06, 2 * w, e), (x, 0, -e / 2), c, 1)
    for xm, long in d.boxes:                                        # battery boxes hang between its wheels: doors, handles, a grille
        h = d.under
        b.block("BATTERY BOX", "panel_grey" if smooth else GREY, (long, 2 * w - .10, h), (xm, 0, -e - h / 2 + .01), .03 if smooth and v.close else c, 2)
        for s in (1, -1):
            k = max(1, round(long / .75))
            for j in range(k):
                x0, x1 = xm - long / 2 + .04 + (long - .08) * j / k + .008, xm - long / 2 + .04 + (long - .08) * (j + 1) / k - .008
                y = s * (w - .05)
                b.add(slab("BATTERY DOOR", BED, rect(x0, -e - h + .05, x1, -e - .03, .02, 2), SIDE, y, y + s * .012, .004 if v.close else 0))
                if j == 0:
                    louvres(b, ((x0 + x1) / 2, y + s * .012, -e - h / 2), (x1 - x0) * .6, h * .45, (0, s, 0))
                elif v.close:
                    b.block("DOOR LATCH", "black", (.05, .016, .10), (x1 - .06, y + s * .016, -e - h / 2), .004, 1)
    for x, s in ((0, 1), (-L, -1)):                                 # stripes, a rubber edge that stops it, lamps
        m = max(6, round(2 * (w - r) / .14))
        for k in range(m):
            y0, g = -w + r + 2 * (w - r) * k / m, 2 * (w - r) / m
            b.add(slab("STRIPES", "yellow_hose" if k % 2 else "black", [(y0, -e * .92), (y0 + g, -e * .92), (y0 + g, -e * .60), (y0, -e * .60)], FRONT, x, x + s * .003))
        b.block("STOP EDGE", "rubber", (.07, 2 * (w - r) + .1, .10), (x + s * .035, 0, -e - .01), .03 if v.close else 0, 3)
    for s in (1, -1):
        if not smooth:                                              # a plate to paint the number on, between the ribs
            b.block("NUMBER PLATE", BED, (e * 1.15, .05, e * .72), (-L / 2 + .45, s * (w - .026), -e / 2), 0, 0)
        lettering(b, d.text, (-L / 2 + .45, s * (w + .001), -e * .24 if smooth else -e / 2), (0, s, 0), min(.13, e * (.36 if smooth else .5)))
        badge(b, (-L / 2 - .30, s * (w + (.002 if smooth else -.006)), -e * .24 if smooth else -e / 2), (0, s, 0), min(.13, e * (.36 if smooth else .5)))
        louvres(b, (-L * .82, s * (w + (.001 if smooth else -.05)), -e * .26 if smooth else -e / 2), min(.42, L * .12), e * (.36 if smooth else .6), (0, s, 0))
        for x in (-.12, -L + .12):
            b.add(tube("STOP BUTTON", "yellow_hose", [(x, s * (w - r - .02), .0), (x, s * (w - r - .02), .05)], .045, v.pick(16, 8, 5)), tube("STOP BUTTON", "red_hose", [(x, s * (w - r - .02), .05), (x, s * (w - r - .02), .085)], .034, v.pick(16, 8, 5)))
    for x, s in ((0, 1), (-L, -1)):
        for y in (1, -1):
            b.lamp("HEAD LAMP" if s > 0 else "TAIL LAMP", f"{'work_f' if s > 0 else 'tail_r'}{'l' if y > 0 else 'r'}", "work" if s > 0 else "tail", (.03, .14, .05), (x + s * .012, y * (w - r - .12), -e * .30), (s, 0, 0), .010, "white_lamp" if s > 0 else "lens_red")
    b.lamp("BEACON", "beacon_l", "beacon", (.09, .09, .11), (-L + .10, w - r - .16, .046), (1, 0, 0), .04, "lens_amber")
    return b.done()


def plate_(v, d):
    """The plate that rises, on four cylinders and guides; its zero: its lower side, the middle of the frame. ``up`` = how far it rises."""
    b = Bench(v)
    L, w, t = d.long, d.wide / 2, d.thick
    b.add(slab("LIFT PLATE", BED, rounded(rect(-L / 2, -w, L / 2, w, .001, 1), .05, v.pick(4, 1, 1)) if v.near else [(-L / 2, -w), (L / 2, -w), (L / 2, w), (-L / 2, w)], TOP, 0, t, .006 if v.close else 0))
    b.boxes = [((L, 2 * w, t), (0, 0, t / 2))]
    if v.near:
        n = max(2, round(L / 1.1))
        for k in range(n):                                          # strips of rubber the load stands on
            b.block("PLATE STRIP", "rubber", (.16, 2 * w - .24, .012), (-L / 2 + L * (k + .5) / n, 0, t + .005), .003 if v.close else 0, 1)
        if d.up:                                                    # (in full, also while it is down: then they stand inside the frame)
            m = v.pick(26, 12, 6)
            for x in (-L * .36, L * .36):
                for y in (-w * .66, w * .66):
                    b.add(revolve("LIFT RAM", "chrome", [(0, -d.up), (.055, -d.up), (.055, 0), (0, 0)], m, "z").moved(t=(x, y, 0)))
        if v.close:
            b.add(bolts("PLATE BOLTS", [(x, y, t) for x in np.linspace(-L / 2 + .07, L / 2 - .07, 2 * n + 1) for y in (-w + .06, w - .06)], "z", .010, .006))
    return b.done()


def stand(v, d):
    """What carries the small cab before the frame: two arms and a floor, a step."""
    b = Bench(v)
    for y in (-.36, .36):
        girder(b, "CAB ARM", (0, y, .10), (d.long, y, .10), (.10, .16), mat=GREY, far=False, lip=.02)
    b.block("CAB FLOOR PLATE", GREY, (d.long, 1.14, .03), (d.long / 2, 0, .195), 0, 0, far=True)
    b.add(rbox("CAB BUMPER", BED, (.08, 1.16, .20), (d.long, 0, .10), .02 if v.close else 0, 1))
    for s in (1, -1):
        b.lamp("HEAD LAMP", f"work_c{'l' if s > 0 else 'r'}", "work", (.04, .16, .08), (d.long + .045, s * .42, .10), (1, 0, -.1), .012, "white_lamp")
    return b.done()


shape("platform_body", "Frame", body)
shape("platform_plate", "Rising plate", plate_)
shape("platform_stand", "Cab floor", stand)


class Layout(Carrier):
    rest = {"lift": 0.0}

    def work(self, got):
        T = got["tonnes"] = got["tonnes"] if got["tonnes"] is not None else 40
        L, W, r = between(T, ROWS)
        L, W = self.auto("long", round(L, 1)), self.auto("wide", round(W, 1))
        r = round(r, 3)
        w_, gap = round(r * .95, 3), round(r * 1.75, 3)
        ring = round(2 * r + .30, 3)
        e = round(.16 + r * .55, 3)                                 # the frame's height
        up = got["lift"] = got["lift"] if got["lift"] is not None else (.10 if got["load"] != "none" else 0.0)
        reach = math.hypot(r, (gap + w_) / 2) + .02
        n = 2 if T <= 60 else 3
        span = L - 2 * (reach + .08)
        if span / (n - 1) < 2 * reach + .1 or W / 2 < 2 * reach + .12:
            self.clash(f"{W:g} x {L:g} m is too small for its wheels at {T:g} t", "long", "wide", "tonnes")
            span = max(span, .5)
        self.tonnes, self.own = T, round(1.2 + .16 * T, 1)
        y = W / 2 - reach - .04
        self.sets([(k + 1, 1, s, -span * k / (n - 1), s * y) for k in range(n) for s in (1, -1)], got, r, w_, gap, ring)
        x0 = reach + .08
        H = self.height = round(ring + e, 3)
        free = span / (n - 1) - 2 * reach - .10
        boxes = tuple((round(-x0 - span * (k + .5) / (n - 1), 3), round(free, 3)) for k in range(n - 1)) if free > .35 else ()
        self.put("platform_body", "table", (x0, 0, H), long=L, wide=W, edge=e, look=got["look"], text=f"{T:g}t", under=round(ring - .16, 3), boxes=boxes)
        xm, t = x0 - L / 2, .05
        self.slides("lift", (xm, 0, H), "z", up, LIFT)
        self.put("platform_plate", "small", (xm, 0, H + up), node="lift", long=round(L - .55, 3), wide=round(W - .26, 3), thick=t, up=LIFT)
        top = H + up + t + .012
        self.takes(x0 - L, x0, W / 2, top)
        if got["driver"] == "cab":
            y0 = W / 2 - .60
            self.put("platform_stand", "small", (x0, y0, .34), long=1.30)
            self.put("cab_", "cab", (x0 + .66, y0, .34 + .21), long=1.24, wide=1.06, high=1.70, look=got["look"], way=1, side=1, hung=0, step=0)
            self.takes(x0, x0 + 1.36, W / 2, .55 + 1.95)
        self.top, self.load_at = top, (round(xm, 3), 0.0, round(top, 4))
        if got["load"] == "press":
            h = round(min(2.9, 1.5 + T * .02), 2)
            a, c = round(min(L * .80, 1.4 + T * .05), 2), round(min(W * .92, 1.1 + T * .022), 2)
        elif got["load"] == "transformer":
            h, a, c = round(1.7 + T * .022, 2), round(min(L * .92, 1.7 + T * .055), 2), round(W * .96, 2)
        if got["load"] != "none":
            self.put("load_press" if got["load"] == "press" else "load_transformer", "load", self.load_at, node="lift", long=a, wide=c, high=h)
            self.takes(xm - a / 2, xm + a / 2, c / 2, top + h * 1.12 + .2)


_F = (Number("tonnes", "Carries", 5, 100, 5, "t", True, "Size"), Number("long", "Length", 2.0, 9.0, .2, "m", True, "Size"), Number("wide", "Width", 1.4, 3.6, .2, "m", True, "Size"), LOOKS,
      one("driver", "Driven from", "Look", ("radio", "A radio box, somebody walks beside it", 3), ("cab", "A small cab at the front", 2)),
      Number("lift", "The table has risen", 0.0, LIFT, .02, "m", True, "How it stands"),
      one("load", "It carries", "Load", ("none", "Nothing", 2), ("press", "A press", 3), ("transformer", "A transformer", 3)))


def fields(sp):
    return (*_F, WHEELS, *steer_fields(sp))


KIND, DESIGN_, FRAME = machine("factory_platform", "Factory platform", "A low platform on small wheels that lifts a machine and carries it through a hall: 5 to 100 t", Layout, fields, lambda lay: f"Factory platform, {lay.tonnes:g} t", "RAL 5015",
                               order=("look", "crab", "radius", "driver", "load", "lift", "wheels", "wide", "long", "tonnes"), lead=("tonnes", "load"), lucky={"tonnes": [(10, 2), (20, 3), (40, 4), (60, 2), (100, 1)]})
KINDS = (KIND,)
DESIGNS = (DESIGN_,)
