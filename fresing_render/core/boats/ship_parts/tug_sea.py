"""Sea tug that works in shallow water too (task 0892d): a raised fore body with the wheelhouse on it, behind it a low after deck of planks with the towing and anchor winch, a
deck crane, towing pins and a roller in the stern; tyres all round, a rubber knee at the bow to push with, a coloured roof."""
import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G
from ..boat_kit import box, by, cyl, light
from ..harbour_kit import Drawn, Shape
from ...vehicles.kit import tube
from ._harbour import aerial, house, hull, pick, roof, slabs
from .tug_pods import C

E = np.array


class Sea:
    """Drawn at 26.0 x 10.2 m; ``X(m)`` = metres from her stern then → x now."""
    def __init__(self, L, B, D, T):
        self.L, self.B, self.D, self.T = L, B, D, T
        self.l, self.b = L - .80, B / 2 - .52
        self.x0 = -self.l / 2 + .02
        self.k, self.kb = self.l / 25.22, self.b / 4.58
        self.main = D - T
        self.fore = self.stand = self.main + 2.35
        self.step = self.X(13.3)
        self.tail, self.shoulder, self.nose = self.main + 1.10, self.fore + .22, self.fore + 1.08 + .1 * (self.k - 1)
        self.front = self.X(20.2)
        self.back = min(self.X(14.3), self.front - 5.4)
        self.w = min(2.75, self.b - 1.35, .1 * self.L + .22)
        self.sill = self.fore + 1.30

    def X(self, m):
        return self.x0 + m * self.k

    def Y(self, m):
        return m * self.kb

    def top(self, x):
        a, c = self.X(11.3), self.X(13.5)
        t = min(1.0, max(0.0, (x - a) / (c - a)))
        t = t * t * (3 - 2 * t)
        fore = self.shoulder + (self.nose - self.shoulder) * max(0.0, (x - c) / (-self.x0 - c)) ** 1.6
        return self.tail + (fore - self.tail) * t

    def shape(self):
        b, T, x0, k = self.b, self.T, self.x0, self.k

        def half(u):
            u = np.asarray(u, float)
            a = .80 + .20 * (1 - np.maximum(0, 1 - u / .22) ** 2.4) ** .5
            t = np.maximum(0, (u - .50) / .50)
            return b * np.where(u < .5, a, np.maximum(0, 1 - t ** 2.5) ** (1 / 1.35))
        keel = C((0, .08, .16, .26, .36, .5, .8, .93, 1), tuple(-T * q for q in (.20, .30, .52, .84, .98, 1, 1, .98, .86)))

        def chine(u):
            u = np.asarray(u, float)
            t = np.maximum(0, (u - .40) / .60)
            return b * np.where(u < .40, .93 * half(u) / b, .93 * np.maximum(0, 1 - t ** 1.9) ** (1 / 1.0)), keel(u) + T * C((0, .3, .6, .85, 1), (.06, .06, .10, .22, .42))(u)
        return Shape(keel, chine, lambda u: (half(u), 0 * np.asarray(u, float) + self.fore), lambda s: x0 + .25 * (1 - s), lambda s: -x0 - 1.0 * k * (1 - s) ** 1.7, .30, .40)

    def form(self):
        r = min(.95 * self.k ** .7, .37 * self.T)
        spots = tuple((self.X(2.75), s * self.Y(2.25), -self.T + 1.20 * r, r, -.34 * self.T) for s in (1, -1))
        return Drawn(self.shape(), self.D, self.T, ((-99, self.main), (self.step, self.fore)), (self.x0 + 1.2, self.X(8.1) + 1.27), {"prop": spots}, None, 1.55)


