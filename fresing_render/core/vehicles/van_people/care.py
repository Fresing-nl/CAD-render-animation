"""For people who are ill or cannot walk (task 0887g): a place for a wheelchair, its ramp and lift, a stretcher, cabinets, blue lights.

What a van may use of these is asked of nobody here: the blue lights are drawn, and stay off until they are switched on (lamps "Blue lights").
"""
from __future__ import annotations

import math

import numpy as np

from ...lamps import Lamp
from ..chassis._kit import Bench
from ..kit import plate, rbox, revolve, rounded, tube, SIDE
from ..parts import tagged
from ..spec import Field, Number, Option
from ..van_frame import Thing
from ._draw import cupboard, hoop, strap
from ._person import lying, sitting
from ._seat import CUSHION, one

YES = (Option("none", "Nobody", 2), Option("one", "Someone", 2))
VAN = ("van", "A chassis cab has no doors behind to go in by")


# --------------------------------------------------------------------------------------------- a wheelchair
def chair(b, x, y, z, close, someone=None):
    """A wheelchair, its middle between the big wheels at x, y; it looks along +x."""
    n, P = 24 if close else 12, []
    for s in (1, -1):
        P += [hoop("WHEELCHAIR TYRE", "rubber", (0, s * .29, .30), .285, .017, n), revolve("WHEELCHAIR HUB", "alu", [(0, -.02), (.03, -.02), (.03, .02), (0, .02)], 8).moved(t=(0, s * .29, .30)),
              revolve("WHEELCHAIR TYRE", "rubber", [(0, -.014), (.07, -.014), (.07, .014), (0, .014)], 14 if close else 8).moved(t=(.42, s * .25, .072)),
              tube("WHEELCHAIR FRAME", "steel", [(-.21, s * .225, .98), (-.17, s * .225, .50), (.27, s * .225, .50), (.34, s * .20, .44), (.44, s * .16, .13)], .012, 8 if close else 5),
              tube("WHEELCHAIR FRAME", "steel", [(-.13, s * .225, .30), (.40, s * .225, .26)], .012, 6 if close else 4), tube("WHEELCHAIR GRIP", "black", [(-.20, s * .225, .97), (-.31, s * .225, .98)], .015, 6),
              rbox("WHEELCHAIR ARM REST", "black", (.26, .045, .025), (.02, s * .245, .70), .008, 1 if close else 0), rbox("WHEELCHAIR FOOT PLATE", "black", (.15, .13, .012), (.47, s * .09, .12), .004, 0)]
        if close:
            P.append(hoop("WHEELCHAIR RIM", "steel", (0, s * .32, .30), .245, .008, n))
            P += [tube("WHEELCHAIR SPOKE", "steel", [(0, s * .29, .30), (.27 * math.cos(a), s * .29, .30 + .27 * math.sin(a))], .0025, 4) for a in np.arange(12) * math.pi / 6]
    P += [rbox("WHEELCHAIR CLOTH", "seat", (.42, .43, .035), (.05, 0, .50), .012, 1), rbox("WHEELCHAIR CLOTH", "seat", (.025, .43, .42), (-.185, 0, .74), .010, 1)]
    b.add(*(p.moved(t=(x, y, z)) for p in P))
    if someone is not None:
        b.add(*(p.moved(t=(x - .07, y, z + .515)) for p in sitting(someone, "close" if close else "near")))


def place(v):
    """Rails in the floor, four straps, the chair."""
    b = Bench(v)
    if v.near:
        for y in (.30, -.30):
            b.block("FLOOR RAIL", "alu", (1.30, .045, .012), (-.65, y, .006), .002, 0)
            if v.close:
                for x in np.arange(-.05, -1.27, -.05):
                    b.block("FLOOR RAIL HOLE", "dark", (.018, .018, .002), (float(x), y, .0125), 0, 0)
        if (v.chair or "yes") == "yes":
            chair(b, -.72, 0, .012, v.close, 4 if v.people == "one" else None)
            for s in (1, -1):
                b.add(strap("CHAIR STRAP", (-.10, s * .30, .02), (-.40, s * .225, .36)), strap("CHAIR STRAP", (-1.24, s * .30, .02), (-.88, s * .225, .40)))
                b.block("CHAIR STRAP REEL", "black", (.09, .06, .05), (-.10, s * .30, .035), .01, 1 if v.close else 0)
                b.block("CHAIR STRAP REEL", "black", (.09, .06, .05), (-1.22, s * .30, .035), .01, 1 if v.close else 0)
    return b.done()


