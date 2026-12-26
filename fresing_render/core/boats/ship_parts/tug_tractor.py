"""Tractor tug (task 0892d): her two pods stand ahead of the middle and pull her, a big fin aft holds her straight; she works over her stern, so the heavy rubber, the winch and the
bitts are there. Oval seen from above, her rubber sweeps up to both ends, the wheelhouse in the middle has panes all round."""
import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G
from ..boat_kit import box, by, cyl, light
from ..harbour_kit import Drawn, Shape
from ...vehicles.kit import tube
from ._harbour import aerial, house, hull, pick, roof, slabs
from .tug_pods import C

E = np.array


class Tractor:
    """Drawn at 24.7 x 13.1 m; ``X(m)`` = metres from her stern then → x now."""
    def __init__(self, L, B, D, T):
        self.L, self.B, self.D, self.T = L, B, D, T
        self.l, self.b = L - .90, B / 2 - .36
        self.x0 = -self.l / 2 + .06
        self.k, self.kb = self.l / 23.83, self.b / 6.21
        self.main = D - T
        self.up = self.main + 2.85                                        # the deck on the house
        self.back, self.front = self.X(8.7), self.X(17.0)
        self.w = min(4.50 * self.kb, self.b - 1.45)
        self.mid = self.X(13.1)

    def X(self, m):
        return self.x0 + m * self.k

    def Y(self, m):
        return m * self.kb

    def sheer(self, x):
        """How much the rubber at deck level sweeps up towards both ends."""
        t = (np.asarray(x, float) - self.X(12.8)) / (.5 * self.l)
        return np.where(t < 0, 1.18, 1.02) * np.minimum(1, np.abs(t)) ** 2.0

    def top(self, x):
        return self.main + 1.02 + .92 * self.sheer(x)

    def shape(self):
        b, T, x0, k = self.b, self.T, self.x0, self.k

        def half(u):
            u = np.asarray(u, float)
            t = np.abs(np.where(u < .5, (.5 - u) / .5, (u - .5) / .5))
            return b * np.maximum(0, 1 - t ** np.where(u < .5, 2.9, 2.5)) ** (1 / 1.95)
        keel = C((0, .06, .14, .28, .42, .60, .74, .87, .95, 1), tuple(-T * q for q in (.50, .78, .94, 1, 1, .97, .84, .60, .38, .10)))

        def chine(u):
            u = np.asarray(u, float)
            t = np.abs(np.where(u < .5, (.5 - u) / .5, (u - .5) / .5))
            return .93 * b * np.maximum(0, 1 - t ** 2.5) ** (1 / 1.7), keel(u) + T * C((0, .2, .5, .75, 1), (.24, .16, .13, .15, .12))(u)
        return Shape(keel, chine, lambda u: (half(u), 0 * np.asarray(u, float) + self.main), lambda s: x0 + 1.5 * k * (1 - s) ** 1.2, lambda s: -x0 - 1.0 * k * (1 - s) ** 1.2, .40, .40)

    def form(self):
        g = self

        def fin(f, M, fine):
            a, c, z = g.X(3.2), g.X(6.9), -g.T - 2.15 * g.k
            q = G.H.side_prism([(a, -g.T * .5), (c, -g.T * .5), (c - .75 * g.k, z), (a + .10, z)], -.42, .42)
            q = q.warp_batch(lambda P: P * [1, 0, 1] + [0, 1, 0] * P * np.interp(P[:, 0], [a, a + 1.3 * g.k, c], [.25, 1, .15])[:, None]) if hasattr(q, "warp_batch") else q
            return M + q
        r = .98 * g.k
        pods = tuple((g.X(19.3), s * g.Y(2.62), -g.T - .50 * g.k, r, -g.T * .58) for s in (1, -1))
        return Drawn(self.shape(), self.D, self.T, ((-99, self.main),), (self.x0 + 1.4, self.back - .1), {"pod": pods}, fin, 1.6)