def _gear(v, g, f, parts, moves, lamps):
    X, Y, z0, z1 = g.X, g.Y, g.main, g.fore
    us = lambda x: float((x - g.x0) / (-2 * g.x0))                                                       # noqa: E731
    step, e = us(g.step), f.edge
    parts += G.bulwark(f, 0, step + .002, z0, g.top, .04, ports=np.arange(X(1.8), X(11.2), 1.9), n=40, stays=1.0, deep=.3)
    parts += G.bulwark(f, step - .002, 1, z1, g.top, lambda x: -.16 * max(0, (x - X(18)) / (7 * g.k)), n=50, stays=1.1, deep=.26)
    # the stern: short walls from her corners, between them the roller
    ys, gap = e(g.x0 + .02) - .02, 2.0
    parts += [box("STERN WALL", "hull", (.16, ys - gap, 1.08), (g.x0 + .12, s * (ys + gap) / 2, z0 + .54), .02) for s in (1, -1)] + [cyl("STERN WALL", "hull", (g.x0 + .12, s * (gap + .04), z0), (g.x0 + .12, s * (gap + .04), z0 + 1.16), .11, by(20, 10, 6)) for s in (1, -1)]
    parts += [cyl("STERN ROLLER", "gear", (g.x0 + .02, -gap + .1, z0 - .30), (g.x0 + .02, gap - .1, z0 - .30), .40, by(40, 22, 9))]
    # rubber: strips, tyres on them, a thick one under the fore body's tyres
    aft = us(X(12.6))
    parts += G.both(K.strip(f.rim(z0 - .14, 0, aft + .03, by(28, 14, 6), 0)[0], .13, .24))
    line = lambda x: g.top(x) - .98                                                                     # noqa: E731
    parts += G.both(K.strip(f.rim(line, us(X(12.9)), .995, by(40, 20, 8), 0)[0], .14, .22))
    if v.fender != "strip":
        big = 1.0 if v.fender == "tyres" else .0
        P, N = f.rim(z0 - .20, .004, aft, 60, .13)
        parts += G.both(G.tyres(P, N, 1.02, .40, .24, .62 if big else .6, .0))
        P, N = f.rim(lambda x: line(x) - .10, us(X(13.0)), .955, 80, .15)
        parts += G.both(G.tyres(P, N, 1.18, .52, .30, .80, .0))
        y = np.arange(gap + .55, ys - .1, .95)
        parts += G.both(G.tyres(np.array([(g.x0 - .05, a, z0 - .22) for a in (y[0] - .45, y[-1] + .45)]), np.array([(-1.0, 0, 0)] * 2), .95, .40, .24, .60, .0)) if len(y) else []
    xk = -g.x0 + .02
    parts += G.pad_block((xk - .10, 0, (g.nose + .30) / 2), (.42, .62, g.nose - .10))
    # after deck
    crane = X(8.1) + .05
    parts += G.planks(X(1.35), X(9.35), -g.b + .62, g.b - .62, z0, holes=((crane - .95, crane + 1.0, g.b - 2.45, g.b),))
    parts += G.tow_winch((X(11.3), 0, z0), 1.02, .36, 2 if v.winch == "double" else 1, 180) + [cyl("TOWING PIN", "gear", (X(1.05), s * .42, z0), (X(1.05), s * .42, z0 + .92), .12, by(18, 10, 6)) for s in (1, -1)]
    parts += [box("PIN BED", "gear", (.62, 1.7, .14), (X(1.05), 0, z0 + .07), .03)]
    parts += G.both(K.bitts((X(1.75), e(X(1.75)) - .42, z0), 6, 1.1, "gear")) + G.both(K.bitts((X(11.4), e(X(11.4)) - .45, z0), 0, 1.1, "gear")) + G.both(K.bitts((X(20.9), e(X(20.9)) - .75, z1), -28, 1.1, "gear"))
    parts += [box("SAFE WALL", "hull", (.05, 1.5, 1.25), (X(9.62), -g.b + 1.35, z0 + .62), .01), box("SAFE WALL", "timber", (.10, 1.4, 1.1), (X(9.56), -g.b + 1.35, z0 + .60), .01)] if g.b > 3.4 else []
    parts += G.anchor_gear((X(21.6), 0, z1), 0, .75) + G.capstan((X(10.2), -g.b + 1.35, z0), .85)
    if not light():
        parts += K.coil((X(3.0), -Y(2.1), z0 + .06), .42, 6, .05, "rope_new", 3) + K.coil((g.front + .75, Y(1.35), z1), .34, 6, .045, "rope", 5) + K.manhole((g.front + 1.55, -Y(.85), z1), .25, "deck") + K.manhole((X(11.8), Y(2.7), z0), .28, "deck")
        parts += F.vent((X(12.4), e(X(12.4)) - .55, z0), 1.0, .10, 180) + F.vent((X(12.4), .55 - e(X(12.4)), z0), 1.0, .10, 180) + F.vent((X(20.4), Y(2.4), z1), .8, .08, 180)
        parts += [q for y in (.0, .28, .56) for q in F.turned([cyl("GAS BOTTLE", ("grating", "crate_blue", "red")[int(y / .28 + .1)], (0, 0, 0), (0, 0, 1.35), .11, by(14, 8, 5), bevel=.03)], t=(g.step - .16, -Y(2.4) - y, z0))]
        parts += [box("STEP", "hull", (.05, .62, .92), (g.step - .03, -g.b + 1.1, z0 + 1.15), .01)] + F.ladder((g.step - .05, -g.b + 1.1, z0), (g.step - .05, -g.b + 1.1, z1 + .9), .42) + K.hydrant((X(12.5), -Y(1.5), z0), 180)
    if v.load == "yes":                                                                                      # what she takes along
        parts += _marker((X(4.3), -Y(1.4), z0 + .06)) + K.crate((X(5.9), Y(1.0), z0 + .06), 1.6, 1.1, .85, "crate_blue", "crate_blue", 4) + K.crate((X(5.9), -Y(2.9), z0 + .06), 1.2, .9, .7, "crate_tan", "crate_tan", 95)
        way = [(X(m), Y(y)) for m, y in ((2.3, .9), (3.0, 1.25), (3.6, 1.05), (4.3, 1.45), (4.6, 1.95), (4.1, 2.35), (3.4, 2.15), (2.7, 2.5))]
        parts += [G.chain((*p, z0 + .095), (*q, z0 + .095), .032, "gear") for p, q in zip(way, way[1:])]
    if v.tow == "out":
        a = [(X(10.3), .1, z0 + 1.3), (X(1.05), 0, z0 + .55), (g.x0 - .10, 0, z0 + .13)]
        parts += [tube("TOW WIRE", "gear", a, .030, by(10, 7, 4))] + G.drop_line(a[-1], (g.x0 - 16, 1.5, -.8), .030, .5)
    if v.people != "none":
        G.people(v, [(((X(9.75), Y(1.6), z0, 200),), "OPERATOR" if v.people == "tow" else "STANDING", 1.82, 0), (((X(3.2), Y(2.6), z0 + .06, 215), (X(6.9), -Y(.4), z0 + .06, 160)), "WALKING", 1.76, 1), (((X(21.2), Y(1.35), z1, -20),), "STANDING", 1.79, 3)], parts, z0)


