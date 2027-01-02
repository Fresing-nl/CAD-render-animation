"""The landing craft, 14 to 37 m (task 0892c): a flat work boat for beaches and slips, her deck close over the water inside high bulwarks, a bow ramp that
comes down on the beach, a wheelhouse high up aft at one side. Her hull with the ramp and what is fixed to it, her house, and a vehicle on her deck.

Sizes are written as on a drawing: ``f`` = metres from the transom, y to port, z over the water, for a boat of 21.8 x 7.9 m. ``Boat`` lays them out for
another length and beam: the after end and the bow keep their size as far as they can, the cargo deck between them grows.
"""
import math
from dataclasses import replace

import manifold3d as m3
import numpy as np
from .. import boat_kit as K, fit as F, hull as H, shared as S
from ..boat_kit import box, by, cyl, light
from ..cabin import Ring, ccw, plate as wall_plate
from ..model import Model, Move
from ..ship_form import Area, Form, Water
from ..ship_forms import weigh
from ..ship_frame import House, Hull, Load, Number, form
from ...vehicles import kit
from ...vehicles.kit import Part, part, revolve, rounded, tube
from .boat_axe_twin import Upright, crew, pick, rail, skin_normals, strip_on

E = np.array
LENGTH, BEAM = 21.8, 7.9
DECK, BOTTOM = .93, 1.55                                    # the deck over the water, how deep she goes
HALF = 1.62                                                # half the ramp's clear breadth
GATE = 21.30                                               # where the ramp is hinged
ASTERN = 1.25                                              # from the transom to the house

# the hull's long lines, one half of a section all the way round: (f, y, z); up to the highest bulwark
LINES = (
    ((0, 0, 2.28), (21.80, 0, 2.28)),
    ((0, 3.30, 2.28), (.12, 3.54, 2.28), (.45, 3.71, 2.28), (1.2, 3.75, 2.28), (10, 3.75, 2.28), (19.3, 3.75, 2.28), (20.1, 3.58, 2.28), (20.8, 3.07, 2.28), (21.4, 2.42, 2.28), (21.80, 1.93, 2.28)),
    ((0, 3.30, .93), (.12, 3.54, .93), (.45, 3.71, .93), (1.2, 3.75, .93), (10, 3.75, .93), (18.9, 3.75, .93), (19.7, 3.57, .93), (20.4, 3.06, .93), (21.0, 2.41, .93), (21.42, 1.93, .93)),
    ((0, 3.28, 0), (.12, 3.52, 0), (.45, 3.69, 0), (1.2, 3.74, 0), (10, 3.74, 0), (18.0, 3.73, 0), (18.9, 3.53, 0), (19.7, 3.02, .01), (20.4, 2.38, .02), (20.95, 1.92, .03)),
    ((0, 3.18, -.22), (.6, 3.58, -.40), (2.5, 3.68, -.80), (5.5, 3.72, -1.08), (10, 3.72, -1.12), (15, 3.70, -1.10), (16.9, 3.55, -1.0), (18.1, 3.05, -.87), (19.1, 2.40, -.72), (19.95, 1.90, -.56)),
    ((0, 2.90, -.32), (.8, 3.10, -.50), (2.5, 3.26, -1.0), (5.5, 3.38, -1.50), (10, 3.40, -1.55), (14.6, 3.38, -1.55), (16.6, 3.14, -1.36), (17.9, 2.66, -1.14), (18.8, 2.16, -.98), (19.5, 1.86, -.84)),
    ((0, 0, -.34), (.8, 0, -.52), (2.5, 0, -1.02), (5.5, 0, -1.52), (10, 0, -1.55), (14.6, 0, -1.55), (16.6, 0, -1.38), (17.9, 0, -1.16), (18.8, 0, -1.0), (19.45, 0, -.87)),
)
#: her side from above the deck: (f, height); between ``OPEN`` it is taken away and rails stand there
TOP = ((-.1, 1.78), (.82, 1.78), (1.0, 2.02), (5.95, 2.02), (6.12, 1.80), (15.95, 1.80), (16.15, 2.08), (19.45, 2.22), (19.8, 1.80), (20.75, 1.80), (20.98, 2.27), (22, 2.27))
OPEN = (6.75, 13.05)


def shares(L):
    """How large the after end and the bow of this length are, seen from the drawing."""
    return float(np.clip(.35 + .65 * L / LENGTH, .72, 1.0)), float(np.clip(.35 + .65 * L / LENGTH, .72, 1.18))


def house_long(L):
    return float(np.clip(3.3 + (L - 14.5) * .26, 3.3, 7.0))


def house_high(L):
    """The wheelhouse's floor over the deck: one deck up, on a long boat two, to see over the cargo."""
    return 2.32 if L < 27 else 4.55


class Boat:
    """Her numbers on another length and beam. ``own`` = the module's choices (``get``)."""
    def __init__(self, L=LENGTH, B=BEAM, own=None):
        self.L, self.B = float(L), float(B)
        a, c = shares(self.L)
        self._f, self._x = E([0, 7.0, 14.6, 21.8]), E([0, 7.0 * a, self.L - 7.2 * c, self.L]) - self.L / 2
        half = self.B / 2 - .2
        self.half = half
        self.gate = float(np.clip(.85 + .10 * self.B, 1.2, half - .55))                             # half the ramp's clear breadth
        self._y, self._w = E([0, HALF, 1.93, 3.75, 9.0]), E([0, self.gate, self.gate + .31, half, half + 5.25])
        self.get = (own or {}).get
        self.lines = [[self.p(*q) for q in self._more(line)] for line in LINES]

    @staticmethod
    def _more(line):
        if len(line) == 2:
            return line
        P = E(line, float)
        f = np.unique(np.r_[P[:, 0], 7.0, 14.6])
        return list(zip(f, H.curve(P[:, 0], P[:, 1], f), H.curve(P[:, 0], P[:, 2], f)))

    def X(self, f):
        g = np.interp(f, self._f, self._x) + np.where(np.asarray(f) > 21.8, np.asarray(f) - 21.8, 0) + np.where(np.asarray(f) < 0, f, 0)
        return g if np.ndim(g) else float(g)

    def Y(self, y):
        g = np.sign(y) * np.interp(np.abs(y), self._y, self._w)
        return g if np.ndim(g) else float(g)

    def F(self, x):
        return float(np.interp(x, self._x, self._f))

    def p(self, f, y, z):
        return (self.X(f), self.Y(y), z)

    def on(self, k, f):
        P = E(LINES[k], float)
        f = min(max(f, P[0, 0]), P[-1, 0])
        return self.Y(float(H.curve(P[:, 0], P[:, 1], [f])[0])), float(H.curve(P[:, 0], P[:, 2], [f])[0])

    def side(self, f, z):
        """Half her breadth at a height, on the outside."""
        q = E([self.on(k, f) for k in (5, 4, 3, 2, 1)])
        return float(np.interp(z, q[:, 1], q[:, 0]))

    def top(self, f):
        P = E(TOP)
        return float(np.interp(f, P[:, 0], P[:, 1]))

    def outline(self, k=2, d=0.0, n=34):
        """Her outline from above along a long line, moved in by ``d``: counter-clockwise."""
        P = E(LINES[k], float)
        f = np.unique(np.r_[P[:, 0], np.linspace(P[0, 0], 1.2, by(10, 6, 4)), np.linspace(19, P[-1, 0], by(18, 9, 5))])
        y = self.Y(H.curve(P[:, 0], P[:, 1], f))
        half = list(zip(self.X(f), y))[::-1]
        Q = ccw(K.mirrored(half))
        return H.inset(Q, d) if d else Q


