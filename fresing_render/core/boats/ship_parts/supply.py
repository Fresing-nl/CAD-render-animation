"""Supply ships and the anchor handler (task 0892e): the house right forward on a high closed fore body, behind it a long low deck of planks between thick side walls. One set of numbers
(``Supply``), other bows: upright (``Axe``), leaning back over the house (``Back``), flared with a bulwark and a white house stepped back (``Flared``); ``Handler`` has low rails, a roller in
an open stern and the big winch under the house. Measured in several makers' drawings and mixed. Their houses: ``supply_house.py``."""
import math

import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G, hull as H, shared as S
from ..boat_kit import box, by, cyl, light
from ..harbour_kit import Drawn
from ...vehicles.kit import tube
from . import _offshore as O
from ._harbour import hull, pick, slabs
from .tug_pods import C

E = np.array
UP = (.12, .25, .40, .60, .80)                                             # rows between the corner of her bottom and the deck


class Bay(Drawn):
    """A hull with a sunk deck between its side walls: ``g`` = the ship's numbers, which say what is cut away."""
    def __init__(self, g):
        self.g = g
        super().__init__(g.shape(), g.D, g.T, ((-99, g.main), (g.back - .7, g.fore)), (g.x0 + 1.2, g.front_deck - 1.0), g.spots(), None, g.heavy)

    def areas(self):
        from ..ship_form import Area
        a, b = self.plan.main
        return (Area("main", a, b, self.g.main, self.g.bay - .2),)

    def solid(self, fine):
        n = 7 if fine[1] < 20 else self.fines[0 if fine[1] < 60 else 1 if fine[1] < 150 else 2]
        M = G.closed(self.shape.rows(G.spread(n), 1 if fine[1] < 20 else 2 if fine[1] < 60 else None if fine[1] < 150 else 2 * self.shape.arc))
        return self.g.cut(self, M)


class Supply:
    """All her numbers. ``X(m)`` = metres from the stern on the one she is drawn from (``base`` long) → x now; heights are those of real decks, whatever her length."""
    base, step_m, wall, back_m, front_m, heavy = 80.1, 55.9, 1.30, 53.4, 67.6, 1.0
    lift, lean, bow_drop, tail = 11.0, 2.1, 1.6, 10.8                    # bridge deck over the main deck, how far the house leans out aft, how much lower her nose is, the higher wall aft
    pod, planked = 1.15, True

    def __init__(self, L, B, D, T):
        self.L, self.B, self.D, self.T = L, B, D, T
        self.b, self.x0, self.x1 = B / 2, -L / 2, L / 2
        self.k = L / self.base
        self.main = D - T
        self.A = self.main + 2.8                                          # the deck over the main deck = the top of the side walls
        self.bridge = self.main + self.lift
        self.fore = self.stand = self.top_of()
        self.step, self.bay = self.X(self.step_m), self.b - self.wall
        self.front_deck = self.step
        self.back, self.front = self.X(self.back_m), self.X(self.front_m)

    def top_of(self):
        return self.bridge

    def bar_top(self):
        return self.A

    def X(self, m):
        return self.x0 + m * self.k

    def spots(self):
        r = self.pod * min(1.2, self.B / 16.2)
        return {"pod": tuple((self.X(3.3), s * .50 * self.b, -self.T + 1.32 * r, r, -.40 * self.T) for s in (1, -1))}

    # ---- her lines
    keel = staticmethod(lambda T: C((0, .05, .10, .16, .24, .33, 1), tuple(-T * q for q in (.30, .37, .47, .63, .86, 1, 1))))

    def shape(self):
        b, T, x1, k = self.b, self.T, self.x1, self.k
        s0 = lambda u: np.clip((u - .80) / .20, 0, 1)                                                # noqa: E731
        fore = lambda s: x1 - 1.8 * k * (1 - s) - 4.2 * k * max(0.0, 1 - s / .47) ** 1.15             # noqa: E731
        return O.lines(b, T, lambda u: self.fore - self.bow_drop * s0(u) ** 1.6, self.x0, x1, self.keel(T), fore, full=.68, nose=2.75, low=(.65, 2.5, .990), rise=.55, bottom=.16, side=.05, up=UP, bulge=.62)

    # ---- what is cut away
    def walls(self):
        """Seen from the side: what is open over the side walls, up to the leaning back of the house."""
        A, a = self.A, self.x0 + self.tail
        p = [(self.x0 - 9, A + 1.0), (a - 1.0, A + 1.0), (a, A)] if self.tail else [(self.x0 - 9, A)]
        return [*p, (self.step, A), (self.step - self.lean * (self.fore + 9 - A) / (self.bridge - A), self.fore + 9), (self.x0 - 9, self.fore + 9)]

    def windows(self):
        """((x, z, wide, high, corner, kind, depth, sides), …) on her sides."""
        X, z = self.X, self.main
        a, c = X(57.2), X(74.6)
        n = int(round((c - a) / 1.45))
        got = [(a + (c - a) * (j + .5) / n, z + 7.25, 1.16, 1.02, .14) for j in range(n)]
        got += [(X(m), z + 9.62, .52, .66, .12) for m in (60.2, 63.3, 66.7)]
        got += [(X(m), z + 4.45, .46, .46, .228) for m in (57.6, 60.3, 62.6, 64.2, 67.2)] + [(X(m), z + 1.75, .46, .46, .228) for m in (62.8, 64.8, 68.5)]
        return got

    def ports(self):
        """Openings to the mooring deck, niches with bollards, freeing slots, the anchor's pocket."""
        X, z = self.X, self.main
        n = int((self.step - 3 - X(1.5)) / 3.1)
        got = [(X(m), z + 1.72, 2.5, 1.55, .38, "through", 1.0) for m in (5.4, 22.6, 38.8)]
        got += [(X(1.5) + 3.1 * j + 1.4, z + .23, 1.9, .24, .10, "through", .40) for j in range(n)]
        return got + [(X(76.6), z + 7.25, 1.5, .62, .16, "dark", .5), (X(75.4), z + 1.0, 2.5, 2.1, .45, "through", .95)]

    niches = (5.4, 22.6, 38.8)
    anchor = (75.4, 1.0)

    def craft(self):
        """The rescue craft's place in the house's side: x from, to."""
        return self.step - 2.0, self.step + 6.0

    def cut(self, f, M):
        z = self.main
        M = M - H.side_prism(self.walls(), -99, 99)
        M = M - S.box((self.x0 + .45, self.step), (-self.bay, self.bay), (z, self.A + .01)) - S.box((self.x0 - 9, self.x0 + self.tail + .01), (-self.bay, self.bay), (self.A - .1, 99)) - S.box((self.x0 - 9, self.x0 + 1), (-self.bay, self.bay), (z + 1.15, 99))
        a, c = self.craft()
        for s in (1, -1):
            y = sorted((s * (self.b - 2.9), s * 99))
            M = M - S.box((a, c if s > 0 else a + 4.4), y, (self.A, self.A + 2.72))
        if light():
            return M
        x = np.linspace(self.front + .7, self.x1 - .9, 24)                                       # the whaleback lies sunk between her edges
        y = E([max(.05, f.edge(q) - .55) for q in x])
        M = M - (H.prism([*zip(x, y), *zip(x[::-1], -y[::-1])], z, 99) - M.translate([0, 0, -.42]))
        return O.cut_in(f, M, self.ports() + self.windows_seen())

    def windows_seen(self):
        """Not where the rescue craft's room is."""
        a, c = self.craft()
        return [q for q in self.windows() if a == c or not (a - .6 < q[0] < c + .6 and self.A - .5 < q[1] < self.A + 3.2)]

    def form(self):
        return Bay(self)


