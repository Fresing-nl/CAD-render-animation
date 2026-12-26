"""Standby ship (task 0892e): waits beside platforms to take people out of the water. White house and bridge aft on a poop, a low open side amidships where people come on board, two
rescue craft on the fore deck, a high closed bow. Measured in one maker's drawing (48.2 m), compared with photos of others."""
import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G, hull as H, shared as S
from ..boat_kit import box, by, cyl, light
from ..harbour_kit import Drawn
from ...vehicles.kit import tube
from . import _offshore as O
from ._harbour import house, hull, pick, slabs
from .tug_pods import C

E = np.array


class Low(Drawn):
    def __init__(self, g):
        self.g = g
        super().__init__(g.shape(), g.D, g.T, ((-99, g.A),), (g.x0 + 1.0, g.x0 + 3.0), g.spots(), None, 1.0)

    def solid(self, fine):
        n = 7 if fine[1] < 20 else self.fines[0 if fine[1] < 60 else 1 if fine[1] < 150 else 2]
        M = G.closed(self.shape.rows(G.spread(n), 1 if fine[1] < 20 else 2 if fine[1] < 60 else None if fine[1] < 150 else 2 * self.shape.arc))
        return self.g.cut(self, M)


class Standby:
    """``X(m)`` = metres from the stern on the 48.2 m one → x now; heights are those of real decks, whatever her length."""
    base = 48.2

    def __init__(self, L, B, D, T):
        self.L, self.B, self.D, self.T, self.b, self.x0, self.x1, self.k = L, B, D, T, B / 2, -L / 2, L / 2, L / self.base
        self.main = D - T
        self.A = self.stand = self.main + 2.65                             # poop and fore deck
        self.bridge = self.A + 2.9
        self.top = self.A + 1.85                                           # the bow's edge
        self.waist = (self.X(14.6), self.X(27.2))                          # where her side is low
        self.zone = self.main + 1.18
        self.in_b = min(2.75, .5 * self.b)                                 # half the breadth of the house on the low deck

    def X(self, m):
        return self.x0 + m * self.k

    def spots(self):
        r = 1.32 * min(1.25, self.B / 11)
        return {"prop": ((self.X(4.3), 0.0, -self.T + 1.42 * r, r, -.30 * self.T),)}

    def shape(self):
        b, T, x1, k = self.b, self.T, self.x1, self.k
        keel = C((0, .05, .12, .20, .30, .40, 1), tuple(-T * q for q in (.05, .14, .34, .62, .90, 1, 1)))
        fore = lambda s: x1 - 1.5 * k * max(0.0, 1 - (s * (T + self.top) - T) / self.top) - 2.6 * k * max(0.0, 1 - s / .30) ** 2.2          # noqa: E731
        aft = lambda s: self.x0 + .75 * max(0.0, 1 - s)                                                   # noqa: E731
        return O.lines(b, T, self.top, self.x0, x1, keel, fore, aft, full=.60, nose=1.95, low=(.42, 1.8, .985), rise=.50, corner=.9, bottom=.18, side=.08)

    def outline_top(self):
        """What is cut off above her side, seen from the side."""
        X, A, z = self.X, self.A, self.zone
        a, c = self.waist
        up = A + 1.18
        return [(self.x0 - 9, A + .45), (self.x0 + 1.0, A + .55), (self.x0 + 3.2, up), (a - 1.3, up), (a + .35, z), (c - 1.9, z), (c - .9, A), (X(29.0), A + .10), (X(33.6), self.top), (self.x1 + 9, self.top), (self.x1 + 9, 50), (self.x0 - 9, 50)]

    def windows(self):
        """Portholes aft, in the fore ship too; the anchor's pocket is in ``ports``."""
        return [(self.X(m), self.main + 1.62, .44, .44, .218) for m in (2.6, 4.7, 6.8, 8.9, 11.0, 12.9)] + [(self.X(m), self.main + 1.50, .44, .44, .218) for m in (32.0, 34.4, 36.8)]

    def ports(self):
        a, c = self.waist
        n = 4
        return [(a + 1.6 + (c - a - 4.0) * j / (n - 1), self.main + .20, 1.1, .20, .09, "through", .40) for j in range(n)] + [(self.X(43.2), self.main + .85, 1.7, 1.6, .28, "through", .70)]

    def pocket(self, f, x0, x1, d, z, n=24):
        x = np.linspace(x0, x1, n)
        y = E([max(.05, f.edge(q) - d) for q in x])
        return H.prism([*zip(x, y), *zip(x[::-1], -y[::-1])], z, 99)

    def cut(self, f, M):
        a, c = self.waist
        M = M - H.side_prism(self.outline_top(), -99, 99)
        poop = self.pocket(f, self.x0 + .45, a - .2, .30, self.A)
        w = 3.1 if light() else .30
        low = self.pocket(f, a - .1, c, .30, self.main) - S.box((a - 1, self.X(23.0)), (-self.in_b, self.in_b), (0, 99)) if not light() else S.box((a - .1, c), (-99, 99), (self.zone, 99)) - S.box((a - 1, c + 1), (-self.b + w, self.b - w), (0, 99))
        M = M - poop - low - S.box((a - 1, c), (-99, 99), (self.A, 99))
        M = M - self.pocket(f, c - .8, self.X(33.4), .30, self.A)
        if light():
            return M
        return O.cut_in(f, M, self.ports() + self.windows())

    def form(self):
        return Low(self)


