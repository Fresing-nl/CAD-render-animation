"""The two jack-ups (task 0892e): a towed barge with four or eight tube legs, a crawler crane and stacked cabins; a ship of her own drive with lattice legs, a house for many people, a helicopter
deck and a crane round her leg. Afloat the feet of the legs are level with her bottom. **Standing:** nothing lifts her by itself – z = 0 stays the water she floats in; "Legs: down" draws the legs
so far down as it takes to stand in ``water`` metres with her bottom ``air`` metres over the sea, and the user lifts the whole boat by ``air`` + her draught (``stands``)."""
import math
from dataclasses import replace

import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G
from ..boat_kit import by, close, cyl, light
from ..hull import arrays, side_prism
from ..model import Model, Move
from ..ship_frame import Drive, Number
from ...vehicles.kit import part, revolve, tube
from . import _offshore as O, drives as D
from ._barge import Box, lamps as lights, rails
from ._harbour import hull, house, pick, slabs
from .barges import PEOPLE
from .flat_barge import bollard_pair, oval_lid
from .jackup_crane import bars, box, crawler_crane, crawler_reach, crutch, guides, jack_frame, jack_tower, leg, pinions, ring_crane, ring_reach

E = np.array
RHO = 1.025
clip = lambda q, a, b: float(min(b, max(a, q)))                                                             # noqa: E731


class Jack(Box):
    """What both have: legs, wells for them, a house at the bow."""
    storey = 2.8

    def cut(self, form, M, fine):
        if fine[1] < 60:
            return M
        for x, y in self.legs:
            if self.round:
                import manifold3d as m3
                M = M - m3.Manifold.cylinder(60, self.r + .10, -1, by(36, 20, 9)).translate([x, y, -30])
            else:
                w, s = 1.30 * self.r + .55, 1.68 * self.r
                M = M - G.S.box((x - w, x + w), (y - w, y + w), (-30, 30)) - G.S.box((x - s, x + s), (y - s, y + s), (-30, -self.T + 2.2))
        return M

    def wells(self, T):
        """Cubic metres of water in the wells of her legs at draught ``T``."""
        if self.round:
            return len(self.legs) * math.pi * (self.r + .10) ** 2 * T
        w, s = 1.30 * self.r + .55, 1.68 * self.r
        low = min(T, max(0.0, T - self.T + 2.2))
        return len(self.legs) * (4 * s * s * low + 4 * w * w * (T - low))

    def form(self):
        """Her lines; she weighs what her hull pushes away, and the wells are open to the sea."""
        f = super().form()
        whole = f.water

        def water(draught=None):
            w = whole(draught)
            share = 1 - self.wells(self.T if draught is None else draught) * RHO / w.weight
            return replace(w, weight=w.weight * share, block=w.block * share)
        f.water = water
        return f

    def down(self, v):
        """How far the legs are drawn below where they are at sea."""
        return min(v.water + v.air + .85, self.long - self.D - self.jack - 2.2) if v.legs == "down" else 0.0


class Pose:
    """How the crane stands: as asked for; in its rest while she floats and nothing hangs on it; with a pile in the frame over the stern when it hangs there."""

    def __init__(self, v, g):
        self.v = v
        self.up, self.turn = float(v.up), float(v.turn)
        self.rests, self.gated = False, None
        if v.rest == "rest" and v.legs == "up" and v.load == "none" and g.can_rest(v):
            self.rests = True
            self.up, self.turn = g.resting()
        elif v.load == "pile" and getattr(v, "gate", "no") == "yes":
            up, turn = g.over_gate()
            if abs(self.up - up) < 1.6 and abs((self.turn - turn + 180) % 360 - 180) < 1.6:
                self.up, self.turn, self.gated = up, turn, 6.0

    def __getattr__(self, name):
        return getattr(self.v, name)


class JackBarge(Jack):
    """Drawn at 50 x 24 m."""
    base, corner, flare, bilge, area, rake, heavy, round = 50.0, (.35, .35), (.05, .05), .25, (.14, .70), ((.5, .15), (6.4, .60)), 1.15, True

    def __init__(self, L, B, D, T):
        super().__init__(L, B, D, T)
        self.r = clip(.0375 * B, .55, .95)
        self.jack = 5.0 * self.r / .9
        self.long = clip(1.10 * L, 34, 55)
        self.front = self.x1 - 1.0
        self.back = self.front - 6.1
        self.walk = self.back - 1.35
        m = 2.55 * self.r + .45
        a, c = self.x0 + m + 1.2, self.walk - m - .2
        n = 2 if L < 55 else 4
        self.y = self.b - 2.35 * self.r - .25
        self.rows = [float(q) for q in np.linspace(a, c, n)]
        self.legs = [(x, s * self.y) for x in self.rows for s in (1, -1)]
        self.units = int((2 * self.b - 2.8) / 3.0)
        self.half = self.units * 1.5
        self.floors = 3 if B > 21 else 2
        self.q = clip(B / 24, .74, 1.12)
        self.boom = clip(.80 * L, 24, 46)
        self.crane = ((a + c) / 2, -.24 * self.b if n == 2 else 0.0)
        self.foot = self.main + .22
        self.top = self.foot + self.floors * self.storey
        self.ring = 1.35 * self.q                                                  # of the frame that holds piles
        self.gate = (self.x0 - 3.9 * self.q + self.ring + .25, .28 * self.b)
        self.crutch = self.walk - 1.9

    def can_rest(self, v):
        return True

    def resting(self):
        """The boom over the cabins to the bow, clear of what stands on their roof. -> (up, turn), degrees"""
        x, z = self.crane[0] + 1.75 * self.q, self.main + .14 + 2.15 * self.q
        return math.degrees(math.atan2(self.top + 1.5 + .78 * self.q - z, self.back - x)), 0.0

    def over_gate(self):
        """The crane with its hook over the middle of the ring at the stern."""
        dx, dy = self.gate[0] - self.crane[0], self.gate[1] - self.crane[1]
        return math.degrees(math.acos(clip((math.hypot(dx, dy) - 2.15 * self.q) / self.boom, 0, 1))), math.degrees(math.atan2(dy, dx))


def _down_title(k, n):
    return f"Leg {k + 1} of {n}"


def _deck_edge(parts, g, f, z0, mat="hull"):
    parts += G.both([tube("DECK EDGE", mat, f.rim(z0 - .03, .0, 1, by(44, 20, 8), .005, True, True)[0], .055, by(8, 6, 4))])


def _winch(at, turn, q=1.0):
    """An anchor winch: a drum full of wire between two frames, brake, gear box and motor."""
    n = by(26, 14, 7)
    z = .78
    if light():
        return F.turned([p.moved(np.eye(3) * q) for p in (cyl("WINCH WIRE", "steel", (0, -.55, z), (0, .55, z), .55, 6), box("WINCH BED", "gear", (1.5, 1.9, .5), (0, .12, .25)))], z=turn, t=at)
    P = [cyl("WINCH WIRE", "steel", (0, -.52, z), (0, .52, z), .40, n), box("WINCH BED", "gear", (1.5, 1.9, .10), (0, .12, .05), .01, seg=0)]
    P += [cyl("WINCH FLANGE", "gear", (0, s * .55 - .025, z), (0, s * .55 + .025, z), .62, n) for s in (1, -1)]
    if not light():
        P += [part("WINCH FRAME", "gear", *arrays(side_prism([(-.55, .1), (.55, .1), (.16, z + .16), (-.16, z + .16)], s * .68 - .03, s * .68 + .03)), 25) for s in (1, -1)] + [cyl("WINCH SHAFT", "steel", (0, -.80, z), (0, .74, z), .07, by(12, 7, 5))]
        P += [cyl("WINCH BRAKE", "red", (0, -.60, z), (0, -.50, z), .665, n), tube("WINCH LEVER", "steel", [(.60, -.62, .5), (.66, -.62, 1.35)], .022, by(8, 5, 4))]
        P += bars_of_wire(z) if close() else []
    P += [box("WINCH GEAR", "gear", (.62, .34, .82), (0, .92, z - .1), .05, seg=1 if not light() else 0), cyl("WINCH MOTOR", "gear", (.28, .98, z - .22), (1.0, .98, z - .22), .17, by(18, 10, 6))]
    return F.turned([p.moved(np.eye(3) * q) for p in K.boxed(P)], z=turn, t=at)


def bars_of_wire(z):
    """The turns of wire on the drum, as rings."""
    t = np.linspace(0, 2 * math.pi, 18, endpoint=False)
    return [tube("WINCH WIRE", "steel", [(.40 * math.cos(u), y, z + .40 * math.sin(u)) for u in t], .075, 4, closed=True) for y in np.arange(-.42, .50, .21)]


