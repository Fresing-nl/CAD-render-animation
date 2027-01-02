"""Harbour tug with two pods under her stern (task 0892d): the short round one that pushes and pulls with her bow. A log of rubber round her, tyres and blocks at the bow, the
winch in a tunnel under the wheelhouse, its rope over the staple on the foredeck. Measured in several makers' drawings of 18 to 33 m and mixed; no yard's boat."""
import math

import numpy as np

from .. import boat_full, boat_kit as K, fit as F, harbour_kit as G, shared as S
from ..boat_kit import box, by, cyl, light
from ..harbour_kit import Drawn, Shape
from ..model import Model, Move
from ..ship_frame import Drive
from ...vehicles import kit
from ...vehicles.kit import part, revolve, tube
from ._harbour import house, hull, brim, pick, slabs, tow_lights

E = np.array
C = lambda xs, ys: (lambda u: np.interp(u, xs, ys) if np.ndim(u) == 0 else G.H.curve(xs, ys, np.asarray(u, float)))         # noqa: E731


class Tug:
    """All her numbers. ``X(m)`` = metres from the stern of the 22.8 m boat → x on this one; ``Y(m)`` the same across."""
    base, fend = (22.8, 12.0), .42

    def __init__(self, L, B, D, T):
        self.L, self.B, self.D, self.T = L, B, D, T
        self.l, self.b = L - 2 * self.fend, B / 2 - .27                 # the plate inside the rubber
        self.x0 = -self.l / 2
        self.k, self.kb = self.l / 21.96, self.b / 5.73
        self.main, self.fore = D - T, D - T + 1.30
        self.step = self.X(12.75)
        self.upper = self.main + 3.28                                    # the deck on the house
        self.sill, self.head = self.upper + .72, self.upper + 2.22
        self.aft_top, self.bow_top = self.main + 1.13, self.main + 2.72
        self.front, self.back = self.X(14.75), self.X(8.45)
        self.w = min(4.05 * self.kb, self.b - 1.45)
        self.gate = min(2.42, self.w - 1.35)                              # the stairs before the house

    def X(self, m):
        return self.x0 + m * self.k

    def Y(self, m):
        return m * self.kb

    def top(self, x):
        """The bulwark's height: low at the stern, straight, up at the house, sheer to the bow."""
        a, c = self.X(11.3), self.X(12.9)
        aft = self.aft_top - .42 * max(0.0, 1 - (x - self.x0) / (1.7 * self.k)) ** 2
        fore = self.bow_top + .34 * max(0.0, (x - c) / (-self.x0 - c)) ** 1.4
        t = min(1.0, max(0.0, (x - a) / (c - a)))
        t = t * t * (3 - 2 * t)
        return aft + (fore - aft) * t

    def shape(self):
        b, T, l, x0 = self.b, self.T, self.l, self.x0
        def half(u):
            u = np.asarray(u, float)
            a = .36 + .64 * (1 - np.maximum(0, 1 - u / .30) ** 2.2) ** (1 / 2.2)
            t = np.maximum(0, (u - .5) / .5)
            return b * np.where(u < .5, a, np.maximum(0, 1 - t ** 3.0) ** (1 / 1.8))
        keel = C((0, .05, .11, .23, .36, .5, .62, .76, .88, 1), tuple(-T * q for q in (.14, .40, .62, .83, .97, 1, 1, .98, .88, .64)))

        def chine(u):
            u = np.asarray(u, float)
            t = np.maximum(0, (u - .42) / .58)
            y = b * np.where(u < .42, .95 * half(u) / b, .95 * np.maximum(0, 1 - t ** 2.4) ** (1 / 1.5))
            z = keel(u) + T * C((0, .1, .4, .7, 1), (.10, .12, .13, .22, .30))(u)
            return y, z
        return Shape(keel, chine, lambda u: (half(u), 0 * np.asarray(u, float) + self.fore), lambda s: x0 + .55 * (1 - s) ** 1.3 * self.k, lambda s: -x0 - 2.55 * self.k * (1 - s) ** 1.25, .42, .42)

    def form(self):
        g = self

        def fin(f, M, fine):
            """The fin under her fore body that keeps her straight."""
            a, c, z = g.X(16.3), g.X(19.1), -g.T * 1.42
            S_ = [(a, -g.T * .6), (c, -g.T * .6), (c - .25, z), (a + .75, z)]
            q = G.H.side_prism(S_, -.16, .16)
            return M + q
        pods = tuple((g.X(3.05), s * g.Y(2.47), -g.T * 1.03, .40 * g.T, -g.T * .52) for s in (1, -1))
        return Drawn(self.shape(), self.D, self.T, ((-99, self.main), (self.step, self.fore)), (self.x0 + .9, self.back - .1), {"pod": pods}, fin, 1.35)


