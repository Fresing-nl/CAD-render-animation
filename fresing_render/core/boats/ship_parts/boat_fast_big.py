"""The two larger fast boats (task 0892c): a patrol vessel of 30 to 45 m with a leaning bow, and a large crew vessel of 34 to 74 m whose upright bow is as
deep as she is high and whose fore part rises out of a long low working deck.

Hulls: ``Fast`` from ``boat_fast_hull.py`` (the patrol vessel) and ``Large`` (the crew vessel: her lines from shares of length and breadth, then the deck cut
out of her). Houses: a long tier with doors, port lights and a rail round its roof, and the wheelhouse of ``boat_fast_house.py`` on it. What she carries: ``boat_fast_gear.py``.
"""
import math
from types import SimpleNamespace

import numpy as np
from .. import boat_kit as K, fit as F, hull as H, shared as S
from ..boat_kit import box, by, light
from ..cabin import Ring
from ..model import Model
from ..ship_form import Area
from ..ship_frame import Field, House, Hull, Number, form, shifted
from ...vehicles import kit
from ...vehicles.kit import part, tube
from . import boat_fast_house as W
from ..hull import weld
from .boat_fast_hull import ASKS, PATROL, PEOPLE, Fast, _pick, finish, outward_of, brackets, paint, people, port_side, slanted, stripes, tree_of, turn_

E = np.array


# --------------------------------------------------------------------------------------------- the large crew vessel's hull
SHARE = (0, .10, .30, .45, .60, .72, .84, .93, 1.0)
TOP = (.93, .98, 1.0, .99, .90, .72, .46, .23, .02)
DECK = (.93, .98, 1.0, .98, .86, .66, .39, .175, .0)
CHINE = (.89, .95, .97, .92, .76, .55, .31, .13, .0)


class Large(Fast):
    """``deck`` = the working deck aft; ``step`` = (where the fore part's wall stands, the working deck's height); ``top`` = the fore part's deck."""
    def __init__(self, length, beam, depth, draught, aft):
        self.look = SimpleNamespace(L=length, half=beam / 2, aft=depth - draught, T=draught, turn=.45, camber=.0)
        self.length, self.beam, self.depth, self.draught = length, beam, depth, draught
        self.stern, self.bow, self.kx, self.ky = -length / 2, length / 2, 1.0, 1.0
        z, T, h = depth - draught, draught, beam / 2
        self.low, self.top = z, z + 2.5
        self.step = (self.stern + aft * length, z)
        self.main, self._w = (0, 0), {}
        at = lambda S_, Y, Z, end=1.0: E([(self.stern + s * length * end, y * h, q) for s, y, q in zip(S_, Y, Z)])        # noqa: E731
        up = lambda a, b, p=2.0: [a + (b - a) * max(0, (s - .35) / .65) ** p for s in SHARE]                 # noqa: E731
        rows = [at(SHARE, TOP, up(self.top, self.top + .012 * length)), at(SHARE, DECK, up(z * .96, z * 1.35), .997), at(SHARE, CHINE, up(.04, z * .72, 1.4), .994),
                E([(self.stern + s * length, y * h, -T * d) for s, y, d in ((0, .50, .12), (.2, .54, .24), (.4, .50, .38), (.58, .37, .48), (.74, .22, .55), (.88, .09, .60), (.985, 0, .60))]),
                E([(self.stern + s * length, 0, -T * d) for s, d in ((0, .20), (.15, .32), (.35, .55), (.55, .74), (.75, .90), (.93, 1.0), (.962, 1.0), (.977, .93))])]
        self.lines = [rows[0] * [1, 0, 1], *rows]
        self._x = np.linspace(self.stern - .5, self.bow + .5, 1201)
        self._yz = E([[H.curve(P[:, 0], P[:, k], np.clip(self._x, P[0, 0], P[-1, 0])) for k in (1, 2)] for P in self.lines])

    def rim(self, x) -> float:
        if x >= self.step[0]:
            return float(self.at(x)[0][1])
        y = self.side(x, self.low)
        r, d = self.look.turn, x - self.stern
        return y - (r - math.sqrt(max(0.0, r * r - (r - d) ** 2)) if 0 <= d < r else r if d < 0 else 0)

    def areas(self) -> tuple:
        s, L = self.step[0], self.length
        f = np.linspace(self.stern + .8, s - .3, 7)
        e = self.stern + .90 * L
        return (Area("main", self.stern + .6, s - .25, self.low, min(self.rim(x) for x in f) - .62), Area("fore", s + .2, e, self.top, self.rim(e) - .16))

    def swoop(self, d=0.0):
        """The line her side takes from the working deck up to the fore part's deck, seen from the side."""
        x, h = self.step[0] - 1.9, self.top - self.low
        t = np.linspace(0, 1, by(15, 9, 4))
        P = [(x + 3.2 * u, self.low + h * (u ** 1.7 * (1 - u) + u * (1 - (1 - u) ** 2.2))) for u in t]
        return [(a, b + d) for a, b in P]

    def cut(self, M):
        """The working deck: her sides sweep up to the fore part, between them its wall stands upright."""
        x, z = self.step
        P = [(-999, z), *self.swoop(), (self.step[0] + 1.2, 99), (-999, 99)]
        return M - H.side_prism(P, -99, 99) - S.box((-999, x), (-(w := self.rim(x - .1) - .42), w), (z, 99))

    def skin(self, M, angle=24.0) -> list:
        return S.hull_parts(M, self.low - .35, angle)

    def body(self) -> float:
        return .072 * self.length * self.beam * self.depth