def panes(wall, places, w, h, r=.10, mat="frame", n=2):
    """Many windows of one size in a wall: a frame of rubber and steel that stands 3 cm proud, dark glass set back in it. ``places`` = their middles, metres."""
    if not places:
        return []
    from ..cabin import ccw
    from ...vehicles.kit import Part
    if light():
        u, z = E(places)[:, 0], E(places)[:, 1]                                                              # one dark band per row
        s = min(1.0, .5 + .5 * w * len(u) / max(np.ptp(u) + w, .1)) * .5
        A = E([[(u.min() - w / 2, z.min() - s * h), (u.max() + w / 2, z.min() - s * h), (u.max() + w / 2, z.max() + s * h), (u.min() - w / 2, z.max() + s * h)]])
        V = np.concatenate([wall.space(ccw(q), .02) for q in A])
        T = np.concatenate([E([[0, 1, 2], [0, 2, 3]]) + 4 * k for k in range(len(A))])
        return [Part("PANE", "glass", V, T.astype(int), np.repeat(wall.n[None], len(V), 0))]
    from ..hull import inset
    import manifold3d as m3
    from ...vehicles.kit import rounded
    n = by(n, 1, 1)
    S = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    O_ = rounded(inset(S, -.055), r + .05, n)
    I = rounded(S, r, n)
    if not close():                                                                                      # a plate with the glass on it
        q = E(ccw(O_), float)
        V, T = wall.space(q, .028), np.asarray(m3.triangulate([q]), int)
        g = E(ccw(I), float)
        tri = np.asarray(m3.triangulate([g]), int)
        put = lambda a: wall.u * a[0] + wall.v * a[1]                                                       # noqa: E731
        k = range(len(places))
        P = np.concatenate([wall.space(g + E(a), .031) for a in places])
        return [part("WINDOW FRAME", mat, np.concatenate([V + put(a) for a in places]), np.concatenate([T + len(V) * e for e in k]), 30), Part("PANE", "glass", P, np.concatenate([tri + len(g) * e for e in k]), np.repeat(wall.n[None], len(P), 0))]
    ring = (m3.CrossSection([ccw(O_)]) - m3.CrossSection([ccw(I)])).extrude(.045).transform(np.stack([wall.u, wall.v, wall.n, wall.o - wall.n * .012], 1))
    V, T = arrays(ring)
    g = E(ccw(rounded(inset(S, -.01), r, n)), float)
    tri = np.asarray(m3.triangulate([g]), int)
    move = lambda a, b: wall.u * a + wall.v * b                                                             # noqa: E731
    F_ = part("WINDOW FRAME", mat, np.concatenate([V + move(*q) for q in places]), np.concatenate([T + len(V) * k for k in range(len(places))]), 30)
    P = np.concatenate([wall.space(g + E(q), .006) for q in places])
    return [F_, Part("PANE", "glass", P, np.concatenate([tri + len(g) * k for k in range(len(places))]), np.repeat(wall.n[None], len(P), 0))]


def _pile_gate(parts, moves, g, z0):
    """The frame over the stern that holds a pile upright: two arms, a ring that opens, its rams, a floor with rails."""
    x, q = g.x0, g.q
    a = 3.9 * q
    w = 2.3 * q
    y0 = g.gate[1]
    P = []
    for s in (1, -1):
        P += [part("PILE GATE", "yellow", *arrays(side_prism([(1.6, 0), (1.6, .75), (-.2, .75), (-a, .55), (-a, .05), (-.2, 0)], s * w - .22, s * w + .22)), 25)]
    P += [box("PILE GATE", "yellow", (.5, 2 * w + .5, .6), (1.4, 0, .32), .03), box("PILE GATE", "yellow", (.35, 2 * w, .5), (-.35, 0, .30), .03)]
    r = g.ring
    c = -a + r + .25
    e = .75 * min(1.3, q) + .155                                                                             # (the rollers just touch the pile)
    t = np.linspace(math.radians(40), math.radians(320), by(26, 14, 7))
    P += [tube("PILE RING", "gear", [(c - r * math.cos(u) * -1, r * math.sin(u), h) for u in t], .13, by(12, 7, 4)) for h in (.18, .55)]
    for u in np.radians((60, 130, 230, 300)):                                                               # rollers that press on the pile
        d = E([math.cos(u), math.sin(u), 0])
        P += [tube("PILE RAM", "gear", [E([c, 0, .36]) + d * r, E([c, 0, .36]) + d * e], .09, by(12, 7, 4)), cyl("PILE ROLLER", "rubber", (c + d[0] * e, d[1] * e, .12), (c + d[0] * e, d[1] * e, .62), .15, by(16, 9, 5))]
        k = E([c, 0, .36]) + d * w * 1.02
        P.append(tube("PILE GATE STAY", "yellow", [E([c, 0, .36]) + d * r, (k[0], float(np.clip(k[1] * 1.05, -w, w)), .36)], .10, by(10, 6, 4)))
    if not light():
        P += [box("PILE GATE WALK", "deck", (a + 1.0, .75, .05), (-a / 2 + .5, s * (w + .58), .74), .008) for s in (1, -1)]
        for s in (1, -1):
            P += K.rail([(1.0, s * (w + .92), .76), (-a, s * (w + .92), .76), (-a, s * (w + .25), .76)], 1.05, (.5,), 1.5, .022, low=False, feet=False)
            P += [part("PILE GATE BRACKET", "yellow", *arrays(side_prism([(u, .72), (u + .1, .72), (u + .1, .5), (u, .5)], *sorted((s * (w + .2), s * (w + .94))))), 25) for u in (-a + .3, -a / 2, 0)]
    parts += F.turned(K.boxed(P), t=(x, y0, z0))


def _plain(P):
    """Without the rings of their slings; the slings too from further off."""
    return [p for p in P if p.name not in (("SLING RING",) if close() else ("SLING", "SHACKLE", "SLING RING", "CONTAINER BAR"))]


SMALL = {"STAIRS NOSE", "DOOR HANDLE", "GRILLE BLADE", "RAFT RELEASE", "LAMP ARM", "DRIP EDGE", "WALL SIGN", "WALL LAMP GLASS", "WALL LAMP", "JACK BOX", "SLEW BOLT", "GENERATOR SLAT", "BOLLARD RIB", "CRATE RIB", "CONSOLE KEY", "JACK STAY", "DOOR LEVER", "GRILLE FRAME", "LIFEBOAT FENDER",
         "WIPER ARM", "BOLLARD BAR", "ROPE", "HOSE", "LIFEBUOY BAND", "GPS", "CHAIR BELLOWS", "CHAIR ARM", "HOUSE SILL", "RAIL FOOT", "RAFT CRADLE", "WINCH LEVER", "LIFEBUOY LINE", "RAIL ROW", "LADDER FOOT", "RAFT RELEASE"} - {"RAFT CRADLE"}


FAR = {"ROLLER", "ROLLER STAND", "DECK EDGE", "NOZZLE", "RAIL POST", "RAIL TOP"}


def _spare(parts):
    """The ship has more on her than any other: what only a close look shows goes from ten metres on, bolts and seals always."""
    if light():
        return [p for p in parts if p.name not in FAR]
    off = {"RAIL FOOT", "DOOR SEAL", "DOOR DOG", "RAFT STRAP", "WELD", "STAIRS NOSE", "DOOR HINGE", "AIR UNIT GRILLE", "CONTAINER BAR", "CONSOLE KEY", "DOOR LEVER"} if close() else SMALL
    return [p for p in parts if p.name not in off]


def _goods(kind, parts, x0, x1, y0, y1, z0, many=True):
    """Containers, baskets, a tank, pipes, a generator: rows along her side, as many as go in."""
    x, k = x0, 0
    w = y1 - y0
    row = {True: ("box2", "gen", "basket", "pipes", "tank", "box"), "ship": ("box2", "basket", "tank", "box", "basket", "box"), False: ("gen", "basket", "box", "box")}[many]
    while x < x1 - 2.6 and k < (6 if many is True else 4):
        n = row[k % len(row)]
        l = {"box2": 6.06, "box": 2.99, "gen": 4.6, "basket": 6.0, "tank": 3.0, "pipes": 9.0}[n]
        if x + l > x1:
            n, l = ("box", 2.99) if x + 2.99 <= x1 else ("", 0)
            if not n:
                break
        c = x + l / 2
        if n == "box2":
            for j, y in enumerate(np.arange(y0 + 1.25, y1 - 1.2, 2.75)):
                if j and k:
                    break
                parts += _plain(O.cargo_box((c, y, z0), 6.06, mat=("box", "crate_blue", "white")[(j + k) % 3]))
                if j == 0 and k == 0:
                    parts += _plain(O.cargo_box((c, y, z0 + 2.62), 6.06, mat="red"))
        elif n == "box":
            parts += _plain(O.cargo_box((c, y0 + 1.3, z0), mat="white"))
        elif n == "gen":                                                                                       # a generator set in its box, two grilles, exhaust
            y = y0 + 1.2
            parts += [box("GENERATOR", "orange", (4.4, 1.9, 2.3), (c, y, z0 + 1.30), .06), box("GENERATOR SKID", "gear", (4.5, 1.7, .16), (c, y, z0 + .08), .01), cyl("EXHAUST", "dark", (c + 1.6, y, z0 + 2.4), (c + 1.6, y, z0 + 3.0), .10, by(14, 8, 5))]
            if not light():
                parts += [box("GENERATOR GRILLE", "louvre", (1.0, .03, 1.3), (c + d, y + s * .955, z0 + 1.35), .008) for d in (-1.3, 1.3) for s in (1, -1)] + [box("GENERATOR SLAT", "gear", (.96, .05, .02), (c + d, y + s * .965, z0 + .8 + .13 * i), 0, seg=0) for d in (-1.3, 1.3) for s in (1, -1) for i in range(by(9, 4, 1))] + [box("GENERATOR DOOR", "orange", (.9, .03, 1.9), (c + d, y + s * .955, z0 + 1.32), .01) for d in (-.35,) for s in (1, -1)]
            if 5 < w and many is True:
                parts += K.crate((c - .8, y + 3.0, z0), 1.6, 1.2, .95, "crate_tan", "crate_tan", 6) + K.crate((c + 1.2, y + 2.9, z0), 1.2, 1.0, .8, "crate_blue", "crate_blue", -4)
        elif n == "basket":
            parts += _plain(O.basket((c, y0 + 1.0, z0)) + (O.basket((c, y0 + 3.0, z0), mat="crate_blue") if 4.2 < w < 6.2 else []))
        elif n == "tank":
            parts += _plain(O.tank_frame((c, y0 + 1.3, z0)) + (O.tank_frame((c, y0 + 4.0, z0), frame="red") if w > 5.4 and many is True else []))
        elif n == "pipes":
            m = int(clip(w / .42, 5, 12))
            parts += O.pipe_stack((c, y0 + m * .185 + .2, z0), 8.6, .18, m, 3)
        x += l + .95
        k += 1