def ramp_in(v):
    """The ramp folded in two, upright behind the rear doors."""
    b = Bench(v)
    if v.near:
        tread(b, .82, .66, lambda s, y, h: (-.045 - h, y, .05 + s))
        tread(b, .82, .60, lambda s, y, h: (-.095 + h, y, .05 + s))
        for y in (.36, -.36):
            b.rail("RAMP HINGE", "steel", [(-.07, y, .03), (-.07, y, .09)], .018, 8)
        b.rail("RAMP GRIP", "black", [(-.10, -.12, .60), (-.128, 0, .60), (-.10, .12, .60)], .010, 6)
    return b.done()


def tread(b, wide, long, at):
    """A ramp's half: a grated plate between two edges. ``at(along, across, up)`` -> x, y, z."""
    def slab(name, mat, s0, s1, y0, y1, h0, h1):
        V = np.array([at(s, y, h) for h in (h0, h1) for y in (y0, y1) for s in (s0, s1)], float)
        p = rbox(name, mat, (1, 1, 1), r=0, seg=0)                # (its eight corners, put where the slab's are)
        return p, V

    def put(name, mat, *q):
        p, V = slab(name, mat, *q)
        k = ((p.V[:, 0] > 0) + 2 * (p.V[:, 1] > 0) + 4 * (p.V[:, 2] > 0)).astype(int)
        W = V[k]
        T = p.T
        c = W[T] - W.mean(0)
        T = T if np.einsum("ij,ij->", c[:, 0], np.cross(c[:, 1], c[:, 2])) > 0 else T[:, ::-1]
        from ..kit import part
        b.add(part(name, mat, W, T, 20))
    put("RAMP", "alu", 0, long, -wide / 2, wide / 2, 0, .016)
    for y in (wide / 2 - .012, -wide / 2 + .012):
        put("RAMP EDGE", "signal_yellow", 0, long, y - .012, y + .012, 0, .045)
    n = int(long / .06) if b.v.close else 0
    for k in range(n):
        put("RAMP RIB", "dark", (k + .5) * long / n - .006, (k + .5) * long / n + .006, -wide / 2 + .04, wide / 2 - .04, .016, .021)


def ramp_out(v):
    """Down from the load floor to the road."""
    b, L, z = Bench(v), v.length or 1.60, v.floor_z
    a = math.asin(min(.7, z / L))
    c, s = math.cos(a), math.sin(a)
    if v.near:
        tread(b, .82, L, lambda q, y, h: (.10 - q * c + h * -s, y, z - q * s + .006 + h * c))
    else:
        b.block("RAMP", "alu", (L * c, .82, .02), (.10 - L * c / 2, 0, z / 2), 0, 0)
    return b.done()


def reach(v):
    L = v.length or 1.60
    return round(L * math.cos(math.asin(min(.7, v.floor_z / L))) - .10, 3)


def lift_in(v):
    """A lift for a wheelchair, folded behind the rear doors: two arms, the platform upright between them."""
    b = Bench(v)
    if v.near:
        for y in (.50, -.50):
            b.block("LIFT POST", "chassis", (.09, .08, 1.05), (-.06, y, .525), .012, 2 if v.close else 0)
            b.rail("LIFT ARM", "steel", [(-.10, y * .95, .30), (-.19, y * .95, .92)], .020, 8)
            b.rail("LIFT RAIL", "signal_yellow", [(-.12, y * .92, .55), (-.15, y * .92, 1.18), (-.19, y * .92, 1.20)], .013, 8)
        b.block("LIFT PLATFORM", "alu", (.04, .86, 1.10), (-.22, 0, .62), .008, 1 if v.close else 0)
        for z in np.linspace(.15, 1.08, 14 if v.close else 0):
            b.block("LIFT RIB", "dark", (.004, .80, .010), (-.242, 0, float(z)), 0, 0)
        b.block("LIFT PUMP", "black", (.12, .20, .26), (-.07, .34, .16), .02, 2 if v.close else 0)
        b.block("LIFT EDGE", "signal_yellow", (.045, .86, .05), (-.22, 0, 1.195), .006, 0)
    return b.done()


