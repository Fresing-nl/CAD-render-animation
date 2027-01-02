"""The crew boat on two torpedoes, 22 to 28 m (task 0892c): what carries her lies deep under the waves, thin struts go up through the water, so she hardly
moves in a sea. Her hull with what is fixed to it, her cabin with the wheelhouse on top, and what drives her.

Sizes are written as on a drawing: ``f`` = metres from the stern, y to port, z over the water, for a boat of 25.0 x 10.6 m. ``Boat`` lays them out for
another length and beam: the ends keep their size, the middle grows.
"""
import math

import manifold3d as m3
import numpy as np
from .. import boat_kit as K, fit as F, hull as H, shared as S
from ..boat_kit import box, by, cyl, light
from ..cabin import Ring, ccw, plate as wall_plate
from ..model import Model, Move
from ..ship_form import Area, Form, Water
from ..ship_forms import weigh
from ..ship_frame import Drive, House, Hull, Number, form
from ...vehicles import kit
from ...vehicles.kit import Part, part, revolve, rounded, tube
from .boat_axe_twin import Upright, crew, pick, port_light, rail, skin_normals, strip_on

E = np.array
LENGTH, BEAM = 25.0, 10.6
DECK, BOTTOM = 2.90, 2.70                                   # the deck over the water, how deep her torpedoes reach
MID = 4.10                                                 # from her middle to the middle of a strut
THICK, AXIS = .95, -1.75                                   # half a torpedo's thickness, where its middle lies
GAP = 2.72                                                 # half the open water between the bows, and between the sterns
BRIDGE = (1.35, 22.95)                                     # where the deck between the hulls begins and ends
HOUSE = (4.6, 16.9, 3.45)                                  # the cabin's after end, its front, half its breadth
NOSE = 25.85                                               # how far the platform to step over from reaches
GROWS = .60                                                # the cabin's share of what she is longer
ROOF = 5.28                                                # the deck on the cabin

# the body over the water, one half of a section all the way round: (f, y, z)
LINES = (
    ((0, 0, DECK), (24.7, 0, DECK)),
    ((0, 4.72, DECK), (.18, 5.02, DECK), (.6, 5.17, DECK), (1.4, 5.20, DECK), (10, 5.20, DECK), (20.6, 5.20, DECK), (22.3, 5.10, DECK), (23.5, 4.80, DECK), (24.3, 4.46, DECK), (24.7, 4.22, DECK)),
    ((0, 4.72, 1.52), (.18, 5.02, 1.50), (.6, 5.17, 1.45), (1.4, 5.20, 1.40), (10, 5.20, 1.34), (19.5, 5.20, 1.36), (21.4, 5.04, 1.50), (22.8, 4.72, 1.80), (23.7, 4.44, 2.10), (24.3, 4.20, 2.36)),
    ((0, 4.40, 1.10), (.7, 4.52, .80), (2.0, 4.56, .64), (10, 4.55, .60), (19, 4.50, .60), (21.3, 4.34, .64), (22.6, 4.19, .74), (23.4, 4.115, .94), (23.9, 4.104, 1.26)),
    ((0, 3.80, 1.10), (.7, 3.68, .80), (2.0, 3.64, .64), (10, 3.65, .60), (19, 3.70, .60), (21.3, 3.86, .64), (22.6, 4.01, .74), (23.4, 4.085, .94), (23.9, 4.096, 1.26)),
    ((0, 3.10, 1.46), (1.4, 3.02, 1.30), (10, 3.00, 1.26), (19.5, 3.04, 1.28), (21.4, 3.20, 1.42), (22.8, 3.50, 1.74), (23.7, 3.78, 2.06), (24.3, 3.98, 2.32)),
    ((0, 2.60, 1.62), (1.4, 2.52, 1.52), (10, 2.50, 1.50), (19.5, 2.54, 1.52), (21.4, 2.68, 1.66), (22.8, 2.98, 1.98), (23.7, 3.32, 2.26), (24.5, 3.62, 2.50)),
    ((0, 0, 1.62), (1.4, 0, 1.54), (10, 0, 1.52), (19.5, 0, 1.54), (21.4, 0, 1.66), (22.8, 0, 1.94), (23.7, 0, 2.20), (24.5, 0, 2.50)),
)
#: a strut from above: (f, half its thickness); a torpedo from the side: (f, half its thickness)
STRUT = ((2.55, .02), (2.9, .10), (4.0, .22), (6.0, .34), (9.0, .40), (16.0, .40), (18.6, .35), (20.6, .255), (22.0, .16), (23.0, .075), (23.6, .012))
TORPEDO = ((1.62, .17), (2.2, .34), (3.2, .60), (4.6, .82), (6.4, .93), (8.0, THICK), (17.5, THICK), (20.0, .92), (21.8, .80), (23.0, .60), (23.75, .36), (24.05, .18), (24.15, 0))


class Boat:
    """Her numbers on another length and beam. ``own`` = the module's choices (``get``)."""
    def __init__(self, L=LENGTH, B=BEAM, own=None):
        self.L, self.B = float(L), float(B)
        self.more, self.wide = self.L - LENGTH, (self.B - BEAM) / 2
        self.house = GROWS * self.more
        self.get = (own or {}).get
        self.lines = [[self.p(*q) for q in self._more(line)] for line in LINES]

    @staticmethod
    def _more(line):
        if len(line) == 2:
            return line
        P = E(line, float)
        f = np.unique(np.r_[P[:, 0], 6.0, 14.0, 17.0, 20.5])
        return list(zip(f, H.curve(P[:, 0], P[:, 1], f), H.curve(P[:, 0], P[:, 2], f)))

    def X(self, f):
        f = np.asarray(f, float)
        g = f + self.house * np.clip((f - 6) / 8, 0, 1) + (self.more - self.house) * np.clip((f - 17) / 3.5, 0, 1)
        return g - self.L / 2 if g.ndim else float(g) - self.L / 2

    def F(self, x):
        f = np.linspace(-1, LENGTH + 1, 109)
        return float(np.interp(x, self.X(f), f))

    def Y(self, y):
        y = np.asarray(y, float)
        g = y + np.sign(y) * self.wide * np.clip(np.abs(y) / 2.2, 0, 1)
        return g if g.ndim else float(g)

    def p(self, f, y, z):
        return (self.X(f), self.Y(y), z)

    def on(self, k, f):
        P = E(LINES[k], float)
        f = min(max(f, P[0, 0]), P[-1, 0])
        return self.Y(float(H.curve(P[:, 0], P[:, 1], [f])[0])), float(H.curve(P[:, 0], P[:, 2], [f])[0])

    def side(self, f, z):
        q = E([self.on(k, f) for k in (3, 2, 1)])
        return float(np.interp(z, q[:, 1], q[:, 0]))

    def edge(self, f):
        return self.on(1, f)[0]


