"""What stands about on the deck of a working platform and hangs on its side (task 0890c, round 2): one shape each, however many there are. Seen on photos from 5 to 30 m: winches, hydraulic packs,
hose reels, bottle racks, pipes along the edge, lamp posts, vents, hoses, fenders, scaffolds, people in orange. A unit looks along +x and stands at (0, 0, 0); ``semi_dress`` puts them in their places.
"""
import math

import numpy as np

from .. import fit as F, plain as PL
from ..model import Model
from ..ship_bridge import person
from ..ship_frame import Field, Number, Option, Unit
from ..ship_kit import light

E = np.array
slab, cyl, tube = PL.slab, PL.cyl, PL.tube
TWO = 2 * math.pi


def _tone(*names):
    return Field("tone", "Colour", tuple(Option(t, t) for t in names))


def _box(mat, l, w, h, z=0.0):
    return Model([slab("STORES", mat, -l / 2, l / 2, -w / 2, w / 2, z, z + h, 0)])


def _frame(name, mat, x, y, h, r=.035):
    """Four posts with a ring at the top and one below: what a crane lifts a machine by."""
    P = [(-x, -y), (x, -y), (x, y), (-x, y)]
    return [tube(name, mat, [(*p, .05), (*p, h)], r, 6) for p in P] + [tube(name, mat, [(*p, z) for p in P], r, 6, closed=True) for z in (.10, h)]


def _ladder_cage(v):
    """Three metres of the hoops round a high ladder; it goes with the unit "hoop"."""
    if light():
        return Model([slab("LADDER CAGE", "rail", .80, .84, -.03, .03, 0, 3, 0)])
    ring = lambda a: (.14 + .70 * math.sin(a), .36 * math.cos(a))        # noqa: E731
    A = np.linspace(-.08, math.pi + .08, 6 if PL.plain() else 9)
    return Model([tube("CAGE", "rail", [(*ring(a), z) for a in A], .022, 4, caps=False) for z in (.35, 1.25, 2.15, 2.95)] + [tube("CAGE", "rail", [(*ring(a), 0), (*ring(a), 3)], .015, 4, caps=False) for a in np.linspace(.25, math.pi - .25, 3 if PL.plain() else 5)])


def _tugger(v):
    """A winch on its own bed: drum with wire, motor, brake, the guard over it."""
    if light():
        return _box(v.tone, 1.8, 1.5, 1.3)
    out = [slab("WINCH BED", v.tone, -.95, .95, s * .62 - .09, s * .62 + .09, 0, .20, .01) for s in (-1, 1)] + [slab("WINCH BED", v.tone, x - .08, x + .08, -.62, .62, .03, .18, 0) for x in (-.8, .8)]
    out += [slab("WINCH CHEEK", v.tone, -.42, .42, s * .62 - .03, s * .62 + .03, .15, 1.10, .02) for s in (-1, 1)] + [cyl("WINCH ROPE", "rope" if v.tone == "yellow" else "steel", (0, -.5, .72), (0, .5, .72), .34, 20)]
    out += [cyl("WINCH FLANGE", v.tone, (0, y - .025, .72), (0, y + .025, .72), .52, 22) for y in (-.5, .5)] + [cyl("WINCH MOTOR", "gear", (0, .66, .72), (0, 1.12, .72), .20, 16), cyl("WINCH BRAKE", "steel", (0, -.78, .72), (0, -.66, .72), .34, 18)]
    out += [tube("WINCH GUARD", v.tone, [(-.62, y, .15), (-.62, y, 1.0), (-.35, y, 1.30), (.35, y, 1.30), (.62, y, 1.0)], .03, 6) for y in (-.62, 0, .62)] + [tube("WINCH GUARD", v.tone, [(x, -.62, z), (x, .62, z)], .025, 6) for x, z in ((-.62, 1.0), (-.35, 1.30), (.35, 1.30), (.62, 1.0))]
    if not PL.plain():
        out += [cyl("WINCH ROPE LAY", "steel", (0, y, .72), (0, y + .035, .72), .352, 18) for y in np.arange(-.46, .46, .09)] + [tube("HOSE", "black", F._soft([E(p) for p in ((.05 + d, 1.0, .85), (.05 + d, 1.35, .75), (.1 + d, 1.35, .05), (.9, 1.2 + d, .04))], .18), .022, 6) for d in (0, .08)]
        out += [slab("LEVER BOX", "gear", .70, .90, .40, .75, .18, .95, .01)] + [tube("LEVER", "black", [(.80, .46 + .11 * i, .95), (.84, .46 + .11 * i, 1.16)], .012, 5) for i in range(3)]
    return Model(out)