def lift_out(v):
    """At work behind the van; ``up`` = how high the platform stands, as a share of the load floor."""
    b, z = Bench(v), .04 + (v.floor_z - .04) * (v.up if v.up is not None else 1.0)
    b.block("LIFT PLATFORM", "alu", (1.20, .86, .035), (-.66, 0, z - .0175), .006, 1)
    if v.near:
        for y in (.42, -.42):
            b.block("LIFT EDGE", "signal_yellow", (1.20, .020, .06), (-.66, y, z + .012), .004, 0)
            b.rail("LIFT RAIL", "signal_yellow", [(-.10, y, z + .02), (-.14, y, z + .85), (-.90, y, z + .85), (-.98, y, z + .02)], .013, 8)
            b.rail("LIFT ARM", "steel", [(.10, y * 1.12, v.floor_z + .30), (-.12, y * 1.12, z + .10)], .022, 8)
            b.block("LIFT POST", "chassis", (.09, .08, 1.05), (.14, y * 1.18, v.floor_z + .525), .012, 1)
        b.block("LIFT FLAP", "signal_yellow", (.02, .86, .10), (-1.27, 0, z + .04), .004, 0)
        for x in np.linspace(-.12, -1.20, 18 if v.close else 0):
            b.block("LIFT RIB", "dark", (.012, .78, .004), (float(x), 0, z + .002), 0, 0)
    return b.done()


# --------------------------------------------------------------------------------------------- an ambulance
def stretcher(v):
    b = Bench(v)
    if not v.near:
        return b.done()
    n = 12 if v.close else 6
    b.block("STRETCHER TABLE", "alu_paint", (1.96, .50, .05), (-1.0, 0, .10), .01, 0)
    for s in (1, -1):
        b.rail("STRETCHER FRAME", "signal_yellow", [(-.04, s * .27, .56), (-1.94, s * .27, .56)], .018, n)
        b.rail("STRETCHER LEG", "alu", [(-.30, s * .22, .54), (-1.15, s * .22, .20)], .014, n)
        b.rail("STRETCHER LEG", "alu", [(-1.55, s * .22, .54), (-.70, s * .22, .20)], .014, n)
        b.rail("STRETCHER RAIL", "alu", [(-.75, s * .29, .57), (-.75, s * .29, .78), (-1.35, s * .29, .78), (-1.35, s * .29, .57)], .010, n)
        for x in (-.30, -1.70):
            b.add(revolve("STRETCHER WHEEL", "rubber", [(0, -.02), (.075, -.02), (.075, .02), (0, .02)], 16 if v.close else 8).moved(t=(x, s * .22, .20)))
    b.block("STRETCHER MATTRESS", "cloth_navy", (1.30, .52, .08), (-.68, 0, .62), .03, 2 if v.close else 1)
    q = rbox("STRETCHER MATTRESS", "cloth_navy", (.64, .52, .08), (-.32, 0, 0), .03, 2 if v.close else 1)
    a = .42                                                       # the head end stands up
    c, s = math.cos(a), math.sin(a)
    b.add(q.moved([[c, 0, s], [0, 1, 0], [-s, 0, c]], (-1.33, 0, .62)))
    if v.people == "one":
        P = lying(1, "close" if v.close else "near")
        for p in P:
            V = p.V + [-.10, 0, .66]
            up = np.maximum(0, -1.05 - V[:, 0])
            V[:, 2] += up * .36
            p = p.moved()
            p.V = V
            b.add(p)
    b.block("STRETCHER SHEET", "white_sheet", (1.05, .56, .16 if v.people == "one" else .03), (-.60, 0, .73 if v.people == "one" else .672), .05, 3 if v.close else 1)
    for x in (-.45, -.95):
        b.block("STRETCHER BELT", "black", (.05, .565, .165 if v.people == "one" else .035), (x, 0, .733 if v.people == "one" else .674), .05 if v.people == "one" else .01, 3 if v.close else 1)
    return b.done()