def share_aft(L):
    """How much of her length the working deck takes: what three real ones had."""
    return float(np.interp(L, (34, 53, 74), (.329, .50, .235)))


def _large_form(v):
    return Large(v.length, v.beam, v.depth, v.draught, v.aft / 100)


def windows(b, parts, z, x0, x1, tree, wide=.92, high=.32, pitch=1.45):
    """A row of windows in her side."""
    n = max(1, int((x1 - x0) / pitch))
    for k in range(n):
        x = x0 + (k + .5) * (x1 - x0) / n
        for s in (1, -1):
            y0, y1 = b.side(x - .4, z), b.side(x + .4, z)
            lean = (b.side(x, z + .15) - b.side(x, z - .15)) / .30
            u = E([.8, y1 - y0, 0]) / math.hypot(.8, y1 - y0)
            up = E([0, lean, 1.0])
            up = (up - u * (up @ u)) / np.linalg.norm(up - u * (up @ u))
            u, up = u * [1, s, 1], up * [1, s, 1]
            nr = np.cross(up, u) * (1 if s > 0 else -1) * -1
            nr = nr if nr[1] * s > 0 else -nr
            u = np.cross(up, nr)
            o = E([x, s * b.side(x, z), z]) - u * wide / 2 - up * high / 2 + nr * .012
            w = K.face(tuple(o), tuple(u), tuple(up), wide, high)
            parts += W.port_light(w, 0, 0, wide, high)


def band(b, parts, z, x0, x1, tree, h=.72):
    """A long dark band of glass in her side, running out to a point forward, with its panes in it."""
    if light():
        return
    for s in (1, -1):
        place = lambda t, u, s=s: F.on_side(tree, 0, z, s)(-s * t, u)                                 # noqa: E731  (t = x)
        parts += K.patch(place, [(x0 + .45, -h / 2), (x1 - 2.4, -h / 2), (x1, h / 2 - .04), (x1 - .15, h / 2), (x0, h / 2)], "frame", .012, "GLASS BAND", by(.35, .7, 2))
        n = max(2, int((x1 - x0 - 1.6) / 1.55))
        xs = np.linspace(x0 + .20, x1 - 1.0, n + 1)
        for k, (a, c) in enumerate(zip(xs[:-1], xs[1:])):
            low = lambda q: max(-h / 2 + .06, h / 2 - .06 - (x1 - .20 - q) / 2.4 * h) if q > x1 - 2.4 else -h / 2 + .06      # noqa: E731
            a0 = a + (.42 if k == 0 else 0)
            P = [(a0, low(a)), (c - .06, low(c - .06)), (c - .06, h / 2 - .06), (a, h / 2 - .06)]
            if P[2][1] - P[1][1] > .10:
                parts += K.patch(place, P, "glass", .018, "PANE", by(.5, .9, 2))


def heavy_rail(b, parts, x0, x1, inboard=.30, high=1.15):
    """The cargo rail: thick tubes on stout posts, to keep the cargo off the side."""
    n = max(2, int(round((x1 - x0) / 2.1)))
    xs = np.linspace(x0, x1, n + 1)
    P = E([(x, b.rim(x) - inboard, b.low) for x in xs])
    out = [tube("CARGO RAIL", "hull", P + [0, 0, h], r, by(12, 7, 5)) for h, r in ((high, .075), (.62, .055))]
    out += [part("CARGO RAIL POST", "hull", *H.arrays(H.side_prism([(p[0] - .10, p[2]), (p[0] + .10, p[2]), (p[0] + .055, p[2] + high), (p[0] - .055, p[2] + high)], p[1] - .05, p[1] + .05)), 25) for p in P]
    parts += F.both(out)