def _gear(v, g, f, parts, moves, lamps):
    X, Y, z0 = g.X, g.Y, g.main
    us = lambda x: float((x - g.x0) / (-2 * g.x0))                                                       # noqa: E731
    # deck plate rises at the ends with the rubber: a band of plate between, then the bulwark
    parts += G.bulwark(f, 0, 1, z0, g.top, lambda x: .05 + .42 * max(0, -(x - X(3.5)) / (3.5 * g.k)) - .16 * max(0, (x - X(21)) / (3 * g.k)), ports=np.arange(X(8.0), X(18.0), 2.1), n=120, stays=1.2)
    line = lambda x: z0 + g.sheer(x) - .10                                                              # noqa: E731
    P, N = f.rim(line, us(X(2.9)), 1, by(110, 60, 20), .02)
    parts += G.both(K.strip(P, .20, .30))
    a = us(X(8.2))
    P, N = f.rim(lambda x: g.top(x) - .30, 0, a, 90, .17)                                                # the heavy rubber round her working end
    order = np.argsort(P[:, 0])[::-1]
    P, N = P[order], N[order]
    keep = P[:, 1] > .02
    P, N = np.vstack([P[keep], [[P[~keep, 0].min() if (~keep).any() else P[-1, 0], 0, P[-1, 2]]]]), np.vstack([N[keep], [[-1, 0, 0]]])
    Pw, Nw = np.vstack([P, (P[:-1] * [1, -1, 1])[::-1]]), np.vstack([N, (N[:-1] * [1, -1, 1])[::-1]])
    parts += G.logs(Pw, .37)
    k = Pw[:, 0] < X(3.4)
    Q = Pw[k] - Nw[k] * .06
    parts += G.blocks(np.c_[Q[:, :2], line(Q[:, 0]) - .22], Nw[k], .34, 1.12, .32)
    P, N = f.rim(lambda x: g.top(x) - .26, us(X(20.4)), 1, 50, .12)
    P = G.whole(P)
    parts += G.logs(P, .22)
    if v.fender == "tyres":
        P, N = f.rim(lambda x: line(x) - .62, us(X(8.6)), us(X(19.4)), 80, .10)
        parts += G.both(G.tyres(P, N, 1.9, .48, .28, .60, .0))
    e = f.edge
    for x, t in ((X(3.6), 38), (X(20.6), -38)):
        parts += G.both(K.bitts((x, e(x) - 1.15, z0), t, 1.3, "gear"))
    parts += G.tow_winch((X(6.55), 0, z0), 1.05, .38, 2 if v.winch == "double" else 1, 180) + G.h_bitt((X(4.4), 0, z0), 1.75, 1.45, .23) + [cyl("FAIRLEAD", "gear", (X(1.55), s * .70, z0), (X(1.55), s * .70, g.top(X(1.2)) + .16), .13, by(18, 10, 6)) for s in (1, -1)]
    parts += G.capstan((X(6.9), Y(3.3), z0), .95) + G.anchor_gear((X(20.9), 0, z0), 0, .8) + [cyl("ANCHOR PIPE", "gear", (X(22.0), s * .85, z0), (X(22.0), s * .85, z0 + .40), .17, by(16, 8, 6)) for s in (1, -1)]
    parts += G.h_bitt((X(19.6), 0, z0), 1.15, .9, .15)
    if not light():
        for x, y in ((5.6, 2.9), (5.4, -3.1), (18.7, 2.6), (19.2, -2.7)):
            parts += K.manhole((X(x), Y(y), z0), .28, "deck")
        parts += K.coil((X(5.2), Y(2.0), z0), .5, 6, .055, "rope_new", 3) + K.coil((X(18.4), -Y(1.7), z0), .40, 6, .045, "rope", 5) + F.vent((X(18.0), Y(3.4), z0), 1.0, .10, 180) + F.vent((X(18.0), -Y(3.4), z0), 1.0, .10, 180)
        parts += K.crate((X(19.0), Y(3.6), z0), 1.2, .8, .72, "crate_blue", "crate_blue", 20) + [box("TOOL BOX", "red", (.5, .28, .26), (X(6.0), -Y(2.5), z0 + .13), .02)] + K.hatch((X(5.9), -Y(4.0), z0), .9, .9, .4)
        parts += G.fire_hose([(X(8.3), -Y(4.4)), (X(7.2), -Y(3.9)), (X(5.0), -Y(3.1)), (X(4.4), -Y(2.0)), (X(3.4), -Y(2.3))], z0)
    z = z0 + 1.42
    if v.tow == "out":
        a = [(X(6.2), 0, z0 + 1.25), (X(4.4), 0, z), (g.x0 + .1, 0, g.top(g.x0) + .08)]
        parts += [tube("TOW ROPE", "rope_new", a, .055, by(12, 8, 5))] + G.drop_line(a[-1], (g.x0 - 19, -2.5, -.6), .055, .9)
    elif not light():
        parts += [tube("TOW ROPE", "rope_new", [(X(6.2), .1, z0 + 1.25), (X(4.4), .1, z), (X(3.8), .1, z0 + .7), (X(3.3), .15, z0 + .12)], .055, by(10, 7, 4))] + K.coil((X(3.0), .2, z0), .60, 7, .11, "rope_new", 8)
    if v.people != "none":
        G.people(v, [(((X(5.2), -Y(1.5), z0, 160), (X(5.6), Y(2.6), z0, 170)), "OPERATOR" if v.people == "tow" else "STANDING", 1.80, 0), (((X(3.0), Y(2.3), z0, 200), (X(3.2), -Y(1.6), z0, 200)), "WALKING", 1.76, 1), (((X(19.4), -Y(1.7), z0, 20),), "STANDING", 1.84, 2)], parts, z0)