def _barge(v, g, f, parts, moves, lamps):
    z0, b, r = g.main, g.b, g.r
    down = g.down(v)
    n = len(g.legs)
    _deck_edge(parts, g, f, z0)
    share = lambda x: float(np.interp(x, f.rim(z0, 0, 1, 200)[0][:, 0], np.linspace(0, 1, 200)))                              # noqa: E731
    xn = g.x1 - .24 * g.l
    for p, q in ((.01, .985),) if g.main > 1.75 else ((.01, share(xn - 3.6)), (share(xn + 3.6), .985)):                       # a low side has no room for a strip over her name
        parts += G.both(K.strip(f.rim(z0 - .35, p, q, by(40, 18, 6), 0)[0], .12, .26))
    for k, (x, y) in enumerate(g.legs):
        parts += jack_frame((x, y, z0), r, g.jack, "yellow")
        leg(parts, moves, f"leg_{k + 1}", x, y, z0, g.T, g.long, r, down, g.jack, _down_title(k, n), "tube", "rusty" if n > 4 else "gear", "signal" if n == 4 else "red", lean=1 if x < 0 else -1, many=n > 4)
    s = Pose(v, g)
    crawler_crane(s, g, parts, moves, (*g.crane, z0), g.q, g.boom)
    up = math.radians(g.resting()[0])
    crutch(parts, (g.crutch, g.crane[1]), 0.0, z0, z0 + .14 + 2.15 * g.q + (g.crutch - g.crane[0] - 1.75 * g.q) * math.tan(up) - (.5 * 1.55 * g.q + .09) / math.cos(up), 1.55 * g.q)
    if v.gate == "yes":
        _pile_gate(parts, moves, g, z0)
    # what stands between the legs, clear of the crane's tail
    m = 2.55 * r + .7
    a, c = g.rows[0] + m, g.rows[-1] - m
    clear = g.crane[1] + 5.9 * g.q
    y0 = clear if clear < b - 2.7 else b - 2.6
    if v.deck == "full":
        if n == 4:
            _goods(v, parts, a, c, max(y0, b - 7.4), b - .7, z0)
        else:
            for p, q in zip(g.rows, g.rows[1:]):
                _goods(v, parts, p + m, q - m, max(y0, b - 5.4), b - .7, z0)
        if n > 4:
            for p, q in zip(g.rows, g.rows[1:]):
                for i, x in enumerate(np.arange(p + m + 1.5, q - m - 1.4, 3.3)):
                    parts += _plain(O.cargo_box((x, -b + 1.95, z0), mat=("crate_blue", "red", "box")[i % 3]))
        else:                                                                                                  # a long tube lies ready along the starboard side
            L = min(24.0, c - a - .6)
            q = .55 * g.q + .1
            yp = -b + q + .75
            if yp + q < g.crane[1] - 3.4 * g.q and L > 7:
                parts += [cyl("PILE", "rusty", ((a + c) / 2 - L / 2, yp, z0 + .275 + q), ((a + c) / 2 + L / 2, yp, z0 + .275 + q), q, by(36, 20, 9))] + [cyl("PILE MOUTH", "dark", ((a + c) / 2 + s * L / 2, yp, z0 + .275 + q), ((a + c) / 2 + s * (L / 2 + .004), yp, z0 + .275 + q), q * .94, by(36, 20, 9)) for s in (1, -1)]
                for x in np.linspace((a + c) / 2 - .4 * L, (a + c) / 2 + .4 * L, 4 if L > 12 else 2):
                    parts += [box("PILE CRADLE", "timber", (.28, 2 * q + .5, .30), (x, yp, z0 + .15), .01, seg=0)] + [part("PILE CRADLE", "timber", *arrays(side_prism([(0, .3), (.42, .3), (.42, .62)], -.1, .1).rotate([0, 0, 90 * s]).translate([x, yp + s * (q * .22), z0])), 25) for s in (1, -1)]
    # winches, bollards, rails
    e = g.x0 + 1.25
    for s in (1, -1):
        if g.L > 34:
            parts += _winch((e + .2, s * (g.y - 2.55 * r - 1.35), z0), 0, .95) if not (v.gate == "yes" and s > 0) else []
            parts += _winch((g.crane[0] + (0 if n == 4 else 0), s * 0 + b - 1.4, z0), 90, .9) if s > 0 and v.deck != "full" else []
        parts += G.roller((g.x0 + .22, s * (b - 1.0) - .28, z0 + .15), (g.x0 + .22, s * (b - 1.0) + .28, z0 + .15), .11)
    land = g.rows[0] + m + .4                                                                                  # where one comes on board
    xs = [g.x0 + 1.0, g.x1 - .95 if g.half < b - 1.4 else None, *(((p + q) / 2) for p, q in zip(g.rows, g.rows[1:]))]
    for x in [q for q in xs if q is not None]:
        parts += G.both(bollard_pair((x, b - .40, z0), 1, .78))
    parts += rails(f, z0, ((.075, share(land - .75)), (share(land + .75), .925)), 1.05, 2.4, -.10, False) if g.L > 34 else rails(f, z0, ((.09, share(land - .75)), (share(land + .75), .90)), 1.05, 2.0, -.10, False)
    if not light():
        parts += [q for x in np.arange(g.rows[0] + m + .6, g.walk - 1, 6.0) for s in (1, -1) for q in oval_lid((x, s * .12 * b + (.55 * b if n == 4 else 0), z0))][: 40 if v.deck != "full" else 0]
        x, low = land, -.55 * g.T                                                                                # the boat landing: a ladder between two rubber tubes, from under water up to her deck
        parts += F.ladder((x, -b - .24, low), (x, -b - .24, z0 + .1), .42) + [box("LADDER FOOT", "hull", (.05, .38, .05), (x + d, -f.side(x, q) - .08, q), 0, seg=0) for d in (-.2, .2) for q in (z0 * .2, z0 * .92)]
        for d in (-.72, .72):
            parts += [tube("LANDING FENDER", "fender", [(x + d, -b - .46, low), (x + d, -b - .46, z0 - .22)], .17, by(16, 9, 5)), *(box("LANDING BRACKET", "hull", (.16, .50, .12), (x + d, -b - .20, q), .01, seg=0) for q in (z0 - .30, .30 * z0))]
        for s in (1, -1):                                                                                       # two chains across each opening in the rail
            parts += [q for h in (.55, 1.0) for q in ([G.chain((x - .78, s * (f.edge(x) - .10), z0 + h), (x + .78, s * (f.edge(x) - .10), z0 + h), .014, "steel", .07)])]
        yg, wg = g.gate[1], 2.3 * g.q + 1.0
        for p, q in ((-b + 1.75, yg - wg), (yg + wg, b - 1.75)) if v.gate == "yes" else ((-b + 1.75, b - 1.75),):              # the stern's rail, open at the frame and at the rollers
            if q - p > 1.2:
                parts += K.rail([(g.x0 + .22, p, z0), (g.x0 + .22, q, z0)], 1.05, (.5,), 2.4, .024)
        parts += K.coil((e + .9, 0, z0), .45, 6, .05, "rope", 3) + K.buoy((g.rows[0] + m + 3.0, -b + .13, z0 + .62), (0, 1, 0))
    if v.people != "none":
        cx, cy = g.crane
        G.people(v, [(((cx + 1.5, cy + 6.2 * g.q, z0, -60),), "OPERATOR", 1.80, 0), (((g.x0 + 2.4, .05 * b, z0, 170),), "STANDING", 1.77, 1), (((g.walk - 1.2, g.crane[1] + 3.4, z0, 200),), "STANDING", 1.74, 2)], parts, z0)


