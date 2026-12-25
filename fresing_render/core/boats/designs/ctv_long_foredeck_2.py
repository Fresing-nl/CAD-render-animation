"""Crew transfer vessel, 25 m: a long working foredeck, a raised step-over platform at the bow, the house aft with the wheelhouse on its top
(task 0892b). Steel catamaran; made of ``boat_kit``'s pieces. ``tasks/0892/BOAT-WAY.md`` says how it was made and measured.

Sizes are written as on a drawing: ``f`` = metres from the transom, y to port, z over the water, for a boat of 25.2 x 10.2 m. ``Boat`` lays them out
for another length and beam: the house keeps its length, the deck in front of it grows, and what repeats (stays, lashing points, fenders,
seats) comes as often as it fits.
"""
import math

import numpy as np
from dataclasses import replace

from ...vessel_kinds import BY_KEY
from .. import boat_kit as K, fit as F, hull as H, shared as S
from ..boat_kit import box, by, cyl, light
from ..cabin import Ring, plate as wall_plate
from ..model import Model, Move
from ..spec import Design, Size
from ...vehicles import kit
from ...vehicles.kit import Part, part, tube

E = np.array
LENGTH, BEAM = 25.2, 10.2
AFT, FORE, BOW = 1.57, 2.34, 3.60                          # the three decks over the water
FRONT = 9.50                                               # the house's front, where the foredeck begins
#: what she can be made with besides the kind's own ``load`` (the first = as she comes). 0890a's frame makes choices of them; till then ``sp`` may carry them.
SETS = {"length": (25.2, 20.0, 28.0), "beam": (10.2, 8.5, 10.8), "cranes": ("auto", "none", "port", "both"), "at_work": (False, True), "fender": ("blocks", "tubes"), "mast": ("single", "short"),
        "drive": ("screws", "jets"), "seats": (12, 6, 0), "people": (True, False), "rafts": ("four", "two")}

# the hull's long lines, one half of a section all the way round: (f, y, z)
LINES = (
    ((0, 0, BOW), (25.10, 0, BOW)),
    ((0, 4.96, BOW), (3, 5.02, BOW), (10, 5.05, BOW), (13, 4.97, BOW), (16, 4.82, BOW), (20, 4.50, BOW), (22.3, 4.30, BOW), (25.10, 4.24, BOW)),
    ((0, 5.02, 1.50), (3, 5.07, 1.50), (10, 5.10, 1.50), (13, 5.01, 1.63), (16, 4.84, 1.83), (20, 4.49, 2.13), (22.3, 4.27, 2.28), (25.06, 3.93, 2.50)),
    ((0, 4.97, .54), (8, 5.00, .60), (13, 4.80, .77), (16, 4.55, .93), (20, 4.12, 1.20), (23.3, 3.70, 1.43), (24.98, 3.49, 1.52)),
    ((0, 4.72, -.58), (8, 4.72, -.50), (13, 4.45, -.36), (16, 4.20, -.27), (21, 3.76, -.13), (23.6, 3.53, -.07), (24.94, 3.45, -.05)),
    ((0, 3.55, -1.02), (3.2, 3.55, -1.04), (5.8, 3.54, -1.28), (10, 3.52, -1.41), (16, 3.48, -1.50), (22.6, 3.45, -1.43), (24.1, 3.45, -1.30), (24.70, 3.45, -.98), (24.92, 3.45, -.42)),
    ((0, 2.42, -.50), (8, 2.42, -.45), (16, 2.66, -.25), (21, 3.06, -.13), (23.6, 3.36, -.07), (24.94, 3.45, -.05)),
    ((0, 2.32, .25), (8, 2.32, .30), (16, 2.48, .70), (21, 2.80, 1.12), (23.8, 3.20, 1.46), (24.98, 3.46, 1.52)),
    ((0, 2.20, .56), (8, 2.20, .60), (16, 2.38, 1.06), (21, 2.70, 1.44), (23, 3.04, 1.72), (25.02, 3.60, 2.12)),
    ((0, 1.98, .82), (8, 1.98, .86), (16, 2.18, 1.36), (21, 2.50, 1.68), (23, 2.86, 1.98), (25.05, 3.72, 2.56)),
    ((0, 1.66, 1.01), (8, 1.66, 1.05), (16, 1.90, 1.56), (21, 2.24, 1.84), (23, 2.62, 2.14), (25.07, 3.72, 2.86)),
    ((0, 1.25, 1.13), (8, 1.25, 1.17), (16, 1.52, 1.69), (21, 1.88, 1.94), (23, 2.30, 2.26), (25.08, 3.52, 2.98)),
    ((0, 0, 1.20), (8, 0, 1.23), (16, 0, 1.75), (21, 0, 1.98), (23, 0, 2.32), (25.10, 0, 3.02)),
)
TOP = ((8.0, 1.86), (9.8, 2.85), (13, 3.02), (17, 3.22), (20.6, 3.41), (21.05, 3.43))                        # the bulwark's upper edge (f, z)
LOW = ((8.0, 1.80), (9.55, 1.82), (9.75, 1.98), (9.95, 2.43), (20.45, 2.43), (20.65, 2.39), (20.75, 2.30), (21.05, 2.30))    # and its lower one


#: left out of the light level, by the beginning of a part's name
FINE = ("LADDER", "BITTS BAR", "VENT", "SHAFT BEARING", "SHAFT CLAMP", "AERIAL FOOT", "BULWARK EDGE", "LAMP BRACKET", "LAMP SHELF", "CRANE PIN", "CRANE RACK", "CRANE EYE", "MANHOLE", "STAIRS", "RUDDER STOCK", "MAST YARD", "DOOR LEAF", "STAY", "STRUT",
        "LAMP ROUND", "CRANE HOOK", "FENDER BOLT", "GRATING", "CRANE LEVER", "CRANE RING", "CRANE SHEAVE", "CRANE CRADLE", "CRANE RAM", "BITTS FOOT", "PROPELLER HUB", "RADAR BOX", "SEARCH FORK", "CRANE PEDESTAL", "RADAR SCANNER", "DOOR PANE", "CRANE ROD", "CRANE VALVES", "CRANE COLLAR", "RADAR AXLE")

#: too small to be seen from 5 m on: left out at Normal too
SMALL = ("DOOR HINGE", "RAFT STRAP", "WALL CABLE", "CRANE BOLT", "LIFEBUOY LINE", "DOOR STEP", "HATCH GRIP", "CRANE RACK CAP", "CRANE CLAMP", "WHEEL")


