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


def columns(long, seed, step=2.7, side=1.3) -> list:
    """The same for a newer ship: every floor's windows over the ones below, here and there one missing."""
    n = int((long - 2 * side) / step) + 1
    return [long / 2 + (i - (n - 1) / 2) * step for i in range(n) if pick(seed, i, 2) > .05] if long >= 2 * side else []


class Walls:
    """The walls of a block from ``z0`` to ``z1`` over an outline [(x, y)]; windows, doors and louvres are cut through them."""

    def __init__(self, outline, z0, z1, r=.45, mat="upper", thick=.16, back=1.1, roof=True):
        self.P, self.z0, self.z1, self.mat, self.thick, self.back, self.roof = ccw(outline), z0, z1, mat, thick, back, roof
        self.r = 0.0 if K.light() else r
        self.holes, self.bits, self.many, self.spots = [], [], [], {}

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
        self.spots.setdefault(i, []).append((s, w / 2, z - self.z0, h / 2))
        A, seg = self.frame(i, s, z), 4 if F.LEVEL[0] == "close" else 1
        out = rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], r, seg)
        if PL.plain():                                                  # four corners, under the rim: a hundred windows cost what thirty did
            out = E([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]) * .97
        self._cut(A, out, self.thick + .1)
        self.many.append(("sight", {"wide": round(w, 2), "high": round(h, 2), "tone": self.mat}, [(*A[:, 3], math.atan2(A[1, 2], A[0, 2]))]))
        c = ccw(out)
        V = A[:, 3] - A[:, 2] * .10 + c[:, :1] * A[:, 0] + c[:, 1:] * A[:, 1]
        self.bits.append(Part("PANE", "glass", V, np.asarray(m3.triangulate([c]), int), np.repeat(A[:, 2][None], len(V), 0)))
        q = pick(i, int(s * 10), int(z * 10))
        if q < .34:                                                    # a curtain half drawn
            e = w * (.25 + q)
            self._flat("CURTAIN", "white" if q < .2 else "canvas", A, [(-w / 2, -h / 2), (-w / 2 + e, -h / 2), (-w / 2 + e, h / 2), (-w / 2, h / 2)], -.24, -.22)

    def row(self, i, z, seed, shut=(), size=(), way=rows, **kw):
        """One floor's windows along a wall; none within a metre of ``shut`` = [(x, y)], where something hangs on it. ``way``: ``rows`` or ``columns``."""
        o, u, _n, L = self.edge(i)
        for s in way(L, seed, **kw):
            if all(np.hypot(*(o + u * s)[:2] - q) > 1.0 for q in shut):
                self.window(i, s, z, *size)

    def door(self, i, s, z, deep=0.0):
        """A steel door on its sill, in a nook when ``deep``."""
        self.spots.setdefault(i, []).append((s, .8, z - self.z0 + 1.2, 1.3))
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
        self.spots.setdefault(i, []).append((s, w / 2 + .1, z - self.z0 + h / 2, h / 2 + .1))
        A = self.frame(i, s, z)
        out = [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]
        self._cut(A, out, self.thick + .35)
        self._flat("LOUVRE FRAME", self.mat, A, [(-w / 2 - .09, -.09), (w / 2 + .09, -.09), (w / 2 + .09, h + .09), (-w / 2 - .09, h + .09)], -.02, .06, (out,))
        self._flat("LOUVRE DARK", "dark", A, out, -.45, -.42)
        n = max(3, int(h / (.17 if F.LEVEL[0] == "close" else .5)))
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
        wide = min(np.linalg.norm(np.roll(self.P, -1, 0) - self.P, axis=1).min() * .4 - self.thick, self.back) if len(self.P) == 4 else self.back
        Q = ccw(offset(self.P, -self.thick - max(.05, wide)))          # (in a narrow house they stand nearer: there was no room left at all)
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

    def strip(w):                                                       # one piece round the corners: two that overlap there show black
        Q = []
        for a, b in zip(P, P[1:]):
            u = (b - a) / np.linalg.norm(b - a)
            n = E([-u[1], u[0]]) * w / 2
            Q.append(m3.CrossSection([ccw([tuple(q) for q in (a - n - u * w / 2, b - n + u * w / 2, b + n + u * w / 2, a + n - u * w / 2)])]))
        return m3.CrossSection.batch_boolean(Q, m3.OpType.Add)
    out = []
    for name, w, z0, z1 in (("PARAPET", t, z, z + h), ("PARAPET CAP", cap, z + h, z + h + .05))[:1 if K.light() else 2]:
        V, T = arrays(strip(w).extrude(z1 - z0).translate([0, 0, z0]))
        out.append(part(name, mat, V, T, 30))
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