class Axe(Supply):
    pass


class Back(Supply):
    """Her stem leans back over the house: the forward-most point lies just over the water."""
    base, step_m, back_m, front_m, bow_drop = 83.6, 55.0, 53.6, 68.4, 1.2

    def shape(self):
        b, T, x1, k = self.b, self.T, self.x1, self.k
        H0 = self.fore - self.bow_drop + T
        w = (T + 2.2) / H0                                                                        # where she is longest, as a share of her height

        def fore(s):
            low = 5.0 * k * max(0.0, 1 - s / w) ** 2.2
            t = max(0.0, (s - w) / (1 - w))
            return x1 - low - 13.0 * k * t ** 1.9
        s0 = lambda u: np.clip((u - .82) / .18, 0, 1)                                                # noqa: E731
        return O.lines(b, T, lambda u: self.fore - self.bow_drop * s0(u) ** 2, self.x0, x1, self.keel(T), fore, full=.64, nose=2.9, low=(.63, 2.7, .990), rise=.45, bottom=.16, side=.05, up=(.08, .16, .25, .35, .45, .55, .64, .72, .79, .86, .93), bulge=.62)

    def windows(self):
        X, z = self.X, self.main
        got = [(X(m), z + 7.15, .62, .82, .14) for m in np.linspace(57.0, 69.5, max(5, int(8 * self.k)))]
        got += [(X(m), z + 4.45, .62, .82, .14) for m in np.linspace(58.4, 67.6, max(5, int(7 * self.k)))] + [(X(m), z + 1.75, .46, .46, .228) for m in (61.0, 63.4, 65.8, 68.2)]
        return got + [(X(m), z + 9.75, .62, .60, .12) for m in (59.0, 62.0, 65.0)]

    def ports(self):
        return [q for q in super().ports() if not (len(q) > 5 and q[5] == "dark") and abs(q[0] - self.X(Supply.anchor[0])) > .1] + [(self.X(72.2), self.main + 5.0, 2.2, .75, .20, "dark", .5), (self.X(75.2), self.main + 1.0, 2.2, 1.8, .42, "through", .85)]
    anchor = (75.2, 1.0)


class Flared(Supply):
    """The older look: an open mooring deck behind a flared bow with its bulwark; the white house stands back on it."""
    base, step_m, wall, back_m, front_m, lift, tail, pod = 61.0, 36.4, 1.0, 37.0, 46.0, 8.4, 0.0, .95
    niches, anchor = (4.6, 26.0), (55.2, .72)

    def top_of(self):
        return self.A

    def shape(self):
        b, T, x1, k = self.b, self.T, self.x1, self.k
        fore = lambda s: x1 - 1.3 - 5.6 * k * (1 - s) ** 1.25 - 2.2 * k * max(0.0, 1 - s / .3) ** 2          # noqa: E731
        return O.lines(b, T, self.fore, self.x0, x1, self.keel(T), fore, full=.52, nose=2.7, low=(.38, 1.55, .985), rise=.42, bottom=.16, side=.08, up=UP, bulge=1.0)

    def rise(self, x):
        """The bulwark's top round the fore deck: low beside the house, up to the stem."""
        t = max(0.0, (x - self.X(40)) / (self.x1 - self.X(40)))
        return self.A + .95 + 1.35 * t ** 1.5

    def walls(self):
        A = self.A
        return [(self.x0 - 9, A), (self.x1 + 9, A), (self.x1 + 9, A + 20), (self.x0 - 9, A + 20)]

    def craft(self):
        return 0, 0

    def windows(self):
        return [(self.X(m), self.main + 1.62, .46, .46, .228) for m in (39.0, 41.2, 43.4, 45.6, 47.6)]

    def ports(self):
        X, z = self.X, self.main
        n = int((self.step - 2.5 - X(1.5)) / 2.7)
        return [(X(m), z + 1.72, 2.2, 1.35, .34, "through", .72) for m in self.niches] + [(X(1.5) + 2.7 * j + 1.2, z + .23, 1.6, .24, .10, "through", .40) for j in range(n)] + [(X(55.2), z + .72, 1.9, 1.7, .40, "through", .8)]

    def cut(self, f, M):
        z = self.main
        M = M - H.side_prism(self.walls(), -99, 99) - S.box((self.x0 + .45, self.step), (-self.bay, self.bay), (z, 99)) - S.box((self.x0 - 9, self.x0 + 1), (-self.bay, self.bay), (z + 1.15, 99))
        return M if light() else O.cut_in(f, M, self.ports() + self.windows_seen())


