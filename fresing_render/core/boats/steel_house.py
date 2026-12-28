"""Houses and casings of big ships from plate (task 0890b; no Blender): walls a hand thick with real openings, panes set back in them, rooms behind; doors in
nooks, awnings, stays, stairs from floor to floor. ``Walls`` = one storey block; ``rows`` = where people's windows go: small, uneven, two together here and there.

Metres; the module's own coordinates. Seen from outside, a wall runs from its left end to its right end.
"""
from __future__ import annotations

import math

import manifold3d as m3
import numpy as np

from .. import lamps as LA
from ..vehicles.kit import Part, part, rounded
from . import fit as F, plain as PL, ship_kit as K
from .cabin import ccw
from .hull import arrays

E = np.array
SILL, WIDE, HIGH = 1.16, .52, .74                                       # a cabin's window: over the floor, its breadth, its height


def pick(*k) -> float:
    """0 … 1, the same for the same numbers on every machine."""
    x = 2166136261
    for i in k:
        x = ((x ^ (int(i) + 7919)) * 16777619) & 0xffffffff
    x ^= x >> 15
    return ((x * 2246822519) & 0xffffffff) / 4294967296


def offset(P, d):
    """An outline made larger by ``d`` (smaller when negative), its corners kept."""
    got = m3.CrossSection([ccw(P)]).offset(d, m3.JoinType.Miter, 4.0).to_polygons()
    return np.asarray(max(got, key=len))


def extruded(name, mat, P, z0, z1, node="body", angle=30):
    V, T = arrays((P if isinstance(P, m3.CrossSection) else m3.CrossSection([ccw(P)])).extrude(z1 - z0).translate([0, 0, z0]))
    return part(name, mat, V, T, angle, node)


def rows(long, seed, step=3.1, side=1.3) -> list:
    """Middles of the windows of one floor along a wall: a cabin has one, a corner cabin two close together."""
    n = int((long - 2 * side) / step) + 1
    if long < 2 * side or n < 1:
        return []
    out = []
    for i in range(n):
        t = long / 2 + (i - (n - 1) / 2) * step + (pick(seed, i, 1) - .5) * .35 * step
        r = pick(seed, i, 2)
        if r < .14:
            continue
        out += [t] if r < .74 else [t - .46, t + .46]
    return [t for t in out if side * .7 < t < long - side * .7]


