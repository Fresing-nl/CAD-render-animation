"""The crew catamaran with two axe bows, 24 to 34 m (task 0892c): two very slender hulls whose stems stand upright and go deepest at the bow, one wide
flush foredeck over both, the cabin aft of it with a wheelhouse on top, engine casings beside it, low platforms at the sterns. Her hull with what is
fixed to it, and her house; made of ``boat_kit``'s pieces.

Sizes are written as on a drawing: ``f`` = metres from the stern, y to port, z over the water, for a boat of 26.8 x 10.5 m. ``Boat`` lays them out for
another length and beam: the house takes four tenths of what she grows, the foredeck the rest, and what repeats comes as often as it fits.
Pieces the two other boats of this kind of work use too are at the top (``Upright``, ``band``, ``wing``, ``crew``).
"""
import math
from dataclasses import replace

import manifold3d as m3
import numpy as np
from mathutils.kdtree import KDTree
from .. import boat_kit as K, fit as F, hull as H, shared as S
from ..boat_kit import box, by, cyl, light
from ..cabin import Ring, ccw, plate as wall_plate
from ..model import Model, Move
from ..ship_form import Area, Form, Water
from ..ship_forms import weigh
from ..ship_frame import Field, House, Hull, Number, Option, form, shifted
from ...vehicles import kit
from ...vehicles.kit import Part, part, rounded, tube

E = np.array


# --------------------------------------------------------------------------------------------- pieces for any boat
class Upright:
    """What another depth or draught does to a height: up to ``aft`` (the lowest deck) all gets taller or lower, what is above it keeps its size and goes along."""
    def __init__(self, depth, draught, aft, fore, bottom):
        self.aft, self.bottom, self.T = aft, bottom, draught
        self.k = (depth - fore + aft) / (aft + bottom)
        self.same = abs(self.k - 1) < 1e-6 and abs(draught - bottom) < 1e-6
        self.top = -draught + (aft + bottom) * self.k - aft

    def __call__(self, z):
        z = np.asarray(z, float)
        g = np.where(z < self.aft, -self.T + (z + self.bottom) * self.k, z + self.top)
        return g if g.ndim else float(g)

    def solid(self, M):
        return M if self.same else M.warp_batch(lambda P: np.column_stack([P[:, :2], self(P[:, 2])]))

    def parts(self, parts):
        if not self.same:
            for p in parts:
                low = p.V[:, 2] < self.aft
                p.V = np.column_stack([p.V[:, :2], self(p.V[:, 2])])
                N = np.array(p.N, float)
                N[low, 2] /= self.k
                p.N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        return parts

    def moves(self, moves):
        return {n: replace(q, at=(*q.at[:2], self(q.at[2]))) for n, q in moves.items()}


def stack(meshes):
    """Several (V, T) as one."""
    n, out = 0, []
    for V, T in meshes:
        out.append(np.asarray(T) + n)
        n += len(V)
    return np.concatenate([V for V, _ in meshes]), np.concatenate(out)


def band(c, k, i, outline, holes=(), mat="frame", d=.020, r=.10, name="GLASS BAND", d0=-.002):
    """A flat field of another colour on a wall of a ``House``, standing ``d`` proud, with openings: the dark band a cabin's windows stand in.
    ``outline`` and ``holes`` [(a, b)] in the wall's metres."""
    w = c.wall(k, i)
    n = by(6, 3, 1)
    cs = m3.CrossSection([ccw(rounded(E(outline, float), r, n) if r else E(outline, float))])
    for h in holes:
        cs = cs - m3.CrossSection([ccw(rounded(E(h, float), .09, by(4, 3, 1)))])
    c.bits.append(part(name, mat, *H.arrays(cs.extrude(d - d0).transform(np.stack([w.u, w.v, w.n, w.o + w.n * d0], 1))), 30))


def wing(name, mat, outline, holes, y, t=.08, cell=.45):
    """A plate that stands along her side and follows it: ``outline`` and ``holes`` as (x, z), ``y(x)`` = its outer face to port."""
    cs = m3.CrossSection([ccw(E(outline, float))])
    for h in holes:
        cs = cs - m3.CrossSection([ccw(h)])
    M = cs.extrude(t).transform(E([[1., 0, 0, 0], [0, 0, 1, -t], [0, 1, 0, 0]]))
    M = M.refine_to_length(by(cell, 1.2, 4))
    M = M.warp_batch(lambda P: np.column_stack([P[:, 0], P[:, 1] + y(P[:, 0]), P[:, 2]]))
    V, T = H.arrays(M)
    p = F.outward(part(name, mat, V, T, 30))
    return [p, p.mirrored()]


def rail(path, h=1.0, *more, **own):
    """The kit's guard rail in white, as crew boats have it."""
    return K.rail(path, h, *more, **{"mat": "white", **own})


def strip_on(w, z0, z1):
    """A level strip right across a wall, between two heights."""
    e = lambda z: (w.flat(w.at(0, z / w.h))[0], w.flat(w.at(1, z / w.h))[0])                          # noqa: E731
    (a, c), (d, g) = e(z0), e(z1)
    return [(a, z0), (c, z0), (g, z1), (d, z1)]


def crew(rows, busy, up, X, Y, parts):
    """People where nothing stands: rows of ((the places, the first free one is taken: (f, y, deck, turn)), pose, height, look)."""
    for places, pose, high, look in rows:
        for f, y, z, turn in places:
            p = (X(f), Y(y), z)
            if not any(q[0] - .35 < p[0] < q[1] + .35 and q[2] - .35 < p[1] < q[3] + .35 and q[4] < up(z) + 1.8 and q[5] > up(z) + .1 for q in busy):
                parts += K.person(p, turn, pose, "OFFSHORE", high, look)
                break


def pick(i, label, options, group):
    return Field(i, label, tuple(Option(*q) for q in options), True, group)


def cut(outline, x, up=False):
    """What of an outline lies aft of x (``up``: before it)."""
    s = 60 if up else -60
    got = (m3.CrossSection([ccw(E(outline, float))]) ^ m3.CrossSection([ccw([(x, -30), (x + s, -30), (x + s, 30), (x, 30)])])).to_polygons()
    return max(got, key=len)


def port_light(place, w=.62, h=.27):
    """An oval window in the side of a hull: a welded ring, dark glass a little behind it."""
    if light():
        return []
    n = by(9, 5, 2)
    a = rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], h * .49, n)
    P = [E(p) + E(q) * .012 for p, q in (place(*s) for s in a)]
    return [tube("PORT LIGHT RING", "hull", P, .026, by(8, 5, 4), closed=True), *K.patch(place, H.inset(a, .012), "glass", .004, "PORT LIGHT", .2)]


def grid(lines, m=64):
    """Long lines as ``boat_kit.shell`` lays them out: (lines, m stations, 3)."""
    u, out = np.linspace(0, 1, m), []
    for L in lines:
        L = E(L, float)
        t = (L[:, 0] - L[0, 0]) / (L[-1, 0] - L[0, 0])
        out.append(np.stack([H.curve(t, L[:, k], u) if len(L) > 2 else np.interp(u, t, L[:, k]) for k in range(3)], 1))
    return E(out)


def between(A, n):
    """More long lines between those of a ``grid``, on a round curve through them: ``n`` steps from one to the next. The same grid, closer."""
    k = len(A)
    s = np.concatenate([np.linspace(i, i + 1, n, endpoint=False) for i in range(k - 1)] + [[k - 1.0]])
    out = np.empty((len(s), *A.shape[1:]))
    for j in range(A.shape[1]):
        P = A[:, j]
        L = np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(P, axis=0), axis=1), 1e-6))]
        d = np.gradient(P, L, axis=0)                                                                  # (Hermite, a slope at every line)
        i = np.minimum(s.astype(int), k - 2)
        t, h = (s - i)[:, None], (L[i + 1] - L[i])[:, None]
        out[:, j] = (1 + 2 * t) * (1 - t) ** 2 * P[i] + t * (1 - t) ** 2 * h * d[i] + t * t * (3 - 2 * t) * P[i + 1] + t * t * (t - 1) * h * d[i + 1]
    return out


def skin_normals(parts, lines, spans, m=170, n=7):
    """The curved sides of a hull shaded as the smooth surface through her long lines, not triangle by triangle: ``spans`` = (from, to) by the lines' numbers,
    one for each stretch without a knuckle. Only what lies on that surface and looks nearly its way is changed."""
    if light():
        return parts
    trees = []
    for a, c in spans:
        A = between(grid(lines[a:c + 1], m), n) if c - a > 1 else np.concatenate([grid(lines[a:c + 1], m)[:1] * (1 - t) + grid(lines[a:c + 1], m)[1:] * t for t in np.linspace(0, 1, n)])
        N = np.cross(np.gradient(A, axis=1), np.gradient(A, axis=0)).reshape(-1, 3)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        P, t = A.reshape(-1, 3), KDTree(A.shape[0] * A.shape[1])
        for i, q in enumerate(P):
            t.insert(q, i)
        t.balance()
        trees.append((t, N))
    for p in parts:
        if p.mat != "hull":
            continue
        N = np.array(p.N, float)
        for i, (v, w) in enumerate(zip(p.V, N)):
            s, best = -1.0 if v[1] < 0 else 1.0, None
            for t, G in trees:
                got = t.find_n((v[0], abs(v[1]), v[2]), 4)
                if got[0][2] < .10:
                    k = E([1 / (d + 1e-4) for _q, _j, d in got])
                    g = G[[j for _q, j, _d in got]]
                    g = ((g * np.sign(g @ g[0])[:, None]) * k[:, None]).sum(0)
                    g = g / max(np.linalg.norm(g), 1e-12) * [1, s, 1]
                    c = float(g @ w)
                    if abs(c) > .90 and (best is None or abs(c) > best[0]):
                        best = abs(c), g * math.copysign(1, c)
            if best is not None:
                N[i] = best[1]
        p.N = N
    return parts


def turned_edge(path, inward, r=.022, mat="hull"):
    """The round bar on a bulwark's upper edge."""
    P = E(path, float) + E(inward, float) * r * .6
    return [tube("BULWARK CAP", mat, P, r, by(8, 6, 4))]