class Handler(Supply):
    """Tows and lays out the anchors of platforms: a shorter deck, low rails of thick bars, an open round stern with its roller, the winch in a tunnel under the house."""
    crown = .60
    base, step_m, wall, back_m, front_m, tail, bow_drop, lift, lean = 66.0, 42.4, .95, 39.3, 53.2, 0.0, 3.2, 11.2, 2.6
    niches, anchor = (), (62.6, 1.65)
    tunnel = 3.1                                                           # half the breadth of the winch's room

    def __init__(self, *a):
        super().__init__(*a)
        self.low = self.main + .95                                        # her plate side goes no higher; bars over it
        self.front_deck = self.X(35.2)
        self.shelter = self.X(35.4)                                        # from here on there is a deck over the main deck

    def bar_top(self):
        return self.low + .24

    def spots(self):
        r = 1.6 * min(1.15, self.B / 16.4)
        return {"prop": tuple((self.X(5.9), s * .48 * self.b, -self.T + 1.38 * r, r, -.42 * self.T) for s in (1, -1))}
    keel = staticmethod(lambda T: C((0, .04, .09, .16, .26, .36, 1), tuple(-T * q for q in (.12, .30, .42, .62, .90, 1, 1))))

    def shape(self):
        b, T, x1, k = self.b, self.T, self.x1, self.k
        s0 = lambda u: np.clip((u - .78) / .22, 0, 1)                                                # noqa: E731
        fore = lambda s: x1 - .9 * k * (1 - s) - 3.4 * k * max(0.0, 1 - s / .24) ** 2.2               # noqa: E731
        return O.lines(b, T, lambda u: self.fore - self.bow_drop * s0(u) ** 1.5, self.x0, x1, self.keel(T), fore, full=.62, nose=2.4, low=(.60, 2.4, .990), rise=.55, corner=2.2, bottom=.16, side=.05, up=UP, bulge=.62)

    def walls(self):
        A, s = self.A, self.shelter
        return [(self.x0 - 9, self.low), (s, self.low), (s, A), (self.step, A), (self.step - self.lean * (self.fore + 9 - A) / (self.bridge - A), self.fore + 9), (self.x0 - 9, self.fore + 9)]

    def windows(self):
        X, z = self.X, self.main
        got = [(X(m), z + 7.0, .62, .80, .14) for m in (45.4, 46.8, 48.2, 50.8, 53.4, 55.2, 57.2)] + [(X(m), z + 9.75, .62, .80, .12) for m in (44.2, 47.4, 50.0)]
        return got + [(X(m), z + 4.35, .46, .46, .228) for m in (46.8, 48.1, 50.6, 52.4, 56.5)] + [(X(m), z + 1.7, .46, .46, .228) for m in (47.5, 52.0, 57.3)]

    def ports(self):
        X, z = self.X, self.main
        return [(X(63.4), z + 7.0, 1.3, .55, .15, "dark", .5), (X(62.6), z + 1.65, 2.2, 1.9, .42, "through", .9)]

    def craft(self):
        return self.shelter + 1.2, self.shelter + 1.2

    def cut(self, f, M):
        z, t = self.main, self.tunnel
        M = M - H.side_prism(self.walls(), -99, 99)
        M = M - S.box((self.x0 + 2.4, self.shelter), (-self.bay, self.bay), (z, 99)) - S.box((self.x0 - 9, self.x0 + 3), (-2.75, 2.75), (z, 99))
        M = M - S.box((self.shelter - 1, self.X(45.2)), (-t, t), (z, self.A + .02)) - S.box((self.X(36.3), self.X(43.4)), (-t, t), (z, self.A + 2.4))
        r = 1.0 * min(1.1, self.k)
        M = M - S.box((self.x0 - 9, self.x0 + r * 1.62 + .08), (-2.62, 2.62), (z - r * 2.0 - .12, 99))       # the well her roller lies in
        # the round of her stern: from the side walls in to the roller
        if light():
            return M
        x = np.linspace(self.front + .7, self.x1 - .9, 24)
        y = E([max(.05, f.edge(q) - .55) for q in x])
        M = M - (H.prism([*zip(x, y), *zip(x[::-1], -y[::-1])], z, 99) - M.translate([0, 0, -.42]))
        return O.cut_in(f, M, self.ports() + self.windows_seen())


# --------------------------------------------------------------------------------------------- what is fixed to her
def _bars(f, g, places, lean=.62):
    """Pairs of rubber bars that run down her side, leaning: a boat that lies alongside rubs on them."""
    out = []
    for m in places:
        for d in (0, 1.75):
            x = g.X(m) + d
            z = np.linspace(g.main - 1.25, g.bar_top() - .30, by(9, 5, 3))
            P = E([(x + lean * (q - z[0]) / (z[-1] - z[0]), f.side(x + lean * (q - z[0]) / (z[-1] - z[0]), q) + .05, q) for q in z])
            out.append(tube("FENDER", "fender", P, .15, by(14, 9, 5)))
            if K.close():
                out += [box("FENDER CLAMP", "steel", (.42, .05, .07), tuple(p + [0, .03, 0]), .01) for p in P[1:-1:2]]
    return G.both(out)


def _anchor(f, g, m, h, k=1.6):
    """Her anchor, drawn up flat in its pocket."""
    x, z = g.X(m), g.main + h
    if light():
        return []
    q = O.on_side(f, x, z, 1, 1, 1)
    R = np.stack([q.u, q.v, q.n], 1)
    c = E([x, f.side(x, z), z]) - q.n * .42
    P = [box("ANCHOR", "gear", (.24, 1.35, .22), (0, .12, .12), .04), box("ANCHOR", "gear", (1.55, .42, .36), (0, -.62, .10), .08), *[p for s in (-1, 1) for p in (F.outward(K.beam("ANCHOR", "gear", (0, 0), (1.05, 0), .30, .22, .14, .10)).moved(R=E([[0, s * .35, 1], [1, 0, 0], [0, 1, 0]], float), t=(s * .55, -.55, .12)),)]]
    P = [p.moved(np.eye(3) * (k / 1.6)) for p in P]
    pipe = cyl("HAWSE PIPE", "hull", tuple(c + q.n * .02), tuple(c - q.n * 1.1), .30, by(24, 14, 6))
    return G.both([p.moved(R, c) for p in K.boxed(P)] + [pipe])


def _aft_wall(g, moves, storeys=3, stair=True):
    """The back of the house that leans out over the deck: doors, windows, galleries with stairs between them."""
    out, A = [], g.A
    slope = g.lean / (g.bridge - A)
    at = lambda z: g.step - slope * max(0.0, z - A)                                                    # noqa: E731
    v = E([-slope, 0, 1.0])
    v = v / np.linalg.norm(v)
    w = 2 * g.b - 1.0
    q = K.face((at(A) - .005, w / 2, A), (0, -1, 0), tuple(v), w, (g.bridge - A) / v[2])
    low = K.face((g.step - .005, w / 2, g.main), (0, -1, 0), (0, 0, 1), w, 2.8)
    c = K.House([K.Ring(0, ((0, 0), (1, 0), (1, 1), (0, 1))), K.Ring(1, ((0, 0), (1, 0), (1, 1), (0, 1)))], .01, .02, mat="hull")      # (only its door maker is used)
    mid = w / 2
    for wall, a, z, n in ((low, mid - 1.6, .12, "door_deck_p"), (low, mid + 2.6, .12, "door_deck_s"), (q, mid + 1.2, .10, "door_a"), (q, mid - 1.2, 2.9, "door_b")):
        c.leaf(wall, None, a, z, .80, 1.85, n, title="Door to the deck")
        out += K.wall_lamp(wall, a, z + 2.1, .10)
    out += c.bits
    moves.update(c.moves)
    for a, b_ in ((mid - 3.4, 1.55), (mid - 2.2, 1.55), (mid + 3.2, 1.55), (mid + 3.0, 4.35), (mid + 1.4, 4.35), (mid - 3.6, 4.35), (mid - 2.4, 7.0), (mid + 2.4, 7.0), (mid, 7.0)):
        if b_ < q.h - .7:
            out += O.pane_on(q, a, b_, .62, .82, .12)
    if not light():
        for a in (mid - 4.6, mid + 4.4):
            out += K.louvre(low, a - .6, .9, 1.2, 1.1)
        out += K.hose_reel(low, mid + .5, 1.2) + K.extinguisher(low, mid - .5, .9)
    # galleries of grating with their rails, stairs to the deck
    for n, z in enumerate((A, A + 2.8)):
        x1, x0_ = at(z), at(z) - (1.5 if n == 0 else 1.15)
        y = min(g.bay - .1, 5.6) if n == 0 else min(g.bay - .1, 4.4)
        out += [box("GALLERY", "hull", (x1 - x0_ + .02, 2 * y, .10), ((x0_ + x1) / 2, 0, z - .05), .01)]
        out += [box("GALLERY BRACKET", "hull", (x1 - x0_, .05, .35), ((x0_ + x1) / 2, s * y * k, z - .24), .01) for s in (1, -1) for k in (.35, .95)] if not light() else []
        gap = 1.0
        out += K.rail([(x0_ + .05, -y + .05, z), (x0_ + .05, (y - gap - .3) if n == 0 else y - .05, z)], 1.05, step=1.6)
        out += K.rail([(x1 - .1, -y + .05, z), (x0_ + .05, -y + .05, z)], 1.05, step=1.2)
        if n == 1:
            out += K.rail([(x1 - .1, y - .05, z), (x0_ + .05, y - .05, z)], 1.05, step=1.2)
        else:
            out += K.stairs((x0_ - 1.9, y - .75, g.main + .06), (x0_ + .04, y - .75, z), .8, 11, "hull")
            out += K.stairs((x0_ + .45, -y + 1.55 + 2.0, z), (x0_ + .45, -y + 1.55, z + 2.8), .7, 11, "hull") if stair else []
    return out