def _power(v):
    """A hydraulic pack in its lifting frame: louvres, a door with gauges, an exhaust, hoses."""
    if light():
        return _box(v.tone, 2.6, 1.3, 1.9)
    out = [slab("SKID", "gear", -1.3, 1.3, s * .5 - .08, s * .5 + .08, 0, .18, 0) for s in (-1, 1)] + [slab("POWER PACK", v.tone, -1.2, 1.2, -.58, .58, .18, 1.75, .03), slab("POWER PACK ROOF", v.tone, -1.24, 1.24, -.62, .62, 1.75, 1.81, 0)]
    out += _frame("LIFTING FRAME", v.tone, 1.30, .68, 2.05) + [slab("POWER PACK DOOR", v.tone, -.95, -.05, s * .58 - .02, s * .58 + .02, .35, 1.60, 0) for s in (-1, 1)]
    for s in (-1, 1):
        out += F.louvre((.60, s * .585, .55), .9, .9, 90 * s, 6, v.tone)
    out += F.louvre((1.21, 0, .5), .85, 1.0, 0, 7, v.tone) + [cyl("POWER PACK PIPE", "steel", (-.8, .2, 1.8), (-.8, .2, 2.25), .07, 10)]
    if not PL.plain():
        out += [slab("GAUGES", "white", -1.225, -1.20, -.35, .30, 1.05, 1.50, 0), slab("GAUGES", "black", -1.232, -1.222, -.28, -.08, 1.2, 1.4, 0), slab("GAUGES", "red", -1.235, -1.222, .08, .18, 1.25, 1.35, 0), slab("DOOR SIGN", "yellow", -.62, -.42, -.605, -.60, 1.25, 1.45, 0), slab("DOOR SIGN", "yellow", -.62, -.42, .60, .605, 1.25, 1.45, 0)]
        out += [tube("HOSE", "black", F._soft([E(p) for p in ((-1.2, d, .55), (-1.55, d, .5), (-1.75, d * 1.5, .05), (-2.0, d * 2 + .3, .035))], .2), .03, 6) for d in (-.22, -.08, .06, .20)]
    return Model(out)


def _reel(v):
    """A hose on its reel in a stand, the hose's end laid off on deck."""
    r = v.size / 2
    if light():
        return Model([cyl("HOSE REEL", "black", (0, -.5, r + .1), (0, .5, r + .1), .85 * r, 8)])
    z = r + .14
    out = [slab("REEL STAND", v.tone, -r, r, s * .72 - .06, s * .72 + .06, 0, .14, .01) for s in (-1, 1)] + [slab("REEL STAND", v.tone, x - .06, x + .06, -.72, .72, .02, .12, 0) for x in (-.8 * r, .8 * r)]
    out += [tube("REEL STAND", v.tone, [(e * .75 * r, s * .72, .1), (0, s * .72, z)], .05, 6) for e in (-1, 1) for s in (-1, 1)] + [cyl("REEL AXLE", "steel", (0, -.80, z), (0, .80, z), .06, 10)]
    n = 7
    for i in range(1 if PL.plain() else n):
        w = 1.0 if PL.plain() else 1.0 / n
        y = -.5 + i * w
        out.append(cyl("HOSE REEL", "rubber", (0, y, z), (0, y + w * .985, z), .84 * r, 20, bevel=0 if PL.plain() else .4 * w))
    for y in (-.54, .54):
        a = np.arange(16) * TWO / 16
        out.append(tube("REEL RIM", v.tone, [(r * math.cos(t), y, z + r * math.sin(t)) for t in a], .035, 6, closed=True))
        out += [tube("REEL SPOKE", v.tone, [(0, y, z), (r * math.cos(t), y, z + r * math.sin(t))], .025, 5) for t in np.arange(6) * TWO / 6]
    out.append(tube("HOSE", "rubber", F._soft([E(p) for p in ((-.80 * r, .2, z - .2), (-1.05 * r, .2, .06), (-1.7 * r, .5, .06), (-2.2 * r, .1, .06))], .3), .055, 7))
    return Model(out)