def ramp_ribs(P, Q, step=.42):
    """Cross bars on a slope to walk on, between two edges [(x, y, z)] of the same number of points."""
    if light():
        return []
    P, Q = E(P, float), E(Q, float)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    out = []
    for s in np.arange(step / 2, L[-1], step * by(1, 1, 3)):
        a, b = (E([np.interp(s, L, A[:, k]) for k in range(3)]) for A in (P, Q))
        out.append(tube("DECK RIB", "deck", [a, b], .012, 4, flat=.8))
    return K.boxed(out)


# --------------------------------------------------------------------------------------------- this boat
LENGTH, BEAM = 26.8, 10.5
AFT, FORE, BOTTOM = 2.55, 3.57, 2.20                       # the aft deck and the foredeck over the water; how deep her stems go
LOW = .89                                                  # the platforms at the sterns
FRONT, STERN, STEM = 14.90, 1.0, 26.0                      # the house's front; the transom over the platforms; the stems
HOUSE = (2.0, FRONT, 3.78)                                 # its after end, its front, half its breadth
CLIMB = 9.5                                                # where the side decks begin to rise to the foredeck
GROWS = .40                                                # the house's share of what she is longer
MID = 3.60                                                 # the middle of each hull

# the hull's long lines, one half of a section all the way round: (f, y, z)
LINES = (
    ((0, 0, FORE), (STEM, 0, FORE)),
    ((0, 5.14, FORE), (6, 5.20, FORE), (10.5, 5.17, FORE), (14.9, 4.98, FORE), (18, 4.70, FORE), (21, 4.36, FORE), (23.6, 4.02, FORE), (STEM, 3.74, FORE)),
    ((0, 5.18, 1.36), (6, 5.24, 1.37), (10.5, 5.20, 1.43), (14.9, 4.96, 1.60), (18.6, 4.55, 1.95), (22.4, 4.05, 2.42), (STEM, 3.68, 2.90)),
    ((0, 4.98, .02), (6, 4.98, .02), (11, 4.86, .02), (15, 4.58, .02), (19, 4.22, .02), (22.5, 3.91, .02), (24.8, 3.71, .02), (STEM, 3.625, .02)),
    ((0, 4.74, -.60), (5, 4.72, -.68), (10, 4.50, -.76), (16, 4.15, -.84), (22, 3.78, -.92), (STEM, 3.62, -1.0)),
    ((0, 4.150, -0.64), (3.6, 4.100, -0.77), (5.6, 3.960, -1.04), (8.6, 3.900, -1.38), (15, 3.840, -1.73), (20.5, 3.780, -1.98), (24.6, 3.715, -2.10), (25.7, 3.670, -2.09), (25.92, 3.620, -1.98)),
    ((0, MID, -.66), (3.6, MID, -.80), (5.6, MID, -1.12), (8.6, MID, -1.48), (15, MID, -1.84), (20.5, MID, -2.10), (24.6, MID, -2.20), (25.7, MID, -2.19), (25.92, MID, -2.08)),
    ((0, 3.050, -0.64), (3.6, 3.100, -0.77), (5.6, 3.240, -1.04), (8.6, 3.300, -1.38), (15, 3.360, -1.73), (20.5, 3.420, -1.98), (24.6, 3.485, -2.10), (25.7, 3.530, -2.09), (25.92, 3.580, -1.98)),
    ((0, 2.46, -.60), (5, 2.48, -.68), (10, 2.70, -.76), (16, 3.05, -.84), (22, 3.42, -.92), (STEM, 3.58, -1.0)),
    ((0, 2.26, .02), (6, 2.26, .02), (11, 2.38, .02), (15, 2.62, .02), (19, 2.98, .02), (22.5, 3.29, .02), (24.8, 3.49, .02), (STEM, 3.575, .02)),
    ((0, 2.10, .74), (6, 2.10, .74), (11, 2.20, .80), (15, 2.34, .92), (19, 2.56, 1.12), (22.5, 2.86, 1.36), (24.8, 3.10, 1.62), (STEM, 3.30, 1.86)),
    ((0, 1.99, .955), (6, 1.99, .955), (11, 2.07, 1.01), (15, 2.18, 1.17), (19, 2.36, 1.44), (22.5, 2.60, 1.76), (24.8, 2.83, 2.04), (STEM, 3.04, 2.27)),
    ((0, 1.82, 1.12), (6, 1.82, 1.12), (11, 1.88, 1.18), (15, 1.96, 1.36), (19, 2.06, 1.70), (22.5, 2.22, 2.08), (24.8, 2.44, 2.36), (STEM, 2.66, 2.56)),
    ((0, 1.36, 1.33), (6, 1.36, 1.33), (11, 1.38, 1.38), (15, 1.40, 1.56), (19, 1.42, 1.94), (22.5, 1.46, 2.38), (24.8, 1.52, 2.66), (STEM, 1.60, 2.80)),
    ((0, 0, 1.42), (6, 0, 1.42), (11, 0, 1.46), (15, 0, 1.66), (19, 0, 2.08), (22.5, 0, 2.62), (24.8, 0, 2.86), (STEM, 0, 2.90)),
)
#: the upper edge of the plate along her side: (f, z) over the aft deck, and of the one with openings beside the foredeck
SWEEP = ((5.75, AFT), (6.05, 2.60), (6.35, 2.80), (6.62, 3.12), (6.90, 3.42), (7.25, 3.555), (7.6, FORE))
ARCH = ((14.05, FORE), (14.36, 4.30), (14.62, 4.60), (15.05, 4.685), (16.6, 4.66), (18.4, 4.49), (20.4, 4.20), (22.4, 3.86), (23.7, 3.62))


class Boat:
    """Her numbers on another length and beam. ``own`` = the module's choices (``get``)."""
    def __init__(self, L=LENGTH, B=BEAM, own=None):
        self.L, self.B = float(L), float(B)
        self.more, self.wide = self.L - LENGTH, (self.B - BEAM) / 2
        self.house = GROWS * self.more
        self.get = (own or {}).get
        self.lines = [[self.p(*q) for q in self._more(line)] for line in LINES]

    @staticmethod
    def _more(line):
        """(points at the ends of what stretches, so that a line keeps its shape)"""
        if len(line) == 2:
            return line
        P = E(line, float)
        f = np.unique(np.r_[P[:, 0], 5.0, 13.0, FRONT, 22.0])
        return list(zip(f, H.curve(P[:, 0], P[:, 1], f), H.curve(P[:, 0], P[:, 2], f)))

    def X(self, f):
        f = np.asarray(f, float)
        g = f + self.house * np.clip((f - 5) / 8, 0, 1) + (self.more - self.house) * np.clip((f - FRONT) / (22 - FRONT), 0, 1)
        return g - self.L / 2 if g.ndim else float(g) - self.L / 2

    def f_at(self, x):
        f = np.linspace(0, STEM, 105)
        return float(np.interp(x, self.X(f), f))

    def Y(self, y):
        y = np.asarray(y, float)
        g = y + np.sign(y) * self.wide * np.clip(np.abs(y) / 2.0, 0, 1)
        return g if g.ndim else float(g)

    def p(self, f, y, z):
        return (self.X(f), self.Y(y), z)

    def on(self, k, f):
        """(y, z) of the hull's long line ``k`` at a place."""
        P = E(LINES[k], float)
        return self.Y(float(H.curve(P[:, 0], P[:, 1], [f])[0])), float(H.curve(P[:, 0], P[:, 2], [f])[0])

    def side(self, f, z):
        """Half her breadth at a height, on the outside."""
        q = E([self.on(k, f) for k in (4, 3, 2, 1)])
        return float(np.interp(z, q[:, 1], q[:, 0]))

    def edge(self, f):
        return self.on(1, f)[0]


class Cabin(Boat):
    """The house's own zero: the middle of its foot. Its breadth and its length change; ``W`` = the wheelhouse, which keeps its length and stands at the front."""
    def __init__(self, wide, long, own=None):
        super().__init__(LENGTH, BEAM + wide - 2 * HOUSE[2], own)
        self.house = long - (HOUSE[1] - HOUSE[0])
        self.half = long / 2

    def X(self, f):
        f = np.asarray(f, float)
        g = f - HOUSE[0] + getattr(self, "house", 0) * np.clip((f - 5) / 8, 0, 1) - getattr(self, "half", 0)
        return g if g.ndim else float(g)

    def W(self, f):
        return f - HOUSE[0] + self.house - self.half


def walk(f):
    """The height of the side deck."""
    return AFT + (FORE - AFT) * float(np.clip((f - CLIMB) / (FRONT - CLIMB), 0, 1))


def body(b):
    n, lines = by(4, 2, 1), b.lines
    if n > 1:                                                                                          # the arch between the hulls, round
        k = 8                                                                                          # (from under the water; the last one mirrored, so that it is level in the middle)
        A = grid(lines[k:], by(64, 30, 9) + 1)
        A = between(np.concatenate([A, A[-2:-1] * [1, -1, 1]]), n)[:(len(lines) - 1 - k) * n + 1]
        lines = [*lines[:k + 1], *(list(map(tuple, q)) for q in A[n:-1]), lines[-1]]                         # (no closer round the keel)
    M = K.shell(lines)
    X, big = b.X, 30
    # the aft deck and the side decks that climb to the foredeck; the plate along her side stays
    P = E(SWEEP)
    top = [(X(f), z) for f, z in P]
    well = H.side_prism([(-99, AFT), (X(CLIMB), AFT), (X(FRONT), FORE), (X(FRONT), 9), (-99, 9)], -big, big) + S.box((X(5), X(FRONT - .12)), (-b.Y(HOUSE[2]) + .1, b.Y(HOUSE[2]) - .1), (AFT, 9))
    f = np.unique(np.r_[P[0, 0], np.linspace(P[0, 0], FRONT + .3, by(26, 14, 5))])
    e = [(X(q), b.edge(q) - .075) for q in f]
    keep = H.prism([*e, (X(FRONT + .3), 99), (X(P[0, 0]), 99)], 0, 9) - H.side_prism([(X(P[0, 0]) - .1, AFT), *top, (X(FRONT) + 1, FORE), (X(FRONT) + 1, 12), (X(P[0, 0]) - .1, 12)], 0, 99)
    M = M - (well - keep - keep.mirror((0, 1, 0)))
    # the low platforms, the gap between the sterns
    M = M - S.box((-99, X(STERN)), (-big, big), (LOW, 9)) - S.box((-99, X(STERN)), (-b.Y(2.02), b.Y(2.02)), (.55, 9))
    return M