def body(b):
    M = K.shell(b.lines, by(80, 44, 14))
    X, big = b.X, 30
    # the bulwark's upper edge
    P = [(X(f) if f > 0 else X(0) - 1, z) for f, z in TOP]
    M = M ^ H.side_prism([(X(0) - 1, -9), (X(22) + 1, -9), (X(22) + 1, 2.27), *P[::-1]], -big, big)
    # the deck inside it, open to the bow between the cheeks of the ramp
    lift = lambda z0, d: H.prism(b.outline(2, d), z0, 9)                                             # noqa: E731
    g = b.gate
    well = lift(DECK, .085) - S.box((X(19.72), 99), (g + .10, big), (0, 1.80)) - S.box((X(19.72), 99), (-big, -g - .10), (0, 1.80))
    well = well - S.box((X(20.95), 99), (g + .001, big), (0, 9)) - S.box((X(20.95), 99), (-big, -g - .001), (0, 9))
    M = M - well - S.box((X(19), 99), (-g, g), (DECK, 9)) - S.box((X(GATE), 99), (-g, g), (.62, 9))
    if b.get("sides") != "closed":
        M = M - S.box((X(OPEN[0]), X(OPEN[1])), (-big, big), (DECK, 9))
    return M


def painted(b, got):
    """Her skin, white on the inside of the bulwarks."""
    out = []
    for p in got:
        mid, n = p.V[p.T].mean(1), p.N[p.T].mean(1)
        d = np.abs(mid[:, 1]) - np.interp(mid[:, 0], b.X(np.linspace(0, 21.8, 60)), [b.on(1, f)[0] for f in np.linspace(0, 21.8, 60)])
        inner = (mid[:, 2] > DECK + .02) & (np.abs(n[:, 2]) < .5) & (d < -.03) & (n[:, 1] * mid[:, 1] < .02) & (mid[:, 0] > b.X(0) + .02) & (mid[:, 0] < b.X(19.7)) if p.mat == "hull" else np.zeros(len(p.T), bool)
        for name, mat, k in ((p.name, p.mat, ~inner), ("HULL BULWARK INSIDE", "house", inner)):
            if k.any():
                out.append(replace(p, name=name, mat=mat, T=p.T[k]))
    return out


def hull(b, parts):
    X = b.X
    M = body(b)
    V, T = H.arrays(M)
    parts += painted(b, skin_normals(S.hull_parts(M, DECK, 24), b.lines, ((1, 4), (4, 5))))
    tree = F.tree_of(V, T)
    ends = [(0.2, OPEN[0]), (OPEN[1], 19.6)] if b.get("sides") != "closed" else [(0.2, 19.6)]
    for s in (1, -1):
        for a, c in ends:
            f = np.unique(np.r_[[q[0] for q in TOP if a < q[0] < c], np.linspace(a, c, by(24, 12, 5)), a + .02, c - .02])
            P = [(X(v), s * (b.on(1, v)[0] - .042), b.top(v) + .012) for v in f]
            parts.append(F.outward(kit.bar("BULWARK CAP", "hull", P, E([(-.075, -.014), (.075, -.014), (.075, .014), (-.075, .014)]), (0, s, 0), angle=30)))
            if light():
                continue
            n = max(2, int(round((X(c) - X(a)) / 1.05)))
            for x in np.linspace(X(a) + (.35 if a < 1 else .03), X(c) - .03, n + 1):
                v = b.F(x)
                parts += K.stay((x, s * (b.on(1, v)[0] - .088), DECK), b.top(v) - DECK - .02, .20, (0, -s, 0), 0)
        # a half-round bar at the deck's height, and one along the bottom of the side opening
        f = np.linspace(.35, 20.9, by(40, 20, 8))
        parts.append(tube("HULL BAR", "hull", [(X(v), s * (b.side(v, .93) + .006), .93) for v in f], .034, by(8, 5, 3)))
    return V, T, tree


LEAN = 1.02                                                 # how far a slanting fender goes aft on its way down


def slants(b):
    """The places of the slanting fenders, their upper ends."""
    a, c = b.X(1.75), b.X(18.6)
    return np.linspace(a, c, max(4, int((c - a) / 1.70)) + 1)


def gap(b, f, z=.36):
    """The place nearest to ``f`` in the middle between two slanting fenders, at a height: what is let into or painted on her side keeps clear of them."""
    x = slants(b)
    return b.F(float(min((x[:-1] + x[1:]) / 2 - LEAN * (.84 - z) / .93, key=lambda q: abs(q - b.X(f)))))


def fenders(b, parts, tree):
    """Heavy rubber strips, slanting down her side, upright ones beside the opening, a wall of rubber round the corners of the stern."""
    X, two = b.X, F.both
    lean, t = LEAN, np.linspace(0, 1, by(6, 4, 2))
    rows = [((x, .84), (x - lean, -.09), .12, .17, None if light() else "hull") for x in slants(b)]
    rows += [((X(f0), z0), (X(f0) - .85, 1.06), .11, .16, None) for f0, z0 in ((19.55, 2.10), (20.75, 1.74))]                 # two more over them at the bow
    for (x0, z0), (x1, z1), w, h, flats in rows:
        for s in (1, -1):
            q = [g for k in t if (g := F.on_side(tree, x0 + (x1 - x0) * k, z0 + (z1 - z0) * k, s)(0, 0)) is not None]
            parts += [] if len(q) < 2 else K.strip([p for p, _n in q], w, h, 9, out=tuple(np.mean([n for _p, n in q], 0)), flats=flats)
    half = b.Y(3.2)
    parts += K.strip([(X(0) - .005, -half, .70), (X(0) - .005, half, .70)], .12, .20, 2.6, out=(-1, 0, 0), flats=None)
    f = np.linspace(.0, 1.2, by(9, 5, 3))
    parts += two(K.strip([(X(v), b.on(2, v)[0], .70) for v in f], .10, .20, 9, flats=None))
    if light():
        return
    g = b.gate
    for s in (1, -1):                                                                                    # rubber on the cheeks beside the ramp
        parts += [box("CHEEK FENDER", "fender", (.10, .22, 1.20), (X(21.62), s * (g + .155), 1.62), .03).moved(F_y(-15.5, (X(21.62), 0, 1.62)), F_t(-15.5, (X(21.62), 0, 1.62)))]


def F_y(deg, _at):
    a = math.radians(deg)
    return E([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])


def F_t(deg, at):
    return E(at, float) - F_y(deg, at) @ E(at, float)


def capstan(at, k=1.0):
    """A capstan for the mooring lines: motor in the foot, drum with its flare."""
    n = by(26, 12, 7)
    out = [F.outward(revolve("CAPSTAN", "gear", [(0, 0), (.26 * k, 0), (.26 * k, .05 * k), (.17 * k, .10 * k), (.17 * k, .14 * k), (0, .14 * k)], n, "z", 30)),
           F.outward(revolve("CAPSTAN", "black", [(0, .14 * k), (.20 * k, .14 * k), (.20 * k, .17 * k), (.13 * k, .26 * k), (.125 * k, .40 * k), (.20 * k, .52 * k), (.20 * k, .55 * k), (0, .57 * k)], n, "z", 30))]
    return F.turned(out, t=at)


def rail_piece(a, c, h=1.05):
    """One of the light rails that are lifted out when cargo comes over the side: a frame of tube with round corners and a middle post."""
    a, c = E(a, float), E(c, float)
    up = E([0, 0, h])
    P = [a, a + up, c + up, c]
    out = [tube("SIDE RAIL", "white", F._soft(P, .17), .024, by(10, 6, 4)), tube("SIDE RAIL", "white", [a + up * .50, c + up * .50], .017, by(7, 5, 3)), tube("SIDE RAIL", "white", [a + up * .16, c + up * .16], .017, by(7, 5, 3)),
           tube("SIDE RAIL", "white", [(a + c) / 2, (a + c) / 2 + up], .020, by(8, 5, 3))]
    if K.close():
        out += [cyl("SIDE RAIL SOCKET", "deck", q, q + E([0, 0, .10]), .038, 10) for q in (a, c, (a + c) / 2)]
    return K.boxed(out)