def strut(b):
    P = E(STRUT)
    f = np.unique(np.r_[P[:, 0], np.linspace(P[0, 0], P[-1, 0], by(40, 20, 6))])
    h = np.maximum(H.curve(P[:, 0], P[:, 1], f), .012)
    y = b.Y(MID)
    M = H.prism(ccw([*zip(b.X(f), y + h), *zip(b.X(f)[::-1], y - h[::-1])]), AXIS + .2, 1.26)
    M = M.refine_to_length(by(.7, 1.4, 6))
    x0, x1 = b.X(17.0), b.X(23.6)                                                                       # her leading edge: a knife that leans forward up to the stem and down to the torpedo's nose
    lean = lambda z: np.interp(z, (AXIS, -.75, .1, 1.26), (.10, -.22, -.10, .29))                       # noqa: E731
    return M.warp_batch(lambda P: np.column_stack([P[:, 0] + lean(P[:, 2]) * np.clip((P[:, 0] - x0) / (x1 - x0), 0, 1) ** 2, P[:, 1:]]))


def torpedo(b):
    P = E(TORPEDO)
    f = np.unique(np.r_[P[:, 0], np.linspace(1.62, 6, by(16, 8, 3)), np.linspace(20, 24.1, by(20, 9, 3)), 6.0, 14.0, 17.0, 20.5])
    r = np.maximum(H.curve(P[:, 0], P[:, 1], f), 0)
    r[-1] = 0
    return K.solid(*_closed(revolve("T", "hull", [(0, b.X(f[0])), *zip(r, b.X(f))], by(40, 24, 8), "x"))).translate([0, b.Y(MID), AXIS])


def _closed(p):
    """A turned part as points and triangles that hang together."""
    Q = np.round(np.asarray(p.V, float), 6)
    U, k = np.unique(Q, axis=0, return_inverse=True)
    T = k.reshape(-1)[np.asarray(p.T)]
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    v = np.einsum("ij,ij->i", U[T[:, 0]], np.cross(U[T[:, 1]], U[T[:, 2]])).sum()
    return U, T if v > 0 else T[:, ::-1]


def body(b):
    M = K.shell(b.lines, by(64, 32, 10))
    g, big = b.Y(GAP), 30
    M = M - S.box((-99, b.X(BRIDGE[0])), (-g, g), (-9, 9)) - S.box((b.X(BRIDGE[1]), 99), (-g, g), (-9, 9))
    for A in (strut(b), torpedo(b)):
        M = M + A + A.mirror((0, 1, 0))
    return M ^ S.box((-99, 99), (-big, big), (-9, DECK))


def hull(b, parts):
    M = body(b)
    V, T = H.arrays(M)
    parts += skin_normals(S.hull_parts(M, DECK, 26), b.lines, ((1, 2), (2, 3), (4, 5), (5, 6)))
    tree = F.tree_of(V, T)
    f = np.r_[np.linspace(.03, 1.4, by(10, 6, 3)), np.linspace(3, 20, by(10, 6, 3)), np.linspace(20.6, 24.3, by(12, 7, 3))]
    for s in (1, -1):                                                                                 # a round edge where the deck ends, all along her side
        parts.append(tube("DECK EDGE", "hull", [(b.X(v), s * (b.edge(v) - .012), DECK - .005) for v in f], .036, by(8, 5, 3)))
    return V, T, tree


def platform(b, parts):
    """Where the crew step over: a deck between the bows with a thick rubber nose, tubes under it, grit, bars to hold on to."""
    X, z = b.X, DECK
    a, c, w = X(BRIDGE[1]) - .05, X(NOSE), min(b.Y(GAP) - .28, 2.42)
    P = [(a, -w), (c - .55, -w), (c, -w + .55), (c, w - .55), (c - .55, w), (a, w)]
    parts.append(part("BOW PLATFORM", "hull", *H.arrays(H.prism(P, z - .20, z - .004)), 30))
    parts.append(part("BOW PLATFORM DECK", "deck", *H.arrays(H.prism(H.inset(P, .03), z - .01, z + .004)), 30))
    kind = b.get("fender")
    nose = [(c - .55, w + .02), (c + .02, w - .53), (c + .02, -w + .53), (c - .55, -w - .02)]
    if kind == "blocks":
        parts += K.bow_blocks(c, w - .55, z - .60, z - .02, .46, .0, 5)
        parts.append(box("BOW FENDER BACK", "hull", (.10, 2 * w - 1.1, .56), (c - .05, 0, z - .32), .01))
        for s in (1, -1):
            parts += K.strip([(c - .55, s * w, z - .16), (c - .01, s * (w - .54), z - .16)], .14, .30, 9, out=(.7, .7 * s, 0), flats=None)
    else:
        for r, dz in ((.17, -.17), (.13, -.47)):
            parts.append(tube("BOW FENDER", "rubber", F._soft([(a + .06, w + .02, z + dz), *[(x + .05, y, z + dz) for x, y in nose], (a + .06, -w - .02, z + dz)], .34), r, by(18, 11, 6)))
        parts.append(box("BOW FENDER BACK", "hull", (.06, 2 * w - 1.1, .46), (c - .03, 0, z - .34), .01))
        parts += [box("BOW FENDER BACK", "hull", (c - .55 - a, .06, .46), ((c - .55 + a) / 2, s * (w - .04), z - .34), .01) for s in (1, -1)]
    for y in (-w + .5, 0, w - .5) if light() else (-w + .35, -w / 3, w / 3, w - .35):                          # what carries it
        parts += [tube("PLATFORM STAY", "hull", [(X(BRIDGE[1]) - .02, y, 2.08), (c - .45, y, z - .20)], .055, by(12, 7, 4)), tube("PLATFORM STAY", "hull", [(X(BRIDGE[1]) + .55, y, 2.28), (X(BRIDGE[1]) + .60, y, z - .20)], .035, by(9, 6, 4))]
    gap = .62
    parts.append(box("STEP OVER", "signal", (.40, 2 * gap + .5, .012), (c - .26, 0, z + .010), .004))
    if not light():
        parts += [box("STEP OVER GRIT", "grit", (.055, 2 * gap + .3, .004), (c - .26 + x, 0, z + .018), .001, seg=0) for x in (-.13, -.045, .045, .13)]
    y1 = b.edge(23.4) - .16
    for s in (1, -1):
        parts += [tube("STEP RAIL", "signal", F._soft([(c - .16, s * gap, z), (c - .16, s * gap, z + 1.40), (c - .98, s * gap, z + 1.40), (c - .98, s * gap, z)], .20), .027, by(12, 8, 5)),
                  tube("STEP RAIL", "signal", [(c - .16, s * gap, z + .72), (c - .98, s * gap, z + .72)], .020, by(8, 5, 4))]
        parts += rail([(c - .10, s * (gap + .16), z), (c - .10, s * (w - .52), z), (c - .60, s * (w - .06), z), (X(BRIDGE[1]) + .16, s * (w - .06), z)], 1.05, step=1.0)
        # round the bow of each hull and aft along her side
        parts += rail([(X(BRIDGE[1]) + .10, s * (b.Y(GAP) + .10), z), (X(24.0), s * b.Y(3.68), z), (X(24.42), s * b.Y(4.02), z), (X(23.4), s * y1, z), (X(22.2), s * (b.edge(22.2) - .10), z), (X(20.5), s * (b.edge(20.5) - .08), z), (X(17.6), s * (b.edge(17) - .08), z)], 1.05, step=1.25)
    return w