def _large(v):
    b = _large_form(v)
    with kit.at_level("close" if v.close else "near" if v.near else "light"):
        M = b.solid((80, 110 if v.close else 40 if v.near else 20))
    parts, moves, two = [], {}, F.both
    _V, _T, tree = tree_of(b, M)
    parts += S.hull_parts(M, b.low - .35, 9)                                                    # (her chine runs out into the round of the bow: it is an edge until it is nearly flat)
    X = lambda q: b.stern + q * b.length                                                        # noqa: E731
    s, z = b.step
    x = np.linspace(b.stern + .5, X(.9985), by(46, 27, 10))                                         # the fender strake at the working deck's height
    zs = z - .16
    P = E([(q, b.side(q, zs), zs) for q in x])
    parts += two(K.strip(P, .13, .26, 3.0, "hull", "hull"))
    for h in ((.55, .28) if b.length < 60 else (.55,)):                                             # two more at the bow, where she lies against things
        Q = E([(q, b.side(q, z * h), z * h) for q in np.linspace(X(.88), X(.995), by(12, 7, 4))])
        parts += two(K.strip(Q, .10, .12, 3.0, "hull", "hull"))
    for q in (*np.arange(.05, .37, 3.1 / b.length), *((.46, .50) if b.length < 60 else (.40, .43))):                              # tyres hung along her side
        q = X(q)
        parts += two(F.tyre((q, b.side(q, zs - .42) + .10, zs - .42), (0, 1, 0), .48, .28))
    w = b.rim(b.stern + .6)
    parts += two([box("CORNER RUBBER", "rubber", (.5, .30, 1.1), (b.stern - .10, w - .55, z - .60), .06), box("STERN RUBBER", "rubber", (.30, .9, .9), (b.stern - .10, w * .62, z - .52), .06)])
    T = b.swoop(.02)                                                                              # a bead along the sweep of the side
    parts += two([tube("SWEEP EDGE", "hull", [(a, b.side(a, min(h, b.top)) - .10, h) for a, h in T], .045, by(9, 6, 4))])
    band(b, parts, b.low + 1.40, s + 1.7, X(.83), tree)
    large_deck(b, v, parts, moves)
    paint_large(b, v, parts, tree)
    people(b, v, parts, ((s - 2.2, .2 * b.beam, 160, "POINTING", 1.80, 1), (s - 3.6, -.1 * b.beam, 30, "STANDING", 1.75, 2), (b.stern + 2.2, -.22 * b.beam, 80, "STANDING", 1.83, 0), (X(.86), .3, 0, "STANDING", 1.76, 3)))
    return finish(b, v, parts, moves, M)


def bulkhead(b, parts, moves):
    """The fore part's wall over the working deck: doors, lamps, an air grille, stairs up to the deck above."""
    s, z = b.step
    w = b.rim(s - .1) - .42
    h = b.top - z
    c = K.House([Ring(0, ((s, -.1), (s, .1), (s + .1, .1), (s + .1, -.1))), Ring(.1, ((s, -.1), (s, .1), (s + .1, .1), (s + .1, -.1)))], .01)
    f = K.face((s, w, z), (0, -1, 0), (0, 0, 1), 2 * w, h)
    for k, u in enumerate((w + .05, 2 * w - .75)):
        c.leaf(f, None, u, .22, .80, 1.80, f"door_deck_{k}", title="Door to the deck", window=(.56, .86))
    parts += c.bits
    moves.update(c.moves)
    if not light():
        parts += K.louvre(f, .30, .95, .85, 1.0) + K.wall_lamp(f, w + .05, h - .22) + K.wall_lamp(f, 2 * w - .75, h - .22) + K.extinguisher(f, w - .62, .5) + K.wall_box(f, w - 1.15, .8, .36, .5, .15, "red") + K.sign(f, w + .85, 1.5, .2, .24, "white", "red")
    y = w - 1.62
    parts += stairs_up((s - 1.55, y, z), h)


def stairs_up(foot, h):
    """A steep stair up a wall, with rails."""
    x, y, z = foot
    n = int(round(h / .24))
    L = 1.52
    out = [part("STAIR SIDE", "house", *H.arrays(H.side_prism([(x - .10, z), (x + .14, z), (x + L + .14, z + h), (x + L - .10, z + h)], y + s * .37 - .015, y + s * .37 + .015)), 25) for s in (1, -1)]
    out += [box("STAIR STEP", "grating", (.22, .70, .03), (x + L * (k + .6) / n, y, z + h * (k + .6) / n), .004) for k in range(n)]
    for s in (1, -1):
        out += [tube("STAIR RAIL", "railing", F._soft([(x + .05, y + s * .40, z + .10), (x + .05, y + s * .40, z + .98), (x + L, y + s * .40, z + h + 1.0), (x + L + .35, y + s * .40, z + h + 1.0), (x + L + .35, y + s * .40, z + h)], .12), .021, by(9, 6, 4))]
    return out