def _house(v, g, parts, moves, lamps):
    a, c, w, z0, up = g.back, g.front, g.w, g.main, g.up
    O = K.mirrored([(c, w - .30), (c - .30, w), (a + .30, w), (a, w - .30)])

    def work(k):
        for i, s in ((G.facing(k, (0, 1)), 1), (G.facing(k, (0, -1)), -1)):
            q = k.wall(0, i)
            at = lambda x: (c - .30 - x) if s > 0 else (x - a - .30)                                    # noqa: E731, B023
            G.side_door(k, i, at(g.mid + .2), .20, f"door_{'ps'[s < 0]}", "Side door", (.60, .84))
            for x in (g.mid - 2.6 * g.k, g.mid - 1.2 * g.k, g.mid + 2.3 * g.k):
                G.square(k, i, at(x), 1.62)
            k.bits += K.buoy(q.space(E([at(g.mid + 1.42 * g.k), 1.25]), 0), q.n, .32) + K.extinguisher(q, at(g.mid + .95), .85) + K.grab(q, *sorted((at(a + .9), at(a + 2.4))), 1.0)
        i = G.facing(k, (-1, 0))
        q = k.wall(0, i)
        G.side_door(k, i, q.w / 2 + w * .62, .20, "door_aft", "Door aft")
        k.bits += K.louvre(q, q.w / 2 - w * .10 - .45, 1.5, .9, .55) + K.hose_reel(q, q.w / 2 - w * .16, 1.0) + K.wall_box(q, q.w / 2 + w * .16, 1.3, .34, .46, .16, "louvre", "signal", 2.4)
        i = G.facing(k, (1, 0))
        q = k.wall(0, i)
        for y in (-.55, 0, .55):
            G.square(k, i, q.w / 2 + y * w, 1.62)
    p, mv = G.deckhouse(O, z0 - .02, up, work, edge=.16)
    parts += p
    moves.update(mv)
    if not light():
        for s in (1, -1):
            f = K.face((g.mid - 1.2 if s < 0 else g.mid + 1.2, s * (w + .004), up - .52), (-s, 0, 0), (0, 0, 1), 4, .5)
            parts += K.letters(v.name, .26, lambda s_, t_, f=f: (f.space(E([1.2 + s_, .06 + t_]), 0), f.n), "hull", "NAME")
    # the casing under the wheelhouse: narrower, the pipes go up in it on both sides
    L, W = 2.55, min(1.95, w - 1.3)
    xc, sill = g.mid, up + 1.05
    half = [(xc + L, .95), (xc + L - .95, W), (xc - L + .95, W), (xc - L, .95)]
    p, mv, r, T = G.bridge(half, up, sill, sill + 1.75, .30, .42, .22, "side", door_x=xc - .05, sky=.45, panes=1.35, over=.10, helm=v.helm == "yes")
    parts += p
    moves.update(mv)
    e = w - .06
    R = lambda q: K.rail(q, 1.0, step=1.25)                                                              # noqa: E731
    parts += [q for s in (1, -1) for q in R([(a + .1, (w * .66 + .34 if s > 0 else w * .66 - .34), up + .05), (a + .1, s * (e - .1), up + .05), (a + .4, s * e, up + .05), (c - .4, s * e, up + .05), (c - .1, s * (e - .2), up + .05), (c - .1, s * (.95 if s < 0 else 2.0), up + .05)])]
    parts += K.stairs((c + 1.65, 1.48, z0), (c - .02, 1.48, up), .74, 9, "house") + F.ladder((a - .10, w * .66, z0), (a - .10, w * .66, up + 1.0), .42)
    # exhaust casings beside the wheelhouse
    for s in (1, -1):
        parts += G.funnel((xc - 1.05, s * (w - .85), up), 1.15, .85, 1.25, 0, 2.3, 0, .20)
    if v.fire == "yes":
        for s in (1, -1):
            x, y = a + 1.15, s * (w - .75)
            parts += [cyl("MONITOR FOOT", "house", (x, y, up), (x, y, up + .95), .17, by(18, 10, 6)), box("MONITOR SHELF", "house", (.62, .62, .03), (x, y, up + .96), .006)] + G.monitor((x, y, up + .97), 180 - s * 10, 1.0)
    parts += K.raft((xc + 1.3, w - .50, up + .06), 0) + K.raft((xc + 1.3, .50 - w, up + .06), 0)
    if not light():
        parts += [box("LOCKER", "house", (1.0, .5, .8), (c - 1.0, s * (w - .55), up + .45), .02) for s in (1, -1)] + K.buoy((c - .10, -1.4, up + .72), (1, 0, 0), .34)
    parts += K.pylon((xc - .1, 0, r - .02), .95, 1.1, .55, .72, .56, 0)
    roof(parts, moves, lamps, xc - L + .4, xc + L - .4, W - .2, r, (xc - .1, r + .92), min(6.0, .25 * g.L), side=xc + 1.0, search=2, radars=2, floods=3, tow=3, down=v.mast == "down", domes=1)