def _barge_all(v, g, f, parts, moves, lamps):
    _barge(v, g, f, parts, moves, lamps)
    if len(g.legs) > 4 and not close():                                                                        # eight legs: the smallest things on them go first
        parts[:] = [p for p in parts if p.name not in ({"JACK GUIDE"} if light() else {"JACK HOSE", "JACK PIN", "LEG EYE", "BOLLARD RIB", "BOLLARD BAR"})]


def _cabins(v, g, parts, moves, lamps):
    _stack(v, g, parts, moves, lamps)
    if g.L > 54 and not close():
        parts[:] = [p for p in parts if p.name not in ("DOOR HANDLE", "STAIRS NOSE", "DOOR LEVER")]


def _pose(v, g, box_, side, front, aft):
    top = g.main + max(g.long - g.D + .7 - g.down(v), box_[4])
    return min(g.x0 - aft, box_[0]), max(g.x1 + front, box_[1]), max(g.b + side, box_[3], -box_[2]), top, max(g.T, g.T + .16 + g.down(v)) + .02


def _barge_extent(v):
    g = JackBarge(v.length, v.beam, v.depth, v.draught)
    s = Pose(v, g)
    e = _pose(v, g, crawler_reach(s, g.crane, g.q, g.boom), .65, .16, 4.4 * g.q if v.gate == "yes" else .1)
    return (*e[:4], max(e[4], s.gated - g.main + .1)) if s.gated else e


def _legs_far(v, g, mat):
    q = g.down(v)
    return slabs(*(("LEG", mat, x - g.r * .8, x + g.r * .8, (y - g.r * .8, y + g.r * .8), -g.T - q, g.long - g.T - q) for x, y in g.legs))