def hull(b, parts):
    X = b.X
    M = body(b)
    V, T = H.arrays(M)
    shown = M
    if not light():
        for s in (1, -1):                                                                          # the bow thrusters' tunnels
            shown = shown - m3.Manifold.cylinder(3, .27, .27, by(32, 18, 8)).rotate([90, 0, 0]).translate([X(22.6), s * b.Y(MID) + 1.5, -1.35])
    parts += S.hull_parts(shown, 2.0, 24)
    # the plate with openings beside the foredeck
    A = E(ARCH)
    f = np.unique(np.r_[A[:, 0], np.linspace(A[0, 0], A[-1, 0], by(40, 22, 8))])
    z = H.curve(A[:, 0], A[:, 1], f)
    shift = X(14.05) - 14.05
    fx = lambda v: np.where(v < FRONT, v + shift, X(v))                                              # noqa: E731
    line = [(float(fx(q)), float(h)) for q, h in zip(f, z)]
    outline = [(line[0][0], FORE - .06), *line, (line[-1][0], FORE - .06)]
    x0, x1 = X(14.95), X(21.6)
    n = max(4, int(round((x1 - x0) / 1.02)))
    at = lambda x: float(np.interp(x, [q[0] for q in line], [q[1] for q in line]))                    # noqa: E731
    holes = []
    for k in range(n):
        a, c = x0 + (x1 - x0) * k / n + .055, x0 + (x1 - x0) * (k + 1) / n - .055
        lean = .16 if k == 0 else 0
        P = [(a, FORE + .05), (c, FORE + .05), (c, at(c) - .13), (a - lean, at(a) - .13)]
        if min(P[2][1], P[3][1]) - FORE > .20 and not light():
            holes.append(rounded(P, .07, by(4, 2, 1)))
    parts += wing("BULWARK WING", "hull", outline, holes, lambda x: np.interp(x, X(f), [b.edge(q) for q in f]))
    # round bars on the free edges
    g = np.linspace(SWEEP[0][0], FRONT - .9, by(30, 18, 8))
    P = E(SWEEP)
    h = np.where(g > P[-1, 0], FORE, np.interp(g, P[:, 0], P[:, 1]))
    for s in (1, -1):
        parts += turned_edge([(X(q), s * b.edge(q), v + .01) for q, v in zip(g, h)], (0, -s, 0), .026)
        parts += turned_edge([(x, s * (float(np.interp(x, X(f), [b.edge(q) for q in f])) - .01), v + .005) for x, v in line], (0, -s, 0), .030)
        if not light():                                                                            # stays under the plate over the aft deck
            for q in np.linspace(X(7.4), X(13.9), max(3, int((X(13.9) - X(7.4)) / 1.05))):
                v = float(np.interp(q, X(g), g))
                z0 = walk(v)
                if FORE - z0 > .3:
                    parts += K.stay((q, s * (b.edge(v) - .075), z0), FORE - z0 - .03, .15, (0, -s, 0), 0)
    more = [(p.V, p.T) for p in parts if p.name == "BULWARK WING"]
    return V, T, F.tree_of(*stack([(V, T), *more]))


def fenders(b, parts):
    """Rubbing strips along her side, short slanting ones below, the big rubber at the bow, pads at the sterns."""
    X, two = b.X, F.both
    f = np.linspace(STERN, 16.7, by(26, 14, 6))
    parts += two(K.strip([(X(v), b.side(v, 2.50), 2.50) for v in f], .11, .13))
    low = lambda v: 1.14 + .20 * max(0, (v - 6) / 8.6) ** 1.6                                         # noqa: E731
    f = np.linspace(STERN, 14.5, by(22, 12, 5))
    parts += two(K.strip([(X(v), b.side(v, low(v)), low(v)) for v in f], .09, .11))
    if not light():
        n = max(4, int(round((X(13.0) - X(1.6)) / 3.0)))
        for x in np.linspace(X(2.3), X(11.9), n):
            v = float(np.interp(x, X(f), f))
            parts += two(K.strip([(X(v - t * .42), b.side(v - t * .42, q), q) for t, q in ((0, low(v) - .06), (.5, low(v) - .33), (1, low(v) - .60))], .07, .10, 9, out=(0, 1, 0), flats=None))
        parts += two(K.strip([(X(v), b.side(v, q), q) for v, q in ((15.0, 2.43), (14.72, 1.95), (14.45, 1.47), (14.2, 1.02), (13.95, .56))], .08, .11, 9, out=(0, 1, 0), flats=None))
        for z in (1.15, .36):                                                                          # bars on the stems
            parts += two(K.strip([(X(v), b.side(v, z), z) for v in (22.95, 23.8, 24.65)], .045, .045, 9, flats=None))
    half = b.Y(3.74)
    kind = b.get("fender")
    if kind == "tubes" and not light():
        parts += K.bow_tubes(X(STEM), half, 2.94, 3.60)
    else:
        n = max(5, int(round(2 * half / 1.25)) // 2 * 2 + 1)
        nose, in_ = .0 if kind == "blocks" else .10, half - .34
        if light():
            parts += K.bow_blocks(X(STEM), half, 2.95, 3.585, .62, nose, n)
        else:                                                                                            # (one block more at each end, taken out again: the kit rounds the last ones off, here the corner piece follows)
            parts += [replace(q, T=q.T[np.abs(q.V[q.T].mean(1)[:, 1]) < in_]) for q in K.bow_blocks(X(STEM), in_ * (n + 2) / n, 2.95, 3.585, .62, nose, n + 2) if q.name not in ("FENDER BACK", "FENDER SHELF")]
            parts += [box("FENDER BACK", "hull", (.05, 2 * half + .04, .695), (X(STEM) + .02, 0, 3.2675), .006), box("FENDER SHELF", "hull", (.26, 2 * half, .018), (X(STEM) + .12, 0, 2.925), .004)]
    if kind == "tubes":
        parts += two(K.strip([(X(v), b.side(v, 3.27), 3.27) for v in (23.0, 24.0, 25.0, 25.9)], .11, .50, 9, flats=None))
    else:
        parts += two([corner_rubber(b, half, 2.95, 3.585, .665)])
    for s in (1, -1):                                                                                  # round the platforms at the sterns
        y0, y1 = s * b.Y(2.04), s * b.Y(5.14)
        z = LOW - .10
        path = [(X(STERN) - .02, y1, z), (X(0) + .02, y1, z), (X(0) + .02, y0, z), (X(STERN) - .02, y0, z)]
        for a, c, o in ((path[0], path[1], (0, s, 0)), (path[1], path[2], (-1, 0, 0)), (path[2], path[3], (0, -s, 0))):
            parts += K.strip([a, c], .12, .18, 9, out=o, flats=None)


def corner_rubber(b, half, z0, z1, deep):
    """The bow fender goes on round her corner and a stretch aft along her side, where it gets thinner: one moulded piece to port."""
    X, n = b.X, by(12, 7, 3)
    x, thin = X(STEM), .17
    f = np.linspace(25.75, 23.0, by(8, 5, 3))
    y1 = b.side(25.9, 3.27)
    r = .50
    a = np.linspace(0, math.pi / 2, n)
    out = [(x + deep, half - .335), *zip(x + deep - r + r * np.cos(a), y1 + thin - r + r * np.sin(a)), (x - .12, y1 + thin), *((X(v), b.side(v, 3.27) + thin) for v in f), (X(22.9), b.side(22.9, 3.27) + .06)]
    ins = [(x + .02, half - .335), *zip(np.full(n, x + .01), np.linspace(half - .32, y1 - .02, n)), (x - .12, y1 - .02), *((X(v), b.side(v, 3.27) - .02) for v in f), (X(22.9), b.side(22.9, 3.27) - .02)]
    h, k = z1 - z0, by(6, 4, 2)
    rows = []
    for (x0, y0), (x2, y2) in zip(ins, out):                                                              # a section: back below, round to the front, two grooves, back above
        d = math.hypot(x2 - x0, y2 - y0)
        q = min(.17, .55 * d)
        g = [(d - q + q * math.sin(t), q - q * math.cos(t)) for t in np.linspace(0, math.pi / 2, k)]
        c = min(.03, .3 * d)
        slots = [] if light() else [(e, h * t + w) for t in (.30, .70) for e, w in ((d, -.022), (d - c, -.012), (d - c, .012), (d, .022))]
        S = [(0, 0), *g, *slots, *((u, h - w) for u, w in g[::-1]), (0, h)]
        rows.append([(x0 + (x2 - x0) * u / d, y0 + (y2 - y0) * u / d, z0 + w) for u, w in S])
    P = E(rows)
    m, j = P.shape[:2]
    T = [t for a in range(m - 1) for c in range(j) for e in [(c + 1) % j] for t in ((a * j + c, a * j + e, a * j + j + e), (a * j + c, a * j + j + e, a * j + j + c))]
    T += [(0, c + 1, c) for c in range(1, j - 1)] + [((m - 1) * j, (m - 1) * j + c, (m - 1) * j + c + 1) for c in range(1, j - 1)]
    return F.outward(part("BOW FENDER", "fender", P.reshape(-1, 3), E(T, int), 32))


def anchor(at, turn=0.0, k=1.0):
    """An anchor lashed down on the foredeck: shank, crown, two flukes bent up a little, its stock, two chocks under it, the first links of its chain."""
    n, t = by(8, 5, 3), .035
    out = [box("ANCHOR", "black", (1.10, .075, .055), (.0, 0, .135), .012), cyl("ANCHOR", "black", (.52, -.36, .115), (.52, .36, .115), .026, by(12, 8, 5)), box("ANCHOR", "black", (.20, .24, .10), (.50, 0, .125), .02)]
    for s in (-1, 1):
        P = [(.56, s * .10), (.50, s * .30), (-.16, s * .235), (.02, s * .10)]
        V, T = H.arrays(m3.CrossSection([ccw(rounded(E(P), .03, by(4, 2, 1)))]).extrude(t))
        out.append(part("ANCHOR", "black", V + E([0, 0, .15]) + np.column_stack([0 * V[:, 0], 0 * V[:, 0], .10 * np.clip(.5 - V[:, 0], 0, 1)]), T, 30))
    out += [tube("ANCHOR SHACKLE", "steel", F._soft([(-.53, -.05, .135), (-.66, -.05, .135), (-.66, .05, .135), (-.53, .05, .135)], .04), .014, n)]
    out += [box("ANCHOR CHOCK", "deck", (.09, .66, .10), (x, 0, .05), .012) for x in (-.34, .30)]
    if K.close():
        for q in range(5):                                                                                  # links lying to the hatch
            a = math.radians(20 * q)
            c = E([-.70 - .085 * q, -.012 * q * q, .03])
            L = [(c[0] + .055 * u * math.cos(a) - .024 * v * math.sin(a), c[1] + .055 * u * math.sin(a) + .024 * v * math.cos(a), c[2] + (.018 * v if q % 2 else 0)) for u, v in ((-1, -.6), (-.6, -1), (.6, -1), (1, -.6), (1, .6), (.6, 1), (-.6, 1), (-1, .6))]
            out.append(tube("ANCHOR CHAIN", "steel", L, .009, 5, closed=True))
    return F.turned([replace(q, V=q.V * k) for q in out], z=turn, t=at)


def decks(b, parts, moves):
    """What lies and stands on the decks."""
    X, Y, two = b.X, b.Y, F.both
    e = lambda v, d=.09: b.edge(v) - d                                                               # noqa: E731
    zb = FORE
    # the bow: a yellow step in the middle, rails on both sides of it
    gap = 1.15
    parts.append(box("STEP OVER", "signal", (.42, 2 * gap - .1, .012), (X(STEM) - .24, 0, zb + .007), .004))
    if not light():
        parts += [box("STEP OVER GRIT", "grit", (.055, 2 * gap - .3, .004), (X(STEM) - .24 + x, 0, zb + .015), .001, seg=0) for x in (-.14, -.05, .05, .14)]
    for s in (1, -1):
        parts += rail([(X(STEM) - .10, s * gap, zb), (X(STEM) - .10, s * e(25.9, .14), zb), *[(X(v), s * e(v, .14), zb) for v in (24.5, 23, 21.5, 19.9)]], 1.05, step=1.15)
        parts += [tube("STEP RAIL", "signal", F._soft([(X(STEM) - .10, s * gap, zb), (X(STEM) - .10, s * gap, zb + 1.42), (X(STEM) - .62, s * gap, zb + 1.42), (X(STEM) - .62, s * gap, zb)], .16), .026, by(12, 8, 5))]
        # over the plate beside the foredeck, along the side deck, round the aft deck
        parts += rail([(X(5.55), s * e(5.5, .13), AFT), (X(STERN) + .10, s * e(1.2, .13), AFT), (X(STERN) + .10, s * Y(3.92), AFT)], 1.02, step=1.1)
        parts += rail([(X(STERN) + .10, s * Y(2.98), AFT), (X(STERN) + .10, s * .75, AFT)], 1.02, step=1.1)
        lo = [(X(v), s * e(v, .035), FORE + .02) for v in np.linspace(7.7, 13.7, 6)]
        parts += _hand(lo, .30, by(1.3, 1.6, 2.6))
        parts += K.bitts((X(1.55), s * e(1.55, .42), AFT), 0) + K.bitts((X(24.9), s * e(24.9, .48), zb), 90, .92) + K.bitts((X(17.2), s * e(17.2, .42), zb), 0, .92)
        parts += K.fairlead((X(3.0), s * e(3.0, .10), AFT), 0) + K.fairlead((X(24.0), s * e(24.0, .10), zb), 0)
        parts += K.manhole((X(16.2), s * Y(3.55), zb), mat="deck") + K.manhole((X(22.4), s * Y(2.9), zb), mat="deck", turn=60)
        parts += K.hatch((X(23.3), s * Y(2.15), zb), .78, .74, .12, 0, "deck", "deck")
        parts += K.hydrant((X(15.35), s * e(15.35, .32), zb), -90 * s)
        parts += K.cabinet((X(18.4), s * (e(18.4, .10)), zb + .42), (0, -s, 0), .55, .55, .18)
        # down to the platform at the stern
        parts += K.stairs((X(.16), s * Y(3.45), LOW), (X(STERN) + .04, s * Y(3.45), AFT), .74, 6)
        parts += K.grating([(X(.06), s * Y(4.0)), (X(STERN) - .06, s * Y(4.0)), (X(STERN) - .06, s * Y(4.98)), (X(.06), s * Y(4.98))][::s], LOW + .012, .045, mat="steel")
        # the slope of the side deck
        P = [(X(v), s * (Y(HOUSE[2]) + .06), walk(v) + .008) for v in np.linspace(CLIMB + .1, FRONT - .1, 5)]
        parts += ramp_ribs(P, [(x, s * e(float(np.interp(x, [X(CLIMB), X(FRONT)], [CLIMB, FRONT])), .14), z) for x, _y, z in P])
    parts += [q for s in (1, -1) for q in ladder_in(b, 3.95, s)]
    xs = np.linspace(X(16.0), X(22.0), max(3, int(round((X(22.0) - X(16.0)) / 1.9)) + 1))
    for x in xs:
        for y in (-Y(2.75), -Y(1.0), Y(1.0), Y(2.75)):
            parts += K.pad((x, y, zb))
    # yellow lines round the place for cargo
    if not light():
        a, c, w = X(15.75), X(22.25), Y(3.15)
        for p, q in (((a, -w), (c, -w)), ((c, -w), (c, w)), ((c, w), (a, w)), ((a, w), (a, -w))):
            L = E([abs(q[0] - p[0]) + .08, abs(q[1] - p[1]) + .08])
            parts.append(box("DECK LINE", "signal", (L[0], L[1], .004), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, zb + .003), .001, seg=0))
    parts += [box("HOUSE SILL BAR", "hull", (.012, 2 * Y(3.7), .05), (X(FRONT) + .03, 0, zb + .014), .002)] if not light() else []
    # engine casings beside the after house: a round-backed box each, a door, a grille, the exhaust
    for s in (1, -1):
        parts += casing(b, s, moves)
    parts += _davit(b, moves)
    if light():
        return
    parts += K.buoy((X(STERN) + .04, Y(4.55), AFT + .62), (-1, 0, 0)) + K.buoy((X(5.0), -b.edge(5.0) + .10, AFT + .62), (0, -1, 0))
    parts += K.buoy((X(24.3), -(e(24.3, .20)), zb + .66), (0, -1, 0)) + K.buoy((X(25.35), e(25.35, .20), zb + .66), (0, 1, 0)) + anchor((X(23.75), e(23.75, .98), zb), 174, 1.0)
    parts += K.coil((X(24.0), Y(1.0), zb), .33, 6, .036, "rope_new", 3) + K.coil((X(1.9), Y(1.3), AFT), .28, 5, .03, "rope", 4) + K.coil((X(15.9), -Y(3.85), zb), .24, 7, .024, "rubber", 6)
    parts += [q.moved(t=(X(15.9), Y(2.2), zb)) for q in K.mats()]