def _deck_load(v, g, x0, x1, y, z):
    """What she carries: rows of offshore boxes, baskets and tanks with their slings on them, or pipes. More of it on a longer deck."""
    out, busy = [], []
    if v.load == "none":
        return out, busy
    if v.load == "pipes":
        L = 12.0
        n = max(1, int((x1 - x0) / (L + 2.4)))
        for i in range(n):
            c = x0 + (x1 - x0) * (i + .5) / n
            across = max(4, int((y - 1.0) / .50))
            out += O.pipe_stack((c, y * .52, z), L, .24, across, 3 - i % 2, ("rusty", "gear")[i % 2], 0, 3 + i)
            out += O.pipe_stack((c, -y * .52, z), L, .24, across, 2 + i % 2, ("rusty", "rusty", "steel")[i % 3], 0, 9 + i)
            busy.append((c - L / 2, c + L / 2, -y, y))
        return out, busy
    rnd = np.random.default_rng(12)
    kinds = ("box_b", "basket", "tank", "box_r", "basket_o", "box_w", "skip", "box_b", "tank", "basket")
    lanes = max(2, int((2 * y - .5) / 3.0))
    n = 0
    for j in range(lanes):
        yy = -y + (2 * y) * (j + .5) / lanes
        x = x1 - .6 - (.6 if j % 2 else 0)
        while x > x0 + 3.2:
            what = kinds[(n * 3 + j * 4) % len(kinds)]
            n += 1
            if rnd.random() < .16:
                x -= 3.4
                continue
            l = 6.1 if what.startswith("basket") or (what.startswith("box") and n % 4 == 0) else 3.0
            if x - l < x0:
                break
            c = (x - l / 2, yy + rnd.uniform(-.06, .06), z)
            turn = rnd.uniform(-1.2, 1.2) + (180 if n % 2 else 0)
            if what.startswith("box"):
                out += O.cargo_box(c, l - .01, 2.44, 2.59, {"b": "crate_blue", "r": "red", "w": "white"}[what[-1]], turn)
            elif what.startswith("basket"):
                out += O.basket(c, l - .2, 1.75, 1.15, "orange" if what == "basket_o" else "yellow", turn, "pipes" if n % 2 else "boxes")
            elif what == "tank":
                out += O.tank_frame(c, l - .05, 2.3, 2.5, "white", "crate_blue" if n % 2 else "red", turn)
            else:
                out += O.basket(c, l - .1, 2.2, 1.4, "crate_blue", turn, "boxes")
            busy.append((x - l, x, yy - 1.3, yy + 1.3))
            x -= l + rnd.uniform(.5, .95)
    return out, busy


def _outside(v, g, f, parts, moves, lamps):
    """What every one of them has."""
    X, z, A, b = g.X, g.main, g.A, g.b
    parts += O.glazed(f, g.ports() + g.windows_seen())
    parts += _bars(f, g, [m for m in g.rub]) + _anchor(f, g, *g.anchor)
    parts += G.both(K.strip(f.rim(z - .10, .012, .60, by(40, 20, 8), 0)[0], .10, .26))
    parts += [box("BOLLARD NICHE", "gear", (1.7, .80, .05), (X(m), s * (b - .62), z + .965), .01) for m in g.niches for s in (1, -1)] if not light() else []
    parts += G.both([q for m in g.niches for q in K.bitts((X(m), b - .56, z + .98), 0, 1.35, "gear")])


