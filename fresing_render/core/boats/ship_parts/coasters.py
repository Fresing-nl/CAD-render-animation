"""Three coasters (task 0892e): the low one for rivers and the sea, whose bridge comes down and whose masts lie flat; the box with her house aft and a gantry over eleven hatches; the wide, high one with an
upright bow and a ringed screw. One long hold in each – a real opening under pontoon covers. Measured in makers' drawings of 87 to 90 m and mixed; no yard's ship. Longer = more hatches."""
import dataclasses
import math

import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G, hull as H
from ..boat_kit import box, by, cyl, light
from ..harbour_kit import Drawn
from ..model import Move
from ..ship_frame import Drive, Field, Option
from ...vehicles.kit import rounded, tube
from . import _offshore as O, coaster_gear as D
from ._harbour import hull, pick, slabs

E = np.array


def spread(n, stern, bow):
    """n + 1 shares of her length, close together where her side bends: round the stern (its share of her length) and round the bow."""
    a, c = max(2, int(n * .22)), max(3, int(n * .42))
    t, q = np.linspace(0, math.pi / 2, a + 1), np.linspace(math.pi / 2, 0, c + 1)
    m = np.linspace(0, 1, n - a - c + 1)
    m = stern + (1 - bow - stern) * (.75 * (1 - np.cos(math.pi * m)) / 2 + .25 * m)
    return np.concatenate([stern * (1 - np.cos(t)), m[1:-1], 1 - bow * (1 - np.cos(q))])


def _within(M, side, fore, aft):
    """All that lies this far inside her plating, open at the top."""
    M = M.translate([0, side, 0]) ^ M.translate([0, -side, 0]) ^ M.translate([-fore, 0, 0]) ^ M.translate([aft, 0, 0])
    return M + M.translate([0, 0, .06])


class Hulk(Drawn):
    """Her hull with the sheer cut into it, the decks sunk behind their bulwarks; the hold is cut out only where she is drawn, not where she is weighed."""
    def __init__(self, g):
        self.g = g
        decks = ((-99, g.poop), (g.h0 - .55, g.main), (g.h1 + .30, g.fore))
        super().__init__(g.shape(), g.D, g.T, decks, (g.h0, g.h1), g.spots(), None, 1.0)

    def solid(self, fine):
        g = self.g
        n = 10 if fine[1] < 20 else 30 if fine[1] < 60 else 40 if fine[1] < 150 else 92
        M = G.closed((dataclasses.replace(self.shape, up=()) if fine[1] < 20 else self.shape).rows(spread(n, *g.ends), 1 if fine[1] < 20 else 4 if fine[1] < 60 else None if fine[1] < 150 else 8))
        full, over = M, g.sheer
        M = M - H.side_prism([*over, (over[-1][0] + 9, over[-1][1]), (over[-1][0] + 9, 60), (over[0][0] - 9, 60), (over[0][0] - 9, over[0][1])], -99, 99)
        if fine[1] < 20:                                                                                # far away: up to the edge of her sides, nothing hollow
            return M
        inner = _within(full, .13, .30, .22)
        self.core = _within(full, .22, .24, .22)
        for a, b, z in ((-99, g.h0 - .55, g.poop), (g.h0 - .55, g.h1 + .30, g.main), (g.h1 + .30, g.x1 - .55, g.fore)):
            M = M - (inner ^ G.S.box((a, b), (-99, 99), (z, 60)))
        return M + g.skeg(fine)

    def hold(self, M):
        g = self.g
        if light():
            return M
        inner = M.translate([0, .9, 0]) ^ M.translate([0, -.9, 0])
        inner = inner + inner.translate([0, 0, 3.0])
        return M - (inner ^ G.S.box((g.h0, g.h1), (-g.hw, g.hw), (g.floor, 60)))

    def skin(self, M, angle=28.0):
        g = self.g
        if M.num_tri() < 700:
            return H.faces(M, "HULL", lambda c, n: np.where((n[:, 2] > .85) & (c[:, 2] > 0), "deck", "hull").astype(object), angle)
        M = O.cut_in(self, self.hold(M), g.holes(self))

        def sort(c, n):
            k = np.where((n[:, 2] > .85) & (c[:, 2] > g.main - .06) & ((c[:, 2] < g.edge_at(c[:, 0]) - .15) | (np.abs(c[:, 2] - g.main) < .03)), "deck", "hull").astype(object)
            k[(np.abs(c[:, 1]) < g.hw + .01) & (c[:, 0] > g.h0 - .01) & (c[:, 0] < g.h1 + .01) & (c[:, 2] < g.main - .03) & (c[:, 2] > g.floor - .05)] = "crate"
            return k
        if light():
            return H.faces(M, "HULL", sort, angle)
        out = []
        for P in g.white():                                                                              # the white edge is a piece of the plate itself
            W = H.side_prism(P, -99, 99) - self.core
            out += H.faces(M ^ W, "HULL EDGE", lambda c, n: np.full(len(c), "white", object), angle)
            M = M - W
        return H.faces(M, "HULL", sort, angle) + out