def _bottles(v):
    """Gas bottles in a cage, two rows of six."""
    if light():
        return _box("gear", 1.7, .7, 1.7)
    out = _frame("BOTTLE RACK", "yellow", .85, .36, 1.95, .03) + [slab("BOTTLE RACK", "yellow", -.85, .85, -.36, .36, .10, .14, 0)] + [tube("BOTTLE RACK", "yellow", [(-.85, s * .36, z), (.85, s * .36, z)], .02, 5) for s in (-1, 1) for z in (.7, 1.25)]
    for i in range(6):
        for j in range(2):
            m = ("red", "steel", "white", "black", "orange", "steel")[(i + j) % 6]
            p = (-.70 + .28 * i, -.17 + .34 * j)
            out += [cyl("GAS BOTTLE", m, (*p, .14), (*p, 1.52), .115, 12), cyl("GAS BOTTLE", m, (*p, 1.52), (*p, 1.64), .115, 12, r2=.045), cyl("BOTTLE CAP", "steel", (*p, 1.62), (*p, 1.76), .04, 8)]
    return Model(out)


def _lamp_post(v):
    """A post with two flood lamps that look down on deck, its box at the foot, rungs."""
    h = v.high
    if light():
        return Model([slab("DECK LAMP POST", "yellow", -.05, .05, -.05, .05, 0, h, 0)])
    out = [slab("LAMP FOOT", "yellow", -.22, .22, -.22, .22, 0, .03, 0), cyl("DECK LAMP POST", "yellow", (0, 0, .03), (0, 0, h), .085, 12, r2=.055), slab("LAMP BOX", "gear", -.17, -.06, -.16, .16, .9, 1.35, .01), tube("LAMP ARM", "yellow", [(0, -.65, h - .1), (0, .65, h - .1)], .04, 7)]
    for s in (-1, 1):
        c = E([.14, s * .55, h - .02])
        out.append(PL.rbox("FLOOD LAMP", "gear", (.20, .46, .34), (0, 0, 0), .02, 1).moved(_lean(-35), c))
        out.append(slab("FLOOD GLASS", "ceiling_lamp", .10, .115, -.20, .20, -.14, .14, 0).moved(_lean(-35), c))
    if not PL.plain():
        out += [tube("LAMP RUNG", "yellow", [(0, -.17, z), (0, .17, z)], .012, 4) for z in np.arange(1.8, h - .5, .33)] + [tube("LAMP CABLE", "black", [(-.10, .0, 1.35), (-.09, 0, h - .2)], .012, 4)]
    return Model(out)


def _lean(deg):
    a = math.radians(-deg)
    return E([[math.cos(a), 0, math.sin(a)], [0, 1.0, 0], [-math.sin(a), 0, math.cos(a)]])


def _pipes(v):
    """Three metres of the pipes and cables that run along her deck, on a low rack; pieces stand end to end along y (the rack is 1.1 m deep along x)."""
    if light():
        return Model([slab("EDGE PIPE", "gear", -.45, .45, -1.5, 1.5, .5, .7, 0)])
    out = [slab("PIPE RACK", "upper", x - .05, x + .05, -.05, .05, 0, .62, 0) for x in (-.5, .5)] + [slab("PIPE RACK", "upper", -.6, .6, -.06, .06, .46, .58, 0)]
    out += [tube("EDGE PIPE", m, [(x, -1.5, .58 + r), (x, 1.5, .58 + r)], r, 9, caps=False) for x, r, m in ((-.48, .085, "red"), (-.24, .11, "upper"), (.0, .06, "gear"), (.14, .06, "upper"))]
    out += [slab("CABLE TRAY", "steel", .28, .60, -1.5, 1.5, .58, .595, 0), slab("CABLE TRAY", "steel", .28, .295, -1.5, 1.5, .58, .67, 0), slab("CABLE TRAY", "steel", .585, .60, -1.5, 1.5, .58, .67, 0)]
    if not PL.plain():
        out += [tube("CABLE", "black", [(.33 + .055 * i, -1.5, .618), (.33 + .055 * i + .006 * (-1) ** i, 0, .620), (.33 + .055 * i, 1.5, .618)], .022, 5, caps=False) for i in range(5)]
        out += [cyl("PIPE FLANGE", m, (x, .72, .58 + r), (x, .79, .58 + r), r * 1.55, 12) for x, r, m in ((-.48, .085, "red"), (-.24, .11, "upper"))] + [tube("PIPE CLAMP", "steel", [(x - r, 0, .58), (x - r, 0, .60 + 1.6 * r), (x, 0, .59 + 2.05 * r), (x + r, 0, .60 + 1.6 * r), (x + r, 0, .58)], .012, 4) for x, r in ((-.48, .085), (-.24, .11), (.0, .06), (.14, .06))]
    return Model(out)