class Walls:
    """The walls of a block from ``z0`` to ``z1`` over an outline [(x, y)]; windows, doors and louvres are cut through them."""

    def __init__(self, outline, z0, z1, r=.45, mat="upper", thick=.16, back=1.1, roof=True):
        self.P, self.z0, self.z1, self.mat, self.thick, self.back, self.roof = ccw(outline), z0, z1, mat, thick, back, roof
        self.r = 0.0 if K.light() else r
        self.holes, self.bits, self.many = [], [], []

    def edge(self, i):
        """(its left end seen from outside, the way it runs, outwards, its length)"""
        a, b = self.P[i], self.P[(i + 1) % len(self.P)]
        L = float(np.hypot(*(b - a)))
        u = E([*(b - a) / L, 0.0])
        return E([*a, 0.0]), u, E([u[1], -u[0], 0.0]), L

    def frame(self, i, s, z):
        o, u, n, _ = self.edge(i)
        return np.stack([u, [0, 0, 1.0], n, o + u * s + E([0, 0, z])], 1)

    def _cut(self, A, out, deep):
        B = A.copy()
        B[:, 3] -= B[:, 2] * deep
        self.holes.append(m3.CrossSection([ccw(out)]).extrude(deep + .3).transform(B))

    def _flat(self, name, mat, A, out, d0, d1, holes=()):
        c = m3.CrossSection([ccw(out)])
        for h in holes:
            c = c - m3.CrossSection([ccw(h)])
        B = A.copy()
        B[:, 3] += B[:, 2] * d0
        V, T = arrays(c.extrude(d1 - d0).transform(B))
        self.bits.append(part(name, mat, V, T, 30))

    def window(self, i, s, z, w=WIDE, h=HIGH, r=.15, lid=False):
        """A pane set back in the wall, a rim round it, sometimes a curtain."""
        if K.light():
            return
        A, seg = self.frame(i, s, z), 4 if F.LEVEL[0] == "close" else 1
        out = rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], r, seg)
        if PL.plain():                                                  # its corners cut, not round: a hundred windows cost what thirty did
            out = E([(sx * (w / 2 - e * r * .4), sy * (h / 2 - (1 - e) * r * .4)) for sx, sy, first in ((-1, -1, 0), (1, -1, 1), (1, 1, 0), (-1, 1, 1)) for e in ((first, 1 - first))])
        self._cut(A, out, self.thick + .1)
        self.many.append(("sight", {"wide": round(w, 2), "high": round(h, 2), "tone": self.mat}, [(*A[:, 3], math.atan2(A[1, 2], A[0, 2]))]))
        c = ccw(out)
        V = A[:, 3] - A[:, 2] * .10 + c[:, :1] * A[:, 0] + c[:, 1:] * A[:, 1]
        self.bits.append(Part("PANE", "glass", V, np.asarray(m3.triangulate([c]), int), np.repeat(A[:, 2][None], len(V), 0)))
        q = pick(i, int(s * 10), int(z * 10))
        if q < .34:                                                    # a curtain half drawn
            e = w * (.25 + q)
            self._flat("CURTAIN", "white" if q < .2 else "canvas", A, [(-w / 2, -h / 2), (-w / 2 + e, -h / 2), (-w / 2 + e, h / 2), (-w / 2, h / 2)], -.24, -.22)

    def row(self, i, z, seed, shut=(), **kw):
        """One floor's windows along a wall; none within a metre of ``shut`` = [(x, y)], where something hangs on it."""
        o, u, _n, L = self.edge(i)
        for s in rows(L, seed, **kw):
            if all(np.hypot(*(o + u * s)[:2] - q) > 1.0 for q in shut):
                self.window(i, s, z)

    def door(self, i, s, z, deep=0.0):
        """A steel door on its sill, in a nook when ``deep``."""
        A = self.frame(i, s, z)
        n, o = A[:, 2], A[:, 3]
        if deep and not K.light():
            hole = [(-.75, .05), (.75, .05), (.75, 2.35), (-.75, 2.35)]
            self._cut(A, hole, deep)
            self._flat("NOOK", self.mat, A, [(-.79, .01), (.79, .01), (.79, 2.39), (-.79, 2.39)], -deep, -self.thick + .02, (hole,))
            self._flat("NOOK", self.mat, A, [(-.79, .01), (.79, .01), (.79, 2.39), (-.79, 2.39)], -deep - .04, -deep)
        q = o - n * (deep - .04 if deep and not K.light() else -.01)
        self.many += K.door(tuple(q), math.atan2(n[1], n[0]))

    def louvre(self, i, s, z, w, h):
        """An air intake: a frame, slats that lean out, dark behind them."""
        if K.light():
            return
        A = self.frame(i, s, z)
        out = [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]
        self._cut(A, out, self.thick + .35)
        self._flat("LOUVRE FRAME", self.mat, A, [(-w / 2 - .09, -.09), (w / 2 + .09, -.09), (w / 2 + .09, h + .09), (-w / 2 - .09, h + .09)], -.02, .06, (out,))
        self._flat("LOUVRE DARK", "dark", A, out, -.45, -.42)
        n = max(3, int(h / (.17 if F.LEVEL[0] == "close" else .34)))
        for k in range(n):
            y = (k + .5) * h / n
            V = E([[x, y + a, b] for x in (-w / 2, w / 2) for a, b in ((.09, -.16), (-.07, .02), (-.05, .03), (.11, -.15))])
            T = [(0, 4, 5), (0, 5, 1), (1, 5, 6), (1, 6, 2), (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0)]
            W = A[:, 3] + V[:, :1] * A[:, 0] + V[:, 1:2] * A[:, 1] + V[:, 2:] * A[:, 2]
            self.bits.append(F.outward(part("LOUVRE", self.mat, W, E(T), 30)))

    def parts(self) -> list:
        cs = m3.CrossSection([ccw(rounded(self.P, self.r, 5))]) if self.r else m3.CrossSection([self.P])
        z0, z1, out = self.z0, self.z1, []
        if K.light() or not self.holes:
            V, T = arrays(cs.extrude(z1 - z0).translate([0, 0, z0]))
            return [part("HOUSE", self.mat, V, T, 32), *_joined(self.bits)]
        shell = cs.extrude(z1 - z0).translate([0, 0, z0]) - m3.CrossSection([ccw(offset(self.P, -self.thick))]).extrude(z1 - z0 - .3).translate([0, 0, z0 + .05])
        shell = shell - m3.Manifold.batch_boolean(self.holes, m3.OpType.Add)
        V, T = arrays(shell)
        c = V[T].mean(1)                                               # what only the inside sees is not kept
        inner = m3.CrossSection([ccw(offset(self.P, -self.thick + .004))])
        P = ccw(inner.to_polygons()[0])
        keep = ~(_inside(P, c[:, :2]) & (c[:, 2] > z0 + .04) & (c[:, 2] < z1 - .29))
        out.append(part("HOUSE", self.mat, V, T[keep], 32))
        # the rooms: walls some way behind the panes
        Q = ccw(offset(self.P, -self.thick - self.back))
        i = np.arange(len(Q))
        j = (i + 1) % len(Q)
        V = np.concatenate([np.column_stack([Q, np.full(len(Q), z)]) for z in (z0 + .1, z1 - .35)])
        out.append(part("ROOM", "cabin", V, np.concatenate([np.stack([i, j, len(Q) + j], 1), np.stack([i, len(Q) + j, len(Q) + i], 1)]), 20))
        return out + _joined(self.bits)