# --------------------------------------------------------------------------------------------- what is fixed to the hull
def _gear(v, g, f, parts, moves, lamps):
    X, Y, z0, z1 = g.X, g.Y, g.main, g.fore
    us = lambda x: float(np.interp(x, [g.x0, -g.x0], [0, 1]))                                           # noqa: E731
    step = us(g.step)
    ports = [x for x in np.arange(X(1.9), g.step - .8, 2.1)]
    parts += G.bulwark(f, 0, step + .002, z0, g.top, .10, ports=ports, transom=True, n=70)
    parts += G.bulwark(f, step - .002, 1, z1, g.top, -.05, n=70, stays=1.15)
    parts += [box("BULWARK POST", "hull", (.16, .22, g.top(g.step) + .03 - z0 + .2), (g.step, s * (f.edge(g.step) - .06), (g.top(g.step) + .03 + z0 - .2) / 2), .02) for s in (1, -1)]
    # the rubber: a log round the stern and round the bow, a strip along her side between them
    s0, s1 = us(X(4.2)), us(X(12.9))
    zl = z0 - .13
    P, N = f.rim(zl, .0, s0, 60, .16, transom=True)
    parts += G.logs(G.whole(P), .30)
    parts += G.both(K.strip(f.rim(zl, s0 - .005, s1 + .05, by(24, 14, 6), 0)[0], .15, .26))
    q = f.rim(lambda x: z0 - .13 + 1.15 * max(0.0, (x - X(12.5)) / (-g.x0 - X(12.5))) ** 1.25, s1, 1, by(40, 20, 8), 0)[0]
    parts += G.both(K.strip(q, .10, .13))
    sheer = lambda x: g.top(x) - .60                                                                    # noqa: E731
    P, N = f.rim(sheer, us(X(13.35)), 1, 90, .17)
    P, N = G.whole(P), np.concatenate([N, (N[:-1] * [1, -1, 1])[::-1]])
    parts += G.logs(P, .30)
    # the bow: upright blocks under the log, tyres on it
    lo = lambda x: g.top(x) - 1.78                                                                      # noqa: E731
    Q, M = f.rim(lo, us(X(19.4)), 1, 60, .02)
    Q, M = G.whole(Q), np.concatenate([M, (M[:-1] * [1, -1, 1])[::-1]])
    parts += G.blocks(Q, M, .36, 1.42, .44)
    if v.fender == "tyres":
        k = [i for i in range(len(P)) if P[i, 0] > X(18.6)]
        parts += G.tyres(P[k] + N[k] * .27 - [0, 0, .02], N[k], 1.75, .50, .30, .56, .26)
    parts += [box("FENDER", "fender", (.42, .85, 1.5), (-g.x0 - .95, 0, z0 - .55), .08, seg=1)] if not light() else []
    # on deck
    e = lambda x: f.edge(x)                                                                             # noqa: E731
    for x, t in ((X(2.6), 58), (X(5.6), 15)):
        parts += G.both(K.bitts((x, e(x) - .95, z0), t, 1.25, "gear"))
    parts += G.both(K.bitts((X(16.6), e(X(16.6)) - .85, z1), -14, 1.25, "gear")) + G.h_bitt((X(17.9), 0, z1), 1.55, 1.10, .20, detailed=v.level == "full")
    parts += G.capstan((X(16.7), -Y(2.05), z1), .9)
    parts += G.roller((X(.75), -Y(1.35), z0 + .66), (X(.75), Y(1.35), z0 + .66), .13) + [box("ROLLER POST", "hull", (.22, .10, .84), (X(.75), s * (Y(1.35) + .06), z0 + .40), .01) for s in (1, -1)] + [cyl("FAIRLEAD", "gear", (X(20.6), s * .62, z1), (X(20.6), s * .62, g.top(X(20.6)) + .12), .11, by(18, 10, 6)) for s in (1, -1)]
    if v.stern == "hook":
        parts += G.tow_hook((X(7.35), 0, z0))
    else:
        parts += G.h_bitt((X(7.5), 0, z0), 1.3, 1.0, .17)
    if v.level != "full":
        parts += K.hatch((X(5.8), 0, z0), 1.15, 1.6, .22)
    parts += [box("GRATING", "grating", (1.0, .62, .03), (X(17.6), s * Y(3.3), z1 + .015), .004) for s in (1, -1)]
    if not light():
        for x, y in ((3.6, 1.7), (3.3, -1.9), (5.2, 3.0)):
            parts += K.manhole((X(x), Y(y), z0), .27, "deck")
        parts += K.manhole((X(15.7), Y(2.4), z1), .27, "deck") + K.coil((X(4.6), -Y(3.3), z0), .42, 6, .05, "rope_new", 3) + K.coil((X(16.1), Y(1.15), z1), .40, 5, .05, "rope_new", 5)
        parts += F.vent((X(10.4), e(X(10.4)) - .45, z0), 1.0, .09, 180) + F.vent((X(10.4), .45 - e(X(10.4)), z0), 1.0, .09, 180)
        parts += [q for s in (1, -1) for q in K.stairs((g.step - .62, s * (g.w + .58), z0), (g.step + .02, s * (g.w + .58), z1), .62, 4, "gear", rails=False)]
        for s in (() if v.level == "full" else (1, -1)):                                                     # anchor pipes and the anchor's bed
            parts += [cyl("ANCHOR PIPE", "gear", (X(20.0), s * .9, z1), (X(20.0), s * .9, z1 + .34), .16, by(16, 8, 6))]
    if not light():                                                                  # a deck that is worked on
        parts += K.crate((X(6.9), Y(3.5), z0), 1.2, .8, .72, "crate_blue", "crate_blue", 8) + G.fire_hose([(X(7.4), -Y(4.6)), (X(6.4), -Y(3.8)), (X(6.1), -Y(2.9)), (X(5.2), -Y(2.3)), (X(3.9), -Y(1.5))], z0)
        parts += [cyl("DRUM", "crate_blue", (X(7.7), Y(4.5), z0), (X(7.7), Y(4.5), z0 + .88), .29, by(20, 10, 6), bevel=.02), box("TOOL BOX", "red", (.5, .28, .26), (X(5.6), Y(1.7), z0 + .13), .02)]
        parts += [q for y in (.0, .28) for q in F.turned([cyl("GAS BOTTLE", ("grating", "crate_blue")[y > 0], (0, 0, 0), (0, 0, 1.35), .11, by(14, 8, 5), bevel=.03)], t=(g.back - .15, -g.w * .80 - y, z0))]
    # the towing rope
    y = 0.0
    z = z1 + (.045 if v.level == "full" else .12)
    if v.tow == "out":                                                                                   # out over the bow, slack enough to dip into the sea
        a = [(g.front - .9, y, z1 + 1.15), (X(17.9), y, z1 + 1.18), (X(20.9), y, g.top(X(20.9)) + .10)]
        parts += [tube("TOW ROPE", "rope_new", a, .045, by(12, 8, 5))] + G.drop_line(a[-1], (X(20.9) + 17, y + 2.5, -.6), .045, .9)
    elif v.level == "full":
        # One continuous 90 mm line from the drum, over the staple, into a flat spiral.
        drum = .24  # Lead within both the single and double winch barrels.
        lead = [(g.front-1.05, drum, z1+1.12), (X(17.9), .08, z1+1.20),
                (X(18.17), .12, z1+1.08), (X(18.48), .32, z1+.31),
                (X(18.61), .44, z1+.10), (X(18.73), .51, z)]
        turns = np.linspace(0, 7*math.pi, 141)
        coil = [(X(19.03)+r*math.sin(t), r*math.cos(t), z)
                for t, r in zip(turns, np.linspace(.51, .148, len(turns)))]
        parts.append(tube("TOW ROPE", "rope_new", lead+coil, .045, 12))
    elif not light():
        parts += [tube("TOW ROPE", "rope_new", [(g.front - .9, .15, z1 + 1.12), (X(17.9), .1, z1 + 1.17), (X(18.6), .1, z1 + .5), (X(18.9), .1, z)], .045, by(10, 7, 4))] + K.coil((X(18.75), .2, z1), .55, 7, .09, "rope_new", 8)
    _people(v, g, f, parts)