# --------------------------------------------------------------------------------------------- fixed to her
def _gear(v, g, f, parts, moves, lamps):
    X, z, A = g.X, g.main, g.A
    a, c = g.waist
    parts += O.glazed(f, g.ports() + g.windows())
    parts += G.both(K.strip(f.rim(z + .06, .012, .62, by(40, 20, 8), 0)[0], .10, .24)) + G.both(K.strip(f.rim(A - .06, .012, (a - g.x0 - 1.2) / g.L, by(20, 12, 5), 0)[0], .08, .20))
    # the low side: stripes, words, nets rolled up, doors
    parts += _zone(f, g, a + .5, c - 2.4)
    for s in (1, -1):
        q = K.face((X(18.0), s * (g.in_b + .004), z), (-s, 0, 0), (0, 0, 1), 1.0, 2.6)
        q.o = E([X(18.0) + s * 2.4, s * (g.in_b + .004), z])
        c_ = _doors()
        c_.leaf(q, None, 2.4, .12, .80, 1.85, "door_zone_" + "ps"[s < 0], title="Door to the sick bay")
        parts += c_.bits + O.pane_on(q, .8, 1.65, .66, .84, .12) + O.pane_on(q, 4.0, 1.65, .66, .84, .12) + K.wall_lamp(q, 2.4, 2.13, .10)
        moves.update(c_.moves)
        for x in np.linspace(a + 2.6, c - 3.6, 3):                                                # climbing nets, rolled, on her side
            parts += [cyl("NET ROLL", "rope", (x - .85, s * (g.b - .50), g.zone + .02), (x + .85, s * (g.b - .50), g.zone + .02), .15, by(16, 9, 5))] + ([box("NET STRAP", "black", (.06, .36, .36), (x + d, s * (g.b - .50), g.zone + .02), .02) for d in (-.6, 0, .6)] if not light() else [])
        parts += K.stairs((a + .9, s * (g.in_b + .60), z), (a - 2.05 if False else a + .9 + .001, s * (g.in_b + .60), z + .001), .6, 1) if False else []
        parts += K.stairs((c - 2.6, s * (g.in_b + .75), z), (c - .72, s * (g.in_b + .75), A), .72, 10, "hull")
    # deck over the low house, its rails
    y = g.in_b
    parts += [box("WALK DECK", "deck", (X(23.0) - a + .3, 2 * y + 1.0, .10), ((X(23.0) + a) / 2, 0, A - .05), .01)]
    parts += G.both(K.rail([(a + .1, y + .42, A), (X(23.0) + .05, y + .42, A)], 1.05, step=1.4)) + [box("WALK DECK", "deck", (c - X(23.0), 1.9, .10), ((X(23.0) + c) / 2 - .1, 0, A - .05), .01)]
    parts += G.both(K.rail([(X(23.0) + .05, .95 + .42 * 0, A), (c - .85, .95, A)], 1.05, step=1.3))
    parts += [cyl("DECK POST", "hull", (X(m), s * (y + .40), z), (X(m), s * (y + .40), A - .05), .07, by(14, 8, 5)) for m in (16.4, 19.8, 22.6) for s in (1, -1)] if not light() else []
    parts += [cyl("DECK POST", "hull", (X(25.0), s * .8, z), (X(25.0), s * .8, A - .05), .09, by(14, 8, 5)) for s in (1, -1)]
    # the crane stands between the house and the craft
    work = v.crane == "work"
    k = 1.42 * min(1.2, g.B / 11)
    at = (X(22.3), -1.25, A)
    cr = K.Crane(at, k, -70.0 if work else 180.0 if False else 0.0, 48.0 if work else None, 4.0 if work else None, 2.0 if work else 0.0, fold=-1, mat="signal")
    p, mv = cr.build()
    parts += p + [box("CRANE FOOT", "hull", (1.5, 1.5, .10), (at[0], at[1], A + .04), .02), cyl("CRANE FOOT", "hull", (at[0], at[1], z), (at[0], at[1], A), .42, by(26, 14, 7))]
    moves.update(mv)
    e = cr.points(*cr.REST[:2])["elbow"]
    if not work:
        h = max(.2, e[1] - .28 * k)
        parts += [box("CRANE CRADLE", "hull", (.3, .8, h + .1), (at[0] + e[0], at[1] + .1, A + h / 2 - .05), .02)]
    # two rescue craft with a davit each
    for s, n in ((1, "p"), (-1, "s")):
        out = v.boat in ("out", "both") and (s == 1 or v.boat == "both")
        x = X(30.0)
        y = g.b - 1.75
        dv = (x - 3.0, s * (y - 1.15), A)
        turn = s * (62.0 if out else 24.0)
        p, mv = O.davit(dv, turn, 3.3, 3.55, node="davit_" + n)
        parts += p
        moves.update(mv)
        if out:
            tip = E(dv) + E([np.cos(np.radians(turn)), np.sin(np.radians(turn)), 0]) * 3.55
            parts += O.rescue_boat((tip[0], tip[1] if abs(tip[1]) > g.b + 1.2 else s * (g.b + 1.35), A - 2.1), 0, 1.0) + O.davit_wire(dv, turn, 3.3, 3.55, A - .1 + .6)
        else:
            parts += O.rescue_boat((x, s * y, A + .12)) + O.cradle((x, s * y, A))
        parts += K.rail([(x - 3.6, s * (f.edge(x - 3.6) - .16), A + .02), (x + 1.4, s * (f.edge(x + 1.4) - .16), A + .02)], 1.05, step=1.3)
    # the house under the whaleback: its aft wall with doors, the low top
    x = X(33.4)
    q = K.face((x + .0, 4.4, A), (0, -1, 0), (0, 0, 1), 8.8, 1.80)
    c_ = _doors()
    for i, a_ in enumerate((1.6, 7.2)):
        c_.leaf(q, None, a_, .04, .76, 1.62, "door_bow_" + "ps"[i], title="Door to the bosun's store")
    parts += c_.bits
    moves.update(c_.moves)
    _bow(v, g, f, parts, moves, lamps)
    # mooring gear on the poop, craft and people
    parts += G.both(K.bitts((X(2.2), f.edge(X(2.2)) - .95, A), 6, 1.2, "gear") + K.bitts((X(12.6), g.b - .85, A), 0, 1.2, "gear")) + G.capstan((X(1.7), 1.3, A), .9) + (K.coil((X(1.9), -1.2, A), .4, 6, .045, "rope", 3) if not light() else [])
    if v.people != "none":
        G.people(v, [(((X(17.0), g.b - 1.25, z, 80),), "OPERATOR", 1.80, 0), (((X(20.6), g.b - 1.3, z, 100),), "STANDING", 1.76, 1), (((X(24.4), -.35, A, 10),), "OPERATOR", 1.82, 2), (((X(2.8), .1, A, 200),), "WALKING", 1.78, 3)], parts, A)


