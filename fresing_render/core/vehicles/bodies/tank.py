"""Tanks: fuel, milk, water (task 0883i). Sizes and links: ``tasks/0883/REF-i.md``. x = 0 the front wall, z = 0 the frame."""
from __future__ import annotations

from ..truck_frame import Body, Field, Option
from ._special import REAR, SUB, Shop, circle, math, np, oval

FOOT = SUB + .10                                                # the tank's lowest line
STYLES = {"fuel": {"flat": (2.50, 1.52, 3.2), "oval": (2.46, 1.66, 2.25)}, "milk": {"round": (2.02, 1.98, 2.0), "oval": (2.46, 1.72, 2.3)},
          "water": {"round": (1.96, 1.92, 2.0), "oval": (2.44, 1.55, 2.4)}}


def rooms(kind, v):
    """How many compartments it has."""
    L = v.length
    return max(3, round(L / 1.35)) if kind == "fuel" else max(1, round(L / 2.6)) if kind == "milk" else max(1, round(L / 3.2))


def valves(b, d0, d1, z0, z1, y, n, open_):
    """The fuel outlets in their cabinet: one coupling per compartment, pipes going up behind, the meter."""
    b.lockers("VALVE CABINET", "alu", d0, d1, z0, z1, y, .42, 1, 1, open_, "cabinet", shut="roller")
    if not b.near:
        return
    for k, d in enumerate(np.linspace(d0 + .16, d1 - .42, n)):
        b.pipe("OUTLET PIPE", "alu", [(d, y - .33, z1 - .05), (d, y - .33, z0 + .18), (d, y - .16, z0 + .18)], .045, 10, bend=.09)
        b.valve((d, y - .13, z0 + .18), "y", .050)
    b.box("METER", "body", (d1 - .33, d1 - .08), (y - .34, y - .10), (z0 + .12, z0 + .42), .03, 2)
    b.box("METER FACE", "plate_white", (d1 - .29, d1 - .12), (y - .10, y - .094), (z0 + .26, z0 + .37), .004)