def large_deck(b, v, parts, moves):
    two, z = F.both, b.low
    X = lambda q: b.stern + q * b.length                                                        # noqa: E731
    s = b.step[0]
    # the working deck: planks, the cargo rail, bollards, hatches
    a, e, w = b.stern + 1.2, s - 2.0, b.rim(b.stern + 1.4) - .62
    n = max(2, int(round(2 * w / (.24 if K.close() else .6))))
    if not light():
        ys = np.linspace(-w, w, n + 1)
        parts += [box("DECK PLANK", "crate_tan", (e - a, y1 - y0 - .012, .035), ((a + e) / 2, (y0 + y1) / 2, z + .018), 0) for y0, y1 in zip(ys[:-1], ys[1:])]
    else:
        parts.append(box("DECK PLANK", "crate_tan", (e - a, 2 * w, .035), ((a + e) / 2, 0, z + .018), 0))
    heavy_rail(b, parts, b.stern + 1.0, s - 1.35)
    parts += K.rail([(b.stern + .22, -w * .96, z), (b.stern + .22, w * .96, z)], 1.05)
    for q in (.035, .16, b.step[0] / b.length + .5 - .045):
        x = X(q)
        parts += two(K.bitts((x, b.rim(x) - .32 + (0 if q > .1 else -.35), z), 0, 1.0))
    parts += two(K.fairlead((X(.10), b.rim(X(.10)) - .09, z)))
    bulkhead(b, parts, moves)
    # the fore part's deck: a rail all along its edge, the bow
    f0 = s + .25
    top = lambda q: b.deck(q)                                                                   # noqa: E731
    line = [(q, b.rim(q) - .16, top(q)) for q in np.linspace(f0 + 1.2, X(.955), 9)]
    parts += two(K.rail(line, 1.05, step=1.5))
    parts += two(K.rail([(f0 + 1.2, b.rim(f0 + 1.2) - .16, top(f0 + 1.2)), (f0, b.rim(f0) - .62, top(f0))], 1.05))
    parts += K.rail([(f0, b.rim(f0) - .62, b.top), (f0, -(b.rim(f0) - .62), b.top)], 1.05) if v.stair == "none" else _aft_rail(b, f0)
    parts.append(box("BOW PLATE", "black", (.6, .5, .08), (b.bow - .42, 0, top(b.bow - .5) + .03), .02))
    x = X(.905)
    parts += two(K.bitts((x, b.rim(x) - .55, top(x)), -20, 1.0))
    if not light():
        parts += F.winch((X(.925), 0, top(X(.92))), 90, .85) + K.manhole((X(.84), -.55, top(X(.84)) + .01), .30, "deck") + K.coil((X(.875), .5, top(X(.87)) + .02), .30, 5)
        parts += F.anchor((X(.955), .0, top(X(.95)) + .04), 0, 1.0)
        for q in (.20, .60):                                                                      # anodes and a fin low on her
            parts += two([box("ANODE", "anode", (.45, .05, .14), (X(q), b.side(X(q), -.35 * b.draught) + .01, -.35 * b.draught), .01)])
        parts += two(K.raft((s + 1.4, b.rim(s + 1.4) - .62, b.top), 0))
        # a frame with fire monitor and lamp at the stern
        for y in (1, -1):
            parts += [tube("STERN FRAME", "hull", F._soft([(b.stern + .55, y * (w * .92), z), (b.stern + .55, y * (w * .92), z + 1.5), (b.stern + .55, y * (w * .60), z + 1.75), (b.stern + .55, y * w * .60, z)], .15), .05, by(10, 7, 4))]


def _aft_rail(b, f0):
    w = b.rim(f0) - .62
    y = b.rim(b.step[0] - .1) - .42 - 1.62
    return K.rail([(f0, w, b.top), (f0, y + .52, b.top)], 1.05) + K.rail([(f0, y - .52, b.top), (f0, -w, b.top)], 1.05)


def paint_large(b, v, parts, tree):
    if light():
        return
    for s in (1, -1):
        parts += K.letters(v.name, .46, F.on_side(tree, b.stern + .885 * b.length, b.top - .42, s), "mark", "NAME", bold=.22, off=.012, cell=.12)
        for q in (.04, .5, .955):
            parts += F.draught_marks(tree, b.stern + q * b.length, -.85 * b.draught * (.25 if q < .1 else 1), .6, s)
    zs = b.low - .42
    parts += K.letters(v.name, .30, F.on_stern(tree, 0, zs), "mark", "NAME", bold=.22, off=.012, cell=.12) + K.letters(v.port, .18, F.on_stern(tree, 0, zs - .42), "mark", "NAME")


def _large_far(v):
    b = _large_form(v)
    z = b.low + 1.35
    out = []
    for p, q in ((b.stern + .3, b.step[0]), (b.step[0], b.stern + .8 * b.length)):
        out += F.both([box("STRAKE", "hull", (q - p, .14, .28), ((p + q) / 2, b.side((p + q) / 2, b.low - .1), b.low - .16), 0)])
    x0, x1 = b.step[0] + 2.6, b.stern + .80 * b.length
    d = E([x1 - x0, b.side(x1, z) - b.side(x0, z), 0])
    out += F.both([box("GLASS BAND", "frame", (float(np.linalg.norm(d)), .04, .34), (0, 0, 0), 0).moved(turn_(d), E([x0, b.side(x0, z), z]) + d / 2)])
    return out