def _inside(P, Q):
    """Which points lie inside a convex or simple outline."""
    a, b = P, np.roll(P, -1, 0)
    x, y = Q[:, 0][:, None], Q[:, 1][:, None]
    hit = ((a[:, 1] > y) != (b[:, 1] > y)) & (x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / np.where(np.abs(b[:, 1] - a[:, 1]) < 1e-12, 1e-12, b[:, 1] - a[:, 1]) + a[:, 0])
    return hit.sum(1) % 2 == 1


def _joined(parts) -> list:
    """Pieces of one material on one node as one part."""
    from ..vehicles.kit import join
    out = {}
    for p in parts:
        out.setdefault((p.name, p.mat, p.node, p.lamp), []).append(p)
    return [join(ps) if len(ps) > 1 else ps[0] for ps in out.values()]


def rooms_lit(parts, at):
    """The lamp that says whether the rooms behind the windows are lit (``ship_looks.lit`` reads its state): a speck inside the house, seen by nobody."""
    parts.append(PL.slab("ROOM LAMP", "dark", at[0] - .05, at[0] + .05, at[1] - .05, at[1] + .05, at[2] - .05, at[2] + .05, 0))
    parts[-1].lamp = "rooms:lens"
    return LA.Lamp("rooms", "window", tuple(at), (0, 0, 1), w=.1, h=.1)


# ------------------------------------------------------------------------------------------------- what is fixed to it
def deck_plate(P, z, t=.16, mat="deck", edge="upper", lip=.07) -> list:
    """A deck of its own: the plate with its paint, an edge that stands up round it so that the rain runs where it should, the underside white."""
    c = m3.CrossSection([ccw(P)])
    out = [extruded("DECK", mat, c.offset(-.06, m3.JoinType.Miter), z - .02, z)]
    V, T = arrays((c - (c.offset(-.06, m3.JoinType.Miter))).extrude(t + lip).translate([0, 0, z - t]) + c.extrude(t - .03).translate([0, 0, z - t]))
    return out + [part("DECK EDGE", edge, V, T, 30)]


def parapet(path, z, h=1.12, t=.09, mat="upper", cap=.16) -> list:
    """A closed breastwork along a path: plate, a hand rail on it."""
    P = E(path, float)
    out = []
    for a, b in zip(P, P[1:]):
        u = (b - a) / np.linalg.norm(b - a)
        n = E([-u[1], u[0]])
        out.append(extruded("PARAPET", mat, [a - n * t / 2 - u * t / 2, b - n * t / 2 + u * t / 2, b + n * t / 2 + u * t / 2, a + n * t / 2 - u * t / 2], z, z + h))
        if not K.light():
            out.append(extruded("PARAPET CAP", mat, [a - n * cap / 2 - u * cap / 2, b - n * cap / 2 + u * cap / 2, b + n * cap / 2 + u * cap / 2, a + n * cap / 2 - u * cap / 2], z + h, z + h + .05))
    return out


def awning(x0, x1, y0, y1, z, h=2.25, mat="upper") -> list:
    """A light roof on four posts."""
    out = [PL.slab("AWNING", mat, x0, x1, y0, y1, z + h, z + h + .06, .01)]
    out += [PL.tube("AWNING POST", mat, [(x, y, z), (x, y, z + h)], .035, 4 if K.light() else 8) for x in (x0 + .1, x1 - .1) for y in (y0 + .1, y1 - .1)]
    return out


def stairs(x, y, z, h, way=1, run=None, w=.75, node="body") -> list:
    """A flight along x from (x, y, z) up ``h``."""
    run = run or h * .80
    return K.stair((x, y, z), (x + way * run, y, z + h), w)


def cabinet(at, size, turn=0.0, mat="red") -> list:
    """A box on a wall, its door a little proud, with a handle."""
    w, d, h = size
    out = [PL.slab("CABINET", mat, 0, d, -w / 2, w / 2, 0, h, .015), PL.slab("CABINET DOOR", mat, d, d + .02, -w / 2 + .04, w / 2 - .04, .04, h - .04, .006)]
    if not K.light():
        out.append(PL.slab("CABINET LATCH", "steel", d + .02, d + .05, w / 2 - .14, w / 2 - .10, h * .42, h * .58, .004))
    return F.turned(out, z=turn, t=at)


def pipes(path, r=.05, n=1, gap=.16, mat="upper", way=(0, 1, 0)) -> list:
    return [PL.tube("PIPE", mat, F._soft([E(p) + E(way) * gap * k for p in path], .2), r, 5 if K.light() else 8) for k in range(n)]