def _people(v, g, f, parts):
    if v.people == "none":
        return
    X, Y = g.X, g.Y
    G.people(v, [(((X(16.9), Y(1.6), g.fore, -20), (X(16.2), -1.2, g.fore, 10)), "STANDING", 1.82, 0), (((X(18.6), -Y(1.75), g.fore, 60), (X(19.0), Y(1.9), g.fore, 60)), "OPERATOR" if v.people == "tow" else "WALKING", 1.77, 2),
                 (((X(4.7), -Y(1.7), g.main, 150), (X(3.9), Y(.9), g.main, 150)), "STANDING", 1.75, 3)], parts, g.main)


def _extent(g, f):
    return g.x0 - .47, -g.x0 + .62, g.b + .36, g.bow_top + .75, g.T * 1.43


def _far(v, g):
    X = g.X
    return slabs(("BULWARK", "hull", X(.9), X(12.5), (g.b - .35, g.b - .1), g.main, g.aft_top), ("BULWARK", "hull", X(.9), X(12.5), (.1 - g.b, .35 - g.b), g.main, g.aft_top), ("BOW FENDER", "fender", X(19.2), X(21.6), g.Y(3.0), g.fore, g.bow_top))


# --------------------------------------------------------------------------------------------- the house
def _house(v, g, parts, moves, lamps):
    X, w = g.X, g.w
    z0, up = g.main, g.upper
    a, c = g.back, g.front
    O = K.mirrored([(c, w - .95), (c - .55, w - .12), (c - 1.0, w), (a, w)])

    def work(c_):
        c_.detailed = v.level == "full"
        side = G.facing(c_, (0, 1)), G.facing(c_, (0, -1))
        aft, fore = G.facing(c_, (-1, 0)), G.facing(c_, (1, 0))
        c_.minus.append(S.box((g.step - 1.95, c + 1), (-1.92, 1.92), (g.fore + .01, up - .42)))              # the winch's tunnel
        q = c_.wall(0, aft)
        G.side_door(c_, aft, q.w / 2 + w * .10, .22, "door_aft", "Door aft")
        G.side_door(c_, aft, q.w / 2 - w * .54, .22, "door_engine", "Door to the engine room", None)
        c_.bits += K.louvre(q, q.w / 2 - w * .33, 1.1, w * .21, .95) + K.hose_reel(q, q.w / 2 - w * .82, 1.0, detailed=v.level == "full") + K.wall_box(q, q.w / 2 + w * .67, 1.3, .34, .46, .16, "louvre", "signal", 2.5)
        for i, s in zip(side, (1, -1)):
            q = c_.wall(0, i)
            at = lambda x: (c - 1.0 - x) if s > 0 else (x - a)                                          # noqa: E731, B023
            for n, x in enumerate((X(9.6), X(10.75))):
                G.side_door(c_, i, at(x), .22, f"door_{'ps'[s < 0]}_{n + 1}", "Side door" if n else "Door to a store", None if n else (.60, .84))
            G.porthole(c_, i, at(X(11.95)), g.fore - z0 + 1.25, .20)
            c_.bits += K.extinguisher(q, at(X(10.18)), .85) + K.grab(q, at(X(11.55)) - .1 if s > 0 else at(X(11.35)), at(X(11.35)) if s > 0 else at(X(11.55)) + .1, 1.0)
        q = c_.wall(0, fore)
        m = q.w / 2
        for s in (1, -1):
            r = min(.62, m - 2.0)
            if m - 2.0 > .45:
                G.porthole(c_, fore, m + s * (m + 1.92) / 2, g.fore - z0 + 1.3, min(.20, r * .4))
    p, mv = G.deckhouse(O, z0 - .02, up, work, edge=.10)
    parts += p
    moves.update(mv)
    if not light():                                                                                          # her name on the house's sides
        for s in (1, -1):
            f = K.face((X(9.0) if s < 0 else c - 1.1, s * (w + .004), up - .62), (-s, 0, 0), (0, 0, 1), 4, .5)
            parts += K.letters(v.name, .26, lambda s_, t_, f=f: (f.space(E([2.0 + s_, .10 + t_]), 0), f.n), "hull", "NAME")
    # the winch in its tunnel
    parts += G.tow_winch((c - 1.05, -.10, g.fore), 1.02, .34, 2 if v.winch == "double" else 1, detailed=v.level == "full")
    parts += [tube("TUNNEL EDGE", "signal", [(c + .012, -1.90, g.fore), (c + .012, -1.90, up - .44), (c + .012, 1.90, up - .44), (c + .012, 1.90, g.fore)], .035, by(8, 5, 4))]
    if not light():
        lamps.append(K.flood(parts, "flood.winch", (c - .9, 1.45, up - .55), (-.5, -.7, -.6), .2, .14))
    # the wheelhouse
    L, W = 2.62, min(1.78, w - .9)
    xc = X(10.8)
    half = [(xc + L, .82), (xc + L - .92, W), (xc - L + .92, W), (xc - L, .82)]
    p, mv, roof, _T = G.bridge(half, up, g.sill, g.head, .16, .34, .20, "side", door_x=xc - .10, sky=.42, panes=1.5, over=.10, helm=v.helm == "yes", detailed=v.level == "full")
    parts += p
    moves.update(mv)
    x0, x1 = xc - L - .2, xc + L + .2
    # rails round the upper deck, stairs, lockers, rafts
    e = w - .06
    R = lambda q: K.rail(q, 1.0, step=1.25)                                                              # noqa: E731
    parts += [q for s in (1, -1) for q in R([(a + 1.75, s * e, up + .05), (c - .98, s * e, up + .05), (c - .55, s * (e - .1), up + .05), (c - .08, s * (e - .92), up + .05), (c - .08, s * g.gate + .42 if s > 0 else g.gate - .42, up + .05)])]
    parts += K.stairs((c + 1.28, g.gate, g.fore), (c - .04, g.gate, up + .02), .70, 7, "house")
    parts += R([(a + .08, -(w * .28), up + .05), (a + .08, w * .28, up + .05)])
    parts += K.stairs((a - 1.75, -w * .47, z0), (a - .02, -w * .47, up), .74, 10, "house")
    # funnels at the after corners of the house, their pipes leaning in
    for s in (1, -1):
        parts += G.funnel((a + .88, s * (w - .56), up), 1.55, 1.05, 1.45, -.42, 1.75, -s * .28, .17)
    if v.fire == "yes":
        parts += [q for s in (1, -1) for q in ([cyl("MONITOR FOOT", "house", (a + .10, s * w * .50, up), (a + .10, s * w * .50, up + .95), .17, by(18, 10, 6)), box("MONITOR SHELF", "house", (.62, .62, .03), (a + .10, s * w * .50, up + .96), .006)] + G.monitor((a + .10, s * w * .50, up + .97), 180 - s * 12, 1.0, detailed=v.level == "full"))]
    parts += K.raft((X(11.6), w - .62, up + .06), 0) + K.raft((X(11.6), .62 - w, up + .06), 0)
    if not light():
        parts += [box("LOCKER", "house", (1.1, .55, .85), (X(13.1), s * (w - .55), up + .48), .02) for s in (1, -1)] + K.buoy((c - .06, 1.0, up + .72), (1, 0, 0), .34) + K.cooler((c - .55, -.55, up + .05), 0, 1.0, .75, .4) + [q for s in (1, -1) for q in K.buoy((X(12.6), s * (e + .03), up + .66), (0, s, 0), .32)]
    # the mast and what stands on the roof
    r = roof
    mx = xc - .15
    parts += K.pylon((mx, 0, r - .02), .95, 1.1, .55, .72, .56, 0)
    p, mv, tip = G.ladder_mast((mx, 0, r + .92), min(6.2, .30 * g.L), .46, radars=2, fold=v.mast == "down", detailed=v.level == "full")
    if v.mast == "down":                                                                                      # it lies down aft on its hinge
        ang = math.radians(-82)
        Rm = E([[math.cos(ang), 0, math.sin(ang)], [0, 1, 0], [-math.sin(ang), 0, math.cos(ang)]])
        at = E([mx, 0, r + .95])
        p = [q.moved(Rm, at - Rm @ at, node=q.node) for q in p if not q.name.startswith(("RADAR", "MAST SHELF", "MAST BRACKET"))]
        mv, tip = {}, tuple(Rm @ (E(tip) - at) + at)
    parts += p
    moves.update(mv)
    top = E(tip)
    for s in (1, -1):
        node = f"search_{'ps'[s < 0]}"
        q, mv = F.search(parts, node, (xc + 1.55, s * 1.05, r - .02), .17, node)
        lamps.append(q)
        moves.update(mv)
    parts += K.dome((xc - 1.55, .95, r - .02), .24, .52) + K.whip((xc - 1.7, -1.1, r), 3.4, (-.3, 0))
    if not light():
        parts += F.horn((xc + .95, 0, r)) + K.camera((x1 - .4, -.7, r - .05)) + K.mushroom((xc - 1.2, -.8, r)) + K.rail([(xc - 1.95, .95, r), (xc - 1.95, -.95, r)], .5, (.5,), 1.0, .016)
    with kit.at_level("close" if K.close() else "light"):
        if v.mast == "down":
            m = E([mx, 0, r + 1.15])
            lamps += S.lights(parts, (xc + 1.2, brim(parts, xc + 1.2, r)[0] - .05, r + .17), tuple(m + [.3, 0, .55]), (a - .06, 0, up - .35), tuple(m + [0, 0, .8]))
        else:
            lamps += S.lights(parts, (xc + 1.2, brim(parts, xc + 1.2, r)[0] - .05, r + .17), tuple(top + [.10, 0, -.35]), (a - .06, 0, up - .35), tuple(top + [0, 0, .12]))
            lamps += tow_lights(parts, top + [.10, 0, -.35])
        lamps.append(F.nav(parts, "towing", "towing", (a - .06, 0, up + .20), (-1, 0, 0), function="tow"))
    for s in (1, -1):
        for n, (x, y, aim) in enumerate(((x1 - .35, 1.0, (1, .2 * s, -.45)), (x0 + .35, 1.0, (-1, .2 * s, -.6)), (xc, brim(parts, xc, r)[0] - .06, (0, s, -.7)))):
            lamps.append(K.flood(parts, f"flood.{'ps'[s < 0]}.{n}", (x, s * y, r + .10), aim, .26, .18))