# --------------------------------------------------------------------------------------------- the patrol vessel's hull
def _patrol_form(v):
    return Fast(PATROL, v.length, v.beam, v.depth, v.draught)


def _patrol(v):
    b = _patrol_form(v)
    with kit.at_level("close" if v.close else "near" if v.near else "light"):
        M = b.solid((80, 110 if v.close else 40 if v.near else 20))
    parts, moves, two = [], {}, F.both
    _V, _T, tree = tree_of(b, M)
    X = lambda q: b.stern + q * b.length                                                        # noqa: E731
    parts += S.hull_parts(M, b.deck(b.stern + .5) - .1, 24)
    parts += two(K.strip(port_side(b, -.16, f1=.64, wrap=.40), .16, .24))
    slanted(b, parts, .10, .47, 5)
    k = len(b.lines) - 3
    x = b.stern + b.length * np.linspace(.01, .93, by(36, 20, 8))
    C = E([(q, float(b.at(q)[0][k]), float(b.at(q)[1][k])) for q in x])
    parts += two([F.outward(kit.bar("SPRAY RAIL", "hull", C, [(-.02, -.02), (.09, -.015), (.09, .0), (-.02, .06)], outward_of(C), angle=30))])
    windows(b, parts, .62 * b.deck(X(.6)), X(.42), X(.70), tree, .42, .30, 2.4)
    patrol_deck(b, v, parts, moves)
    paint_patrol(b, v, parts, tree)
    if v.stripe == "yes" and not light():
        stripes(b, parts, tree, .665, 1.5)
    people(b, v, parts, ((b.stern + 2.2, .9, 150, "STANDING", 1.78, 1), (X(.84), .4, 15, "STANDING", 1.82, 2), (b.stern + 3.4, -1.4, 60, "POINTING", 1.72, 0)))
    return finish(b, v, parts, moves, M)


def patrol_deck(b, v, parts, moves):
    two = F.both
    X = lambda q: b.stern + q * b.length                                                        # noqa: E731
    on = lambda x, d=0.0: (x, b.rim(x) - d, b.deck(x))                                           # noqa: E731
    z, x0 = b.deck(b.stern + .5), b.stern
    y0 = b.rim(x0 + .6) - .14
    gap = X(.40)
    parts += two(K.rail([on(x, .14) for x in np.linspace(gap, x0 + 1.2, 6)] + [(x0 + .40, y0, z), (x0 + .18, y0 - .25, z), (x0 + .18, 1.5, z)], 1.05, step=1.4))
    parts += two(K.rail([on(x, .14) for x in np.linspace(gap + .9, X(.955), 14)], 1.05, step=1.5))
    parts.append(box("BOW PLATE", "black", (.5, .28, .07), (b.bow - .42, 0, b.deck(b.bow - .3) + .03), .02))
    w, zp = b.beam * .52, .34 * z                                                                 # the low platform at her stern
    parts += K.grating([(x0 - 1.0, -w / 2), (x0 - .02, -w / 2), (x0 - .02, w / 2), (x0 - 1.0, w / 2)], zp, .05)
    parts += brackets(x0, zp, .95, (w * .42, 0, -w * .42))
    parts += [tube("PLATFORM FRAME", "railing", F._soft([(x0 - .01, -w / 2, zp + .01), (x0 - 1.02, -w / 2, zp + .01), (x0 - 1.02, w / 2, zp + .01), (x0 - .01, w / 2, zp + .01)], .16), .032, by(9, 6, 4))]
    for q in (.035, .30, .72, .915):
        x = X(q)
        parts += two(K.bitts((x, b.rim(x) - .50, b.deck(x)), math.degrees(math.atan2(b.rim(x + .4) - b.rim(x - .4), .8)), .85))
    parts += two(K.fairlead((X(.07), b.rim(X(.07)) - .08, b.deck(X(.07)))) + K.fairlead((X(.88), b.rim(X(.88)) - .08, b.deck(X(.88))), -22))
    if light():
        return
    f = b.deck(X(.87))
    parts += F.winch((X(.865), 0, f), 90, .75) + F.anchor((X(.945), 0, b.deck(X(.94)) + .04), 0, .9) + K.manhole((X(.825), .5, b.deck(X(.825)) + .03), .3, "deck") + K.hatch((X(.785), 0, b.deck(X(.785)) + .02), 1.0, .9, .18)
    parts += K.manhole((x0 + .9, 0, z + .05), .3, "deck") + K.coil((X(.05), -b.rim(X(.05)) + 1.0, z + .01), .28, 5, .028)
    parts += two(F.vent((X(.21), b.rim(X(.21)) - .45, z), .55, .06, 90, "hull")) + K.buoy((x0 + .16, 1.9, z + .6), (-1, 0, 0)) + K.buoy((x0 + .16, -1.9, z + .6), (-1, 0, 0))