def _gear(v, g, f, parts, moves, lamps):
    """Supply ship: planks, side walls with their rails, winches, crane, load, people."""
    X, z, A, b, y = g.X, g.main, g.A, g.b, g.bay
    _outside(v, g, f, parts, moves, lamps)
    end = g.step - 2.9
    parts += G.planks(g.x0 + .75, end, -y + .12, y - .12, z, .24)
    # inside of the walls: upright bars and a long rubbing bar; a rail on top
    if not light():
        for s in (1, -1):
            x = np.arange(g.x0 + 2.2, end, 2.4)
            parts += K.boxed([box("WALL BAR", "hull", (.16, .14, 2.65), (q, s * (y - .06), z + 1.36), .02, seg=0) for q in x])
            parts += [cyl("WALL TUBE", "hull", (g.x0 + .9, s * (y - .12), z + h), (end, s * (y - .12), z + h), .09, by(12, 8, 5)) for h in (.95, 2.1)]
    a = g.x0 + g.tail + .3 if g.tail else g.x0 + .3
    at = lambda p, q, n=6: [(x, f.side(x, A - .05) - .16, A) for x in np.linspace(p, q, n)]                     # noqa: E731
    parts += G.both(K.rail(at(a, g.step - 2.6), 1.05, step=1.9)) + G.both(K.rail([(a, y + .10, A), (g.step - 4.4, y + .10, A)], 1.05, step=1.9))
    if g.tail and not light():
        parts += G.both(F.ladder((g.x0 + g.tail + .1, b - .65, A), (g.x0 + g.tail - .95, b - .65, A + 1.02), .5))
    parts += [box("STERN CAP", "hull", (.62, 2 * y, .10), (g.x0 + .3, 0, z + 1.18), .02)] + [cyl("STERN BAR", "hull", (g.x0 + .75, s * y * q, z), (g.x0 + .75, s * y * q, z + 1.12), .07) for s in (1, -1) for q in (.25, .6, .92)]
    parts += _aft_wall(g, moves) if g.top_of() != g.A else []
    for s in (1, -1):                                                                                 # tuggers and capstans before the house
        parts += G.tow_winch((g.step - 1.45, s * (y - 1.35), z), .75, .26, 1, 180) + G.capstan((X(1.5) + .3, s * (y - .75), z), 1.0)
    k = min(1.75, .098 * g.B + .12)
    if v.crane != "none":
        work = v.crane == "work"
        at = (g.step - 5.6, b - 1.05, A)
        c = K.Crane(at, k, 204.0 if work else 180.0, 48.0 if work else None, 6.0 if work else None, 2.2 if work else 0.0, fold=1, mat="lift")
        p, mv = c.build()
        if work and not light():                                                                     # a basket of tools on its hook
            parts += _hung(p, 24.0)
        parts += p + [box("CRANE FOOT", "hull", (2.0, 2.2, .14), (at[0], b - 1.25, A + .06), .02), cyl("CRANE FOOT", "hull", (at[0], b - 1.05, z), (at[0], b - 1.05, A + .06), .55, by(30, 16, 8))]
        moves.update(mv)
        if not work:                                                                                 # its boom lies on a stand on the wall
            e = c.points(*c.REST[:2])["elbow"]
            parts += [box("CRANE CRADLE", "hull", (.3, .7, max(.2, e[1] - .28 * k)), (at[0] - e[0], b - 1.05 - .1, A + max(.2, e[1] - .28 * k) / 2), .02)]
    if v.load == "none":
        parts += K.coil((X(6), y - 1.3, z + .06), .5, 6, .05, "rope_new", 3)
    got, busy = _deck_load(v, g, g.x0 + 3.0, end - 3.4, y - .75, z + .06)
    parts += got
    if v.people != "none":
        class W:
            pass
        w = W()
        w.busy = [(p, q, r, s, z, z + 2.6) for p, q, r, s in busy]
        G.people(w, [(((end - 2.4, -1.4, z + .06, 170), (end - 2.6, 1.8, z + .06, 170)), "OPERATOR", 1.82, 0), (((end - 1.6, 1.5, z + .06, 200),), "STANDING", 1.77, 1), (((X(2.6), .5, z + .06, 20), (X(2.4), -2.5, z + .06, 20)), "WALKING", 1.80, 2)], parts, z)
    if v.boat != "none":
        _craft(v, g, f, parts, moves)