def _doors():
    return K.House([K.Ring(0, ((0, 0), (1, 0), (1, 1), (0, 1))), K.Ring(1, ((0, 0), (1, 0), (1, 1), (0, 1)))], .01, .02, mat="house")


def _zone(f, g, x0, x1):
    """Where people are taken on board: yellow and black posts at both ends, the words between them."""
    out, z = [], g.zone
    for x in (x0, x1):
        for s in (1, -1):
            n = 7
            for j in range(n):
                a, b = .10 + (z - .16) * j / n, .10 + (z - .16) * (j + 1) / n
                y = f.side(x, (a + b) / 2)
                out.append(box("ZONE STRIPE", ("yellow", "black")[j % 2], (.36, .025, b - a), (x, s * (y + .004), (a + b) / 2), .0, seg=0))
    if light():
        return out
    m, zz = (x0 + x1) / 2, .5 * (z + .1) + .02
    for s in (1, -1):
        def place(a, t, s=s):
            x = m - s * a
            return (x, s * (f.side(x, zz + t) + .012), zz + t), (0, s, 0)
        out += F.letters("RESCUE ZONE", .62, place)
    return out


def _bow(v, g, f, parts, moves, lamps):
    """Rails on the high bow, a low house with a sloping front on it, anchors, the fore mast."""
    X, t = g.X, g.top
    e = lambda m, d=.35: max(.1, f.edge(X(m)) - d)                                                         # noqa: E731
    a, c = X(33.9), X(39.6)
    P = [(c, .9), (c - .8, e(39.0, 1.5)), (a, e(34.0, .75)), (a, 0)]
    half = [*P[:3]]
    M = H.prism(K.mirrored(half), t - .05, t + .92)
    parts += [G.part("WHALEBACK", "hull", *H.arrays(M - S.box((a + .4, c - 1.2), (-1.5, 1.5), (t + .90, 99))), 30), K.hatch((X(36.6), 0, t + .92), .95, .85, .22, 0, "hull", "deck")[0]]
    if not light():
        parts += K.hatch((X(36.6), 0, t + .92), .95, .85, .22, 0, "hull", "deck")[1:]
        parts += [q for s in (1, -1) for q in K.mushroom((X(35.2), s * 1.9, t + .92), .12, .5)]
    parts += G.both(K.rail([(X(m), e(m, .22), t) for m in np.linspace(40.2, 46.6, 6)], 1.05, step=1.4)) + K.rail([(X(46.6), e(46.6, .22), t), (X(46.6), -e(46.6, .22), t)], 1.05, step=.9)
    parts += G.both(K.rail([(a + .1, e(34.0, .92), t + .92), (c - .95, e(39.0, 1.62), t + .92), (c - .1, .8, t + .92)], 1.0, step=1.3)) + K.rail([(c - .1, .8, t + .92), (c - .1, -.8, t + .92)], 1.0, step=.8)
    parts += G.anchor_gear((X(41.4), 0, t), 0, 1.0) + G.both(K.bitts((X(43.4), e(43.4, .75), t), -26, 1.05, "gear"))
    m = E([X(45.2), 0, t])
    parts += [tube("FOREMAST", "house", [m, m + [0, 0, 4.2]], [.10, .06], by(14, 8, 5))] + ([tube("FOREMAST STAY", "house", [m + [0, 0, 2.6], m + [-1.2, s * .6, 0]], .035, by(8, 6, 4)) for s in (1, -1)])
    lamps.append(F.nav(parts, "masthead_fore", "masthead", tuple(m + [.09, 0, 4.0])))
    from .supply import _anchor
    parts += _anchor(f, g, 43.2, .85, 1.25)