def _hand(low, h, step):
    """A hand rail over a bulwark's edge, on short posts."""
    P = E(low, float)
    line = np.concatenate([[P[0]], P + [0, 0, h], [P[-1]]])
    out = [tube("RAIL TOP", "white", F._soft(line, .12), .021, by(9, 6, 4))]
    Q, _ = F.along(P, step)
    return K.boxed(out + [tube("RAIL POST", "white", [q, q + [0, 0, h]], .018, by(8, 5, 4)) for q in Q[1:-1]])


def ladder_in(b, f, s):
    """Where someone is got out of the water: a ladder that stands off her side."""
    x, z1 = b.X(f), 2.40
    if light():
        return []
    y = lambda z: s * (b.side(f, z) + .10)                                                            # noqa: E731
    zs = np.linspace(.12, z1, by(8, 5, 2))
    out = [tube("RESCUE LADDER", "signal", [(x + u, y(z), z) for z in zs], .019, by(8, 5, 4)) for u in (-.21, .21)]
    out += [tube("RESCUE LADDER", "signal", [(x - .21, y(z), z), (x + .21, y(z), z)], .014, by(6, 4, 3)) for z in np.arange(.22, z1, .28)]
    return K.boxed(out)


def casing(b, s, moves):
    """An engine room's casing: the way down and the air in."""
    X, Y = b.X, b.Y
    y0, y1 = Y(3.02), Y(4.42)
    x0, x1 = X(2.15), X(4.75)
    a = np.linspace(0, 1, by(12, 7, 4))
    back = [(x0 + (x1 - x0) * (.10 + .90 * math.sin(t * math.pi / 2)), 4.92 + 1.08 * math.cos(t * math.pi / 2)) for t in a]                       # its front comes down round
    foot = H.prism(rounded([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], .10, by(5, 3, 1)), 0, 9)
    M = H.side_prism([(x0, AFT - .02), (x1, AFT - .02), (x1, 4.80), *back[::-1], (x0 + .05, 6.0), (x0, 5.95)], y0, y1) ^ foot
    parts = [part("HOUSE CASING", "house", *H.arrays(M - H.prism([(-99, y0 - 1), (99, y0 - 1), (99, y1 + 1), (-99, y1 + 1)], 4.92, 9)), 28)]
    out = lambda d: [(x0 - d, y0 - d), (x1 + d, y0 - d), (x1 + d, y1 + d), (x0 - d, y1 + d)]                # noqa: E731
    lid = H.side_prism([(x0 - .02, 4.90), (x1 + .02, 4.90), *[(x + .02, z + .02) for x, z in back[::-1]], (x0 + .05, 6.02), (x0 - .02, 5.97)], y0 - .02, y1 + .02) ^ H.prism(rounded(out(.02), .11, by(5, 3, 1)), 0, 9)
    parts.append(part("CASING LID", "funnel", *H.arrays(lid), 28))                                      # its upper half in the second colour
    aft = K.House([Ring(0, ((0, 0), (1, 0), (1, 1), (0, 1))), Ring(1, ((0, 0), (1, 0), (1, 1), (0, 1)))], .01, .02)
    w = K.face((x0, y1, AFT), (0, -1, 0), (0, 0, 1), y1 - y0, 3.5)
    n = "door_engine_" + "ps"[s < 0]
    aft.leaf(w, None, .70, .22, .74, 1.80, n, left=s > 0, window=None, title="Door to the engine room")
    if light():
        # Keep the moving leaf through the fine-detail filter.
        parts += [replace(p, name="ENGINE DOOR") for p in aft.bits]
    else:
        side = K.face((x1, y1, AFT), (-1, 0, 0), (0, 0, 1), x1 - x0, 3.4)
        bits = [q for q in aft.bits] + K.louvre(side, .55, 1.95, 1.05, .78) + K.louvre(w, .22, 2.62, .96, .50) + K.wall_lamp(w, .70, 2.28, .08) + K.drip(w, .24, 1.16, 2.13)
        bits += K.sign(w, .22, 1.35, .15, .15, "signal", "black") + K.sign(side, 1.95, 1.4, .16, .16, "green", "white")
        parts += K.boxed(bits)
    m = aft.moves[n]
    if s < 0:
        parts = [p.mirrored() for p in parts]
        m = replace(m, at=(m.at[0], -m.at[1], m.at[2]), lo=0.0, hi=110.0) if m.lo < 0 else replace(m, at=(m.at[0], -m.at[1], m.at[2]), lo=-110.0, hi=0.0)
    moves[n] = m
    if not light():
        parts.append(tube("EXHAUST", "steel", F._soft([(x0 + .60, s * (y0 + .35), 5.4), (x0 + .60, s * (y0 + .35), 6.12), (x0 + .25, s * (y0 + .35), 6.32)], .22), .095, by(14, 9, 5)))
    return parts