class Coaster:
    """``P`` = her numbers in metres from the stern and over the water line of the ship she is drawn from (``P["base"]`` = length, beam, height of her side amidships over the water). The aft and
    fore parts keep their length, the hold between them grows by whole hatches."""
    def __init__(self, L, B, D_, T):
        P = self.P
        self.L, self.B, self.D, self.T = L, B, D_, T
        self.L0, b0, self.up = P["base"]
        self.x0, self.x1 = -L / 2 + .02, L / 2 - .02
        self.b = B / 2 - .01
        self.kb = self.b / (b0 / 2 - .01)
        self.main = D_ - T
        self.k = min(1.0, L / self.L0) if L < self.L0 else 1.0
        self.ha, self.hf = P["hold"]
        self.h0, self.h1 = self.X(self.ha), self.X(self.hf)
        self.hw = P["hw"] * self.kb
        self.n = max(5, int(round((self.h1 - self.h0) / P["pitch"])))
        self.floor = -T + 1.0
        z = lambda q: self.main + q                                                                      # noqa: E731
        self.poop, self.fore, self.top = z(P["poop"]), z(P["fore"]), z(P["top"])
        self.stand = self.poop
        self.coam, self.lid = z(P["coam"]), P["lid"]
        self.sheer = [(self.X(m), z(q)) for m, q in P["sheer"]]
        self.r = P["r"]

    def X(self, m):
        """Metres from the stern of the ship she is drawn from → x now."""
        a, c = self.ha * self.k, (self.L0 - self.hf) * self.k
        if m <= self.ha:
            return self.x0 + m * self.k
        if m >= self.hf:
            return self.x1 - (self.L0 - m) * self.k
        return self.x0 + a + (m - self.ha) / (self.hf - self.ha) * (self.L - .04 - a - c)

    def Y(self, m):
        return m * self.kb

    def edge_at(self, x):
        return np.interp(x, [q[0] for q in self.sheer], [q[1] for q in self.sheer])

    def edge_z(self, x):
        return float(self.edge_at(x))

    def shape(self):
        P, b, T, x0, x1, L, k = self.P, self.b, self.T, self.x0, self.x1, self.x1 - self.x0, self.k
        top = max(q[1] for q in self.sheer) + .02
        (w0, la, pa), (lf, n, q) = P["stern"], P["bow"]
        la, lf, lw = la * k, lf * k, P["entry"] * k

        def aft(u):
            t = np.clip(1 - np.asarray(u, float) * L / la, 0, 1)
            return b * (w0 + (1 - w0) * (1 - t ** pa) ** (1 / pa))

        def half(u):
            t = np.clip(1 - (1 - np.asarray(u, float)) * L / lf, 0, 1)
            return np.minimum(aft(u), b * (1 - t ** n) ** (1 / q))
        over, run = P["over"], P["run"] * k

        fd, fk = E(P["foot"], float).T                                                                   # her keel rounds up into the stem

        def keel(u):
            t = np.clip(1 - np.asarray(u, float) * L / run, 0, 1)
            foot = H.curve(fd, fk * T / P["draught"], np.clip(fd[0] + (1 - np.asarray(u, float)) * (L / k - fd[0]), fd[0], fd[-1]))
            return np.maximum(foot, -T + (T + over) * (.12 * t + .88 * t ** 1.7) * O.ease(np.clip(t * 6, 0, 1)))

        def chine(u):
            u = np.asarray(u, float)
            t = np.clip(1 - (1 - u) * L / lw, 0, 1)
            s = np.clip(1 - u * L / run, 0, 1)
            y = .975 * aft(u) * (1 - .30 * s ** 2) * (1 - t ** P["fine"])
            low = -T + (keel(u) + T) * (u < .5)
            return y, np.maximum(low + .03 * T + P["vee"] * T * t ** 2 + .10 * s * T, keel(u) + .03 * T)
        az, ax = E(P["transom"], float).T
        self.ends = la / L, lf / L
        k1 = float(keel(1.0))
        line = O.Tall(keel, chine, lambda u: (half(u), top + 0 * np.asarray(u, float)), lambda s: float(x0 + k * np.interp(float(s), (az - az[0]) / (az[-1] - az[0]), ax)),
                    lambda s: self.stem(k1 + float(s) * (top - k1)), .22, .10, 5, (.12, .3, .5, .66, .74, .82), .34)
        self.keel = keel
        return line

    def stem(self, z):
        """Where her stem lies at height ``z``."""
        P = self.P
        fz, fx = E(P["stem"], float).T
        fz = np.where(fz < 0, fz * self.T / P["draught"], fz * (self.main / self.up if fz.max() else 1))
        return float(self.x1 - self.k * H.curve(fz, fx, [max(fz[0], z)])[0])

    def spots(self):
        P = self.P
        x, r = P["screw"]
        r = min(r, .36 * self.T)
        x, z = self.X(x), -self.T + P["hub"] * r
        u = (x - 1.45 * r - self.x0) / (self.x1 - self.x0)
        return {"prop": ((x, 0.0, z, r, (self.shape(), float(self.keel(u)))[1]),)}

    def skeg(self, fine):
        """The fin of plate in the middle that carries the shaft: thin at the screw, lost in her bottom forward."""
        import manifold3d as m3
        x, _y, z, r, top = self.spots()["prop"][0]
        a, c = x + .55 * r, self.X(self.P["run"] * .92)
        pts = [(a, s * w, q) for s in (1, -1) for w, q in ((.10, -self.T), (.20, z), (.55, top + .9))] + [(c, s * w, q) for s in (1, -1) for w, q in ((.9, -self.T), (1.5, -self.T + 1.6))]
        return m3.Manifold.hull_points(E(pts))

    def holes(self, f):
        """What is cut into her side: anchor pockets, fairleads through the bulwark, freeing ports, port holes, the bow thruster's tunnel."""
        P = self.P
        out = [(self.X(m), self.main + q, *rest) for m, q, *rest in P["holes"]]
        if not light():
            for a, c, z in ((4.2, self.ha - 3.2, self.poop), (self.hf + 2.0, self.hf + 6.5, self.fore)):
                n = max(2, int((c - a) * self.k / 3.2))
                out += [(self.X(m), z + .30, .95, .30, .14, "through", .8) for m in np.linspace(a, c, n)]
        return out

    def white(self):
        """The bands of white along her raised edges, as outlines (x, z) seen from the side: broad where the edge slopes."""
        out = []
        for a, c in self.P["white"]:
            q = [self.X(a), *(x for x, _z in self.sheer if self.X(a) + .1 < x < self.X(c) - .1), self.X(c)]
            up = [(x, self.edge_z(x)) for x in q]
            low, n = [], len(up)
            for i, (x, z) in enumerate(up):
                d = [math.atan2(up[j + 1][1] - up[j][1], up[j + 1][0] - up[j][0]) for j in (i - 1, i) if 0 <= j < n - 1]
                w = [.20 if abs(t) < .3 else .62 for t in d]
                if len(d) == 1:
                    low.append((x + (w[0] * math.sin(d[0]) if abs(d[0]) > .3 else 0), z - w[0] * math.cos(d[0])))
                else:                                                                                    # where the two inner lines meet
                    (ta, tb), (wa, wb) = d, w
                    A = E([[-math.sin(ta), math.cos(ta)], [-math.sin(tb), math.cos(tb)]])
                    low.append((x + np.linalg.solve(A, [-wa, -wb])[0], z + np.linalg.solve(A, [-wa, -wb])[1]) if abs(ta - tb) > .02 else (x, z - wa))
            out.append([*low, *((x, z + .5) for x, z in up[::-1])])
        return out

    def form(self):
        return Hulk(self)