def cabinets(v):
    b, L, h = Bench(v), v.length or 1.6, tall(v)
    if not v.near:
        return b.done()
    n = max(2, round(L / .45))
    cupboard(b, "CABINET", "cabinet", 0, -L, .42, .26, .88, n, drawers=2)
    b.block("CABINET TOP", "grey", (L, .43, .03), (-L / 2, -.215, .895), .008, 1)
    cupboard(b, "CABINET", "cabinet", 0, -L, .30, 1.18, h, n, front="smoke")
    b.block("MONITOR", "black", (.30, .10, .22), (-.28, -.12, 1.03), .015, 1)
    b.block("MONITOR SCREEN", "shirt_blue", (.25, .006, .16), (-.28, -.172, 1.035), .003, 0)
    for k in range(2 if L > .9 else 0):                            # oxygen
        x = -L + .12 + k * .16
        b.add(revolve("OXYGEN", "lamp_white", [(0, 0), (.055, 0), (.055, .20), (.02, .25), (0, .25)], 16 if v.close else 8, "z").moved(t=(x, -.12, .91)))
    b.rail("CABINET RAIL", "alu", [(-.05, -.02, 1.14), (-L + .05, -.02, 1.14)], .012, 6)
    if v.close:
        b.block("GLOVE BOXES", "shirt_blue", (.24, .10, .12), (-.66, -.08, .97), .004, 0)
        b.block("BAG", "signal_orange", (.36, .22, .22), (-min(1.15, L - .5), -.16, 1.02), .05, 3)
    return b.done()


def tall(v):
    return min(1.72, v.inside_high - .10)


def attendant(v):
    """A folding seat on the wall that looks across the van."""
    b = Bench(v)
    if v.near:
        turn = [[0, 1, 0], [-1, 0, 0], [0, 0, 1]]                 # +x becomes -y
        b.add(*(p.moved(turn, (-.25, -.48, 0)) for p in one("van", True, v.close, legs="floor")))
        if v.people == "one":
            b.add(*(p.moved(turn, (-.25, -.38, CUSHION)) for p in sitting(7, "close" if v.close else "near")))
    return b.done()


# --------------------------------------------------------------------------------------------- blue lights
def dome(b, name, x, y, r=.055, high=.11, z=0.0):
    n = 20 if b.v.close else 12 if b.near else 6
    b.add(tagged(revolve("BLUE LIGHT", "lens_blue", [(0, high), (r * .6, high - .006), (r * .92, high * .78), (r, .02), (r, 0), (0, 0)], n, "z").moved(t=(x, y, z)), name, "lens" if b.v.close else "face"))
    if b.v.close:
        b.add(tagged(revolve("BLUE LIGHT", "white_lamp", [(0, high * .75), (r * .4, high * .75), (r * .4, .01)], 8, "z").moved(t=(x, y, z)), name, "source"))
    b.lamps.append(Lamp(name, "beacon_blue", (x, y, z + high * .6), (1.0, 0.0, 0.0), 2 * r, high * .8))


def blue_bar(v):
    b, w = Bench(v), min(.60, v.roof_half - .05)
    o = rounded([(-.02, .045), (-.29, .045), (-.27, .105), (-.05, .105)], .02, 4 if v.near else 1)
    b.add(plate("LIGHT BAR", "lamp_white", o, SIDE, -w * .55, w * .55))
    for s, n in ((1, "blue.L"), (-1, "blue.R")):
        p = tagged(plate("BLUE LIGHT", "lens_blue", o, SIDE, *sorted((s * w * .56, s * w))), n, "face")
        b.add(p)
        b.lamps.append(Lamp(n, "beacon_blue", (-.155, s * w * .78, .075), (1.0, 0.0, 0.0), .20, .07))
    if v.near:
        b.pair([rbox("LIGHT BAR FOOT", "black", (.20, .05, .09), (-.155, w * .60, .0), .01, 1), rbox("LIGHT BAR FOOT", "black", (.27, .03, .035), (-.155, w * .60, .035), .008, 1)])
    b.boxes.append(((.27, 2 * w, .07), (-.155, 0, .08)))
    return b.done()


def blue_rear(v):
    b, w = Bench(v), min(.55, v.roof_half - .10)
    for s, n in ((1, "blue_rear.L"), (-1, "blue_rear.R")):
        b.add(revolve("BLUE LIGHT FOOT", "black", [(0, .02), (.075, .02), (.080, -.08), (0, -.08)], 16 if v.near else 6, "z").moved(t=(.11, s * w, 0)))
        dome(b, n, .11, s * w, z=.02)
    return b.done()