def _pipes_end(v):
    """Where a run of those pipes ends: each bends down through the deck, on from the run along +y or, the other end, along -y."""
    g = -1 if v.way == "back" else 1
    if light():
        return Model([slab("EDGE PIPE", "gear", -.45, .45, *sorted((0, .2 * g)), 0, .7, 0)])
    n = {.085: 12, .11: 12, .06: 9}
    out = []
    for x, r, m, d in ((-.48, .085, "red", .30), (-.24, .11, "upper", .42), (.0, .06, "gear", .24), (.14, .06, "upper", .24)):
        out += [tube("EDGE PIPE", m, F._soft([E(p) for p in ((x, 0, .58 + r), (x, g * d, .58 + r), (x, g * d, 0))], .16), r, n[r]), cyl("PIPE COLLAR", "gear", (x, g * d, 0), (x, g * d, .10), 1.35 * r, n[r])]
    return Model(out + [slab("CABLE BOX", "gear", .24, .64, *sorted((-.02 * g, .26 * g)), 0, .74, .01)])


def _vents(v):
    """The heads of tanks' air pipes, by three: two bent over, one with a cap; their coaming."""
    if light():
        return _box("upper", .3, 1.2, .9)
    out = [slab("VENT COAMING", "yellow", *q, 0, .16, 0) for q in ((-.42, -.38, -.85, .85), (.38, .42, -.85, .85), (-.42, .42, -.85, -.81), (-.42, .42, .81, .85))]
    for y, r, h in ((-.52, .10, .95), (0, .13, 1.15)):
        out += [tube("TANK VENT", "upper", F._soft([E(p) for p in ((-.12, y, 0), (-.12, y, h), (.22, y, h), (.22, y, h - .36))], .16), r, 12), cyl("TANK VENT", "gear", (.22, y, h - .42), (.22, y, h - .30), 1.3 * r, 12)]
    out += [cyl("TANK VENT", "upper", (0, .52, 0), (0, .52, .72), .11, 12), cyl("TANK VENT", "upper", (0, .52, .72), (0, .52, .80), .24, 16), cyl("TANK VENT", "upper", (0, .52, .80), (0, .52, .90), .24, 16, r2=.05)]
    return Model(out)


def _hydrant(v):
    """Where the fire hose is fixed: a red pipe with two valves, a box with the hose, a sign over it."""
    if light():
        return _box("red", .3, .9, 1.3)
    out = [cyl("HYDRANT", "red", (0, -.25, 0), (0, -.25, .95), .07, 12), tube("HYDRANT", "red", [(0, -.42, .80), (0, -.08, .80)], .05, 9), slab("HOSE BOX", "red", -.13, .13, .12, .82, .35, 1.15, .02), slab("HOSE BOX", "red", .13, .145, .16, .78, .39, 1.11, .005), slab("HYDRANT FOOT", "red", -.10, .10, .44, .50, 0, .35, 0)]
    out += [slab("SIGN", "red", .0, .012, .30, .64, 1.45, 1.79, 0), tube("SIGN POST", "red", [(-.01, .47, 1.1), (-.01, .47, 1.75)], .018, 5), slab("SIGN", "white", .013, .016, .38, .56, 1.53, 1.71, 0)]
    if not PL.plain():
        for y in (-.42, -.08):
            out += [cyl("HYDRANT VALVE", "red", (0, y, .80), (.16, y, .76), .045, 10), cyl("HYDRANT CAP", "bronze", (.16, y, .76), (.20, y, .75), .055, 10), tube("VALVE WHEEL", "red", [(.07 * math.cos(t), y + .07 * math.sin(t), .93) for t in np.arange(8) * TWO / 8], .010, 4, closed=True), tube("VALVE WHEEL", "red", [(-.07, y, .93), (.07, y, .93)], .008, 4, caps=False), cyl("VALVE STEM", "steel", (0, y, .80), (0, y, .93), .012, 6)]
    return Model(out)