def _marker(at):
    """A harbour buoy lying ready on deck: a round float, a mast with a topmark and a lamp."""
    x, y, z = at
    out = [cyl("BUOY", "yellow", (0, 0, .25), (0, 0, .95), .85, by(36, 20, 9), bevel=.10), cyl("BUOY", "gear", (0, 0, 0), (0, 0, .25), .45, by(24, 14, 7), r2=.80), cyl("BUOY MAST", "yellow", (0, 0, .95), (0, 0, 2.5), .20, by(16, 9, 5), r2=.10)]
    if not light():
        out += [cyl("BUOY LAMP", "white", (0, 0, 2.5), (0, 0, 2.72), .09, 12)] + [cyl("BUOY EYE", "steel", (s * .55, 0, .95), (s * .55, 0, 1.12), .06, 8) for s in (1, -1)]
        out += [F.outward(K.beam("TOPMARK", "yellow", (-.28, -.28 * s, 2.80), (.28, .28 * s, 3.25), .05, .05, .05, .05)) for s in (1, -1)]
    return K.boxed(F.turned(out, z=12, t=(x, y, z)))


def _house(v, g, parts, moves, lamps):
    a, c, w, z1, sill = g.back, g.front, g.w, g.fore, g.sill
    L = c - a
    half = [(c, w * .40), (c - .85, w * .86), (c - 1.5, w), (a + .55, w), (a, w - .45)]
    p, mv, r, T = G.bridge(half, z1, sill, sill + 1.42, .56, -.45, .34, "side", door_x=a + 1.45, panes=1.35, over=.10, fascia="funnel", slope=.50, helm=v.helm == "yes")
    parts += p
    moves.update(mv)
    # the exhausts: three pipes behind the house, bent aft, in a casing
    x = g.step + .33                                                                                       # (between the rail and the house)
    y = w - .95
    parts += [box("EXHAUST CASING", "house", (.46, 1.45, 1.75), (x, y, z1 + .87), .05)]
    for k in range(3):
        q = y - .45 + .45 * k
        parts += [tube("EXHAUST", "louvre", F._soft([(x, q, z1 + 1.5), (x, q, z1 + 3.55), (x - .35, q, z1 + 4.0)], .3), .13, by(18, 9, 6)), tube("EXHAUST", "dark", [(x - .27, q, z1 + 3.90), (x - .355, q, z1 + 4.007)], .115, by(16, 8, 6))]
    if not light():
        parts += [box("EXHAUST GUARD", "steel", (.44, 1.42, .03), (x, y, z1 + 1.95 + .28 * k), .006, seg=0) for k in range(4)]
        parts += K.cooler((c + .95, -.55 * w, z1), 0, .95, .72, .36)
    R = lambda q: K.rail(q, 1.0, step=1.25)                                                              # noqa: E731
    parts += R([(g.step + .06, -g.b + 1.5, z1), (g.step + .06, w - 1.78, z1)])
    parts += K.raft((a + 2.95, w + .84, z1 + .02), 0, l=1.25) if g.b - g.w > 1.65 else K.raft((c + 1.2, .0, z1 + .02), 90)
    if not light():
        parts += K.buoy((g.step + .03, .1 * w, z1 + .60), (-1, 0, 0), .32) + K.buoy((g.step + .03, -.75 * w, z1 + .60), (-1, 0, 0), .32)
    roof(parts, moves, lamps, a + .55, c - .75, w - .45, r, (a + 1.35, r - .02), min(7.6, .30 * g.L), side=a + 1.7, search=2, radars=2, floods=3, tow=3, down=v.mast == "down", domes=1)