def paint_patrol(b, v, parts, tree):
    if light():
        return
    for s in (1, -1):
        parts += K.letters(v.name, .48, F.on_side(tree, b.stern + .80 * b.length, .60 * b.deck(b.stern + .8 * b.length), s), "mark", "NAME", bold=.22, off=.012, cell=.12)
        for q in (.04, .5, .86):
            parts += F.draught_marks(tree, b.stern + q * b.length, -.85 * b.draught * (.3 if q < .1 else 1), .5, s)
    zs = b.deck(b.stern) - .42
    parts += K.letters(v.name, .24, F.on_stern(tree, 0, zs), "mark", "NAME", bold=.22, off=.012, cell=.12) + K.letters(v.port, .15, F.on_stern(tree, 0, zs - .34), "mark", "NAME")


def _patrol_far(v):
    b = _patrol_form(v)
    P = E([(q, b.side(q, b.deck(q) - .1), b.deck(q) - .16) for q in b.stern + b.length * np.linspace(0, .64, 3)])
    return F.both([box("FENDER", "rubber", (float(np.linalg.norm(q - p)), .16, .24), (0, 0, 0), 0).moved(turn_(q - p), (p + q) / 2) for p, q in zip(P[:-1], P[1:])])


# --------------------------------------------------------------------------------------------- the houses: a long tier, the wheelhouse on it
class Tier:
    """The long lower house: ``h`` high, its front rounded and leaning back; the wheelhouse stands ``dx`` from its middle."""
    def __init__(self, v):
        self.l, self.w, self.h = v.long, v.wide / 2, v.high
        self.aft, self.tip = -self.l / 2, self.l / 2
        self.up = v.bridge_long
        self.dx = self.aft + v.stand / 100 * self.l
        e = min(5.0, .30 * self.l)
        self.outline = [*W.nose(self.tip, e, self.w, by(33, 14, 5)), (self.aft, self.w)]
        self.e = e


def bridge_v(v, style):
    """The wheelhouse's own values, for ``boat_fast_house._one``."""
    s = W.STYLES[style]
    wide = min(v.wide * (.86 if v.high > .1 else 1.0), v.bridge_wide)
    return SimpleNamespace(style=style, long=v.bridge_long, wide=wide, name=v.name, mast=v.mast, roof=v.roof, word="none", seats="none", helm=v.helm), s


def _two(v, style):
    t = Tier(v)
    n, s = bridge_v(v, style)
    top = W._one(n)
    parts, moves = [], {}
    if v.high > .1:
        tier(v, t, parts, moves, top)
    up = shifted(top, (t.dx if v.high > .1 else 0.0, 0, v.high if v.high > .1 else 0.0))
    return Model([*K.dressed(K.seen(parts)), *up.parts], (), up.lamps, {**moves, **up.moves}, up.logo)