def decks(b, parts, moves):
    X, Y, z = b.X, b.Y, DECK
    e = lambda v, d=.08: b.edge(v) - d                                                               # noqa: E731
    platform(b, parts)
    for s in (1, -1):
        parts += rail([(X(16.6), s * e(16), z), (X(9.4), s * e(10), z)], 1.05, step=1.35) + rail([(X(8.4), s * e(8), z), (X(1.3), s * e(1.3), z), (X(.45), s * e(.6, .10), z), (X(.14), s * Y(4.55), z), (X(.14), s * (Y(GAP) + .10), z), (X(BRIDGE[0]) + .10, s * (Y(GAP) + .10), z), (X(BRIDGE[0]) + .10, s * .40, z)], 1.05, step=1.25)
        parts += [tube("GATE CHAIN", "signal", [(X(8.45) + (X(9.35) - X(8.45)) * t, s * e(9), z + h - .16 * math.sin(math.pi * t)) for t in np.linspace(0, 1, by(9, 6, 3))], .011, by(6, 4, 3)) for h in (.98, .58)]
        parts += K.bitts((X(.85), s * Y(3.95), z), 0) + K.bitts((X(23.1), s * Y(4.0), z), 62 * s, .95) + K.bitts((X(12.4), s * (e(12) - .34), z), 0, .85)
        parts += K.manhole((X(20.6), s * Y(3.85), z), mat="deck") + K.manhole((X(2.6), s * Y(3.9), z), mat="deck", turn=60) + K.hatch((X(21.9), s * Y(3.65), z), .74, .66, .14, 0, "deck", "deck")
        parts += K.fairlead((X(1.9), s * (e(1.9, .04)), z), 0) + K.fairlead((X(22.0), s * e(22, .04), z), 0)
        # the rubbing bar under the deck's edge, upright ones where she lies alongside, thick pads on the bows
        f = np.r_[np.linspace(.35, 1.4, by(5, 3, 2)), np.linspace(4, 20.6, by(12, 7, 4)), np.linspace(21.2, 23.6, by(6, 4, 2))]
        parts += K.strip([(X(v), s * b.edge(v), 2.60) for v in f], .11, .17, out=(0, s, 0))
        n = max(3, int(round((X(16.8) - X(5.2)) / 2.6)))
        for x in np.linspace(X(5.2), X(16.8), n + 1):
            v = b.F(x)
            parts += K.strip([(x, s * b.side(v, q), q) for q in (2.50, 2.0, 1.46)], .10, .15, 9, out=(0, s, 0), flats=None)
        parts += K.strip([(X(v), s * b.side(v, 2.55), 2.55) for v in (21.8, 22.7, 23.5, 24.15)], .20, .50, 9, out=(.3, s, 0), flats=None)
        parts += ladder(b, 3.7, s)
        if not light():
            parts += K.hydrant((X(17.7), s * (Y(HOUSE[2]) + .1), z), -90 * s) + K.buoy((X(19.6), s * (e(19.6, .14)), z + .62), (0, s, 0)) + K.buoy((X(1.9), s * e(1.9, .14), z + .62), (0, s, 0))
    xs = np.linspace(X(18.1), X(21.9), 3)
    for x in xs:
        for y in (-2.4, -.85, .85, 2.4):
            parts += K.pad((x, Y(y), z), 0, .9)
    y = -(e(2.9) - .34)                                                                                 # a davit to get someone out of the water
    moves["mob"] = Move((X(2.75), y, z), (0, 0, 1), title="Rescue davit")
    x = X(2.75)
    parts += [cyl("DAVIT FOOT", "house", (x, y, z), (x, y, z + .55), .085, bevel=.01), tube("DAVIT", "house", F._soft([(x, y, z + .3), (x, y, z + 1.95), (x - .85, y, z + 2.35)], .3), .045, by(12, 8, 5), "mob"),
              box("DAVIT WINCH", "black", (.20, .16, .20), (x + .11, y, z + 1.05), .03, "mob"), tube("DAVIT WIRE", "steel", [(x + .10, y, z + 1.1), (x - .02, y, z + 2.05), (x - .80, y, z + 2.37), (x - .83, y, z + 1.75)], .005, 5, "mob"),
              cyl("DAVIT HOOK", "signal", (x - .83, y, z + 1.60), (x - .83, y, z + 1.76), .035, None, "mob")]
    if light():
        return
    a, c, w = X(17.75), X(22.35), Y(2.75)
    for p, q in (((a, -w), (c, -w)), ((c, -w), (c, w)), ((c, w), (a, w))):
        L = E([abs(q[0] - p[0]) + .08, abs(q[1] - p[1]) + .08])
        parts.append(box("DECK LINE", "signal", (L[0], L[1], .004), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + .003), .001, seg=0))
    parts += K.coil((X(1.9), Y(2.2), z), .30, 6, .034, "rope", 3) + K.coil((X(22.6), Y(1.9), z), .26, 5, .03, "rope_new", 8) + K.coil((X(17.5), -Y(2.9), z), .25, 7, .024, "rubber", 6)
    parts += K.hatch((X(3.3), Y(1.9), z), .95, .85, .16, 0, "deck", "deck")


def ladder(b, f, s):
    """Where someone is got out of the water: a ladder that hangs from her deck's edge."""
    if light():
        return []
    x, y = b.X(f), s * (b.side(f, 2) + .16)
    out = [tube("RESCUE LADDER", "signal", [(x + u, y, .12), (x + u, y, DECK + .02), (x + u, y - s * .16, DECK + .02)], .019, by(8, 5, 4)) for u in (-.21, .21)]
    out += [tube("RESCUE LADDER", "signal", [(x - .21, y, z), (x + .21, y, z)], .014, by(6, 4, 3)) for z in np.arange(.22, DECK - .1, .29)]
    return K.boxed(out)