def decks(b, parts, moves):
    """What lies and stands on her deck."""
    X, Y, z = b.X, b.Y, DECK
    e = lambda v, d=.1: b.on(2, v)[0] - d                                                            # noqa: E731
    if b.get("sides") != "closed":
        n = max(2, int(round((X(OPEN[1]) - X(OPEN[0])) / 1.62)))
        w = (X(OPEN[1]) - X(OPEN[0]) - .16) / n
        for s in (1, -1):
            for k in range(n):
                x = X(OPEN[0]) + .08 + k * w
                parts += rail_piece((x + .06, s * (b.half - .06), z), (x + w - .06, s * (b.half - .06), z))
    for s in (1, -1):
        parts += K.bitts((X(.95), s * e(1.2, .52), z), 48 * s) + K.bitts((X(14.2), s * e(14, .36), z), 0, .95) + K.bitts((X(20.25), s * Y(2.42), 1.80), 58 * s if b.half - b.gate > 1.4 else 90, .8)
        parts += K.fairlead((X(2.9), s * (b.half - .02), 2.02), 0) + K.fairlead((X(15.2), s * (b.half - .02), 1.80), 0)
        parts += K.manhole((X(16.9), s * Y(2.75), z), mat="deck") + K.manhole((X(8.0), s * Y(3.0), z), mat="deck", turn=50)
        # over the bulwark aft and at the bow
        r = [(X(5.8), s * (b.half - .045), 2.03), (X(1.35), s * (b.half - .045), 2.03)]
        parts += rail(r, .42, (.5,), 1.5, .018)
        parts += rail([(X(16.4), s * (b.half - .045), 2.09), (X(19.2), s * (b.half - .045), 2.20)], .40, (.5,), 1.4, .018)
        parts += steps_in(b, gap(b, 6.0), s) + steps_in(b, gap(b, 13.6), s)
        parts += F.turned(F.vent((0, 0, 0), .55, .055, 90 * s, "hull"), t=(X(7.35), s * (b.half - .32), z)) if not light() else []
    parts += K.bitts((X(1.0), 0, z), 90, .9) if b.B > 6 else []
    parts += capstan((X(5.7) if b.B > 6 else X(1.2), -e(5.7, .55), z), .95) + capstan((X(14.95), -e(14.9, .62), z), .85)
    if b.B > 6:
        parts += K.hatch((X(4.3), -Y(.75), z), 1.55, 1.05, .10, 0, "deck", "deck")
        parts += K.hatch((X(18.9), Y(2.65), z), .85, .80, .55, 0, "hull", "hull")
    # rows of lashing points, bars that keep wheels from slipping before the ramp
    xs = np.linspace(X(7.9), X(18.1), max(3, int(round((X(18.1) - X(7.9)) / 1.85)) + 1))
    ys = [q for q in (-2.75, -.95, .95, 2.75)] if b.B > 6 else (-1.6, 1.6)
    for x in xs:
        for y in ys:
            parts += K.pad((x, Y(y), z), 0, .8)
    if not light():
        for x in np.arange(X(19.35), X(GATE) - .10, .24):
            parts.append(box("DECK GRIP", "deck", (.035, 2 * b.gate - .10, .016), (x, 0, z + .008), .003, seg=0))
        for y in (-1, 1):                                                                                  # yellow lines for the wheels' way
            parts.append(box("DECK LINE", "signal", (X(19.1) - X(8.2), .09, .004), ((X(19.1) + X(8.2)) / 2, y * (b.gate - .12), z + .003), .001, seg=0))
        parts += K.buoy((X(16.0) - .02, -(b.half - .105), z + .66), (0, 1, 0)) + K.buoy((X(2.0), -(b.half - .105), z + .62), (0, 1, 0))
        parts += K.hydrant((X(13.45), b.half - .30, z), -90) + K.cabinet((X(17.4), b.half - .09, z + .52), (0, -1, 0), .60, .60, .20) + K.cabinet((X(3.6), -(b.half - .09), z + .50), (0, 1, 0), .5, .6, .18, "signal", "black")
        parts += K.coil((X(1.75), -Y(2.2), z), .32, 6, .036, "rope", 3) + K.coil((X(18.4), -Y(3.1), z), .28, 5, .034, "rope_new", 9) + K.coil((X(13.4), Y(2.6), z), .26, 7, .026, "rubber", 6)
        parts += [q for k in (0, 1) for q in F.turned([box("WHEEL CHOCK", "signal", (.28, .16, .15), (0, 0, .075), .03)], z=20 * k - 10, t=(X(18.2) + .5 * k, b.half - .45, z))]


def steps_in(b, f, s):
    """Steps let into her side: how one climbs aboard."""
    if light():
        return []
    y, x = s * (b.side(f, .4) + .002), b.X(f)
    out = [box("SIDE STEP", "dark", (.40, .010, .17), (x, y, q), .003, seg=0) for q in (.08, .40, .72)]
    out += [box("SIDE STEP", "steel", (.44, .030, .022), (x, y, q - .10), .004, seg=0) for q in (.08, .40, .72)]
    return K.boxed(out)


# --------------------------------------------------------------------------------------------- the bow ramp
UP = 63.0                                                  # raised, it leans forward: degrees over level


def leaf(L, w0, w1, node, bars=0.0, name="RAMP"):
    """(In the hull's colour by "tube": "hull" is painted by the height over the water.) A ramp's leaf along +x from its hinge, its upper side at z 0: plate with grip bars, girders under it, ``bars`` = how much of its far end is open
    between upright bars, to look through it when it is raised. ``w0`` and ``w1`` = half its breadth at both ends."""
    t, h = .012, .15
    solid = L * (1 - bars)
    P = [(0, -w0), (L, -w1), (L, w1), (0, w0)]
    half = lambda x: w0 + (w1 - w0) * x / L                                                          # noqa: E731
    cs = m3.CrossSection([ccw([(0, -half(0)), (solid, -half(solid)), (solid, half(solid)), (0, half(0))])])
    out = [part(name + " PLATE", "tube", *H.arrays(cs.extrude(t).translate([0, 0, -t])), 30, node)]
    for s in (-1, 1):                                                                                     # side girders, deeper at the hinge
        M = H.side_prism([(0, 0), (L, 0), (L, -h * .55), (L * .3, -h), (0, -h)], -.045, .045)
        a = math.atan2(s * (w1 - w0), L)
        R = E([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.]])
        V, T = H.arrays(M)
        out.append(part(name + " SIDE", "tube", V @ R.T + [0, s * (w0 - .045), .012], T, 30, node))
    if light():
        out.append(box(name + " BACK", "tube", (L, 2 * min(w0, w1) - .1, h * .5), (L / 2, 0, -h * .32), 0, node, 0))
        return out
    n = max(2, int(round(2 * w0 / .62)))
    out += [box(name + " GIRDER", "tube", (L - .04, .018, h - .05), (L / 2, y, -(h - .05) / 2 - .010), .003, node, 0) for y in np.linspace(-w0 + .5, w0 - .5, n)]
    m = max(2, int(round(solid / .55)))
    out += [box(name + " GIRDER", "tube", (.07, 2 * half(x) - .1, .09), (x, 0, -.058), .006, node, 0) for x in np.linspace(.12, solid - .06, m + 1)]
    out += [box(name + " GRIP", "tube", (.028, 2 * half(x) - .16, .022), (x, 0, .010), .004, node, 0) for x in np.arange(.14, solid - .05, by(.20, .28, 1))]
    if bars:
        out += [box(name + " BAR", "tube", (L - solid, .032, .085), ((L + solid) / 2, y, -.045), .006, node, 0) for y in np.linspace(-half(L) + .17, half(L) - .17, max(5, int(round(2 * w0 / .21))))]
        out += [box(name + " BAR", "tube", (.07, 2 * half(x) - .08, .10), (x, 0, -.055), .010, node, 0) for x in (solid + (L - solid) * .5,)]
    out.append(cyl(name + " TIP", "steel", (L, -w1, -.045), (L, w1, -.045), .045, by(14, 8, 5), node))
    out += [box(name + " SIDE LINE", "signal", (solid - .1, .07, .003), (solid / 2, s * (half(solid / 2) - .16), .0025), .0005, node, 0) for s in (-1, 1)] if abs(w1 - w0) < .02 else []
    return K.boxed(out)


def ramp_sizes(b, draught):
    """(length of the leaf, length of the flap or 0, degrees below level when it lies on the beach)"""
    k = b.gate / HALF
    first = 3.45 * min(1.12, .55 + .45 * k) if b.L >= 18 else 3.0
    flap = first * .92 if b.L >= 18 else 0.0
    down = math.degrees(math.asin(min(.40, (DECK + .62 * draught) / (first + flap))))
    return first, flap, down