# --------------------------------------------------------------------------------------------- house and bridge
def _outline(g):
    a = g.X(9.1) if g.k < 1 else g.X(20.2) - 11.1 * min(1.15, g.k)
    w = min(g.b - .42, 5.3)
    c = g.X(20.2)
    return [(c, 1.9), (c - 1.25, 3.15), (c - 5.0, 3.15), (c - 6.8, w), (c - 9.9, w), (a, 3.7)]


def _house(v, g, parts, moves, lamps):
    X, A, z = g.X, g.A, g.bridge
    a, c = X(3.4), X(19.4)
    w = g.b - 1.45
    q0 = [(c, 2.0), (c - 1.3, 3.2), (X(14.7), 3.2), (X(13.9), w), (a + 1.0, w), (a, w - .8)]

    def work(q):
        for d in ((1, 0), (.7, .7), (.7, -.7), (0, 1), (0, -1), (-1, 0)):
            i = G.facing(q, d)
            u = q.wall(0, i)
            door = d[0] == -1 or d[0] == 0
            at = u.w * (.30 if d[0] == -1 else .5)
            if door:
                G.side_door(q, i, at, .12, "door_poop_" + ("a" if d[0] < 0 else "p" if d[1] > 0 else "s"), "Door", (.60, .84), .80, 1.85)
            n = max(1, int(u.w / 1.55))
            for j in range(n):
                s = u.w * (j + .5) / n
                if not door or abs(s - at) > .95:
                    G.square(q, i, s, 1.62, .60, .80, .12)
    p, mv = G.deckhouse(K.mirrored(q0), A, z, work, r=.14, edge=.12, roof="deck", rim=True)
    parts += p
    moves.update(mv)
    T0 = _outline(g)
    back = T0[-1][0]
    parts += K.rail([(back - .15, g.b - 1.62, z + .02), (a + 1.05, g.b - 1.62, z + .02), (a + .15, w - .9, z + .02), (a + .15, -w + .9, z + .02), (a + 1.05, -g.b + 1.62, z + .02), (back - .15, -g.b + 1.62, z + .02)], 1.05, step=1.5)
    parts += O.rafts((a + 3.0, w - .85, z), 2, 0) + O.rafts((a + 3.0, -w + .85, z), 2, 0)
    if not light():
        parts += [q for s in (1, -1) for q in K.mushroom((a + 1.6, s * 1.5, z), .16, .55)] + K.life_ring(K.face((c + .02, .6, A), (0, -1, 0), (0, 0, 1), 1.2, 2.0), .6, 1.5) if hasattr(K, "life_ring") else []
        parts += F.flag((a + .1, 0, z), 2.2) if hasattr(F, "flag") else []
    sill, head = z + .62, z + 2.22
    p, mv, r, T = G.bridge(T0, z, sill, head, .46, .10, .24, "", panes=1.25, over=.20, fascia="funnel", slope=.30, helm=v.helm == "yes", chairs=2, desk=2.8, posts=.11)
    parts += p
    moves.update(mv)
    # roof: funnel with its fin, mast, dome, lights, rail
    x = T0[0][0] - 7.8
    parts += [G.part("FUNNEL", "funnel", *H.arrays(H.side_prism([(x - 2.4, r - .05), (x - .5, r - .05), (x - .9, r + 2.4), (x - 2.9, r + 3.0)], -.75, .75)), 30), G.part("FUNNEL BAND", "band", *H.arrays(H.side_prism([(x - 2.70, r + 1.55), (x - .73, r + 1.55), (x - .81, r + 2.05), (x - 2.81, r + 2.05)], -.765, .765)), 30)]
    parts += O.exhausts((x - 1.85, 0, r + 2.3), 2, .19, 1.1, -.5, .52)
    p, mv, tip = O.tower(x + .95, r - .04, 7.8, (1.9, 1.5), (.70, .60), "house", 2, -.95)
    parts += p
    moves.update(mv)
    f0 = T0[0][0]
    if not light():
        parts += K.dome((f0 - 3.4, 0, r - .02), .52, 1.2) + F.horn((f0 - 1.0, .7, r)) + K.whip((f0 - 1.4, 1.6, r), 3.2, (-.25, 0)) + K.whip((x - 1.6, 1.9, r), 4.8, (-.8, 0)) + K.whip((x - 1.6, -1.9, r), 4.0, (-.8, 0))
        O_ = [(q[0], q[1]) for q in K.ring_out(T, -.28)]
        F_ = [q for q in O_ if q[0] > f0 - 6.0]
        F_ = sorted([q for q in F_ if q[1] <= 0], key=lambda q: q[0]) + sorted([q for q in F_ if q[1] > 0], key=lambda q: -q[0])
        parts += K.rail([(*q, r - .01) for q in F_], 1.0, (.5,), 1.4, .020, feet=False)
    for n, y in (("search_p", 1), ("search_s", -1)):
        q, mv = F.search(parts, n, (f0 - .55, y * 1.5, r - .02), .20, n)
        lamps.append(q)
        moves[n] = mv.get(n) or mv["search"]
    lamps += O.ship_lights(parts, (f0 - 8.4, T0[4][1] + .42, z + 2.4), tuple(tip + [.12, 0, -.55]), (X(3.4) - .02, 0, z - .45), tuple(tip + [0, 0, .12]), None, tuple(tip + [.10, .55, -2.4]))
    parts += [tube("LAMP POST", "house", [tuple(tip + [.10, .55, -2.6]), tuple(tip + [.10, .55, -1.1])], .025, by(8, 6, 4)), tube("LAMP POST", "house", [tuple(tip + [.10, .55, -2.55]), tuple(tip + [0, 0, -2.55])], .025, by(8, 6, 4)), tube("LAMP POST", "house", [tuple(tip + [.10, .55, -1.2]), tuple(tip + [0, 0, -1.2])], .025, by(8, 6, 4))]
    lamps += O.spread_floods(parts, ((T0[4][0] + .4, g.b - 1.6, r + .15, (.2, 1, -.9)), (T0[3][0] - .3, g.b - 1.6, r + .15, (.6, 1, -.9)), (f0 - .4, .6, r + .15, (1, .15, -.6))))