def _rooms(v, g):
    a, c, w, z1, r = g.back, g.front, g.w, g.fore, g.sill + 1.9
    h = min(7.6, .30 * g.L)
    out = [(a - .5, c + .5, -w - .50, w + .50, z1, r), (g.step + .05, a, w - 1.75, w - .15, z1, z1 + 4.2)]
    out.append((a + .4, a + 2.9, -1.1, 1.1, r - .1, r + h + .8) if v.mast != "down" else (a + 1.35 - h - .6, a + 2.4, -1.1, 1.1, r - .7, r + 1.5))
    out += [(a - .3, c + .2, -w - .15, w + .15, r - .1, r + 1.0), aerial(a + .55, w - .45, r), (c + .3, c + 1.5, -.55 * w - .6, -.55 * w + .6, z1, z1 + .9), (g.step - .12, a, -w - .1, w + .1, z1, z1 + 1.1)]
    out.append((a + 2.0, a + 3.9, w + .45, w + 1.22, z1, z1 + 1.0) if g.b - g.w > 1.65 else (c + .5, c + 1.9, -.8, .8, z1, z1 + 1.0))
    return out


def _house_far(v, g):
    a, c, w, z1, s = g.back, g.front, g.w, g.fore, g.sill
    return slabs(("HOUSE", "house", a, c, w + .25, z1, s), ("GLASS BAND", "frame", a + .05, c - .05, w, s, s + 1.45), ("ROOF", "funnel", a, c + .1, w + .1, s + 1.45, s + 1.85), ("MAST", "house", a + 1.25, a + 1.5, .1, s + 1.8, s + 1.8 + min(7.6, .30 * g.L)), ("EXHAUST", "louvre", a - .9, a - .6, (w - 1.5, w - .5), z1, z1 + 3.9))


def INDOORS(v):
    g = Sea(v.length, v.beam, v.depth, v.draught)
    return [(d, y, g.sill + 1.25 - g.stand, 80) for d in (-1.3, 1.3) for y in (-.9, .9)]


SHIPS = (22, 40)
MODULES = (
    hull("tug_sea_hull", "Raised fore body, low after deck with a roller", Sea, _gear, lambda g, f: (g.x0 - .45, -g.x0 + .45, g.b + .46, g.nose + .1, g.T + .02), ships=SHIPS,
         far=lambda v, g: slabs(("BULWARK", "hull", g.X(.3), g.X(12.5), (g.b - .2, g.b - .05), g.main, g.tail), ("BULWARK", "hull", g.X(.3), g.X(12.5), (.05 - g.b, .2 - g.b), g.main, g.tail), ("WINCH", "gear", g.X(10.6), g.X(12.2), 1.4, g.main, g.main + 1.6)),
         name=lambda g: (g.X(21.2), g.top(g.X(21.2)) - 2.15), stern=lambda g: (0, g.main - .95), size=.36, port=.15, limits=(125000, 48000, 5600),
         fields=(pick("fender", "Along the side", (("tyres", "Tyres all round"), ("strip", "Rubber strip", .4))), pick("winch", "Winch", (("double", "Towing and anchor drum"), ("single", "Towing drum", .5))), pick("load", "On the after deck", (("yes", "A buoy, chain, boxes"), ("no", "Nothing", .7))),
                 pick("tow", "Towing wire", (("in", "On the drum"), ("out", "Out over the stern", 0))), pick("people", "People on deck", (("crew", "At their work"), ("tow", "At a tow", 0), ("none", "Nobody", .5))))),
    house("tug_sea_house", "Wheelhouse on the fore body, coloured roof", Sea, _house, lambda g: (g.back, g.front), _rooms, lambda g: 16 * g.k, lambda g: (g.front - 1.0, g.sill + .75), ships=SHIPS, far=_house_far, limits=(90000, 38000, 3600),
          fields=(pick("mast", "Mast", (("up", "Upright"), ("down", "Laid down aft", .1)), "House"), pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .5)), "House"))),
)