def _span(g):
    return g.back, g.front


def _rooms(v, g):
    X, a, c, w, up = g.X, g.back, g.front, g.w, g.upper
    r = g.head + .58
    out = [(a, c + .02, -w - .1, w + .1, g.main, up), (a, c, -w - .1, w + .1, up, up + 1.3), (a - .5, a + 2.0, -w, w, up, up + 3.2), (X(10.8) - 2.95, X(10.8) + 2.95, -2.3, 2.3, up, r),
           (a - 1.8, a, -w * .47 - .45, -w * .47 + .45, g.main, up + 1.0), (c, c + 1.35, g.gate - .45, g.gate + .45, g.fore, up + 1)]
    out += [(X(10.8) - 2.7, X(10.8) + 2.8, -1.9, 1.9, r - .1, r + .9), (a - .36, a, -w, w, g.main, up)]
    out.append((X(10.8) - 2.2, X(10.8) - 1.5, -1.3, -.9, r - .1, r + 3.5))
    m = X(10.8) - .15
    out.append((m - .9, m + 1.6, -1.1, 1.1, r, r + 1.1 + min(6.2, .30 * g.L) + .6) if v.mast != "down" else (m - 7.0, m + 1.0, -1.1, 1.1, r - .6, r + 1.9))
    if v.fire == "yes":
        out += [(a - 1.4, a + .3, s * w * .5 - .5, s * w * .5 + .5, up + .9, up + 2.3) for s in (1, -1)]
    return out