def _span(g):
    return g.X(3.4), g.X(20.2)


def _rooms(v, g):
    r = g.bridge + 2.80
    a, c = _span(g)
    f0 = c
    return [(a - .3, c + .5, -g.b + .9, g.b - .9, g.A, g.bridge + 1.3), (_outline(g)[-1][0] - .6, c + .6, -g.b - .1, g.b + .1, g.bridge + .3, r + .4), (f0 - 12.0, f0, -2.6, 2.6, r - .2, r + 5.9), (f0 - 9.6, f0 - 5.0, -1.9, 1.9, r, r + 10.6)]


def _house_far(v, g):
    z, c = g.bridge, g.X(20.2)
    return slabs(("HOUSE", "house", g.X(3.4), g.X(18.6), g.b - 1.5, g.A, z), ("GLASS BAND", "frame", c - 11, c - .8, 4.2, z, z + 2.2), ("ROOF", "funnel", c - 11, c, 4.4, z + 2.2, z + 2.7), ("FUNNEL", "funnel", c - 10.4, c - 8.4, .75, z + 2.7, z + 5.4), ("MAST", "house", c - 7.6, c - 6.4, .5, z + 2.7, z + 6.5), ("MAST", "house", c - 7.8, c - 7.4, .2, z + 6.5, z + 10.4))