def _boom_far(v, g, at, pin, L, w):
    a, t = math.radians(v.up), math.radians(v.turn)
    B = E([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
    R = E([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]])
    P = [box("BOOM", "crane", (L, w * .7, w * .7), (L / 2, 0, 0), 0, seg=0).moved(B, (pin[0], 0, pin[1]))] + slabs(("CRANE HOUSE", "crane", -3.4 * w, pin[0], 1.7 * w, .8, pin[1] + 1.5 * w))
    return [p.moved(R, (at[0], at[1], g.main)) for p in P]


def _barge_far(v, g):
    return _legs_far(v, g, "gear") + _boom_far(Pose(v, g), g, g.crane, (1.75 * g.q, 2.2 * g.q), g.boom, 1.55 * g.q)


# --------------------------------------------------------------------------------------------- the cabins
def _stack(v, g, parts, moves, lamps):
    """Cabins of 6 x 3 m side by side and on each other, a walk with rails along their doors, stairs; on top the room for whoever jacks her up."""
    h, w0 = g.storey, g.half
    z = g.foot
    colour = v.colour if v.colour != "house" else "house"
    parts += [box("CABIN BEAM", "gear", (6.0, .24, .22), ((g.front + g.back) / 2, y, g.main + .11), .01, seg=0) for y in np.linspace(-w0 + .2, w0 - .2, g.units + 1)]
    for k in range(g.floors):
        n = g.units if k < 2 else max(2, g.units - 3)
        w = 1.5 * n
        a, c = z + k * h, z + (k + 1) * h - .06
        top = k == g.floors - 1

        def work(c_, n=n, w=w, k=k, top=top):                                                                       # noqa: B023
            H = c_.wall(0, 0).h
            for d in ((1, 0), (-1, 0)):
                i = G.facing(c_, d)
                q, wide, broad = c_.wall(0, i), [], []
                for j in range(n):
                    m = 3.0 * (j + .5)
                    if d[0] < 0 and (j % 2 == 0 if not top else j == n // 2):
                        G.side_door(c_, i, m - .62, .16, f"door_{k + 1}_{j + 1}", "Cabin door", (.60, .84), .78, 1.88, lamp=j % 4 == 0)
                        wide.append((m + .72, 1.60))
                    elif d[0] < 0:
                        wide.append((m, 1.60))
                        if not light():
                            c_.bits += K.louvre(q, m + .85, .5, .42, .5, colour)
                    else:
                        broad.append((m, 1.55))
                c_.bits += panes(q, wide, .86, .80) + panes(q, broad, *((1.15, .95) if not top else (1.9, 1.15)))
                if not light():
                    c_.bits += [box("CABIN POST", colour, (.12, .12, H - .02), tuple(q.space(E([s, H / 2]), .0)), .01, seg=0) for s in np.arange(0, q.w + .1, 3.0)]
            for s in (1, -1):
                i = G.facing(c_, (0, s))
                q = c_.wall(0, i)
                c_.bits += panes(q, [(m, 1.55) for m in (1.55, 4.45)], 1.05, .9)
                if not light():
                    c_.bits += K.boxed([box("RIB", colour, (.035, .035, H - .4), tuple(q.space(E([u, H / 2]), .014)), .004, seg=0) for u in np.arange(.22, q.w, .30) if min(abs(u - 1.55), abs(u - 4.45)) > .66])
        p, mv = G.deckhouse([(g.front, -w), (g.front, w), (g.back, w), (g.back, -w)], a, c, work, mat=colour, roof=colour, edge=.03, rim=False)
        parts += p
        moves.update(mv)
        if k:                                                                                                         # the walk, its brackets, its rail
            parts.append(box("CABIN WALK", "deck", (1.15, 2 * w + 1.3, .06), (g.back - .60, -.62, a - .03), .01))
            if not light():
                parts += K.rail([(g.back - .08, w - .02, a), (g.back - 1.12, w - .02, a), (g.back - 1.12, -w - 1.22, a), (g.back - .08, -w - 1.22, a)], 1.05, (.5,), 1.5, .022, low=False, feet=False)
                parts += [part("WALK BRACKET", "gear", *arrays(side_prism([(g.back, a - .05), (g.back - 1.1, a - .05), (g.back - 1.1, a - .12), (g.back, a - .70)], y - .03, y + .03)), 25) for y in np.arange(-w + .02, w + .1, 3.0)]
                y = -w - .72                                                                                             # stairs at starboard, up to the next walk
        if k and not light():
            low = z + (k - 1) * h if k > 1 else g.main
            x0 = g.back + 4.3
            parts += K.stairs((x0, -w - .72 if k == 1 else -1.5 * g.units - .72, low), (g.back - .02, -w - .72, a - .02), .80, 11, "gear")
    zt = z + g.floors * h
    w = 1.5 * (g.units if g.floors < 3 else max(2, g.units - 3))
    if not light():
        for y in np.arange(-w + 1.5, w - 1.0, 3.0):
            parts += K.cooler((g.back + 1.4, y, zt - .05), 180, .95, .72, .38)
        parts += K.whip((g.front - .4, w - .4, zt - .05), 5.0, (0, 0)) + K.whip((g.back + .4, w - .4, zt - .05), 4.0, (0, 0)) + K.dome((g.front - 1.2, -w + 1.0, zt - .06), .32, .72)
        parts += O.rafts((g.back - 1.05 + 2.6, -g.half - .55 if g.floors == 2 else -w - 1.0, g.main if g.floors == 2 else z + 2 * h - .05), 1) if g.floors > 2 else []
    # her lights on a post over the cabins, side lights beside the front
    side = (g.front + .02, w - .3, zt + .55)
    parts += [tube("LAMP BOARD POST", colour, [(g.front - .12, s * (w - .3), zt - .07), (g.front - .12, s * (w - .3), zt + .75)], .04, by(10, 6, 4)) for s in (1, -1)]
    lamps += lights(parts, side, (g.front - 2.4, 0), (g.back + .1, zt + .5), 4.6, zt - .06, colour)
    parts.append(tube("STERN LAMP POST", colour, [(g.back + .14, 0, zt - .07), (g.back + .14, 0, zt + .55)], .035, by(10, 6, 4)))
    for s in (1, -1):
        for n, (x, y, aim) in enumerate(((g.back + .1, w * .85, (-1, .1 * s, -.55)), (g.back + .1, w * .35, (-1, 0, -.4)))):
            lamps.append(K.flood(parts, f"flood.{'ps'[s < 0]}.{n}", (x, s * y, zt + .08), aim, .36, .26))


def _stack_rooms(v, g):
    w = g.half + .1
    out = [(g.walk, g.front + .2, -w - 1.25, w, g.main, g.foot + 2 * g.storey + 1.2)]
    if g.floors > 2:
        w = 1.5 * max(2, g.units - 3) + 1.3
        out.append((g.walk, g.front + .2, -w, w, g.foot + 2 * g.storey, g.top + 6))
    else:
        out.append((g.walk, g.front + .2, -w - 1.25, w, g.foot + 2 * g.storey, g.top + 6))
    return tuple(out)


def _stack_far(v, g):
    w = 1.5 * max(2, g.units - 3)
    return slabs(("CABINS", "house", g.back, g.front, g.half, g.main, g.foot + 2 * g.storey), *((("CABINS", "house", g.back, g.front, w, g.foot + 2 * g.storey, g.top),) if g.floors > 2 else ()))


# --------------------------------------------------------------------------------------------- the ship
def _pods(v):
    """Thrusters in rings under her, each turning round."""
    parts, moves = [], {}
    n = by(26, 12, 5)
    for k, (x, y, z, r, top) in enumerate(v.spots):
        a = f"thruster_{k + 1}"
        P = [part("NOZZLE STAY", "hull", *arrays(side_prism([(-1.2 * r, .95 * r), (.1 * r, .95 * r), (.25 * r, 1.4 * r), (-.8 * r, 1.4 * r)], -.08 * r, .08 * r)), 25), cyl("LEG", "hull", (0, 0, .2 * r), (0, 0, top - z + .25 * r), .30 * r, n), F.outward(revolve("POD", "hull", [(0, -1.2 * r), (.22 * r, -1.0 * r), (.34 * r, -.4 * r), (.34 * r, .4 * r), (0, .75 * r)], n, "x", 40)),
             F.outward(revolve("NOZZLE", "hull", [(.98 * r, -.42 * r), (1.12 * r, -.40 * r), (1.22 * r, .30 * r), (1.12 * r, .46 * r), (1.0 * r, .30 * r)], by(40, 18, 7), "x", 40, closed=True)).moved(t=(-.92 * r, 0, 0))]
        B = [cyl("PROPELLER HUB", "bronze", (-1.25 * r, 0, 0), (-.75 * r, 0, 0), .20 * r, by(18, 9, 5))]
        for i in range(4):                                                                                    # a blade: a twisted plate
            e = np.linspace(.15, .94, by(6, 3, 2))
            w = r * .30 * np.sin(np.pi * np.clip(.25 + .62 * (e - .15) / .79, 0, 1))
            t = np.radians(62 - 38 * e)
            U = np.stack([np.stack([-.95 * r + s * w * np.cos(t), s * w * np.sin(t), e * r], -1) for s in (-1, 1)], 1)
            V = np.concatenate([(U + [.03 * r, 0, 0]).reshape(-1, 3), (U - [.03 * r, 0, 0]).reshape(-1, 3)])
            m = len(e) * 2
            T = [q for j in range(0, m - 2, 2) for q in ((j, j + 1, j + 3), (j, j + 3, j + 2))]
            T = E(T + [(p + m, r_ + m, q + m) for p, q, r_ in T] + [q for j in range(0, m - 2, 2) for q in ((j, j + 2, j + 2 + m), (j, j + 2 + m, j + m), (j + 1, j + 1 + m, j + 3 + m), (j + 1, j + 3 + m, j + 3))] + [(m - 2, m - 1, 2 * m - 1), (m - 2, 2 * m - 1, 2 * m - 2), (0, m, m + 1), (0, m + 1, 1)])
            c, s = math.cos(i * math.pi / 2), math.sin(i * math.pi / 2)
            B.append(F.outward(part("PROPELLER BLADE", "bronze", V, T, 40)).moved(E([[1, 0, 0], [0, c, -s], [0, s, c]])))
        parts += [p.moved(t=(x, y, z), node=a) for p in P] + [p.moved(t=(x, y, z), node=a + "_prop") for p in B]
        moves[a] = Move((x, y, z), (0, 0, 1), "turn", -180, 180, title=f"Thruster {k + 1}")
        moves[a + "_prop"] = Move((x, y, z), (1, 0, 0), free=True, on=a, title=f"Propeller {k + 1}")
    return Model(_spare(parts), moves=moves)


class JackShip(Jack):
    """Drawn at 61 x 36 and 81 x 41 m."""
    base, corner, flare, bilge, area, heavy, round, storey = 61.0, (1.6, 3.2), (.05, .35), .8, (.16, .62), 1.0, False, 2.9

    def __init__(self, L, B, D, T):
        super().__init__(L, B, D, T)
        self.rake = ((5.2, .62), (8.5, .80))
        self.r = clip(.060 * B, 1.9, 2.6)
        self.jack = 6.6 * self.r / 2.16
        self.long = clip(1.05 * L + 24, 84, 96) if L < 75 else 88.0
        w = 1.30 * self.r + 1.35
        self.front = self.x1 - 2.6
        self.deep = clip(.165 * L, 9.5, 13.5)
        self.back = self.front - self.deep
        self.walk = self.back - 1.45
        self.y = self.b - w - 1.05
        self.fore, self.aft = self.walk - w - 1.0, self.x0 + w + 2.6
        self.legs = [(self.fore, self.y), (self.fore, -self.y), (self.aft, self.y), (self.aft, -self.y)]
        self.w = w
        self.half = self.b - 2.9
        self.floors = 5 if B < 39 else 6
        self.q = clip(B / 36, .9, 1.2)
        self.boom = clip(.76 * L, 42, 62)
        self.R = self.r + .95
        self.h = self.jack + 3.2
        self.top = self.main + self.floors * self.storey
        self.inner = .60 * self.half                                              # half of the upper two floors
        self.heli = clip(.34 * L, 19.5, 23.0)

    def can_rest(self, v):
        return v.deck != "tower"                                                                                                # (fifteen metres high: in the boom's way)

    def resting(self):
        """The boom nearly level over the deck, between the two legs at port, its end over the side."""
        dx, dy = self.fore - self.aft, 2 * self.y
        return 3.0, math.degrees(math.atan2(dy, dx) + math.asin((self.r + .9 + 1.225 * self.q) / math.hypot(dx, dy)))

    def crutch(self):
        """-> (its place on deck, how high the boom's lower side lies there over the deck, the way of the boom)"""
        up, t = (math.radians(a) for a in self.resting())
        d = (self.b - 2.9 + self.y) / math.sin(t)
        pin = self.R + 2.0
        return (self.aft + d * math.cos(t), -self.y + d * math.sin(t)), self.h + 1.60 + (d - pin) * math.tan(up) - (1.225 * self.q + .13) / math.cos(up), t

    def spots(self):
        r = .30 * self.T
        P = []
        for x, y in ((self.x0 + 4.4, .44 * self.b), (self.x0 + 4.4, -.44 * self.b), (self.x1 - 10.5, .42 * self.b), (self.x1 - 10.5, -.42 * self.b)):
            d = self.T * (.62 * (lambda t: .35 * t + .65 * t * t)(max(0, 1 - (x - self.x0) / 5.2)) if x < 0 else 0.0)
            P.append((x, y, -self.T + d - 1.42 * r, r, -self.T + d))
        return {"pod": tuple(P)}


def _ship(v, g, f, parts, moves, lamps):
    _ship_draw(v, g, f, parts, moves, lamps)
    parts[:] = _spare(parts)


def _ship_draw(v, g, f, parts, moves, lamps):
    z0, b = g.main, g.b
    down = g.down(v)
    _deck_edge(parts, g, f, z0)
    parts += G.both(K.strip(f.rim(z0 - .55, .01, .97, by(44, 20, 6), 0)[0], .16, .34, 9.0))
    crane = (g.aft, -g.y)
    for k, (x, y) in enumerate(g.legs):
        leg(parts, moves, f"leg_{k + 1}", x, y, z0, g.T, g.long, g.r, down, g.jack if (x, y) != crane else g.h, _down_title(k, 4), "lattice", "leg" if False else "white", "red", turn=0 if x < 0 else 180)
        guides(parts, x, y, (z0 - .45,), g.r, g.w - .80, 0 if x < 0 else 180)
        if (x, y) != crane:
            parts += jack_tower((x, y, z0), g.r, g.jack, 1 if y > 0 else -1, turn=0 if x < 0 else 180)
            pinions(parts, x, y, z0 + g.jack, g.r, 0 if x < 0 else 180)
    ring_crane(Pose(v, g), g, parts, moves, (*crane, z0), g.R, g.h, g.q, g.boom)
    lie, high, way = g.crutch()
    if v.deck != "tower":
        crutch(parts, lie, way, z0, z0 + high, 2.45 * g.q)
    # the open deck
    a, c = g.aft + g.w + 1.4, g.fore - g.w - 1.4
    if v.deck == "cargo":
        _goods(v, parts, a, min(c, lie[0] - 2.6), b - 7.6, b - 1.2, z0, "ship")
        _goods(v, parts, a + 3.0, c, -b + 1.2, -b + 6.4, z0, False)
        parts += _plain(O.pipe_stack(((a + c) / 2 - 1, .06 * b, z0), 12.0, .38, 5, 3))
    elif v.deck == "tower":                                                                                              # lengths of a turbine's tower upright on their rings
        s = 5.4
        n = 0
        for x in np.arange(a + 2.6, c - 2.2, s):
            for y in (.10 * b, .10 * b + s, .10 * b + 2 * s):
                if y + 2.4 > b or n >= 6 - (v.load == "tower"):                                                    # (one hangs on the hook)
                    continue
                n += 1
                L = 15.0
                parts += [cyl("TOWER SECTION", "white", (x, y, z0 + .55), (x, y, z0 + .55 + L), 2.1, by(56, 28, 10), r2=1.98), cyl("TOWER MOUTH", "dark", (x, y, z0 + .55 + L), (x, y, z0 + .555 + L), 1.86, by(56, 28, 10)), cyl("TOWER RING", "yellow", (x, y, z0), (x, y, z0 + .60), 2.32, by(48, 24, 9))]
                if not light():
                    parts += [cyl("TOWER FLANGE", "steel", (x, y, z0 + .55 + L - .14), (x, y, z0 + .56 + L), 2.05, by(56, 28, 10))] + [box("TOWER FOOT", "yellow", (.9, .30, .5), (0, 0, 0), .02, seg=by(1, 0, 0)).moved(E([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]]), (x + 2.6 * math.cos(t), y + 2.6 * math.sin(t), z0 + .25)) for t in np.arange(8) * math.pi / 4]
        _goods(v, parts, a + 3.0, c, -b + 1.2, -b + 6.4, z0, False)
    # winches at the four corners, bollards, rails, lids
    for x, y, t in ((g.x0 + 2.0, .30 * b, 0), (g.x0 + 2.0, -.16 * b, 0)):
        parts += _winch((x + .4, y, z0), t, 1.35)
        parts += G.roller((g.x0 + .30, y - .4, z0 + .2), (g.x0 + .30, y + .4, z0 + .2), .16)
    for s in (1, -1):
        parts += _winch((g.front + 1.05, s * (.62 * b), z0), 180, 1.0)
        parts += G.roller((g.x1 - .45, s * .62 * b - .35, z0 + .2), (g.x1 - .45, s * .62 * b + .35, z0 + .2), .14)
    for x in (g.x0 + 2.6, a + 1.2, c - 1.0, g.x1 - 4.6):
        parts += G.both(bollard_pair((x, f.edge(x) - .52, z0), 1, 1.0))
    parts += rails(f, z0, ((.045, .945),), 1.1, by(2.8, 4.0, 6), -.14, False)
    if not light():
        parts += K.rail([(g.x0 + .25, y, z0) for y in (-.80 * b, -.30 * b)], 1.1, (.5,), 1.9, .024) + K.rail([(g.x0 + .25, y, z0) for y in (.45 * b, .85 * b)], 1.1, (.5,), 1.9, .024)
        if v.deck == "clear":
            parts += [q for x in np.arange(a + 1, c, 5.5) for y in (-.55, -.18, .18, .55) for q in oval_lid((x, y * b, z0))]
        parts += [cyl("LASHING EYE", "gear", (x, y, z0 - .01), (x, y, z0 + .02), .10, by(12, 6, 5)) for x in np.arange(a, c + .1, by(3.0, 4.5, 6.0)) for y in np.arange(-.34, .35, .17) * b] if v.deck != "cargo" else []
        x = a + 2.2                                                                                                      # a ladder down her side
        parts += F.ladder((x, b + .24, -.3 * g.T), (x, b + .24, z0 + .1), .45) + [box("LADDER FOOT", "hull", (.05, .36, .05), (x + d, f.side(x, q) + .08, q), 0, seg=0) for d in (-.22, .22) for q in (z0 * .1, z0 * .5, z0 * .95)]
        parts += K.buoy((x + 2.0, b - .08, z0 + .72), (0, -1, 0))
        parts += K.coil((g.x0 + 4.6, .45 * b, z0), .55, 6, .06, "rope", 3)
    if v.people != "none":
        G.people(v, [(((g.x0 + 4.4, .20 * b, z0, 170),), "STANDING", 1.74, 2)], parts, z0)


def _ship_extent(v):
    g = JackShip(v.length, v.beam, v.depth, v.draught)
    return _pose(v, g, ring_reach(Pose(v, g), (g.aft, -g.y), g.R, g.h, g.q, g.boom), .5, .05, .05)


def _ship_far(v, g):
    return _legs_far(v, g, "white") + _boom_far(Pose(v, g), g, (g.aft, -g.y), (g.R + 2, g.h + 1.6), g.boom, 2.45 * g.q)


def _octagon(r):
    return [(r / math.cos(math.pi / 8) * math.cos(a), r / math.cos(math.pi / 8) * math.sin(a)) for a in math.pi / 8 + np.arange(8) * math.pi / 4]


def _helideck(parts, x, z, r, back, wall, half):
    """An eight-sided deck on a frame of tubes: circle, H, white edge, lamps, a net round it, struts to the front of the house (``wall`` = its x, ``half`` its half breadth)."""
    from ..hull import prism
    P = _octagon(r)
    parts += [part("HELIDECK", "deck", *arrays(prism([(x + a, b) for a, b in P], z, z + .22)), 25), part("HELIDECK EDGE", "house", *arrays(prism([(x + a * 1.012, b * 1.012) for a, b in P], z - .32, z + .06)), 25)]
    top = z + .223
    t = np.linspace(0, 2 * math.pi, by(64, 32, 12), endpoint=False)

    def ring(q, w, mat, name="HELIDECK MARK"):
        A = np.concatenate([np.stack([x + (q - w / 2) * np.cos(t), (q - w / 2) * np.sin(t), 0 * t + top], 1), np.stack([x + (q + w / 2) * np.cos(t), (q + w / 2) * np.sin(t), 0 * t + top], 1)])
        n = len(t)
        i, j = np.arange(n), (np.arange(n) + 1) % n
        return part(name, mat, A, np.concatenate([np.stack([i, n + i, n + j], 1), np.stack([i, n + j, j], 1)]), 30)
    parts += [ring(.5 * r, 1.0, "yellow")]
    parts += [box("HELIDECK MARK", "white", (3.0, .42, .008), (x, s * .95, top + .002), 0, seg=0) for s in (1, -1)] + [box("HELIDECK MARK", "white", (.42, 1.5, .008), (x, 0, top + .002), 0, seg=0)]
    if not light():
        Q = [(x + a * .965, b * .965) for a, b in P]
        parts += [part("HELIDECK MARK", "white", *arrays(prism([(p[0], p[1]), (q[0], q[1]), (q[0] * .985 + x * .015, q[1] * .985), (p[0] * .985 + x * .015, p[1] * .985)], top - .01, top + .003)), 25) for p, q in zip(Q, Q[1:] + Q[:1])]
        N = [E([x + a * (1 + 1.45 / r), b * (1 + 1.45 / r), z + .16]) for a, b in P]
        I = [E([x + a * 1.012, b * 1.012, z - .05]) for a, b in P]
        B, fine = [], []
        for k in range(8):
            a, b, c, d = I[k], I[(k + 1) % 8], N[k], N[(k + 1) % 8]
            m = by(7, 4, 1)
            B += [(c, d)] + [(a + (b - a) * u, c + (d - c) * u) for u in np.linspace(0, 1, m + 1)[:-1]]
            if close():
                fine += [(a + (c - a) * u, b + (d - b) * u) for u in (.2, .4, .6, .8)] + [(a + (b - a) * u, c + (d - c) * u) for u in np.arange(.02, 1, .035)]
        parts += [bars("HELIDECK NET FRAME", "rail", B, .035, by(7, 5, 3))] + ([bars("HELIDECK NET", "rail", fine, .008, 3)] if fine else [])
        parts += [cyl("HELIDECK LAMP", "green", (x + .955 * r * math.cos(u) / max(abs(math.cos((u + math.pi / 8) % (math.pi / 4) - math.pi / 8)), .9), .955 * r * math.sin(u) / max(abs(math.cos((u + math.pi / 8) % (math.pi / 4) - math.pi / 8)), .9), top - .01), (x + .955 * r * math.cos(u) / max(abs(math.cos((u + math.pi / 8) % (math.pi / 4) - math.pi / 8)), .9), .955 * r * math.sin(u) / max(abs(math.cos((u + math.pi / 8) % (math.pi / 4) - math.pi / 8)), .9), top + .10), .07, by(8, 5, 4)) for u in np.arange(16) * math.pi / 8]
    w = .66 * r
    U = z - .40
    S = [((x - .86 * r, y, U), (x + .86 * r, y, U)) for y in (-w * .8, 0, w * .8)] + [((x + u * r, -.80 * r, U), (x + u * r, .80 * r, U)) for u in (-.5, 0, .5)]
    parts.append(bars("HELIDECK FRAME", "house", S, .17, by(12, 7, 4)))
    D = []
    for y in (-w * .8, w * .8):                                                                                      # to the roof under it and to the front wall
        yy = float(np.clip(y, -half + .3, half - .3))
        D += [((back, yy, U - 2.2), (max(back, x - .5 * r), y, U)), ((wall - .05, yy, U - 5.6), (x + .5 * r, y, U)), ((wall - .05, yy, U - 5.4), (x, y, U)), ((wall - .05, yy, U - 2.4), (x, y, U))]
    parts.append(bars("HELIDECK FRAME", "house", D, .14, by(12, 7, 4)))


def _lifeboat(parts, moves, node, x, y, z, s, wall, edge):
    """An enclosed boat outside her side, ready to go straight down: two davits on a shelf along the house reach out over it. ``edge`` = where the shelf ends."""
    from .deck_things import _boat
    l = 8.0
    B = [replace(p, name=p.name) for p in _boat(l, node="lifeboat") if p.name != "LIFEBOAT WINDOW" or np.ptp(p.V[:, 1]) > .5]
    parts += [p.moved(t=(x, y, z + 1.55), node=node) for p in B]
    moves[node] = Move((x, y, z + 1.55), (0, 0, -1), "slide", 0, 26, title="Lifeboat, port" if s > 0 else "Lifeboat, starboard")
    parts += [box("BOAT SHELF", "house", (l + 1.0, abs(edge - wall) + .2, .14), (x, (wall + edge) / 2 - s * .1, z - .07), .02)]
    for q in (-2.7, 2.7):
        foot, top = edge - s * .45, z + 4.15
        P = F._soft([(x + q, foot, z - .05), (x + q, foot, top - .1), (x + q, y + s * .30, top + .12)], .7)
        parts += [tube("DAVIT", "house", P, .16, by(14, 8, 5)), bars("DAVIT", "house", [((x + q, wall - s * .05, z + 2.2), (x + q, foot, top - .75)), ((x + q, foot, top - 1.5), (x + q, foot + s * 1.5, top - .02))], .09, by(10, 6, 4)), bars("DAVIT WIRE", "steel", [((x + q, y, top + .05), (x + q, y, z + 2.5))], .025, 5),
                  part("SHELF BRACKET", "house", *arrays(side_prism([(0, z - .1), (abs(edge - wall), z - .1), (abs(edge - wall), z - .25), (0, z - 1.6)], -.06, .06).rotate([0, 0, 90 * s]).translate([x + q, wall, 0])), 25)]
        parts += [] if light() else [box("DAVIT WINCH", "gear", (.55, .5, .5), (x + q * .72, foot - s * .35, z + .24), .03, seg=0), cyl("DAVIT SHEAVE", "gear", (x + q - .12, y, top - .10), (x + q + .12, y, top - .10), .20, by(16, 8, 5))]
    if not light():
        e = edge - s * .08
        parts += K.rail([(x - l / 2 - .4, wall + s * .05, z), (x - l / 2 - .4, e, z), (x - 1.1, e, z)], 1.05, (.5,), 1.6, .022, low=False, feet=False) + K.rail([(x + l / 2 + .4, wall + s * .05, z), (x + l / 2 + .4, e, z), (x + 1.1, e, z)], 1.05, (.5,), 1.6, .022, low=False, feet=False)


def _ship_house(v, g, parts, moves, lamps):
    _house_draw(v, g, parts, moves, lamps)
    parts[:] = _spare(parts)


def _house_draw(v, g, parts, moves, lamps):
    """Five or six floors over her whole breadth at the bow, the upper ones narrower; a walk along the aft side of each with stairs, lifeboats at both sides, the wheelhouse aft on the roof, the
    helicopter deck forward over the bow."""
    h, z0 = g.storey, g.main
    n = g.floors
    halves = [g.half if k < n - 2 else g.inner for k in range(n)]
    for k, w in enumerate(halves):
        a, c = z0 + k * h, z0 + (k + 1) * h - .02
        above = halves[k + 1] if k < n - 1 else 0
        f1 = g.front if k < n - 2 else g.front - .8

        def work(c_, k=k, w=w):                                                                                                   # noqa: B023
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                i = G.facing(c_, d)
                q, got = c_.wall(0, i), []
                step = 2.6 if g.L < 72 else 2.95
                m = int((q.w - .6) / step)
                doors = {max(0, m // 5), *((m - 1 - m // 5,) if k == 0 else ())} if d[0] < 0 else set()
                for j in range(m):
                    s = q.w / 2 + (j - (m - 1) / 2) * step
                    if j in doors:
                        G.side_door(c_, i, s - .4, .18, f"door_{k + 1}_{'a' if d[0] < 0 else 'ps'[d[1] < 0]}{j + 1}", "Door", (.58, .84), .82, 1.95, lamp=False)
                    elif d[0] < 0 and k == 0 and j % 3 == 1 and not light():
                        c_.bits += K.louvre(q, s - .55, 1.0, 1.1, 1.1, "louvre")
                    else:
                        got.append((s, 1.62))
                c_.bits += panes(q, got, .74, .94 if k else .74, .16, n=1)
        r = 1.2 if k < n - 2 else 1.0
        p, mv = G.deckhouse([(f1, -w + r), (f1, w - r), (f1 - r * .8, w), (g.back, w), (g.back, -w), (f1 - r * .8, -w)], a, c, work, edge=.10, roof="deck" if above < w else "house")
        parts += [e for e in p if e.name not in ("HOUSE INSIDE", "CABIN FLOOR", "CABIN CEILING")]                                                                       # (its windows are shut: nobody sees it)
        moves.update(mv)
        if k:                                                                                                                     # the walk along its aft side
            parts.append(box("HOUSE WALK", "deck", (1.35, 2 * w, .08), (g.back - .66, 0, a - .03), .01))
            if not light():
                gap = .80 * w                                                                                                       # (open where the stairs arrive)
                parts += K.rail([(g.back - 1.28, w - .05, a), (g.back - 1.28, -w + .05, a)], 1.05, (.5,), by(2.4, 4.5, 5), .022, low=False, feet=False) + [e for s in (1, -1) for e in K.rail([(g.back - 1.28, s * (w - .05), a), (g.back - .05, s * (w - .05), a)], 1.05, (.5,), 1.2, .022, low=False, feet=False)]
                parts += [part("WALK BRACKET", "house", *arrays(side_prism([(g.back, a - .06), (g.back - 1.25, a - .06), (g.back - 1.25, a - .14), (g.back, a - .72)], y - .02, y + .02)), 25) for y in np.arange(-w + .1, w, 2.35)]
                del gap
    if not light():                                                                                                                  # outside stairs, zig-zag before the walks
        x = g.back - 1.28 - .48
        for k in range(1, n):
            s = 1 if k % 2 else -1
            low = z0 + (k - 1) * h
            w = halves[k]
            y0 = .52 * g.inner
            parts += K.stairs((x, y0 - s * 2.15, low), (x, y0 + s * 2.15, z0 + k * h - .02), .82, by(11, 6, 3), "house")
            parts += [box("STAIRS LANDING", "deck", (.98, 1.05, .06), (x, y0 + s * 2.66, z0 + k * h - .03), .01), part("WALK BRACKET", "house", *arrays(side_prism([(x + .4, z0 + k * h - .06), (x - .48, z0 + k * h - .06), (x + .4, z0 + k * h - .5)], y0 + s * 2.66 - .03, y0 + s * 2.66 + .03)), 25)]
            parts += K.rail([(x - .46, y0 + s * 2.16, z0 + k * h), (x - .46, y0 + s * 3.16, z0 + k * h), (x + .46, y0 + s * 3.16, z0 + k * h)], 1.05, (.5,), 1.2, .022, low=False, feet=False)
        step = z0 + (n - 2) * h
        for s in (1, -1):                                                                                                            # rails round the lower roof
            parts += K.rail([(g.back + .1, s * (g.half - .1), step), (g.front - 1.1, s * (g.half - .1), step), (g.front - .12, s * (g.half - 1.15), step), (g.front - .12, s * (g.inner + .1), step)], 1.05, (.5,), by(2.4, 4.5, 5), .022, low=False)
            parts += O.rafts((g.back + 3.0, s * (g.half - .75), step + .04), 1)
            parts += K.cooler((g.front - 2.6, s * (g.inner + 1.6), step + .04), 90 * s, 1.5, 1.1, .7) + K.mushroom((g.front - 4.4, s * (g.inner + 1.4), step + .04), .22, .7)
    # lifeboats
    xm = (g.front + g.back) / 2 - .3
    for s, node in ((1, "lifeboat_port"), (-1, "lifeboat_star")):
        _lifeboat(parts, moves, node, xm, s * (g.b + 1.62), z0 + 1.15 * h, s, s * g.half, s * (g.b - .06))
    # the wheelhouse on the roof, aft, with sight over the whole deck
    zt = g.top + .04
    wx, wl, ww = g.back + .2, 5.8, min(g.inner - .6, 6.2)
    half = [(wx + wl, ww - 1.4), (wx + wl - 1.0, ww), (wx + .5, ww), (wx, ww - .5)]
    p, mv, top, _o = G.bridge(half, zt, zt + 1.05, zt + 2.45, .30, .0, .16, door="side", door_x=wx + 2.6, panes=2.2, over=.30, fascia="house", chairs=1, desk=.9, helm=0)
    parts += p
    moves.update(mv)
    p, mv, tip = O.tower(wx + 2.9, top - .02, 6.6, (1.9, 1.5), (.8, .7), radars=2, rake=-.4, door=False)
    parts += p
    moves.update(mv)
    if not light():
        parts += K.dome((wx + 1.0, ww * .62, top - .03), .62, 1.55, .3) + K.dome((wx + 1.0, -ww * .62, top - .03), .62, 1.55, .3) + K.whip((wx + .4, ww - .6, top - .02), 4.2, (0, 0)) + K.whip((wx + .4, -ww + .6, top - .02), 3.4, (0, 0)) + F.horn((wx + wl - .8, 1.2, top - .02))
        parts += K.rail([(g.back + .1, -g.inner + .1, zt), (g.back + .1, g.inner - .1, zt), (wx + wl + .8, g.inner - .1, zt)], 1.05, (.5,), by(2.4, 4.5, 5), .022, low=False) + K.rail([(g.back + .1, -g.inner + .1, zt), (wx + wl + .8, -g.inner + .1, zt)], 1.05, (.5,), by(2.4, 4.5, 5), .022, low=False)
    ye = -g.inner + 1.5
    parts += O.exhausts((g.back + 1.2, ye - 0, zt), 3, .20, 3.4, -.5, .55) if g.inner - ww > 1.9 else O.exhausts((g.back + 1.4, -g.half + 1.3 + .6, z0 + (n - 2) * h + .04), 3, .22, 4.4, -.5, .60)
    if v.heli == "yes":
        _helideck(parts, g.front + .30 * g.heli, g.top + 2.4, g.heli / 2, wx + wl + .6, g.front - .8, g.inner)
    mast = tuple(E(tip) + [.12, 0, -.45])
    side = (wx + wl - 1.6, ww + .40, top - .45)
    lamps += O.ship_lights(parts, side, mast, (g.back - 1.30, 0, z0 + (n - 1) * h + 1.2), tuple(E(tip) + [0, 0, .12]), (g.x1 - .35, 0, z0 + 3.4), (tip[0] - .1 + .2, .42, tip[2] - 3.0))
    parts.append(tube("FORE LAMP POST", "house", [(g.x1 - .45, 0, z0), (g.x1 - .45, 0, z0 + 3.45)], .07, by(12, 7, 5)))
    for s in (1, -1):
        for i, (x, y, z, aim) in enumerate(((wx + .1, ww * .8, top + .10, (-1, .1 * s, -.5)), (g.back - .1, g.half - 1, z0 + (n - 2) * h + .14, (-1, 0, -.6)))):
            lamps.append(K.flood(parts, f"flood.{'ps'[s < 0]}.{i}", (x, s * y, z), aim, .42, .30))


def _house_rooms(v, g):
    h, z0 = g.storey, g.main
    step = z0 + (g.floors - 2) * h
    out = [(g.back - 2.3, g.front + .15, -g.half - .15, g.half + .15, z0, step + 1.9), (g.back - 2.3, g.front, -g.inner - .2, g.inner + .2, step, g.top + 12.5), (g.front, g.x1 - .1, -.4, .4, z0, z0 + 3.8)]
    x = (g.front + g.back) / 2 - .3
    out += [(x - 4.8, x + 4.8, *sorted((s * g.half, s * (g.b + 3.2))), z0 + 1.0, z0 + 1.15 * h + 4.4) for s in (1, -1)]
    if g.half < 99 and g.inner < g.half:
        out.append((g.back, g.front, -g.half, g.half, step, step + 5.2))
    if v.heli == "yes":
        c, r = g.front + .30 * g.heli, g.heli / 2 + 1.7
        out.append((c - r, c + r, -r, r, g.top - 4.2, g.top + 3.0))
    return tuple(out)


def _house_far(v, g):
    h, z0 = g.storey, g.main
    step = z0 + (g.floors - 2) * h
    c, r = g.front + .30 * g.heli, g.heli / 2
    return slabs(("HOUSE", "house", g.back, g.front, g.half, z0, step), ("HOUSE", "house", g.back, g.front, g.inner, step, g.top), ("BRIDGE", "frame", g.back, g.back + 5.8, 6.0, g.top, g.top + 2.8), *((("HELIDECK", "deck", c - r, c + r, r * .9, g.top + 2.2, g.top + 2.6),) if v.heli == "yes" else ()))


LEGS = lambda water, air: (pick("legs", "The legs", (("up", "Up, she floats"), ("down", "Down, to stand on: lift her out of the water", 0)), "Legs"), Number("water", "How deep the water is", 3, water, .5, "m", True, "Legs"), Number("air", "Her bottom over the water", 1, air, .5, "m", True, "Legs"))      # noqa: E731
CRANE = lambda loads, helm=("yes", "no"): (Number("up", "The boom stands at", 25, 80, 1, "°", True, "Cranes"), Number("turn", "Turned from the bow to port", -180, 180, 1, "°", True, "Cranes"), pick("load", "On the hook", loads, "Cranes"),                                # noqa: E731
                       Number("hook", "The hook's height over the deck", 3, 60, .5, "m", True, "Cranes"), pick("rest", "While she floats and nothing hangs on the hook", (("rest", "The boom lies in its rest"), ("work", "The boom stands as set", 0)), "Cranes"), pick("helm", "Someone in the crane", tuple((q, q.capitalize(), *((.5,) if k else ())) for k, q in enumerate(helm)), "Cranes"))
COLOUR = pick("colour", "The cabins are", (("house", "White"), ("crate_blue", "Blue", .4), ("crate_tan", "Sand", .3)))
_over_gate = lambda f: JackBarge(f["length"], f["beam"], f["depth"], f["draught"]).over_gate()                    # noqa: E731
END = dict(limits=(150000, 60000, 7000))
MODULES = (
    replace(hull("jackup_barge_hull", "Barge on legs with a crawler crane", JackBarge, _barge_all, lambda g, f: (0, 0, 0, 0, 0), ships=(25, 64), name=lambda g: (g.x1 - .24 * g.l, g.main - (1.43 if g.main > 1.75 else .93)), stern=lambda g: (-.45 * g.b, g.main - 1.3) if g.main > 1.4 else None, size=.80, port=.30, far=_barge_far, **END,
                 fields=(*LEGS(30, 12), *CRANE((("none", "Nothing"), ("pile", "A tube pile", 0), ("box", "A container", 0))), pick("gate", "Over the stern", (("yes", "Frame that holds piles"), ("no", "Nothing", .7))), pick("deck", "On her deck", (("full", "Boxes, pipes, a pile"), ("clear", "Nothing", .4))), PEOPLE),
                 auto={"water": lambda f: clip(.30 * f["length"], 6, 18), "air": lambda f: 5.0, "up": lambda f: _over_gate(f)[0], "turn": lambda f: _over_gate(f)[1], "hook": lambda f: 9.0}), extent=_barge_extent),
    house("jackup_cabins", "Cabins on each other", JackBarge, _cabins, lambda g: (g.walk, g.front), _stack_rooms, lambda g: 1.4 * g.units * g.floors, lambda g: (g.front, g.top - 1.2), ships=(25, 64), far=_stack_far, limits=(70000, 30000, 2400), fields=(COLOUR,)),
    replace(hull("jackup_ship_hull", "Ship on legs with a crane round one", JackShip, _ship, lambda g, f: (0, 0, 0, 0, 0), ships=(56, 90), name=lambda g: (g.x1 - .34 * g.l, g.main - 1.96), stern=lambda g: (0, g.main - 1.6), size=1.05, port=.42, far=_ship_far, **END,
                 fields=(*LEGS(55, 16), *CRANE((("none", "Nothing"), ("tower", "A length of a tower", 0), ("pile", "A tube pile", 0), ("box", "A container", 0)), ("no", "yes")), pick("deck", "On her deck", (("cargo", "Boxes, baskets, pipes"), ("tower", "Tower sections", .8), ("clear", "Nothing", .4))), PEOPLE),
                 auto={"water": lambda f: 35.0, "air": lambda f: 9.0, "up": lambda f: 62.0, "turn": lambda f: 78.0, "hook": lambda f: 14.0}), extent=_ship_extent),
    house("jackup_house", "House with a helicopter deck", JackShip, _ship_house, lambda g: (g.back - 2.3, g.front), _house_rooms, lambda g: .16 * g.half * g.deep * g.floors, lambda g: (g.back + 6.0, g.top + 1.8), ships=(56, 90), far=_house_far, limits=(120000, 50000, 3300),
          fields=(pick("heli", "Helicopter deck", (("yes", "Yes"), ("no", "No", .5))),)),
    Drive("jackup_thrusters", "Four thrusters that turn round", _pods, ships=(56, 90), weight=0, asks=("spots",), what="pod", count=lambda v: 4, rooms=D._rooms(1.9, 1.4, wide=1.28), mass=D._t, high=lambda v: .01, limits=(9000, 2600, 700)),
)