def tier(v, t, parts, moves, top):
    h, w = t.h, t.w
    lean = .72 * h
    lo = tuple(K.mirrored(t.outline))
    hi = tuple(K.mirrored([(x - (lean if x > t.aft + .1 else 0) * min(1, max(0, (x - t.tip + t.e) / t.e + .15)) + (.0 if x > t.aft + .1 else .35), y - .10) for x, y in t.outline]))
    c = K.House([Ring(-.12, lo), Ring(h, hi)], .05, .05)
    c.drop = .14
    c._solid = lambda off=0.0, drop=0.0: W.loft(K.ring_out(lo, -off), K.ring_out(hi, -off), -.12 + drop, h - drop)
    n = len(t.outline)
    side = {1: c.wall(0, n - 2), -1: c.wall(0, n)}                                                  # the long straight walls
    for sg, wl in side.items():
        i = n - 2 if sg > 0 else n
        u = lambda a, wl=wl, sg=sg: a if sg > 0 else wl.w - a                                    # noqa: E731  (metres from the wall's forward end)
        doors = (.30, *((.93,) if wl.w > 9 else ()))
        for k, q in enumerate(doors):
            c.leaf(0, i, u(q * wl.w), .20, .74, 1.78, f"door_tier_{'ps'[sg < 0]}{k}", left=sg < 0, title="Door to the side deck")
        m = int(wl.w / 1.75)
        for k in range(m):
            a = (k + .5) * wl.w / m
            busy = ((.47, 1.55), (.36, .60), (.62, .75), (.74, .95)) if v.style == "cutter" else ()             # the word, the box, the buoy, the louvre
            if min(abs(a - q * wl.w) for q in doors) > .85 and not light() and all(abs(a - q * wl.w) > d for q, d in busy):
                c.bits += W.port_light(wl, u(a) - .36, h * .60, .72, .36)
        if not light():
            c.bits += K.grab(wl, .4, wl.w - .4, 1.05) + [q for a in (.12, .52, .80) for q in K.wall_lamp(wl, u(a * wl.w), h - .30, .09)]
            c.bits += K.wall_box(wl, u(.36 * wl.w), .75, .34, .48, .16, "red", None) + K.buoy(tuple(wl.space(E([[u(.62 * wl.w), 1.25]]), .02)[0]), tuple(wl.n), .30)
            if v.style == "cutter":
                c.bits += K.louvre(wl, u(.74 * wl.w) - .45, .9, .9, 1.0)
                if v.word == "patrol":
                    c.bits += K.letters("PATROL", min(.62, .034 * wl.w), lambda a, b_, q=wl, m=u(.47 * wl.w): (q.space(E([m + a, h * .52 + b_]), .002), q.n), "black", "LETTERS", bold=.22)
            else:                                                                                  # (the patrol vessel's name stands on her bow: here it would lie behind the rail)
                c.bits += K.letters(v.name, .34, lambda a, b_, q=wl, m=u(.17 * wl.w): (q.space(E([m + a, h * .28 + b_]), .002), q.n), "black", "LETTERS")
    aft = c.wall(0, n - 1)
    f = K.face((t.aft - .02, .55, 0), (0, -1, 0), (0, 0, 1), 1.1, h - .05)                             # the way out aft, in an upright casing
    c.leaf(f, None, .55, .15, .76, 1.80, "door_tier_aft", title="Door aft")
    W.cased(c, (t.aft - .02, t.aft + .30), (-.55, .55), (-.10, h - .01))
    if not light():
        c.bits += K.wall_lamp(f, .55, h - .28, .09) + K.louvre(aft, aft.w * .16, .9, .8, .9) + K.louvre(aft, aft.w * .84 - .8, .9, .8, .9) + K.hose_reel(aft, aft.w * .5 + 1.0, .8, .26)
    parts += [part(q.name, q.mat, *weld(q.V, q.T, 1e-5), 42) if q.name == "HOUSE" else q for q in c.parts()]          # (its round front in one)
    moves.update(c.moves)
    # its roof: a deck with a rail round it, open at the wheelhouse
    parts.append(part("TIER DECK", "deck", *H.arrays(H.prism(K.ring_out(hi, -.12), h + .002, h + .012)), 30))
    e = K.ring_out(hi, -.10)
    k = len(t.outline)
    P = [(x, y, h) for x, y in e[:k]]                                                             # from the aft corner along port round the nose to starboard's
    P = sorted(P, key=lambda q: q[0])
    P = [q for n_, q in enumerate(P) if n_ == 0 or math.dist(q, P[n_ - 1]) > .02]
    parts += K.rail([*P, *[(a, -b_, z_) for a, b_, z_ in P[::-1] if b_ > .15]], 1.02, step=1.5) + K.rail([(e[k - 1][0], e[k - 1][1], h), (e[k][0], e[k][1], h)], 1.02)
    if not light():
        parts += F.both(K.raft((t.aft + 1.3, w - .75, h), 0))
        x = t.dx + t.up / 2
        if t.tip - lean - x > 3.2:
            parts += K.hatch(((x + t.tip - lean) / 2, 0, h + .01), 1.0, 1.0, .16, 0, "house")


def _two_far(v, style):
    t = Tier(v)
    n, _s = bridge_v(v, style)
    d = E([t.dx, 0, v.high]) if v.high > .1 else E([0, 0, 0.])
    out = [p.moved(np.eye(3), d) for p in W._far(n)]
    if v.high > .1:
        out.append(box("HOUSE", "house", (t.l - t.e * .5, 2 * t.w, t.h), (-t.e * .25, 0, t.h / 2), 0))
    return out


def _two_rooms(v, style):
    t = Tier(v)
    n, _s = bridge_v(v, style)
    B = W._rooms(n)
    if v.high <= .1:
        return B
    c = t.tip - t.e
    return ((t.aft - .30, c, -t.w - .2, t.w + .2, 0.0, t.h + .1), (c, t.tip - t.e * .45, -t.w, t.w, 0.0, t.h + .1), (t.tip - t.e * .45, t.tip - t.e * .19, -.92 * t.w, .92 * t.w, 0.0, t.h), (t.tip - t.e * .19, t.tip + .05, -.79 * t.w, .79 * t.w, 0.0, t.h),
            (t.aft, t.tip, -t.w, t.w, t.h, t.h + 1.1), *((a + t.dx, b + t.dx, y0, y1, z0 + t.h, z1 + t.h) for a, b, y0, y1, z0, z1 in B))