def _far(v, g):
    return slabs(("WALK DECK", "deck", g.waist[0], g.X(23), g.in_b, g.main, g.A), ("RESCUE BOAT", "orange", g.X(27), g.X(33), (g.b - 2.8, g.b - .8), g.A + .3, g.A + 1.6), ("RESCUE BOAT", "orange", g.X(27), g.X(33), (-g.b + .8, -g.b + 2.8), g.A + .3, g.A + 1.6))


def INDOORS(v):
    g = Standby(v.length, v.beam, v.depth, v.draught)
    m = sum(_span(g)) / 2
    return [(g.X(20.2) - d - m, y, g.bridge + 1.9 - g.stand, 130) for d in (2.4, 7.0) for y in (-1.8, 1.8)] + [(d, y, 2.2, 100) for d in (-5, 0, 4) for y in (-2.4, 2.4)]


MODULES = (
    hull("standby_hull", "Low open side amidships, high closed bow", Standby, _gear, lambda g, f: (g.x0 - .15, g.x1 + .15, g.b + .15, g.top + 5.0, g.T + .02), ships=(38, 64), far=_far, limits=(110000, 46000, 4600), high=lambda g: g.main + .3, name=lambda g: (g.X(44.6), g.top - .62), stern=lambda g: (0, g.main + 1.2), size=.46, port=.28,
         marks=(lambda g: g.x0 + 1.8, lambda g: g.x1 - 4.6 * g.k), fields=(pick("boat", "Rescue craft", (("in", "Both in their places"), ("out", "One hanging over the side", .3), ("both", "Both over the side", .1))), pick("crane", "Deck crane", (("rest", "Folded on its stand"), ("work", "At work", .3))),
                                                                              pick("people", "People on deck", (("crew", "At their work"), ("none", "Nobody", .5))))),
    house("standby_house", "White house on the poop, bridge with wings", Standby, _house, _span, _rooms, lambda g: 62 * g.k, lambda g: (g.X(20.2) - 1.0, g.bridge + 1.5), ships=(38, 64), far=_house_far, over=True, limits=(82000, 33000, 3200), high=.3, fields=(pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .5)), "House"),)),
)