def fin(b, f, s, chord, span, tip):
    """A fin on the inner side of a torpedo: it keeps her level at speed."""
    t = np.linspace(0, 1, by(12, 7, 4))
    y0, y1 = b.Y(MID) - .55, b.Y(MID) - .55 - span
    P = []
    for y, c, h in ((y0, chord, .16), (y1, tip, .07)):
        x = b.X(f) + chord * .35 - c * (t + .0) * 1.0 - (.18 if c == tip else 0)
        q = h * (np.sqrt(np.maximum(t, 0)) * (1 - t) * 1.35 + .012)
        P += [(u, s * y, AXIS + w * v) for w in (-1, 1) for u, v in zip(x, q)]
    return part("FIN", "hull", *H.arrays(m3.Manifold.hull_points(P)), 30)


def under(b, parts):
    X = b.X
    for s in (1, -1):
        parts += [fin(b, 19.6, s, 1.05, 1.15, .70), fin(b, 5.2, s, 1.55, 1.75, 1.0)]
        if light():
            continue
        y = s * b.Y(MID)
        parts += [box("ANODE", "anode", (.34, .10, .045), (X(f), y + s * d, AXIS - THICK * .985 + .06), .012) for f, d in ((8.5, .24), (12.6, .24), (16.6, .24))]
        for f in (18.2,):                                                                               # a tunnel thruster's opening in the strut
            parts += [F.cyl("THRUSTER TUNNEL", "dark", (X(f), y - .39, -.42), (X(f), y + .39, -.42), .20, by(24, 14, 8))]


def marks(b, name, port, parts, tree):
    if light():
        return
    X = b.X
    for s in (1, -1):
        zone = lambda f, z: F.on_side(tree, X(f), z, s)                                               # noqa: E731, B023
        parts += K.letters(name, .42, zone(19.2, 1.90), "mark", "NAME", bold=.22, off=.012, cell=.12) + [q for u in (-.60, .60) for q in K.hazard(zone(b.F(X(3.7) + u), 2.0), .58, .96, .16)]
        parts += F.draught_marks(tree, X(21.7), -2.55, .4, s) + F.draught_marks(tree, X(4.4), -2.55, .4, s)
        for f in (7.6, 12.0):
            parts += port_light(zone(f, 2.02), .52, .24)
    parts += K.letters(name, .24, F.on_stern(tree, 0, 2.42), "mark", "NAME", bold=.22, off=.012, cell=.12) + K.letters(port, .15, F.on_stern(tree, 0, 2.10), "mark", "NAME", bold=.22, off=.012, cell=.12)


CREW = ((((24.5, .10, DECK, 0), (22.9, 1.7, DECK, 0)), "STANDING", 1.82, 0), (((20.6, -1.7, DECK, 40), (17.9, -2.2, DECK, 20)), "STANDING", 1.76, 2), (((2.6, .8, DECK, 170), (12.2, 4.3, DECK, 90)), "STANDING", 1.75, 3))
LIFT = ((((23.9, 1.6, DECK, 200),), "POINTING", 1.82, 0), (((18.0, 3.3, DECK, -20), (18.0, -3.3, DECK, 20)), "OPERATOR", 1.84, 1), (((2.6, .8, DECK, 170),), "STANDING", 1.75, 3))


# --------------------------------------------------------------------------------------------- the hull as the frame asks for it
class Struts(Form):
    """Her lines as ``Boat`` lays them out."""
    family = "two"

    def __init__(self, length, beam, depth, draught):
        self.length, self.beam, self.depth, self.draught = length, beam, depth, draught
        self.b, self.up = Boat(length, beam), Upright(depth, draught, DECK, DECK, BOTTOM)
        self.stern, self.bow, self.y0 = self.b.X(0), self.b.X(24.7), self.b.Y(MID)
        self._w = {}

    def areas(self) -> tuple:
        X = self.b.X
        return (Area("main", X(HOUSE[1] + .45), X(22.6), self.up(DECK), self.edge(X(18))), Area("aft", X(1.7), X(HOUSE[0] - .15), self.up(DECK), self.edge(X(3)) - .4))

    def deck(self, x) -> float:
        return self.up(DECK)

    def edge(self, x) -> float:
        return self.b.edge(self.b.F(x)) - .16

    def side(self, x, z) -> float:
        f = self.b.F(x)
        q = E([self.b.on(k, f) for k in (3, 2, 1)])
        if z < self.up(q[0, 1]):
            return self.y0 + float(np.interp(f, *E(STRUT).T))
        return float(np.interp(z, self.up(q[:, 1]), q[:, 0]))

    def under(self, x, y) -> float:
        f, d = self.b.F(x), abs(abs(y) - self.y0)
        r = float(np.interp(f, *E(TORPEDO).T, left=0, right=0))
        if d < r:
            return self.up(AXIS) - math.sqrt(r * r - d * d)
        q = E([self.b.on(k, f) for k in (2, 3, 4, 5, 6, 7)])
        return float(self.up(float(np.interp(-abs(y), -q[:, 0], q[:, 1]))))

    def spots(self, what, n) -> tuple:
        if what == "prop":
            return tuple((self.b.X(1.42), s * self.y0, self.up(AXIS), .66 * min(1, self.draught / BOTTOM), self.up(self.b.on(3, .85)[1])) for s in ((1, -1) if n != 1 else (1,)))
        return super().spots(what, n)

    def solid(self, fine):
        with kit.at_level("near" if fine[1] >= 60 else "light"):
            return self.up.solid(body(self.b))

    def skin(self, M, angle=28.0) -> list:
        return S.hull_parts(M, self.up(DECK), 26)

    def water(self, draught=None) -> Water:
        T = round(self.draught if draught is None else draught, 4)
        if T not in self._w:
            with kit.at_level("near"):
                self._w[T] = weigh(self.up.solid(body(self.b)), T, T - self.draught, self.y0)
        return self._w[T]

    def body(self) -> float:
        return .20 * self.length * self.beam * (self.depth / 5.6) ** .5


def _hull(v):
    f = form(v)
    b = Boat(v.length, v.beam, v._got)
    parts, moves = [], {}
    V, T, tree = hull(b, parts)
    decks(b, parts, moves)
    under(b, parts)
    marks(b, v.name, v.port, parts, tree)
    if v.people != "none":
        crew(CREW if v.people == "crew" else LIFT, v.busy, f.up, b.X, b.Y, parts)
    M = K.dressed(K.seen(f.up.parts(parts)))
    return Model(M, (np.column_stack([V[:, :2], f.up(V[:, 2])]), T), [], f.up.moves(moves))