def _hung(crane, turn, l=3.6, w=1.6):
    """A basket of tools under the crane's hook, on four slings."""
    V = np.concatenate([q.V for q in crane if q.name == "CRANE HOOK"])
    h = E([V[:, 0].mean(), V[:, 1].mean(), V[:, 2].min() + .03])
    z = h[2] - 3.1
    B = O.basket((h[0], h[1], z), l, w, 1.15, "yellow", turn)
    a = math.radians(turn)
    R = E([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    ends = [np.r_[h[:2] + R @ E([i * (l / 2 - .06), j * (w / 2 - .06)]), z + 1.13] for i in (1, -1) for j in (1, -1)]
    return [q.moved(node="crane_hook") for q in B + [tube("SLING", "steel", [e, h], .016, 5) for e in ends]]


def _craft(v, g, f, parts, moves):
    """The rescue craft in its room in the house's side, under a davit; life rafts on the other side."""
    out = v.boat == "out"
    if type(g) is Flared:                                                                             # on a platform over the cargo deck, abaft the house to starboard
        A, y0, y1 = g.A, g.bay - 1.75, g.b - .05
        x0, x1 = g.step - 7.4, g.step - 1.2
        parts += [box("BOAT DECK", "hull", (x1 - x0, y1 - y0, .12), ((x0 + x1) / 2, -(y0 + y1) / 2, A - .05), .01)] + [box("BOAT DECK BEAM", "hull", (.10, y1 - y0, .24), (x, -(y0 + y1) / 2, A - .20), .01) for x in (x0 + .1, (x0 + x1) / 2, x1 - .1)]
        parts += [cyl("BOAT DECK POST", "hull", (x, -y0 - .1, g.main), (x, -y0 - .1, A - .08), .09, by(14, 8, 5)) for x in (x0 + .15, x1 - .15)]
        parts += K.rail([(x1 - .05, -y0 - .06, A), (x0 + .05, -y0 - .06, A), (x0 + .05, -y1 + .3, A)], 1.05, step=1.3)
        at = (x1 - .55, -y0 - .75, A)
        yb = y1 - .75
        reach = g.b + 1.35 + at[1]
        p, mv = O.davit(at, -90.0 if out else -164.0, 2.9, reach)
        parts += p + (O.craft_over(at, -1, 2.9, reach, A - 1.8, .86) if out else O.rescue_boat((x0 + 2.75, -yb, A + .12), 0, .86) + O.cradle((x0 + 2.75, -yb, A)))
        moves.update(mv)
        return
    a, c = g.craft()
    y, z = g.b - 1.42, g.A
    at = (g.step - 1.62, (g.bay + g.b) / 2 - .05, z)                          # on the top of her side wall, just behind the craft
    parts += O.cradle((a + 4.4, y, z), 0) if a != c else []
    reach = g.b + 1.35 - at[1]
    p, mv = O.davit(at, 90.0 if out else 16.0, 2.62, reach)
    parts += p
    moves.update(mv)
    if out:
        parts += O.craft_over(at, 1, 2.62, reach, z - 1.6)
    else:
        parts += O.rescue_boat((a + 4.4, y, z + .12))
    parts += O.rafts((a + 2.3, -g.b + 1.1, z), 2, 0, 1.75) + G.both(K.rail([(x, f.side(x, z - .05) - .12, z) for x in (a - .5, a + .9)], 1.05, step=.7))
    parts += K.rail([(x, .12 - f.side(x, z - .05), z) for x in np.linspace(a + .9, a + 4.2, 4)], 1.05, step=1.1)


# --------------------------------------------------------------------------------------------- the open foredeck of the flared one
def _flared(v, g, f, parts, moves, lamps):
    _gear(v, g, f, parts, moves, lamps)
    X, A, z = g.X, g.A, g.main
    x1, w_ = g.step + .02, 1.25                                                                       # from the cargo deck: a door into the ship, a stair to the landing before the door of the house
    q = K.face((g.step - .005, 2.0, z), (0, -1, 0), (0, 0, 1), 4.0, 2.7)
    c = K.House([K.Ring(0, ((0, 0), (1, 0), (1, 1), (0, 1))), K.Ring(1, ((0, 0), (1, 0), (1, 1), (0, 1)))], .01, .02, mat="hull")
    c.leaf(q, None, 2.0, .12, .80, 1.85, "door_deck", title="Door to the deck")
    parts += c.bits + K.wall_lamp(q, 2.0, 2.2, .10)
    moves.update(c.moves)
    n, y1 = g.bay - .1, .55 * g.bay
    parts += [box("LANDING", "hull", (w_, 2 * n, .10), (x1 - w_ / 2, 0, A - .05), .01)] + ([box("LANDING BRACKET", "hull", (w_, .06, .30), (x1 - w_ / 2, s * n * k, A - .24), .01) for s in (1, -1) for k in (.45, .98)] if not light() else [])
    parts += K.rail([(x1 - w_ + .05, n, A), (x1 - w_ + .05, .5 * y1 + .55, A)], 1.05, step=1.4) + K.rail([(x1 - w_ + .05, .5 * y1 - .55, A), (x1 - w_ + .05, -n, A)], 1.05, step=1.4)
    parts += K.stairs((x1 - w_ - 2.1, .5 * y1, z + .06), (x1 - w_ + .04, .5 * y1, A), .8, 11, "hull")
    us = lambda x: float((x - g.x0) / (g.x1 - 1.3 - g.x0))                                               # noqa: E731
    parts += G.bulwark(f, us(X(39.0)), 1, A, g.rise, lambda x: -.30 * max(0, (x - X(44)) / (g.x1 - X(44))), n=56, stays=1.2, deep=.34, ports=[X(m) for m in (42.0, 45.0)])
    parts += G.anchor_gear((X(52.9), 0, A), 0, 1.45) + ([] if light() else G.both([G.chain((X(52.9) + .38, .51, A + .78), (X(54.9), .85, A + .10), .055, "gear"), cyl("HAWSE PIPE", "gear", (X(54.9) - .1, .85, A - .1), (X(54.9) + .25, .85, A + .16), .26, by(20, 11, 6)), box("CHAIN STOPPER", "gear", (.45, .42, .40), (X(54.1), .74, A + .20), .04)])) + G.both(K.bitts((X(50.6), f.edge(X(50.6)) - 1.0, A), -24, 1.5, "gear") + K.bitts((X(56.4), f.edge(X(56.4)) - .9, A), -48, 1.4, "gear"))
    parts += K.hatch((X(50.2), 0, A), 1.0, .9, .5, 0, "hull", "deck")
    m = E([X(57.6), 0, A])
    parts += [tube("FOREMAST", "house", [m, m + [0, 0, 5.4]], [.13, .07], by(16, 9, 5))] + [tube("FOREMAST STAY", "house", [m + [0, 0, 3.4], m + [-1.6, s * .9, 0]], .045, by(9, 6, 4)) for s in (1, -1)]
    lamps.append(F.nav(parts, "masthead_fore", "masthead", tuple(m + [.10, 0, 5.2])))
    if not light():
        parts += K.coil((X(48.9), 1.9, A), .42, 6, .05, "rope", 3) + F.vent((X(49.0), -2.4, A), 1.1, .13, 180) + F.vent((X(52.0), 2.6, A), .9, .10, 180)
        parts += F.ladder(tuple(m + [-.18, 0, .4]), tuple(m + [-.12, 0, 5.0]), .34)


# --------------------------------------------------------------------------------------------- the anchor handler
def _handler(v, g, f, parts, moves, lamps):
    X, z, A, b, y = g.X, g.main, g.A, g.b, g.bay
    _outside(v, g, f, parts, moves, lamps)
    # rails of thick bars on her low side, uprights leaning in at the stern
    P, _N = f.rim(g.low, .035, (g.shelter - g.x0) / (g.x1 - g.x0), by(60, 34, 12), -.42)
    top = P + [0, 0, 1.15]
    top[:, 2] -= .55 * np.maximum(0, 1 - (P[:, 0] - g.x0) / (4.5 * g.k)) ** 2
    bars = [tube("CRASH RAIL", "hull", top, .17, by(18, 10, 5)), tube("CRASH RAIL", "hull", P + (top - P) * .48, .11, by(14, 8, 4))]
    Q, _d = G.along(P, 1.75, True)
    for q in Q:
        i = int(np.argmin(np.linalg.norm(P - q, axis=1)))
        bars.append(kit_bar(P[i], top[i]))
    parts += G.both(K.boxed(bars))
    if not light():
        for s in (1, -1):
            x = np.arange(g.x0 + 5.0, g.shelter - .4, 1.75)
            parts += K.boxed([box("WALL BAR", "hull", (.12, .14, .92), (q, s * (y - .05), z + .46), .02, seg=0) for q in x])
    # the stern: a wide roller, pins and a fork that keep a chain in the middle
    r = 1.0 * min(1.1, g.k)
    parts += [cyl("STERN ROLLER", "steel", (g.x0 + r * .62, -2.55, z - r * .97), (g.x0 + r * .62, 2.55, z - r * .97), r, by(64, 32, 12)), *[box("ROLLER CHEEK", "hull", (2.6, .22, 1.7), (g.x0 + 1.05, s * 2.72, z - .15), .05) for s in (1, -1)]]
    parts += [box("PIN BED", "gear", (1.5, 3.2, .12), (g.x0 + 3.6, 0, z + .03), .03), *[cyl("TOWING PIN", "steel", (g.x0 + 3.3, s * .55, z), (g.x0 + 3.3, s * .55, z + 1.15), .17, by(22, 12, 7), bevel=.03) for s in (1, -1)]]
    parts += [box("CHAIN FORK", "gear", (.30, .16, .85), (g.x0 + 4.1, s * .22, z + .45), .03) for s in (1, -1)]
    end = g.shelter - .3
    parts += G.planks(g.x0 + 4.6, end, -y + .12, y - .12, z, .24, holes=())
    # the big winch: three drums in two rows, in its room
    for x, w, n, r_ in ((X(37.9), 4.1, 1, .84), (X(42.1), 1.95, 2, .62)):
        got = G.tow_winch((x, 0, z), w, r_, n, 180, "hull", motor=0)
        for p in got:
            if p.name == "WINCH ROPE":                                                               # (steel wire, not a fibre rope)
                p.mat = "steel"
        parts += got
        parts += [box("WINCH DRIVE", "crate_blue", (1.5, .42, 1.9), (x, s * (g.tunnel - .22), z + .95), .06) for s in (1, -1)] if not light() else []
    # the gallery over the opening with its rail, crane on it
    t = g.tunnel + .12
    parts += G.both(K.rail([(g.shelter + .12, t, A), (g.shelter + .12, b - .4, A)], 1.05, step=1.4) + K.rail([(X(36.6) + .5, t, A), (g.step - .1, t, A)], 1.05, step=1.4))
    parts += G.both(K.rail([(g.shelter + .12, b - .14, A), (g.step - .5, b - .14, A)], 1.05, step=1.4))
    x = X(36.6)                                                                                       # a walk from side to side over the winch's room
    parts += [box("WINCH WALK", "hull", (.95, 2 * t + .1, .10), (x, 0, A - .05), .01)] + [box("WINCH WALK", "hull", (.08, 2 * t, .26), (x + d, 0, A - .16), .01) for d in (-.42, .42)] + [q for d in (-.42, .42) for q in K.rail([(x + d, -t, A), (x + d, t, A)], 1.05, step=1.3)]
    parts += _aft_wall_handler(g, moves)
    if v.crane != "none":
        work = v.crane == "work"
        k = 1.5 * min(1.15, g.k)
        at = (g.shelter + 1.3, -b + 1.6, A)
        c = K.Crane(at, k, -152.0 if work else 90.0, 44.0 if work else None, 2.0 if work else None, 1.8 if work else 0.0, fold=1, mat="lift")
        p, mv = c.build()
        parts += p + [box("CRANE FOOT", "hull", (1.7, 1.7, .12), (at[0], at[1], A + .05), .02)]
        moves.update(mv)
        if not work:
            e = c.points(*c.REST[:2])["elbow"]
            h = max(.2, e[1] - .28 * k)
            parts += [box("CRANE CRADLE", "hull", (.7, .3, h), (at[0] - .1, at[1] + e[0], A + h / 2), .02)]
    # the rescue craft on the gallery to port
    yb = b - 1.55
    if v.boat != "none":
        at = (g.shelter + 1.0, b - 2.95, A)
        reach = b + 1.35 - at[1]
        p, mv = O.davit(at, 90.0 if v.boat == "out" else 22.0, 3.1, reach)
        parts += p
        moves.update(mv)
        if v.boat == "out":
            parts += O.craft_over(at, 1, 3.1, reach, A - 1.5)
        else:
            parts += O.rescue_boat((g.shelter + 3.65, yb, A + .12), 0, .92) + O.cradle((g.shelter + 3.65, yb, A))
    x0, x1 = g.x0 + 6.0, end - 2.0
    if v.load == "anchors":                                                                        # two big anchors, chain in a heap, buoys
        for s, m in ((1, .30), (-1, .55)):
            parts += _big_anchor((x0 + (x1 - x0) * m, s * y * .50, z + .06), 25 * s)
        n = 2 if g.k < 1.08 else 3
        for j in range(n):
            parts += _buoy((x1 - 1.6 - 2.9 * j, y - 1.6, z + .06))
        parts += _chain_heap((x0 + (x1 - x0) * .22, -y * .55, z + .06))
    elif v.load == "mixed":
        class L:
            load = "mixed"
        parts += _deck_load(L, g, x0 + 2.0, x1 - 2.5, y - .6, z + .06)[0]
    if v.tow == "out":
        c = E([g.x0 + r * .62, z - r * .97])                                                           # over the roller, then down into the sea far behind her
        over = [(c[0] - (r + .045) * math.sin(q), 0, c[1] + (r + .045) * math.cos(q)) for q in np.linspace(-.10, .38, 7)]
        end_ = E([g.x0 - 34, 0, -1.2])
        P = E(over[-1])
        s_ = np.linspace(0, 1, by(18, 10, 5))[1:, None]
        d = E([-math.cos(.38), 0, -math.sin(.38)])
        far = P + (end_ - P) * s_ + (d / abs(d[0]) * abs(end_[0] - P[0]) - (end_ - P)) * s_ * (1 - s_) * .9
        parts += [tube("TOW WIRE", "gear", np.concatenate([[(X(37.9) - .3, 0, z + 2.55), (g.x0 + 3.3, 0, z + .32)], E(over), far]), .045, by(10, 7, 4))]
    if v.people != "none":
        G.people(v, [(((X(33.0), -2.2, z + .06, 180),), "OPERATOR", 1.82, 0), *([] if v.tow == "out" else [(((g.x0 + 7.4, 3.2, z + .06, 205),), "STANDING", 1.78, 1), (((X(28.0), 1.1, z + .06, 170),), "WALKING", 1.80, 2)])], parts, z)


def kit_bar(a, b, w=.13):
    """An upright of plate between two points."""
    a, b = E(a, float), E(b, float)
    return box("CRASH RAIL POST", "hull", (w * 1.5, w, np.linalg.norm(b - a)), (0, 0, 0), .02, seg=0).moved(np.eye(3), (a + b) / 2)


def _aft_wall_handler(g, moves):
    """The back of her house over the winch's room."""
    out = []
    for s in (1, -1):                                                                                # beside the tunnel on the main deck
        q = K.face((g.shelter - .005, max(s * g.tunnel, s * (g.b - .9)), g.main), (0, -1, 0), (0, 0, 1), g.b - .9 - g.tunnel, 2.8)
        c = K.House([K.Ring(0, ((0, 0), (1, 0), (1, 1), (0, 1))), K.Ring(1, ((0, 0), (1, 0), (1, 1), (0, 1)))], .01, .02, mat="hull")
        c.leaf(q, None, q.w * .5, .12, .80, 1.85, "door_deck_" + "ps"[s < 0], title="Door to the deck")
        out += c.bits + K.wall_lamp(q, q.w * .5, 2.2, .10)
        moves.update(c.moves)
    slope = g.lean / (g.bridge - g.A)
    v = E([-slope, 0, 1.0]) / math.hypot(1, slope)
    w = 2 * g.b - 1.2
    q = K.face((g.step - .005, w / 2, g.A), (0, -1, 0), tuple(v), w, (g.bridge - g.A) / v[2])
    c = K.House([K.Ring(0, ((0, 0), (1, 0), (1, 1), (0, 1))), K.Ring(1, ((0, 0), (1, 0), (1, 1), (0, 1)))], .01, .02, mat="hull")
    for a, z, n in ((w / 2 - 4.4, .10, "door_a_p"), (w / 2 + 4.4, .10, "door_a_s"), (w / 2 - 1.2, 2.95, "door_b")):
        c.leaf(q, None, a, z, .80, 1.85, n, title="Door to the deck")
        out += K.wall_lamp(q, a, z + 2.1, .10)
    out += c.bits
    moves.update(c.moves)
    for a, b_ in ((w / 2 + 1.0, 4.35), (w / 2 + 2.4, 4.35), (w / 2 - 3.2, 4.35), (w / 2 - 2.2, 7.1), (w / 2, 7.1), (w / 2 + 2.2, 7.1)):
        out += O.pane_on(q, a, b_, .62, .82, .12)
    z = g.A + 2.8
    x1 = g.step - slope * 2.8
    x0, y = x1 - 1.2, 3.6
    out += [box("GALLERY", "hull", (1.22, 2 * y, .10), ((x0 + x1) / 2, 0, z - .05), .01)] + K.rail([(x1 - .1, -y + .05, z), (x0 + .05, -y + .05, z), (x0 + .05, y - .05, z)], 1.05, step=1.2)
    out += [tube("GALLERY POST", "hull", [(x0 + .08, s * (y - .1), g.A), (x0 + .08, s * (y - .1), z - .08)], .07, by(12, 8, 5)) for s in (1, -1)]
    out += K.stairs((x0 + .6, y + 2.6, g.A), (x0 + .6, y + .02, z), .75, 11, "hull")
    return out


def _big_anchor(at, turn, k=1.0, mat="crate_blue"):
    """A platform's anchor: two wide flukes, a shank of two plates, a shackle."""
    x, y, z = at
    out = []
    for s in (1, -1):
        out.append(F.outward(G.part("ANCHOR FLUKE", mat, *H.arrays(G.m3.Manifold.hull_points(E([(-1.7, s * .12, .05), (-1.7, s * 1.9, .05), (1.4, s * .55, .30), (1.4, s * .12, .30), (-1.7, s * .12, .32), (-1.7, s * 1.9, .22), (1.4, s * .55, .42), (1.4, s * .12, .42)], float))), 25)))
        out.append(G.part("ANCHOR SHANK", mat, *H.arrays(H.side_prism([(-1.2, .3), (-.3, .3), (2.9, 1.75), (2.9, 2.05), (2.5, 2.05), (-1.0, 1.15)], s * .30 - .05, s * .30 + .05)), 25))
    out += [cyl("ANCHOR PIN", "steel", (2.75, -.42, 1.90), (2.75, .42, 1.90), .09), tube("SHACKLE", "gear", [(2.75, -.22, 1.90), (3.35, -.18, 1.95), (3.45, 0, 1.96), (3.35, .18, 1.95), (2.75, .22, 1.90)], .07, by(10, 7, 4)), box("BEARER", "timber", (.2, 3.0, .10), (-1.2, 0, .02), 0, seg=0)]
    return F.turned([p.moved(np.eye(3) * k) for p in K.boxed(out)], z=turn, t=(x, y, z))


def _buoy(at):
    """A big steel buoy on its side in a cradle."""
    x, y, z = at
    r = .98
    S = [(0, -1.55), (r * .55, -1.52), (r, -1.05), (r, 1.05), (r * .55, 1.52), (0, 1.55)]
    b = F.outward(G.revolve("BUOY", "orange", S, by(40, 20, 9), "y", 30)).moved(t=(x, y - .1, z + r + .08))
    return [b, *[cyl("BUOY BAND", "white", (x, y - .1 + d, z + r + .08), (x, y - .1 + d + .3, z + r + .08), r + .008, by(40, 20, 9)) for d in (.35,)], *[box("BUOY CRADLE", "timber", (1.7, .16, .34), (x, y - .1 + d, z + .16), 0, seg=0) for d in (-.7, .7)], cyl("BUOY EYE", "gear", (x, y - 1.9, z + r + .08), (x, y - 1.55, z + r + .08), .11)]


def _chain_heap(at):
    """Heavy chain in a loose heap."""
    x, y, z = at
    if light():
        return [box("CHAIN", "gear", (3.2, 1.6, .4), (x, y, z + .2), 0, seg=0)]
    P = [(x + 1.7 * math.cos(t * 1.0) * (1 - .06 * t), y + .85 * math.sin(t * 2.0 + .4 * math.sin(t)) * (1 - .04 * t), z + .10 + .022 * t) for t in np.linspace(0, 12.0, 26 if K.close() else 16)]
    out = []
    for p, q in zip(P, P[1:]):
        out.append(G.chain(p, q, .075, "gear"))
    return K.boxed(out)


# --------------------------------------------------------------------------------------------- what the frame asks
def _extent(top):
    def ext(g, f):
        return g.x0 - .15, g.x1 + .15, g.b + .22, top(g), g.T + .02
    return ext


def _far(v, g):
    a = g.step
    out = [] if type(g) is Flared else slabs(("HOUSE", "hull", a, g.X(68), g.b * .9, g.A, g.bridge - .1))
    return out + (slabs(("LOAD", "crate_blue", g.x0 + 4, a - 7, g.bay - 1, g.main, g.main + 1.9)) if getattr(v, "load", "none") in ("mixed", "pipes") else [])


for _c, _r in ((Axe, (7.2, 30.4, 52.6)), (Back, (7.2, 30.4, 52.6)), (Flared, (6.6, 31.0)), (Handler, (11.0, 28.4, 40.6))):
    _c.rub = _r


def _saved(draw):
    def drawn(v, g, f, parts, *more):
        draw(v, g, f, parts, *more)
        parts[:] = O.spare(parts)
    return drawn


LOAD = pick("load", "On her deck", (("mixed", "Offshore boxes, baskets, tanks"), ("pipes", "Pipes", .6), ("none", "Nothing", .6)))
CRANE = pick("crane", "Deck crane", (("rest", "Folded on its stand"), ("work", "At work", .4), ("none", "None", .3)))
BOAT = pick("boat", "Rescue craft", (("in", "In its place"), ("out", "Hanging over the side", .2)))
PEOPLE = pick("people", "People on deck", (("crew", "At their work"), ("none", "Nobody", .5)))
KW = dict(limits=(132000, 52000, 5200), size=.72, port=.34, high=lambda g: g.main - .5)
MARKS = (lambda g: g.x0 + 1.6, lambda g: g.x1 - 7.6 * g.k)
MODULES = (
    hull("supply_axe_hull", "Upright bow, long deck between side walls", Axe, _saved(_gear), _extent(lambda g: g.fore + .4), ships=(66, 98), far=_far, fields=(LOAD, CRANE, BOAT, PEOPLE), name=lambda g: (g.X(71.4), g.main + 4.35), stern=lambda g: (0, g.main - .75), marks=MARKS, **KW),
    hull("supply_back_hull", "Bow that leans back over the house", Back, _saved(_gear), _extent(lambda g: g.fore + .4), ships=(68, 100), far=_far, fields=(LOAD, CRANE, BOAT, PEOPLE), name=lambda g: (g.X(70.9), g.main + 3.25), stern=lambda g: (0, g.main - .75), marks=MARKS[:1], **KW),
    hull("supply_flared_hull", "Flared bow with an open fore deck", Flared, _saved(_flared), _extent(lambda g: g.A + 5.6), ships=(50, 78), far=_far, fields=(LOAD, CRANE, BOAT, PEOPLE), name=lambda g: (g.X(50.4), g.main + 1.75), stern=lambda g: (0, g.main - .62), marks=MARKS[:1], **{**KW, "size": .60}),
    hull("handler_hull", "Low rails, roller in the stern, winch under the house", Handler, _saved(_handler), _extent(lambda g: g.fore + .4), ships=(56, 82), far=_far, fields=(pick("load", "On her deck", (("anchors", "Anchors, chain, buoys"), ("mixed", "Offshore boxes and baskets", .4), ("none", "Nothing", .6))),
         pick("tow", "Towing wire", (("in", "On the drum"), ("out", "Out over the roller", .2))), CRANE, BOAT, PEOPLE), name=lambda g: (g.X(60.3), g.main + 4.45), stern=None, marks=MARKS[1:], **KW),
)
