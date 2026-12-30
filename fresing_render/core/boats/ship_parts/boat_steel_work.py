"""The steel work boat of 16.8 m (task 0892b): a strong tug-like hull with a bulwark all round, rubber round her and down her stem, the wheelhouse ahead of
the middle, a towing hook, winches and hatches on the working deck aft; two propellers in rings. Her hull with what is fixed to it, her house, her drive;
made of ``boat_kit``'s pieces. ``tasks/0892/BOAT-WAY.md`` says how a boat is made and measured. Her crane: ``boat_work_gear.py``.

Sizes are written as on a drawing: ``f`` = metres from the after edge of her stern fender, y to port, z over the water, for a boat of 16.76 x 5.94 m.
``Steel`` lays them out for another length and beam: the working deck grows, the house and the bow keep their size.
"""
import math
from dataclasses import replace

import numpy as np

from .. import boat_kit as K, fit as F, hull as H, shared as S
from ..boat_kit import box, by, close, cyl, light
from ..cabin import Ring
from ..model import Model, Move
from ..ship_form import Area, Form, Water
from ..ship_forms import weigh
from ..ship_frame import Drive, Field, House, Hull, Option, form, shifted
from ...vehicles import kit
from ...vehicles.kit import Part, part, revolve, rounded, tube
from .boat_crew_foredeck import Upright

E = np.array
LENGTH, BEAM = 16.76, 5.94
DECK, BOTTOM = .58, 1.96                                   # the working deck over the water, her keel under it
HOUSE = (8.06, 13.25, 1.60)                                # the house: its after end, its front, half its breadth at the foot
FLOOR = 1.56                                               # the wheelhouse's floor

# the hull's long lines, one half of a section all the way round: (f, y, z); her stern is cut from them afterwards
LINES = (
    ((0, 0, .58), (8, 0, .58), (10, 0, .70), (12, 0, .94), (14, 0, 1.20), (16.25, 0, 1.47)),
    ((0, 2.50, .58), (1.2, 2.56, .58), (2.4, 2.62, .58), (4, 2.68, .58), (6, 2.73, .58), (8, 2.765, .585), (9.5, 2.77, .665), (11, 2.72, .82), (12, 2.62, .94), (13, 2.43, 1.075), (14, 2.14, 1.20), (14.5, 1.92, 1.265), (15, 1.63, 1.33), (15.5, 1.25, 1.39), (15.9, .82, 1.435), (16.15, .40, 1.46), (16.25, 0, 1.47)),
    ((0, 2.50, .28), (1.2, 2.56, .27), (2.4, 2.62, .27), (4, 2.68, .265), (6, 2.73, .265), (8, 2.76, .28), (9.5, 2.765, .37), (11, 2.70, .50), (12, 2.59, .60), (13, 2.39, .69), (14, 2.08, .79), (14.5, 1.84, .84), (15, 1.53, .88), (15.5, 1.12, .92), (15.9, .66, .955), (16.2, 0, .98)),
    ((0, 2.46, 0), (1.2, 2.52, 0), (2.4, 2.58, 0), (4, 2.65, 0), (6, 2.70, 0), (8, 2.725, 0), (9.5, 2.72, 0), (11, 2.62, 0), (12, 2.46, 0), (13, 2.18, 0), (14, 1.76, 0), (14.5, 1.44, 0), (15, 1.02, 0), (15.35, .56, 0), (15.6, 0, 0)),
    ((0, 2.28, -.24), (.5, 2.31, -.28), (2.2, 2.41, -.62), (3, 2.45, -.76), (5, 2.51, -1.10), (7, 2.53, -1.33), (9, 2.51, -1.35), (11.4, 2.27, -1.17), (12.4, 1.96, -1.05), (13.5, 1.42, -.84), (14.4, .82, -.66), (15.0, .36, -.46), (15.35, 0, -.32)),
    ((0, 1.30, -.34), (2.2, 1.34, -.69), (3, 1.34, -.86), (5, 1.34, -1.43), (7, 1.34, -1.64), (9, 1.33, -1.65), (11.4, 1.20, -1.55), (12.4, 1.05, -1.46), (13.5, .76, -1.32), (14.4, .43, -1.08), (15.0, .17, -.72), (15.35, 0, -.32)),
    ((0, 0, -.43), (.42, 0, -.50), (1.6, 0, -.65), (2.8, 0, -.92), (3.7, 0, -1.22), (4.9, 0, -1.70), (5.5, 0, -1.83), (6.5, 0, -1.94), (7.5, 0, -1.96), (13.4, 0, -1.955), (14.0, 0, -1.88), (14.35, 0, -1.72), (14.65, 0, -1.48), (15.0, 0, -1.0), (15.35, 0, -.32)),
)
STERN = ((.20, 0), (.21, 1.0), (.23, 1.37), (.30, 1.87), (.42, 2.17), (.62, 2.37), (.85, 2.48), (1.2, 2.555), (1.7, 3.2), (30, 3.2))        # her stern from above, at z .40
# the bulwark from the stern's middle to the bow: its foot and its upper edge from above
FOOT = ((.36, 0), (.36, .90), (.38, 1.45), (.46, 1.85), (.62, 2.12), (.90, 2.32), (1.26, 2.40), (2.4, 2.45), (4, 2.52), (6, 2.565), (8, 2.595), (9.5, 2.61), (11, 2.55), (12, 2.46), (13, 2.28), (14, 2.00), (14.5, 1.78), (15, 1.49), (15.5, 1.08), (15.85, .67), (16.05, .20))
EDGE = ((.72, 0), (.75, .87), (.82, 1.38), (.93, 1.80), (1.08, 2.02), (1.30, 2.14), (1.60, 2.23), (2.6, 2.28), (4.1, 2.345), (6, 2.41), (8, 2.47), (9.5, 2.47), (10.95, 2.38), (11.9, 2.26), (12.85, 2.11), (13.75, 1.87), (14.25, 1.66), (14.7, 1.38), (15.15, 1.02), (15.48, .63), (15.68, .20))
TOP = ((0, 1.42), (7.85, 1.42), (8.05, 1.430), (8.25, 1.460), (8.45, 1.508), (8.65, 1.565), (8.85, 1.618), (9.05, 1.660), (9.25, 1.691), (15.7, 2.47), (17, 2.62))                                                             # how high it goes: (f, z)
SLOTS = ((2.47, 6.47, .15), (7.42, 9.35, .15), (9.85, 11.8, .16))                                                                                # the long freeing ports: from, to, height
NOTCH = (1.42, 2.42, .92)                                                                                                                        # where the after mooring lines go out