class Boat:
    def __init__(self, sp):
        g = lambda k: sp.get(k, SETS[k][0])                                                         # noqa: E731
        self.L, self.B = float(g("length")), float(g("beam"))
        self.more, self.wide = self.L - LENGTH, (self.B - BEAM) / 2
        self.get = g
        self.load = sp["load"]
        c = g("cranes")
        self.cranes = {"auto": (1,) if self.load in ("crane", "both") else (), "none": (), "port": (1,), "both": (1, -1)}[c]
        self.lines = [[self.p(*q) for q in line] for line in LINES]

    def X(self, f):
        f = np.asarray(f, float)
        g = np.where(f <= 10, f, np.where(f >= 19, f + self.more, 10 + (f - 10) * (9 + self.more) / 9))
        return g - self.L / 2 if g.ndim else float(g) - self.L / 2

    def Y(self, y):
        y = np.asarray(y, float)
        g = y + np.sign(y) * self.wide * np.clip(np.abs(y) / 2.0, 0, 1)
        return g if g.ndim else float(g)

    def p(self, f, y, z):
        return (self.X(f), self.Y(y), z)

    def path(self, *q):
        return [self.p(*a) for a in q]

    def on(self, k, f):
        """(y, z) of the hull's long line ``k`` at a place."""
        P = E(LINES[k], float)
        return self.Y(float(H.curve(P[:, 0], P[:, 1], [f])[0])), float(H.curve(P[:, 0], P[:, 2], [f])[0])

    def side(self, f, z):
        """Half her breadth at a height, on the outside."""
        q = E([self.on(k, f) for k in (4, 3, 2, 1)])
        return float(np.interp(z, q[:, 1], q[:, 0]))

    def top(self, f):
        P = E(TOP)
        return float(np.interp(f, P[:, 0], P[:, 1]))


def edge(q):
    """Where the platform's round edge lies, metres from the transom, ``q`` metres beside her middle."""
    return 19.63 + .40 * abs(q) ** 2.04


def nose(b, d=0.0, n=17):
    """The step-over platform from above: round towards the deck, open to the bow. ``d``: its edge moved in."""
    w = np.linspace(-3.02, 3.02, by(n, 13, 7))
    P = [(edge(q), q) for q in w]
    P = [(b.X(f), b.Y(y)) for f, y in P] + [(b.X(26), b.Y(3.02)), (b.X(26), b.Y(-3.02))]
    return H.inset(P, d) if d else E(P)


def body(b):
    M = K.shell(b.lines)
    big = 9 + b.B
    M = M - S.box((-99, b.X(FRONT)), (-big, big), (AFT, 9))
    well = S.box((b.X(FRONT) - .01, b.X(21.98)), (-big, big), (FORE, 9)) - H.prism(nose(b), 0, 9)
    lid = H.side_prism([(b.X(20.9), 3.425), (b.X(23.25), 3.53), (b.X(23.25), 9), (b.X(20.9), 9)], -big, big) - H.prism(nose(b), 0, 9)
    M = M - lid                                                                                          # her side rises into the bow: there it is the bulwark
    e = [(b.X(f), min(b.side(f, FORE), b.on(1, f)[0]) - .05) for f in np.linspace(20.98, 23.25, 8)]
    keep = H.prism(e + [(x, 99) for x, _ in e[::-1]], 0, 9)
    M = M - (well - keep - keep.mirror((0, 1, 0))) - S.box((-99, b.X(.95)), (-1.02, 1.02), (-3, 9))                                        # between the sterns: the grating platform
    return M


def hull(b, sp, parts):
    M = body(b)
    V, T = H.arrays(M)
    shown = M
    if not light():
        for s in (1, -1):                                                                          # the bow thruster's tunnel, the grating's bed
            shown = shown - kit.m3.Manifold.cylinder(3, .33, .33, by(32, 20, 8)).rotate([90, 0, 0]).translate([b.X(21.5), s * 3.4 + 1.5, -.92])
        shown = shown - (H.prism(nose(b, .10), BOW - .045, 9) ^ S.box((-99, b.X(24.55)), (-9, 9), (0, 9)))
    parts += S.hull_parts(shown, .9, 24)
    # bulwark: a plate that stands free over the deck's edge, on its stays
    P, Q = E(TOP), E(LOW)
    f = np.unique(np.r_[P[:, 0], Q[:, 0], np.linspace(8, 21.05, 7 if light() else 22)])
    y = E([b.on(1, v)[0] for v in f])
    lo, hi = np.interp(f, Q[:, 0], Q[:, 1]), np.interp(f, P[:, 0], P[:, 1])
    for s in (1, -1):
        A, C = np.stack([b.X(f), s * y, lo], 1), np.stack([b.X(f), s * (y + .015), hi], 1)
        parts.append(K.sheet("BULWARK", "hull", A, C, .012, (0, -s, 0)))
        cap = E([(-.035, -.012), (.035, -.012), (.035, .012), (-.035, .012)])
        parts.append(F.outward(kit.bar("BULWARK CAP", "hull", C + [0, -s * .006, .006], cap, (0, s, 0), angle=30)))
        k = f >= 9.95
        parts += [tube("BULWARK EDGE", "hull", (A + [0, -s * .006, 0])[k & (f <= 21)], .016, by(8, 6, 4))]
        n = int(round((b.X(20.3) - b.X(10.3)) / (1.02 if not light() else 4)))
        for q in np.linspace(b.X(10.3), b.X(20.3), n + 1):
            v = float(np.interp(q, b.X(f), f))
            yy = float(np.interp(v, f, y))
            parts += K.stay((q, s * (yy - .008), FORE), b.top(v) - FORE - .02, .27, (0, -s, 0), -.012)
    tree = F.tree_of(np.concatenate([V, *[p.V for p in parts if p.name == "BULWARK"]]), _stack([(V, T), *[(p.V, p.T) for p in parts if p.name == "BULWARK"]]))
    return V, T, tree


def _stack(meshes):
    n, out = 0, []
    for V, T in meshes:
        out.append(np.asarray(T) + n)
        n += len(V)
    return np.concatenate(out)