def _house_far(v, g):
    X, a, c, w, up = g.X, g.back, g.front, g.w, g.upper
    m = X(10.8)
    return slabs(("HOUSE", "house", a, c, w, g.main, up), ("GLASS BAND", "frame", m - 2.7, m + 2.7, 1.7, up + .5, g.head), ("ROOF", "house", m - 2.4, m + 2.4, 1.5, g.head, g.head + .5), ("MAST", "house", m - .3, m, .15, g.head + .5, g.head + 7.0),
                 *(("FUNNEL", "funnel", a, a + 1.5, (s * w - .5 - .5 * s, s * w + .5 - .5 * s), up, up + 1.6) for s in (1, -1)))


def INDOORS(v):
    """Lamps under her ceilings for a picture at dusk."""
    g = Tug(v.length, v.beam, v.depth, v.draught)
    x = (g.back + g.front) / 2
    return [(g.X(10.8) + d - x, y, g.head - .15 - g.main, 9.0 * 10) for d in (-1.2, 1.0) for y in (-.7, .7)] + [(g.step - .6 - x, 0, g.upper - .7 - g.main, 160)]


# --------------------------------------------------------------------------------------------- two pods in rings
def pods(v):
    """A thruster on a thick leg that turns, its screw in a wide ring held by struts."""
    parts, moves = [], {}
    for n, (x, y, z, r, top) in zip("ps", v.spots):
        a, s = "pod_" + n, 1 if y > 0 else -1
        detailed = v.level == "full"
        if detailed:
            z -= .42 * r
        got = [cyl("LEG", "hull", (.55 * r, 0, top - z + .3 * r), (.55 * r, 0, .15 * r), .34 * r, by(28, 14, 8), r2=.27 * r), cyl("LEG RING", "gear", (.55 * r, 0, top - z - .10 * r), (.55 * r, 0, top - z + .16 * r), .66 * r, by(36, 18, 9)),
               F.outward(revolve("POD", "hull", [(0, (-.26 if detailed else -.42) * r), (.20 * r, (-.22 if detailed else -.38) * r), (.30 * r, -.05 * r), (.34 * r, .5 * r), (.30 * r, 1.0 * r), (.16 * r, 1.28 * r), (0, 1.34 * r)], by(32, 16, 8), "x", 35))]
        t = np.linspace(-.52, .52, by(9, 7, 4))                                                                  # the ring: round in, slender out
        S_ = [*((1.05 * r + .16 * r * (1 - (2 * q) ** 2) ** .5 * .9 + .05 * r, q * r) for q in np.clip(t, -.499, .499)), *((1.04 * r + .035 * r * abs(2 * q) ** 2, q * r) for q in t[::-1])]
        got.append(F.outward(revolve("NOZZLE", "hull", [(p, -.12 * r + q) for p, q in S_], by(56, 30, 12), "x", 35, closed=True)))
        if not light():
            for d in (0, 120, 240):
                q = E([[1, 0, 0], [0, math.cos(math.radians(d)), -math.sin(math.radians(d))], [0, math.sin(math.radians(d)), math.cos(math.radians(d))]])
                got.append(box("NOZZLE STRUT", "hull", (.40 * r, .08 * r, .85 * r), (0, 0, 0), .02 * r).moved(q, q @ E([.34 * r, 0, .68 * r])))
        parts += [p.moved(t=(x, y, z), node=a) for p in got]
        with kit.at_level("close" if K.close() else "light" if light() else "near"):
            q, mv = F.propeller((x - (.56 if detailed else .30) * r, y, z), r * .99, 4, a + "_prop", hand=s)
        parts += q
        if detailed:
            parts.append(cyl("PROP SHAFT", "steel", (x-.36*r, y, z), (x-.18*r, y, z), .115*r, 24, a))
        moves[a] = Move((x + .55 * r, y, z), (0, 0, 1), "turn", -180, 180, title="Pod")
        moves[a + "_prop"] = Move(mv[a + "_prop"].at, mv[a + "_prop"].axis, free=True, on=a, title="Propeller")
    return Model(K.dressed(K.seen(parts)), moves=moves)