def _rooms(v, g):
    a, c, w, up, x = g.back, g.front, g.w, g.up, g.mid
    r = up + 3.45
    out = [(a, c + .02, -w - .1, w + .1, g.main, up), (a, c, -w - .1, w + .1, up, up + 1.3), (x - 1.8, x + .2, -w, w, up, up + 3.9), (x - 2.95, x + 2.95, -2.45, 2.45, up, r), (c, c + 1.8, 1.0, 1.95, g.main, up + 1), (a - .3, a, w * .66 - .3, w * .66 + .3, g.main, up + 1)]
    out.append((x - .95, x + 1.6, -1.1, 1.1, r, r + 1.2 + min(6.0, .25 * g.L) + .5) if v.mast != "down" else (x - 7.0, x + 1.0, -1.1, 1.1, r - .6, r + 1.9))
    out += [(x - 2.7, x + 2.7, -min(2.2, w - 1.1), min(2.2, w - 1.1), r - .1, r + 1.6), (a - .36, a, -w, w, g.main, up)]
    out.append(aerial(x - 2.15, min(1.95, w - 1.3) - .2, up + 3.5))
    if v.fire == "yes":
        out += [(a - .6, a + 1.7, s * (w - .75) - .5, s * (w - .75) + .5, up + .9, up + 2.4) for s in (1, -1)]
    return out


def _house_far(v, g):
    a, c, w, up, x = g.back, g.front, g.w, g.up, g.mid
    return slabs(("HOUSE", "house", a, c, w, g.main, up), ("CASING", "house", x - 2.2, x + 2.2, 1.7, up, up + 1.05), ("GLASS BAND", "frame", x - 2.6, x + 2.6, 1.9, up + 1.05, up + 2.8), ("ROOF", "house", x - 2.2, x + 2.2, 1.5, up + 2.8, up + 3.3), ("MAST", "house", x - .25, x + .05, .15, up + 3.3, up + 10),
                 *(("FUNNEL", "funnel", x - 1.6, x - .5, (s * (w - .85) - .4, s * (w - .85) + .4), up, up + 1.4) for s in (1, -1)))


def INDOORS(v):
    g = Tractor(v.length, v.beam, v.depth, v.draught)
    x = (g.back + g.front) / 2
    return [(g.mid + d - x, y, g.up + 2.6 - g.main, 90) for d in (-1.2, 1.0) for y in (-.7, .7)]


SHIPS = (22, 37)
MODULES = (
    hull("tug_tractor_hull", "Oval tug hull, works over her stern", Tractor, _gear, lambda g, f: (g.x0 - .55, -g.x0 + .52, g.b + .36, g.top(g.x0) + .55, g.T + 2.2 * g.k), ships=SHIPS, far=lambda v, g: slabs(("STERN FENDER", "fender", g.X(-.4), g.X(1.2), g.Y(3.4), g.main, g.top(g.x0))),
         name=lambda g: (g.X(20.4), g.main - .85), stern=lambda g: (g.Y(0), g.main - .62), size=.36, port=.17, limits=(125000, 48000, 5200),
         fields=(pick("fender", "Along the side", (("strip", "Rubber strip"), ("tyres", "Strip and tyres", .5))), pick("winch", "Towing winch", (("double", "Two drums"), ("single", "One drum", .5))), pick("tow", "Towing rope", (("in", "On deck"), ("out", "Out over the stern", 0))),
                 pick("people", "People on deck", (("crew", "At their work"), ("tow", "At a tow", 0), ("none", "Nobody", .5))))),
    house("tug_tractor_house", "House in the middle, panes all round", Tractor, _house, lambda g: (g.back, g.front), _rooms, lambda g: 34 * g.k * g.kb, lambda g: (g.mid + 1.2, g.up + 1.9), ships=SHIPS, far=_house_far, limits=(100000, 44000, 4200),
          fields=(pick("mast", "Mast", (("up", "Upright"), ("down", "Laid down aft", .1)), "House"), pick("fire", "Water cannons", (("yes", "Two"), ("no", "None", .5)), "House"), pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .5)), "House"))),
)