class Steel:
    """Her numbers on another length and beam. ``own`` = the module's choices (``get``)."""
    def __init__(self, L=LENGTH, B=BEAM, own=None):
        self.L, self.B = float(L), float(B)
        self.more, self.wide = self.L - LENGTH, (self.B - BEAM) / 2
        self.get = (own or {}).get
        self.lines = [[self.p(*q) for q in line] for line in LINES]

    def X(self, f):
        f = np.asarray(f, float)
        g = np.where(f <= 3.2, f, np.where(f >= 7.2, f + self.more, 3.2 + (f - 3.2) * (4 + self.more) / 4)) - self.L / 2
        return g if g.ndim else float(g)

    def Y(self, y):
        y = np.asarray(y, float)
        g = y + np.sign(y) * self.wide * np.clip(np.abs(y) / 1.6, 0, 1)
        return g if g.ndim else float(g)

    def p(self, f, y, z):
        return (self.X(f), self.Y(y), z)

    def on(self, k, f):
        """(y, z) of the hull's long line ``k`` at a place."""
        P = E(LINES[k], float)
        return self.Y(float(H.curve(P[:, 0], P[:, 1], [f])[0])), float(H.curve(P[:, 0], P[:, 2], [f])[0])

    def side(self, f, z):
        q = E([self.on(k, f) for k in (4, 3, 2, 1)])
        return float(np.interp(z, q[:, 1], q[:, 0]))

    def deck(self, f):
        return self.on(1, f)[1]

    def top(self, f):
        P = E(TOP)
        return np.interp(f, P[:, 0], P[:, 1])

    def foot(self, f):
        """Half the breadth inside the bulwark's foot."""
        P = E(FOOT[6:])
        return self.Y(float(np.interp(f, P[:, 0], P[:, 1])))

    def ply(self, f, z, d=0.0):
        """A point of the bulwark's outside to port at a height, ``d`` metres out (only where it runs along her side)."""
        P, Q = E(FOOT[6:]), E(EDGE[6:])
        k = (z - self.deck(f)) / (self.top(f) - self.deck(f))
        return E([self.X(f), self.Y(float(np.interp(f, P[:, 0], P[:, 1]) * (1 - k) + np.interp(f, Q[:, 0], Q[:, 1]) * k) + d), z])

    def wall(self, n):
        """The bulwark from the bow to port, round the stern, to the bow again: its foot and its edge, (n, 3) each."""
        P, Q = E(FOOT, float), E(EDGE, float)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        t = np.unique(np.r_[np.linspace(0, s[-1], n), np.linspace(s[1], s[7], max(4, n // 3))])
        out = []
        for A, low in ((P, True), (Q, False)):
            f, y = H.curve(s, A[:, 0], t), H.curve(s, A[:, 1], t)
            if low:
                z = E([self.deck(q) for q in f]) - .012
            else:
                z = np.where(f < 5, 1.42 - .095 * np.clip((1.25 - y) / .75, 0, 1), self.top(f))
            half = np.column_stack([self.X(f), self.Y(y), z])
            out.append(np.concatenate([half[::-1], half[1:] * [1, -1, 1]]))
        return out


def body(b):
    M = K.shell(b.lines, None, 1.25)
    P = E([(b.X(f), b.Y(y)) for f, y in STERN] + [(b.X(f), -b.Y(y)) for f, y in STERN[::-1]])
    cut = H.prism(P, -4, 4).transform(E([[1, 0, -.23, .23 * .40], [0, 1, 0, 0], [0, 0, 1, 0]], float))
    return M ^ cut


def slot(b, a, c, h, n):
    """A freeing port's outline (f, z), its foot along the deck."""
    f = np.linspace(a, c, n)
    low = [(b.X(q), b.deck(q) + .015) for q in f]
    high = [(b.X(q), b.deck(q) + h + (.10 if a < 3 and 3.05 < q < 3.75 else 0)) for q in f[::-1]]
    return low, high


def bulwark(b, parts):
    A, C = b.wall(by(72, 40, 14))
    t = np.gradient(A, axis=0)
    N = np.stack([-t[:, 1], t[:, 0], 0 * t[:, 0]], 1)                                                # bow port -> stern -> bow starboard: inwards is to the left
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    k, n = .012, len(A)
    V = np.concatenate([A, C, C + N * k, A + N * k])
    i, T = np.arange(n - 1), []
    for a in range(4):
        c = (a + 1) % 4
        T += [np.stack([a * n + i, a * n + i + 1, c * n + i + 1], 1), np.stack([a * n + i, c * n + i + 1, c * n + i], 1)]
    T += [E([(0, n, 2 * n), (0, 2 * n, 3 * n)]), E([(n - 1, 3 * n - 1, 2 * n - 1), (n - 1, 4 * n - 1, 3 * n - 1)])]
    M = H.solid(V, np.concatenate(T))
    if M.volume() < 0:
        M = H.solid(V, np.concatenate(T)[:, ::-1])
    if not light():
        f0, f1, z0 = NOTCH
        M = M - H.side_prism(rounded([(b.X(f0), z0), (b.X(f1), z0), (b.X(f1), 2.2), (b.X(f0), 2.2)], .16, by(6, 4, 2)), -9, 9)
        for a, c, h in SLOTS:
            low, high = slot(b, a, c, h, by(34, 18, 4))
            M = M - H.side_prism(low + high, -9, 9)
        M = M - (H.prism([(b.X(.2), -.50), (b.X(.75), -.50), (b.X(.75), .50), (b.X(.2), .50)], .67, .81) + kit.m3.Manifold.cylinder(1, .165, .165, by(28, 16, 8)).rotate([0, 90, 0]).translate([b.X(.1), 0, 1.06]))

    def sort(c, m):
        mid = np.column_stack([np.clip(c[:, 0], b.X(3), b.X(12)), 0 * c[:, 1]])
        return np.where(((mid - c[:, :2]) * m[:, :2]).sum(1) > 0, "ochre", "hull").astype(object)
    parts += H.faces(M, "BULWARK", sort, 25)
    # its edge: a round bar, down into the notches and up again
    line, cap = C + N * .006 + [0, 0, .012], []
    f0, f1 = b.X(NOTCH[0]), b.X(NOTCH[1])
    r, m = .030, by(12, 7, 4)
    if light():
        parts.append(tube("BULWARK CAP", "black", line, r, m))
    else:
        s = np.arange(n)
        mid = s[np.argmin(line[:, 0] + 99 * (np.abs(line[:, 1]) > .5))]
        p, q = line[:mid + 1], line[mid:]
        for P in (p[p[:, 0] > f1], np.concatenate([p[p[:, 0] < f0], q[1:][q[1:, 0] < f0]]), q[q[:, 0] > f1]):
            cap.append(P)
        for s_ in (1, -1):
            z0 = NOTCH[2]
            U = [b.ply(NOTCH[0], 1.43, -.006), b.ply(NOTCH[0], z0, -.006), b.ply(NOTCH[1], z0, -.006), b.ply(NOTCH[1], 1.43, -.006)]
            cap.append(F._soft([u * [1, s_, 1] for u in U], .16))
        parts += [tube("BULWARK CAP", "black", P, r, m) for P in cap]
        parts.append(tube("FAIRLEAD", "black", [(b.X(.590) + .48 * .19 * math.sin(a), .19 * math.cos(a), 1.06 + .19 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, by(24, 14, 8), endpoint=False)], .034, by(9, 6, 4), closed=True))
        for a, c, h in SLOTS:                                                                         # a flat bar over each freeing port
            low, high = slot(b, a, c, h, by(20, 10, 4))
            P = [b.ply(_f(b, x), z, .003) for x, z in high]
            parts += F.both([tube("PORT EDGE", "hull", P, .012, by(6, 5, 3))])
    # what holds it up
    for f in np.arange(2.75, 14.6, .56 if not light() else 2.8):
        g = f + (b.more * (f - 3.2) / 4 if 3.2 < f < 7.2 else 0)
        z = b.deck(f)
        a, c = b.ply(f, z), b.ply(f, b.top(f) - .02)
        d = b.ply(f + .1, z) - b.ply(f - .1, z)
        u = E([d[1], -d[0], 0]) / np.linalg.norm(d[:2])                                               # inwards, to port
        for s_ in (1, -1):
            parts += K.stay((a[0], s_ * (a[1] - .012), z), b.top(f) - z - .02, .17, (u[0], s_ * u[1], 0), -(a[1] - c[1]) * .96, .010, "ochre", .05)
    return A, C


def _f(b, x):
    """The drawing's f of a place."""
    q = x + b.L / 2
    return q if q <= 3.2 else q - b.more if q >= 7.2 + b.more else 3.2 + (q - 3.2) * 4 / (4 + b.more)


def stem(b):
    """The bow's steel box, up from her forefoot; the rubber sits on its front."""
    x = b.X
    return [(x(15.60), 2.47), (x(16.22), 2.46), (x(16.38), 2.0), (x(16.49), 1.5), (x(16.50), 0), (x(16.42), -.42), (x(16.32), -.64), (x(14.90), -1.02), (x(15.35), -.30), (x(15.6), .2)]


def hull(b, parts):
    M = body(b)
    V, T = H.arrays(M)
    n = len(parts)
    got = S.hull_parts(M, .60, 24)
    if not light():                                                                                    # the edge of her deck outside the bulwark is painted as her side
        P = E([(b.X(f) + .01, b.Y(y) - .004) for f, y in FOOT])
        P = H.prism(np.concatenate([P, P[:0:-1] * [1, -1]]), .3, 2.5)
        top = lambda Q, m: [replace(q, mat=m) for q in S.hull_parts(Q, .60, 24) if q.mat == "deck"]   # noqa: E731
        got = [q for q in got if q.mat != "deck"] + top(M ^ P, "deck") + top(M - P, "hull")
    parts += got
    parts.append(part("STEM", "hull", *H.arrays(H.side_prism(stem(b), -.205, .205)), 25))
    if not light():
        parts.append(part("STEM", "hull", *H.arrays(H.side_prism([(b.X(14.88), -.96), (b.X(16.36), -.60), (b.X(16.34), -.69), (b.X(14.93), -1.05)], -.25, .25)), 25))
    bulwark(b, parts)
    q = [(p.V, p.T) for p in parts[n:] if p.name.startswith(("BULWARK", "STEM")) and p.mat == "hull"]
    tree = F.tree_of(np.concatenate([V, *[v for v, _ in q]]), _stack([(V, T), *q]))
    return V, T, tree


def _stack(meshes):
    n, out = 0, []
    for V, T in meshes:
        out.append(np.asarray(T) + n)
        n += len(V)
    return np.concatenate(out)


def fenders(b, parts):
    """The D-rubber round her, three pieces at the stern, the big one down her stem, old tyres."""
    f = np.r_[np.linspace(1.35, 14, by(24, 14, 6)), np.linspace(14.25, 16.2, by(14, 9, 5))]
    side = [(b.X(q), b.on(1, q)[0], b.on(1, q)[1] - .115) for q in f] + [(b.X(16.36), .19, b.on(1, 16.2)[1] - .112)]            # its front end runs into the stem
    turn = [(b.X(q) + .015, b.Y(y), .465) for q, y in ((.22, 1.30), (.25, 1.55), (.30, 1.87), (.42, 2.17), (.62, 2.37), (.85, 2.48), (1.1, 2.53))]
    line = np.concatenate([turn, side])
    d = np.gradient(line, axis=0)
    o = np.stack([-d[:, 1], d[:, 0], 0 * d[:, 0]], 1)
    o /= np.linalg.norm(o, axis=1, keepdims=True)
    parts += F.both(K.strip(line, .19, .225, 5.6, out=o))
    parts += K.strip([(b.X(.205), y, .52) for y in (-.95, 0, .95)], .19, .225, 9, out=(-1, 0, 0))
    if close():                                                                                          # the bolts of its flat bars
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        for s in np.arange(.15, L[-1], .42):
            q, n = E([np.interp(s, L, line[:, k]) for k in range(3)]), E([np.interp(s, L, o[:, k]) for k in range(3)])
            parts += F.both([cyl("FENDER BOLT", "steel", q + [0, 0, .135] + n * .02, q + [0, 0, .150] + n * .02, .014, 5)])
    # down the stem: a half-round block in one length
    P = E([(16.30, 2.47), (16.40, 2.12), (16.49, 1.5), (16.50, .7), (16.50, 0), (16.44, -.36), (16.40, -.49)])
    x, z = b.X(P[:, 0]), P[:, 1]
    d = np.gradient(np.column_stack([x, z]), axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    S_ = [(-.03, -.21), (.10, -.21), *[(.10 + .16 * math.cos(a), .21 * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, by(13, 8, 4))[1:-1]], (.10, .21), (-.03, .21)]
    rows = []
    for (u, w), (tx, tz) in zip(np.column_stack([x, z]), d):
        n = E([-tz, tx])
        rows.append([(u + n[0] * q, y, w + n[1] * q * (.0 if w > 2.4 else 1)) for q, y in S_])
    A = E(rows)
    m, c = len(S_), len(A)
    i, T = np.arange(c - 1), []
    for a in range(m):
        e = (a + 1) % m
        T += [np.stack([i * m + a, i * m + e, (i + 1) * m + e], 1), np.stack([i * m + a, (i + 1) * m + e, (i + 1) * m + a], 1)]
    T += [E([(0, k + 1, k) for k in range(1, m - 1)]), E([(0, k, k + 1) for k in range(1, m - 1)]) + (c - 1) * m]
    parts.append(F.outward(part("BOW FENDER", "fender", A.reshape(-1, 3), np.concatenate(T), 35)))
    if not light():
        for f, z in ((16.06, 2.05), (16.20, 1.64), (16.25, .80), (16.25, .50), (16.25, .20), (16.25, -.06), (16.14, -.30)):
            for s in (1, -1):
                parts += [cyl("STEM PIN", "dark", (b.X(f), s * .19, z), (b.X(f), s * .208, z), .052, by(16, 10, 5)), cyl("STEM PIN", "steel", (b.X(f), s * .19, z), (b.X(f), s * .222, z), .026, 6),
                          tube("STEM PIN", "hull", [(b.X(f) + .060 * math.cos(a), s * .206, z + .060 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, by(18, 10, 6), endpoint=False)], .013, by(6, 5, 3), closed=True)]
        if b.get("tyres") == "some":
            for f, z in ((3.3, .42), (6.6, .42), (10.4, .55)):
                y = b.on(1, f)[0] + .315
                for s in (1, -1):
                    parts += F.tyre((b.X(f), s * y, z - .10), (0, s, 0), .40, .20)
                    parts.append(tube("TYRE CHAIN", "black", F._soft([(b.X(f), s * (y - .02), z + .06), (b.X(f), s * (y + .115), z + .12), (b.X(f), s * (y + .115), z + .29), (b.X(f), s * (y - .08), z + .36), (b.X(f), s * (b.ply(f, b.top(f))[1] + .036), b.top(f) - .02), (b.X(f), s * (b.ply(f, b.top(f))[1] + .01), b.top(f) + .055), (b.X(f), s * (b.ply(f, b.top(f))[1] - .06), b.top(f) - .06)], .03), .014, 5))


def post(b, f, y, h, r=.085, turn=0.0, mat="black"):
    """A mooring post with its pin, from the deck."""
    z = b.deck(f)
    x = b.X(f)
    out = [cyl("POST", mat, (x, y, z), (x, y, z + h), r, by(20, 10, 5), bevel=.010)]
    if not light():
        u = E([math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0]) * r * 2.0
        c = E([x, y, z + h - .13])
        out += [cyl("POST PIN", mat, c - u, c + u, .020, 8), box("POST FOOT", mat, (r * 3.4, r * 3.4, .015), (x, y, z + .008), .004)]
    return out


def decks(b, parts, moves):
    """What stands on the deck, aft and forward."""
    X, Y, two = b.X, b.Y, F.both
    d = b.deck
    for s in (1, -1):                                                                                   # the exhausts' casings in the corners of the stern
        P = [(X(1.26), s * .97), (X(1.26), s * Y(2.10)), (X(1.06), s * Y(1.99)), (X(.92), s * Y(1.78)), (X(.81), s * Y(1.36)), (X(.76), s * .90), (X(.76), s * .56), (X(.97), s * .56)]
        P = K.ccw(P)
        parts.append(part("EXHAUST CASING", "ochre", *H.arrays(kit.m3.Manifold.hull_points(E([(*q, z) for q in P for z in (DECK - .02, 1.19)] + [(*q, 1.225) for q in H.inset(P, .015)] + [(*q, 1.24) for q in H.inset(P, .05)]))), 24))
        parts += K.bead([(*q, DECK + .004) for q in [*P, P[0]]], .008, "ochre") + K.hatch((X(1.02), s * 1.42, 1.235), .30, .55, .045, 0, "ochre", "ochre")
        pipe = lambda r, x0, x1: kit.m3.Manifold.cylinder(x1 - x0, r, r, by(26, 14, 6)).rotate([0, 90, 0]).translate([x0, s * 1.20, .42])            # noqa: E731, B023
        parts += [part("EXHAUST", "hull", *H.arrays(pipe(.165, X(.10), X(.60)) - pipe(.140, X(.05), X(.42))), 30), cyl("EXHAUST", "dark", (X(.38), s * 1.20, .42), (X(.40), s * 1.20, .42), .139, by(20, 12, 5))]
    if not light():
        parts += [cyl("EXHAUST", "hull", (X(.12), -.80, .46), (X(.60), -.80, .46), .085, by(16, 10, 4)), cyl("EXHAUST", "dark", (X(.115), -.80, .46), (X(.13), -.80, .46), .06, by(14, 8, 4))]
    # mooring posts
    for s in (1, -1):
        y = b.foot(1.95) - .36
        parts += post(b, 1.75, s * y, .59) + post(b, 2.10, s * (y + .02), .59) + post(b, 6.9, s * (b.foot(6.9) - .28), .80, .08, 0)
        parts += post(b, 13.92, s * (b.foot(13.92) - .33), 1.32, .088, -23 * s) + post(b, 14.26, s * (b.foot(14.26) - .33), 1.32, .088, -23 * s)
    parts += [box("ROLLER", "black", (.40, .16, .22), (X(3.4), s * (b.foot(3.4) - .12), DECK + .14), .03) for s in (1, -1)] if not light() else []
    # hatches: two on coamings under the towing bar, the flush one over the engines, one ahead of the house, a round one
    parts += K.hatch((X(2.03), 0, DECK), .66, .84, .55, 0, "house", "white") + K.hatch((X(2.81), 0, DECK), .66, .84, .55, 0, "house", "white")
    parts.append(tube("TOWING BAR", "black", F._soft([(X(2.42), 1.16, DECK), (X(2.42), 1.16, 1.40), (X(2.42), -1.16, 1.40), (X(2.42), -1.16, DECK)], .16), .046, by(12, 8, 5)))
    parts += [box("ENGINE HATCH", "deck", (2.48, 1.28, .020), (X(5.15), 0, DECK + .010), .006), box("ENGINE HATCH", "deck", (2.36, 1.16, .012), (X(5.15), 0, DECK + .022), .004)] if not light() else []
    if close():
        parts += [cyl("HATCH BOLT", "steel", (X(5.15) + u * 1.21, w, DECK + .02), (X(5.15) + u * 1.21, w, DECK + .032), .016, 6) for u in (-1, 1) for w in np.linspace(-.56, .56, 5)]
        parts += [cyl("HATCH BOLT", "steel", (X(5.15) + u, w * .61, DECK + .02), (X(5.15) + u, w * .61, DECK + .032), .016, 6) for w in (-1, 1) for u in np.linspace(-1.0, 1.0, 8)]
    parts += K.hatch((X(13.62), 0, d(13.62)), .70, .82, .72, 0, "house", "white") + K.manhole((X(14.77), -Y(.77), d(14.77) + .005), .28)
    _tow(b, parts, moves)
    # the bow: a staple to lead the rope, the windlass, an anchor
    parts.append(tube("BOW STAPLE", "black", F._soft([(X(15.58), .15, 2.30), (X(15.58), .15, 2.80), (X(15.58), -.15, 2.80), (X(15.58), -.15, 2.30)], .10), .042, by(12, 8, 5)))
    parts.append(part("BOW PLATE", "ochre", *H.arrays(H.prism([(X(15.34), -.62), (X(15.72), -.20), (X(15.72), .20), (X(15.34), .62)], 2.26, 2.29)), 30))
    parts += F.winch((X(14.62), Y(.32), d(14.62)), 28, .78)
    if light():
        return
    parts += F.anchor((X(15.0), Y(1.02), d(15.0) + .01), 140, .95) + [tube("ANCHOR CHAIN", "steel", F._soft([(X(14.78), Y(.40), d(14.8) + .30), (X(14.95), Y(.62), d(14.9) + .04), (X(14.95), Y(.98), d(15) + .06)], .08), .016, 6)]
    parts += F.vent((X(13.05), Y(1.90), d(13.05)), .62, .05, 90, "house") + F.vent((X(13.05), -Y(1.90), d(13.05)), .62, .05, -90, "house") + F.vent((X(3.9), Y(2.15), DECK), .55, .05, 90, "house")
    # what always lies about
    parts += K.coil((X(3.75), .02, DECK), .40, 6, .046, "rope_new", 3) + K.coil((X(14.0), -Y(.55), d(14.0)), .27, 5, .032, "rope", 4) + K.coil((X(1.62), Y(1.05), DECK), .22, 6, .022, "rubber", 6)
    for f, s, m, h in ((1.75, 1, "rope", .26), (2.10, 1, "rope", .22), (1.75, -1, "rope_new", .24), (13.92, 1, "rope", .30), (14.26, 1, "rope", .26)):         # mooring lines round the posts
        y = (b.foot(1.95) - .36 + (.02 if f == 2.10 else 0)) if f < 3 else b.foot(f) - .33
        parts += K.coil((X(f), s * y, b.deck(f) + h), .112, 5, .034, m, int(f * 7), tail=False)
    parts += K.coil((X(6.9), b.foot(6.9) - .28, DECK + .55), .13, 4, .026, "rope", 8, tail=False)
    _stowed(b, parts)
    parts += [q.moved(t=(X(4.35), -Y(1.72), DECK)) for q in K.mats()] + K.crate((X(3.55), Y(1.70), DECK), .80, .60, .42, "crate_blue", "crate_blue", 8)
    parts += [cyl("DRUM", "crate_blue", (X(2.85), -Y(1.86), DECK), (X(2.85), -Y(1.86), DECK + .88), .285, bevel=.02), cyl("DRUM", "white", (X(3.22), -Y(1.62), DECK), (X(3.22), -Y(1.62), DECK + .34), .13, bevel=.02)]
    parts += two(K.pad((X(4.6), Y(1.25), DECK), 0, .8) + K.pad((X(6.2), Y(1.25), DECK), 0, .8))
    parts += K.hydrant((X(7.55), -b.foot(7.5) + .28, DECK), 90)


def _side_anchor(b, parts, tree):
    """An anchor hung against her bow under the rubber, on either side, with the ring its chain comes from."""
    at = F.on_side(tree, b.X(14.75), .36, 1)(0, 0)
    if at is None:
        return
    P, n = E(at[0]), E(at[1])
    u = np.cross([0, 1, 0], n)                                                                          # up along the plate
    u = u * np.sign(u[2]) / np.linalg.norm(u)
    R = np.stack([-u, np.cross(n, -u), n], 1)
    got = [q.moved(R=R, t=P + u * .10 + n * .02) for q in F.anchor((0, 0, 0), 0, .72, "gear") if "ROLLER" not in q.name]
    got += [tube("ANCHOR RING", "hull", [P + u * .22 + n * .02 + .085 * (np.cross(n, u) * math.cos(a) + u * math.sin(a)) for a in np.linspace(0, 2 * math.pi, by(20, 12, 6), endpoint=False)], .022, by(8, 6, 4), closed=True),
            cyl("ANCHOR RING", "dark", P + u * .22, P + u * .22 + n * .012, .075, by(18, 10, 6))]
    parts += F.both(got)


def _stowed(b, parts):
    """What a working deck gathers: ropes hung up, a boat hook, a ball fender, a bucket, chain and shackles, a hose to the crane."""
    X, z = b.X, DECK
    for f, s, m, d in ((4.45, 1, "rope", .034), (6.05, 1, "rope_new", .026), (12.3, 1, "rope", .030), (12.3, -1, "rope", .030)):   # rings hung over a pin inside the bulwark
        y, h = b.ply(f, b.deck(f) + .5)[1] - .07, b.deck(f) + .60
        q = K.coil((0, 0, 0), .17, 5, d, m, int(f * 10), tail=False)
        parts += [p.moved(R=E([[1, 0, 0], [0, 0, -s], [0, 1.25, 0]], float), t=(X(f), s * y, h - .12)) for p in q] + [cyl("PIN", "ochre", (X(f), s * (y + .025), h + .05), (X(f), s * (y - .12), h + .07), .014, 7)]
    y = b.ply(5.2, 1.2)[1] - .06
    parts += [tube("BOAT HOOK", "alu", [(X(3.0), -y + .02, 1.18), (X(6.3), -y, 1.18)], .016, 7), tube("BOAT HOOK", "black", F._soft([(X(6.3), -y, 1.18), (X(6.46), -y, 1.18), (X(6.46), -y, 1.10), (X(6.38), -y, 1.08)], .03), .011, 6)]
    parts += [box("CLAMP", "ochre", (.03, .09, .05), (X(f), -y - .02, 1.17), .004) for f in (3.5, 5.7)]
    y = b.foot(7.6)
    parts += [F.outward(revolve("BALL FENDER", "coverall", [(.0001, -.21), *[(.21 * math.cos(a), .21 * math.sin(a)) for a in np.linspace(-1.35, .95, by(14, 7, 4))], (.055, .235), (.045, .30), (.0001, .30)], by(30, 12, 6), "z", 40)).moved(t=(X(12.75), b.foot(12.7) - .42, b.deck(12.75) + .21))]
    parts += [cyl("BUCKET", "black", (X(7.42), y - .62, z), (X(7.42), y - .62, z + .27), .10, 16, r2=.135), tube("BUCKET GRIP", "steel", [(X(7.42) + .13 * math.cos(a), y - .62, z + .27 + .05 * math.sin(a)) for a in np.linspace(0, math.pi, 9)], .004, 4)]
    # a towing chain with a shackle, thrown down beside the posts
    t = np.linspace(0, 1, by(26, 14, 5))
    P = np.column_stack([X(6.35) + .95 * t, .92 + .10 * np.sin(9 * t) + .12 * t, z + .025 + 0 * t])
    for k, (p, q) in enumerate(zip(P[:-1], P[1:])):
        parts.append(cyl("CHAIN", "steel", p + [0, 0, .008 * (k % 2)], q + [0, 0, .008 * (k % 2)] + E([.012, 0, 0]), .015 + .002 * (k % 2), 6))
    parts += K.hose(F._soft([(X(5.95), -1.35, z + .10), (X(5.6), -1.0, z + .02), (X(5.55), -.74, z + .02), (X(5.9), -.70, z + .02), (X(6.55), -.74, z + .02), (X(6.72), -.55, z + .25)], .12), .018)


def _tow(b, parts, moves):
    """The towing hook on its two posts, a winch on either side."""
    X, z = b.X, DECK
    n = by(24, 14, 7)
    for s in (1, -1):
        parts += [cyl("TOWING POST", "black", (X(6.93), s * .345, z), (X(6.93), s * .345, 1.78), .135, n, bevel=.015)]
        if not light():
            parts += [cyl("TOWING POST", "black", (X(6.93), s * .345, 1.58), (X(6.93), s * .345, 1.62), .165, n), part("TOWING STAY", "black", *H.arrays(H.side_prism([(X(7.02), z), (X(7.42), z), (X(7.02), 1.45)], s * .345 - .012, s * .345 + .012)), 30)]
    parts.append(box("TOWING BEAM", "black", (.20, .80, .26), (X(6.93), 0, 1.36), .02))
    arm = lambda P, w, m="black", name="TOWING HOOK": part(name, m, *H.arrays(H.side_prism([(X(f), q) for f, q in P], -w, w)), 28, "tow_hook")          # noqa: E731
    parts += [arm([(6.98, 1.24), (6.98, 1.48), (6.30, 1.47), (5.98, 1.45), (5.98, 1.26), (6.30, 1.23)], .055), arm([(6.36, 1.12), (6.36, 1.55), (6.02, 1.52), (6.02, 1.16)], .10, "black")]
    parts.append(arm(rounded([(6.04, 1.28), (6.04, 1.47), (5.72, 1.53), (5.46, 1.46), (5.34, 1.28), (5.40, 1.10), (5.54, 1.06), (5.62, 1.14), (5.56, 1.26), (5.66, 1.35), (5.82, 1.30)], .035, by(3, 2, 1)), .040, "gear"))
    moves["tow_hook"] = Move((X(6.93), 0, 1.36), (0, 0, 1), "turn", -65, 65, title="Towing hook")
    if not light():
        parts += [cyl("HOOK PIN", "steel", (X(6.12), 0, 1.10), (X(6.12), 0, 1.58), .035, 10, "tow_hook"), cyl("HOOK RAM", "steel", (X(6.70), .13, 1.36), (X(6.20), .13, 1.36), .035, 10, "tow_hook"), box("HOOK PROP", "black", (.05, .30, z + .04 - .02), (X(5.75), 0, z + .30), .008)]
    if b.get("winches") == "two":
        for s in (1, -1):
            parts += F.winch((X(5.32), s * (b.foot(5.3) - .72), z), 0 if s < 0 else 180, .86, "black", "rope_new" if s > 0 else "rope")
            if close():                                                                                 # its rope, turn beside turn
                parts += [tube("ROPE", "rope_new" if s > 0 else "rope", [(X(5.32) + .183 * math.cos(a), s * (b.foot(5.3) - .72) + .245 * (2 * a / 78.5 - 1), z + .292 + .183 * math.sin(a)) for a in np.linspace(0, 78.5, 200)], .014, 4)]
            if not light():
                parts.append(tube("WINCH WHEEL", "black", [(X(5.32) + .33 * math.cos(a), s * (b.foot(5.3) - 1.20), z + .42 + .33 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, by(28, 16, 8), endpoint=False)], .016, by(7, 5, 4), closed=True))
                parts += [tube("WINCH WHEEL", "black", [(X(5.32) - .33 * math.cos(a), s * (b.foot(5.3) - 1.20), z + .42 - .33 * math.sin(a)), (X(5.32) + .33 * math.cos(a), s * (b.foot(5.3) - 1.20), z + .42 + .33 * math.sin(a))], .010, 5) for a in (0, 1.05, 2.09)]


def under(b, parts):
    """Fixed to her under water: bars along her bottom, anodes."""
    if light():
        return
    for s in (1, -1):
        for u in (.62, .74, .86) if close() else (.74,):
            P = []
            for f in np.linspace(3.4, 13.4, 12):
                (y0, z0), (y1, z1) = b.on(5, f), b.on(4, f)
                k = (u - .5) / .5
                P.append((b.X(f), s * (y0 + (y1 - y0) * k), z0 + (z1 - z0) * k - .035))
            parts.append(tube("KEEL COOLER", "hull", P, .045, by(7, 5, 4)))
        parts += [box("ANODE", "anode", (.34, .10, .045), (b.X(f), s * y, z), .012) for f, y, z in ((1.0, 1.95, -.44), (3.3, .55, -1.10), (4.4, .5, -1.52))]


def marks(b, name, port, parts, tree):
    """What is painted on her side."""
    if light():
        return
    X = b.X
    for s in (1, -1):
        zone = lambda f, z: F.on_side(tree, X(f), z, s)                                               # noqa: E731, B023
        parts += K.letters(name, .28, zone(13.5, 1.70), "mark", "NAME") + F.draught_marks(tree, X(1.25), -BOTTOM, .20, s) + F.draught_marks(tree, X(13.9), -BOTTOM, .7, s) + F.draught_marks(tree, X(8.0), -BOTTOM, .20, s)
    y = b.Y(1.02)
    parts += K.letters(name, .17, F.on_stern(tree, y, 1.14), "mark", "NAME") + K.letters(port, .12, F.on_stern(tree, y, .92), "mark", "NAME")


#: (who, the places where they may stand: the first that is free, (f, y, turn), pose, height, look)
CREW = ((((4.6, .95, -20), (4.2, -1.1, 20)), "WALKING", 1.80, 2), (((14.55, .95, 150),), "STANDING", 1.76, 1), (((1.62, .15, 0),), "STANDING", 1.83, 0))
LIFT = {0: ((4.1, 1.45, -25), "POINTING"), 2: ((1.6, 1.0, 0), "STANDING")}


def people(b, busy, up, parts):
    if b.get("people") == "none":
        return
    for k, (places, pose, high, look) in enumerate(CREW):
        if b.get("people") == "lift" and k in LIFT:
            places, pose = (LIFT[k][0],), LIFT[k][1]
        for f, y, turn in places:
            z = b.deck(f)
            p = (b.X(f), b.Y(y), z)
            if not any(q[0] - .3 < p[0] < q[1] + .3 and q[2] - .3 < p[1] < q[3] + .3 and q[4] < up(z) + 1.8 and q[5] > up(z) + .1 for q in busy):
                parts += K.person(p, turn, pose, "OFFSHORE", high, look)
                break


# --------------------------------------------------------------------------------------------- the hull as the frame asks for it
class Work(Form):
    """Her lines as ``Steel`` lays them out."""
    family = "one"

    def __init__(self, length, beam, depth, draught):
        self.length, self.beam, self.depth, self.draught = length, beam, depth, draught
        self.b, self.up = Steel(length, beam), Upright(depth, draught, DECK, BOTTOM, 0.0)
        self.stern, self.bow, self.y0 = self.b.X(.2), self.b.X(16.25), 0.0
        self._x = np.linspace(self.stern - .5, self.bow + .5, 801)
        self._yz = E([[H.curve(P[:, 0], P[:, k], np.clip(self._x, P[0, 0], P[-1, 0])) for k in (1, 2)] for P in (E(q) for q in self.b.lines)])
        self._w = {}

    def _at(self, x):
        k = int(np.clip(round((x - self._x[0]) / (self._x[1] - self._x[0])), 0, len(self._x) - 1))
        return self._yz[:, 0, k], self.up(self._yz[:, 1, k])

    def areas(self) -> tuple:
        a, c = self.b.X(2.9), self.b.X(7.75)
        return (Area("main", a, c, self.up(DECK), min(self.edge(x) for x in np.linspace(a, c, 7))),)

    def deck(self, x) -> float:
        return self.up(DECK if x < self.b.X(HOUSE[1]) else float(self._yz[1, 1, int(np.clip(round((x - self._x[0]) / (self._x[1] - self._x[0])), 0, len(self._x) - 1))]))

    def edge(self, x) -> float:
        """Half the breadth one can stand on: within the bulwark's stays."""
        return max(.1, self.b.foot(_f(self.b, x)) - .19)

    def side(self, x, z) -> float:
        y, h = self._at(x)
        return float(np.interp(z, h[6:0:-1], y[6:0:-1]))

    def under(self, x, y) -> float:
        b, h = self._at(x)
        return float(np.interp(-abs(y), -b[4:], h[4:]))

    def spots(self, what, n) -> tuple:
        if what != "prop":
            return super().spots(what, n)
        x = self.b.X(2.0)
        return tuple((x, s * self.b.Y(1.07), self.up(-1.55), .655, self.under(x, 1.07)) for s in ((1, -1) if n != 1 else (0,)))

    def solid(self, fine):
        with kit.at_level("near" if fine[1] >= 60 else "light"):
            b = self.b
            return self.up.solid(body(b) + H.side_prism(stem(b), -.205, .205)) if fine[1] >= 20 else self.up.solid(K.shell([list(dict.fromkeys((L[0], L[len(L) // 2], L[-1]))) for L in (b.lines[k] for k in (0, 1, 3, 4, 6))], 4))

    def skin(self, M, angle=28.0) -> list:
        return S.hull_parts(M, self.up(DECK) + .02, 24)

    def water(self, draught=None) -> Water:
        T = round(self.draught if draught is None else draught, 4)
        if T not in self._w:
            self._w[T] = weigh(self.solid((16, 40)), T, T - self.draught, 2.12)
        return self._w[T]

    def body(self) -> float:
        return .60 * self.length * self.beam * (self.depth / 2.54) ** .5                        # (10 mm plate, engines, tanks: 60 t of the 90 t she weighs)


def _hull(v):
    f = form(v)
    b = Steel(v.length, v.beam, v._got)
    parts, moves = [], {}
    V, T, tree = hull(b, parts)
    fenders(b, parts)
    decks(b, parts, moves)
    under(b, parts)
    marks(b, v.name, v.port, parts, tree)
    if not light():
        _side_anchor(b, parts, tree)
    people(b, v.busy, f.up, parts)
    M = K.dressed(K.seen(f.up.parts(parts)))
    return Model(M, (np.column_stack([V[:, :2], f.up(V[:, 2])]), T), [], {n: replace(q, at=(*q.at[:2], f.up(q.at[2]))) for n, q in moves.items()})


def _hull_far(v):
    f = form(v)
    X, Y, u = f.b.X, f.b.Y, f.up
    out = [box("BULWARK", "hull", (X(9) - X(.7), .05, .84), ((X(9) + X(.7)) / 2, s * Y(2.47), u(1.0)), 0) for s in (1, -1)] + [box("BULWARK", "hull", (X(14) - X(9), .05, 1.1), ((X(14) + X(9)) / 2, s * Y(2.3), u(1.5)), 0) for s in (1, -1)]
    return out + [box("BULWARK", "hull", (.05, 2 * Y(2.0), .84), (X(.6), 0, u(1.0)), 0), box("BOW FENDER", "rubber", (1.6, 1.2, 1.3), (X(15.8), 0, u(1.8)), 0)]


def _extent(v):
    f = form(v)
    return f.b.X(0) - .06, f.b.X(16.80), f.beam / 2 + (.30 if v.tyres == "some" else .06), f.up(3.05), f.draught + .02


# --------------------------------------------------------------------------------------------- the house
class Cabin(Steel):
    """The house's own zero: the middle of its foot. It keeps its size."""
    def __init__(self, own=None):
        super().__init__(LENGTH, BEAM, own)

    def X(self, f):
        return f - (HOUSE[0] + HOUSE[1]) / 2


def _ring(b, z, front, half, corner, side, aft):
    return Ring(z, tuple(K.mirrored([(b.X(front), half), (b.X(corner), side), (b.X(aft), side)])))


def _spot(w, x, z):
    """A place on a side wall in the wall's own metres, from its x and height."""
    b = (z - w.o[2]) / w.v[2]
    return (x - w.o[0] - w.v[0] * b) / w.u[0], b


def wheelhouse(b, parts, moves):
    X = b.X
    c = K.House([_ring(b, .50, 13.20, .68, 12.14, 1.65, 8.06), _ring(b, 2.00, 13.06, .66, 12.10, 1.565, 8.06), _ring(b, 2.40, 12.96, .65, 12.06, 1.545, 8.46), _ring(b, 3.58, 13.25, .64, 12.42, 1.475, 8.33)], .035, .06)
    c.drop = FLOOR - .50
    # what is open behind it: the way to the door, over the low casing to starboard; its side plates stay
    c.minus += [S.box((X(7.9), X(8.90)), (-.56, 1.10), (.40, 3.52)), S.box((X(7.9), X(8.90)), (-1.43, .0), (2.0, 3.52))]
    c.plates.append(S.box((X(8.90) - .002, X(8.935)), (-1.44, 1.115), (.50, 3.55)))
    # glass: two panes a side, one in each corner, one ahead
    kw = dict(rim=.055, r=.10, stand=.020)
    for i in (1, 3):                                                                                  # (walls: 0 port corner, 1 port side, 2 aft, 3 starboard side, 4 its corner, 5 front)
        w = c.wall(2, i)
        for q in (((9.18, 2.56), (10.46, 2.56), (10.46, 3.41), (9.09, 3.41)), ((10.69, 2.56), (11.91, 2.56), (12.14, 3.41), (10.69, 3.41))):
            c.pane(2, i, 0, 0, 0, 0, shape=K.ccw([_spot(w, X(f), z) for f, z in q]), **kw)
    for i in (0, 4):
        w = c.wall(2, i)
        c.pane(2, i, .115, (2.56 - 2.40) / w.v[2], w.w - .115, (3.41 - 2.40) / w.v[2], **kw)
    w = c.wall(2, 5)
    c.pane(w, None, .183, .16 / w.v[2], w.w - .183, 1.01 / w.v[2], **kw)
    # the wall aft: the door to port, two tall panes beside it
    aft = K.face((X(8.90), 1.55, .50), (0, -1, 0), (0, 0, 1), 3.10, 3.08)
    a = lambda y: 1.55 - y                                                                          # noqa: E731
    c.leaf(aft, None, a(.78), 1.68 - .50, .66, 1.74, "door_aft", title="Wheelhouse door", low=True)
    for y0, y1 in ((.12, -.46), (-.70, -1.24)):
        c.pane(aft, None, a(y0), 2.20 - .50, a(y1), 3.24 - .50, **kw)
    c.corner_beads(1)
    c.corner_beads(2)
    dress(b, c, aft, a)
    parts += c.parts()
    moves.update(c.moves)
    roof(b, parts)
    # the step and the casings behind it
    parts += K.grating([(X(8.42), .50), (X(8.88), .50), (X(8.88), 1.08), (X(8.42), 1.08)], 1.60, .045) + [box("STEP", "house", (.47, .60, 1.0), (X(8.655), .79, 1.06), .012), box("STEP", "house", (.36, .64, .50), (X(8.23), .79, .83), .012), box("STEP", "deck", (.33, .60, .012), (X(8.23), .79, 1.086), .003)]
    if not light():
        q = K.face((X(8.055), 1.52, DECK), (0, -1, 0), (0, 0, 1), .42, 1.4)
        parts += K.louvre(q, .04, .85, .34, .52) + K.louvre(K.face((X(8.055), -.62, DECK), (0, -1, 0), (0, 0, 1), .95, 1.4), .05, .55, .84, .82, n=12)
        lean = K.face((X(8.452), 1.50, 2.45), (0, -1, 0), (-.11, 0, 1), .38, 1.1)
        parts += K.louvre(lean, .03, .02, .32, 1.02, n=14)
        inside(b, parts)


def roof(b, parts):
    """One closed body: the eaves, bevels all round, the top that rises a little towards the bow, three small panes in its front."""
    X = b.X
    low = K.ring_out(_ring(b, 3.58, 13.25, .64, 12.42, 1.475, 8.33).outline, .012)
    top = [(X(12.56), .45, 3.985), (X(11.876), 1.21, 3.955), (X(8.42), 1.23, 3.80)]          # (its front bevels are flat: a pane lies in each)
    P = [(*q, z) for q in low for z in (3.555, 3.58)] + [(x, s * y, z) for x, y, z in top for s in (1, -1)]
    parts.append(part("TOP PLATE", "house", *H.arrays(kit.m3.Manifold.hull_points(E(P))), 20))
    if light():
        return
    f = lambda q: X(8.42) + q * (X(11.876) - X(8.42))                                                 # noqa: E731
    D = [(f(.02), s * 1.12, 3.805) for s in (1, -1)] + [(f(.98), s * 1.10, 3.957) for s in (1, -1)] + [(X(12.46), s * .42, 3.985) for s in (1, -1)]
    parts.append(part("ROOF DECK", "deck", *H.arrays(kit.m3.Manifold.hull_points(E([(x, y, z + h) for x, y, z in D for h in (-.02, .004)]))), 20))
    h = K.House([Ring(0, ((0, 0), (1, 0), (1, 1), (0, 1))), Ring(1, ((0, 0), (1, 0), (1, 1), (0, 1)))])
    ends = E([(X(13.262), .645, 3.585), (X(12.43), 1.487, 3.585)]), E([(X(12.56), .45, 3.985), (X(11.876), 1.21, 3.955)])
    faces = [(E([X(13.262), -.645, 3.585]), E([X(13.262), .645, 3.585]), E([X(12.56), .45, 3.985]), E([X(12.56), -.45, 3.985]))]
    faces += [(ends[0][0], ends[0][1], ends[1][1], ends[1][0]), tuple(q * [1, -1, 1] for q in (ends[0][1], ends[0][0], ends[1][0], ends[1][1]))]
    for A, B, C, D_ in faces:                                                                        # panes one looks up through at a tow or a crane
        u = (B - A) / np.linalg.norm(B - A)
        n = np.cross(B - A, D_ - A)
        n /= np.linalg.norm(n)
        w = K.Wall(A, u, np.cross(n, u), n, E([A, B, C, D_]), float(np.linalg.norm(B - A)), float(np.linalg.norm((D_ + C) / 2 - (A + B) / 2)))
        h.pane(w, None, .13, .09, w.w - .13, w.h - .10, rim=.035, r=.06, stand=.014)
        q = K.inset(K.ccw([w.flat(w.at(*s)) for s in ((.16, .22), (.84, .22), (.84, .78), (.16, .78))]), -.02)
        parts.append(Part("ROOF LINING", "dark", w.space(q, .001), E([(0, 1, 2), (0, 2, 3)]), np.repeat(w.n[None], 4, 0)))
    parts += h.bits
    parts += K.moulding([(*q, 3.578) for q in K.ring_out(_ring(b, 3.58, 13.25, .64, 12.42, 1.475, 8.33).outline, .014)], .016, closed=True)


def dress(b, c, aft, a):
    """Rails, wipers, lamps, boxes, signs on its walls."""
    if light():
        return
    X, add = b.X, c.bits.extend
    for i, s in ((1, 1), (3, -1)):
        w = c.wall(1, i)
        q = [_spot(w, X(f), 2.20) for f in ((8.75, 12.0) if s > 0 else (9.8, 12.0))]
        u = sorted(k[0] for k in q)
        add(K.grab(w, u[0], u[1], q[0][1], "black", .017))
        w = c.wall(2, i)
        for f0, f1 in ((9.0, 10.58), (10.62, 12.22)):
            g = sorted(_spot(w, X(f), 3.50)[0] for f in (f0, f1))
            add(K.drip(w, g[0], g[1], 1.105))
        u = _spot(w, X(8.72), 3.0)
        add(K.wall_box(w, u[0], u[1], .30, .40, .03, "house"))
        w = c.wall(0, i)
        u = _spot(w, X(11.35 if s > 0 else 10.75), 1.60)
        add(K.sign(w, u[0], u[1] + .32, .16, .16, "green", "white"))
        add(K.wall_box(w, _spot(w, X(8.75), 1.7)[0], u[1], .20, .28, .10, "louvre", "red"))
    for i in (0, 4, 5):
        w = c.wall(2, i)
        s = -1 if i == 0 else 1
        add(K.wiper(w, (w.w * .5, 1.10), (w.w * .5 + s * .10, .90), (w.w * .5 + s * .20, .36)))
    add(K.wall_lamp(aft, a(.78), 3.14, .095) + K.wall_lamp(aft, a(-.58), 3.05, .08))
    add(K.sign(aft, a(.28), 2.35, .14, .20, "white", "red") + K.extinguisher(aft, a(.30), 1.20))


def inside(b, parts):
    X, z = b.X, FLOOR
    P = K.mirrored([(X(12.86), .50), (X(12.02), 1.38), (X(8.98), 1.38)])
    parts += [part("BRIDGE FLOOR", "lining", *H.arrays(H.prism(P, z - .03, z)), 30), part("BRIDGE CEILING", "ceiling", *H.arrays(H.prism(P, 3.50, 3.53)), 30)]
    parts += K.console(X(12.78), 0, z, 1.15, .52, 3, .80)
    for s in (1, -1):
        parts += F.turned([q.moved(t=(0, 0, 0)) for q in K.console(0, 0, 0, .95, .50, 2, .80)], z=45 * s, t=(X(12.42), s * .86, z))
    parts += K.chair((X(11.62), 0, z), 0)
    parts += [box("SETTEE", "seat", (1.70, .50, .42), (X(10.0), -1.08, z + .21), .05), box("SETTEE", "seat", (1.70, .12, .50), (X(10.0), -1.30, z + .62), .04), box("TABLE", "lining", (1.0, .55, .04), (X(10.0), -.50, z + .72), .01), cyl("TABLE", "steel", (X(10.0), -.50, z), (X(10.0), -.50, z + .72), .04),
              tube("STAIR RAIL", "railing", F._soft([(X(9.7), .52, z), (X(9.7), .52, z + .95), (X(11.1), .52, z + .95), (X(11.1), .52, z)], .08), .018, 8), box("LOCKER", "lining", (.5, .32, 1.0), (X(11.5), 1.18, z + .5), .02)]
    parts += [box("OVERHEAD PANEL", "console", (.24, 1.0, .16), (X(12.6), 0, 3.42), .02)]


def roof_gear(b, parts, moves, lamps):
    X = b.X
    r = lambda f: 3.80 + (f - 8.42) * .0431                                                          # noqa: E731   (the roof's own height)
    n = by(12, 8, 5)
    # rails round it, open at the ladder
    for s in (1, -1):
        P = [(8.46, 1.16), (10.2, 1.13), (11.90, 1.10)]
        a = [(X(f), s * y, r(f)) for f, y in P]
        if s < 0:
            a = [(X(9.05), -1.15, r(9.05)), *a[1:]]
        parts += K.rail(a, .95, (.30, .62), 1.15, .021, "house", low=True)
        parts.append(tube("RAIL GRIP", "black", [q + E([0, 0, .952]) for q in E(a)], .025, n))
    parts += K.rail([(X(8.46), 1.10, r(8.46)), (X(8.46), -.42, r(8.46))], .95, (.30, .62), .95, .021, "house", low=False)
    # the light mast
    x, z = X(8.95), r(8.95)
    parts += [tube("MAST POLE", "ochre", [(x, 0, z - .02), (x, 0, 6.2), (x, 0, 8.18)], [.062, .055, .036], by(16, 10, 5)), box("MAST FOOT", "ochre", (.30, .30, .02), (x, 0, z + .01), .004)]
    for h, y0, y1 in ((7.84, -.93, .93), (6.84, -.93, .93), (5.85, 0, .93)):
        parts.append(tube("MAST YARD", "ochre", [(x, y0, h), (x, y1, h)], .022, by(9, 6, 4)))
        for y in {y0, y1} - {0}:
            parts.append(tube("MAST YARD", "ochre", [(x, y * .55, h), (x, 0, h - .32)], .015, by(7, 5, 4)))
    if not light():
        parts += [tube("MAST STAY", "steel", [(x, 0, 7.5), (X(f), y, r(f) + .03)], .005, 4) for f, y in ((10.9, .9), (10.9, -.9), (8.5, 1.1))]
        parts += [part("MAST GUSSET", "ochre", *H.arrays(H.side_prism([(x + .05, z), (x + .24, z), (x + .05, z + .5)], -.006, .006)), 30), part("MAST GUSSET", "ochre", *H.arrays(H.side_prism([(x - .24, z), (x - .05, z), (x - .05, z + .5)], -.006, .006)), 30)]
        parts += [tube("CABLE", "black", [(x + .06, .02 * k, 7.4 - k), (x + .065, .02 * k, z + .05), (x + .30 + .05 * k, .1 * k, z + .02)], .008, 5) for k in (-1, 0, 1)]
        parts += K.wind_vane((x, -.45, 7.86)) + K.mushroom((x, .42, 7.86), .05, .12)
    parts += K.whip((x - .12, 0, 7.9), 1.65, (0, 0), .009)
    # the radar on its legs
    q = X(10.55)
    top = 5.74
    parts.append(tube("RADAR POLE", "house", [(q, 0, r(10.55) - .02), (q, 0, top)], .080, by(18, 10, 5)))
    legs = [[(q + .95, s * .32, r(11.5) + .02), (q + .10, s * .16, top - .12)] for s in (1, -1)]
    parts += [tube("RADAR LEG", "house", P, .024, n) for P in legs]
    if not light():
        parts += [tube("RADAR LEG", "house", [E(P[0]) + (E(P[1]) - P[0]) * k for P in legs], .015, 6) for k in (.16, .34, .52, .70, .88)]
        parts += [cyl("RADAR POLE", "house", (q, 0, r(10.55)), (q, 0, r(10.55) + .03), .17, 18), tube("CABLE", "black", [(q - .085, .03, top - .05), (q - .088, .03, r(10.55) + .05), (q - .35, .25, r(10.2) + .02)], .010, 5)]
        parts += [part("RADAR GUSSET", "house", *H.arrays(H.side_prism([(q - .30, top - .02), (q + .30, top - .02), (q + .07, top - .30), (q - .07, top - .30)], -.007, .007)), 30)]
    parts += K.shelf((q + .06, 0, top), .50, .40, brace=False)
    got, mv = K.radar((q + .06, 0, top + .01), 1.20, "radar", 25)
    parts += got
    moves.update(mv)
    # what else stands there
    parts += [box("AIR CONDITIONER", "house", (1.28, .64, .86), (X(9.10), .74, r(9.1) + .45), .03)] if light() else _cooler(b, r(9.1))
    parts += K.raft((X(10.62), -.78, r(10.6)), 0, 1.18, .235, "house", .22)
    c = (X(12.26), 0, r(12.2) + .02)
    parts += [cyl("COMPASS", "white", c, (c[0], 0, 5.22), .165, by(24, 14, 6), bevel=.02), cyl("COMPASS", "white", (c[0], 0, 5.20), (c[0], 0, 5.40), .19, by(24, 14, 6), bevel=.05)]
    if not light():
        parts += [cyl("COMPASS", "house", c, (c[0], 0, c[2] + .06), .24, 20), cyl("COMPASS BALL", "gear", (c[0], .24, 5.18), (c[0], .24, 5.32), .06, 12, bevel=.04), cyl("COMPASS BALL", "gear", (c[0], -.24, 5.18), (c[0], -.24, 5.32), .06, 12, bevel=.04)]
        parts += F.horn((X(11.55), .62, r(11.5))) + K.mushroom((X(11.2), .75, r(11.2)), .08, .18) + K.dome((X(11.45), -.72, r(11.4)), .16, .34, .06) + K.camera((X(12.3), .75, 3.98), 0) + K.camera((X(8.40), -.9, 3.82), 180)
        parts += [box("JUNCTION BOX", "louvre", (.20, .28, .18), (X(9.95), .30, r(9.95) + .10), .015)] + K.whip((X(11.8), 1.0, r(11.8)), 2.4, (-.25, 0), .009) + K.whip((X(11.8), -1.0, r(11.8)), 2.4, (-.25, 0), .009)
        parts += [cyl("BELL", "bronze", (X(8.20), -.30, 3.30), (X(8.20), -.30, 3.47), .11, 18, r2=.05), tube("BELL", "steel", [(X(8.20), -.30, 3.46), (X(8.20), -.30, 3.58), (X(8.40), -.30, 3.60)], .010, 6)]
    parts += F.ladder((X(8.00), -.86, 1.0), (X(8.10), -.86, 3.84), .36)
    if not light():
        parts += [tube("LADDER SIDE", "railing", F._soft([(X(8.10), -.86 + s * .18, 3.8), (X(8.14), -.86 + s * .18, 4.72), (X(8.44), -.86 + s * .18, 4.72), (X(8.50), -.86 + s * .18, 3.82)], .12), .018, 7) for s in (1, -1)]
    for s in (1, -1):                                                                                     # lifebuoys and the boxes of the side lights
        parts += K.buoy((X(10.0 if s > 0 else 9.35), s * 1.595, 1.98 if s > 0 else 1.55), (0, s, .05), .30)
    for y, h, m in ((-.93, 6.98, "white"), (-.62, 7.98, "red"), (.62, 7.98, "white"), (.62, 6.98, "red"), (.62, 5.99, "white")) if not light() else ():       # the second set, dark
        parts += [cyl("SPARE LAMP", "black", (x, y, h - .11), (x, y, h - .055), .062, by(14, 9, 5)), cyl("SPARE LAMP", m, (x, y, h - .055), (x, y, h + .045), .046, by(14, 9, 5)), cyl("SPARE LAMP", "black", (x, y, h + .045), (x, y, h + .085), .060, by(14, 9, 5), r2=.03)]
    with kit.at_level("close" if close() else "light"):
        lamps += S.lights(parts, (X(9.35), 1.44, 3.83), (x + .10, 0, 6.95), (x - .12, 0, 5.98), (x, 0, 8.28))
        for k, (y, h) in enumerate(((-.93, 7.98), (.93, 7.98), (.93, 6.98), (.93, 5.99))):
            lamps.append(F.nav(parts, f"tow.{k}", "round_red" if k else "round_white", (x, y, h), function="ram", d=.09, h=.11))
        p, mv = F.search(parts, "search", (X(11.85), -.35, r(11.8) + .02), .15)
    lamps.append(p)
    moves.update(mv)
    for s in (1, -1):
        lamps.append(K.flood(parts, f"flood.{'ps'[s < 0]}.0", (x, s * .26, 6.58), (-1, .3 * s, -.7), .22, .16))
        lamps.append(K.flood(parts, f"flood.{'ps'[s < 0]}.1", (X(12.15), s * 1.02, 4.12), (1, .3 * s, -.5), .22, .16))


def _cooler(b, z):
    """The box of the air conditioner: a louvred wall to either side."""
    X = b.X
    a, c, y0, y1, h = X(8.50), X(9.72), .42, 1.06, .86
    out = [box("AIR CONDITIONER", "white", (c - a, y1 - y0, h - .06), ((a + c) / 2, (y0 + y1) / 2, z + .06 + (h - .06) / 2), .02), box("AIR CONDITIONER", "white", (c - a + .05, y1 - y0 + .05, .025), ((a + c) / 2, (y0 + y1) / 2, z + h), .008)]
    out += [box("AIR CONDITIONER", "steel", (.05, y1 - y0, .07), (x, (y0 + y1) / 2, z + .035), .004) for x in (a + .15, c - .15)]
    out += K.louvre(K.face((c, y1, z), (-1, 0, 0), (0, 0, 1), c - a, h), .22, .14, .94, .62, n=by(13, 8, 3)) + K.louvre(K.face((a, y1, z), (0, -1, 0), (0, 0, 1), y1 - y0, h), .08, .14, .48, .62, n=by(13, 8, 3))
    return out + [tube("PIPE", "house", F._soft([(c - .02, .55, z + .3), (c + .12, .55, z + .3), (c + .12, .55, z - .02)], .05), .025, 7)]


def _rooms(v):
    X = Cabin().X
    return tuple((a, b, c, d, e - DECK, f - DECK) for a, b, c, d, e, f in (
        (X(7.95), X(13.42), -1.86, 1.86, DECK, 2.3), (X(7.95), X(13.42), -1.70, 1.70, 2.3, 4.02), (X(8.0), X(12.6), -1.32, 1.32, 4.02, 5.6), (X(8.7), X(11.75), -.98, .98, 5.6, 6.6), (X(8.7), X(9.2), -1.05, 1.05, 6.6, 8.5), (X(8.6), X(9.1), -.1, .1, 8.5, 9.7)))


def _house(v):
    b = Cabin(v._got)
    parts, moves, lamps = [], {}, []
    wheelhouse(b, parts, moves)
    roof_gear(b, parts, moves, lamps)
    if v.helm == "yes":
        parts += K.person((b.X(11.95), .10, FLOOR), 0, "OPERATOR", "OFFICE", 1.80, 1, helmet=False)
    m = Model(K.dressed(K.seen(parts)), (), lamps, moves, [])
    return shifted(m, (0, 0, -DECK))


def _house_far(v):
    X = Cabin().X
    B = (("HOUSE", "house", 8.06, 13.0, 1.55, .5, 2.5), ("GLASS BAND", "frame", 8.9, 13.0, 1.35, 2.5, 3.45), ("HOUSE", "house", 8.35, 9.0, 1.45, 2.5, 3.45), ("ROOF", "house", 8.35, 13.0, 1.40, 3.45, 3.9), ("MAST", "ochre", 8.88, 9.02, .07, 3.9, 8.2))
    return [box(n, m, (X(x1) - X(x0), 2 * y, z1 - z0), ((X(x0) + X(x1)) / 2, 0, (z0 + z1) / 2 - DECK), 0) for n, m, x0, x1, y, z0, z1 in B]


def INDOORS(v):
    """[(x, y, z, watt)]: lamps under the house's ceiling, for a picture at dusk; from its own zero."""
    X = Cabin().X
    return [(X(f), y, 3.40 - DECK, 8.0 * w) for f, y, w in ((9.8, .45, 40), (11.3, -.45, 40))]


# --------------------------------------------------------------------------------------------- two propellers in rings
def _rings(v):
    parts, moves = [], {}
    for x, y, z, r, top in v.spots:
        s, n, k = (1 if y >= 0 else -1), "p" if y > 0 else "s" if y < 0 else "m", r / .655
        with kit.at_level("close" if close() else "light"):
            got, mv = F.propeller((x, y, z), r, 4, "prop_" + n, hand=s)
        parts += got + F.nozzle((x, y, z), r * 1.02, .78 * k)
        moves.update(mv)
        parts.append(part("RING STAY", "hull", *H.arrays(H.side_prism([(x - .30 * k, z + .72 * k), (x + .32 * k, z + .72 * k), (x + .42 * k, top + .06), (x - .34 * k, top + .06)], y - .30 * k, y + .30 * k)), 30))
        parts.append(part("RING FOOT", "hull", *H.arrays(H.side_prism([(x - .80 * k, z - .82 * k), (x + .42 * k, z - .82 * k), (x + 3.4 * k, z + .04 * k), (x + 3.4 * k, z + .13 * k), (x + .40 * k, z - .74 * k), (x - .80 * k, z - .74 * k)], y - .07 * k, y + .07 * k)), 30))
        parts += F.shaft((x + .10 * k, y, z + .01 * k), (x + 3.6 * k, y, z + .44 * k), .06 * k, ((.22, ((0, .20 * k, .62 * k), (0, -.20 * k, .62 * k))),))
        got, mv = F.rudder((x - .74 * k, y, z + .82 * k), 1.50 * k, .90 * k, .13 * k, "rudder_" + n)
        parts += got
        moves.update(mv)
        parts.append(cyl("RUDDER STOCK", "steel", (x - .74 * k, y, z + .80 * k), (x - .74 * k, y, max(top + .15, z + .95 * k)), .055 * k, 12))
    return Model(K.dressed(K.seen(parts)), moves=moves)


def _ring_rooms(v):
    return tuple((x - 1.6 * r / .655, x + 3.7 * r / .655, y - 1.24 * r, y + 1.24 * r, z - 1.28 * r, max(z + .95 * r / .655, top + .2)) for x, y, z, r, top in v.spots)


def _pick(i, label, options, group):
    return Field(i, label, tuple(Option(*q) for q in options), True, group)


SHIPS = (16, 20)
MODULES = (
    Hull("steel_work_hull", "Steel hull with a bulwark, a towing hook aft", _hull, form=lambda v: Work(v.length, v.beam, v.depth, v.draught), family="one", ships=SHIPS, weight=0,
         asks=("length", "beam", "depth", "draught", "name", "port", "busy"), size=lambda v: (v.length, v.beam, v.depth), extent=_extent, distant=_hull_far, limits=(94000, 40000, 3600),
         fields=(_pick("tyres", "Old tyres along her side", (("some", "Three a side"), ("none", "None", .5)), "Hull"), _pick("winches", "Winches for a barge", (("two", "Two"), ("none", "None", .5)), "Hull"),
                 _pick("people", "People on deck", (("crew", "At their work"), ("lift", "At a lift, clear of the hook", 0), ("none", "Nobody", .5)), "Hull"))),
    House("steel_wheelhouse", "Wheelhouse ahead of the middle, glass all round", _house, ships=SHIPS, weight=0, share=0, places=("middle",), size=lambda v: (HOUSE[1] - HOUSE[0], 2 * HOUSE[2], 3.4), rooms=_rooms,
          roof=lambda v: (0.0, 0.0, 0.0, 3.4), eye=lambda v: (1.6, 2.6), mass=lambda v: 7.5, high=lambda v: 1.9, distant=_house_far, limits=(80000, 34000, 3400),
          fields=(_pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .5)), "House"),)),
    Drive("ring_props", "Propellers in rings, rudders behind them", _rings, ships=SHIPS, weight=0, asks=("spots",), what="prop", count=lambda v: 2, rooms=_ring_rooms, mass=lambda v: .6 * len(v.spots), high=lambda v: .01, limits=(16000, 2600, 700)),
)