def pod_rooms(v):
    return tuple(q for x, y, z, r, top in v.spots for q in ((x - .85 * r, x + 1.45 * r, y - 1.28 * r, y + 1.28 * r, z - 1.28 * r, z + 1.28 * r), (x, x + 1.2 * r, y - .7 * r, y + .7 * r, z + r, top + .3 * r)))


SHIPS = (17, 36)
MODULES = (
    hull("tug_round_hull", "Round tug hull, rubber all round", Tug, _gear, _extent, full=True, interior=boat_full.tug_hold, shell=boat_full.pockets, ships=SHIPS, far=_far, name=lambda g: (g.X(17.3), g.main + .52), stern=lambda g: (0, g.main + .16), size=.34, port=.14, marks=(lambda g: g.X(5.2), lambda g: g.X(15.6)), limits=(110000, 43000, 4600),
         fields=(pick("fender", "Bow fender", (("tyres", "Tyres on the log"), ("log", "The log alone", .4))), pick("tow", "Towing rope", (("in", "On deck"), ("out", "Out over the bow", 0))),
                 pick("stern", "On the aft deck", (("hook", "Towing hook"), ("staple", "A staple", .5))), pick("people", "People on deck", (("crew", "At their work"), ("tow", "At a tow", 0), ("none", "Nobody", .5))))),
    house("tug_bridge", "House with the winch in a tunnel, wheelhouse all of glass", Tug, _house, _span, _rooms, lambda g: 34.0 * g.k * g.kb, lambda g: (g.X(10.8) + 2.6, g.sill + .8), full=True, ships=SHIPS, far=_house_far, limits=(86000, 34000, 3000),
          fields=(pick("mast", "Mast", (("up", "Upright"), ("down", "Laid down aft", .1)), "House"), pick("winch", "Winch", (("double", "Two drums"), ("single", "One drum", .5)), "House"), pick("fire", "Fire monitors", (("yes", "Two"), ("no", "None", .7)), "House"),
                  pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .5)), "House"))),
    Drive("tug_pods", "Two pods in rings under the stern", pods, full=True, ships=(14, 60), weight=0, asks=("spots",), what="pod", count=lambda v: 2, rooms=pod_rooms, mass=lambda v: 7.5 * v.spots[0][3] ** 2, high=lambda v: .01, limits=(26000, 7000, 1400)),
)