def _davit(b, moves):
    """A small davit to get someone out of the water, aft to starboard."""
    x, y = b.X(5.05), -(b.edge(5) - .42)
    n = by(12, 8, 5)
    moves["mob"] = Move((x, y, AFT), (0, 0, 1), title="Rescue davit")
    return [cyl("DAVIT FOOT", "hull", (x, y, AFT), (x, y, AFT + .55), .085, bevel=.01), tube("DAVIT", "signal", F._soft([(x, y, AFT + .3), (x, y, AFT + 1.95), (x + .85, y, AFT + 2.35)], .3), .045, n, "mob"),
            box("DAVIT WINCH", "black", (.20, .16, .20), (x - .11, y, AFT + 1.05), .03, "mob"), tube("DAVIT WIRE", "steel", [(x - .10, y, AFT + 1.1), (x + .02, y, AFT + 2.05), (x + .80, y, AFT + 2.37), (x + .83, y, AFT + 1.75)], .005, 5, "mob"),
            cyl("DAVIT HOOK", "signal", (x + .83, y, AFT + 1.60), (x + .83, y, AFT + 1.76), .035, None, "mob")]


def cabin(b, name, parts, moves):
    """The cabin on the main deck: a dark band of windows right round its front half, a slanting white corner behind it."""
    X, Y, W = b.X, b.Y, b.W
    hw = Y(HOUSE[2])
    low = [(X(FRONT), hw - .52), (X(FRONT) - .42, hw), (X(5.0), hw), (X(5.0), Y(2.62)), (X(2.0), Y(2.62))]
    top = [(X(FRONT) - .66, hw - .52), (X(FRONT) - 1.02, hw), (X(5.0), hw), (X(5.0), Y(2.62)), (X(2.0), Y(2.62))]
    c = K.House([Ring(AFT - .02, tuple(K.mirrored(low))), Ring(5.23, tuple(K.mirrored(top)))], .06, .07)
    z = lambda v: v - AFT + .02                                                                      # noqa: E731
    f0 = X(FRONT) - .42
    side = c.wall(0, 1).w
    z0, z1 = z(3.60), z(4.98)
    lean = .60 / z(5.23)                                                                                 # how much the front edge goes back per metre
    for i, s in ((1, 1), (7, -1)):
        q = lambda x, h=0.0: f0 - x if s > 0 else side - (f0 - x)                                   # noqa: E731, B023   (metres along the wall of a place)
        fore = lambda h: f0 - lean * h - .03                                                         # noqa: E731
        aft0, aft1 = X(6.95), X(7.75)
        out = [(q(fore(z0)), z0), (q(fore(z1)), z1), (q(aft1), z1), (q(aft0), z0)]
        door = X(8.42)
        x0, x1 = X(9.15), fore(z1) - .10
        n = max(3, int(round((x1 - x0) / 1.28)))
        g = .085
        w = (x1 - x0 - (n - 1) * g) / n
        holes = []
        for k in range(n):
            a, d = x0 + k * (w + g), x0 + k * (w + g) + w
            more = (fore(z0 + .08) - fore(z1 - .08)) if k == n - 1 else 0                               # the last one follows the front's lean
            P = [(q(a), z0 + .10), (q(d + more), z0 + .10), (q(d), z1 - .10), (q(a), z1 - .10)]
            c_ = _pane(c, 0, i, P)
            holes.append(c_)
        band(c, 0, i, out, holes, r=.10)
        c.leaf(0, i, q(door), z(walk(8.42)) + .16, .74, 1.86, f"door_side_{'p' if s > 0 else 's'}", left=s > 0, title="Side door")
        c.bits += K.drip(c.wall(0, i), min(q(door - .46), q(door + .46)), max(q(door - .46), q(door + .46)), z(4.80))
        c.bits += K.wall_lamp(c.wall(0, i), q(X(6.55)), z(4.72), .085) + K.sign(c.wall(0, i), q(X(7.62)), z(3.98), .15, .15, "green", "white") + K.extinguisher(c.wall(0, i), q(X(6.4)), z(3.0))
        a0, a1 = sorted((q(X(5.45)), q(X(6.15))))
        c.bits += K.louvre(c.wall(0, i), a0, z(3.95), a1 - a0, .85) + K.grab(c.wall(0, i), *sorted((q(X(5.3)), q(X(7.7)))), z(3.45))
    # the corners and the front
    for i in (0, 8):
        w = c.wall(0, i)
        P = [(.05, z0 + .10), (w.w - .05, z0 + .10), (w.w - .05, z1 - .10), (.05, z1 - .10)]
        band(c, 0, i, strip_on(w, z0, z1), [_pane(c, 0, i, _follow(w, P))], r=0)
    w = c.wall(0, 9)
    m, n = w.w / 2, max(2, int(round((w.w / 2 - .55) / 1.35)))
    holes = []
    for s in (-1, 1):
        a, d = .56, m - .10
        g = .09
        k0 = (d - a - (n - 1) * g) / n
        for k in range(n):
            u0, u1 = m + s * (a + k * (k0 + g)), m + s * (a + k * (k0 + g) + k0)
            holes.append(_pane(c, 0, 9, [(min(u0, u1), z0 + .10), (max(u0, u1), z0 + .10), (max(u0, u1), z1 - .10), (min(u0, u1), z1 - .10)]))
    door = [(m - .46, z0 - .02), (m + .46, z0 - .02), (m + .46, z1 + .02), (m - .46, z1 + .02)]
    band(c, 0, 9, strip_on(w, z0, z1), [*holes, door], r=0)
    c.leaf(0, 9, m, z(FORE) + .16, .78, 1.62, "door_fore", title="Door to the foredeck", window=(.48, .88))
    # the after house: a door, a small window, its walls
    w = c.wall(0, 4)
    m = w.w / 2
    c.leaf(0, 4, m - .30, z(AFT) + .18, .76, 1.84, "door_aft_house", title="Door aft", window=(.58, .88))
    c.pane(0, 4, m + .55, z(3.75), m + 1.25, z(4.42))
    c.pane(0, 4, m - 1.75, z(3.75), m - 1.05, z(4.42))
    for i, left in ((3, 1), (5, 0)):
        v = c.wall(0, i)
        c.bits += K.pipe([v.space(E([v.w * (.25 if left else .75), h]), .05) for h in (z(5.1), z(AFT) + .03)], .028)
    if not light():
        c.bits += K.drip(w, m - .78, m + .18, z(4.73)) + K.wall_lamp(w, m - .30, z(4.92), .095) + K.hose_reel(w, m + 1.55, z(3.10)) + K.extinguisher(w, m - 1.40, z(2.72))
        c.bits += K.wall_box(w, m + .42, z(3.20), .22, .30, .11, "louvre", "signal", z(5.0)) + K.wall_box(w, m - 1.95, z(3.35), .30, .40, .14, "louvre", "red", z(5.0)) + K.sign(w, m + .30, z(3.62), .16, .16, "green", "white")
        v = c.wall(0, 9)
        for s in (-1, 1):
            c.bits += K.wall_lamp(v, v.w / 2 + s * (v.w / 2 - .30), z(5.10), .080)
        c.bits += K.drip(v, v.w / 2 - .52, v.w / 2 + .52, z(5.03))
    c.corner_beads(0, (0, 8, 9))
    got = c.parts()
    moves.update(c.moves)
    parts += got
    # the edge of the deck above
    P = K.ring_out([(X(FRONT) - 1.0, hw), (X(5.0), hw), (X(5.0), Y(2.62)), (X(2.0), Y(2.62)), (X(2.0), -Y(2.62)), (X(5.0), -Y(2.62)), (X(5.0), -hw), (X(FRONT) - 1.0, -hw)], .07)
    parts.append(part("HOUSE EDGE", "house", *H.arrays(H.prism(P, 5.20, 5.28)), 30))
    parts.append(part("HOUSE DECK", "deck", *H.arrays(H.prism(H.inset(P, .10), 5.27, 5.292)), 30))
    if light():
        return
    # inside: floor, ceiling, seats in rows, a wall behind them
    L = (X(FRONT) - .75) - X(5.2)
    parts += [box("CABIN FLOOR", "lining", (L, 2 * hw - .2, .05), (X(5.2) + L / 2, 0, AFT + .06), 0), part("CABIN CEILING", "ceiling", *H.arrays(H.prism(H.inset(c.rings[1].outline, .18), 5.06, 5.09)), 30)]
    n = int(b.get("seats"))
    rows = max(3, int((X(13.55) - X(9.7)) / .92) + 1)
    at = [(X(13.55) - .92 * r, s * Y(y)) for r in range(rows) for y in (3.28, 2.70, 1.45, .87) for s in (1, -1)][:n]
    for x, y in at:
        parts += K.chair((x, y, AFT + .52), 0, .92, base=False)
        if K.close():
            parts.append(box("CHAIR FOOT", "rubber", (.30, .26, .42), (x, y, AFT + .32), 0, seg=0))
    parts.append(box("BULKHEAD", "lining", (.05, 2 * hw - .2, 2.3), (X(8.95), 0, 3.75), 0))


def _follow(w, P):
    """Points of a wall moved so that they keep their place beside its leaning edges."""
    out = []
    for a, b in P:
        l, r = w.flat(w.at(0, b / w.h))[0], w.flat(w.at(1, b / w.h))[0]
        out.append((l + a, b) if a < w.w / 2 else (r - (w.w - a), b))
    return out