def _basket(v):
    """An open cargo basket with sides of mesh: gear in it, its four slings laid together."""
    l, w, h = 3.6, 1.6, 1.1
    if light():
        return _box(v.tone, l, w, h)
    out = [slab("BASKET FLOOR", v.tone, -l / 2, l / 2, -w / 2, w / 2, .10, .16, 0)] + [slab("BASKET FOOT", v.tone, x - .09, x + .09, -w / 2, w / 2, 0, .10, 0) for x in (-1.1, 1.1)]
    out += [tube("CARGO BASKET", v.tone, [(x, s * (w / 2 - .03), .1), (x, s * (w / 2 - .03), h)], .032, 6) for x in np.linspace(-l / 2 + .03, l / 2 - .03, 5) for s in (-1, 1)] + [tube("CARGO BASKET", v.tone, [(-l / 2 + .03, -w / 2 + .03, z), (l / 2 - .03, -w / 2 + .03, z), (l / 2 - .03, w / 2 - .03, z), (-l / 2 + .03, w / 2 - .03, z)], .032, 6, closed=True) for z in (.62, h)]
    out += [slab("BASKET MESH", "net", -l / 2, l / 2, s * (w / 2 - .03) - .002, s * (w / 2 - .03) + .002, .16, h, 0) for s in (-1, 1)] + [slab("BASKET MESH", "net", s * (l / 2 - .03) - .002, s * (l / 2 - .03) + .002, -w / 2, w / 2, .16, h, 0) for s in (-1, 1)]
    out += [PL.rbox("CRATE", "timber", (.95, .9, .62), (-1.1, .1, .48), .02, 1), PL.rbox("TOOL CHEST", "red", (.8, .5, .45), (-.1, -.35, .39), .03, 1), cyl("PIPE PIECE", "rusty", (.1, .45, .30), (1.6, .40, .30), .13, 14), cyl("PIPE PIECE", "steel", (.2, .15, .28), (1.6, .12, .28), .10, 14), cyl("OIL DRUM", "box", (1.25, -.40, .16), (1.25, -.40, 1.04), .28, 16)]
    if not PL.plain():
        out += [tube("BASKET SLING", "steel", F._soft([E(p) for p in ((a * (l / 2 - .1), b * (w / 2 - .05), h), (a * .7, b * .3, h + .10), (.2 * a, .1 * b, .85 + .1))], .2), .016, 5) for a in (-1, 1) for b in (-1, 1)] + [tube("SLING RING", "orange", [(.2 + .13 * math.cos(t), .13 * math.sin(t), 1.0) for t in np.arange(10) * TWO / 10], .02, 6, closed=True)]
    return Model(out)


def _scaffold(v):
    """Tubes and planks where somebody works at a wall: two floors, a ladder, a toe board."""
    if light():
        return Model([slab("SCAFFOLD", "timber", -.6, .6, -1.2, 1.2, 1.95, 2.0, 0), slab("SCAFFOLD", "steel", -.6, -.55, -1.2, 1.2, 0, 4.9, 0)])
    X, Y = (-.6, .6), (-1.2, 1.2)
    out = [tube("SCAFFOLD", "steel", [(x, y, 0), (x, y, 5.1)], .026, 6) for x in X for y in Y] + [tube("SCAFFOLD", "steel", [(x, -1.4, z), (x, 1.4, z)], .026, 6) for x in X for z in (.25, 1.95, 2.95, 3.95, 4.95)] + [tube("SCAFFOLD", "steel", [(-.75, y, z), (.75, y, z)], .026, 6) for y in Y for z in (.25, 1.9, 2.95, 3.9, 4.95)]
    out += [tube("SCAFFOLD", "steel", [(.6, -1.2, .3), (.6, 1.2, 1.9)], .024, 6), tube("SCAFFOLD", "steel", [(.6, 1.2, 2.0), (.6, -1.2, 3.9)], .024, 6)]
    out += [slab("PLANK", "timber", -.55 + .23 * i, -.55 + .23 * i + .21, -1.35, 1.35, z, z + .045, 0) for i in range(5) for z in (1.97, 3.97)] + [slab("PLANK", "timber", .60, .63, -1.3, 1.3, z, z + .17, 0) for z in (2.0, 4.0)]
    if not PL.plain():
        out += [tube("LADDER SIDE", "alu", [(-.80, y, 0), (-.68, y, 4.9)], .022, 5) for y in (-.95, -.60)] + [tube("LADDER RUNG", "alu", [(-.80 + .12 * z / 4.9, -.95, z), (-.80 + .12 * z / 4.9, -.60, z)], .014, 4) for z in np.arange(.3, 4.8, .3)]
        out += [cyl("SCAFFOLD FOOT", "steel", (x, y, 0), (x, y, .02), .08, 8) for x in X for y in Y]
    return Model(out)