def two(style, i, label, ships, auto, tonnes, roof):
    s = W.STYLES[style]
    base = lambda v: v.high if v.high > .1 else 0.0                                             # noqa: E731
    long = lambda v: v.long if v.high > .1 else v.bridge_long                                   # noqa: E731
    first = lambda opts, k: tuple(sorted(opts, key=lambda o: o[0] != k))                        # noqa: E731
    return House(i, label, lambda v: _two(v, style), ships=ships, weight=0, share=0, places=("middle",), asks=("name", "beam", "length"), size=lambda v: (long(v), v.wide, base(v) + s.head + .30),
                 rooms=lambda v: _two_rooms(v, style), roof=lambda v: (-1.0, 1.0, v.bridge_wide * .3, base(v) + s.head + .22), eye=lambda v: ((Tier(v).dx if v.high > .1 else 0) + v.bridge_long / 2, base(v) + (s.sill + s.head) / 2),
                 mass=lambda v: tonnes * (long(v) * v.wide * max(.3, v.high / 2.6) + v.bridge_long * v.bridge_wide) / 10, high=lambda v: base(v) * .6 + 1.2, distant=lambda v: _two_far(v, style), limits=(100000, 40000, 3900),
                 fields=(_pick("style", "Character", ((style, label),), "House"), Number("long", "Length of the lower house", 5.0, 48.0, .1, "m", True, "House"), Number("wide", "Breadth", 3.0, 10.0, .05, "m", True, "House"), Number("high", "Height of the lower house", 0, 3.0, .05, "m", True, "House"),
                         Number("stand", "Wheelhouse stands at", 10, 90, 1, "%", True, "House"), Number("bridge_long", "Length of the wheelhouse", 4.0, 12.0, .05, "m", True, "House"), Number("bridge_wide", "Breadth of the wheelhouse", 2.6, 8.0, .05, "m", True, "House"),
                         _pick("mast", "Mast", (("tall", "Tall"), ("short", "Short", .5)), "House"), _pick("roof", "On its roof", first((("cowls", "Low cowls over the air inlets"), ("domes", "Domes and air conditioner", .6), ("all", "Both", .4), ("bare", "Nothing", .3)), roof), "House"),
                         _pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .5)), "House"), *((_pick("word", "Word on the side", (("patrol", "PATROL"), ("none", "Nothing", .5)), "House"),) if style == "cutter" else ())),
                 auto=auto)


W.STYLES["cutter"] = W.Style(.17, .52, .0, 1.05, 2.45, .56, -.12, nose=.62, corner=1.0, pitch=1.35)
W.STYLES["bridge"] = W.Style(.185, .68, .17, 1.05, 2.62, 1.10, -.34, nose=.56, corner=1.25, pitch=1.6, trunk_high=(1.0, .62))

LARGE_AUTO = {"long": lambda f: .46 * f["length"], "wide": lambda f: .62 * f["beam"] if f["length"] < 60 else .68 * f["beam"], "high": lambda f: 0.0 if f["length"] < 60 else 2.55, "stand": lambda f: 58.0,
              "bridge_long": lambda f: min(.220 * f["length"], 10.2) if f["length"] < 60 else 9.0, "bridge_wide": lambda f: min(.64 * f["beam"], 6.2)}
CUTTER_AUTO = {"long": lambda f: .49 * f["length"], "wide": lambda f: .70 * f["beam"], "high": lambda f: 2.70, "stand": lambda f: 37.0, "bridge_long": lambda f: .17 * f["length"], "bridge_wide": lambda f: .56 * f["beam"]}

MODULES = (
    Hull("fast_large", "Large fast hull, fore part high, long working deck", _large, form=_large_form, ships=(34, 74), weight=0, asks=ASKS, size=lambda v: (v.length, v.beam, v.depth),
         extent=lambda v: (-v.length / 2 - .3, v.length / 2 + .1, v.beam / 2 + .45, v.depth - v.draught + 2.5 + .012 * v.length + 1.1, v.draught), distant=_large_far, limits=(90000, 38000, 4200),
         fields=(Number("aft", "Working deck's share of her length", 20, 60, .5, "%", True, "Hull"), _pick("stair", "Stairs to the upper deck", (("yes", "Yes"), ("none", "None", 0))), PEOPLE), auto={"aft": lambda f: round(100 * share_aft(f["length"]), 1)}),
    Hull("fast_leaning_bow", "Fast hull with a leaning bow", _patrol, form=_patrol_form, ships=(29, 46), weight=0, asks=ASKS, size=lambda v: (v.length, v.beam, v.depth),
         extent=lambda v: (-v.length / 2 - 1.1, v.length / 2 + .1, v.beam / 2 + .2, 2.2 * (v.depth - v.draught) + 1.1, v.draught), distant=_patrol_far, limits=(90000, 38000, 3800), fields=(_pick("stripe", "Slanting stripes on her side", (("no", "No"), ("yes", "Yes", .15))), PEOPLE)),
    two("cutter", "fast_cutter_house", "Long low house, the wheelhouse on it", (29, 46), CUTTER_AUTO, 1.5, "domes"),
    two("bridge", "fast_bridge_house", "Wheelhouse of glass on top", (34, 74), LARGE_AUTO, 1.4, "domes"),
)