# --------------------------------------------------------------------------------------------- the hull and all on her deck
def _rims(g, f):
    """Thick round edges in the fairleads through her bulwark, so a rope does not chafe."""
    out = []
    for x, z, w, h, r, kind, *_ in (q for q in g.holes(f) if len(q) > 5 and q[5] == "through"):
        for s in (1, -1):
            q = O.on_side(f, x, z, s, w, h)
            out.append(tube("FAIRLEAD RIM", "hull", q.space(rounded([(0, 0), (w, 0), (w, h), (0, h)], r, by(4, 2, 1)), .0), .035, by(6, 4, 4), closed=True))
    return out


def _hold(v, g, f, parts, moves):
    n, x = g.n, np.linspace(g.h0, g.h1, g.n + 1)
    w, l, t = g.hw + .22, x[1] - x[0], g.lid
    open_ = {"none": (), "one": (n // 2,), "two": (n // 2 - 2, n // 2)}[v.hatches]
    side = min(.85, g.b - g.hw - .32)
    parts += D.coaming(g.h0, g.h1, g.hw, g.main, g.coam, max(.27, side), room=lambda x: f.side(x, g.main + .05) - g.hw)
    for k in range(n):
        if k not in open_ and k != 0:
            parts += [p.moved(t=((x[k] + x[k + 1]) / 2, 0, g.coam)) for p in D.cover(l - .02, w, t, k % 3 == 1)]
    up = t + .28
    tall, gw = g.P["gantry"], w + .22
    at = 0 if not open_ else open_[-1] + 1                                                                  # the gantry stands over the cover it carries
    gx = (x[at] + x[at + 1]) / 2
    if not open_:
        parts += [p.moved(t=(gx, 0, g.coam)) for p in D.cover(l - .02, w, t, node="hatch")]
        lift = t
    else:
        parts += [p.moved(t=((x[0] + x[1]) / 2, 0, g.coam)) for p in D.cover(l - .02, w, t)]
        parts += [p.moved(t=(gx, 0, g.coam + up)) for p in D.cover(l - .02, w, t, node="hatch")]
        lift = t + up
        if len(open_) > 1:                                                                               # the other one lies on its neighbour, on four blocks
            c = (x[open_[0] - 1] + x[open_[0]]) / 2
            parts += [p.moved(t=(c, 0, g.coam + t + .12)) for p in D.cover(l - .02, w, t)] + [box("BEARER", "timber", (.3, .3, .13), (c + a * l * .35, b * w * .8, g.coam + t + .06), 0, seg=0) for a in (1, -1) for b in (1, -1)]
    parts += [p.moved(t=(gx, 0, 0)) for p in D.gantry(gw, g.coam + .02, tall, 2.62, lift - .55, "house" if tall < 3 else "gear", tall=tall > 3)]
    moves["gantry"] = Move((gx, 0, g.coam), (1, 0, 0), "slide", x[0] + l / 2 - gx, x[-1] - l / 2 - gx, title="Hatch gantry")
    moves["hatch"] = Move((gx, 0, g.coam), (0, 0, 1), "slide", -up if open_ else 0.0, .15 if open_ else up, on="gantry", title="Hatch cover, up")
    for k in open_:
        parts += D.in_hold(v.cargo, x[k] + .1, x[k + 1] - .1, g.hw - .35, g.floor, g.coam - .6)


def _deck(v, g, f, parts, moves, lamps):
    P, X = g.P, g.X
    _hold(v, g, f, parts, moves)
    parts += O.glazed(f, g.holes(f))
    m, q = P["anchor"]
    parts += D.anchor_in(f, X(m), g.main + q, .95, P["anchor_in"])
    e = lambda x, d: f.edge(x) - d                                                                       # noqa: E731
    za, zf = g.poop, g.fore
    # rubbing bars on her side, slanting, where she lies against quays; a cap on the bulwarks
    if not light():
        parts += _rims(g, f)
        for (m0, q0), (m1, q1) in P["bars"]:
            t = np.linspace(0, 1, by(12, 7, 3))
            for s in (1, -1):
                A = E([(X(m0 + (m1 - m0) * u), 0, g.main + q0 + (q1 - q0) * u) for u in t])
                A[:, 1] = [s * (f.side(a[0], a[2]) + .035) for a in A]
                parts.append(tube("RUBBING BAR", "hull", A, .075, by(10, 6, 4)))
        for m0, m1 in P["caps"]:
            fore, end = m0 > 5, g.stem(g.edge_z(g.x1))
            t = np.linspace(0, 1, by(34, 18, 6))
            x = X(m0) + (min(X(m1), end - .2) - X(m0)) * (np.sin(t * math.pi / 2) if fore else 1 - np.cos(t * math.pi / 2))
            A = E([(a, max(0, f.side(a, g.edge_z(a) - .02) - .065), g.edge_z(a) + .005) for a in x])
            if fore:                                                                                     # round the stem
                A = np.concatenate([A, [(end - .07, 0, g.edge_z(g.x1) + .005)]])
            if not fore:
                A = np.concatenate([[(A[0, 0], y, A[0, 2]) for y in np.linspace(0, A[0, 1], 5)[:-1]], A])
            parts += G.both([tube("BULWARK CAP", "white" if m0 > 5 else "hull", A, .085, by(10, 7, 4))])
        for a, c, z in ((X(1.5), g.h0 - 1.2, za), (g.h1 + 1.2, X(P["base"][0] - 4.5), zf)):
            for x in np.arange(a, c, 1.35):
                h = g.edge_z(x) - z - .10
                y = f.side(x, z + .1) - .15
                if h > .45:
                    parts += [q_ for s in (1, -1) for q_ in K.stay((x, s * y, z), h, .34, (0, -s, 0), 0.0, mat="hull")]
    # poop: mooring gear, vents, store hatch
    for m in P["bitts_aft"]:
        parts += G.both(K.bitts((X(m), e(X(m), .75), za), 0, 1.35, "gear"))
    parts += G.both(G.tow_winch((X(P["winch_aft"]), g.Y(P["winch_y"]), za), .62, .24, 1, 180, line="rope_new"))
    if not light():
        parts += G.both(G.roller((X(1.2), 1.5, za + .15), (X(1.2), 2.0, za + .15), .11)) + G.both(K.mushroom((X(1.6), g.Y(3.2), za), .20, .75, "house"))
        parts += K.hatch((X(3.2), -.9, za), .9, .9, .45, 0, "house") + K.coil((X(2.6), g.Y(2.0), za), .46, 6, .055, "rope_new", 3) + K.coil((X(5.0), -g.Y(3.5), za), .42, 6, .05, "rope", 8) + D.flag(X(P["caps"][0][0]) + .06, g.edge_z(X(1.0)) + .05)
        parts += K.hydrant((g.h0 - 1.6, -g.Y(2.2), za), 0) + K.cabinet((g.h0 - 1.75, g.Y(2.4), za), (1, 0, 0)) + [box("LOCKER", "house", (.8, 1.6, 1.0), (g.h0 - 1.1, s * g.Y(3.6), za + .5), .03) for s in (1, -1)]
    # forecastle: windlass, warping, breakwater, hatch, vents, mast
    fx = g.h1
    parts += D.windlass((X(P["windlass"]), 0, zf), min(1.0, (f.edge(X(P["windlass"])) - .5) / 2.6)) + G.both(K.bitts((X(P["bitts_fore"][0]), e(X(P["bitts_fore"][0]), .85), zf), -14, 1.3, "gear")) + G.both(K.bitts((X(P["bitts_fore"][1]), e(X(P["bitts_fore"][1]), .8), zf), -48, 1.2, "gear"))
    parts += [tube("ANCHOR CHAIN", "gear", [(X(P["windlass"]) + .1, s * .82, zf + 1.12), (X(P["windlass"]) + 1.5, s * .95, zf + .30), (X(P["windlass"]) + 2.0, s * 1.2, zf + .02)], .055, by(8, 6, 4)) for s in (1, -1)]
    if P["ears"]:
        parts += D.breakwater(X(P["water"]), zf, min(e(X(P["water"]), .55), 4.7), 1.15, P["ears"])
    if not light():
        parts += [cyl("HAWSE COVER", "gear", (X(P["windlass"]) + 2.05, s * 1.22, zf), (X(P["windlass"]) + 2.05, s * 1.22, zf + .14), .32) for s in (1, -1)]
        parts += K.hatch((fx + 2.0, g.Y(1.9), zf), 1.0, 1.0, .5, 0, "house") + G.both(K.mushroom((fx + 1.4, g.Y(3.3), zf), .22, .8, "house")) + K.coil((X(P["windlass"]) - 1.6, -g.Y(2.1), zf), .44, 6, .055, "rope_new", 5) + G.both(G.capstan((X(P["windlass"]) - 1.5, g.Y(3.3), zf), .9))
        parts += K.cabinet((fx + .75, -g.Y(1.2), zf), (1, 0, 0)) + [box("STORE BOX", "house", (.9, 1.7, 1.1), (fx + 1.1, -g.Y(2.8), zf + .55), .03)]
        # steps from the side deck up to the forecastle, from the poop down
        for s in (1, -1):
            for a, z0, z1, d in ((fx + .25, g.main, zf, 1), (g.h0 - .50, g.main, za, -1)):
                w = min(f.side(a, z0 + .1), f.side(a - d * (z1 - z0) * .75, z0 + .1)) - g.hw
                y = s * (g.hw + .12 + (w - .25) / 2)
                if z1 - z0 > .3 and w > .62:
                    parts += K.stairs((a - d * (z1 - z0) * .75, y, z0), (a, y, z1), min(.62, w - .32), max(2, int((z1 - z0) / .24)), "gear", rails=False)
        parts += K.rail([(fx + .42, -g.hw + .2, zf), (fx + .42, g.hw - .2, zf)], 1.0, step=1.5)
        parts += K.rail([(g.h0 - .68, -g.hw + .2, za), (g.h0 - .68, g.hw - .2, za)], 1.0, step=1.5)
        # rail along the side deck, outside the coaming
        a, c = g.X(P["open"][0]), g.X(P["open"][1])
        parts += G.both(K.rail([(a, e(a, .12), g.main), ((a + c) / 2, e((a + c) / 2, .12), g.main), (c, e(c, .12), g.main)], 1.0, (.5,), 2.3, .020, feet=False))
        for x in np.linspace(a + 3, c - 3, max(3, int((c - a) / 14))):
            parts += [q_ for s in (1, -1) for q_ in ([box("ROLLER BED", "gear", (.9, .34, .08), (x, s * e(x, .28), g.main + .04), .01), cyl("BOLLARD", "gear", (x - .2, s * e(x, .28), g.main), (x - .2, s * e(x, .28), g.main + .42), .10), cyl("BOLLARD", "gear", (x + .2, s * e(x, .28), g.main), (x + .2, s * e(x, .28), g.main + .42), .10)])]
        parts += F.ladder((g.X(P["open"][0]) + 2.2, -g.b - .05, .25), (g.X(P["open"][0]) + 2.2, -g.b - .05, g.main + .08), .42) if g.main > .7 else []
    p, mv, at = D.mast_down("foremast", (X(P["foremast"]), 0, zf), P["fore_high"], P["mast"], angle=88 if v.foremast == "down" else 0.0, title="Fore mast", down=90, r=P["mast_r"])
    parts += p
    moves.update(mv)
    lamps.append(F.nav(parts, "masthead_fore", "masthead", at(.93, .16)))
    if v.people != "none":
        G.people(v, [(((X(P["windlass"]) - 1.7, .3, zf, 10),), "STANDING", 1.80, 0), (((g.h0 - 1.6, .7, za, 20),), "OPERATOR", 1.77, 2), (((g.X((P["open"][0] + P["open"][1]) / 2), -(g.hw + (g.b - g.hw) / 2 + .1), g.main, 0),), "WALKING", 1.82, 1)], parts, za)


def _far(v, g):
    n = g.coam + g.lid
    return slabs(("COAMING", GREY, g.h0, g.h1, g.hw + .1, g.main, g.coam), ("HATCHES", "crate", g.h0, g.h1, g.hw + .2, g.coam, n), ("GANTRY", "gear", g.h0 + 1.5, g.h0 + 3.9, g.hw + .4, n + g.P["gantry"] - 1.2, n + g.P["gantry"] - .6))


GREY = D.GREY


# --------------------------------------------------------------------------------------------- the three
class Low(Coaster):
    P = dict(base=(88.77, 11.30, 1.05), hold=(18.1, 77.4), hw=4.65, pitch=6.57, lid=.42, poop=1.42, fore=2.43, coam=2.11, gantry=2.60, draught=4.35,
             sheer=((0, 2.43), (16.2, 2.43), (17.2, 1.75), (31.0, 1.75), (32.4, 0), (75.0, 0), (77.4, 2.75), (79.6, 3.62), (88.77, 3.88)), top=3.88,
             stern=(.80, 6.0, 2.2), bow=(12.0, 2.0, 2.0), entry=19.0, fine=2.4, name=1.25, marks=10.2, vee=.40, over=-.95, run=25.0, foot=((4.1, -2.2), (5.2, -3.6), (7.4, -4.30), (9.4, -4.35)), stem=((-2.2, 4.1), (0, 2.0), (3.6, .0), (4.95, 0)), transom=((0, 0), (1, 1.0)),
             screw=(4.5, 1.22), hub=1.12, over_screw=1.22, r=1.2,
             holes=((85.4, .55, 1.45, 1.6, .15, "dark", .55), *((m, .55, .42, .42, .20) for m in (4.8, 7.2, 9.1, 11.2, 13.6)), (2.6, 1.85, .55, .42, .2, "through", .8), (86.6, 3.05, .55, .45, .22, "through", .9), (79.6, -3.2, 1.3, 1.3, .64, "dark", .8)),
             white=((16.4, 32.4), (75.0, 88.9)), caps=((.98, 16.0), (79.7, 88.45)), anchor=(85.4, .55), anchor_in=.44, bars=(((15.0, 1.2), (17.0, -.8)), ((17.2, 1.2), (19.2, -.8)), ((72.4, -.7), (74.4, -.1)), ((74.6, -.8), (77.0, 1.4))),
             bitts_aft=(2.9, 9.4), winch_aft=4.6, winch_y=2.0, windlass=82.0, bitts_fore=(79.9, 84.6), water=79.4, ears=0, open=(33.0, 74.6), foremast=79.8, fore_high=8.9, mast_r=.12, mast="house")

    def __init__(self, *a):
        super().__init__(*a)
        self.back, self.front = self.X(11.0), self.X(16.4)
        self.block = self.poop + 2.84
        self.sill = self.block + 1.06
        self.w = self.Y(5.05)


class Straight(Coaster):
    P = dict(base=(89.75, 12.50, 1.52), hold=(16.7, 79.5), hw=5.05, pitch=5.7, lid=.50, poop=1.10, fore=2.04, coam=2.24, gantry=4.6, draught=5.48,
             sheer=((0, 2.15), (20.9, 2.15), (24.3, 0), (73.5, 0), (75.9, 2.15), (77.2, 2.80), (89.75, 3.15)), top=3.15,
             stern=(.55, 11.0, 2.0), bow=(11.0, 2.0, 2.0), entry=19.0, fine=2.4, name=.95, marks=8.4, vee=.38, over=-.35, run=26.0, foot=((3.5, -3.4), (4.4, -4.7), (6.2, -5.43), (8.2, -5.48)), stem=((-3.4, 3.5), (0, 1.65), (3.4, .05), (4.7, 0)), transom=((0, 0), (1, .85)),
             screw=(5.1, 1.30), hub=1.10, over_screw=1.25, r=1.3,
             holes=((87.0, .15, 1.6, 1.2, .15, "dark", .55), *((m, .05, .40, .40, .19) for m in (5.0, 6.2, 10.4, 12.8, 14.6)), (2.2, 1.62, .60, .45, .22, "through", .8), (8.5, 1.62, .60, .45, .22, "through", .8), (84.3, 2.55, .6, .45, .22, "through", .8), (82.0, -4.2, 1.25, 1.25, .62, "dark", .8)),
             white=((20.2, 24.3), (73.5, 89.9)), caps=((.86, 20.4), (77.4, 89.55)), anchor=(87.0, .15), anchor_in=.20, bars=(((15.6, 1.3), (17.2, -1.2)), ((17.6, 1.3), (19.2, -1.2)), ((72.0, -1.1), (73.2, -.1)), ((74.0, -1.1), (76.6, 1.5))),
             bitts_aft=(2.6, 15.0), winch_aft=2.6, winch_y=3.2, windlass=84.0, bitts_fore=(81.2, 86.0), water=81.0, ears=3.0, open=(24.6, 73.2), foremast=82.9, fore_high=11.5, mast_r=.21, mast="gear")

    def __init__(self, *a):
        super().__init__(*a)
        X = self.X
        self.back, self.front = X(4.6), X(14.2)
        self.z1, self.z2 = self.poop + 2.62, self.poop + 7.0
        self.sill = self.z2 + .94
        self.w = self.Y(4.75)


class Wide(Coaster):
    P = dict(base=(86.60, 15.20, 2.20), hold=(16.2, 76.5), hw=6.30, pitch=6.70, lid=.42, poop=.60, fore=1.95, coam=1.82, gantry=4.6, draught=6.55,
             sheer=((0, 1.65), (15.7, 1.65), (16.1, 0), (69.3, 0), (71.4, 2.65), (72.2, 3.15), (86.6, 3.00)), top=3.15,
             stern=(.55, 14.0, 2.0), bow=(14.5, 2.5, 1.0), entry=22.0, fine=2.3, name=.70, marks=8.2, vee=.42, over=-2.0, run=26.0, foot=((.12, -3.0), (.45, -4.6), (1.6, -6.1), (3.4, -6.50), (5.2, -6.55)), stem=((-3.0, .12), (0, 0), (5.5, .42)), transom=((0, 0), (1, 0)),
             screw=(4.7, 1.75), hub=1.10, over_screw=1.16, r=1.75,
             holes=((83.4, -.75, 1.5, 1.3, .15, "dark", .55), *((m, -.95, .40, .40, .19) for m in (7.0, 9.4, 12.2, 14.6)), (1.1, 1.12, .60, .45, .22, "through", .8), (7.9, 1.12, .60, .45, .22, "through", .8), (81.6, 2.5, .6, .45, .22, "through", .8), (79.2, -5.0, 1.3, 1.3, .64, "dark", .8)),
             white=((69.3, 86.7),), caps=((.10, 15.6), (72.4, 86.45)), anchor=(83.4, -.75), anchor_in=.20, bars=(((66.6, -1.8), (67.9, -.2)), ((69.0, -1.8), (71.4, 1.2)),),
             bitts_aft=(2.2, 13.8), winch_aft=2.4, winch_y=3.25, windlass=81.0, bitts_fore=(79.4, 83.0), water=78.7, ears=3.2, open=(16.6, 68.8), foremast=78.0, fore_high=10.95, mast_r=.20, mast="gear")

    def __init__(self, *a):
        super().__init__(*a)
        X = self.X
        self.back, self.front = X(6.6), X(12.8)
        self.z1, self.z2 = self.poop + 2.80, self.poop + 5.60
        self.sill = self.z2 + 1.08
        self.w = self.Y(6.0)


# --------------------------------------------------------------------------------------------- modules
HATCHES = pick("hatches", "Hatches", (("none", "All shut"), ("one", "One open", .5), ("two", "Two open", .3)))
CARGO = pick("cargo", "In the open hold", (("coils", "Steel coils"), ("bags", "Big bags"), ("grain", "Grain"), ("timber", "Sawn wood")))
FOREMAST = pick("foremast", "Mast on the forecastle", (("up", "Upright"), ("down", "Laid down", 0)))
PEOPLE = pick("people", "People on deck", (("crew", "At their work"), ("none", "Nobody", .5)))
SHIPS = (70, 125)


def _hull(i, label, cls):
    def extent(g, f):
        return g.x0 - .5, g.x1 + .1, g.b + .12, max(g.fore + g.P["fore_high"] + 1.4, g.coam + g.P["gantry"] + 1.6), g.T + .02
    return hull(i, label, cls, _deck, extent, ships=SHIPS, limits=(118000, 46000, 4700), far=_far, name=lambda g: (g.X(g.L0 - (8.6 if cls is not Wide else 9.8)), g.main + g.P["name"]), stern=lambda g: (0, g.main + .35), size=.62, port=.28,
                marks=(lambda g: g.x1 - 3.4 * g.k - 2.2, lambda g: g.X(g.P["marks"])), fields=(HATCHES, CARGO, FOREMAST, PEOPLE))


MODULES = (
    _hull("coaster_low_hull", "Low side, raised ends, one long hold", Low), _hull("coaster_box_hull", "Straight side, one long hold", Straight), _hull("coaster_wide_hull", "High side, upright bow", Wide),
    Drive("coaster_screw", "One screw, a rudder behind it", D.screw, ships=SHIPS, weight=0, asks=("spots", "draught"), what="prop", count=lambda v: 1, rooms=D.screw_rooms, mass=lambda v: 3.0 * sum(q[3] ** 2.6 for q in v.spots) + .1, high=lambda v: .01, limits=(6000, 2800, 460),
          fields=(Field("ring", "It turns", (Option("open", "Free"), Option("ring", "In a ring", .5)), True, "Drive"),)),
)