def _fender(v):
    """A great air filled fender in its net of chain and tyres, against her side: +x = outwards, its axis along y."""
    r, l = v.size / 2, 1.9 * v.size
    if light():
        return Model([cyl("AIR FENDER", "rubber", (r, -l / 2, 0), (r, l / 2, 0), r, 8)])
    n = 14 if PL.plain() else 26
    s = np.linspace(-1, 1, 9 if PL.plain() else 13)
    prof = [(max(.02, r * (1 - max(0, (abs(q) - .55) / .45) ** 2.2) ** .5), q * l / 2) for q in s]
    body = F.outward(F.revolve("AIR FENDER", "rubber", [(a, b) for a, b in prof], n, "y", 40))
    out = [body.moved(np.eye(3), (r, 0, 0))]
    ty = 5 if PL.plain() else 7
    for i in range(ty):
        for a in np.arange(6 if PL.plain() else 8) * TWO / (6 if PL.plain() else 8) + (.4 if i % 2 else 0):
            y = -.36 * l + .72 * l * i / (ty - 1)
            c, k = E([r + r * 1.03 * math.cos(a), y, r * 1.03 * math.sin(a)]), .20 * r
            u = E([-math.sin(a), 0, math.cos(a)])
            if c[0] < .12 * r:
                continue
            out.append(tube("FENDER TYRE", "black", [c + u * k * math.cos(t) + E([0, k * math.sin(t), 0]) for t in np.arange(5 if PL.plain() else 7) * TWO / (5 if PL.plain() else 7)], .42 * k, 4, closed=True))
    out += [tube("FENDER CHAIN", "rusty", [(r * .9, e * .5 * l, 0), (.06, e * .42 * l, 1.6 * r), (.05, e * .40 * l, v.hangs)], .035, 5) for e in (-1, 1)]
    return Model(out)


def _worker(v):
    """Somebody who works on deck: orange or dark blue overalls with bright bands, a helmet."""
    if light():
        return Model([slab("PERSON", "orange", -.12, .12, -.2, .2, 0, 1.75, 0)])
    return Model(person(v.pose, int(v.look), v.wears, True))


def _steel(v):
    """Beams on timbers: what is welded on next."""
    if light():
        return _box("rusty", 6, 1.2, .7)
    out = [slab("PALLET", "timber", x - .10, x + .10, -.75, .75, 0, .14, 0) for x in (-2.2, 0, 2.2)]
    for i, (y, z, m) in enumerate(((-.5, .14, "rusty"), (0, .14, "gear"), (.5, .14, "rusty"), (-.24, .46, "rusty"))):
        a, b = -2.9 + .15 * i, 2.8 + .1 * i
        out += [slab("STEEL BEAM", m, a, b, y - .15, y + .15, z + q, z + q + .02, 0) for q in (0, .28)] + [slab("STEEL BEAM", m, a, b, y - .01, y + .01, z + .02, z + .28, 0)]
    return Model(out + [slab("STEEL PLATE", "rusty", .2, 2.6, .22, .24, .14, 1.05, 0).moved(E([[1, 0, 0], [0, .96, .28], [0, -.28, .96]]), (0, .6, 0))])