def blue_front(v):
    """Two flashing lamps in the grille."""
    b = Bench(v)
    for s, n in ((1, "blue_front.L"), (-1, "blue_front.R")):
        b.block("BLUE LIGHT FRAME", "black", (.05, .15, .055), (.0, s * .24, .17), .012, 2 if v.close else 1)
        b.lamp("BLUE LIGHT", n, "beacon_blue", (.02, .125, .034), (.024, s * .24, .17), (1, 0, 0), .006, "lens_blue")
    return b.done()


PATIENT = Field("people", "On it", YES)
MODULES = (
    Thing("wheelchair", "Place for a wheelchair", place, weight=.6, where="floor", room=lambda v: 1.30, wide=lambda v: .80, high=lambda v: 1.02 if v.people != "one" else 1.40, most=6, mass=.03, kind="seating",
          fields=(Field("chair", "Wheelchair", (Option("yes", "In it", 3), Option("no", "Empty place", 1))), Field("people", "In the wheelchair", YES)), people=lambda v: 1),
    Thing("ramp", "Ramp, folded", ramp_in, weight=.5, where="floor", mount="rear", room=lambda v: .15, wide=lambda v: .84, high=lambda v: .78, most=1, mass=.03),
    Thing("ramp_out", "Ramp, down at the rear", ramp_out, weight=.1, where="rear", slots=("tow", "step", "low", "behind"), room=reach, asks=("floor_z",), mass=.03, fields=(Number("length", "Length", 1.2, 2.4, .1),),
          needs=(VAN, ("open_rear", "A ramp lies out of the rear doors: they must stand open"))),
    Thing("lift_in", "Lift for a wheelchair, folded", lift_in, weight=.3, where="floor", mount="rear", above=True, room=lambda v: .30, wide=lambda v: 1.10, high=lambda v: 1.25, most=1, mass=.13),
    Thing("lift_out", "Lift for a wheelchair, at work", lift_out, weight=.1, where="rear", slots=("tow", "step", "low", "behind"), room=lambda v: 1.29, asks=("floor_z",), mass=.13, fields=(Number("up", "How high", 0.0, 1.0, .1, "x"),),
          needs=(VAN, ("open_rear", "This lift works out of the rear doors: they must stand open"))),
    Thing("stretcher", "Stretcher", stretcher, weight=.4, where="floor", mount="rear", room=lambda v: 1.98, wide=lambda v: .62, high=lambda v: 1.02 if v.people != "one" else 1.25, most=2, mass=.06, kind="seating", fields=(PATIENT,), people=lambda v: 1),
    Thing("cabinets", "Medical cabinets", cabinets, weight=.3, where="wall", room=lambda v: v.length or .8, grow="length", likes=2.2, deep=lambda v: .45, high=tall, asks=("inside_high",), most=1, fields=(Number("length", "Length", .8, 3.0, .1),),
          mass=lambda v: .06 * (v.length or .8)),
    Thing("attendant", "Seat that looks across", attendant, weight=.3, where="wall", room=lambda v: .50, deep=lambda v: .86 if v.people != "one" else 1.10, high=lambda v: 1.42, over=False, most=2, mass=.02, fields=(Field("people", "On it", YES),), people=lambda v: 1),
    Thing("blue_bar", "Blue lights on the roof", blue_bar, weight=.3, where="roof", mount="front", area=lambda v: ((-min(.60, v.roof_half - .05), min(.60, v.roof_half - .05), -.30, 0.0),), high=lambda v: .13, asks=("roof_half",), mass=.012, gives=("blue",)),
    Thing("blue_rear", "Blue lights at the rear of the roof", blue_rear, weight=.3, where="roof", mount="rear", area=lambda v: ((-min(.55, v.roof_half - .10) - .09, min(.55, v.roof_half - .10) + .09, 0.0, .20),), high=lambda v: .14, asks=("roof_half",),
          mass=.004, gives=("blue",)),
    Thing("blue_front", "Blue lights in the grille", blue_front, weight=.3, where="front", mount="bumper", slots=("grille_lamps",), room=lambda v: .035, mass=.002, gives=("blue",)),
)