def _pane(c, k, i, P):
    """A window from four corners of its own in a wall that has a band on it: its frame stands proud of the band. -> its outline"""
    w = c.wall(k, i)
    P = ccw(E(P, float))
    if light():
        c.bits.append(Part("PANE", "glass", w.space(P, .024), np.asarray(m3.triangulate([P]), int), np.repeat(w.n[None], len(P), 0)))
        return P
    n = by(4, 3, 1)
    rr = lambda d: m3.CrossSection([ccw(rounded(H.inset(P, d) if d else P, max(.09 - d, .012), n))])      # noqa: E731
    put = lambda cs, d0, d1: H.arrays(cs.extrude(d1 - d0).transform(np.stack([w.u, w.v, w.n, w.o + w.n * d0], 1)))     # noqa: E731
    c.opening(w, ccw(rounded(P, .09, n)))
    c.bits.append(part("WINDOW FRAME", "frame", *put(rr(-.045) - rr(.004), -.02, .034), 30))
    if K.close():
        c.bits.append(part("WINDOW RUBBER", "rubber", *put(rr(-.002) - rr(.018), -.022, .012), 30))
    g = ccw(rr(.010).to_polygons()[0])
    c.bits.append(Part("PANE", "glass", w.space(g, -.004), np.asarray(m3.triangulate([g]), int), np.repeat(w.n[None], len(g), 0)))
    return P


def wheelhouse(b, parts, moves):
    """The wheelhouse: a white shoulder that rises from the cabin, a band of leaning glass, a flat roof with a slanting edge."""
    W, Y = b.W, b.Y
    m = lambda *q: tuple(K.mirrored([(W(f), Y(y)) for f, y in q]))                                    # noqa: E731
    c = K.House([Ring(5.19, m((14.62, 3.22), (14.12, 3.86), (8.10, 3.86), (7.55, 3.40))), Ring(5.46, m((14.62, 3.16), (14.10, 3.80), (8.24, 3.80), (7.74, 3.34))),
                 Ring(5.84, m((14.22, 1.84), (12.78, 2.80), (8.92, 2.80), (8.42, 2.34))), Ring(7.34, m((15.06, 2.00), (13.36, 3.08), (9.32, 3.08), (8.86, 2.60)))], .06, .07, bands={2: "frame"})
    c.drop = .16
    lo, hi = .10, c.wall(2, 7).h - .10
    kw = dict(rim=.045, r=.10, stand=.018)
    n = max(3, int(round(c.wall(2, 7).w / 1.45)))
    c.panes(2, 7, n, lo, hi, .07, .10, **kw)
    for i in (0, 6):
        c.panes(2, i, 1, lo, hi, .08, **kw)
    sill = .52
    n = 3
    for i in (1, 5):
        c.panes(2, i, n, sill, c.wall(2, i).h - .10, .08, .10, **kw)
    for i in (2, 4):
        c.panes(2, i, 1, sill, c.wall(2, i).h - .10, .10, **kw)
    # the way out aft: a door in its own upright casing
    x = W(8.30)
    c.extra.append(S.box((x, W(9.3)), (-.52, .52), (5.21, 7.33)))
    q = K.face((x, .52, 5.21), (0, -1, 0), (0, 0, 1), 1.04, 2.12)
    c.leaf(q, None, .52, .22, .72, 1.78, "door_bridge", title="Wheelhouse door", low=True)
    w = c.wall(2, 3)
    for s in (-1, 1):
        a = w.w / 2 + s * (.62 + (w.w / 2 - .62) / 2)
        d = (w.w / 2 - .62) / 2 - .10
        c.pane(2, 3, a - d, sill, a + d, w.h - .10, **kw)
    if not light():                                                                                    # white plate up to the side windows' sill
        for i in (1, 5, 2, 4, 3):
            w = c.wall(2, i)
            if i == 3:
                for a0, a1 in ((-.02, w.w / 2 - .52), (w.w / 2 + .52, w.w + .02)):
                    c.bits.append(wall_plate("HOUSE SILL", "house", w, [(a0, -.01), (a1, -.01), (a1, sill - .07), (a0, sill - .07)], -.002, .012))
                continue
            c.bits.append(wall_plate("HOUSE SILL", "house", w, strip_on(w, -.01, sill - .07), -.002, .012))
            c.bits.append(wall_plate("HOUSE SILL", "house", w, strip_on(w, sill - .085, sill - .060), .0, .036))
        w = c.wall(2, 7)
        for v in (w, c.wall(2, 0), c.wall(2, 6)):
            c.bits.append(wall_plate("HOUSE SILL", "house", v, strip_on(v, -.004, .018), .0, .030))
        n = max(3, int(round(w.w / 1.45)))
        for k in range(n):                                                                               # wipers
            p0, g = .07 + k * (w.w - .14) / n, (w.w - .14) / n
            t = -1 if k == n - 1 else 1
            u = p0 + g * (.28 if t > 0 else .72)
            c.bits += K.wiper(w, (u, .05), (u + t * .08, .34), (u + t * .34, 1.15))
        for i, sgn in ((0, 1), (6, -1)):
            v = c.wall(2, i)
            c.bits += K.wiper(v, (v.w * .5, .05), (v.w * .5 + sgn * .12, .32), (v.w * .5 + sgn * .36, 1.05))
        # a long field in the second colour on the shoulder, in a raised frame
        for i in (1, 5):
            v = c.wall(1, i)
            c.bits.append(wall_plate("SHOULDER FIELD", "funnel", v, rounded(_way(v, i, ((.55, .20), (4.55, .20), (4.3, .80), (1.25, .80))), .06, by(5, 3, 1)), -.002, .010))
            edge = rounded(_way(v, i, ((.50, .16), (4.62, .16), (4.36, .84), (1.20, .84))), .09, by(5, 3, 1))
            c.bits.append(tube("HOUSE MOULDING", "house", [v.space(e, .006) for e in edge], .016, by(7, 5, 4), closed=True))
            v = c.wall(2, i)
            L = [v.space(E([t, sill - .20]), d) for t, d in ((.35, 0), (.35, .09), (v.w - .35, .09), (v.w - .35, 0))]
            c.bits += [tube("GRAB RAIL", "railing", F._soft(L, .04), .015, by(8, 6, 4))]
    c.corner_beads(0)
    parts += c.parts()
    moves.update(c.moves)
    # the roof
    T = c.rings[3].outline
    if not light():
        parts += [part("BRIDGE FLOOR", "lining", *H.arrays(H.prism(H.inset(c.rings[2].outline, .16), 5.40, 5.43)), 30), part("BRIDGE CEILING", "ceiling", *H.arrays(H.prism(H.inset(T, .14), 7.24, 7.27)), 30)]
    roof = K.House([Ring(7.335, tuple(K.ring_out(T, .03))), Ring(7.375, tuple(K.ring_out(T, .22))), Ring(7.575, tuple(K.ring_out(T, .12))), Ring(7.600, tuple(K.ring_out(T, .07)))], .05)
    V, t = H.arrays(roof._solid())
    nn = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]])
    nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
    z = V[t].mean(1)[:, 2]
    edge = (z > 7.36) & (z < 7.585) & (np.abs(nn[:, 2]) < .8)
    parts += [Part("ROOF EDGE", "trim", *kit.auto_smooth(V, t[edge], 24)), Part("ROOF", "house", *kit.auto_smooth(V, t[~edge], 24))]
    crown = K.House([Ring(7.59, tuple(K.ring_out(T, .02))), Ring(7.80, tuple((x if x < W(11) else x - .55, y) for x, y in K.ring_out(T, -.70)))], .25)
    parts.append(part("ROOF", "house", *H.arrays(crown._solid()), 12))
    if light():
        return
    parts.append(tube("ROOF GUTTER", "house", [(*p, 7.592) for p in K.ring_out(T, .09)], .016, 6, closed=True))
    # inside
    z = 5.44
    parts += K.console(W(14.05), 0, z, 2.7, .62, 5, .84)
    for s in (1, -1):
        parts.append(box("CONSOLE", "console", (.42, .8, .72), (W(13.25), s * Y(1.85), z + .36), .03))
        parts += K.chair((W(12.55), s * .98, z), 0)
    parts += K.chair((W(12.55), 0, z), 0)
    parts += [box("CONSOLE", "console", (.55, .30, .68), (W(12.62), s * .50, z + .34), .03) for s in (1, -1)]
    parts += [box("CHART TABLE", "lining", (.75, 1.6, .95), (W(10.2), .35, z + .475), .02), box("LOCKER", "lining", (1.4, .5, 1.0), (W(10.2), -Y(2.3), z + .5), .02), box("OVERHEAD PANEL", "console", (.30, 2.6, .20), (W(14.2), 0, 7.12), .03)]


def _way(v, i, P):
    """Points given from a side wall's after end, in the metres of the wall (to starboard it is seen the other way round)."""
    return [((v.w - a) if i == 1 else a, h * v.h) for a, h in P]