def _coil(v):
    """A thick rope laid down in a heap of turns."""
    if light():
        return Model([cyl("ROPE COIL", "rope", (0, 0, 0), (0, 0, .4), .7, 8)])
    out = []
    for i in range(3 if PL.plain() else 5):
        for j in range(1 if PL.plain() else 2):
            q = .72 - .17 * j - .03 * (i % 2)
            c = .05 * E([math.cos(2.1 * i), math.sin(2.1 * i)])
            out.append(tube("ROPE COIL", v.tone, [(c[0] + q * math.cos(t), c[1] + q * math.sin(t), .07 + .125 * i + .02 * math.sin(3 * t + i)) for t in np.arange(16) * TWO / 16], .068, 6, closed=True))
    return Model(out + [tube("ROPE COIL", v.tone, F._soft([E(p) for p in ((.70, .1, .55), (1.0, .4, .20), (1.3, .5, .07), (1.9, .2, .07))], .3), .068, 7)])


def _drums(v):
    """Four drums on a pallet in a tray that catches what leaks."""
    if light():
        return _box(v.tone, 1.3, 1.3, 1.1)
    out = [slab("DRIP TRAY", "yellow", -.72, .72, -.72, .72, 0, .16, 0)]
    for i, (x, y) in enumerate(((-.32, -.32), (.32, -.32), (-.32, .32), (.32, .32))):
        m = v.tone if i != 2 else "steel"
        out += [cyl("OIL DRUM", m, (x, y, .16), (x, y, 1.04), .29, 18)] + ([] if PL.plain() else [tube("OIL DRUM", m, [(x + .295 * math.cos(t), y + .295 * math.sin(t), z) for t in np.arange(14) * TWO / 14], .012, 4, closed=True) for z in (.17, .45, .75, 1.04)] + [cyl("DRUM CAP", "steel", (x + .16, y, 1.04), (x + .16, y, 1.06), .035, 8)])
    return Model(out)


def _signs(v):
    """Boards on a rail or a wall: what one must wear, where one gets off the ship. +x = where one reads them from."""
    if light():
        return Model([slab("SIGN", "white", 0, .02, -.6, .6, 0, .5, 0)])
    out = [slab("SIGN", "white", 0, .012, -.72, .72, 0, .62, 0)] + [slab("SIGN", m, .013, .016, y - .20, y + .20, .16, .56, 0) for y, m in ((-.46, "box"), (0, "yellow"), (.46, "box"))]
    if not PL.plain():
        out += [slab("SIGN", "black", .013, .016, y - .20, y + .20, .05 + .045 * k, .072 + .045 * k, 0) for y in (-.46, 0, .46) for k in range(2)] + [cyl("SIGN", "white", (.016, y, .38), (.018, y, .38), .11, 14) for y in (-.46, .46)] + [slab("SIGN", "black", .017, .019, -.02, .02, .28, .48, 0)]
    return Model(out)


def _coiled(v):
    """A hose hung up in loops on its hook, on a wall: +x = outwards."""
    if light():
        return Model([slab("HOSE", v.tone, 0, .12, -.25, .25, -.8, 0, 0)])
    out = [slab("HOSE HOOK", "steel", 0, .20, -.05, .05, -.04, .02, 0)]
    for i in range(2 if PL.plain() else 4):
        w, h = .26 + .02 * i, .82 + .07 * ((i * 3) % 4)
        out.append(tube("HOSE", v.tone, [(.05 + .035 * i, w * math.sin(t), -.5 * h + .5 * h * math.cos(t)) for t in np.arange(12) * TWO / 12], .019, 5, closed=True))
    return Model(out)


def _toilet(v):
    """A small store of plate with a door, a lamp over it, slings on top: paint, tools, a smoker's place."""
    if light():
        return _box(v.tone, 2.4, 2.4, 2.5)
    out = [slab("SKID", "gear", -1.2, 1.2, y - .08, y + .08, 0, .14, 0) for y in (-.9, .9)] + [slab("SMALL STORE", v.tone, -1.2, 1.2, -1.2, 1.2, .14, 2.50, .03), slab("SMALL STORE ROOF", v.tone, -1.25, 1.25, -1.25, 1.25, 2.50, 2.56, 0)]
    out += [slab("STORE RIB", v.tone, -1.2 + .4 * i - .03, -1.2 + .4 * i + .03, s * 1.2 - .04, s * 1.2 + .04, .2, 2.45, 0) for i in range(1, 6) for s in (-1, 1)]
    out += [slab("STORE DOOR", "white" if v.tone != "white" else "gear", 1.2, 1.225, -.45, .45, .22, 2.15, .008), slab("STORE LAMP", "ceiling_lamp", 1.2, 1.30, -.13, .13, 2.28, 2.36, 0), slab("SIGN", "yellow", 1.225, 1.228, -.14, .14, 1.45, 1.73, 0)]
    out += [tube("LIFTING EYE", "steel", [(x - .08, y, 2.55), (x - .08, y, 2.68), (x + .08, y, 2.68), (x + .08, y, 2.55)], .018, 5) for x in (-1.05, 1.05) for y in (-1.05, 1.05)]
    if not PL.plain():
        out += F.louvre((-1.21, 0, 1.5), .8, .6, 180, 6, v.tone) + [cyl("DOOR HANDLE", "steel", (1.23, .32, 1.1), (1.23, .32, 1.35), .014, 6)]
    return Model(out)