def _hull_far(v):
    f = form(v)
    b, u = f.b, f.up
    w = min(b.Y(GAP) - .28, 2.42)
    return [box("BOW PLATFORM", "rubber", (b.X(26.0) - b.X(22.9), 2 * w, .3), ((b.X(26.0) + b.X(22.9)) / 2, 0, u(DECK) - .15), 0)]


def _extent(v):
    f = form(v)
    return f.stern - .14, f.b.X(NOSE) + .50, f.beam / 2 + .10, f.up(DECK + 2.5), f.draught + .08


# --------------------------------------------------------------------------------------------- the house
class Cabin(Boat):
    """The house's own zero: the middle of its foot. ``W`` = the wheelhouse, which keeps its length and stands at the front."""
    def __init__(self, wide, long, own=None):
        super().__init__(LENGTH, BEAM + wide - 2 * HOUSE[2], own)
        self.long = long
        self.house = long - (HOUSE[1] - HOUSE[0])
        self.half = long / 2

    def X(self, f):
        f = np.asarray(f, float)
        g = f - HOUSE[0] + getattr(self, "house", 0) * np.clip((f - 6) / 8, 0, 1) - getattr(self, "half", 0)
        return g if g.ndim else float(g)

    def W(self, f):
        return f - HOUSE[0] + self.house - self.half


def _stairs(hw):
    """How far from her middle the stairs to the cabin's roof stand: at the corner, beside the after window."""
    return hw - .74


def cabin(b, name, parts, moves):
    """The cabin on the main deck: white walls with a row of windows, a front that leans back, doors aft, to the sides and to the foredeck."""
    X, Y = b.X, b.Y
    hw, z0 = Y(HOUSE[2]), DECK - .02
    ring = lambda a, c, d: tuple(K.mirrored([(X(HOUSE[1]) - a, hw - d), (X(HOUSE[1]) - a - c, hw), (X(HOUSE[0]) + .35, hw), (X(HOUSE[0]), hw - .35)]))      # noqa: E731
    c = K.House([Ring(z0, ring(0, .55, .55)), Ring(ROOF, ring(.42, .55, .55))], .06, .07)
    z = lambda v: v - z0                                                                             # noqa: E731

    def at(i, x):                                                                                    # metres along a wall of a place on her
        w = c.wall(0, i)
        return float(np.clip((x - w.o[0]) / w.u[0], 0, w.w))
    n0 = max(3, int(round((X(13.9) - X(7.9)) / 1.45)))
    for i, s in ((1, 1), (5, -1)):
        w = c.wall(0, i)
        door = X(15.25)
        for x in np.linspace(X(8.2), X(13.4), n0):
            c.pane(0, i, at(i, x) - .48, z(3.98), at(i, x) + .48, z(4.72), r=.10, bolts=K.close())
        c.leaf(0, i, at(i, door), .17, .74, 1.86, f"door_side_{'p' if s > 0 else 's'}", left=s > 0, title="Side door", window=(.46, .80))
        if light():
            continue
        c.bits += K.drip(w, at(i, door) - .46, at(i, door) + .46, z(5.03)) + K.wall_lamp(w, at(i, X(14.45)), z(5.0), .08) + K.wall_lamp(w, at(i, X(7.3)), z(5.0), .08)
        c.bits += K.louvre(w, at(i, X(6.2)) - .45, z(3.95), .9, .75) + K.extinguisher(w, at(i, X(7.25)), z(3.5)) + K.sign(w, at(i, X(14.4)), z(4.45), .16, .16, "green", "white")
        c.bits += K.grab(w, *sorted((at(i, X(8.0)), at(i, X(13.9)))), z(3.78)) + K.cabinet(tuple(w.space(E([at(i, X(5.6)), z(3.95)]), 0)), w.n, .5, .6, .16)
        g = [w.space(E([at(i, X(q)), z(3.32)]), 0) for q in (5.2, 14.5)]
        c.bits += K.bead(g, .010)
    # the front: a door in the middle, a window at each side of it
    w = c.wall(0, 7)
    m = w.w / 2
    c.leaf(0, 7, m, .18, .76, 1.84, "door_fore", title="Door to the foredeck", window=(.46, .84))
    d = m - .60
    k = max(1, int(round(d / 1.25)))
    for s in (-1, 1):
        for j in range(k):
            u0, u1 = .62 + d * j / k, .62 + d * (j + 1) / k - .16
            c.pane(0, 7, min(m + s * u0, m + s * u1), z(3.98), max(m + s * u0, m + s * u1), z(4.76), r=.10, bolts=K.close())
    if not light():
        c.bits += K.drip(w, m - .50, m + .50, z(5.06)) + K.wall_lamp(w, m + .66, z(5.10), .085) + K.wall_lamp(w, m - .66, z(5.10), .085)
        c.bits += K.wall_box(w, m - .56, z(3.55), .20, .30, .10, "louvre", "signal", z(5.1))
    i = 3
    w = c.wall(0, i)
    m = w.w / 2
    c.leaf(0, i, m + .55, .17, .78, 1.86, "door_aft_house", title="Door aft", window=(.52, .84))
    c.leaf(0, i, m - 1.9, .17, .74, 1.80, "door_engine", title="Door to the engine rooms", window=None)
    c.pane(0, i, m + 1.40, z(4.0), m + min(2.12, _stairs(hw) - .42), z(4.68))
    if not light():
        c.bits += K.drip(w, m + .08, m + 1.02, z(5.03)) + K.wall_lamp(w, m + .55, z(5.16), .085) + K.hose_reel(w, m - .55, z(3.72)) + K.extinguisher(w, m - 1.2, z(3.4)) + K.louvre(w, m - 1.05, z(4.30), .9, .55)
        c.bits += K.wall_box(w, m + 1.20, z(3.85), .22, .30, .11, "louvre", "signal", z(5.1)) + K.sign(w, m + 1.22, z(4.45), .16, .16, "green", "white")
    c.corner_beads(0, (0, 6, 7))
    parts += c.parts()
    moves.update(c.moves)
    # its roof: a deck with rails round it, stairs up from aft
    P = K.ring_out(list(c.rings[1].outline), .06)
    parts.append(part("HOUSE EDGE", "house", *H.arrays(H.prism(P, ROOF - .06, ROOF + .02)), 30))
    parts.append(part("HOUSE DECK", "deck", *H.arrays(H.prism(H.inset(P, .09), ROOF + .01, ROOF + .032)), 30))
    z1 = ROOF + .03
    o, x0, x1 = hw - .08, X(HOUSE[0]) + .10, X(HOUSE[1]) - .60
    sy = _stairs(hw)
    for s in (1, -1):
        parts += rail([(x1, s * .55, z1), (x1, s * (o - .5), z1), (x1 - .5, s * o, z1), (b.W(9.8), s * o, z1), (x0 + .06, s * o, z1)] if s < 0 else
                      [(x1, s * .55, z1), (x1, s * (o - .5), z1), (x1 - .5, s * o, z1), (b.W(9.8), s * o, z1), (x0 + .30, s * o, z1), (x0, s * (o - .30), z1), (x0, 0, z1), (x0, -(sy - .42), z1)], 1.0, step=1.25)
    parts += K.stairs((x0 - 1.55, -sy, DECK), (x0 - .06, -sy, z1), .68, 9, "house", "white")
    if light():
        return
    L = X(16.1) - X(5.2)
    parts += [box("CABIN FLOOR", "lining", (L, 2 * hw - .2, .05), (X(5.2) + L / 2, 0, DECK + .06), 0), part("CABIN CEILING", "ceiling", *H.arrays(H.prism(H.inset(c.rings[1].outline, .18), 5.08, 5.11)), 30)]
    n = int(b.get("seats"))
    rows = max(3, int((X(13.7) - X(8.0)) / .92) + 1)
    for x, y in [(X(13.7) - .92 * r, s * Y(q)) for r in range(rows) for q in (2.92, 2.34, 1.36, .78) for s in (1, -1)][:n]:
        parts += K.chair((x, y, DECK + .52), 0, .92, base=False)
        if K.close():
            parts.append(box("CHAIR FOOT", "rubber", (.30, .26, .42), (x, y, DECK + .32), 0, seg=0))
    parts.append(box("BULKHEAD", "lining", (.05, 2 * hw - .2, 2.2), (X(7.55), 0, 4.0), 0))