def roof_gear(b, parts, moves, lamps):
    """On the wheelhouse roof and the deck behind it."""
    W, X, Y, r = b.W, b.X, b.Y, 7.80
    tall = b.get("mast") != "short"
    # the mast: a raked foot, a post, shelves with the radars one over the other
    x = W(10.45)
    high = 1.55
    parts += K.pylon((x, 0, r - .03), high, 1.35, .52, .46, .30, -.42)
    top, mx = r - .03 + high, x - .42
    up = 2.35 if tall else 1.35
    parts += [part("MAST", "house", *H.arrays(m3.Manifold.hull_points(E([(mx + sx * w * .5, sy * w * .42, z_) for z_, w in ((top - .05, .34), (top + up, .20)) for sx in (-1, 1) for sy in (-1, 1)]))), 25)]
    parts += K.shelf((mx + .62, 0, top - .05), .95, .46) + K.shelf((mx + .48, 0, top + 1.0), .82, .36)
    parts += K.shelf((mx, 0, top + up), .55, 1.3, brace=False)
    got, mv = K.radar((mx + .78, 0, top - .04), 1.35, "radar", 25)
    parts += got
    moves.update(mv)
    if tall:
        got, mv = K.radar((mx + .62, 0, top + 1.01), 1.05, "radar_2", -40)
        parts += got
        moves.update(mv)
    pole = 1.0
    parts += [tube("MAST POLE", "house", [(mx, 0, top + up - .02), (mx, 0, top + up + pole)], [.040, .028], by(12, 9, 5))]
    parts += [tube("MAST YARD", "house", [(mx, -.62, top + up * .72), (mx, .62, top + up * .72)], .020, by(9, 6, 4))]
    parts += K.dome((W(12.6), Y(1.35), r - .08), .30, .66) + K.dome((W(12.2), -Y(1.75), r - .06), .19, .40, .08) + K.dome((W(9.6), Y(1.9), r - .06), .22, .46, .08)
    for s in (1, -1):
        parts += K.whip((X(2.35), s * Y(2.35), 6.28), 7.6 if s > 0 else 5.4, (-1.1, s * .12), .020)
        parts += K.whip((W(9.4), s * Y(2.4), r - .10), 1.9, (-.05, 0), .009) if not light() else []
    if not light():
        for s in (1, -1):
            parts += [tube("AERIAL POST", "house", [(X(2.35), s * Y(2.35), 5.28), (X(2.35), s * Y(2.35), 6.30)], .030, by(8, 6, 4))]
            parts += K.mushroom((mx, s * .52, top + up)) + K.mushroom((mx, s * .60, top + up * .72 + .01), .06, .10)
        parts += K.wind_vane((mx, -.25, top + up + .01)) + K.camera((mx + .85, .14, top - .16)) + K.camera((W(14.7), Y(1.4), 7.62), 20) + K.camera((W(8.6), -Y(1.9), 7.62), 180)
        parts += F.horn((W(13.6), -Y(.9), r - .04)) + F.horn((W(13.6), -Y(.7), r - .04)) + K.cooler((X(5.9), Y(2.35), 5.29), 180) + K.hatch((W(12.9), 0, 7.74), .72, .72, .08, 0, "house", "frame")
        for k in range(by(4, 2, 0)):                                                                        # cables down the mast and along the roof
            y = -.03 + .02 * k
            parts.append(tube("CABLE", "black", [(mx - .19, y, top + 1.9 - .45 * k), (mx - .20, y, top + .05), (mx - .29, y, top - .05), (x - .74, y, r + .05), (x - 1.15, y * 3 + .1 * k, r - .06)], .008, 5))
        parts += [box("CABLE TRAY", "steel", (.09, Y(1.3) * 2, .03), (W(9.1), 0, r - .05), .004), box("JUNCTION BOX", "house", (.22, .30, .18), (W(9.35), .42, r + .02), .02)]
        parts += [box("DECK BOX", "white", (.62, 1.5, .62), (X(3.1), -Y(1.2), 5.60), .03), box("DECK BOX LID", "white", (.66, 1.54, .05), (X(3.1), -Y(1.2), 5.93), .015)]
    # rails round the deck behind the wheelhouse, rafts in the openings of it, the ladder up
    e, o = Y(2.62) - .02, Y(HOUSE[2]) - .02
    z = 5.285
    parts += rail([(X(4.85), e, z), (X(2.06), e, z), (X(2.06), -e, z), (X(4.85), -e, z)], 1.0, step=1.05, low=True)
    for s in (1, -1):
        parts += rail([(W(7.55), s * o, z), (X(6.65), s * o, z)] if W(7.55) - X(6.65) > .5 else [(W(7.5), s * o, z), (W(7.5) - .5, s * o, z)], 1.0, step=1.0)
        parts += K.raft((X(5.72), s * (o - .30), z), 0, h=.30)
        if b.get("rafts") == "four" and not light():
            parts += K.raft((X(5.72), s * (o - 1.12), z), 0, h=.30)
    parts += F.ladder((W(8.24), -1.05, z), (W(8.24), -1.05, 7.62), .42) + F.ladder((X(1.90), Y(1.95), AFT), (X(1.90), Y(1.95), z + .95), .42)
    # lamps
    zs = 7.47
    with kit.at_level("close" if K.close() else "light"):
        lamps += S.lights(parts, (W(12.2), Y(3.08) + .24, zs + .16), (mx + .16, 0, top + up * .80), (X(1.96), 0, 6.02), (mx, 0, top + up + pole + .10), (mx + .13, .10, top + .25))
    for s in (1, -1):
        for k, (f, y, aim) in enumerate(((14.72, 1.7, (1, .15 * s, -.5)), (13.5, 2.75, (1, .8 * s, -.5)), (8.95, 1.6, (-1, .15 * s, -.6)), (9.6, 2.85, (-.7, 1.0 * s, -.6)))):
            lamps.append(K.flood(parts, f"flood.{'ps'[s < 0]}.{k}", (W(f), s * Y(y), 7.62), aim, .24, .17))
    with kit.at_level("close" if K.close() else "light"):
        for s, n in ((1, "search"), (-1, "search_2")):
            p, mv = F.search(parts, n, (W(14.2), s * Y(.55), r - .16), .16, n)
            lamps.append(p)
            moves.update(mv)


def under(b, parts):
    """Fixed to her under water: thrusters in their tunnels, anodes, the short keels before the propellers."""
    X = b.X
    if light():
        return
    y = b.Y(MID)
    for s in (1, -1):
        for u in np.linspace(-.18, .18, 4):
            for k, n, d in ((4, 5, -.02), (8, 7, .02)):
                (y0, z0), (y1, z1), h = b.on(k, 22.6 + u), b.on(n, 22.6 + u), math.sqrt(.27 ** 2 - u * u) + .004
                P = [(X(22.6) + u, s * (float(np.interp(-q, (-z0, -z1), (y0, y1))) + d), q) for q in (-1.35 - h, -1.35 + h)]
                parts.append(tube("THRUSTER BARS", "steel", P, .010, by(6, 4, 3)))
        with kit.at_level("light"):
            got, _mv = F.propeller((0, 0, 0), .25, 4, "body")
        parts += [q.moved(E([[0., -1, 0], [1, 0, 0], [0, 0, 1]]), (X(22.6), s * y, -1.35)) for q in got]
        parts += [box("ANODE", "anode", (.34, .10, .045), (X(f), s * (y + .55), -.685), .012) for f in (.45, .95)]
        parts += [part("KEEL", "hull", *H.arrays(H.side_prism([(X(5.0), -.85), (X(6.2), -1.0), (X(8.8), -1.40), (X(8.8), -1.56), (X(5.6), -1.56), (X(5.15), -1.40)], s * y - .03, s * y + .03)), 25)]