def ramp(b, up, parts, moves, pose):
    """The ramp at the bow: a leaf hinged at the deck's edge, on boats from 18 m a second one that lies folded on its back."""
    first, flap, down = ramp_sizes(b, up.T)
    at = E([b.X(GATE) + .06, 0, up(DECK) - .02])
    w = b.gate - .05
    a0 = UP if pose == "up" else -down
    R = lambda a: E([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])        # noqa: E731
    R0 = R(math.radians(a0))
    got = leaf(first, w, w * .97, "beach_ramp", .30 if not flap else 0.0)
    if not light():
        for s in (-1, 1):                                                                                 # the drives in the hinge, eyes for the lifting chains
            got += [cyl("RAMP HINGE", "steel", (0, s * w * q - .09, -.075), (0, s * w * q + .09, -.075), .055, by(16, 9, 5), "beach_ramp") for q in (.12, .48)]
            got += [box("RAMP EYE", "tube", (.16, .024, .17), (first * .82, s * (w - .13), .07), .02, "beach_ramp", 0)]
            y = s * (w * .82)
            parts += [cyl("RAMP DRIVE", "gear", at + [0, y - .20, -.075], at + [0, y + .20, -.075], .105, by(22, 12, 6), bevel=.012), cyl("RAMP DRIVE", "steel", at + [0, y - .235, -.075], at + [0, y + .235, -.075], .070, by(18, 9, 5))]
            parts += [box("RAMP DRIVE FOOT", "gear", (.16, .30, .10), at + [-.10, y, -.12], .01)]
    parts += [q.moved(R0, at, node="beach_ramp") for q in got]
    lo, hi = (0.0, UP + down) if pose == "up" else (-UP - down, 0.0)
    moves["beach_ramp"] = Move(tuple(at), (0, 1, 0), "turn", lo, hi, title="Bow ramp")
    if flap:
        p = at + R0 @ E([first + .05, 0, -.15])
        e = a0 - 180 if pose == "up" else a0
        Rf = R(math.radians(e))
        q = [x.moved(t=(0, 0, .15)) for x in leaf(flap, w * .97, w * .93, "ramp_flap", .42, "FLAP")]
        parts += [x.moved(Rf, p, node="ramp_flap") for x in q]
        moves["ramp_flap"] = Move(tuple(p), (0, 1, 0), "turn", *((-180.0, 0.0) if pose == "up" else (0.0, 180.0)), on="beach_ramp", title="Outer half of the bow ramp")
    rams(b, up, parts, moves, pose, first, down, w)
    if not light():                                                                                      # the cheeks' latches
        for s in (-1, 1):
            x = b.X(21.45)
            parts += [box("RAMP LATCH", "steel", (.16, .06, .10), (x, s * (b.gate + .02), up(1.95)), .01), cyl("RAMP LATCH", "steel", (x + .05, s * (b.gate - .07), up(1.95)), (x + .05, s * (b.gate + .05), up(1.95)), .022)]


def rams(b, up, parts, moves, pose, first, down, w):
    """The two cylinders that hold the ramp and let it down: from a bracket on each cheek to an eye on the ramp. ``ramp_ram`` turns about the bracket's pin,
    ``ramp_rod`` slides out of it."""
    q, at = first / 3.45, E([b.X(GATE) + .06, up(DECK) - .02])
    foot, r, off = at + [-.92 * q, up(1.80) - up(DECK) + .20], 2.25 * q, .12

    def eye(deg):
        a = math.radians(deg)
        return at + [r * math.cos(a) - off * math.sin(a), r * math.sin(a) + off * math.cos(a)]
    d0, d1 = eye(UP) - foot, eye(-down) - foot
    short, full = float(np.linalg.norm(d0)), float(np.linalg.norm(d1))
    a0, a1 = math.degrees(math.atan2(d0[1], d0[0])), math.degrees(math.atan2(d1[1], d1[0]))
    raised = pose == "up"
    a, long = (a0, short) if raised else (a1, full)
    R = F_y(a, None)
    deep = short - .16
    n = by(20, 12, 6)
    for s in (-1, 1):
        y = s * (w - .10)
        p = E([foot[0], y, foot[1]])
        got = [cyl("RAMP RAM", "gear", (.05, 0, 0), (deep, 0, 0), .062, n, "ramp_ram", bevel=.008), cyl("RAMP RAM", "gear", (deep - .07, 0, 0), (deep, 0, 0), .076, n, "ramp_ram", bevel=.006), cyl("RAMP RAM", "gear", (0, -.045, 0), (0, .045, 0), .070, n, "ramp_ram")]
        got += [cyl("RAMP ROD", "chrome", (long - deep * .95, 0, 0), (long, 0, 0), .036, n, "ramp_rod"), cyl("RAMP ROD", "gear", (long, -.045, 0), (long, .045, 0), .062, n, "ramp_rod")]
        if not light():
            got += [tube("RAMP HOSE", "rubber", [(.16, s * .06, .02), (.22, s * .10, .07), (deep * .85, s * .075, .06), (deep - .10, s * .05, .04)], .012, by(7, 5, 3), node="ramp_ram")]
        parts += [g.moved(R, p, node=g.node) for g in got]
        base = up(1.80)
        parts += [box("RAMP BRACKET", "hull", (.24, .30, .016), (foot[0], s * (w + .16), base + .006), .003), box("RAMP BRACKET", "hull", (.16, .022, foot[1] - base + .08), (foot[0], s * (w + .06), (foot[1] + base + .08) / 2), .006), cyl("RAMP PIN", "steel", (foot[0], s * (w - .17), foot[1]), (foot[0], s * (w + .10), foot[1]), .030, by(14, 9, 5))]
        k = math.radians(UP if raised else -down)
        Q = E([[math.cos(k), 0, -math.sin(k)], [0, 1, 0], [math.sin(k), 0, math.cos(k)]])
        parts += [g.moved(Q, (at[0], 0, at[1]), node="beach_ramp") for t in (-.062, .062) for g in [box("RAMP EYE", "tube", (.20, .020, off + .07), (r, y + t, (off + .07) / 2), .01, "beach_ramp")]]
    p = (float(foot[0]), 0.0, float(foot[1]))
    lo, hi = sorted((a0 - a, a1 - a))
    moves["ramp_ram"] = Move(p, (0, -1, 0), "turn", lo, hi, title="Ramp cylinders: turn")
    v = (math.cos(math.radians(a)), 0.0, math.sin(math.radians(a)))
    moves["ramp_rod"] = Move(p, v, "slide", short - long, full - long, on="ramp_ram", title="Ramp cylinders: rods")


def ramp_box(b, up, pose):
    """The room the ramp takes: (from, to, half its breadth, lowest, highest)."""
    first, flap, down = ramp_sizes(b, up.T)
    x, z = b.X(GATE), up(DECK)
    if pose == "up":
        a = math.radians(UP)
        return x - .1, x + first * math.cos(a) + .42, b.gate, z - .35, z + first * math.sin(a) + .25
    a = math.radians(down)
    return x - .1, x + (first + flap + .06) * math.cos(a) + .1, b.gate, z - (first + flap) * math.sin(a) - .35, z + .25


# --------------------------------------------------------------------------------------------- under water
def under(b, parts):
    """Two skegs that carry the shafts and take the ground, bars along her flat bottom, anodes."""
    X = b.X
    for s in (1, -1):
        y = s * b.Y(1.75)
        M = H.side_prism([(X(2.30), -.86), (X(6.6), -1.45), (X(6.6), -1.60), (X(2.7), -1.60), (X(2.30), -1.28)], y - .11, y + .11)
        parts.append(part("HULL SKEG", "hull", *H.arrays(M), 25))
        if light():
            continue
        parts += [box("BOTTOM BAR", "hull", (X(14.4) - X(6.8), .12, .05), ((X(14.4) + X(6.8)) / 2, s * b.Y(q), -1.565), .008) for q in (.8, 2.75)]
        parts += [box("ANODE", "anode", (.32, .045, .10), (X(q), s * (b.side(q, -.95) + .012), -.92), .012) for q in (4.6, 11.5)]