def fenders(b, parts):
    """Rubbing strips round her, the bow's blocks, the stern's pads."""
    two = F.both
    f = np.linspace(.02, 22.3, by(30, 16, 8))
    parts += two(K.strip([(b.X(v), b.on(2, v)[0], b.on(2, v)[1]) for v in f], .10, .15))
    f = np.linspace(.02, 24.8, by(26, 14, 6))
    parts += two(K.strip([(b.X(v), b.side(v, .10), .10) for v in f], .06, .17))
    if not light():
        for a, c in ((.9, 2.0), (4.9, 6.1), (8.9, 10.1)):
            t = np.linspace(0, 1, 4)
            z = .22 + t * (b.on(2, c)[1] - .10 - .22)
            parts += two(K.strip([(b.X(a + (c - a) * k), b.side(a + (c - a) * k, q), q) for k, q in zip(t, z)], .07, .12, 9, out=(0, 1, 0), flats=None))
        for z in (2.98, 3.42):
            parts += two(K.strip([(b.X(v), b.side(v, z), z) for v in (22.2, 23.2, 24.2, 25.0)], .06, .10, 9, flats=None))
    half = b.Y(4.32)
    if b.get("fender") == "blocks" or light():
        n = max(5, int(round(2 * half / 1.22)) // 2 * 2 + 1)
        parts += K.bow_blocks(b.X(25.12), half, 3.03, 3.66, .60, .20, n)
    else:
        parts += K.bow_tubes(b.X(25.12), half, 3.03, 3.66)
    for s in (1, -1):                                                                                  # on the transom, with upright grooves
        y0, y1 = s * 1.10, s * b.Y(5.07)
        parts.append(box("STERN FENDER", "fender", (.10, abs(y1 - y0), .51), (b.X(0) - .05, (y0 + y1) / 2, 1.325), .02))
        parts.append(box("STERN FENDER", "fender", (.62, .09, .51), (b.X(0) + .21, s * (b.on(2, .2)[0] + .045), 1.325), .02))                  # round the corner
        if not light():
            n = int(abs(y1 - y0) / by(.11, .17, 1))
            parts += [box("STERN FENDER", "fender", (.05, abs(y1 - y0) / n * .55, .49), (b.X(0) - .115, y0 + (y1 - y0) * (k + .5) / n, 1.325), .012, seg=by(1, 0, 0)) for k in range(n)]


def decks(b, parts, moves):
    """What lies and stands on the decks."""
    Z1, Z2, Z3 = AFT, FORE, BOW
    X, Y, two = b.X, b.Y, F.both
    # the bow: grating, the yellow step, stairs, rails
    parts += K.grating(H.inset(nose(b, .115), 0) if light() else _upto(nose(b, .115), X(24.53)), Z3 - .034, .045)
    parts.append(box("STEP OVER", "signal", (.50, 2 * Y(1.55), .012), (X(24.83), 0, Z3 + .008), .004))
    parts += K.stairs((X(18.78), 0, Z2), (X(19.64), 0, Z3), 1.24, 4)
    for s in (1, -1):
        e = lambda v, d=.09: s * (b.on(1, v)[0] - d)                                                # noqa: E731
        parts += K.rail([(X(24.86), s * 1.75, Z3), (X(24.86), e(24.86), Z3), (X(23.3), e(23.3), Z3)], 1.09, step=1.0)
        parts += K.rail([(X(23.2), s * Y(2.88), Z3), *[(X(edge(q) + .04), s * Y(q), Z3) for q in (2.6, 2.1, 1.6, 1.15, .74)]], 1.06, step=.95)
        # over the bulwark, and round the deck aft
        lo = [(X(v), s * (b.on(1, v)[0] - .01), b.top(v) + .01) for v in np.linspace(10.0, 17.8, 7)]
        parts += _over(lo, 3.36, by(1.0, 1.15, 2.2))
        parts += K.rail([(X(8.9), e(8.9, .13), Z1), (X(.12), e(.3, .13), Z1), (X(.12), s * 1.25, Z1)], 1.0, step=1.05)
        parts += K.bitts((X(1.35), e(1.35, .42), Z1), 0) + K.bitts((X(7.35), e(7.3, .42), Z1), 0) + K.bitts((X(20.0), e(20.0, .40), Z2), 0, .92)
        parts += K.fairlead((X(6.3), e(6.3, .10), Z1), 0) + K.fairlead((X(2.5), e(2.5, .10), Z1), 0)
        parts += K.hatch((X(21.45), s * Y(3.52), Z2), .83, .80, .30, 0, "hull", "red")
        parts += K.manhole((X(13.5), s * Y(4.0), Z2)) + K.manhole((X(2.55), s * Y(4.0), Z1), turn=70)
        parts += K.hydrant((X(11.6), e(11.6, .30), Z2), -90 * s)
        parts += K.cabinet((X(15.35), s * (b.on(1, 15.35)[0] - .035), Z2 + .47), (0, -s, 0), .62, .62, .20)
        parts += F.both(F.vent((X(12.5), Y(4.62), Z2), .62, .055, 90, "hull")) if s > 0 else []
    parts += two(K.pad((X(21.0), Y(3.1), Z2), 0, .8))
    xs = np.linspace(X(11.0), X(17.0), max(3, int(round((X(17.0) - X(11.0)) / 1.95)) + 1))
    for x in xs:
        for y in (-Y(2.95), 0, Y(2.95)):
            parts += K.pad((x, y, Z2))
    parts += [box("DECK EDGE BAR", "hull", (.012, 2 * Y(4.9), .04), (X(FRONT) + .008, 0, Z2 + .012), .002)] if not light() else []
    parts += K.grating([(X(9.57), -Y(4.1)), (X(10.0), -Y(4.1)), (X(10.0), Y(4.1)), (X(9.57), Y(4.1))], Z2 + .012, .045)
    for s in (1, -1):                                                                                      # up from the side deck
        parts += K.stairs((X(8.88), s * Y(4.56), Z1), (X(9.47), s * Y(4.56), Z2), .62, 2, rails=False)
    # between the sterns: a low grating platform on its frame
    parts += K.grating([(X(.04), -.98), (X(.93), -.98), (X(.93), .98), (X(.04), .98)], Z1 - .035, .045)
    parts += [box("PLATFORM BEAM", "hull", (.10, 2.0, .16), (X(q), 0, Z1 - .115), .012) for q in (.10, .88)]
    parts += [tube("STERN POST", "black", [(X(.10), s * 1.12, Z1), (X(.10), s * 1.12, Z1 + 2.55)], .048, by(14, 10, 5)) for s in (1, -1)]
    # rafts on their racks behind the house
    for s in (1, -1):
        parts += K.raft((X(1.25), s * Y(3.05), Z1), 90, h=.42)
        if b.get("rafts") == "four" and not light():
            parts += K.raft((X(1.25), s * Y(3.05), Z1 + .86), 90, h=.32)
            parts += [tube("RAFT RACK", "black", [(X(1.25) + u * .40, s * Y(3.05) + v * .46, Z1), (X(1.25) + u * .40, s * Y(3.05) + v * .46, Z1 + 1.15)], .024, by(8, 5, 4)) for u in (-1, 1) for v in (-1, 1)]
            parts += [tube("RAFT RACK", "black", [(X(1.25) - .40, s * Y(3.05) + v * .46, Z1 + .88), (X(1.25) + .40, s * Y(3.05) + v * .46, Z1 + .88)], .020, by(8, 5, 4)) for v in (-1, 1)]
    if light():
        return
    parts += K.buoy((X(.12), Y(3.7), Z1 + .60), (-1, 0, 0)) + K.buoy((X(4.4), -b.on(1, 4.4)[0] + .10, Z1 + .60), (0, -1, 0)) + K.buoy((X(20.35), -Y(1.62), Z2 + .72), (-.72, -.70, 0))
    parts += _mob(b, moves)
    # what always lies about
    parts += K.coil((X(20.9), -Y(3.7), Z2), .34, 6, .036, "rope_new", 3) + K.coil((X(3.2), Y(4.55), Z1), .28, 5, .03, "rope", 4) + K.coil((X(12.2), -Y(4.55), Z2), .24, 7, .024, "rubber", 6)
    parts += [q.moved(t=(X(12.9), Y(1.35), Z2)) for q in K.mats()]
    if b.load in ("crane", "clear"):
        y = -Y(3.75)
        for k, (l, m, lid) in enumerate(((1.2, "crate", "crate_blue"), (1.2, "crate_tan", "black"), (1.0, "crate", "crate"))):
            parts += K.crate((X(10.62), y + l / 2, Z2), .95, l, .74, m, lid)
            parts += K.crate((X(10.62), -y - l / 2, Z2), .95, l, .74, ("crate_blue", "crate", "crate")[k], ("crate_blue", "red", "crate")[k]) if k < 2 else []
            y += l + .07
        x, z = X(10.62), Z2 + .775
        parts += K.strap([(x + .49, -Y(3.95), Z2 + .30), (x + .495, -Y(3.75), Z2 + .36), (x + .495, -Y(2.2), Z2 + .40), (x + .495, -.55, Z2 + .36), (x + .49, -.20, Z2 + .10)])
        parts += [tube("BOAT HOOK", "alu", [(x + .1, -Y(3.6), z + .03), (x - .15, -.75, z + .04)], .016, 8), tube("BOAT HOOK", "orange", [(x - .2, -Y(3.4), z + .02), (x + .15, -.9, z + .03)], .014, 8), box("TOOL BOX", "red", (.24, .46, .22), (x - .08, Y(1.45), z + .11), .02), tube("TOOL BOX", "black", [(x - .08, Y(1.45) - .1, z + .22), (x - .08, Y(1.45) - .1, z + .26), (x - .08, Y(1.45) + .1, z + .26), (x - .08, Y(1.45) + .1, z + .22)], .010, 6)]
        parts += [cyl("DRUM", "crate_blue", (x + .1, Y(2.55), z), (x + .1, Y(2.55), z + .34), .13, bevel=.03), cyl("DRUM", "white", (x - .18, Y(2.75), z), (x - .18, Y(2.75), z + .30), .10, bevel=.02)] + K.coil((x, -Y(2.9), z - .01), .24, 4, .030, "rope_new", 11)


def _upto(P, x):
    got = (kit.m3.CrossSection([K.ccw(P)]) ^ kit.m3.CrossSection([E([(x - 30, -20), (x, -20), (x, 20), (x - 30, 20)])])).to_polygons()
    return max(got, key=len)


def _over(low, z, step):
    """A level rail over a bulwark whose edge rises: posts of their own length, a bar that comes down to the bulwark's end."""
    P = E(low)
    t = np.column_stack([P[:, :2], np.full(len(P), z)])
    end = P[-1] + (P[-1] - P[-2]) * .55
    out = [tube("RAIL TOP", "railing", F._soft([P[0], *t, end], .12), .021, by(10, 7, 4))]
    Q, _ = F.along(P, step)
    out += [tube("RAIL POST", "railing", [q, (q[0], q[1], z)], .019, by(10, 7, 4)) for q in Q[1:]]
    return K.boxed(out)


def _mob(b, moves):
    """A small davit to get someone out of the water, aft to starboard."""
    x, y = b.X(3.0), -(b.on(1, 3)[0] - .38)
    n = by(12, 8, 5)
    moves["mob"] = Move((x, y, AFT), (0, 0, 1), title="Rescue davit")
    return [cyl("DAVIT FOOT", "hull", (x, y, AFT), (x, y, AFT + .55), .085, bevel=.01), tube("DAVIT", "signal", F._soft([(x, y, AFT + .3), (x, y, AFT + 2.05), (x + .95, y, AFT + 2.45)], .3), .045, n, "mob"),
            box("DAVIT WINCH", "black", (.20, .16, .20), (x - .11, y, AFT + 1.05), .03, "mob"), tube("DAVIT WIRE", "steel", [(x - .10, y, AFT + 1.1), (x + .02, y, AFT + 2.15), (x + .90, y, AFT + 2.47), (x + .93, y, AFT + 1.75)], .005, 5, "mob"),
            cyl("DAVIT HOOK", "signal", (x + .93, y, AFT + 1.60), (x + .93, y, AFT + 1.76), .035, None, "mob")]


def house(b, sp, parts, moves):
    """The cabin on the main deck."""
    X, Y = b.X, b.Y
    hw = Y(4.17)
    half = [(X(FRONT), hw - .10), (X(FRONT) - .10, hw), (X(3.70), hw), (X(3.70), Y(2.13)), (X(1.90), Y(2.13))]
    c = K.House([Ring(AFT - .02, tuple(K.mirrored(half))), Ring(4.35, tuple(K.mirrored(half)))], .07, .07)
    z = lambda v: v - AFT + .02                                                                      # noqa: E731
    f0 = X(FRONT) - .10
    a = lambda f: f0 - X(f)                                                                         # noqa: E731   (on the port side, from the front corner)
    side = c.wall(0, 1).w
    for i, s in ((1, 1), (7, -1)):
        q = lambda f0_, f1_: (a(f1_), a(f0_)) if s > 0 else (side - a(f0_), side - a(f1_))          # noqa: E731
        u0, u1 = q(7.45, 9.05)
        c.pane(0, i, u0, z(2.98), u1, z(3.86), bolts=True)
        u0, u1 = q(6.09, 6.86)
        c.leaf(0, i, (u0 + u1) / 2, z(2.14), u1 - u0, 1.80, f"door_side_{'p' if s > 0 else 's'}", left=s > 0, title="Side door")
        u0, u1 = q(4.05, 4.92)
        c.bits += K.louvre(c.wall(0, i), u0, z(2.73), u1 - u0, 1.49)
        if not light():
            w = c.wall(0, i)
            for f, h in ((5.55, 3.95), (5.40, 3.95)):
                c.bits += K.pipe([w.space(E([a(f) if s > 0 else side - a(f), z(v)]), .05) for v in (h, AFT + .03)], .024 if f > 5.5 else .016)
            c.bits += K.bead([w.space(E([.02, z(3.98)]), 0), w.space(E([side - .02, z(3.98)]), 0)], .006)
            g = E([a(5.75) if s > 0 else side - a(5.75), z(2.95)])                                    # a grab rail beside the door
            c.bits += [tube("GRAB RAIL", "railing", F._soft([w.space(g, 0), w.space(g, .07), w.space(g + [0, .75], .07), w.space(g + [0, .75], 0)], .03), .014, by(8, 6, 4))]
    front = c.wall(0, 9)
    m = front.w / 2
    for s in (-1, 1):
        lo, hi = .62, m - .42
        n = max(1, int(round((hi - lo) / 1.5)))
        for k in range(n):
            u0, u1 = m + s * (lo + (hi - lo) * k / n + .05), m + s * (lo + (hi - lo) * (k + 1) / n - .05)
            c.pane(0, 9, min(u0, u1), z(3.12), max(u0, u1), z(3.96), bolts=True)
    c.leaf(0, 9, m, z(2.52), .80, 1.66, "door_front", title="Door to the foredeck", window=(.50, .88))
    w4 = c.wall(0, 4).w / 2
    c.leaf(0, 4, w4 - .62, z(1.86), .72, 1.80, "door_aft", title="Door aft", window=(.62, .88))
    c.pane(0, 4, w4 + .10, z(3.05), w4 + .82, z(3.60))
    for i, left in ((2, True), (6, False)):
        w = c.wall(0, i)
        c.leaf(0, i, w.w / 2 + (.18 if left else -.18), z(1.86), .72, 1.75, "door_engine_" + "ps"[not left], left=left, window=None, title="Door to the engine room")
        c.bits += K.louvre(w, w.w / 2 + (-.86 if left else .30), z(3.05), .50, .70)
    c.corner_beads(0, (0, 9))
    dress_house(b, c, z, sp)
    got = c.parts()
    moves.update(c.moves)
    parts += got
    hw_ = hw + .008
    parts += K.moulding([(X(3.70), hw_, 4.35), (X(FRONT) - .10, hw_, 4.35), (X(FRONT) + .008, hw - .10, 4.35), (X(FRONT) + .008, .10 - hw, 4.35), (X(FRONT) - .10, -hw_, 4.35), (X(3.70), -hw_, 4.35)], .024) if not light() else []
    # the edge of the deck above, its gutter, and the name board of the stripe
    P = K.ring_out([(X(5.12), hw), (X(3.70), hw), (X(3.70), Y(2.13)), (X(1.90), Y(2.13)), (X(1.90), -Y(2.13)), (X(3.70), -Y(2.13)), (X(3.70), -hw), (X(5.12), -hw)], .05)
    parts.append(part("HOUSE EDGE", "house", *H.arrays(H.prism(P, 4.33, 4.40)), 30))
    parts.append(part("HOUSE DECK", "deck", *H.arrays(H.prism(H.inset(P, .09), 4.39, 4.412)), 30))
    if light():
        return
    # inside: floor, ceiling, rows of seats, a table
    parts += [box("CABIN FLOOR", "lining", (X(9.4) - X(3.9), 2 * hw - .2, .05), ((X(9.4) + X(3.9)) / 2, 0, 2.05), 0), part("CABIN CEILING", "ceiling", *H.arrays(H.prism(H.inset(c.rings[0].outline, .16), 4.205, 4.235)), 30)]
    for s in (1, -1):
        for x in (8.7, 7.7):
            parts += [q for y in (3.35, 2.65, 1.75) for q in K.chair((X(x), s * Y(y), 2.08), 180 if x > 8 else 0, base=False)]
        parts.append(box("LOCKER", "lining", (.5, 1.6, 1.9), (X(5.4), s * Y(2.6), 3.05), .02))
    parts.append(box("BULKHEAD", "lining", (.05, 2 * hw - .2, 2.1), (X(5.0), 0, 3.15), 0))


def dress_house(b, c, z, sp):
    """Lamps, boxes, hand rails, gutters and signs on the cabin's walls."""
    f, side, aft = c.wall(0, 9), (c.wall(0, 1), c.wall(0, 7)), c.wall(0, 4)
    m, add = f.w / 2, c.bits.extend
    for s in (-1, 1):
        add(K.drip(f, m + s * (m + .10) / 2 - (m - .85) / 2, m + s * (m + .10) / 2 + (m - .85) / 2, z(4.055)))
        add(K.wall_lamp(f, m + s * .72, z(4.20), .085))
        add(K.sign(f, m + s * .52, z(3.35), .16, .16, ("green", "signal")[s > 0], "white" if s < 0 else "black"))
    add(K.drip(f, m - .50, m + .50, z(4.265)))
    add(K.wall_box(f, m + .60, z(2.95), .16, .22, .09, "louvre", "red", z(2.40)))
    for w, s in zip(side, (1, -1)):
        a = lambda v: (b.X(FRONT) - .10 - b.X(v)) if s > 0 else w.w - (b.X(FRONT) - .10 - b.X(v))         # noqa: E731, B023
        add(K.drip(w, *sorted((a(9.12), a(7.38))), z(3.955)) + K.drip(w, *sorted((a(7.05), a(6.03))), z(4.04)))
        add(K.grab(w, *sorted((a(9.35), a(7.25))), z(2.70)) + K.wall_lamp(w, a(5.80), z(4.08), .085) + K.extinguisher(w, a(5.12), z(2.45)))
        add(K.sign(w, a(7.20), z(3.55), .15, .15, "green", "white") + K.sign(w, a(5.45), z(3.30), .16, .16, "signal", "black"))
    m = aft.w / 2
    add(K.drip(aft, m - 1.08, m - .16, z(3.76)) + K.drip(aft, m + .04, m + .88, z(3.68)) + K.wall_lamp(aft, m - .06, z(4.06), .095))
    add(K.wall_box(aft, m + 1.25, z(3.25), .34, .46, .16, "louvre", "signal", z(4.30)) + K.wall_box(aft, m - 1.42, z(3.12), .22, .30, .11, "black", "red", z(4.30)))
    add(K.hose_reel(aft, m + 1.36, z(2.42)) + K.extinguisher(aft, m - 1.62, z(2.05)) + K.sign(aft, m - .10, z(3.30), .14, .20, "white", "red") + K.sign(aft, m + .50, z(2.80), .30, .20, "white", "crate_blue") + K.sign(aft, m - 1.42, z(3.62), .16, .16, "green", "white"))
    for i, s in ((2, 1), (6, -1)):
        w = c.wall(0, i)
        add(K.wall_lamp(w, w.w / 2, z(4.10), .085) + K.sign(w, w.w / 2 + s * .72, z(2.55), .15, .15, "signal", "black"))
    # her name on a board on either side
    if not light():
        for w in side:
            u, v = w.w * .5, z(4.19)
            add(K._onto([box("NAME BOARD", "frame", (.02, 1.75, .26), (.012, 0, 0), .006)], w, u, v))
            add(K.letters(sp["name"], .15, lambda s_, t_, w=w, u=u, v=v: (w.space(E([u + s_, v - .075 + t_]), .0235), w.n), "white", "NAME"))


def wheelhouse(b, parts, moves):
    """The wheelhouse: its band of leaning glass, the roof, what stands inside."""
    X, Y = b.X, b.Y
    m = lambda *q: tuple(K.mirrored([(X(f), Y(y)) for f, y in q]))                                    # noqa: E731
    c = K.House([Ring(4.35, m((9.50, 4.07), (9.40, 4.17), (5.10, 4.17), (5.10, 2.13), (3.06, 2.13))), Ring(5.10, m((9.12, 2.92), (7.91, 3.92), (5.18, 3.92), (5.18, 2.10), (3.06, 2.10))),
                 Ring(6.42, m((9.86, 3.09), (8.44, 4.14), (4.87, 4.14), (4.87, 2.34), (2.62, 2.34)))], .05, .07, bands={1: "frame"})
    c.drop = .16
    lo, hi = .10, 1.27
    kw = dict(rim=.045, r=.10, stand=.018)
    n = max(3, int(round(c.wall(1, 9).w / 1.95)))
    c.panes(1, 9, n, lo, hi, .07, .115, **kw)
    for i in (0, 8):
        c.panes(1, i, 1, lo, hi, .08, **kw)
    n = max(2, int(round(c.wall(1, 1).w / 1.5)))
    for i in (1, 7):
        c.panes(1, i, n, lo + .22, hi, .08, .115, post=.075 if i == 1 else -.075, **kw)
    for i in (2, 3, 5, 6):
        c.panes(1, i, 1, lo + .22, hi, .10, **kw)
    # the way out aft: a door in its own upright casing
    x = X(2.60)
    c.extra.append(S.box((x, X(3.6)), (-.52, .52), (4.36, 6.41)))
    q = K.face((x, .52, 4.36), (0, -1, 0), (0, 0, 1), 1.04, 2.05)
    c.leaf(q, None, .52, .14, .70, 1.76, "door_bridge", title="Wheelhouse door", low=True)
    w = c.wall(1, 4)
    for s in (-1, 1):
        a = w.w / 2 + s * (.62 + (w.w / 2 - .62) / 2)
        d = (w.w / 2 - .62) / 2 - .10
        c.pane(1, 4, a - d, lo + .22, a + d, hi, **kw)
    if not light():                                                                                          # white plate up to the side windows' sill, with a drip edge
        for i in (1, 7, 2, 6, 3, 5):
            w = c.wall(1, i)
            c.bits.append(wall_plate("HOUSE SILL", "house", w, w_strip(w, -.01, .262), -.002, .010))
            c.bits.append(wall_plate("HOUSE SILL", "house", w, w_strip(w, .250, .272), .0, .034))
        w = c.wall(1, 9)
        c.bits.append(wall_plate("HOUSE SILL", "house", w, w_strip(w, -.004, .018), .0, .030))
        g = w.w
        for k, (u, lean) in enumerate(((.62, 1), (.40, -1), (.60, 1))):                                         # wipers: one per front pane
            p0 = .07 + k * (g - .14) / 3
            u0 = p0 + u * g / 3.2
            c.bits += K.wiper(w, (u0, .045), (u0 + lean * .30, .30), (u0 + lean * .62, .92))
        for i, sgn in ((0, 1), (8, -1)):
            v = c.wall(1, i)
            c.bits += K.wiper(v, (v.w * .5, .045), (v.w * .5 + sgn * .15, .28), (v.w * .5 + sgn * .42, .86))
        for i, sgn in ((1, 1), (7, -1)):                                                                         # a rail to hold on to under the side windows
            v = c.wall(0, i)
            L = [v.space(E([t, .62]), d) for t, d in ((.8, 0), (.8, .08), (v.w - .85, .08), (v.w - .85, 0))]
            c.bits += [tube("GRAB RAIL", "railing", F._soft(L, .04), .015, by(8, 6, 4))]
    c.corner_beads(0)
    parts += c.parts()
    moves.update(c.moves)
    # the roof: a slanting fascia, a crowned top, a gutter under its edge
    T = c.rings[2].outline
    if not light():                                                                                    # inside, a floor and a ceiling in the house's own shape
        parts += [part(n, m, *H.arrays(H.prism(H.inset(c.rings[k].outline, .14), z0, z0 + .03)), 30) for n, m, k, z0 in (("BRIDGE FLOOR", "lining", 0, 4.42), ("BRIDGE CEILING", "ceiling", 2, 6.345))]
    roof = K.House([Ring(6.415, tuple(K.ring_out(T, .03))), Ring(6.455, tuple(K.ring_out(T, .20))), Ring(6.655, tuple(K.ring_out(T, .11))), Ring(6.675, tuple(K.ring_out(T, .07)))], .05)
    V, t = H.arrays(roof._solid())
    n = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    z = V[t].mean(1)[:, 2]
    edge = (z > 6.44) & (z < 6.66) & (np.abs(n[:, 2]) < .8)
    parts += [Part("ROOF EDGE", "trim", *kit.auto_smooth(V, t[edge], 24)), Part("ROOF", "house", *kit.auto_smooth(V, t[~edge], 24))]
    crown = K.House([Ring(6.67, tuple(K.ring_out(T, .02))), Ring(6.80, tuple(K.ring_out(T, -.95)))], .3)
    parts.append(part("ROOF", "house", *H.arrays(crown._solid()), 12))
    if light():
        return
    parts.append(tube("ROOF GUTTER", "house", [(*p, 6.672) for p in K.ring_out(T, .085)], .016, 6, closed=True))
    inside(b, parts)


def w_strip(w, z0, z1):
    e = lambda z: (w.flat(w.at(0, z / w.h))[0], w.flat(w.at(1, z / w.h))[0])                          # noqa: E731
    (a, c), (d, g) = e(z0), e(z1)
    return [(a, z0), (c, z0), (g, z1), (d, z1)]


def inside(b, parts):
    X, Y, z = b.X, b.Y, 4.45
    parts += K.console(X(8.98), 0, z, 2.95, .62, 6, .86)
    for s in (1, -1):
        parts.append(box("CONSOLE", "console", (.42, 1.15, .74), (X(8.82), s * Y(2.12), z + .37), .03))
        parts += K.chair((X(7.72), s * .52, z), 0)
    parts += [box("CONSOLE", "console", (.55, .34, .70), (X(7.75), 0, z + .35), .03), box("SCREEN FRAME", "black", (.03, .30, .22), (X(7.98), 0, z + .82), .008), box("CHART TABLE", "lining", (.75, 1.9, .95), (X(6.85), 0, z + .475), .02)]
    n = int(b.get("seats"))
    at = [(f, s * y) for s in (1, -1) for f, ys in ((5.55, (3.35, 2.68, 2.01)), (6.55, (3.35, 2.68, 2.01))) for y in ys][:n]
    for f, y in at:
        parts += K.chair((X(f), Y(y), z), 0, .92, base=False)
    parts.append(box("BULKHEAD", "lining", (.05, 2 * Y(2.0) - 1.3, 1.9), (X(4.9), .0 + Y(1.35), z + .95), 0))
    parts += [box("OVERHEAD PANEL", "console", (.30, 2.9, .22), (X(9.05), 0, 6.20), .03)]


def roof_gear(b, parts, moves, lamps):
    """On the wheelhouse roof and behind it."""
    X, Y, r = b.X, b.Y, 6.80
    # mast
    x = X(5.55)
    high = 1.35 if b.get("mast") == "single" else .8
    parts += K.pylon((x, 0, r - .02), high, .95, .44, .34, .24, -.25)
    top = r + high
    mx = x - .25
    parts += K.shelf((mx + .55, 0, top - .10), 1.0, .42) + K.shelf((mx, 0, top), .52, .34, brace=False)
    pole = 2.05
    parts += [tube("MAST POLE", "house", [(mx, 0, top - .05), (mx, 0, top + pole)], [.055, .038], by(14, 10, 5))]
    for k, (h, w) in enumerate(((.55, 1.55), (1.25, .95))):
        parts += [tube("MAST YARD", "house", [(mx, -w / 2, top + h), (mx, w / 2, top + h)], .021, by(10, 7, 4))]
        parts += [tube("MAST YARD", "house", [(mx, s * w * .36, top + h), (mx, 0, top + h - .26)], .012, by(8, 5, 4)) for s in (1, -1)]
    got, mv = K.radar((mx + .72, 0, top - .09), 1.30, "radar", 25)
    parts += got
    moves.update(mv)
    p = (X(6.75), -Y(1.45), r - .03)
    parts += K.pylon(p, .80, .42, .24, .30, .20, 0) + K.shelf((p[0], p[1], r + .77), .36, .36, brace=False)
    got, mv = K.radar((p[0], p[1], r + .78), 1.05, "radar_2", -40)
    parts += got
    moves.update(mv)
    parts += K.dome((X(7.55), Y(1.55), r - .05), .31, .66) + K.dome((X(8.35), -Y(2.35), r - .09), .19, .40, .08)
    for s in (1, -1):
        w = (X(3.92), s * (Y(4.17) + .06), 4.05)
        parts += K.whip(w, 9.2, (-1.35, s * .15), .021)
        parts += K.whip((X(8.6), s * Y(3.1), r - .10), 1.7, (-.05, 0), .009) if not light() else []
    if not light():
        parts += [box("AERIAL BRACKET", "house", (.10, .16, .02), (X(3.92), s * (Y(4.17) + .05), z), .003) for s in (1, -1) for z in (4.04, 4.24)]
        parts += K.mushroom((mx, .70, top + .57)) + K.mushroom((mx, -.70, top + .57), .06, .10) + K.mushroom((X(6.0), Y(2.2), r - .05), .09, .20) + K.wind_vane((mx, -.45, top + 1.27))
        parts += K.whip((mx, .44, top + 1.27), 1.1, (0, 0), .008) + K.camera((mx + .30, .16, top - .12)) + K.camera((X(9.75), Y(2.3), 6.66), 20) + K.camera((X(2.55), -Y(1.9), 6.66), 180)
        parts += F.horn((X(8.9), -Y(1.15), r - .02)) + K.cooler((X(3.3), Y(1.6), 6.72), 180, .8, .5, .3) + K.cooler((X(4.55), Y(2.95), 4.41), 90) + K.cooler((X(4.55), -Y(2.95), 4.41), -90)
        # cables down the mast and along the roof
        for k in range(by(4, 2, 0)):
            y = -.03 + .02 * k
            parts.append(tube("CABLE", "black", [(mx - .05, y, top + 1.9 - .45 * k), (mx - .055, y, top + .05), (mx - .19, y, top - .02), (x - .42, y, r + .05), (x - .85, y * 3 + .1 * k, r - .02)], .008, 5))
        parts += [box("CABLE TRAY", "steel", (.09, Y(1.5) * 2, .03), (X(4.55), 0, r - .02), .004), box("JUNCTION BOX", "house", (.22, .30, .18), (X(4.75), .42, r + .05), .02), box("JUNCTION BOX", "louvre", (.16, .22, .16), (X(4.75), -.48, r + .04), .015)]
        parts += K.hatch((X(4.0), -Y(1.1), 6.74), .62, .62, .08, 0, "house")
    rr = lambda q, h=.42, st=1.3: K.rail(q, h, (.5,), st, .016)                                       # noqa: E731
    parts += rr([(X(4.3), Y(2.05), 6.72), (X(2.75), Y(2.05), 6.68), (X(2.75), .45, 6.68)]) + rr([(X(4.3), -Y(2.05), 6.72), (X(2.75), -Y(2.05), 6.68), (X(2.75), -.85, 6.68)])
    # the small deck behind the wheelhouse
    e = Y(2.13) - .08
    parts += K.rail([(X(3.68), e, 4.41), (X(1.98), e, 4.41), (X(1.98), -e, 4.41), (X(3.68), -e, 4.41)], .98, step=1.0, low=True)
    for s in (1, -1):
        parts += K.rail([(X(4.95), s * (Y(4.17) - .06), 4.41), (X(3.78), s * (Y(4.17) - .06), 4.41), (X(3.78), s * (Y(2.13) + .12), 4.41)], .98, step=1.0)
    parts += F.ladder((X(2.50), -.98, 4.41), (X(2.50), -.98, 6.95), .42) + F.ladder((X(1.80), -Y(1.75), AFT), (X(1.80), -Y(1.75), 5.35), .42)
    # lamps
    zs = 6.55
    calm = kit.at_level("close" if K.close() else "light")                                        # (a lamp's own ribs and rings only close by)
    with calm:
        lamps += S.lights(parts, (X(8.0), Y(4.14) + .24, zs + .16), (mx + .10, 0, top + .92), (X(2.40), 0, zs + .22), (mx, 0, top + pole + .10), (mx + .06, .12, top + .20))
    for s in (1, -1):
        for k, (f, y, aim) in enumerate(((9.72, 2.75, (1, .15 * s, -.5)), (9.35, 3.35, (1, .7 * s, -.5)), (3.0, 1.75, (-1, .15 * s, -.6)), (4.85, 3.95, (-1, .7 * s, -.6)))):
            lamps.append(K.flood(parts, f"flood.{'ps'[s < 0]}.{k}", (X(f), s * Y(y), r + .06), aim, .24, .17))
    with kit.at_level("close" if K.close() else "light"):
        p, mv = F.search(parts, "search", (X(8.95), 0, r - .07), .16)
    lamps.append(p)
    moves.update(mv)


def deck_load(b, parts, moves):
    X, Y = b.X, b.Y
    for s in b.cranes:
        boom, jib, out = K.Crane.WORK if b.get("at_work") else K.Crane.REST
        c = K.Crane((X(17.55), s * Y(3.42), FORE), 1.0, 62.0 * s if b.get("at_work") else 0.0, boom, jib, out, node="crane" if s > 0 else "crane_s", fold=-s)
        got, mv = c.build()
        parts += got + c.cradle()
        moves.update(mv)
        if not light():
            bar_ = lambda q: tube("CRANE GUARD", "signal", F._soft([(X(16.45) + u, s * Y(w), FORE + h) for u, w, h in q], .08), .038, by(14, 9, 5))       # noqa: E731
            parts += [bar_(((0, 2.55, 0), (0, 2.55, .62), (.80, 2.55, .62), (.80, 2.55, 0))), bar_(((0, 2.55, .62), (0, 3.15, .62), (0, 3.15, 0))), bar_(((.40, 2.55, 0), (.40, 2.55, .62)))]
    if b.load in ("container", "both"):
        parts += K.blocky(F.container((X(13.0), 0, FORE + .05), turn=180, mat="box"), "CONTAINER CASTING", "CONTAINER POST")
        if not light():
            parts += [box("CONTAINER FOOT", "steel", (.18, .18, .05), (X(13.0) + u * 1.40, v * 1.13, FORE + .025), .004) for u in (-1, 1) for v in (-1, 1)]


def below(b, parts, moves):
    """What drives and steers her, under water."""
    X = b.X
    y = b.Y(3.55)
    if b.get("drive") == "jets":
        for s in (1, -1):
            got, mv = F.jet((X(0), s * y, -.30), .30, "jet_" + "sp"[s > 0], .9)
            parts += got
            moves.update(mv)
    else:
        for s, n in ((1, "p"), (-1, "s")):
            with kit.at_level("close" if K.close() else "light"):
                got, mv = F.propeller((X(1.92), s * y, -1.58), .47, 4, "prop_" + n, hand=s)
            parts += got
            moves.update(mv)
            parts += F.shaft((X(2.05), s * y, -1.57), (X(7.0), s * y, -.95), .05, ((.10, ((0, .16, .62), (0, -.16, .62))), (.55, ((0, .14, .20), (0, -.14, .20)))))
            got, mv = F.rudder((X(1.12), s * y, -1.03), 1.12, .72, .11, "rudder_" + n)
            parts += got
            moves.update(mv)
    if light():
        return
    for s in (1, -1):
        for u in np.linspace(-.24, .24, 5):                                                              # the thruster's bars, in the mouths of its tunnel
            for k, d in ((4, -.022), (6, .022)):
                (y0, z0), (y1, z1), h = b.on(k, 21.5 + u), b.on(5, 21.5 + u), math.sqrt(.33 ** 2 - u * u) + .004
                P = [(X(21.5) + u, s * (float(np.interp(-z, (-z0, -z1), (y0, y1))) + d), z) for z in (-.92 - h, -.92 + h)]
                parts.append(tube("THRUSTER BARS", "steel", P, .010, by(6, 4, 3)))
        with kit.at_level("light"):
            got, _mv = F.propeller((0, 0, 0), .30, 4, "body")
        parts += [q.moved(np.array([[0., -1, 0], [1, 0, 0], [0, 0, 1]]), (X(21.5), s * 3.46, -.92)) for q in got]
        parts.append(box("THRUSTER LEG", "steel", (.07, .16, .34), (X(21.5), s * 3.46, -.76), .02, seg=0))
        parts += [box("ANODE", "anode", (.34, .10, .045), (X(f), s * (y + .55), -1.01 + .30), .012) for f in (.35, .85)]
        parts += [part("KEEL", "hull", *H.arrays(H.side_prism([(X(3.4), -1.06), (X(4.6), -1.12), (X(15.5), -1.40), (X(15.5), -1.58), (X(4.4), -1.58), (X(3.9), -1.45)], s * y - .03, s * y + .03)), 25)]


def marks(b, sp, parts, tree):
    """What is painted on her side."""
    if light():
        return
    X = b.X
    for s in (1, -1):
        zone = lambda f, z: F.on_side(tree, X(f), z, s)                                               # noqa: E731
        parts += K.hazard(zone(3.55, .98), 1.30, .84, .16) + K.patch(zone(3.55, .98), [(-.58, -.17), (.58, -.17), (.58, .17), (-.58, .17)], "signal", .008) + K.letters("RESCUE ZONE", .13, zone(3.55, .92), "black", off=.012)
        parts += K.letters(sp["name"], .40, zone(18.6, 2.70), "mark", "NAME")
        parts += F.draught_marks(tree, X(23.6), -1.45, 1.2, s) + F.draught_marks(tree, X(.6), -1.45, .9, s)
        ring = [(.15 * math.cos(a), .15 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]       # the mark over a thruster
        parts += K.patch(zone(21.5, .62), ring, "mark", .003)
        for a in (45, 135):
            u, v = math.cos(math.radians(a)), math.sin(math.radians(a))
            parts += K.patch(zone(21.5, .62), [(.12 * u - .02 * v, .12 * v + .02 * u), (-.12 * u - .02 * v, -.12 * v + .02 * u), (-.12 * u + .02 * v, -.12 * v - .02 * u), (.12 * u + .02 * v, .12 * v - .02 * u)], "hull", .006)
    parts += K.letters(sp["name"], .22, F.on_stern(tree, b.Y(3.6), .66), "mark", "NAME") + K.letters(sp["port"], .15, F.on_stern(tree, b.Y(3.6), .40), "mark", "NAME")


def people(b, parts):
    if not b.get("people"):
        return
    X, Y = b.X, b.Y
    parts += K.person((X(7.74), Y(.52), 4.45), 0, "SITTING", "OFFICE", 1.80, 1, helmet=False)
    parts += K.person((X(23.2), -Y(3.3), BOW), 120, "STANDING", "OFFSHORE", 1.82, 0) if b.get("at_work") else K.person((X(21.9), Y(.55), BOW), 8, "STANDING", "OFFSHORE", 1.82, 0)
    parts += K.person((X(15.6), -Y(1.7), FORE), 70, "WALKING", "OFFSHORE", 1.76, 2)
    parts += K.person((X(12.1), Y(2.2), FORE), -25, "POINTING" if b.get("at_work") else "OPERATOR", "OFFSHORE", 1.84, 1)
    parts += K.person((X(.95), Y(1.7), AFT), 160, "STANDING", "OFFSHORE", 1.75, 3)


def make(sp, level="near"):
    if level == "far":
        with kit.at_level("light"):
            return far(sp)
    b = Boat(sp)
    parts, moves, lamps = [], {}, []
    V, T, tree = hull(b, sp, parts)
    fenders(b, parts)
    decks(b, parts, moves)
    house(b, sp, parts, moves)
    wheelhouse(b, parts, moves)
    roof_gear(b, parts, moves, lamps)
    deck_load(b, parts, moves)
    below(b, parts, moves)
    marks(b, sp, parts, tree)
    people(b, parts)
    X, Y = b.X, b.Y
    if light():                                                                       # from a few hundred metres nobody sees these
        parts = [p for p in parts if not p.name.startswith(FINE)]
    elif not K.close():
        parts = [p for p in parts if not p.name.startswith(SMALL)]
    return Model(K.dressed(parts), (V, T), lamps, moves, logo=[((X(8.2), s * (Y(4.17) + .01), 4.12), (0, s, 0), 1.6, .30) for s in (1, -1)], deck=(X(10.2), X(18.6), -Y(3.0), Y(3.0), FORE))


def INDOORS(sp):
    """[(x, y, z, watt)]: lamps under her ceilings, for a picture at dusk."""
    b = Boat(sp)
    return [(b.X(f), b.Y(y), z, 8.0 * w) for f, y, z, w in ((7.4, 2.0, 4.10, 28), (7.4, -2.0, 4.10, 28), (4.3, 0, 4.05, 14), (6.3, 1.9, 6.22, 16), (6.3, -1.9, 6.22, 16), (3.9, 0, 6.2, 8))]


def far(sp):
    """A few hundred triangles for a boat on the horizon: the same places and sizes."""
    b = Boat(sp)
    X, Y = b.X, b.Y
    two = [list(dict.fromkeys(tuple(q) for q in (L[0], L[len(L) // 2], L[-1]))) for L in (b.lines[k] for k in (0, 1, 3, 5, 7, -1))]
    M = K.shell(two, 3)
    V, T = H.arrays(M)
    M = M - S.box((-99, X(FRONT)), (-20, 20), (AFT, 9)) - S.box((X(FRONT) - .01, X(21.5)), (-20, 20), (FORE, 9))
    parts = S.hull_parts(M, .9, 24)
    for s in (1, -1):
        parts.append(box("BULWARK", "hull", (X(21.5) - X(9.5), .05, .8), ((X(21.5) + X(9.5)) / 2, s * Y(4.75), FORE + .4), 0))
    parts += [box("HOUSE", "house", (X(9.50) - X(3.7), 2 * Y(4.17), 2.8), ((X(9.50) + X(3.7)) / 2, 0, 2.95), 0), box("HOUSE", "house", (X(9.3) - X(5), 2 * Y(3.9), .85), ((X(9.3) + X(5)) / 2, 0, 4.75), 0),
              box("GLASS BAND", "frame", (X(9.45) - X(3), 2 * Y(3.9), 1.25), ((X(9.45) + X(3)) / 2, 0, 5.78), 0), box("ROOF", "funnel", (X(10.0) - X(2.5), 2 * Y(4.3), .28), ((X(10.0) + X(2.5)) / 2, 0, 6.55), 0),
              box("BOW FENDER", "rubber", (.62, 2 * Y(4.3), .63), (X(25.45), 0, 3.34), 0), box("MAST", "house", (.3, .2, 3.4), (X(5.3), 0, 8.4), 0)]
    parts += [box("CRANE", "crane", (.4, .35, 2.6), (X(18.0), s * Y(3.42), FORE + 1.3), 0) for s in b.cranes]
    return Model(parts, (V, T), [], {}, deck=(X(10.2), X(18.6), -Y(3.0), Y(3.0), FORE))


def size(sp):
    b = Boat(sp)
    return Size(b.X(0) - .16, b.X(25.97), b.B + .22, 12.0, 2.15)


def floats(sp):
    b = Boat(sp)
    k = (b.L / LENGTH) ** 1.08                                                     # (measured with ``hull_read`` at 20 to 28 m: a wider boat has a wider tunnel, no more hull)
    return replace(BY_KEY["CTV"], length=b.L + .9, beam=b.B + .2, depth=5.05, lwl=b.L - .1, bwl=b.B - .5, demi=2.12, draught=1.30, weight=73.5 * k)


DESIGN = Design("ctv_long_foredeck_2", "Long foredeck, house aft", "ctv", size, make, floats, weight=3, scheme="BLUE",
                about="Technicians and gear on a long foredeck, a raised platform at the bow to step over from, the wheelhouse on top of the cabin aft.")