def marks(b, name, port, parts, tree):
    """What is painted on her side, the oval windows, the slots that let water off the side decks."""
    if light():
        return
    X = b.X
    for s in (1, -1):
        zone = lambda f, z: F.on_side(tree, X(f), z, s)                                               # noqa: E731
        parts += [q for u in (-.62, .62) for q in [*K.hazard(zone(b.f_at(X(3.95) + u), 1.93), .62, .90, .155), *K.hazard(zone(b.f_at(X(3.95) + u), .64), .62, .74, .155)]]     # (they stop at the fender and over her knuckle)
        for f in (12.4, 15.45):
            parts += port_light(zone(f, 1.94))
        for x in np.arange(X(7.6), X(14.6), 2.02):
            f = float(np.interp(x, X(np.linspace(5, 20, 61)), np.linspace(5, 20, 61)))
            parts += K.patch(zone(f, 2.72), rounded([(-.30, -.065), (.30, -.065), (.30, .065), (-.30, .065)], .06, by(6, 3, 1)), "dark", .003)
        parts += K.letters(name, .42, zone(18.8, 2.75), "mark", "NAME", bold=.22, off=.012, cell=.12)
        parts += F.draught_marks(tree, X(25.2), -2.15, 1.5, s) + F.draught_marks(tree, X(.6), -1.75, .5, s)
        ring = [(.15 * math.cos(a), .15 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]       # the mark over a thruster
        parts += K.patch(zone(22.6, .72), ring, "mark", .003)
        for a in (45, 135):
            u, v = math.cos(math.radians(a)), math.sin(math.radians(a))
            parts += K.patch(zone(22.6, .72), [(.12 * u - .02 * v, .12 * v + .02 * u), (-.12 * u - .02 * v, -.12 * v + .02 * u), (-.12 * u + .02 * v, -.12 * v - .02 * u), (.12 * u + .02 * v, .12 * v - .02 * u)], "hull", .006)
    parts += K.letters(name, .24, F.on_stern(tree, 0, 2.10), "mark", "NAME", bold=.22, off=.012, cell=.12) + K.letters(port, .15, F.on_stern(tree, 0, 1.78), "mark", "NAME", bold=.22, off=.012, cell=.12)


B0, A0 = FORE, AFT
#: the crew at their work: (the places where one may stand, (f, y, deck, turn), pose, height, look)
CREW = ((((25.0, .35, B0, 5), (24.6, -2.2, B0, 100)), "STANDING", 1.82, 0), (((22.9, -1.0, B0, 70), (23.3, 1.0, B0, 70)), "STANDING", 1.76, 2), (((16.4, 2.0, B0, -25), (15.6, -3.6, B0, 25), (15.6, 3.6, B0, -60)), "OPERATOR", 1.84, 1),
        (((1.6, .6, A0, 160),), "STANDING", 1.75, 3))
LIFT = ((((24.6, -2.2, B0, 120), (24.6, 2.2, B0, 200)), "STANDING", 1.82, 0), (((15.7, 3.4, B0, -25), (15.7, -3.4, B0, 25)), "POINTING", 1.84, 1), (((1.6, .6, A0, 160),), "STANDING", 1.75, 3))


# --------------------------------------------------------------------------------------------- the hull as the frame asks for it
class AxeBows(Form):
    """Her lines as ``Boat`` lays them out."""
    family = "two"

    def __init__(self, length, beam, depth, draught):
        self.length, self.beam, self.depth, self.draught = length, beam, depth, draught
        self.b, self.up = Boat(length, beam), Upright(depth, draught, AFT, FORE, BOTTOM)
        self.stern, self.bow, self.y0 = self.b.X(0), self.b.X(STEM), self.b.Y(MID)
        self._x = np.linspace(self.stern - .5, self.bow + .5, 1201)
        yz = []
        for line in self.b.lines:
            P = E(line)
            x = np.clip(self._x, P[0, 0], P[-1, 0])
            yz.append([H.curve(P[:, 0], P[:, k], x) if len(P) > 2 else np.interp(x, P[:, 0], P[:, k]) for k in (1, 2)])
        self._yz = E(yz)                                               # lines, (y, z), stations
        self._w = {}

    def _at(self, x):
        """(half breadths, heights) of her lines at x."""
        k = int(np.clip(round((x - self._x[0]) / (self._x[1] - self._x[0])), 0, len(self._x) - 1))
        return self._yz[:, 0, k], self.up(self._yz[:, 1, k])

    def areas(self) -> tuple:
        a, c = self.b.X(FRONT + .35), self.b.X(22.6)
        return (Area("main", a, c, self.up(FORE), min(self.edge(x) for x in np.linspace(a, c, 7))), Area("fore", self.b.X(22.7), self.b.X(25.7), self.up(FORE), self.edge(self.bow)))

    def deck(self, x) -> float:
        return self.up(AFT if x < self.b.X(FRONT) - .02 else FORE)

    def edge(self, x) -> float:
        return float(self._at(x)[0][1]) - (.16 if x < self.b.X(FRONT) else .20)

    def side(self, x, z) -> float:
        y, h = self._at(x)
        return float(np.interp(z, h[5:0:-1], y[5:0:-1]))

    def under(self, x, y) -> float:
        b, h = self._at(x)
        b, h = b[4:], h[4:]
        return float(np.interp(-abs(y), -b, h))

    def spots(self, what, n) -> tuple:
        if what == "prop":
            x, z, r = self.b.X(2.75), self.up(-1.33), .44
        elif what == "jet":
            x, z, r = self.stern, self.up(-.12), .30
        else:
            return super().spots(what, n)
        top = self.under(self.b.X(2.0), self.y0) if what == "prop" else self.up(.40)
        return tuple((x, s * self.y0, z, r, top) for s in ((1, -1) if n != 1 else (1,)))

    def solid(self, fine):
        if fine[1] >= 20:
            with kit.at_level("near" if fine[1] >= 60 else "light"):
                return self.up.solid(body(self.b))
        b = self.b                                                     # from a few hundred metres away
        two = [[tuple(q) for q in (L[0], L[len(L) // 2], L[-1])] if len(L) > 2 else L for L in (b.lines[k] for k in (0, 1, 3, 6, 9, -1))]
        with kit.at_level("light"):
            return self.up.solid(K.shell(two, 3) - S.box((-99, b.X(FRONT)), (-20, 20), (AFT, 9)))

    def skin(self, M, angle=28.0) -> list:
        return S.hull_parts(M, self.up(AFT) - .55, 24)

    def water(self, draught=None) -> Water:
        T = round(self.draught if draught is None else draught, 4)
        if T not in self._w:
            self._w[T] = weigh(self.solid((16, 40)), T, T - self.draught, 2.62)
        return self._w[T]

    def body(self) -> float:
        return .155 * self.length * self.beam * (self.depth / 5.77) ** .5


def _hull(v):
    f = form(v)
    b = Boat(v.length, v.beam, v._got)
    parts, moves = [], {}
    V, T, tree = hull(b, parts)
    fenders(b, parts)
    decks(b, parts, moves)
    under(b, parts)
    marks(b, v.name, v.port, parts, tree)
    if v.people != "none":
        crew(CREW if v.people == "crew" else LIFT, v.busy, f.up, b.X, b.Y, parts)
    M = K.dressed(K.seen(f.up.parts(parts)))
    return Model(M, (np.column_stack([V[:, :2], f.up(V[:, 2])]), T), [], f.up.moves(moves))


def _hull_far(v):
    f = form(v)
    X, Y, u = f.b.X, f.b.Y, f.up
    return [*(box("BULWARK", "hull", (X(21) - X(6.6), .05, 1.0), ((X(21) + X(6.6)) / 2, s * Y(4.86), u(FORE) - .1), 0) for s in (1, -1)), box("BOW FENDER", "rubber", (.68, 2 * Y(3.74), .62), (X(STEM) + .34, 0, u(3.27)), 0),
            *(box("CASING", "house", (2.6, 1.4, 3.6), (X(3.45), s * Y(3.72), u(4.35)), 0) for s in (1, -1))]


def _extent(v):
    f = form(v)
    return f.stern - .12, f.b.X(STEM) + .82, f.beam / 2 + .13, f.up(6.75), f.draught + .10


def _rooms_deck(v):
    """What stands on her decks for good: the casings, the davit."""
    b, u = Boat(v.length, v.beam), form(v).up
    X, Y = b.X, b.Y
    return tuple((X(1.9), X(4.8), min(s * Y(3.02), s * Y(4.42)), max(s * Y(3.02), s * Y(4.42)), u(AFT), u(6.75)) for s in (1, -1))


# --------------------------------------------------------------------------------------------- the house as the frame asks for it
def _rooms(v):
    b = Cabin(v.wide, v.long)
    X, Y, W = b.X, b.Y, b.W
    tall = v.mast != "short"
    top = 7.77 + 1.55 + (2.35 if tall else 1.35) + 1.55
    return tuple((a, c, d, e, g - AFT, h - AFT) for a, c, d, e, g, h in (
        (X(4.85), X(FRONT) + .12, -Y(3.98), Y(3.98), AFT, 5.30), (X(1.62), X(5.0), -Y(2.86), Y(2.86), AFT, 5.30), (X(1.80), W(8.3), -Y(3.90), Y(3.90), 5.28, 6.45), (W(7.4), W(15.36), -Y(3.95), Y(3.95), 5.18, 7.65),
        (W(8.4), W(15.0), -Y(3.4), Y(3.4), 7.55, 8.45), (W(9.05), W(12.2), -.75, .75, 8.4, top), *((X(1.1), X(2.5), s * Y(2.35) - .16, s * Y(2.35) + .16, 6.2, 14.0) for s in (1, -1)), *((W(9.2), W(9.6), s * Y(2.4) - .1, s * Y(2.4) + .1, 7.5, 9.8) for s in (1, -1))))


def _house(v):
    b = Cabin(v.wide, v.long, v._got)
    parts, moves, lamps = [], {}, []
    cabin(b, v.name, parts, moves)
    wheelhouse(b, parts, moves)
    roof_gear(b, parts, moves, lamps)
    if v.helm == "yes":
        parts += K.person((b.W(12.57), 0, 5.44), 0, "SITTING", "OFFICE", 1.80, 1, helmet=False)
    m = Model(K.dressed(K.seen(parts)), (), lamps, moves, [((b.X(6.0), s * (b.Y(HOUSE[2]) + .01), 4.9), (0, s, 0), 1.2, .28) for s in (1, -1)])
    return shifted(m, (0, 0, -AFT))


def _house_far(v):
    b = Cabin(v.wide, v.long)
    X, Y, W = b.X, b.Y, b.W
    B = (("HOUSE", "house", X(5), X(14.7), Y(3.78), AFT, 5.25), ("HOUSE", "house", X(2), X(5), Y(2.62), AFT, 5.25), ("GLASS BAND", "frame", X(7.4), X(14.76), Y(3.80), 3.62, 4.95), ("HOUSE", "house", W(8.0), W(14.4), Y(3.4), 5.2, 5.85),
         ("GLASS BAND", "frame", W(8.7), W(14.5), Y(2.8), 5.85, 7.34), ("ROOF", "funnel", W(8.8), W(15.0), Y(3.0), 7.34, 7.66), ("MAST", "house", W(9.8), W(10.4), .16, 7.6, 12.0))
    return [box(n, m, (x1 - x0, 2 * y, z1 - z0), ((x0 + x1) / 2, 0, (z0 + z1) / 2 - AFT), 0) for n, m, x0, x1, y, z0, z1 in B]


def INDOORS(v):
    """[(x, y, z, watt)]: lamps under the house's ceilings, for a picture at dusk; from its own zero."""
    b = Cabin(v.wide, v.long)
    return [(b.X(f), b.Y(y), z - AFT, 8.0 * w) for f, y, z, w in ((12.6, 1.9, 4.98, 26), (12.6, -1.9, 4.98, 26), (9.8, 1.9, 4.98, 20), (9.8, -1.9, 4.98, 20), (3.4, 0, 4.95, 14))] + [(b.W(f), b.Y(y), z - AFT, 8.0 * w) for f, y, z, w in ((12.0, 1.4, 7.15, 14), (12.0, -1.4, 7.15, 14))]


SHIPS = (24, 34)
MODULES = (
    Hull("two_axe_stems", "Two hulls with axe bows, one flush foredeck", _hull, version=2, form=lambda v: AxeBows(v.length, v.beam, v.depth, v.draught), family="two", ships=SHIPS, weight=0,
         asks=("length", "beam", "depth", "draught", "name", "port", "busy"), size=lambda v: (v.length, v.beam, v.depth), extent=_extent, rooms=_rooms_deck, distant=_hull_far, limits=(94000, 40000, 3600),
         fields=(pick("fender", "Bow fender", (("nose", "Blocks, the middle one standing out"), ("blocks", "Blocks in one line", .5), ("tubes", "Two round rubbers", .5)), "Hull"),
                 pick("people", "People on deck", (("crew", "At their work"), ("lift", "At a lift, clear of the hook", 0), ("none", "Nobody", .5)), "Hull"))),
    House("long_glass_cabin", "Cabin with a dark band of windows, wheelhouse on its shoulders", _house, ships=SHIPS, weight=0, share=0, places=("middle",), asks=("name",), size=lambda v: (v.long, v.wide, 5.27), rooms=_rooms,
          roof=lambda v: (0.0, 0.0, 0.0, 5.27), eye=lambda v: (Cabin(v.wide, v.long).W(14.5), 4.2), mass=lambda v: 1.25 * v.long * v.wide / (2 * HOUSE[2]), high=lambda v: 2.4, distant=_house_far, limits=(100000, 42000, 3600),
          fields=(Number("wide", "Breadth", 6.4, 9.0, .01, "m", True, "House"), Number("long", "Length of the cabin", 11.5, 16.0, .01, "m", True, "House"), pick("mast", "Mast", (("tall", "Tall, two radars"), ("short", "Short, one radar", .5)), "House"),
                  pick("rafts", "Life rafts", (("four", "Four"), ("two", "Two", .5)), "House"), pick("seats", "Seats in the cabin", (("24", "Twenty-four"), ("12", "Twelve", .5), ("0", "None", .2)), "House"),
                  pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .5)), "House")),
          auto={"wide": lambda f: 2 * HOUSE[2] + f["beam"] - BEAM, "long": lambda f: HOUSE[1] - HOUSE[0] + GROWS * (f["length"] - LENGTH)}),
)