def wheelhouse(b, parts, moves):
    """The wheelhouse on the cabin's roof: big windows leaning out in front, a roof with a slanting coloured brow."""
    W = b.W
    hw = b.Y(2.95)
    z0, z1, z2 = ROOF - .01, ROOF + 1.02, ROOF + 2.26
    m = lambda *q: tuple(K.mirrored([(W(f), y) for f, y in q]))                                        # noqa: E731
    c = K.House([Ring(z0, m((15.62, hw - 1.12), (14.72, hw), (11.55, hw), (11.05, hw - .5))), Ring(z1, m((15.72, hw - 1.10), (14.78, hw + .03), (11.55, hw + .03), (11.02, hw - .5))),
                 Ring(z2, m((16.22, hw - 1.02), (15.10, hw + .14), (11.52, hw + .12), (10.95, hw - .42)))], .06, .07)
    c.drop = .05
    kw = dict(rim=.045, r=.09, stand=.016, mat="frame")
    f = c.wall(1, 7)
    n = max(3, int(round(f.w / .98)))
    c.panes(1, 7, n, .06, f.h - .12, .07, .085, **kw)
    for i in (0, 6):
        c.panes(1, i, 1, .06, f.h - .12, .07, **kw)
    for i in (1, 5):
        c.panes(1, i, 3, .08, c.wall(1, i).h - .12, .09, .10, **kw)
    for i in (2, 4):
        c.panes(1, i, 1, .10, c.wall(1, i).h - .14, .10, **kw)
    # the way out aft: a door in its own upright casing
    x = W(10.86)
    c.extra.append(S.box((x, W(11.6)), (-.50, .50), (z0 + .02, z2 - .03)))
    q = K.face((x, .50, z0 + .03), (0, -1, 0), (0, 0, 1), 1.0, 2.16)
    c.leaf(q, None, .50, .18, .72, 1.80, "door_bridge", title="Wheelhouse door", low=True)
    a = c.wall(1, 3)
    for s in (-1, 1):
        d = (a.w / 2 - .60) / 2 - .10
        u = a.w / 2 + s * (.60 + (a.w / 2 - .60) / 2)
        c.pane(1, 3, u - d, .10, u + d, a.h - .14, **kw)
    if not light():
        for k in range(n):
            g = (f.w - .14) / n
            u, t = .07 + g * (k + .28 if k < n - 1 else k + .72), 1 if k < n - 1 else -1
            c.bits += K.wiper(f, (u, .03), (u + t * .06, .30), (u + t * .28, .98))
        for i in range(8):
            if i == 3:
                continue
            v = c.wall(1, i)
            c.bits.append(wall_plate("HOUSE SILL", "house", v, strip_on(v, -.012, .010), .0, .032))
        for i in (1, 5):
            v = c.wall(0, i)
            L = [v.space(E([t, .78]), d) for t, d in ((.2, 0), (.2, .085), (v.w - .2, .085), (v.w - .2, 0))]
            c.bits += [tube("GRAB RAIL", "white", F._soft(L, .04), .015, by(8, 6, 4))]
    c.corner_beads(1)
    parts += c.parts()
    moves.update(c.moves)
    T = c.rings[2].outline
    z = z2 - .005
    back = lambda P, d, k: tuple((x if x < W(13.4) else x - k, y) for x, y in K.ring_out(P, d))          # noqa: E731
    roof = K.House([Ring(z, tuple(K.ring_out(T, .02))), Ring(z + .035, tuple(K.ring_out(T, .14))), Ring(z + .09, tuple(K.ring_out(T, .14))), Ring(z + .36, back(T, -.16, .36))], .05)
    V, t = H.arrays(roof._solid())
    nn = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]])
    nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
    h = V[t].mean(1)[:, 2]
    edge = (h > z + .03) & (np.abs(nn[:, 2]) < .97)
    parts += [Part("ROOF EDGE", "trim", *kit.auto_smooth(V, t[edge], 24)), Part("ROOF", "house", *kit.auto_smooth(V, t[~edge], 24))]
    if light():
        return
    f0 = ROOF + .08
    parts += [part("BRIDGE FLOOR", "lining", *H.arrays(H.prism(H.inset(c.rings[0].outline, .15), ROOF + .05, f0)), 30), part("BRIDGE CEILING", "ceiling", *H.arrays(H.prism(H.inset(T, .14), z2 - .12, z2 - .09)), 30)]
    parts += K.console(W(15.05), 0, f0, 3.4, .60, 5, .86)
    for y in (0, 1.05, -1.05):
        parts += K.chair((W(13.72), y, f0), 0)
    parts += [box("LOCKER", "lining", (.6, .9, .95), (W(11.7), s * (hw - .75), f0 + .48), .02) for s in (1, -1)] + [box("OVERHEAD PANEL", "console", (.28, 2.2, .18), (W(15.2), 0, z2 - .22), .02)]