def make(kind):
    def draw(v):
        b, L = Shop(v), v.length
        w, h, e = STYLES[kind][v.style]
        n = v.pick(72, 40, 14)
        z0, z1 = FOOT, FOOT + h
        cab = .62 if kind == "milk" else .0                                # the milk tank's pump cabinet stands behind it
        a, c = .20, L - .34 - cab
        o = lambda k=1.0: (oval(w, z0, z1, n, e) - [0, (z0 + z1) / 2]) * k + [0, (z0 + z1) / 2]          # noqa: E731
        fin = getattr(v, "finish", "paint") if kind != "water" else "paint"
        skin = {"fuel": "alu" if fin == "bright" else "body", "milk": "stainless" if fin == "bright" else "body", "water": "body"}[kind]
        b.subframe()
        b.shell("TANK SHELL", skin, [(a, o()), (c, o())], .17 if kind != "milk" else .13)
        N = rooms(kind, v)
        at = np.linspace(a, c, N + 1)
        mids = (at[1:] + at[:-1]) / 2
        if b.near:
            for d in at:
                b.hoop("TANK HOOP", skin, d, o(), .012, .07)
            if kind != "milk":
                for d in mids:
                    b.hoop("TANK SEAM", skin, d, o(), .004, .022)
        # ---- the saddles it lies in: a web cut to its belly, a foot plate, a rubber strip between
        for d in np.linspace(a + .35, c - .35, max(3, round(L / 1.7))):
            low = [(y, z) for y, z in oval(w * .998, z0, z1, 120, e) if z < z0 + .42 * h and abs(y) < .80]
            low.sort()
            if b.near:
                b.sheet("SADDLE", "chassis", [(-.62, SUB), (.62, SUB), (.80, max(SUB + .10, low[-1][1])), *low[::-1][::4], (-.80, max(SUB + .10, low[0][1]))], "front", d - .012, d + .012)
                b.sheet("SADDLE RUBBER", "rubber", [*low[::4], *[(y, z - .03) for y, z in low[::-4]]], "front", d - .06, d + .06)
                b.box("SADDLE FOOT", "chassis", (d - .09, d + .09), (.34, .56), (SUB, SUB + .014), 0, both=True)
                b.bolts([(d + q, .50, SUB + .014) for q in (-.06, .06)], "z", both=True)
            else:
                b.box("SADDLE", "chassis", (d - .03, d + .03), (-.7, .7), (SUB, SUB + .22), 0)
        # ---- the top
        top = z1
        if kind == "fuel":
            y0 = .40
            if b.near:
                b.sheet("COAMING", "alu", [(a + .06, top - .10), (c - .06, top - .10), (c - .06, top + .15), (a + .06, top + .15)], "side", y0, y0 + .010, both=True)
                b.pipe("COAMING EDGE", "alu", [(a + .06, y0 + .005, top + .15), (c - .06, y0 + .005, top + .15)], .016, 8, both=True)
                for d in (a + .06, c - .06):
                    b.box("COAMING", "alu", (d - .005, d + .005), (-y0, y0), (top - .10, top + .15), 0)
            else:
                b.box("COAMING", "alu", (a + .06, c - .06), (y0, y0 + .02), (top - .10, top + .15), 0, both=True)
        else:
            b.box("CATWALK FOOT", "alu", (a + .3, c - .3), (.38, .42), (top - .12, top + .02), 0, both=True) if b.near else None
        side = (.43, .86) if kind == "fuel" else (.36, .74)
        zt = top + .02
        b.grating((a + .15, c - .10), side, zt)
        if kind != "fuel":
            b.grating((a + .15, c - .10), (-side[1], -side[0]), zt)
        for q, d in enumerate(mids):
            b.manhole(d, top + (.0 if kind == "fuel" else .02), .25 if kind == "fuel" else .28, 0, "alu" if kind == "fuel" else "stainless", v.lids == "open", f"lid_{q + 1}")
            if kind == "fuel" and b.near:
                b.lathe("VAPOUR VALVE", "alu", [(0, .15), (.055, .14), (.06, .10), (.04, .09), (.04, -.05), (0, -.05)], (d + .36, .20, top), "z", 14)
                b.pipe("VAPOUR PIPE", "alu", [(d + .36, .20, top + .05), (d + .36, .30, top + .05), (d + .62, .30, top + .05)], .03, 8, bend=.05)
                b.lathe("DIP TUBE", "steel", [(0, .10), (.035, .10), (.035, -.05), (0, -.05)], (d + .34, -.22, top), "z", 12)
        up = v.rail == "up"
        ry, rh = side[1] - .02, 1.0
        with b.move("top_rail", ((a + c) / 2, ry, zt + .03), "x", 90.0, 0.0 if up else 84.0 if kind == "fuel" else 86.0):
            b.handrail([(a + .25, ry), (c - .15, ry)], zt + .03, rh, "alu")
        # ---- the rear: ladder, boards, valves
        b.ladder(L - .10, -.62, .02, top + .05, .38, lean=.0, off=.06)
        if b.near:
            for q in (-.81, -.43):
                b.pipe("LADDER GRIP", "alu", [(L - .10, q, top + .05), (L - .13, q, top + (.95 if up else .22)), (L - .50, q, top + (.95 if up else .22)), (L - .50, q, top - .02)], .017, 8, bend=.10)
        b.sheet("REAR BUMPER", "chassis", [(-1.20, .02), (1.20, .02), (1.20, .14), (-1.20, .14)], "front", L - .10, L - .02, .01)
        b.beam("REAR BUMPER ARM", "chassis", (L - .40, .42, .06), (L - .06, .42, .08), .07, .09, both=True)
        b.tape_rear(L - .018, .30, 1.15, .08)
        if kind == "fuel":
            b.hazard(L - .035, .62, .62)
            b.box("PLATE STAY", "chassis", (L - .034, L - .028), (.60, .64), (.12, .50), 0)
            b.extinguisher(L - .22, .98, .14)
            valves(b, .34 * L, .34 * L + 1.75, -.60, .06, 1.22, min(N, 6), v.lids == "open")
            for q in (1, -1):                                              # hoses lie in tubes along both sides
                b.pipe("HOSE TUBE", "alu", [(.45, q * 1.10, z0 + .06), (c - .25, q * 1.10, z0 + .06)], .085, 14)
                b.lathe("HOSE TUBE LID", "black", [(0, .02), (.080, .02), (.092, 0), (.092, -.05), (0, -.05)], (c - .25, q * 1.10, z0 + .06), "x", 16)
                if b.near:
                    for d in np.linspace(.8, c - .6, 3):
                        b.box("TUBE CLAMP", "alu", (d - .025, d + .025), (q * 1.10 - .095, q * 1.10 + .095), (z0 - .04, z0 + .155), .02, 2)
        elif kind == "milk":
            d0 = c + .16
            b.box("PUMP CABINET", "stainless", (d0, d0 + .03), (-1.15, 1.15), (SUB, 1.55), .008)
            for q in (1.15, -1.18):
                b.box("PUMP CABINET", "stainless", (d0, L - .04), (q, q + .03), (SUB, 1.55), .006)
            for z in (SUB, 1.52):
                b.box("PUMP CABINET", "stainless", (d0, L - .04), (-1.15, 1.15), (z, z + .03), .006)
            b.box("PUMP CABINET INSIDE", "interior", (d0 + .03, d0 + .04), (-1.14, 1.14), (SUB + .03, 1.52), 0)
            if b.near:
                b.lathe("MILK PUMP", "stainless", [(0, -.20), (.15, -.20), (.17, -.15), (.17, .10), (.10, .16), (0, .16)], (d0 + .30, -.25, .45), "y", 22)
                b.lathe("AIR SEPARATOR", "stainless", [(0, 0), (.17, .02), (.19, .08), (.19, .70), (.12, .80), (0, .82)], (d0 + .30, .62, .35), "z", 24)
                b.pipe("MILK PIPE", "stainless", [(d0 + .30, .45, .45), (d0 + .30, -.02, .45)], .04, 12)
                b.pipe("MILK PIPE", "stainless", [(d0 + .30, -.45, .45), (d0 + .30, -.80, .45), (d0 + .30, -.80, 1.05), (d0 + .05, -.80, 1.05)], .04, 12, bend=.12)
                b.valve((L - .13, .10, .30), "x", .055, "stainless")
                b.reel((d0 + .28, -.60, 1.20), .50, .22, .18, .032, .9, "stainless", "rubber", "y", thick=.012, node="hose_reel")
                b.panel(d0 + .20, .10, 1.10, "-x", .40, .50, "stainless")
            for s in (1, -1):                                              # two doors, hinged at the corners
                nm = "rear_door" + (".L" if s > 0 else ".R")
                with b.move(nm, (L - .03, s * 1.165, .8), "z", s * 110.0, s * (105.0 if v.lids == "open" else 0.0)):
                    b.sheet("CABINET DOOR", "stainless", [(s * .004, SUB + .036), (s * 1.144, SUB + .036), (s * 1.144, 1.514), (s * .004, 1.514)], "front", L - .045, L - .022, .004)
                    if b.near:
                        b.sheet("CABINET DOOR FIELD", "stainless", [(s * .10, SUB + .14), (s * 1.05, SUB + .14), (s * 1.05, 1.41), (s * .10, 1.41)], "front", L - .024, L - .014, .005)
                        b.pipe("DOOR BAR", "steel", [(L - .004, s * .07, SUB + .06), (L - .004, s * .07, 1.49)], .010, 8)
                        for z in (.35, 1.2):
                            b.box("DOOR HINGE", "steel", (L - .030, L - .006), (min(s * 1.09, s * 1.16), max(s * 1.09, s * 1.16)), (z - .05, z + .05), .004)
        else:
            b.lathe("WATER PUMP", "castiron", [(0, -.18), (.13, -.18), (.16, -.12), (.16, .06), (.09, .10), (.09, .20), (0, .20)], (L - .27, .0, .34), "y", 20)
            b.pipe("WATER PIPE", "galv", [(c + .10, 0, z0 + .30), (L - .27, 0, z0 + .30), (L - .27, 0, .40)], .055, 12, bend=.10)
            b.pipe("SPRAY BAR", "galv", [(L - .27, .15, .34), (L - .27, .60, .34), (L - .16, .80, -.16), (L - .16, 1.18, -.16)], .035, 10, both=True, bend=.12)
            if b.near:
                for y in np.linspace(.85, 1.15, 4):
                    b.lathe("SPRAY NOZZLE", "steel", [(0, -.07), (.030, -.07), (.018, 0), (0, 0)], (L - .16, y, -.17), "z", 8, both=True)
                b.panel(L - .16, .72, .72, "-x")
                b.box("PANEL STAY", "chassis", (L - .28, L - .24), (.68, .76), (.10, .55), 0)
                b.reel((L - .34, -.02, .98), .46, .20, .34, .030, .85, "galv", "red_hose", "y", thick=.010, node="hose_reel")
                b.box("REEL STAY", "chassis", (L - .36, L - .32), (-.235, -.215), (.10, .98), 0)
                b.box("REEL STAY", "chassis", (L - .36, L - .32), (.195, .215), (.10, .98), 0)
            if True:                              # the water gun on the roof
                b.lathe("WATER GUN FOOT", "body", [(0, 0), (.10, 0), (.08, .06), (.06, .22), (0, .22)], (a + .55, 0, top), "z", 16)
                with b.move("water_gun", (a + .55, 0, top + .25), "z", 360.0, 0.0):
                    b.pipe("WATER GUN", "body", [(a + .55, 0, top + .18), (a + .55, 0, top + .32), (a + .20, 0, top + .40)], .045, 12, bend=.10)
                    b.lathe("WATER GUN NOZZLE", "black", [(0, 0), (.055, 0), (.040, .16), (.028, .16), (.028, .02)], (a + .20, 0, top + .40), (1.0, 0, .22), 14)
        # ---- along the sides: a rub rail with the markers in it
        yr = 1.235
        for s in (1, -1):
            b.box("SIDE RAIL", "alu", (.10, c - .02), (s * yr - .02, s * yr + .02), (FOOT + .02, FOOT + .10), .010)
        if b.near:
            for d in np.linspace(.35, c - .3, max(3, round(L / 1.3))):
                b.beam("SIDE RAIL STAY", "chassis", (d, .46, SUB + .05), (d, yr - .02, FOOT + .05), .05, .035, both=True)
                b.sheet("SPLASH PLATE", "alu", [(yr - .02, FOOT + .10), (yr - .02, FOOT + .108), (.98, FOOT + .16), (.98, FOOT + .152)], "front", d - .30, d + .30, both=True)
        b.side_markers(yr + .021, FOOT + .06, .45, c - .35)
        b.tape(.6, c - .4, yr * .0 + (w / 2 + .0015 if e > 3 else yr + .021), (z0 + z1) / 2 if e > 3 else FOOT + .022, .05 if e > 3 else .02)
        b.end_lamps(L - .06, 1.12, .30)
        b.boxes = [((c - a, w * .94, h * .9), (-(a + c) / 2, 0, (z0 + z1) / 2))]
        b.logo = [(s, -(a + c) / 2, (z0 + z1) / 2 + .1, .6 * (c - a), .32 * h, w / 2 + .002) for s in (1, -1)]
        return b.done(1)
    return draw