def marks(b, name, port, parts, tree):
    if light():
        return
    X = b.X
    for s in (1, -1):
        zone = lambda f, z: F.on_side(tree, X(f), z, s)                                               # noqa: E731, B023
        parts += K.letters(name, .32 * min(1.0, shares(b.L)[1]), zone(17.25, 1.42), "mark", "NAME", bold=.22, off=.012, cell=.12)
        parts += F.draught_marks(tree, X(gap(b, 2.0, .2)), -1.50, .80, s) + F.draught_marks(tree, X(gap(b, 16.6, .2)), -1.50, .80, s)
        ring = [(.14 * math.cos(a), .14 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]          # her load line's ring
        c = zone(gap(b, 10.2, .30), .30)
        out = m3.CrossSection([ccw(E(ring))]) - m3.CrossSection([ccw(E(ring) * .80)])
        parts += K._laid(c, out, "mark", .003, "MARKING", .3) + K.patch(c, [(-.21, -.014), (.21, -.014), (.21, .014), (-.21, .014)], "mark", .004)
    parts += K.letters(name, .24, F.on_stern(tree, 0, 1.44), "mark", "NAME", bold=.22, off=.012, cell=.12) + K.letters(port, .15, F.on_stern(tree, 0, 1.12), "mark", "NAME", bold=.22, off=.012, cell=.12)


#: the crew: at sea or at the quay, and with the ramp down on the beach
CREW = ((((18.6, -.8, DECK, 20), (18.4, .9, DECK, 0)), "STANDING", 1.80, 0), (((8.4, -2.3, DECK, 60), (13.4, 2.5, DECK, -60), (8.4, 2.3, DECK, -60)), "STANDING", 1.76, 2), (((1.6, -2.6, DECK, 170), (1.3, 1.9, DECK, 170)), "OPERATOR", 1.84, 1))
BEACH = ((((20.7, 1.25, DECK, 10), (20.6, -1.25, DECK, -10)), "POINTING", 1.80, 0), (((14.0, -2.6, DECK, 20), (14.0, 2.6, DECK, 0)), "STANDING", 1.76, 2), (((1.6, -2.6, DECK, 170), (1.3, 1.9, DECK, 170)), "OPERATOR", 1.84, 1))


# --------------------------------------------------------------------------------------------- the hull as the frame asks for it
class Beach(Form):
    """Her lines as ``Boat`` lays them out."""
    family = "one"

    def __init__(self, length, beam, depth, draught, sides="open"):
        self.length, self.beam, self.depth, self.draught = length, beam, depth, draught
        self.b, self.up = Boat(length, beam, {"sides": sides}), Upright(depth, draught, DECK, DECK, BOTTOM)
        self.stern, self.bow = self.b.X(0), self.b.X(GATE + .3)
        self._w = {}

    def areas(self) -> tuple:
        L = self.length
        a, c = self.stern + ASTERN * shares(L)[0] + house_long(L) + .55, self.b.X(19.3)
        return (Area("main", a, c, self.up(DECK), self.edge(self.b.X(12))), Area("aft", self.b.X(.4), self.b.X(1.2), self.up(DECK), self.b.half - .3))

    def deck(self, x) -> float:
        return self.up(DECK)

    def edge(self, x) -> float:
        return self.b.on(2, self.b.F(x))[0] - .14

    def side(self, x, z) -> float:
        f = self.b.F(x)
        q = E([self.b.on(k, f) for k in (5, 4, 3, 2, 1)])
        return float(np.interp(z, self.up(q[:, 1]), q[:, 0]))

    def under(self, x, y) -> float:
        f = self.b.F(x)
        q = E([self.b.on(k, f) for k in (4, 5, 6)])
        return float(self.up(float(np.interp(-abs(y), -q[:, 0], q[:, 1]))))

    def spots(self, what, n) -> tuple:
        y = self.b.Y(1.75)
        s = min(1.0, self.draught / BOTTOM)
        if what == "prop":
            x, z, r = self.b.X(1.75), self.up(-1.08), .47 * s
            return tuple((x, q * y, z, r, self.under(self.b.X(1.4), y)) for q in ((1, -1) if n != 1 else (1,)))
        if what == "jet":
            return tuple((self.stern, q * y, self.up(-.16), .24 * s, self.up(.5)) for q in ((1, -1) if n != 1 else (1,)))
        return super().spots(what, n)

    def solid(self, fine):
        if fine[1] >= 20:
            with kit.at_level("near" if fine[1] >= 60 else "light"):
                return self.up.solid(body(self.b))
        b = self.b
        two = [[tuple(L[0]), tuple(L[len(L) // 2 + 1]), tuple(L[-1])] if len(L) > 2 else L for L in (b.lines[k] for k in (0, 1, 3, 5, 6))]
        with kit.at_level("light"):
            return self.up.solid(K.shell(two, 3) - S.box((b.X(.5), 99), (-b.half + .3, b.half - .3), (DECK, 9)))

    def skin(self, M, angle=28.0) -> list:
        return S.hull_parts(M, self.up(DECK), 24)

    def water(self, draught=None) -> Water:
        T = round(self.draught if draught is None else draught, 4)
        if T not in self._w:
            self._w[T] = weigh(self.solid((16, 40)), T, T - self.draught)
        return self._w[T]

    def body(self) -> float:
        return .17 * self.length * self.beam * (self.depth / 2.48) ** .5


def _form(v):
    return Beach(v.length, v.beam, v.depth, v.draught, v._got.get("sides", "open") if hasattr(v, "_got") else "open")


def _hull(v):
    f = form(v)
    b = Boat(v.length, v.beam, v._got)
    parts, moves = [], {}
    V, T, tree = hull(b, parts)
    fenders(b, parts, tree)
    decks(b, parts, moves)
    under(b, parts)
    marks(b, v.name, v.port, parts, tree)
    if v.people != "none":
        crew(CREW if v.ramp == "up" else BEACH, v.busy, f.up, b.X, b.Y, parts)
    parts, moves = f.up.parts(parts), f.up.moves(moves)
    ramp(b, f.up, parts, moves, v.ramp)
    M = K.dressed(K.seen(parts))
    return Model(M, (np.column_stack([V[:, :2], f.up(V[:, 2])]), T), [], moves)


def _hull_far(v):
    f = form(v)
    x0, x1, w, z0, z1 = ramp_box(f.b, f.up, v.ramp)
    a = math.atan2(z1 - z0 - .6, x1 - x0 - .4) if v.ramp == "up" else -math.radians(ramp_sizes(f.b, f.draught)[2])
    L = ramp_sizes(f.b, f.draught)[0] if v.ramp == "up" else sum(ramp_sizes(f.b, f.draught)[:2])
    p = box("RAMP", "tube", (L, 2 * w - .1, .2), (L / 2, 0, -.1), 0)
    return [p.moved(E([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]]), (f.b.X(GATE) + .06, 0, f.up(DECK) - .02))]


def _extent(v):
    f = form(v)
    x0, x1, w, z0, z1 = ramp_box(f.b, f.up, v.ramp)
    return f.stern - .13, max(x1, f.b.X(21.8) + .06), f.b.half + .13, max(z1, f.up(2.72)), max(f.draught + .06, -z0)


# --------------------------------------------------------------------------------------------- the house
class Cabin:
    """Her house's own zero: the middle of its foot. ``d`` = metres aft of the lower part's front; to starboard are the stairs."""
    def __init__(self, v):
        self.long, self.hw, self.off, self.up = v.long, v.wide / 2, v.across, v.high
        self.s = -1 if v.across >= -.01 else 1                                                       # the side the stairs are on: towards the middle of the deck

    def D(self, d):
        return self.long / 2 - d

    def y(self, q):
        """Metres from the house's middle, towards the stairs positive."""
        return self.off + self.s * q


BACK = 4.05                                                 # the landing behind the wheelhouse reaches at least so far aft


def house(b, name, parts, moves):
    """The lower part: stairs down to the engines, a store; on its roof the wheelhouse and a small deck with rails."""
    D, y, hw, up = b.D, b.y, b.hw, b.up
    o = b.off
    P = tuple((x, o + q) for x, q in ((D(0), hw), (D(b.long), hw), (D(b.long), -hw), (D(0), -hw)))
    c = K.House([Ring(-.02, P), Ring(up, P)], .07, .07)
    port, star = 0, 2                                                                                # walls: 0 to port, 1 aft, 2 to starboard, 3 the front
    inner, outer = (star, port) if b.s < 0 else (port, star)
    f = c.wall(0, 3)
    m = f.w / 2
    c.leaf(0, 3, m - .52 if b.hw < 1.3 else m - .62, .20, .72, 1.80, "door_deckhouse", title="Door of the deckhouse", window=(.56, .86))
    c.pane(0, 3, m + .16, 1.18, f.w - .22, 1.86, bolts=True)
    aft = c.wall(0, 1)
    c.leaf(0, 1, aft.w / 2 - .30, .20, .72, 1.78, "door_store", window=None, title="Door of the store")
    c.bits += K.louvre(aft, aft.w / 2 + .25, 1.15, min(.75, aft.w / 2 - .4), .70)
    v = c.wall(0, outer)
    n = max(1, int((b.long - 1.2) / 1.5))
    for k in range(n):
        a = v.w * (k + .5) / n
        c.pane(0, outer, a - .30, 1.22, a + .30, 1.82, r=.14, bolts=True)
    if up > 3:                                                                                          # a second storey: cabins
        for i in (0, 2):
            n = max(2, int(b.long / 1.7))
            for k in range(n):
                a = v.w * (k + .5) / n
                c.pane(0, i, a - .36, 3.10, a + .36, 3.80, r=.14, bolts=True)
        for k in (-1, 1):
            c.pane(0, 3, m + k * .62 - .40, 3.10, m + k * .62 + .40, 3.80, r=.12, bolts=True)
    if not light():
        w = c.wall(0, inner)
        c.bits += K.wall_lamp(f, m + .55, up - .22, .085) + K.wall_lamp(aft, aft.w / 2 - .30, up - .16, .085) + K.drip(f, m - 1.0, m - .10, 2.06) + K.drip(f, m + .12, f.w - .18, 1.97)
        g = lambda d: (d if inner == port else w.w - d)                                               # noqa: E731   (metres on the inner wall of a place d aft of the front)
        c.bits += K.extinguisher(w, g(.45), .72) + K.sign(w, g(.45), 1.55, .16, .16, "red", "white") + K.sign(f, m + .02, 1.62, .13, .18, "green", "white")
        c.bits += K.louvre(w, min(g(b.long - .95), g(b.long - .30)), 1.35, .65, .60) + K.wall_box(w, g(b.long - 1.25), 1.30, .28, .38, .13, "louvre", "signal", up - .1)
        c.bits += K.hose_reel(aft, aft.w - .42, .72, .22) + K.wall_box(aft, .28, 1.30, .24, .34, .12, "louvre", "red", up - .1) + K.pipe([aft.space(E([.10, up - .06]), .05), aft.space(E([.10, .05]), .05)], .024)
        c.bits += K.pipe([w.space(E([g(.10), up - .06]), .045), w.space(E([g(.10), .05]), .045)], .020)
        c.bits += K.grab(f, f.w - 1.15, f.w - .18, .98)
        if K.close():
            c.bits += K.bead([v.space(E([.02, up * .5]), 0), v.space(E([v.w - .02, up * .5]), 0)], .005)
    c.corner_beads(0)
    parts += c.parts()
    moves.update(c.moves)
    # the deck on top, as far aft as one needs to walk round the wheelhouse's door
    back = max(b.long, BACK)
    edge = K.ring_out([(D(0), o + hw), (D(back), o + hw), (D(back), o - hw), (D(0), o - hw)], .06)
    parts.append(part("HOUSE EDGE", "house", *H.arrays(H.prism(edge, up - .03, up + .045)), 30))
    parts.append(part("HOUSE DECK", "deck", *H.arrays(H.prism(H.inset(edge, .08), up + .04, up + .058)), 30))
    if back > b.long + .05:                                                                              # it stands out behind: two posts
        parts += [tube("LANDING POST", "house", [(D(back - .08), o + s * (hw - .08), 0), (D(back - .08), o + s * (hw - .08), up)], .045, by(12, 8, 5)) for s in (1, -1)]
    # stairs along the side towards the deck's middle, a landing at their top
    run = up * .64
    w = .66
    ys = y(hw + .10 + w / 2)
    top = 3.18
    parts += K.stairs((D(top - run), ys, 0), (D(top), ys, up + .05), w, max(6, int(round(up / .235)) - 1), "house", "white")
    parts += K.grating([(D(top - .02), y(hw + .02)), (D(top + .92), y(hw + .02)), (D(top + .92), y(hw + .12 + w)), (D(top - .02), y(hw + .12 + w))], up + .012, .045, mat="steel")
    if not light():
        for d in (top + .06, top + .86):
            parts.append(part("LANDING BRACKET", "house", *H.arrays(m3.CrossSection([ccw([(0, 0), (.10 + w, 0), (0, -.55)])]).extrude(.012).transform(E([[0, 0, 1., D(d)], [b.s, 0, 0, y(hw)], [0, 1., 0, up]]))), 30))
    z = up + .055
    e = hw - .02
    parts += rail([(D(top + .02), y(hw + .10 + w), z), (D(top + .90), y(hw + .10 + w), z), (D(top + .90), y(hw + .06), z)], 1.0, step=.9)
    if back - top > 1.2:
        parts += rail([(D(top + .95), y(e), z), (D(back - .04), y(e), z), (D(back - .04), y(-e), z), (D(3.45), y(-e), z)], 1.0, step=1.05)
    else:
        parts += rail([(D(back - .04), y(e), z), (D(back - .04), y(-e), z), (D(3.45), y(-e), z)], 1.0, step=1.05)
    # exhausts, a raft, an air unit
    xe = D(back - .42)
    for k in ((0, 1) if b.long > 4 else (0,)):
        p = [(xe + .36 * k, y(-e + .30), up), (xe + .36 * k, y(-e + .30), up + 2.55), (xe + .36 * k - .34, y(-e + .30), up + 3.05)]
        parts += [tube("EXHAUST", "steel", F._soft(p, .25), .095, by(16, 10, 5)), cyl("EXHAUST LAGGING", "house", (p[0][0], p[0][1], up + .02), (p[0][0], p[0][1], up + 1.35), .135, by(20, 11, 6), bevel=.012)]
    if b.long > 4.6:
        parts += K.raft((D(back - .34), y(.45), z), 90, 1.2, .29, h=.26)
    if not light():
        parts += K.buoy((D(back - .02), y(e - .62), z + .58), (-1, 0, 0)) + (K.cooler((D(3.62), y(-e + .95), z), 180, .8, .55, .3) if b.long > 4.6 else [])


def wheelhouse(b, parts, moves):
    """The wheelhouse: a white box whose front stands out over the deck, big windows, a roof with a deep slanting brow."""
    D, up = b.D, b.up
    hw = b.hw
    m = lambda *q: tuple((x, b.off + w) for x, w in K.mirrored([(D(d), w) for d, w in q]))            # noqa: E731
    c = K.House([Ring(up + .02, m((-.32, hw * .66), (.42, hw + .05), (3.16, hw + .05))), Ring(up + 1.02, m((-.50, hw * .68), (.34, hw + .09), (3.16, hw + .09))),
                 Ring(up + 2.32, m((-1.02, hw * .74), (-.02, hw + .20), (3.20, hw + .16)))], .06, .07)
    c.drop = .05
    f = c.wall(1, 5)
    n = max(2, int(round(f.w / 1.0)))
    kw = dict(rim=.045, r=.10, stand=.016, mat="frame")
    c.panes(1, 5, n, .06, f.h - .12, .07, .085, **kw)
    for i in (0, 4):
        c.panes(1, i, 1, .06, f.h - .12, .07, **kw)
    s = c.wall(1, 1)
    n = max(2, int(round(s.w / 1.35)))
    for i in (1, 3):
        c.panes(1, i, n, .10, s.h - .12, .09, .11, **kw)
    # the way in from the landing: a door in the after wall's own casing
    x = D(3.30)
    c.extra.append(S.box((x, D(2.4)), (b.off - .47, b.off + .47), (up + .02, up + 2.28)))
    q = K.face((x, b.off + .47, up + .04), (0, -1, 0), (0, 0, 1), .94, 2.2)
    c.leaf(q, None, .47, .20, .70, 1.80, "door_bridge", title="Wheelhouse door", low=True)
    a = c.wall(1, 2)
    for k in (-1, 1):
        u = a.w / 2 + k * (.54 + (a.w / 2 - .54) / 2)
        d = (a.w / 2 - .54) / 2 - .09
        c.pane(1, 2, u - d, .10, u + d, a.h - .14, **kw)
    if not light():
        n = max(2, int(round(f.w / 1.0)))
        for k in range(n):
            g = (f.w - .14) / n
            u = .07 + g * (k + .5)
            c.bits += K.wiper(f, (u, .03), (u - .06, .30), (u + .22, .98))
        for i in (0, 1, 3, 4, 5):
            v = c.wall(1, i)
            c.bits.append(wall_plate("HOUSE SILL", "house", v, strip_on(v, -.012, .010), .0, .032))
        for i in (1, 3):
            v = c.wall(0, i)
            L = [v.space(E([t, .78]), d) for t, d in ((.3, 0), (.3, .085), (v.w - .4, .085), (v.w - .4, 0))]
            c.bits += [tube("GRAB RAIL", "white", F._soft(L, .04), .015, by(8, 6, 4))]
            c.bits.append(wall_plate("NAME FIELD", "funnel", v, rounded([(.35, .16), (v.w - .45, .16), (v.w - .45, .62), (.35, .62)], .05, by(4, 2, 1)), -.002, .008))
    c.corner_beads(0)
    c.corner_beads(1)
    parts += c.parts()
    moves.update(c.moves)
    # the roof: an edge that stands out, a deep brow leaning back, a flat top
    T = c.rings[2].outline
    if not light():
        parts += [part("BRIDGE FLOOR", "lining", *H.arrays(H.prism(H.inset(c.rings[0].outline, .15), up + .07, up + .10)), 30), part("BRIDGE CEILING", "ceiling", *H.arrays(H.prism(H.inset(T, .14), up + 2.20, up + 2.23)), 30)]
    z0 = up + 2.315
    back = lambda P, d, k: tuple((x if x < D(1.4) else x - k, y) for x, y in K.ring_out(P, d))           # noqa: E731
    roof = K.House([Ring(z0, tuple(K.ring_out(T, .02))), Ring(z0 + .035, tuple(K.ring_out(T, .15))), Ring(z0 + .11, tuple(K.ring_out(T, .15))), Ring(z0 + .46, back(T, -.12, .52))], .05)
    V, t = H.arrays(roof._solid())
    nn = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]])
    nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
    z = V[t].mean(1)[:, 2]
    edge = (z > z0 + .03) & (np.abs(nn[:, 2]) < .97)
    parts += [Part("ROOF EDGE", "trim", *kit.auto_smooth(V, t[edge], 24)), Part("ROOF", "house", *kit.auto_smooth(V, t[~edge], 24))]
    if light():
        return
    # inside
    z = up + .10
    parts += K.console(D(-.18), b.off, z, 2 * hw * .74, .55, 3, .84)
    parts += K.chair((D(1.15), b.y(.42), z), 0) + ([box("BENCH", "seat", (1.6, .55, .42), (D(2.0), b.y(-hw + .42), z + .21), .05), box("BENCH", "seat", (1.6, .12, .5), (D(2.0), b.y(-hw + .16), z + .62), .04)])
    parts += [box("LOCKER", "lining", (.6, .5, .95), (D(2.7), b.y(hw - .42), z + .48), .02), box("OVERHEAD PANEL", "console", (.26, 1.5, .18), (D(-.45), b.off, up + 2.05), .02)]


def roof_gear(b, parts, moves, lamps):
    """The mast with the radar, lamps, aerials on the wheelhouse's roof."""
    D, y, r = b.D, b.y, b.up + 2.775
    x, o = D(2.30), b.off
    high = 1.55
    parts += K.pylon((x, o, r - .02), high, .85, .30, .30, .20, -.34)
    mx, top = x - .34, r + high
    parts += K.shelf((mx + .42, o, r + .82), .70, .40) + K.shelf((mx, o, top), .42, .95, brace=False)
    got, mv = K.radar((mx + .52, o, r + .835), 1.15, "radar", 20)
    parts += got
    moves.update(mv)
    tall = b.mast != "short"
    pole = 2.1 if tall else .9
    parts += [tube("MAST POLE", "house", [(mx, o, top - .02), (mx, o, top + pole)], [.038, .024], by(12, 8, 5)), tube("MAST YARD", "house", [(mx, o - .55, top + pole * .52), (mx, o + .55, top + pole * .52)], .018, by(9, 6, 4))]
    for s in (1, -1):
        parts += K.whip((D(2.9), o + s * (b.hw - .1), r - .02), 3.4 if s > 0 else 2.6, (-.4, s * .05), .012)
    parts += K.dome((D(1.1), o - .62, r - .03), .17, .36, .08)
    if not light():
        parts += K.mushroom((mx, o + .38, top)) + K.mushroom((mx, o - .38, top), .06, .10) + K.wind_vane((mx, o + .50, top + pole * .52)) + F.horn((D(.55), o + .35, r + .02)) + F.horn((D(.55), o + .52, r + .02))
        parts += K.camera((mx + .60, o + .12, r + .72)) + K.camera((D(3.3), o - .8, b.up + 2.40), 180)
        for k in range(by(3, 2, 0)):
            q = -.03 + .02 * k
            parts.append(tube("CABLE", "black", [(mx - .13, o + q, top + .05), (mx - .16, o + q, top - .1), (x - .46, o + q, r + .05), (x - .75, o + q * 3, r - .01)], .008, 5))
    zs = b.up + 2.42
    side = b.hw + .20 + .20
    with kit.at_level("close" if K.close() else "light"):
        n = len(lamps)
        lamps += S.lights(parts, (D(.9), side, zs + .10), (mx + .10, 0, top + .30), (D(3.40), 0, zs - .02), (mx, 0, top + pole + .10), (mx + .06, .10, r + 1.0))
        _shift(parts, lamps, n, o)
    for s in (1, -1):
        for k, (d, q, aim) in enumerate(((-.55, .55, (1, .15 * s, -.5)), (3.15, .85, (-1, .2 * s, -.7)))):
            lamps.append(K.flood(parts, f"flood.{'ps'[s < 0]}.{k}", (D(d), o + s * q, b.up + 2.52 if k else b.up + 2.62), aim, .22, .16))
    with kit.at_level("close" if K.close() else "light"):
        p, mv = F.search(parts, "search", (D(-.02), y(.0), r + .0), .15)
    lamps.append(p)
    moves.update(mv)


def _shift(parts, lamps, n, o):
    """Her lamps stand where the wheelhouse is: beside her middle."""
    if abs(o) < 1e-6:
        return
    k = next(i for i, p in enumerate(parts) if p.name.startswith("LAMP"))
    for i in range(k, len(parts)):
        parts[i] = parts[i].moved(np.eye(3), (0, o, 0), node=parts[i].node)
    for i in range(n, len(lamps)):
        lamps[i] = replace(lamps[i], at=(lamps[i].at[0], lamps[i].at[1] + o, lamps[i].at[2]))


def _house(v):
    b = Cabin(v)
    b.mast = v.mast
    parts, moves, lamps = [], {}, []
    house(b, v.name, parts, moves)
    wheelhouse(b, parts, moves)
    lit = []
    roof_gear(b, lit, moves, lamps)
    parts += lit
    if v.helm == "yes":
        parts += K.person((b.D(1.17), b.y(.42), b.up + .10), 0, "SITTING", "OFFICE", 1.80, 1, helmet=False)
    return Model(K.dressed(K.seen(parts)), (), lamps, moves, [((b.D(1.8), b.off + s * (b.hw + .075), b.up + .42), (0, s, 0), 1.1, .30) for s in (1, -1)])


def _house_far(v):
    b = Cabin(v)
    D, o, up, hw = b.D, b.off, b.up, b.hw
    B = (("HOUSE", "house", D(b.long), D(0), hw, 0, up), ("HOUSE", "house", D(3.2), D(-.35), hw + .05, up, up + 1.0), ("GLASS BAND", "glass", D(3.2), D(-.7), hw + .10, up + 1.0, up + 2.3), ("ROOF", "funnel", D(3.3), D(-.85), hw + .2, up + 2.3, up + 2.7),
         ("MAST", "house", D(2.8), D(2.4), .1, up + 2.7, up + 6.3))
    return [box(n, m, (x1 - x0, 2 * w, z1 - z0), ((x0 + x1) / 2, o, (z0 + z1) / 2), 0) for n, m, x0, x1, w, z0, z1 in B]


def _rooms(v):
    b = Cabin(v)
    D, up, hw, o = b.D, b.up, b.hw, b.off
    back = max(b.long, BACK)
    y0, y1 = sorted((b.y(hw), b.y(hw + .84)))
    top = up + 2.775 + max(1.55 + (2.1 if v.mast != "short" else .9) + .55, 3.5)                       # (the aerials are higher than a short mast)
    return ((D(b.long + .35), D(-.22), o - hw - .12, o + hw + .12, 0, up), (D(back + .14), D(3.1), o - hw - .12, o + hw + .12, up, up + 3.3), (D(4.2), D(3.18 - up * .64 - .16), y0, y1, 0, up + 1.15),
            (D(3.62), D(-1.32), o - hw - .42, o + hw + .42, up, up + 3.45), (D(3.5), D(1.0), o - hw - .1, o + hw + .1, up + 3.4, top), (D(back + .1), D(back - .9), o - hw, o + hw, 0, up + 1.2))


def INDOORS(v):
    """[(x, y, z, watt)]: lamps under the ceilings, for a picture at dusk; from the house's own zero."""
    b = Cabin(v)
    return [(b.D(1.4), b.off, b.up + 2.1, 90.0), (b.D(1.2), b.off, 2.0, 90.0)]


# --------------------------------------------------------------------------------------------- a vehicle on deck
#: the vehicles' paints in the boats' own
PAINT = {"body": "white", "trim": "black", "bezel": "black", "black": "black", "gloss": "black", "frit": "frit", "glass": "glass", "pane": "glass", "clear": "clear", "smoke": "glass", "dark": "dark", "rubber": "rubber", "rim": "alu", "alu": "alu",
         "mirror": "chrome", "chrome": "chrome", "reflector": "chrome", "chassis": "black", "castiron": "gear", "disc": "steel", "steel": "steel", "grease": "gear", "interior": "interior", "headliner": "ceiling", "seat": "seat", "plate": "signal",
         "plate_white": "white", "lens_red": "red", "lens_amber": "orange", "lens_white": "white", "lens_glass": "clear", "white_lamp": "white", "reflex_amber": "orange", "mark_green": "green", "red_hose": "red", "yellow_hose": "signal"}


def _vans(v):
    return int(v.count) if v.wide >= 2.75 * v.count and v.bed >= 6.1 else 1 if v.wide >= 2.5 and v.bed >= 6.1 else 0


def _ahead(v):
    """On the shortest deck the vans stand a little nearer to the ramp: the wheelhouse's roof reaches over the deck's after end."""
    return .3 * float(np.clip((8.2 - v.bed) / .6, 0, 1))


def _van_rooms(v):
    n = _vans(v)
    w = max(0.0, 2.75 * n - .28) / 2
    return ((_ahead(v) - 3.025, _ahead(v) + 3.025, -w, w, 0.0, 2.65),) if n else ()


def _van(level):
    from ...vehicles import bake as VB, spec as VS
    sp = VS.new("van")
    return VB.model(sp, level)


def _vehicle(v):
    """Vans of the app's own, bow to the ramp, a strap over each wheel."""
    n = _vans(v)
    parts = []
    if not n:
        return Model([])
    fine = K.close()
    with kit.at_level("light" if light() else "near"):
        m = _van("light")
        wheels = ("TYRE", "RIM", "HUB CAP")                                                              # (round wheels: they stand at eye height)
        if fine:
            m = Model([*(p for p in m.parts if p.name not in wheels), *(p for p in _van("near").parts if p.name in wheels)])
    P = np.concatenate([p.V for p in m.parts])
    mid = E([(P[:, 0].min() + P[:, 0].max()) / 2, 0, P[:, 2].min() - .005])
    body = ("white", "band", "orange")
    for i in range(n):
        at = E([_ahead(v), (i - (n - 1) / 2) * 2.75, 0])
        for p in m.parts:
            mat = body[i % 3] if p.mat == "body" else PAINT.get(p.mat, "black")
            parts.append(Part("VEHICLE " + p.name, mat, p.V - mid + at, p.T, p.N))
        if not light():
            for x, d in ((-.75, -.55), (1.0, .55)):                                                              # from the sills between the wheels, out to eyes in the deck, a ratchet in each
                for s in (-1, 1):
                    q0, q1 = at + [x, s * .97, .30], at + [x + d * .62, s * 1.19, .035]
                    c, e = q0 + (q1 - q0) * .45, q0 + (q1 - q0) * .62
                    parts += [tube("LASHING STRAP", "signal", [q0, q1], .018, 4, flat=.35), tube("LASHING RATCHET", "steel", [c, e], .026, 5), cyl("LASHING EYE", "steel", q1 - [0, 0, .035], q1 + [0, 0, .012], .055, by(14, 9, 5))]
    return Model(parts)


def pick_ramp():
    return pick("ramp", "Bow ramp", (("up", "Raised"), ("down", "Down on the beach", .5)), "Hull")


SHIPS = (14, 37)
MODULES = (
    Hull("beach_ramp_hull", "Flat hull with a ramp at the bow", _hull, version=2, form=_form, family="one", ships=SHIPS, weight=0, asks=("length", "beam", "depth", "draught", "name", "port", "busy"), size=lambda v: (v.length, v.beam, v.depth), extent=_extent,
         distant=_hull_far, limits=(94000, 40000, 3600),
         fields=(pick_ramp(), pick("sides", "Bulwark amidships", (("open", "Open, with rails that lift out"), ("closed", "Closed", .5)), "Hull"), pick("people", "People on deck", (("crew", "At their work"), ("none", "Nobody", .5)), "Hull"))),
    House("side_wheelhouse", "High wheelhouse aft at one side", _house, ships=SHIPS, weight=0, share=0, places=("aft", "middle", "fore"), asks=("name",), size=lambda v: (v.long, v.wide + 2 * abs(v.across), v.high), rooms=_rooms,
          roof=lambda v: (0.0, 0.0, 0.0, v.high), eye=lambda v: (v.long / 2 + .7, v.high + 1.7), mass=lambda v: 1.1 * v.long * v.high / 2.32, high=lambda v: .6 * v.high + .8, distant=_house_far, limits=(70000, 26000, 2600),
          fields=(Number("long", "Length", 3.3, 9.0, .01, "m", True, "House"), Number("wide", "Breadth", 2.2, 3.4, .01, "m", True, "House"), Number("across", "Beside her middle, to port", -4, 4, .01, "m", True, "House"),
                  Number("high", "Floor of the wheelhouse over the deck", 2.2, 5.0, .01, "m", True, "House"), pick("mast", "Mast", (("tall", "Tall"), ("short", "Short", .5)), "House"), pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .5)), "House")),
          auto={"long": lambda f: house_long(f["length"]), "wide": lambda f: 2.7 if f["beam"] >= 6.6 else 2.3, "high": lambda f: house_high(f["length"]), "across": lambda f: f["beam"] / 2 - .2 - .30 - 1.35 if f["beam"] >= 6.6 else 0.0}),
    Load("deck_vans", "Vans", _vehicle, rooms=_van_rooms, asks=("bed", "wide"), ships=SHIPS, weight=0, once=True, size=lambda v: (6.05 if _vans(v) else 0.0, max(0.0, 2.75 * _vans(v) - .28), 2.65), mass=lambda v: 2.8 * _vans(v), high=lambda v: .9, far="white", limits=(54000, 14000, 900),
         fields=(Number("count", "How many side by side", 1, 2, 1, "", True, "Load"),), auto={"count": lambda f: 1}),
)