def dress(W, floors, high, seed, shut=(), first=0, least=4.0, thin=False) -> list:
    """What makes a wall of plates a ship's: a rain strip at every deck, lamps, down pipes, eyes for the painter's stage, small vents and boxes. Nothing within 0.9 m of ``shut``
    or over a window (``Walls.spots``). ``floors`` of ``high`` m from the wall's foot. ``thin``: nothing but
    lamps and pipes on the wall that looks aft."""
    out, E3 = [], lambda q: E(q, float)                                      # noqa: E731
    if K.light():
        return out
    for i in range(len(W.P)):
        o, u, n, L = W.edge(i)
        if L < least:
            continue
        o, u, n = E3([*o[:2], 0]), E3([*u[:2], 0]), E3([*n[:2], 0])
        turn = math.degrees(math.atan2(n[1], n[0]))
        free = lambda s, z, d=.62: all(abs(s - a) > d + b or abs(z - c) > d + e for a, b, c, e in W.spots.get(i, ())) and all(np.hypot(*((o + u * s)[:2] - q)) > .9 for q in shut)      # noqa: E731
        at = lambda s, z, d=0.0: o + u * s + n * d + [0, 0, W.z0 + z]          # noqa: E731
        for q in range(max(1, first), floors):                         # the rain strip over a floor's windows
            a, b = at(.06, q * high, .03), at(L - .06, q * high, .03)
            out.append(PL.tube("RAIN STRIP", W.mat, [a, b], .034, 4))
        if PL.plain():
            continue
        k = 0
        for s in np.arange(1.0 + 2.2 * pick(seed, i, 3), L - .5, 7.4):    # a pipe down for the rain, its clamps
            if all(free(s, z, .22) for z in np.arange(.5, floors * high - .3, .5)):
                top = floors * high - .35
                out += [PL.tube("DOWN PIPE", W.mat, [at(s, top, .0), at(s, top - .12, .085), at(s, .35, .085), at(s, .18, .06)], .045, 7)] + [PL.tube("PIPE CLAMP", W.mat, [at(s - .09, z, .02), at(s - .05, z, .13), at(s + .05, z, .13), at(s + .09, z, .02)], .013, 4) for z in np.arange(1.2, top - .4, high)]
        for q in range(floors):
            for s in np.arange(1.7 + 2.0 * pick(seed, i, q, 5), L - .8, 5.2):
                z = q * high + 2.42
                k += 1
                if free(s, z, .20):                                    # a lamp in its guard over the walls below
                    out += [PL.slab("WALL LAMP", "white", -.02, .10, -.13, .13, -.05, .05, 0).moved(_turn(turn), at(s, z)), PL.slab("WALL LAMP", W.mat, -.02, .13, -.16, .16, .05, .075, 0).moved(_turn(turn), at(s, z))]
                z = q * high + .55 + 1.1 * pick(seed, k, 9)
                s2 = s + 1.6 * (pick(seed, k, 8) - .3)
                r = pick(seed, k, 7)
                if not (.5 < s2 < L - .5) or not free(s2, z, .45) or thin and n[0] < -.9:
                    continue
                if r < .34:                                            # a vent's cowl
                    out += [PL.cyl("WALL VENT", W.mat, at(s2, z, -.02), at(s2, z, .16), .14, 12), PL.cyl("WALL VENT", W.mat, at(s2, z, .16), at(s2, z, .22), .20, 14)]
                elif r < .66:                                          # a box with its cable
                    out += cabinet(tuple(at(s2, z - .2)), (.34, .16, .42), turn, "gear" if r < .5 else W.mat) + [PL.tube("CABLE", W.mat, [at(s2, z + .2, .03), at(s2, (q + 1) * high - .33, .03)], .014, 4)]
        for s in np.arange(1.2, L - .4, 2.4):                              # eyes under the top for the painter's stage
            z = floors * high - .28
            if free(s, z, .1):
                out.append(PL.tube("STAGE EYE", W.mat, [at(s - .05, z, .0), at(s - .05, z, .07), at(s + .05, z, .07), at(s + .05, z, .0)], .012, 3, caps=False))
    return out


def _turn(deg):
    a = math.radians(deg)
    return E([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])


def cabinet(at, size, turn=0.0, mat="red") -> list:
    """A box on a wall, its door a little proud, with a handle."""
    w, d, h = size
    out = [PL.slab("CABINET", mat, 0, d, -w / 2, w / 2, 0, h, .015), PL.slab("CABINET DOOR", mat, d, d + .02, -w / 2 + .04, w / 2 - .04, .04, h - .04, 0)]
    if not K.light():
        out.append(PL.slab("CABINET LATCH", "steel", d + .02, d + .05, w / 2 - .14, w / 2 - .10, h * .42, h * .58, 0))
    return F.turned(out, z=turn, t=at)


def pipes(path, r=.05, n=1, gap=.16, mat="upper", way=(0, 1, 0)) -> list:
    return [PL.tube("PIPE", mat, F._soft([E(p) + E(way) * gap * k for p in path], .2), r, 5 if K.light() else 8) for k in range(n)]