def column(at, high, r0, r1, name="MAST"):
    """A round mast that gets thinner upwards, with its foot and a door."""
    n = by(28, 16, 7)
    out = [F.outward(revolve(name, "house", [(0, 0), (r0 * 1.35, 0), (r0 * 1.35, .03), (r0, .05), (r1, high), (0, high)], n, "z", 30))]
    if not light():
        out.append(box("MAST DOOR", "house", (.03, r0 * .9, .55), (-r0 * .97, 0, .75), .008))
    return F.turned(out, t=at)


def roof_gear(b, parts, moves, lamps):
    """The round mast behind the wheelhouse with two radars and a tree of lamps and aerials, rafts, exhausts, a dome on legs."""
    X, W = b.X, b.W
    tall = b.get("mast") != "short"
    x, z = W(9.95), ROOF + .03
    high = 4.75 if tall else 3.6
    parts += column((x, 0, z), high, .235, .15)
    top = z + high
    for k, (h, l, q) in enumerate(((3.55, 1.7, 1.0), (2.80, 1.15, 1.12)) if tall else ((2.85, 1.3, 1.0),)):          # radars on their arms
        r = z + h
        parts += [part("RADAR ARM", "house", *H.arrays(H.side_prism([(x + .10, r - .06), (x + .10, r - .34), (x + q + .22, r - .10), (x + q + .22, r - .03), (x + .1, r - .03)], -.07, .07)), 30), box("MAST SHELF", "house", (.46, .40, .025), (x + q, 0, r - .012), .006)]
        got, mv = K.radar((x + q, 0, r), l, "radar" if k == 0 else "radar_2", 20 + 50 * k)
        parts += got
        moves.update(mv)
    tree = 2.35 if tall else 1.5                                                                       # the tree: three thin legs, two yards
    for q in range(3):
        a = 2 * math.pi * q / 3 + math.pi
        parts.append(tube("MAST LEG", "house", [(x + .13 * math.cos(a), .13 * math.sin(a), top - .02), (x + .05 * math.cos(a), .05 * math.sin(a), top + tree)], .022, by(8, 6, 3)))
    if not light():
        for h in np.arange(.3, tree, .38):
            r = .13 - .08 * h / tree
            P = [(x + r * math.cos(2 * math.pi * q / 3 + math.pi), r * math.sin(2 * math.pi * q / 3 + math.pi), top + h) for q in (0, 1, 2, 0)]
            parts.append(tube("MAST RING", "house", P, .010, by(6, 4, 3)))
    yards = ((tree * .34, .85), (tree * .72, 1.05))
    for h, w in yards:
        parts += [tube("MAST YARD", "house", [(x, -w, top + h), (x, w, top + h)], .020, by(9, 6, 4))]
        parts += [tube("MAST YARD STAY", "house", [(x, s * w * .8, top + h), (x, s * .08, top + h - .42)], .011, by(6, 4, 3)) for s in (1, -1)]
        for s in (1, -1):
            parts += K.whip((x, s * w, top + h), 1.1 if w < 1 else .8, (-.02, 0), .008)
    if not light():
        parts += K.mushroom((x, .55, top + yards[0][0])) + K.mushroom((x, -.55, top + yards[0][0]), .06, .10) + K.wind_vane((x, .62, top + yards[1][0])) + K.camera((x + .30, .0, z + 2.0))
        parts += F.horn((W(14.2), .8, z + 2.55)) + F.horn((W(14.2), 1.0, z + 2.55))
        parts += [tube("CABLE", "black", [(x - .10, q, top + .4), (x - .20, q, top - .1), (x - .25, q, z + 1.1), (x - .24, q, z + .12)], .009, 5) for q in (-.03, 0, .03)]
    parts += K.dome((W(12.6), -1.35, z + 2.58), .30, .55, .10) + K.dome((W(12.2), 1.5, z + 2.58), .17, .32, .08)
    # aft: rafts on their cradles, the exhausts, a dome on legs
    n = 2 if b.get("rafts") == "four" else 1
    hw = b.Y(HOUSE[2])
    for s in (1, -1):
        for k in range(n):
            parts += K.raft((X(8.6) - 1.55 * k, s * (hw - .52), z), 0, 1.3, .31, h=.28)
        e = [(X(5.55), s * (hw - 1.35), z - .02), (X(5.55), s * (hw - 1.35), z + 1.55), (X(5.25), s * (hw - 1.35), z + 1.98)]
        parts += [box("EXHAUST CASING", "house", (.62, .62, 1.05), (X(5.55), s * (hw - 1.35), z + .52), .05), tube("EXHAUST", "steel", F._soft(e, .22), .11, by(16, 10, 5))]
        if not light():
            parts += [box("VENT", "louvre", (.40, .012, .5), (X(5.55), s * (hw - 1.04) + s * .004, z + .55), .004, seg=0)]
        parts += K.whip((X(6.4), s * (hw - .12), z), 5.2 if s > 0 else 4.4, (-.35, s * .06), .014)
    dx, dy = X(7.0), 0.0
    parts += [tube("DOME LEG", "house", [(dx + .42 * math.cos(a), dy + .42 * math.sin(a), z), (dx + .10 * math.cos(a), dy + .10 * math.sin(a), z + 1.55)], .025, by(8, 6, 3)) for a in (0, 2.1, 4.2)] + K.dome((dx, dy, z + 1.5), .27, .52, .08)
    if not light():
        parts += K.cooler((X(8.5), .55, z), 180) + K.cooler((X(8.5), -.55, z), 180)
    hy = b.Y(2.95) + .30
    zs = ROOF + 2.26 + .16
    with kit.at_level("close" if K.close() else "light"):
        lamps += S.lights(parts, (W(13.0), hy, zs), (x + .22, 0, top + .20), (X(HOUSE[0]) - .02, 0, 5.02), (x, 0, top + tree + .10), (x + .12, .16, top + yards[1][0] - .25))
    for s in (1, -1):
        for k, (px, py, pz, aim) in enumerate(((W(15.75), 1.35, zs + .06, (1, .12 * s, -.45)), (W(11.15), 2.1, zs + .06, (-1, .2 * s, -.55)), (X(4.75), 2.4, 5.12, (-1, .1 * s, -.8)))):
            lamps.append(K.flood(parts, f"flood.{'ps'[s < 0]}.{k}", (px, s * py, pz), aim, .24 if k < 2 else .18, .18 if k < 2 else .14))
    with kit.at_level("close" if K.close() else "light"):
        for s in (1, -1):
            n = "search_" + "ps"[s < 0]
            q, mv = F.search(parts, n, (W(14.9), s * .75, ROOF + 2.60), .17)
            lamps.append(q)
            moves.update(mv)