def litres(kind, length, style):
    """About what it holds: its outline times its length, 95 % full."""
    w, h, e = STYLES[kind][style]
    o = oval(w, 0, h, 80, e)
    area = .5 * abs(np.dot(o[:, 0], np.roll(o[:, 1], -1)) - np.dot(o[:, 1], np.roll(o[:, 0], -1)))
    return round(area * (length - .54 - (.62 if kind == "milk" else 0)) * .95 * 1000, -2)


def high(kind):
    def f(v):
        top = FOOT + STYLES[kind][v.style][1] + .05
        return top + (.18 if kind == "fuel" else .20 if kind == "milk" else .42)        # as on the road: lids shut, the rail down
    return f


LIDS = Field("lids", "Lids and doors", (Option("shut", "Shut", 9), Option("open", "Open", 0)))
RAIL = Field("rail", "Rail on top", (Option("down", "Folded down", 9), Option("up", "Up", 0)))
SHINE = lambda bright: Field("finish", "Outside", (Option("paint", "Painted", 4), Option("bright", bright, 6)))                              # noqa: E731
FLAT, OVAL, ROUND = Option("flat", "Low and wide", 6), Option("oval", "Oval", 4), Option("round", "Round", 5)
_ = (circle, math)
MODULES = (
    Body("tank_fuel", "Tank for fuel", make("fuel"), weight=3, length=(4.6, 8.8, .05, 6.6), high=high("fuel"), gives=("closed", "tank"), usual=REAR,
         fields=(Field("style", "Shape", (FLAT, OVAL)), SHINE("Bare aluminium"), LIDS, RAIL), mass=lambda v: .75 + .27 * v.bed, asks=("bed",), least=lambda v: 6.0),
    Body("tank_milk", "Tank for milk", make("milk"), weight=2, length=(4.6, 8.8, .05, 7.0), high=high("milk"), gives=("closed", "tank"), usual=REAR,
         fields=(Field("style", "Shape", (OVAL, ROUND)), SHINE("Stainless steel"), LIDS, RAIL), mass=lambda v: 1.0 + .31 * v.bed, asks=("bed",), least=lambda v: 6.0),
    Body("tank_water", "Tank for water", make("water"), weight=2, length=(3.6, 7.6, .05, 5.0), high=high("water"), gives=("closed", "tank"), usual=REAR,
         fields=(Field("style", "Shape", (ROUND, OVAL)), LIDS, RAIL, ), mass=lambda v: .9 + .30 * v.bed, asks=("bed",), least=lambda v: 5.0),
)