TONE = _tone("red", "yellow", "orange", "box", "gear", "white")
MODULES = (
    Unit("ladder_cage", "Hoops round a high ladder", _ladder_cage, size=lambda v: (.9, .8, 3)), Unit("deck_winch", "Winch on its own bed", _tugger, fields=(TONE,), size=lambda v: (2.0, 2.4, 1.4)),
    Unit("power_pack", "Hydraulic pack", _power, fields=(TONE,), size=lambda v: (4.0, 1.5, 2.3)), Unit("hose_reel", "Hose on its reel", _reel, fields=(TONE, Number("size", "Size", 1, 4, .1)), size=lambda v: (2.4 * v.size, 1.7, 1.2 * v.size)),
    Unit("bottle_rack", "Gas bottles in a cage", _bottles, size=lambda v: (1.8, .8, 2)), Unit("deck_lamp", "Post with two flood lamps", _lamp_post, fields=(Number("high", "Height", 3, 14, .5),), size=lambda v: (.6, 1.6, v.high)),
    Unit("edge_pipes", "Pipes and wires along the deck, 3 m", _pipes, size=lambda v: (1.2, 3.0, .85)), Unit("edge_pipes_end", "Where those pipes end", _pipes_end, fields=(Field("way", "Goes", (Option("on", "On"), Option("back", "Back"))),), size=lambda v: (1.3, .6, .85)), Unit("tank_vents", "Air pipes of the tanks", _vents, size=lambda v: (.9, 1.7, 1.2)), Unit("hydrant", "Fire hose point", _hydrant, size=lambda v: (.4, 1.4, 1.8)),
    Unit("basket", "Open cargo basket", _basket, fields=(TONE,), size=lambda v: (3.6, 1.6, 1.2)), Unit("scaffold", "Scaffold", _scaffold, size=lambda v: (1.7, 2.8, 5.1)),
    Unit("air_fender", "Air filled fender", _fender, fields=(Number("size", "Size", 1, 5, .1), Number("hangs", "Height of its hooks over it", 1, 20, .1)), size=lambda v: (v.size, 2 * v.size, v.size)),
    Unit("worker", "Somebody who works on deck", _worker, fields=(Field("pose", "Pose", tuple(Option(p, p) for p in ("STANDING", "PANEL", "POINTING", "WALKING"))), Field("wears", "Wears", (Option("OFFSHORE", "Orange overalls"), Option("WORKSHOP", "Blue overalls"))), Number("look", "Look", 0, 3, 1)), size=lambda v: (.6, .7, 1.8)),
    Unit("steel_pile", "Beams on timbers", _steel, size=lambda v: (6.0, 1.7, 1.1)), Unit("rope_coil", "Heap of rope", _coil, fields=(_tone("rope", "box", "white"),), size=lambda v: (2.6, 1.5, .7)), Unit("drums", "Drums in a tray", _drums, fields=(_tone("box", "red", "orange"),), size=lambda v: (1.45, 1.45, 1.1)),
    Unit("sign_boards", "Boards with signs", _signs, size=lambda v: (.03, 1.5, .62)), Unit("hung_hose", "Hose on a hook", _coiled, fields=(_tone("rubber", "red", "yellow"),), size=lambda v: (.2, .6, 1.0)), Unit("small_store", "Small store with a door", _toilet, fields=(TONE,), size=lambda v: (2.5, 2.5, 2.7)),
)