def _house(v):
    b = Cabin(v.wide, v.long, v._got)
    parts, moves, lamps = [], {}, []
    cabin(b, v.name, parts, moves)
    wheelhouse(b, parts, moves)
    roof_gear(b, parts, moves, lamps)
    if v.helm == "yes":
        parts += K.person((b.W(13.74), 0, ROOF + .08), 0, "SITTING", "OFFICE", 1.80, 1, helmet=False)
    m = Model(K.dressed(K.seen(parts)), (), lamps, moves, [((b.W(13.1), s * (b.Y(2.95) + .03), ROOF + .52), (0, s, 0), 1.0, .40) for s in (1, -1)])
    from ..ship_frame import shifted
    return shifted(m, (0, 0, -DECK))


def _house_far(v):
    b = Cabin(v.wide, v.long)
    X, Y, W = b.X, b.Y, b.W
    B = (("HOUSE", "house", X(HOUSE[0]), X(HOUSE[1]) - .2, Y(HOUSE[2]), DECK, ROOF), ("HOUSE", "house", W(11), W(15.6), Y(2.95), ROOF, ROOF + 1.0), ("GLASS BAND", "glass", W(11), W(15.9), Y(3.0), ROOF + 1.0, ROOF + 2.26),
         ("ROOF", "funnel", W(10.9), W(16.2), Y(3.1), ROOF + 2.26, ROOF + 2.6), ("MAST", "house", W(9.75), W(10.15), .2, ROOF, ROOF + 6.6))
    return [box(n, m, (x1 - x0, 2 * y, z1 - z0), ((x0 + x1) / 2, 0, (z0 + z1) / 2 - DECK), 0) for n, m, x0, x1, y, z0, z1 in B]


def _rooms(v):
    b = Cabin(v.wide, v.long)
    X, Y, W = b.X, b.Y, b.W
    hw = Y(HOUSE[2])
    top = ROOF + 4.78 + 2.35 + .75 if v.mast != "short" else ROOF + 3.63 + 1.5 + .75
    return tuple((a, c, d, e, g - DECK, h - DECK) for a, c, d, e, g, h in (
        (X(HOUSE[0]) - .30, X(HOUSE[1]) + .14, -hw - .16, hw + .16, DECK, ROOF), (X(HOUSE[0]) - 1.65, X(HOUSE[0]), -(hw - .25), -(hw - 1.25), DECK, ROOF + 1.1), (X(HOUSE[0]) - .1, X(HOUSE[1]), -hw - .1, hw + .1, ROOF, ROOF + 2.2),
        (W(10.6), W(16.5), -Y(2.95) - .55, Y(2.95) + .55, ROOF, ROOF + 3.5), (W(8.7), W(12.0), -1.1, 1.1, ROOF, top), *((X(5.9), X(6.6), s * hw - .15, s * hw + .32 * s if s > 0 else hw + .1, ROOF, ROOF + 5.4) for s in (1,)),
        (X(5.9), X(6.6), -hw - .32, -hw + .15, ROOF, ROOF + 5.4)))


def INDOORS(v):
    """[(x, y, z, watt)]: lamps under the house's ceilings, for a picture at dusk; from its own zero."""
    b = Cabin(v.wide, v.long)
    return [(b.X(f), y, 5.0 - DECK, 180.0) for f in (9.0, 12.5) for y in (1.7, -1.7)] + [(b.W(13), y, ROOF + 2.05 - DECK, 110.0) for y in (1.2, -1.2)]


# --------------------------------------------------------------------------------------------- what drives her
def _tail(v):
    """A propeller right behind each torpedo, a tall rudder behind it that hangs from the hull."""
    parts, moves = [], {}
    for x, y, z, r, top in v.spots:
        s, n = (1 if y >= 0 else -1), "p" if y > 0 else "s" if y < 0 else "m"
        with kit.at_level("close" if K.close() else "light"):
            got, mv = F.propeller((x, y, z), r, 5, "prop_" + n, hand=s)
        parts += got
        moves.update(mv)
        high = top - z + r * .92
        got, mv = F.rudder((x - .68, y, top + .03), high, .74, .13, "rudder_" + n)
        parts += got
        moves.update(mv)
    return Model(K.dressed(K.seen(parts)), moves=moves)


def _tail_rooms(v):
    return tuple((x - 1.35, x + .2, y - r, y + r, z - r, top + .25) for x, y, z, r, top in v.spots)


SHIPS = (22, 28)
MODULES = (
    Hull("two_torpedoes", "Two torpedoes under water, thin struts", _hull, version=2, form=lambda v: Struts(v.length, v.beam, v.depth, v.draught), family="two", ships=SHIPS, weight=0,
         asks=("length", "beam", "depth", "draught", "name", "port", "busy"), size=lambda v: (v.length, v.beam, v.depth), extent=_extent, distant=_hull_far, limits=(94000, 40000, 3600),
         fields=(pick("fender", "Bow fender", (("rounds", "Two round rubbers"), ("blocks", "Blocks", .5)), "Hull"),
                 pick("people", "People on deck", (("crew", "At their work"), ("lift", "At a lift, clear of the hook", 0), ("none", "Nobody", .5)), "Hull"))),
    House("cabin_under_bridge", "White cabin, wheelhouse on its roof, round mast", _house, ships=SHIPS, weight=0, share=0, places=("middle",), asks=("name",), size=lambda v: (v.long, v.wide, ROOF - DECK), rooms=_rooms,
          roof=lambda v: (0.0, 0.0, 0.0, ROOF - DECK), eye=lambda v: (Cabin(v.wide, v.long).W(15.8), ROOF - DECK + 1.6), mass=lambda v: 1.25 * v.long * v.wide / (2 * HOUSE[2]), high=lambda v: 2.4, distant=_house_far, limits=(100000, 42000, 3600),
          fields=(Number("wide", "Breadth", 5.8, 8.0, .01, "m", True, "House"), Number("long", "Length of the cabin", 10.0, 14.5, .01, "m", True, "House"), pick("mast", "Mast", (("tall", "Tall, two radars"), ("short", "Short, one radar", .5)), "House"),
                  pick("rafts", "Life rafts", (("two", "Two"), ("four", "Four", .5)), "House"), pick("seats", "Seats in the cabin", (("24", "Twenty-four"), ("12", "Twelve", .5), ("0", "None", .2)), "House"),
                  pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .5)), "House")),
          auto={"wide": lambda f: 2 * HOUSE[2] + f["beam"] - BEAM, "long": lambda f: HOUSE[1] - HOUSE[0] + GROWS * (f["length"] - LENGTH)}),
    Drive("tail_propellers", "Propellers behind the torpedoes, rudders", _tail, ships=SHIPS, weight=0, asks=("spots",), what="prop", count=lambda v: 2, rooms=_tail_rooms, mass=lambda v: .5 * len(v.spots), high=lambda v: .01, limits=(12000, 6000, 900)),
)
